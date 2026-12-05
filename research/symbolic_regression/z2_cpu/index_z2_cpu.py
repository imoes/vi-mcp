"""Per-run index of the Z2-HY CPU arms run on g8h (PREREG_Z2_HY, sr-binder 4b82cb1e): gp2 U (arm G) and the binder-G2 part of TB.
Reads the raw result JSON files (copied from the runner's output directories; not committed, about 3.5 MB) and writes one TSV row per
(arm, task, seed) with solved, value and seconds, plus a summary on stdout.
  value, gp2 U: first_solution.evals if solved, else CENSOR 15,100 (binder_g/score_portfolio.gval)
  value, TB:    the binder's "value" if solved, else CENSOR. This is the binder part only; the teacher (T) has not run, so the arm's
                registered value (T's index, or 8 + binder evals) is not computed here.
A (task, seed) without a result file is listed as censored; exits.txt gives the reason.
usage: python index_z2_cpu.py GP2U_DIR TB_DIR OUT.tsv
"""
import glob
import json
import os
import sys
from collections import Counter

CENSOR = 15100


def rows(arm, d):
    pat = "*_U.json" if arm == "gp2U" else "*.json"
    for f in sorted(glob.glob(os.path.join(d, pat))):
        r = json.load(open(f))
        if arm == "gp2U":
            fs = r.get("first_solution")
            val = fs["evals"] if r.get("solved") and fs else CENSOR
            sec = r.get("seconds_total", r.get("seconds"))
        else:
            val = r["value"] if r.get("solved") else CENSOR
            sec = r.get("seconds")
        yield arm, r["task"], r["seed"], bool(r.get("solved")), val, sec


def main(gp2_dir, tb_dir, out):
    allrows = list(rows("gp2U", gp2_dir)) + list(rows("TB", tb_dir))
    with open(out, "w", newline="\n") as f:
        f.write("arm\ttask\tseed\tsolved\tvalue\tseconds\n")
        for a, t, s, ok, v, sec in sorted(allrows):
            f.write(f"{a}\t{t}\t{s}\t{int(ok)}\t{v}\t{sec}\n")
    summary = {}
    for arm in ("gp2U", "TB"):
        rs = [r for r in allrows if r[0] == arm]
        tasks = sorted({r[1] for r in rs})
        have = {(r[1], r[2]) for r in rs}
        missing = sorted((t, s) for t in tasks for s in range(10) if (t, s) not in have)
        summary[arm] = {"result_files": len(rs), "solved": sum(r[3] for r in rs), "tasks": len(tasks),
                        "seeds": sorted({r[2] for r in rs}), "hours": round(sum(r[5] for r in rs) / 3600, 2),
                        "missing_task_seed": [f"{t} s{s}" for t, s in missing],
                        "unsolved_per_task": dict(sorted(Counter(r[1] for r in rs if not r[3]).items()))}
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:4])
