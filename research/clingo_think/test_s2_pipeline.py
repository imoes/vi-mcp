"""CPU test of s2.py without a model (needs clingo): data building at a small scale, the D-iter loop and the GR repair rounds with
fake generators. usage: python test_s2_pipeline.py OUTDIR   (exit 0 = pass)"""
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import s2
import s2_score as SC


def main():
    out = Path(sys.argv[1]); ok = True

    def fail(m):
        nonlocal ok
        ok = False; print("FAIL:", m)

    s2.N_TRAIN, s2.N_TEST, s2.N_REJ, s2.N_REP = 200, 30, 40, 40
    s2.cmd_data(SimpleNamespace(out=str(out), setting="mid", pilot=False))
    man = json.loads((out / "manifest.json").read_text())
    if man["rows_D"] != 200 or man["rows_G"] != 200 or man["rows_Diter"] < 230 or man["rows_GR"] < 230:
        fail(f"row counts {man}")
    items = {r["id"]: r for r in s2.rows(out / "train_items.jsonl")}
    for r in s2.rows(out / "train_Diter.jsonl"):
        if r["id"].endswith("-rej"):
            m = re.search(r"Rejected: (.*) \(", r["prompt"])
            if not m:
                fail("rejection row without Rejected line"); break
    reps = [r for r in s2.rows(out / "train_GR.jsonl") if r["id"].endswith("-rep")]
    if not reps or not all("Report: " in r["prompt"] for r in reps):
        fail("repair rows without report")
    print("example GR report:", reps[0]["prompt"].split("Report: ")[1][:160])
    test = s2.rows(out / "testD7.jsonl")
    gold = {it["problem"]: it for it in test}

    def oracle(prompts):  # gold next line for the D-iter prompt format
        res = []
        for p in prompts:
            prob, steps = p.split("\nSteps:\n")
            acc = [l for l in steps.splitlines() if l and not l.startswith("Rejected:")]
            res.append((gold[prob]["D"].splitlines()[len(acc)], False))
        return res
    calls = {"n": 0}

    def flaky(prompts):  # the first call per item is a corrupted step, then gold
        res = []
        for p, (g, h) in zip(prompts, oracle(prompts)):
            if "Rejected:" not in p and p.endswith("Steps:\n"):
                res.append((s2.corrupt_step(g, __import__("random").Random(1)) or g, False))
            else:
                res.append((g, h))
        return res

    def bad(prompts):
        return [("use s10: p1(e1,e2) ⇒ s10(e1,e2)", False) for _ in prompts]
    for name, gen, expect_valid in (("oracle", oracle, True), ("flaky", flaky, True), ("bad", bad, False)):
        recs = [{"id": it["id"]} for it in test]
        s2.run_diter(test, recs, gen)
        v = sum(r["valid"] for r in recs)
        print(f"D-iter {name}: valid {v}/{len(recs)}, mean calls {sum(r['calls'] for r in recs) / len(recs):.1f}, "
              f"rejections {sum(r['rejections'] for r in recs)}")
        if expect_valid and v != len(recs):
            fail(f"D-iter {name} not all valid")
        if not expect_valid and v != 0:
            fail(f"D-iter {name} valid > 0")
    # repair: first tries are mutated programs; the fake model returns the gold program on any repair prompt
    import random
    rnd = random.Random(5)
    recs = []
    for it in test:
        w = s2.mutate_program(it, rnd) or it["G"]
        recs.append({"id": it["id"], "gen": w, "report": SC.report(it, w)})
    probs = {it["problem"]: it for it in test}

    def fixer(prompts):
        return [(probs[p.split("\nProgram:\n")[0]]["G"], False) for p in prompts]
    for cond in ("info", "perm"):
        s2.repair(test, recs, cond, fixer, "testD7")
    flagged = sum(1 for r in recs if s2.flagged(r["report"]))
    print(f"repair: first try flagged {flagged}/{len(recs)}; info solved {sum(r['info'] for r in recs)}, "
          f"perm solved {sum(r['perm'] for r in recs)} (a fixer that ignores the report solves both)")
    if sum(r["info"] for r in recs) < flagged:
        fail("repair with a perfect fixer does not solve the flagged items")
    print("PASS" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
