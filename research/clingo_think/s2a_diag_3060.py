"""A2-cal DIAGNOSTIC for the RTX 3060 (UNSCORED, no training; coordinator's go 28.11.2026). Why D-iter is rejected at step 1:
in A2-cal, 297-300 of 300 D-iter items per set failed with 3 rejections at the first step (the stored "gen" holds only ACCEPTED
lines, s2.run_diter). The rejected lines were not stored. This script re-evaluates the saved A2-cal checkpoints and records them.

Runs from the repo's ct-s2a-diag/ dir, next to ct-s2a-cal/ (whose code, data and runs/ it reads, unchanged):
1. checks the sha256 of the A2-cal code it imports (../ct-s2a-cal/code.sha256), of calI.jsonl (../ct-s2a-cal/data/
   DATA_S2ACAL.sha256) and of its own data (data/DATA_S2ADIAG.sha256: train100.jsonl = 100 TRAINING items of A2-cal whose
   D-iter training row is the first step, i.e. in sample);
2. for each of the 8 A2-cal models (../ct-s2a-cal/runs/<arm>_k<5|20>_s<90|91>/<arm>_s<seed>.final.pt) and the sets calI100
   (the first 100 calI items, held out) and train100 (in sample):
   - D-iter: the harness of s2a_eval (s2.run_diter, the same greedy generate and budget), with every call's raw output logged,
     then each call's check_step reason recomputed in call order;
   - D: the whole greedy generation, the first step line and its check_step reason;
   - both: teacher-forced NLL (mean per token, nats) of the gold first step line given the arm's first-call prompt, and whether
     greedy argmax reproduces it token for token (and the first token where it does not);
3. writes results/ct-s2a-diag-3060/<model>.json.gz, SHA256SUMS and the log, commits and pushes (pull --rebase first).
Log: ct-s2a-diag/run_ct_s2a_diag.log (UTC). Separates "the model writes wrong steps" (both sets fail) from "the model does not
generalise" (in sample right, held out wrong) and from a format mismatch (in sample wrong although the training loss is low).

usage (detached, as the A2-cal runner): python s2a_diag_3060.py [--device cuda|cpu] [--no-push]"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAL = HERE.parent / "ct-s2a-cal"
RES = HERE.parent / "results" / "ct-s2a-diag-3060"
LOG = HERE / "run_ct_s2a_diag.log"
MODELS = [f"{arm}_k{k}_s{s}" for s in (90, 91) for k in (5, 20) for arm in ("D", "Diter")]
IMPORTED = ("s2.py", "s2_score.py", "s1a_common.py", "s1a_train.py", "s2a_eval.py", "gpt.py", "ct_s0.py", "z3q.py")


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(listfile, base, names=None):
    bad = []
    for line in Path(listfile).read_text().splitlines():
        h, name = line.split()
        if names is not None and name not in names:
            continue
        if not (base / name).exists() or sha(base / name) != h:
            bad.append(name)
    return bad


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE.parent, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda"); ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--kit", default="", help="dir with the code, data/ and runs/ (default ../ct-s2a-cal)")
    ap.add_argument("--data-sha", default="DATA_S2ACAL.sha256", help="sha file in <kit>/data that lists calI.jsonl")
    ap.add_argument("--train100", default="", help="in-sample items (default data/train100.jsonl next to this script)")
    ap.add_argument("--models", default="", help="comma list of run names (default: the 8 A2-cal models)")
    ap.add_argument("--res", default="", help="output dir (default ../results/ct-s2a-diag-3060)")
    ap.add_argument("--own-sha", default="", help="sha file for the in-sample data (default data/DATA_S2ADIAG.sha256 here)")
    a = ap.parse_args()
    global CAL, RES, LOG
    CAL = Path(a.kit).resolve() if a.kit else CAL
    RES = Path(a.res).resolve() if a.res else RES
    LOG = RES / "run_ct_s2a_diag.log" if a.res else LOG
    RES.mkdir(parents=True, exist_ok=True)
    models = a.models.split(",") if a.models else MODELS
    t100 = Path(a.train100) if a.train100 else HERE / "data" / "train100.jsonl"
    log(f"start diag (device {a.device}, {a.n} items per set, kit {CAL.name}, models {','.join(models)})")
    bad = check(CAL / "code.sha256", CAL, IMPORTED)
    if bad:
        log(f"HASH-MISMATCH code {bad}"); sys.exit(1)
    for z in (HERE / "data").glob("*.jsonl.gz"):
        with gzip.open(z, "rb") as fi, open(z.with_suffix(""), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    own = Path(a.own_sha) if a.own_sha else HERE / "data" / "DATA_S2ADIAG.sha256"
    bad = check(CAL / "data" / a.data_sha, CAL / "data", ("calI.jsonl", "calT7.jsonl")) + check(own, own.parent, (t100.name,))
    if bad:
        log(f"HASH-MISMATCH data {bad}"); sys.exit(1)
    sys.path.insert(0, str(CAL))
    import torch  # noqa: PLC0415
    import gpt  # noqa: PLC0415
    import s2  # noqa: PLC0415
    import s2_score as SC  # noqa: PLC0415
    from s1a_common import detok  # noqa: PLC0415
    from s1a_train import load, tokens  # noqa: PLC0415

    sets = {"calI100": load(CAL / "data" / "calI.jsonl")[:a.n], "train100": load(t100)[:a.n]}
    files = [load(CAL / "data" / f"{sp}.jsonl") for sp in ("calI", "calT7")]  # the budget of s2a_eval: every test file
    dev = torch.device(a.device)
    BOS, EOS, SEP = 1, 2, 4
    RES.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name in models:
        arm, seed = name.split("_")[0], name.split("_s")[-1]
        ck_path = CAL / "runs" / name / f"{arm}_s{seed}.final.pt"
        if not ck_path.exists():
            log(f"MISSING {ck_path.relative_to(HERE.parent)}; skipped"); summary[name] = "missing"; continue
        t0 = time.time()
        ck = torch.load(ck_path, map_location="cpu", weights_only=False)
        vocab, cfg = ck["vocab"], ck["cfg"]
        ix = {t: i for i, t in enumerate(vocab)}
        model = gpt.GPT(len(vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(dev)
        model.load_state_dict(ck["model"]); model.eval()
        if arm == "D":
            gold_max = max(len(tokens(it["D"])) + 1 for f in files for it in f)
        else:
            gold_max = max(len(tokens(l)) + 1 for f in files for it in f for l in it["D"].splitlines())
        max_new = 2 * max(ck["max_target"], gold_max)  # as s2a_eval.py

        def enc(s):
            return [BOS] + [ix.get(t, 3) for t in tokens(s)] + [SEP]

        calls = collections.defaultdict(list)

        @torch.no_grad()
        def generate(prompts):
            ids = [enc(p) for p in prompts]
            order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
            res = [None] * len(ids)
            for b in range(0, len(ids), 32):
                idxs = order[b:b + 32]
                for i, g in zip(idxs, gpt.greedy(model, [ids[i] for i in idxs], EOS, max_new)):
                    hit = len(g) >= max_new
                    g = [t for t in g if t != EOS]
                    res[i] = (detok([vocab[t] for t in g]), hit)
            for p, (text, hit) in zip(prompts, res):
                calls[p.split("\nSteps:\n", 1)[0]].append({"prompt_tail": p.split("\nSteps:\n", 1)[-1], "raw": text, "hit": hit})
            return res

        @torch.no_grad()
        def teacher_forced(prompt, target):
            p = enc(prompt); q = [ix.get(t, 3) for t in tokens(target)] + ([EOS] if arm == "Diter" else [])
            x = torch.tensor([p + q], device=dev)
            L = x.shape[1]
            lg = model(x, torch.arange(L, device=dev)[None], torch.ones(1, L, dtype=torch.bool, device=dev))
            lp = torch.log_softmax(lg[0, len(p) - 1:L - 1].float(), -1)
            tq = torch.tensor(q, device=dev)
            nll = -lp.gather(1, tq[:, None])[:, 0]
            am = lp.argmax(-1)
            miss = (am != tq).nonzero()
            first = None if len(miss) == 0 else int(miss[0])
            return {"nll": round(float(nll.mean()), 4), "exact": first is None,
                    "first_miss": None if first is None else {"pos": first, "gold": vocab[q[first]], "argmax": vocab[int(am[first])]}}

        out = {"model": name, "max_new": max_new, "sets": {}}
        summary[name] = {}
        for sname, items in sets.items():
            calls.clear()
            recs = [{"id": it["id"], "depth": it["depth"]} for it in items]
            gold1 = [it["D"].splitlines()[0] for it in items]
            if arm == "Diter":
                s2.run_diter(items, recs, generate)
                for r, it in zip(recs, items):
                    cl = SC.gold_clauses(it["G"]); facts = {(p, x) for _n, p, x in (SC.lits(f)[0] for f in it["facts"])}
                    known = set(facts); log_c = []
                    for c in calls[it["problem"]]:
                        t = c["raw"].strip(); line = t.splitlines()[0].strip() if t else ""
                        if not line or line.startswith("answer:"):
                            log_c.append({**c, "line": line, "ok": None, "why": "empty" if not line else "answer line"}); continue
                        ok, why, con = SC.check_step(cl, facts, known, line)
                        if ok:
                            known.add(con)
                        log_c.append({**c, "line": line, "ok": ok, "why": why})
                    r["calls_log"] = log_c
                    r["first_line"] = log_c[0]["line"] if log_c else ""
                    r["first_ok"] = bool(log_c and log_c[0]["ok"])
                    r["first_why"] = log_c[0]["why"] if log_c else "no call"
                prompts = [s2.diter_prompt(it["problem"], []) for it in items]
            else:
                for r, it, (text, hit) in zip(recs, items, generate([it["problem"] for it in items])):
                    cl = SC.gold_clauses(it["G"]); facts = {(p, x) for _n, p, x in (SC.lits(f)[0] for f in it["facts"])}
                    lines = [l for l in text.splitlines() if SC.STEP.match(l.strip())]
                    ok, why, _c = SC.check_step(cl, facts, set(facts), lines[0]) if lines else (False, "no step line", None)
                    c = SC.check_trace(it, text)  # whole-trace scoring as s2a_eval (missing in the first diag, b9355ec)
                    r.update(gen=text, budget_hit=hit, first_line=lines[0] if lines else "", first_ok=ok, first_why=why,
                             valid=(not hit) and c["valid"], answer_ok=(not hit) and c["answer_ok"])
                prompts = [it["problem"] for it in items]
            for r, pr, g, it in zip(recs, prompts, gold1, items):
                r["gold_first"] = g
                r["same_as_gold"] = r["first_line"].replace(" ", "") == g.replace(" ", "")
                r["tf"] = teacher_forced(pr, g)
            n = len(recs)
            why = collections.Counter("ok" if r["first_ok"] else re.sub(r"[a-z]+\d*\([^)]*\)|\b[spq]\d+\b", "X", r["first_why"])
                                      for r in recs)
            s = {"n": n, "first_ok": sum(r["first_ok"] for r in recs), "first_same_as_gold": sum(r["same_as_gold"] for r in recs),
                 "tf_exact": sum(r["tf"]["exact"] for r in recs), "tf_nll_mean": round(sum(r["tf"]["nll"] for r in recs) / n, 4),
                 "first_why": why.most_common(8), "valid": sum(1 for r in recs if r.get("valid"))}
            out["sets"][sname] = {"summary": s, "items": recs}
            summary[name][sname] = s
            log(f"{name} {sname} {json.dumps(s)}")
        out["seconds"] = round(time.time() - t0, 1)
        with open(RES / f"{name}.json.gz", "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fo:
            fo.write(json.dumps(out).encode("utf-8"))
        del model; torch.cuda.empty_cache() if a.device == "cuda" else None
    (RES / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    if LOG.resolve() != (RES / "run_ct_s2a_diag.log").resolve():  # with --res the log is already there
        shutil.copy(LOG, RES / "run_ct_s2a_diag.log")
    outs = sorted(p for p in RES.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (RES / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.name}\n" for p in outs), newline="\n")
    log("diag done")
    if a.no_push:
        return
    git("add", str(RES)); git("commit", "-m", "ct-s2a-diag-3060: done")
    for _ in range(3):
        git("pull", "--rebase")
        r = git("push")
        if r.returncode == 0:
            log("pushed"); return
    log(f"PUSH FAILED: {r.stderr.strip()[:300]}")


if __name__ == "__main__":
    main()
