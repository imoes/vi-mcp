"""Scorer for PREREG_Z2_W2N (stage 1 gate; stage 2 measures and falsifiers F1-F2, F4). Frozen with the prereg.

Pair value: the binder's evaluations if solved and below CENSOR, else CENSOR; a missing run file is CENSOR and listed.
gp2 U pair value: score_portfolio.gval. Task value: median over seeds 0-9 (prereg §1).
Measures per set (prereg §1, revision 2):
  coverage C(arm)        tasks whose task value is below CENSOR;
  efficiency against B   on the tasks P and B both cover: tasks with P below B, tasks with P above B, the median over those tasks
                         of the ratio P/B, and the exact one-sided sign test of "P below B" (ties dropped);
  efficiency against G   on the tasks the arm and G both cover: tasks with the arm below G, the median ratio arm/G (reported);
  Z2(arm)                tasks with the arm's value below G's (reported);
  harm                   tasks with P's value above B's (a lost coverage included).
Stage 1 gate (prereg §Stage 1): passed iff (a) a gain on >= 2 of the sets, gain = C(P) >= C(B) + 1 or median ratio P/B <= 0.8;
(b) harm <= 3 on every set; (c) no soundness violation (the stage 0 shadow report, --stage0, plus the counters in the P files).
Stage 2 (one set): F1-Cov C(P) <= C(B); F1-Eff p > 0.05 or median ratio > 0.9; F2 harm > 3; F4 median wall time per run of P
> 2 x B's. F3 is the shadow sample's violation count (--stage0 or a shadow report).
Descriptive: per prune the share of evaluations skipped, skipped / (evals + skipped), from the counters of the real P runs;
pairs solved per arm; the evaluation count at which unsolved P runs stopped.

usage: w2n_score.py --set NAME TASKS_PY B_DIR P_DIR G_DIR [--set ...] [--stage0 STAGE0_JSON] --out OUT.json
  B_DIR/P_DIR hold <task>_<seed>.json, G_DIR holds <task>_<seed>_U.json.
"""
import argparse
import importlib.util
import json
import os
import statistics as st
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_portfolio import CENSOR, gval  # noqa: E402

SEEDS = range(10)
K_HARM = 3
GAIN_RATIO = 0.8
EFF_P = 0.05
EFF_RATIO = 0.9


def load(p):
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def bval(r):
    return r["evals"] if r and r.get("solved") and r["evals"] < CENSOR else CENSOR


def sign_p(below, above):
    """exact one-sided sign test P(X >= below), X ~ Bin(below + above, 1/2)"""
    n = below + above
    if n == 0:
        return 1.0
    return sum(comb(n, k) for k in range(below, n + 1)) / 2 ** n


def tasks_of(tasks_py):
    spec = importlib.util.spec_from_file_location("bt_score", tasks_py)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return sorted(m.TASKS)


