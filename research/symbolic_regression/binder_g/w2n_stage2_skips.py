"""Exploratory, post hoc (written after the stage 2 result and its recount; decides nothing): where do P's skips go?

Question from the coordinating session: why does a sound prune that skips about 42 % (p1, the scorer's pooled share) buy only about
8 % fewer evaluations (median P/B 0.916)? This script splits the pooled skipped share by run and by run length.
It reads only stage 2 result files of arms b and p (blind_z2b, seeds as run).
  - pooled skipped share over solved and over unsolved P runs;
  - on the pairs where both B and P solved: per pair P.evals/B.evals, P.skipped/B.evals, (P.evals + P.skipped)/B.evals;
  - the same by tercile of B's evaluation count; the share of all skips that the longest runs hold.
usage: w2n_stage2_skips.py OUT
"""
import glob
import json
import os
import statistics as st
import sys


def load(p):
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def main(out):
    pooled = {"solved": [0, 0, 0], "unsolved": [0, 0, 0]}
    rows = []
    for f in sorted(glob.glob(os.path.join(out, "p", "z2b", "z2b_*_[0-9].json"))):
        p = load(f)
        sk = p.get("w2n", {}).get("skipped", {})
        nsk = sum(sk.values())
        k = "solved" if p.get("solved") else "unsolved"
        pooled[k][0] += 1
        pooled[k][1] += p["evals"]
        pooled[k][2] += nsk
        b = load(f.replace(os.sep + "p" + os.sep, os.sep + "b" + os.sep))
        if b and b.get("solved") and p.get("solved"):
            rows.append({"b": b["evals"], "p": p["evals"], "sk": nsk, "by": sk,
                         "same": b.get("accepted") == p.get("accepted")})
    res = {"pooled": {k: {"runs": v[0], "evals": v[1], "skipped": v[2],
                          "skipped_share": round(v[2] / (v[1] + v[2]), 4) if v[1] + v[2] else None}
                      for k, v in pooled.items()}}
    n = len(rows)
    res["both_solved"] = {
        "pairs": n, "same_accepted": sum(r["same"] for r in rows),
        "median_P_over_B": round(st.median(r["p"] / r["b"] for r in rows), 4),
        "median_skipped_over_B": round(st.median(r["sk"] / r["b"] for r in rows), 4),
        "median_seen_over_B": round(st.median((r["p"] + r["sk"]) / r["b"] for r in rows), 4),
        "runs_without_skips": sum(1 for r in rows if r["sk"] == 0),
    }
    rows.sort(key=lambda r: r["b"])
    terc = []
    for i in range(3):
        g = rows[i * n // 3:(i + 1) * n // 3]
        terc.append({"B_evals_min": g[0]["b"], "B_evals_max": g[-1]["b"], "pairs": len(g),
                     "median_skip_fraction": round(st.median(r["sk"] / (r["p"] + r["sk"]) for r in g), 4),
                     "median_P_over_B": round(st.median(r["p"] / r["b"] for r in g), 4),
                     "skips": sum(r["sk"] for r in g)})
    res["terciles_by_B_evals"] = terc
    tot = sum(r["sk"] for r in rows)
    top = sorted((r["sk"] for r in rows), reverse=True)
    res["skip_concentration"] = {"total_skips": tot,
                                 "share_top_10pct_runs": round(sum(top[:n // 10]) / tot, 4) if tot else None,
                                 "share_top_5_runs": round(sum(top[:5]) / tot, 4) if tot else None}
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
