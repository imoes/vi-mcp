"""EXPLORATORY feasibility bound for Z2 (docs/RESEARCH_Z2_2026-12-01.md), from existing files only; no job runs.
On g8e (a DEVELOPMENT set by now: binder-G2 and T1 were run on it), estimate per task the evaluations of
  'teacher first, then plain binder': the median of a geometric draw with p = the task's verified share of T1 arm N
  (8 samples, qwen3.8, thinking off), i.e. ceil(ln 0.5 / ln(1 - p)) (1 if p = 1); if p = 0 or that median exceeds 8,
  8 + binder-G2's task median (RESULT_G8E.json), unsolved if the binder's median is CENSOR 15,100;
and compare with gp2 U's task median (RESULT_G8E.json): fewer / tie / more / unsolved.
Each teacher sample counts as one evaluation; the teacher's inference cost is NOT counted (Z2 counts evaluations only).
usage: python feasibility_teacher_first.py T1_ROWS.jsonl RESULT_G8E.json
"""
import json
import math
import sys
from collections import Counter, defaultdict


def main(rows_path, result_path):
    res = json.load(open(result_path))["per_task"]
    by = defaultdict(list)
    for line in open(rows_path):
        r = json.loads(line)
        if r["arm"] == "N":
            by[r["task"]].append(r)
    rows = {}
    for t, v in sorted(res.items()):
        s = by.get(t, [])
        p = sum(1 for r in s if r.get("verified")) / len(s) if s else 0.0
        te = 1 if p >= 1 else (math.ceil(math.log(0.5) / math.log(1 - p)) if p > 0 else None)
        g, b = v["gp2"], v["binder"]
        tot = te if te is not None and te <= 8 else (8 + b if b < 15100 else None)
        c = "unsolved" if tot is None else ("fewer" if tot < g else ("tie" if tot == g else "more"))
        rows[t] = {"kind": v["kind"], "gp2_median": g, "binder_median": b, "teacher_verified_share": round(p, 4),
                   "teacher_median_evals": te, "combined_evals": tot, "class": c}
    cnt = Counter(r["class"] for r in rows.values())
    print(json.dumps({"label": "exploratory feasibility bound on a development set; not a test",
                      "classes": dict(cnt), "fewer_by_kind": {k: sum(1 for r in rows.values() if r["kind"] == k
                                                                     and r["class"] == "fewer") for k in "abc"},
                      "gp2_median_at_most_1": sum(1 for r in rows.values() if r["gp2_median"] <= 1),
                      "rows": rows}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:3])
