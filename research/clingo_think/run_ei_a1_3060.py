"""PREREG_CT_EI_A Amendments 1 and 2 (FROZEN only with PREREG_CT_EI_A_AMEND1.md and _AMEND2.md; RTX 3060, Windows, venv23, clingo 5.8.3): the rerun of
stage A with (1) the informative verifier verify_informative (40 dense fact sets with a non-empty gold answer) in the loop,
(2) pre-check E: every pinned G_sN (s0-s9 frozen, s10-s19 from out/seeds_a2.json, Amendment 2) answers elig_A13.jsonl (200)
greedily, and only seeds with accuracy <= 0.90 run (at most 10, lowest seed numbers first); fewer than 3
eligible seeds -> no run; (3) arm a = b's final-model steps (token-matched to b2), arm a2 = the stage-A summed match (b1 + b2),
reported only, with the same data and seed tag as a. Everything else as run_ei_a_3060.py (frozen stage A). Evaluation on the new
sealed blind2_A13.jsonl. Outputs to results/ct-ei-a1-3060/ with SHA256SUMS; STOP-EI-A1.md ends the run between steps."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
S1A = ROOT / "ct-s1a"
sys.path.insert(0, str(S1A))
sys.path.insert(0, str(HERE))
RES = ROOT / "results" / "ct-ei-a1-3060"
OUT = HERE / "out"
CLINGO = "5.8.3"
K, TEMP, ROUNDS, KEEP, N_VARIANTS, PASS_N = 8, 1.0, 2, 2, 2, 200
ELIG_MAX, MIN_ELIGIBLE = 0.90, 3
MAX_SEEDS = 10  # Amendment 2 §3: more than 10 eligible -> the 10 with the lowest seed numbers run
INF = {}  # question id -> its informative fact sets (drawn once per run)
PINS = {  # sha256 of ct-s1a/runs/G_sN/G_sN.final.pt; P7 (2026-12-09) reproduced every one exactly
    0: "61562163db840693311c7f65de204c22c6dc1d44255dde4d35902f146b29f69f",
    1: "58af9662e67b7badeb3f4ee66bf1066ec32d7b5ef8d0a49206f6f302fe3a3c5d",
    2: "3517ece602516c9655a7930c219268cf444d2db397c1a3638561f6dce0db2896",
    3: "90bff114043d30e0f6fbae2fc9794862463b86bee96c416700d9a97f68e9775d",
    4: "928896b3891cf35fd04839cba300c3932408426f981f57a9211f5201a4f5627b",
    5: "0ad60c33efd568950a77fd79c48b81d9645aa1623697fcb09413248da13ceac1",
    6: "5c5532b2935df7977e1feaf161cfb37bb4baeb558589d5d4ec17262a4ffb5748",
    7: "13bcf0f059b75ee4701e3fbe09c44c845ea385a54c5b697e4b4986e6f805d248",
    8: "ed1d655437c9e1d7220d8472f0c5f68d59ebd197ee8bcbd121a7b4355226c226",
    9: "41b9c2c262c508ff2f212b83bc72589f9a4dec0516277ee534302e825738cf77",
}


def pin(s):
    """sha256 pin of G_s{s}: seeds 0-9 from the frozen PINS, seeds 10-19 from out/seeds_a2.json written by run_ei_a2_seeds_3060.py
    (Amendment 2 §1); None if the seed has no pin"""
    if s in PINS:
        return PINS[s]
    p = OUT / "seeds_a2.json"
    if not p.exists():
        return None
    return json.loads(p.read_text()).get("seeds", {}).get(str(s), {}).get("sha256")


def cap_eligible(eligible, max_seeds=MAX_SEEDS):
    """Amendment 2 §3: the eligible seeds in ascending order, at most max_seeds of them (the lowest seed numbers)"""
    return sorted(eligible)[:max_seeds]


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {msg}"
    print(line, flush=True)
    with open(OUT / "run_ei_a1.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jload(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def jsave(p, rows):
    tmp = Path(str(p) + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    tmp.replace(p)


def stopped():
    if (ROOT / "STOP-EI-A1.md").exists():
        log("STOP file found, ending between steps")
        return True
    return False


class Model:
    """a loaded checkpoint with the S1A encoding; generation through ei_sample (T = 0 is gpt.greedy token for token)"""

    def __init__(self, path, device):
        import torch  # noqa: PLC0415

        import gpt  # noqa: PLC0415
        ck = torch.load(path, map_location="cpu", weights_only=False)
        self.vocab, cfg = ck["vocab"], ck["cfg"]
        self.ix = {t: i for i, t in enumerate(self.vocab)}
        self.m = gpt.GPT(len(self.vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(torch.device(device))
        self.m.load_state_dict(ck["model"])
        self.m.eval()

    def enc(self, s):
        from s1a_train import tokens  # noqa: PLC0415
        return [1] + [self.ix.get(t, 3) for t in tokens(s)] + [4]

    def text(self, ids):
        from s1a_common import detok  # noqa: PLC0415
        return detok([self.vocab[t] for t in ids if t != 2])

    def generate(self, items, max_new, k, temperature, seed):
        """-> per item: list of (text, budget_hit, entropy); k = 1 with temperature 0 is greedy"""
        import ei_sample  # noqa: PLC0415
        out = []
        for b in range(0, len(items), 32):
            chunk = items[b:b + 32]
            prompts = [self.enc(it["problem"]) for it in chunk]
            if temperature == 0:
                ids, hit, ent = ei_sample.sample(self.m, prompts, 2, max_new, temperature=0)
                out += [[(self.text(i), h, round(e, 6))] for i, h, e in zip(ids, hit, ent)]
            else:
                res = ei_sample.sample_k(self.m, prompts, 2, max_new, k=k, temperature=temperature, seed=seed * 7919 + b, batch=32)
                out += [[(self.text(i), h, round(e, 6)) for i, h, e in r] for r in res]
        return out


def seed_int(tag):
    """a seed below 1,000,003, so ei_sample's seed arithmetic stays inside torch's 64-bit seed range"""
    return int(hashlib.sha256(tag.encode()).hexdigest()[:8], 16) % 1_000_003


def sample_round(d, name, ck, items, max_new, tag, device):
    """K samples per training question from checkpoint ck -> d/name.jsonl.gz (raw, unverified)"""
    p = d / f"{name}.jsonl.gz"
    if p.exists():
        return jload(p)
    m = Model(ck, device)
    gens = m.generate(items, max_new, K, TEMP, seed_int(tag))
    rows = [{"id": it["id"], "samples": [{"text": t, "budget_hit": h, "entropy": e} for t, h, e in g]} for it, g in zip(items, gens)]
    jsave(p, rows)
    log(f"{d.name}: sampled {name} ({len(rows)} questions x {K})")
    return rows


def verify(it, text, pv):
    import ei_verifier as V  # noqa: PLC0415
    if it["id"] not in INF:
        INF[it["id"]] = V.informative_sets(it)
    return V.verify_informative(it, text, runner=pv, sets_cache=INF[it["id"]])


def verdicts(d, name, samples, items_by_id, pv):
    """verify every distinct sample; -> {id: [accepted texts]}, saved as d/name.jsonl.gz"""
    p = d / f"{name}.jsonl.gz"
    if p.exists():
        return {r["id"]: r["accepted"] for r in jload(p)}
    out = []
    for r in samples:
        it, acc, seen = items_by_id[r["id"]], [], {}
        for s in r["samples"]:
            if s["budget_hit"]:
                continue
            if s["text"] not in seen:
                seen[s["text"]] = verify(it, s["text"], pv)["accept"]
            if seen[s["text"]] and s["text"] not in acc:
                acc.append(s["text"])
        out.append({"id": r["id"], "accepted": acc, "distinct": len({s["text"] for s in r["samples"]})})
    jsave(p, out)
    log(f"{d.name}: verified {name}: {sum(1 for r in out if r['accepted'])} of {len(out)} questions with a hit")
    return {r["id"]: r["accepted"] for r in out}


def keep(*rounds):
    """at most KEEP distinct accepted programs per question over the given rounds, shortest first (tokens, then text)"""
    from s1a_train import tokens  # noqa: PLC0415
    out = {}
    for qid in set().union(*[set(r) for r in rounds]):
        progs = sorted({t for r in rounds for t in r.get(qid, [])}, key=lambda t: (len(tokens(t)), t))
        if progs:
            out[qid] = progs[:KEEP]
    return out


def variant_rows(items, no_hit_ids, seed):
    import re  # noqa: PLC0415

    import ei_variants  # noqa: PLC0415
    rows = []
    for it in items:
        if it["id"] in no_hit_ids:
            used = set(re.findall(r"\bs\d{2}\b", it["problem"]))
            for v in ei_variants.variants(it["G"], f"{seed}:{it['id']}", n=N_VARIANTS, used_names=used, var_pool=ei_variants.S1A_VARS):
                rows.append((it["problem"], v))
    return rows


def run_seed(seed, a, items, blind, train_g):
    import ei_train_a as T  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    from s1a_train import tokens  # noqa: PLC0415
    d = OUT / f"s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    start = S1A / "runs" / f"G_s{seed}" / f"G_s{seed}.final.pt"
    if a.checkpoint_dir is None and (pin(seed) is None or sha(start) != pin(seed)):
        log(f"s{seed}: SHA-MISMATCH of the start checkpoint; seed skipped"); return
    if a.checkpoint_dir is not None:
        start = Path(a.checkpoint_dir) / f"G_s{seed}.final.pt"
    import torch  # noqa: PLC0415
    ck = torch.load(start, map_location="cpu", weights_only=False)
    gold_max = max(len(tokens(it["G"])) + 1 for it in items + blind)
    max_new = 2 * max(ck["max_target"], gold_max)
    by_id = {it["id"]: it for it in items}
    base = [(r["prompt"], r["target"]) for r in train_g]
    stats = json.loads((d / "train_stats.json").read_text()) if (d / "train_stats.json").exists() else {}

    def trained(name, rows, steps, tag):
        p = d / f"{name}.pt"
        if name in stats and p.exists():
            return
        stats[name] = T.train(start, rows, steps, tag, p, device=a.device, log=log)
        (d / "train_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8", newline="\n")

    with V.PersistentVerifier() as pv:
        s1 = sample_round(d, "r1_samples", start, items, max_new, f"ct-ei:A1:s{seed}:r1", a.device)
        v1 = verdicts(d, "r1_verdicts", s1, by_id, pv)
        if stopped():
            return
        kb1 = keep(v1)
        trained("b1", base + [(by_id[q]["problem"], t) for q, ts in kb1.items() for t in ts], a.steps, f"ct-ei:A1:s{seed}:b1")
        nohit1 = {it["id"] for it in items if not v1.get(it["id"])}
        trained("c1", base + [(by_id[q]["problem"], t) for q, ts in kb1.items() for t in ts] + variant_rows(items, nohit1, f"s{seed}:c1"),
                a.steps, f"ct-ei:A1:s{seed}:c1")
        if stopped():
            return
        s2b = sample_round(d, "r2b_samples", d / "b1.pt", items, max_new, f"ct-ei:A1:s{seed}:r2b", a.device)
        v2b = verdicts(d, "r2b_verdicts", s2b, by_id, pv)
        kb2 = keep(v1, v2b)
        jsave(d / "kept_b.jsonl.gz", [{"id": q, "programs": ts} for q, ts in sorted(kb2.items())])
        trained("b2", base + [(by_id[q]["problem"], t) for q, ts in kb2.items() for t in ts], a.steps, f"ct-ei:A1:s{seed}:b2")
        if stopped():
            return
        s2c = sample_round(d, "r2c_samples", d / "c1.pt", items, max_new, f"ct-ei:A1:s{seed}:r2c", a.device)
        v2c = verdicts(d, "r2c_verdicts", s2c, by_id, pv)
        kc2 = keep(v1, v2c)
        nohit2 = {it["id"] for it in items if it["id"] not in kc2}
        vr = variant_rows(items, nohit2, f"s{seed}:c2")
        jsave(d / "kept_c.jsonl.gz", [{"id": q, "programs": ts} for q, ts in sorted(kc2.items())] +
              [{"id": "variant", "problem_and_program": list(r)} for r in vr])
        trained("c2", base + [(by_id[q]["problem"], t) for q, ts in kc2.items() for t in ts] + vr, a.steps, f"ct-ei:A1:s{seed}:c2")
    if stopped():
        return
    rows_a = base + [(it["problem"], it["G"]) for it in items]
    # Amendment 1 §3: a = b's final-model match (b2's tokens), a2 = the stage-A summed match (b1 + b2), reported only;
    # same rows, same order rule, same seed tag, so they differ only in the step count and the length of the cosine schedule
    for arm, target in (("a", stats["b2"]["trained_tokens"]), ("a2", stats["b1"]["trained_tokens"] + stats["b2"]["trained_tokens"])):
        if arm not in stats:
            _, meta, _ = T.encode_rows(ck["vocab"], rows_a)
            steps_x, planned = T.plan_steps(meta, f"ct-ei:A1:s{seed}:a", target)
            log(f"s{seed}: arm {arm} gets {steps_x} steps for {planned} tokens (target {target})")
        else:
            steps_x = stats[arm]["steps"]
        trained(arm, rows_a, steps_x, f"ct-ei:A1:s{seed}:a")
        if abs(stats[arm]["trained_tokens"] - target) > 0.02 * target:
            log(f"s{seed}: WARNING token match of {arm} off by more than 2 %: {stats[arm]['trained_tokens']} vs {target}")
    rnd = random.Random(f"ct-ei:A1:pass8:s{seed}")
    sub = rnd.sample(blind, min(PASS_N, len(blind)))
    for arm, path in (("start", start), ("a", d / "a.pt"), ("a2", d / "a2.pt"), ("b", d / "b2.pt"), ("c", d / "c2.pt")):
        p = d / f"eval_{arm}.jsonl.gz"
        if p.exists():
            continue
        if stopped():
            return
        m = Model(path, a.device)
        g = m.generate(blind, max_new, 1, 0, 0)
        k8 = m.generate(sub, max_new, K, TEMP, seed_int(f"ct-ei:A1:s{seed}:eval:{arm}"))
        k8_by = {it["id"]: r for it, r in zip(sub, k8)}
        jsave(p, [{"id": it["id"], "greedy": {"text": r[0][0], "budget_hit": r[0][1], "entropy": r[0][2]},
                   "samples": [{"text": t, "budget_hit": h, "entropy": e} for t, h, e in k8_by.get(it["id"], [])]}
                  for it, r in zip(blind, g)])
        log(f"s{seed}: evaluated {arm}")
    (d / "DONE").write_text("done\n", encoding="utf-8", newline="\n")
    log(f"s{seed}: done")


def precheck_e(a, elig, items, blind):
    """Amendment 1 §2: greedy accuracy of every pinned start checkpoint on elig_A13, judged by verify_informative; eligible iff
    <= ELIG_MAX; the result file is written with its sha256 into the log; fewer than MIN_ELIGIBLE -> None (no run)"""
    import torch  # noqa: PLC0415

    import ei_verifier as V  # noqa: PLC0415
    from s1a_train import tokens  # noqa: PLC0415
    p = OUT / "precheck_e.json"
    if p.exists():
        res = json.loads(p.read_text())
    else:
        res = {"rule": f"eligible iff greedy accuracy on elig_A13 <= {ELIG_MAX}; at most {MAX_SEEDS} run, lowest seed numbers first",
               "seeds": {}}
        if (OUT / "seeds_a2.json").exists():
            res["seeds_a2_sha256"] = sha(OUT / "seeds_a2.json")
        with V.PersistentVerifier() as pv:
            for s in [int(x) for x in a.seeds.split(",")]:
                start = (Path(a.checkpoint_dir) / f"G_s{s}.final.pt") if a.checkpoint_dir else S1A / "runs" / f"G_s{s}" / f"G_s{s}.final.pt"
                if a.checkpoint_dir is None and (pin(s) is None or not start.exists() or sha(start) != pin(s)):
                    log(f"E s{s}: start checkpoint missing, unpinned or SHA-MISMATCH; not eligible"); continue
                ck = torch.load(start, map_location="cpu", weights_only=False)
                max_new = 2 * max(ck["max_target"], max(len(tokens(it["G"])) + 1 for it in items + blind + elig))
                g = Model(start, a.device).generate(elig, max_new, 1, 0, 0)
                ok = sum((not r[0][1]) and verify(it, r[0][0], pv)["accept"] for it, r in zip(elig, g))
                res["seeds"][str(s)] = {"correct": ok, "of": len(elig), "accuracy": round(ok / len(elig), 4)}
                jsave(OUT / f"precheck_e_s{s}.jsonl.gz", [{"id": it["id"], "greedy": {"text": r[0][0], "budget_hit": r[0][1]}} for it, r in zip(elig, g)])
                log(f"E s{s}: {ok} of {len(elig)}")
        res["eligible_all"] = sorted(int(s) for s, v in res["seeds"].items() if v["accuracy"] <= ELIG_MAX)
        res["eligible"] = cap_eligible(res["eligible_all"])
        p.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    log(f"E done: eligible seeds {res.get('eligible_all', res['eligible'])}, run {res['eligible']}; "
        f"seeds_a2.json sha256 {res.get('seeds_a2_sha256')}; precheck_e.json sha256 {sha(p)}")
    if len(res["eligible"]) < MIN_ELIGIBLE:
        log(f"E: fewer than {MIN_ELIGIBLE} eligible seeds; no run (Amendment 1 §2)")
        return None
    return res["eligible"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda"); ap.add_argument("--seeds", default=",".join(map(str, range(20))))
    ap.add_argument("--steps", type=int, default=1000, help="per round (frozen: 1,000); smaller only for a dry run")
    ap.add_argument("--limit-items", type=int, default=0, help="dry run only"); ap.add_argument("--limit-blind", type=int, default=0)
    ap.add_argument("--limit-train-g", type=int, default=0, help="dry run only"); ap.add_argument("--checkpoint-dir", default=None,
                                                                                                   help="dry run only: unpinned start checkpoints")
    a = ap.parse_args()
    dry = bool(a.limit_items or a.limit_blind or a.limit_train_g or a.checkpoint_dir or a.steps != 1000)
    log(f"start{' (DRY RUN, not a result)' if dry else ''}; python {sys.version.split()[0]}")
    bad = [line.split()[1] for line in (HERE / "code.sha256").read_text().splitlines() if sha(HERE / line.split()[1]) != line.split()[0]]
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    import clingo  # noqa: PLC0415
    import torch  # noqa: PLC0415
    log(f"torch {torch.__version__} clingo {clingo.__version__} device {a.device}"
        f"{' gpu ' + torch.cuda.get_device_name(0) if a.device == 'cuda' else ''}")
    if clingo.__version__ != CLINGO or (a.device == "cuda" and not torch.cuda.is_available()):
        log("ENV ERROR"); return
    items = jload(HERE / "train_A13.jsonl")
    blind = jload(HERE / "blind2_A13.jsonl")
    elig = jload(HERE / "elig_A13.jsonl")
    train_g = jload(S1A / "data" / "train_G.jsonl.gz")
    if a.limit_items:
        items = items[:a.limit_items]
    if a.limit_blind:
        blind = blind[:a.limit_blind]
    if a.limit_train_g:
        train_g = train_g[:a.limit_train_g]
    if a.limit_blind:
        elig = elig[:a.limit_blind]
    eligible = precheck_e(a, elig, items, blind)
    if eligible is None:
        return
    for s in eligible:
        if stopped():
            break
        if (OUT / f"s{s}" / "DONE").exists():
            continue
        log(f"s{s} start")
        run_seed(s, a, items, blind, train_g)
    RES.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.suffix != ".pt" and not p.name.endswith(".tmp"))
    for p in files:
        dst = RES / p.relative_to(OUT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
    (RES / "SHA256SUMS").write_text("".join(f"{sha(RES / p.relative_to(OUT))}  {p.relative_to(OUT).as_posix()}\n" for p in files), encoding="utf-8", newline="\n")
    (RES / "SHA256SUMS_WEIGHTS").write_text("".join(f"{sha(p)}  {p.relative_to(OUT).as_posix()}\n" for p in sorted(OUT.rglob("*.pt"))), encoding="utf-8", newline="\n")
    log("results copied with SHA256SUMS (weights stay local; their hashes in SHA256SUMS_WEIGHTS)")


if __name__ == "__main__":
    main()
