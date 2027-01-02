"""Side facts of the L3 development run (not part of the gate, plan section 4 and the coordinator's end-of-run list).

1. W2 side median: per set and arm, the median wall seconds over the runs the gate scorer counted (the "seconds" field of
   each file in SCORE_OUT/in/<arm>_<set>/) plus 3,600 s for every wall stop of that arm and set (l3_gate.json "stops").
   Memory stops have no result file and stay out, as in the gate's W2.
2. Host-rerun agreement: for every job the driver reran after the restart (file *.json.host1 next to the final *.json),
   the 11 V0 fields of the first try against the rerun.

usage: w2n_l3_dev_side.py DEV_OUT SCORE_OUT  -> prints JSON, writes SCORE_OUT/side_facts.json
"""
import glob
import json
import os
import statistics as st
from math import comb
import sys

FIELDS = ("solved", "evals", "value", "program", "cex", "restarts", "accepted", "candidates", "fail", "w2n", "budget_stops")
WALL = 3600.0


def side_median(score_out):
    gate = json.load(open(os.path.join(score_out, "l3_gate.json")))
    walls = {}
    for arm, key in (("l3", "L3"), ("p", "P")):
        for line in gate["stops"][key]["wall"]["jobs"]:
            walls[(arm, line.split()[0])] = walls.get((arm, line.split()[0]), 0) + 1
    out = {}
    for s in ("z2b", "z2h"):
        out[s] = {}
        for arm in ("l3", "p"):
            secs = [json.load(open(f)).get("seconds", 0.0)
                    for f in sorted(glob.glob(os.path.join(score_out, "in", f"{arm}_{s}", "*.json")))]
            n_wall = walls.get((arm, s), 0)
            out[s][arm] = {"files": len(secs), "wall_stops": n_wall,
                           "median_files_only": round(st.median(secs), 1) if secs else None,
                           "median_wall_as_3600": round(st.median(secs + [WALL] * n_wall), 1) if secs else None}
        r = out[s]
        out[s]["ratio_l3_over_p_wall_as_3600"] = round(r["l3"]["median_wall_as_3600"] / r["p"]["median_wall_as_3600"], 3)
        out[s]["within_2x"] = r["l3"]["median_wall_as_3600"] <= 2 * r["p"]["median_wall_as_3600"]
    return out


def host_reruns(dev):
    out = []
    for first in sorted(glob.glob(os.path.join(dev, "*", "*", "*.json.host1"))):
        if first.endswith(".solve.json.host1"):  # side file without the 11 fields: equal by vacuity, not counted
            continue
        final = first[: -len(".host1")]
        a = json.load(open(first))
        b = json.load(open(final)) if os.path.exists(final) else None
        diff = [k for k in FIELDS if b is None or a.get(k) != b.get(k)]
        out.append({"job": os.path.relpath(final, dev), "final_exists": b is not None, "fields_differing": diff,
                    "agree": b is not None and not diff,
                    "seconds_first": a.get("seconds"), "seconds_rerun": None if b is None else b.get("seconds")})
    return out


CENSOR = 15100
SEEDS = range(10)


def solved(path):
    """the frozen scorer's bval: solved with evals below CENSOR; a missing file is not solved"""
    if not os.path.exists(path):
        return False
    r = json.load(open(path))
    return bool(r.get("solved")) and r["evals"] < CENSOR


def strict_counts(score_out):
    """seeds solved per task and arm; coverage by the frozen median rule and by 'at least 6 of 10 seeds'"""
    gate = json.load(open(os.path.join(score_out, "l3_gate.json")))
    main = {"sets": {x["set"]: x for x in json.load(open(os.path.join(score_out, "w2n_score_main.json")))["sets"]}}
    out, g1s, g2s, hs = {}, [], 0, []
    for s in ("z2b", "z2h"):
        tasks = sorted(main["sets"][s]["task_medians"]["P"])
        n = {arm: {t: sum(solved(os.path.join(score_out, "in", f"{arm}_{s}", f"{t}_{k}.json")) for k in SEEDS)
                   for t in tasks} for arm in ("l3", "p")}
        med = {"l3": main["sets"][s]["task_medians"]["P"], "p": main["sets"][s]["task_medians"]["B"]}
        cov = {arm: [t for t in tasks if med[arm][t] < CENSOR] for arm in med}
        strict = {arm: [t for t in tasks if n[arm][t] >= 6] for arm in n}
        targets = gate["sets"][s]["targets_present"]
        g1s += [t for t in targets if t in strict["l3"] and t not in strict["p"]]
        g2s += len(strict["l3"]) - len(strict["p"])
        hs += [t for t in strict["p"] if t not in strict["l3"]]
        out[s] = {"tasks": len(tasks),
                  "C_median": {arm: len(cov[arm]) for arm in cov},
                  "C_at_least_6_of_10": {arm: len(strict[arm]) for arm in strict},
                  "covered_with_5_of_10": {arm: [[t, med[arm][t]] for t in cov[arm] if n[arm][t] == 5] for arm in cov},
                  "pairs_solved": {arm: sum(n[arm].values()) for arm in n}}
    out["gate_under_at_least_6_of_10"] = {"G1": len(g1s), "G1_tasks": g1s, "G2": g2s, "H": len(hs), "H_tasks": hs}
    return out


def tail(k, n, p):
    """P(X >= k), X ~ Bin(n, p), exact"""
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def chance(strict):
    c = {s: strict[s]["C_median"]["l3"] for s in ("z2b", "z2h")}
    c6 = {s: strict[s]["C_at_least_6_of_10"]["l3"] for s in ("z2b", "z2h")}
    n = {s: strict[s]["tasks"] for s in ("z2b", "z2h")}
    pooled = (c["z2b"] + c["z2h"]) / (n["z2b"] + n["z2h"])
    rows = {"pooled": [f"{c['z2b'] + c['z2h']}/{n['z2b'] + n['z2h']}", round(tail(35, 40, pooled), 4)],
            "blind_z2b": [f"{c['z2b']}/{n['z2b']}", round(tail(35, 40, c["z2b"] / n["z2b"]), 4)],
            "blind_z2h (reported, not required)": [f"{c['z2h']}/{n['z2h']}", round(tail(35, 40, c["z2h"] / n["z2h"]), 4)],
            "pooled, at least 6 of 10 (reported, not required)":
                [f"{c6['z2b'] + c6['z2h']}/{n['z2b'] + n['z2h']}",
                 round(tail(35, 40, (c6["z2b"] + c6["z2h"]) / (n["z2b"] + n["z2h"])), 4)]}
    return {"event": "at least 35 of 40 on one fresh set, binomial, tasks independent (an upper estimate, plan section 4)",
            "rates": rows}


def main(dev, score_out):
    rep = {"W2_side": side_median(score_out), "host_reruns": host_reruns(dev), "strict": strict_counts(score_out)}
    rep["chance"] = chance(rep["strict"])
    with open(os.path.join(score_out, "side_facts.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    print(json.dumps(rep, indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
