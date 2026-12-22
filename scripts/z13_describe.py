"""Z13 descriptive analysis (PREREG_Z13 §6 "Descriptive"). Written AFTER the freeze (59ae30d) and therefore not in
PREREG_Z13.sha256: it only computes arms and comparisons §6 already defines; no hypothesis is decided here (that is
z13_score.py, frozen). Counts only, no names.

  python3 scripts/z13_describe.py --questions Q --searches S --kb KB --z Z.jsonl [--u U.jsonl] --out OUT.json

  O4 / Oall   oracle goal goal(rel, host_of(vm short)) on the K = 4 / all placed candidates, per question
  F           oracle goal on the facts of ALL inventory pages (full-store ceiling; contradictions in the store)
  O4 − Z4     translation loss, paired (exact McNemar); Z4 = O4 per question where the goal is right
  Zall − Z4   does more context help, paired
  F − Oall    retrieval loss
  latency     per model call: median, p95, max, number of calls > 30 s; clingo ground/solve max
"""
import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

from z13_feasibility import place
from z13_score import mcnemar
from z13_solve import Kb, reference, score, solve


def paired(x, y):
    b = sum(1 for i in x if x[i] and not y[i])
    c = sum(1 for i in x if y[i] and not x[i])
    return {"first_only": b, "second_only": c, "mcnemar_p": mcnemar(b, c), "first": sum(x.values()), "second": sum(y.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("questions", "searches", "kb", "z", "out"):
        ap.add_argument("--" + x, required=True)
    ap.add_argument("--u")
    a = ap.parse_args(argv)
    kb = Kb(a.kb)
    qs = {r["id"]: r for r in map(json.loads, open(a.questions))}
    srch = {r["id"]: r for r in map(json.loads, open(a.searches)) if r.get("valid")}
    z = {r["id"]: r for r in map(json.loads, open(a.z)) if r.get("valid") and r.get("ref_n", 0) > 0}
    all_facts = kb.facts(list(kb.host_of))
    o4, oall, f, z4, zall, same = {}, {}, {}, {}, {}, Counter()
    fstates = Counter()
    for i, r in z.items():
        q = qs[i]
        on = place(srch[i]["ranked"], srch[i]["plan"])
        ref = reference(kb, q["node"], q["relation"])
        goal = (q["relation"], "host_of", q["vm"].split(".")[0])
        s4, sall = solve(kb.facts(on[:4]), goal), solve(kb.facts(on), goal)
        sf = solve(all_facts, goal)
        fstates[score(sf, ref)] += 1
        o4[i], oall[i], f[i] = score(s4, ref) == "right", score(sall, ref) == "right", score(sf, ref) == "right"
        z4[i], zall[i] = r["k4"]["score"] == "right", r["all"]["score"] == "right"
        if r["goal_right"]:
            same["goal_right"] += 1
            same["z4_state_equals_o4"] += r["k4"]["state"] == s4["state"] and r["k4"]["score"] == score(s4, ref)
    lat = {}
    for arm, path in (("z", a.z), ("u", a.u)):
        if not path:
            continue
        t = [x["s"] for r in map(json.loads, open(path)) for x in r.get("rounds", [])]
        st = [r[c]["stats"] for r in map(json.loads, open(path)) for c in ("k4", "all") if r.get(c, {}).get("stats")]
        lat[arm] = {"calls": len(t), "median_s": statistics.median(t), "p95_s": sorted(t)[int(0.95 * (len(t) - 1))],
                    "max_s": max(t), "calls_over_30s": sum(1 for x in t if x > 30), "calls_over_30s_values": sorted(x for x in t if x > 30),
                    "clingo_ground_max_s": max((s["ground_s"] for s in st), default=None),
                    "clingo_solve_max_s": max((s["solve_s"] for s in st), default=None),
                    "facts_max": max((s["facts"] for s in st), default=None)}
    out = {"n": len(z), "F_states": dict(fstates), "F_facts": len(all_facts),
           "O4_vs_Z4": paired(o4, z4), "Zall_vs_Z4": paired(zall, z4), "F_vs_Oall": paired(f, oall), "Oall_vs_O4": paired(oall, o4),
           "goal_right_rows": dict(same), "latency": lat}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
