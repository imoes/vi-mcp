"""DEVELOPMENT score (g8h is development material; post hoc there; decides nothing): the teacher library against plain binder-G2.

Arms over seeds 0-9 (CENSOR 15,100; G = gp2 U via score_portfolio.gval):
  TB    the registered arm: the teacher's first verified index, else 8 + binder-G2 evals
  TL    the teacher's first verified index, else 8 + evals of binder-G2 with the teacher library (z2/run_tl_dev.sh results)
Prints the Z2-style count (task median < G median) of both, the tasks where they differ, the TL pairs solved that TB did not and
vice versa, and the helpers' effect (TL evals minus TB evals) on pairs both solve. A missing TL file counts as CENSOR and is listed.
usage: explore_tl_dev.py TEACHER.jsonl TB_DIR TL_DIR GP2_DIR
"""
import collections
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "binder_g"))
from score_portfolio import CENSOR, gval  # noqa: E402

K, SEEDS = 8, range(10)


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def main(tj, tb, tl, g2):
    by = collections.defaultdict(list)
    for line in open(tj):
        r = json.loads(line); by[(r["task"], r["seed"])].append(r)
    tasks = sorted({t for t, _ in by})
    val = {a: {} for a in ("TB", "TL", "G")}
    missing, gained, lost, delta = [], [], [], []
    for t in tasks:
        for s in SEEDS:
            rs = sorted(by[(t, s)], key=lambda r: r["sample"])
            first = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
            val["G"][(t, s)] = gval(load(os.path.join(g2, f"{t}_{s}_U.json")))
            if first is not None:
                val["TB"][(t, s)] = val["TL"][(t, s)] = first
                continue
            b, l = load(os.path.join(tb, f"{t}_{s}.json")), load(os.path.join(tl, f"{t}_{s}.json"))
            if l is None:
                missing.append(f"{t} {s}")
            vb = K + b["evals"] if b and b.get("solved") and K + b["evals"] < CENSOR else CENSOR
            vl = K + l["evals"] if l and l.get("solved") and K + l["evals"] < CENSOR else CENSOR
            val["TB"][(t, s)], val["TL"][(t, s)] = vb, vl
            if vl < CENSOR <= vb:
                gained.append([t, s, vl])
            if vb < CENSOR <= vl:
                lost.append([t, s, vb])
            if vb < CENSOR and vl < CENSOR:
                delta.append(vl - vb)
    med = {a: {t: st.median(v[(t, s)] for s in SEEDS) for t in tasks} for a, v in val.items()}
    count = {a: sum(med[a][t] < med["G"][t] for t in tasks) for a in ("TB", "TL")}
    differ = {t: [med["G"][t], med["TB"][t], med["TL"][t]] for t in tasks if med["TB"][t] != med["TL"][t]}
    out = {"count_vs_G": count, "tasks_where_TB_TL_differ (G, TB, TL)": differ, "pairs_gained": gained, "pairs_lost": lost,
           "both_solved_delta_evals": {"n": len(delta), "median": st.median(delta) if delta else None,
                                       "fewer": sum(d < 0 for d in delta), "more": sum(d > 0 for d in delta)},
           "missing_TL": missing}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:5])
