"""Evaluations and wall time per stratum over the closed w2n_hard outputs: PREREG_Z2_W2N_HARD_TIME (exploratory, post hoc).

Reads only:
  SUMS      the checksum list written before the read-out (sha256 SUMS_SHA); every run file read must match its line
  HARD      hard.json of the frozen w2n_hard_score.py (sha256 HARD_SHA): class_values, test_medians, N
  OUT       the w2n_hard run directory: OUT/b/z2h and OUT/p/z2h, test seeds 0-9 only
Groups (membership exactly as frozen: stratum = class value >= N, S = stratum tasks both arms cover on seeds 0-9):
  S, H\\S (stratum not in S), E (outside the stratum); checked against hard.json's own counts (37, 15).
Per group x arm x solved/unsolved: n, median seconds, median evals, median c_eval = seconds/evals; for P also the median skipped
(p1+p2+p3) and c_cand = seconds/(evals+skipped). Runs without a result file are counted per group and arm.
Paired (task, seed) with both result files:
  solved pairs   both solved:   median P.seconds/B.seconds; median c_eval(P)/c_eval(B)
  unsolved pairs both unsolved: median P.seconds/B.seconds; median c_cand(P)/c_eval(B); median P skipped
Readings (thresholds of the draft): E1 on S only; E2 per group; a cell with fewer than 10 pairs is "too few" and supports nothing.
usage: w2n_hard_time.py SUMS HARD OUT OUT_JSON
"""
import hashlib
import json
import os
import statistics as st
import sys

SUMS_SHA = "99d98af80ea8a5b4c17f7db59278fb4cbf9c805ff1dfc80a2e1e36af0d0e2716"
HARD_SHA = "1829f1399243156465a0f890d83fd70534040cc0557847a249bfd733b143e6f7"
CENSOR, SET, SEEDS, MIN_N = 15100, "z2h", range(10), 10


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def med(xs):
    return round(st.median(xs), 4) if xs else None


def main(sums_p, hard_p, out, dst):
    raw = open(sums_p, "rb").read()
    if sha_bytes(raw) != SUMS_SHA:
        sys.exit("SUMS sha256 differs")
    hraw = open(hard_p, "rb").read()
    if sha_bytes(hraw) != HARD_SHA:
        sys.exit("hard.json sha256 differs")
    want = {}
    for line in raw.decode().splitlines():
        h, p = line.split(None, 1)
        want[p.strip()] = h
    root = os.path.dirname(os.path.abspath(out))  # SUMS paths are relative to the parent of OUT
    hard = json.loads(hraw)
    n_thr, cv, tm = hard["N"], hard["class_values"], hard["test_medians"]
    stratum = {t for t in cv if cv[t] >= n_thr}
    s_set = {t for t in stratum if tm["B"][t] < CENSOR and tm["P"][t] < CENSOR}
    pm = hard["primary_class_membership"]
    assert len(stratum) == pm["stratum"] and len(s_set) == pm["n_S"], "membership differs from hard.json"
    groups = {"S": s_set, "H_not_S": stratum - s_set, "E": set(cv) - stratum}

    def run(arm, t, sd):
        rel = os.path.relpath(os.path.join(out, arm, SET, f"{t}_{sd}.json"), root)
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            return None
        b = open(p, "rb").read()
        if want.get(rel) != sha_bytes(b):
            sys.exit(f"{rel}: not in SUMS or sha differs")
        r = json.loads(b)
        sk = sum(r.get("w2n", {}).get("skipped", {}).get(k, 0) for k in ("p1", "p2", "p3"))
        return {"solved": bool(r.get("solved")), "evals": r["evals"], "seconds": r["seconds"], "skipped": sk}

    rep = {"groups": {}, "readings": {}}
    for g, ts in groups.items():
        cells, missing = {}, {"B": 0, "P": 0}
        unpaired = {(a, s): [] for a in ("B", "P") for s in ("solved", "unsolved")}
        sp, up = [], []
        for t in sorted(ts):
            for sd in SEEDS:
                rb, rp = run("b", t, sd), run("p", t, sd)
                for a, r in (("B", rb), ("P", rp)):
                    if r is None:
                        missing[a] += 1
                    else:
                        unpaired[(a, "solved" if r["solved"] else "unsolved")].append(r)
                if rb and rp and rb["evals"] > 0 and rp["evals"] > 0:
                    if rb["solved"] and rp["solved"]:
                        sp.append((rb, rp))
                    elif not rb["solved"] and not rp["solved"]:
                        up.append((rb, rp))
        for (a, s), rs in unpaired.items():
            c = {"n": len(rs), "median_seconds": med([r["seconds"] for r in rs]),
                 "median_evals": med([r["evals"] for r in rs]),
                 "median_c_eval": med([r["seconds"] / r["evals"] for r in rs if r["evals"] > 0])}
            if a == "P":
                c["median_skipped"] = med([r["skipped"] for r in rs])
                c["median_c_cand"] = med([r["seconds"] / (r["evals"] + r["skipped"]) for r in rs if r["evals"] + r["skipped"] > 0])
            cells[f"{a} {s}"] = c
        paired = {
            "solved_pairs": {"n": len(sp), "P_over_B_seconds": med([p["seconds"] / b["seconds"] for b, p in sp if b["seconds"] > 0]),
                             "c_eval_P_over_B": med([(p["seconds"] / p["evals"]) / (b["seconds"] / b["evals"])
                                                     for b, p in sp if b["seconds"] > 0])},
            "unsolved_pairs": {"n": len(up), "P_over_B_seconds": med([p["seconds"] / b["seconds"] for b, p in up if b["seconds"] > 0]),
                               "c_cand_P_over_c_eval_B": med([(p["seconds"] / (p["evals"] + p["skipped"])) / (b["seconds"] / b["evals"])
                                                              for b, p in up if b["seconds"] > 0]),
                               "median_P_skipped": med([p["skipped"] for _b, p in up])}}
        rep["groups"][g] = {"tasks": len(ts), "missing_result_files": missing, "cells": cells, "paired": paired}
        sp_, up_ = paired["solved_pairs"], paired["unsolved_pairs"]
        if up_["n"] < MIN_N or sp_["n"] < MIN_N:
            e2 = "too few"
        else:
            c1 = up_["P_over_B_seconds"] is not None and up_["P_over_B_seconds"] >= 1.10
            c2 = up_["c_cand_P_over_c_eval_B"] is not None and 0.95 <= up_["c_cand_P_over_c_eval_B"] <= 1.05
            c3 = sp_["P_over_B_seconds"] is not None and sp_["P_over_B_seconds"] <= 1.05
            e2 = {"cond1_slowdown_in_unsolved": c1, "cond2_equal_cost_per_candidate": c2, "cond3_solved_not_slower": c3,
                  "supported": c1 and c2 and c3}
        rd = {"E2": e2}
        if g == "S":
            rd["E1"] = "too few" if sp_["n"] < MIN_N else {"value": sp_["c_eval_P_over_B"],
                                                         "supported": sp_["c_eval_P_over_B"] is not None and sp_["c_eval_P_over_B"] >= 1.10}
        else:
            rd["E1_value_reported_no_reading"] = sp_["c_eval_P_over_B"]
        rep["readings"][g] = rd
    with open(dst, "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep["readings"]))


if __name__ == "__main__":
    main(*sys.argv[1:5])
