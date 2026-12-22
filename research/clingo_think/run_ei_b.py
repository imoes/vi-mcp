"""PREREG_CT_EI_B (DRAFT until frozen with PREREG_CT_EI_B.md): expert iteration on Qwen3-0.6B with the CT-S2 GR adapters, one
seed per call, on the RTX 3060 (Windows) or the RTX 3070 (Linux container). The loop of stage A / EI-A1 (run_ei_a1_3060.py), with
Qwen pieces from ei_qwen.py and these EI-A1 lessons built in:
  - the verifier in the loop is ei_b_verify.verify: verify_informative with 200 dense fact sets on which the gold program answers
    something, within 1,200 draws (PREREG_CT_EI_B §8a); training questions that do not reach 200 such sets are removed from every
    arm before round 1 and counted (§4);
  (b) 2 rounds: K = 8 samples at T = 1.0 per training question from the round's model (round 1: the start adapter), keep what
      verify_informative accepts (at most 2 distinct per question over the rounds, shortest first by tokens), then continue the
      START adapter (reset) on train_GR (12,000 CT-S2 rows) + kept programs, 750 steps of 16 rows, lr 2e-4 (the GR recipe);
  (c') = (b) + 2 code variants of G for questions without an accepted program in any round so far; round 1 is (b)'s;
  (a_tot) = the start adapter continued on train_GR + gold G of the training questions, token-matched to b1 + b2 (equal TOTAL
      trained tokens: the primary control of stage B);
  (a_fin) = the same rows, batch order and seed tag as a_tot, token-matched to b2 only (equal FINAL steps: reported only).
Training questions: a seeded 1,000 of train_BF4.jsonl (tag "ct-ei:train:B:sample"), the same for every seed and round.
Evaluation: start, a_tot, a_fin, b, c' on blind_BF4.jsonl, greedy, plus 8 samples on a seeded 200-item subsample. Outputs only:
the CPU host scores them after the coordinator's recount. Resumable; STOP-EI-B.md next to the kit dir ends the run between steps.
--measure N runs only the timing smoke (no result): N questions sampled, N greedy answers, 20 training steps.
usage: run_ei_b.py --seed 0 --start-adapter DIR [--device cuda] (dry-run limits: --limit-items --limit-blind --limit-train-gr
       --steps --budget --unpinned)"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
K, TEMP, KEEP, N_VARIANTS, PASS_N, N_TRAIN = 8, 1.0, 2, 2, 200, 1000
CLINGO = "5.8.3"
PINS = {  # adapter_model.safetensors of the CT-S2 GR start adapters (ct_rlvr.START_ADAPTER_SHA)
    0: "542e764e2ce8d0c0ce46f96312cadb399c455951d819cd9ad8118c5c408ea783",
    1: "a476b5f52631e0825525f9ffcb730b65926df0ad3aa53d18a8d3910221ad46ea",
    2: "d8d19b37eaf9166df24b79a56ee1612f57e9f58d620395f3d346eed4d5dfe520",
}
OUT = HERE / "out"
ARMS_EVAL = ("start", "a_tot", "a_fin", "b", "c")


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {msg}"
    print(line, flush=True)
    with open(OUT / "run_ei_b.log", "a", encoding="utf-8", newline="\n") as f:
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
    if (HERE.parent / "STOP-EI-B.md").exists():
        log("STOP file found, ending between steps")
        return True
    return False


def vinf(it, text, pv):
    """the loop's verifier: ei_b_verify (verify_informative with 200 informative sets within 1,200 draws, drawn once per question)"""
    import ei_b_verify as BV  # noqa: PLC0415
    return BV.verify(it, text, runner=pv)


def keep(tok_len, *rounds):
    out = {}
    for qid in set().union(*[set(r) for r in rounds]):
        progs = sorted({t for r in rounds for t in r.get(qid, [])}, key=lambda t: (tok_len(t), t))
        if progs:
            out[qid] = progs[:KEEP]
    return out


def variant_rows(items, no_hit_ids, tag):
    import re  # noqa: PLC0415

    import ei_variants  # noqa: PLC0415
    rows = []
    for it in items:
        if it["id"] in no_hit_ids:
            used = set(re.findall(r"\bs\d{2}\b", it["problem"]))
            rows += [(it["problem"], v) for v in ei_variants.variants(it["G"], f"{tag}:{it['id']}", n=N_VARIANTS, used_names=used)]
    return rows


