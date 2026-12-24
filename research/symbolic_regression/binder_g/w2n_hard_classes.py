"""Descriptive items per class for PREREG_Z2_W2N_HARD, after unsealing (§7.3). Decides nothing.

Written after the read-out and after the coordinating session's recount PASS (2026-12-24). It is w2n_stage2_classes.py with the
set name as an argument (that script has "z2b" fixed and stays as it ran), plus the stratum of §2.4 per class from hard.json.
It reads:
  SCORE    OUT/score_all.json from the frozen w2n_score.py (task medians per arm, seeds 0-9)
  HARD     OUT/hard.json from the frozen w2n_hard_score.py (class values on seeds 10-14, N, the primary stratum)
  CLASSES  the unsealed class file (task -> class, features)
  OUT      the run directory (b/<set>, p/<set> run files)
  GDIR     the gp2 U directory (runs/<task>_<seed>_U.json)
  SET      the set name in the output paths
Per class (1..6 and "free"): tasks, coverage per arm, pairs solved per arm, result files per binder arm, P below/above B on
co-covered tasks and the median P/B there, the skipped share per prune in P, and from hard.json: stratum tasks (class value >= N),
stratum tasks both arms cover (in S), P below/above B in S, stratum tasks B covers and P does not and the reverse.
Over all pairs where both B and P have a result file: same accepted clauses and same program as B. A missing file is CENSOR.
usage: w2n_hard_classes.py SCORE HARD CLASSES OUT GDIR SET OUT_JSON
"""
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2n_score import CENSOR, SEEDS, bval, gval, load  # noqa: E402


def main(score_p, hard_p, classes_p, out, gdir, set_name, dst):
    with open(score_p) as f:
        s0 = json.load(f)["sets"][0]
    with open(hard_p) as f:
        hard = json.load(f)
    with open(classes_p) as f:
        cls = json.load(f)
    med = s0["task_medians"]
    tasks = sorted(med["B"])
    assert sorted(cls) == tasks, "class file and scored tasks differ"
    assert sorted(hard["class_values"]) == tasks, "hard.json and scored tasks differ"
    n_thr, cval = hard["N"], hard["class_values"]
    groups = {}
    for t in tasks:
        groups.setdefault(str(cls[t]["class"]), []).append(t)
    res, same_acc, same_prog, both_files = {}, 0, 0, 0
    for c in sorted(groups, key=lambda k: (not k.isdigit(), k)):
        ts = groups[c]
        row = {"tasks": len(ts), "coverage": {}, "pairs_solved": {"B": 0, "P": 0, "G": 0}, "files": {"B": 0, "P": 0},
               "skipped": {"p1": 0, "p2": 0, "p3": 0}, "p_evals": 0}
        for arm in ("B", "P", "G"):
            row["coverage"][arm] = sum(1 for t in ts if med[arm][t] < CENSOR)
        both = [t for t in ts if med["P"][t] < CENSOR and med["B"][t] < CENSOR]
        row["co_covered_PB"] = len(both)
        row["P_below_B"] = sum(1 for t in both if med["P"][t] < med["B"][t])
        row["P_above_B"] = sum(1 for t in both if med["P"][t] > med["B"][t])
        row["median_ratio_P_over_B"] = round(st.median(med["P"][t] / med["B"][t] for t in both), 4) if both else None
        row["harm"] = [t for t in ts if med["P"][t] > med["B"][t]]
        stratum = [t for t in ts if cval[t] >= n_thr]
        in_s = [t for t in stratum if t in both]
        row["stratum"] = {
            "tasks": stratum, "in_S": in_s,
            "P_below_B": sum(1 for t in in_s if med["P"][t] < med["B"][t]),
            "P_above_B": sum(1 for t in in_s if med["P"][t] > med["B"][t]),
            "ratios": {t: round(med["P"][t] / med["B"][t], 4) for t in in_s},
            "B_covers_P_not": [t for t in stratum if med["B"][t] < CENSOR <= med["P"][t]],
            "P_covers_B_not": [t for t in stratum if med["P"][t] < CENSOR <= med["B"][t]],
        }
        for t in ts:
            for sd in SEEDS:
                rb = load(os.path.join(out, "b", set_name, f"{t}_{sd}.json"))
                rp = load(os.path.join(out, "p", set_name, f"{t}_{sd}.json"))
                g = load(os.path.join(gdir, "runs", f"{t}_{sd}_U.json"))
                for arm, r in (("B", rb), ("P", rp)):
                    if r is not None:
                        row["files"][arm] += 1
                    if bval(r) < CENSOR:
                        row["pairs_solved"][arm] += 1
                if gval(g) < CENSOR:
                    row["pairs_solved"]["G"] += 1
                if rp is not None:
                    row["p_evals"] += rp.get("evals", 0)
                    for k in row["skipped"]:
                        row["skipped"][k] += rp.get("w2n", {}).get("skipped", {}).get(k, 0)
                if rb is not None and rp is not None:
                    both_files += 1
                    same_acc += rb.get("accepted") == rp.get("accepted")
                    same_prog += rb.get("program") == rp.get("program")
        tot = row["p_evals"] + sum(row["skipped"].values())
        row["skipped_share"] = {k: (round(v / tot, 4) if tot else None) for k, v in row["skipped"].items()}
        del row["skipped"], row["p_evals"]
        res[c] = row
    doc = {"classes": res, "features": {t: cls[t]["features"] for t in tasks},
           "same_as_B": {"pairs_with_both_files": both_files, "same_accepted": same_acc, "same_program": same_prog,
                         "share_same_accepted": round(same_acc / both_files, 4) if both_files else None}}
    with open(dst, "w") as f:
        json.dump(doc, f, indent=1)
    for c, r in res.items():
        print(c, json.dumps({k: v for k, v in r.items() if k != "stratum"}), json.dumps(r["stratum"]))
    print(json.dumps(doc["same_as_B"]))


if __name__ == "__main__":
    main(*sys.argv[1:8])