def score_set(name, tasks_py, bdir, pdir, gdir):
    tasks = tasks_of(tasks_py)
    val = {"B": {}, "P": {}, "G": {}}
    missing = {"B": [], "P": [], "G": []}
    secs = {"B": [], "P": []}
    w2 = {"skipped": {"p1": 0, "p2": 0, "p3": 0}, "evals": 0, "violations": {"p1": 0, "p2": 0, "p3": 0}}
    p_unsolved_stop = []
    for t in tasks:
        for s in SEEDS:
            for arm, d in (("B", bdir), ("P", pdir)):
                r = load(os.path.join(d, f"{t}_{s}.json"))
                if r is None:
                    missing[arm].append([t, s])
                else:
                    secs[arm].append(r.get("seconds", 0.0))
                val[arm][(t, s)] = bval(r)
                if arm == "P" and r is not None:
                    w = r.get("w2n", {})
                    w2["evals"] += r.get("evals", 0)
                    for k in ("p1", "p2", "p3"):
                        w2["skipped"][k] += w.get("skipped", {}).get(k, 0)
                        w2["violations"][k] += w.get("violations", {}).get(k, 0)
                    if not r.get("solved"):
                        p_unsolved_stop.append(r.get("evals", 0))
            g = load(os.path.join(gdir, f"{t}_{s}_U.json"))
            if g is None:
                missing["G"].append([t, s])
            val["G"][(t, s)] = gval(g)
    med = {arm: {t: st.median(val[arm][(t, s)] for s in SEEDS) for t in tasks} for arm in val}
    cov = {arm: sum(1 for t in tasks if med[arm][t] < CENSOR) for arm in val}
    both = [t for t in tasks if med["P"][t] < CENSOR and med["B"][t] < CENSOR]
    below = [t for t in both if med["P"][t] < med["B"][t]]
    above = [t for t in both if med["P"][t] > med["B"][t]]
    ratio = st.median(med["P"][t] / med["B"][t] for t in both) if both else None
    harm = [t for t in tasks if med["P"][t] > med["B"][t]]

    def vs_g(arm):
        co = [t for t in tasks if med[arm][t] < CENSOR and med["G"][t] < CENSOR]
        return {"co_covered": len(co), "below_G": sum(1 for t in co if med[arm][t] < med["G"][t]),
                "median_ratio": st.median(med[arm][t] / med["G"][t] for t in co) if co else None,
                "Z2": sum(1 for t in tasks if med[arm][t] < med["G"][t])}

    tot = w2["evals"] + sum(w2["skipped"].values())
    p_eff = sign_p(len(below), len(above))
    wall = {arm: st.median(secs[arm]) if secs[arm] else None for arm in secs}
    gain = cov["P"] >= cov["B"] + 1 or (ratio is not None and ratio <= GAIN_RATIO)
    return {
        "set": name, "tasks": len(tasks),
        "coverage": cov, "co_covered_PB": len(both), "P_below_B": below, "P_above_B": above,
        "median_ratio_P_over_B": ratio, "sign_p_P_below_B": p_eff,
        "harm": harm, "vs_G": {"B": vs_g("B"), "P": vs_g("P")},
        "pairs_solved": {arm: sum(1 for v in val[arm].values() if v < CENSOR) for arm in val},
        "skipped_share": {k: (round(v / tot, 4) if tot else None) for k, v in w2["skipped"].items()},
        "violations_in_P_files": w2["violations"],
        "p_unsolved_stop_evals_median": st.median(p_unsolved_stop) if p_unsolved_stop else None,
        "median_wall_seconds": wall,
        "missing_files": missing,
        "task_medians": {arm: med[arm] for arm in med},
        "stage1_gain": gain, "stage1_harm_ok": len(harm) <= K_HARM,
        "stage2": {"F1_Cov": cov["P"] <= cov["B"],
                   "F1_Eff": p_eff > EFF_P or ratio is None or ratio > EFF_RATIO,
                   "F2": len(harm) > K_HARM,
                   "F4": (wall["P"] is not None and wall["B"] is not None and wall["P"] > 2 * wall["B"])},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs=5, action="append", required=True, metavar=("NAME", "TASKS_PY", "B", "P", "G"))
    ap.add_argument("--stage0")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sets = [score_set(*s) for s in a.set]
    shadow_viol = None
    if a.stage0:
        s0 = load(a.stage0)
        shadow_viol = sum(s0["shadow"]["violations"].values())
    viol = (shadow_viol or 0) + sum(sum(s["violations_in_P_files"].values()) for s in sets)
    gate = {"gain_sets": [s["set"] for s in sets if s["stage1_gain"]],
            "harm_ok_all": all(s["stage1_harm_ok"] for s in sets),
            "violations": viol, "stage0_shadow_violations": shadow_viol}
    gate["passed"] = (len(gate["gain_sets"]) >= 2 and gate["harm_ok_all"] and viol == 0 and shadow_viol is not None)
    out = {"sets": sets, "stage1_gate": gate}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    for s in sets:
        print(json.dumps({k: s[k] for k in ("set", "coverage", "co_covered_PB", "median_ratio_P_over_B", "sign_p_P_below_B",
                                            "stage1_gain", "stage1_harm_ok", "skipped_share", "median_wall_seconds")}
                         | {"harm": len(s["harm"]), "Z2": {k: v["Z2"] for k, v in s["vs_G"].items()}}))
    print(json.dumps({"stage1_gate": gate}))


if __name__ == "__main__":
    main()