def measure(a, s, start, items, base, Q, V):
    """timing smoke for the booking (PREREG_CT_EI_B §7): no blind item is read and nothing here is a result. Times K = 8 sampling,
    greedy answers and verify_informative on len(items) TRAINING questions, and 20 training steps on train_GR rows; writes
    out/measure_s<seed>.json with the per-unit times and the per-seed extrapolation of the frozen design."""
    import time  # noqa: PLC0415
    t = {}
    tok, model = Q.load(start, a.device)
    t0 = time.time()
    smp = Q.generate(tok, model, items, K, TEMP, f"ct-ei:B:measure:s{s}", a.device, a.budget, greedy=False)
    t["sample_per_question_s"] = (time.time() - t0) / len(items)
    t0 = time.time()
    Q.generate(tok, model, items, 0, TEMP, "", a.device, a.budget, greedy=True)
    t["greedy_per_question_s"] = (time.time() - t0) / len(items)
    del model
    import ei_b_verify as BV  # noqa: PLC0415
    t0 = time.time()
    t["uninformative_questions"] = sum(not BV.informative(it) for it in items)  # draws the 200 sets of each question once
    t["draw_sets_per_question_s"] = (time.time() - t0) / len(items)
    t0 = time.time()
    n = 0
    with V.PersistentVerifier() as pv:
        for it, r in zip(items, smp):
            for x in {x["text"] for x in r["samples"]}:
                vinf(it, x, pv)
                n += 1
    t["verify_per_question_s"] = (time.time() - t0) / len(items)
    t["verified_programs"] = n
    t["verifier_timeouts"] = pv.restarts
    t["verifier_timeout_share"] = pv.restarts / n if n else 0.0
    t0 = time.time()
    st = Q.train(start, base, 20, f"ct-ei:B:measure:s{s}", OUT / f"measure_s{s}", device=a.device, log=log)
    t["train_per_step_s"] = (time.time() - t0) / 20
    t["tokens_per_step"] = st["trained_tokens"] / 20
    steps = 4 * 750 + 1500 + 750  # b1, c1, b2, c2 + a_tot (about b1 + b2) + a_fin (about b2)
    est = {"draw_sets_once_h": N_TRAIN * t["draw_sets_per_question_s"] / 3600,
           "sampling_3_rounds_h": 3 * N_TRAIN * (t["sample_per_question_s"] + t["verify_per_question_s"]) / 3600,
           "training_h": steps * t["train_per_step_s"] / 3600,
           "eval_5_arms_h": 5 * (1000 * t["greedy_per_question_s"] + PASS_N * t["sample_per_question_s"]) / 3600}
    est["per_seed_h"] = sum(est.values())
    out = {"note": "timing smoke, not a result; no blind item read", "questions": len(items), "seed": s,
           "times": {k: round(v, 3) for k, v in t.items()}, "estimate": {k: round(v, 2) for k, v in est.items()},
           "budget_hits_in_samples": sum(x["budget_hit"] for r in smp for x in r["samples"]),
           "exit_rule": "PREREG_CT_EI_B §7: per_seed_h > 30 or verifier_timeout_share > 0.001 -> nothing runs, back to the coordinator"}
    (OUT / f"measure_s{s}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    log(f"s{s}: measure done: {json.dumps(out['estimate'])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--start-adapter", required=True)
    ap.add_argument("--device", default="cuda"); ap.add_argument("--steps", type=int, default=750)
    ap.add_argument("--limit-items", type=int, default=0); ap.add_argument("--limit-blind", type=int, default=0)
    ap.add_argument("--limit-train-gr", type=int, default=0); ap.add_argument("--budget", type=int, default=384)
    ap.add_argument("--unpinned", action="store_true", help="dry run only: a start adapter that is not a pinned GR adapter")
    ap.add_argument("--blind", default="blind_BF4.jsonl", help="dry runs only: another question file in place of the sealed set")
    ap.add_argument("--measure", type=int, default=0, help="timing smoke only (no result): N training questions, 20 steps")
    a = ap.parse_args()
    import ei_qwen as Q  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    dry = a.measure or a.blind != "blind_BF4.jsonl" or a.unpinned or a.limit_items or a.limit_blind or a.limit_train_gr or a.steps != 750 or a.budget != 384
    s = a.seed
    d = OUT / f"s{s}"
    d.mkdir(parents=True, exist_ok=True)
    log(f"s{s} start{' (DRY RUN, not a result)' if dry else ''}; python {sys.version.split()[0]}")
    bad = [ln.split()[1] for ln in (HERE / "code.sha256").read_text().splitlines() if sha(HERE / ln.split()[1]) != ln.split()[0]]
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    import clingo  # noqa: PLC0415
    if clingo.__version__ != CLINGO:
        log(f"ENV ERROR clingo {clingo.__version__}"); return
    start = Path(a.start_adapter)
    if not a.unpinned and sha(start / "adapter_model.safetensors") != PINS[s]:
        log(f"s{s}: SHA-MISMATCH of the start adapter"); return
    pool = jload(HERE / "train_BF4.jsonl")
    items = random.Random("ct-ei:train:B:sample").sample(pool, N_TRAIN)
    blind = [] if a.measure else jload(HERE / a.blind)  # the timing smoke never opens the blind set
    base = [(r["prompt"], r["target"]) for r in jload(HERE / "train_GR.jsonl")]
    if a.limit_items:
        items = items[:a.limit_items]
    if not a.measure:
        import ei_b_verify as BV  # noqa: PLC0415
        n0 = len(items)
        items = [it for it in items if BV.informative(it)]  # PREREG_CT_EI_B §4: the same training questions for every arm
        log(f"s{s}: {n0 - len(items)} of {n0} training questions uninformative (< {BV.N_INF} sets in {BV.INF_TRIES} draws), removed")
    if a.limit_blind:
        blind = blind[:a.limit_blind]
    if a.limit_train_gr:
        base = base[:a.limit_train_gr]
    by_id = {it["id"]: it for it in items}
    if a.measure:
        return measure(a, s, start, items[:a.measure], base, Q, V)
    stats = json.loads((d / "train_stats.json").read_text()) if (d / "train_stats.json").exists() else {}
    from transformers import AutoTokenizer  # noqa: PLC0415
    tok0 = AutoTokenizer.from_pretrained(Q.BASE, revision=Q.REV)

    def tok_len(t):
        return len(tok0(t, add_special_tokens=False)["input_ids"])

    def sample(name, adapter, tag):
        p = d / f"{name}.jsonl.gz"
        if p.exists():
            return jload(p)
        tok, model = Q.load(adapter, a.device)
        rows = Q.generate(tok, model, items, K, TEMP, tag, a.device, a.budget, greedy=False)
        del model
        jsave(p, rows)
        log(f"s{s}: sampled {name} ({len(rows)} questions x {K})")
        return rows

    def verdicts(name, samples, pv):
        p = d / f"{name}.jsonl.gz"
        if p.exists():
            return {r["id"]: r["accepted"] for r in jload(p)}
        out = []
        for r in samples:
            it, acc, seen = by_id[r["id"]], [], {}
            for x in r["samples"]:
                if x["budget_hit"]:
                    continue
                if x["text"] not in seen:
                    seen[x["text"]] = vinf(it, x["text"], pv)["accept"]
                if seen[x["text"]] and x["text"] not in acc:
                    acc.append(x["text"])
            out.append({"id": r["id"], "accepted": acc, "distinct": len({x["text"] for x in r["samples"]})})
        jsave(p, out)
        log(f"s{s}: verified {name}: {sum(1 for r in out if r['accepted'])} of {len(out)} questions with a hit; "
            f"verifier time-outs so far {pv.restarts} (a time-out is a refusal, ei_verifier.py:307)")
        return {r["id"]: r["accepted"] for r in out}

    def trained(name, rows, steps, tag):
        if name in stats and (d / name / "adapter").exists():
            return
        stats[name] = Q.train(start, rows, steps, tag, d / name, device=a.device, log=log)
        (d / "train_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8", newline="\n")

    with V.PersistentVerifier() as pv:
        s1 = sample("r1_samples", start, f"ct-ei:B:s{s}:r1")
        v1 = verdicts("r1_verdicts", s1, pv)
        if stopped():
            return
        kb1 = keep(tok_len, v1)
        trained("b1", base + [(by_id[q]["problem"], t) for q, ts in kb1.items() for t in ts], a.steps, f"ct-ei:B:s{s}:b1")
        nohit1 = {it["id"] for it in items if not v1.get(it["id"])}
        trained("c1", base + [(by_id[q]["problem"], t) for q, ts in kb1.items() for t in ts] + variant_rows(items, nohit1, f"s{s}:c1"),
                a.steps, f"ct-ei:B:s{s}:c1")
        if stopped():
            return
        v2b = verdicts("r2b_verdicts", sample("r2b_samples", d / "b1" / "adapter", f"ct-ei:B:s{s}:r2b"), pv)
        kb2 = keep(tok_len, v1, v2b)
        jsave(d / "kept_b.jsonl.gz", [{"id": q, "programs": ts} for q, ts in sorted(kb2.items())])
        trained("b2", base + [(by_id[q]["problem"], t) for q, ts in kb2.items() for t in ts], a.steps, f"ct-ei:B:s{s}:b2")
        if stopped():
            return
        v2c = verdicts("r2c_verdicts", sample("r2c_samples", d / "c1" / "adapter", f"ct-ei:B:s{s}:r2c"), pv)
        kc2 = keep(tok_len, v1, v2c)
        nohit2 = {it["id"] for it in items if it["id"] not in kc2}
        vr = variant_rows(items, nohit2, f"s{s}:c2")
        jsave(d / "kept_c.jsonl.gz", [{"id": q, "programs": ts} for q, ts in sorted(kc2.items())] +
              [{"id": "variant", "problem_and_program": list(r)} for r in vr])
        trained("c2", base + [(by_id[q]["problem"], t) for q, ts in kc2.items() for t in ts] + vr, a.steps, f"ct-ei:B:s{s}:c2")
    if stopped():
        return
    rows_a = base + [(it["problem"], it["G"]) for it in items]
    lengths_a = None
    for name, target in (("a_tot", stats["b1"]["trained_tokens"] + stats["b2"]["trained_tokens"]),
                         ("a_fin", stats["b2"]["trained_tokens"])):
        if name not in stats:
            lengths_a = lengths_a or Q.token_lengths(rows_a)
            steps_a, planned = Q.plan_steps(lengths_a, f"ct-ei:B:s{s}:a", target)
            log(f"s{s}: arm {name} gets {steps_a} steps for {planned} tokens (target {target})")
        else:
            steps_a = stats[name]["steps"]
        if stopped():
            return
        trained(name, rows_a, steps_a, f"ct-ei:B:s{s}:a")  # one seed tag for a_tot and a_fin: their first batches are equal
        if abs(stats[name]["trained_tokens"] - target) > 0.02 * target:
            log(f"s{s}: WARNING {name} token match off by more than 2 %: {stats[name]['trained_tokens']} vs {target}")
    sub_ids = {it["id"] for it in random.Random(f"ct-ei:B:pass8:s{s}").sample(blind, min(PASS_N, len(blind)))}
    adapters = {"start": start, "a_tot": d / "a_tot" / "adapter", "a_fin": d / "a_fin" / "adapter", "b": d / "b2" / "adapter",
                "c": d / "c2" / "adapter"}
    for arm in ARMS_EVAL:
        adapter = adapters[arm]
        p = d / f"eval_{arm}.jsonl.gz"
        if p.exists():
            continue
        if stopped():
            return
        tok, model = Q.load(adapter, a.device)
        g = Q.generate(tok, model, blind, 0, TEMP, "", a.device, a.budget, greedy=True)
        k8 = {r["id"]: r["samples"] for r in Q.generate(tok, model, [it for it in blind if it["id"] in sub_ids], K, TEMP,
                                                          f"ct-ei:B:s{s}:eval:{arm}", a.device, a.budget, greedy=False)}
        del model
        jsave(p, [{"id": r["id"], "greedy": r["greedy"], "samples": k8.get(r["id"], [])} for r in g])
        log(f"s{s}: evaluated {arm}")
    files = sorted(p for p in d.rglob("*") if p.is_file() and not p.name.endswith(".tmp") and "adapter" not in p.parts)
    (d / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(d).as_posix()}\n" for p in files), encoding="utf-8", newline="\n")
    (d / "SHA256SUMS_WEIGHTS").write_text("".join(f"{sha(p)}  {p.relative_to(d).as_posix()}\n" for p in sorted(d.rglob("adapter_model.safetensors"))),
                                          encoding="utf-8", newline="\n")
    (d / "DONE").write_text("done\n", encoding="utf-8", newline="\n")
    log(f"s{s}: done; SHA256SUMS written (adapters stay local, hashes in SHA256SUMS_WEIGHTS)")


if __name__ == "__main__":
    main()
