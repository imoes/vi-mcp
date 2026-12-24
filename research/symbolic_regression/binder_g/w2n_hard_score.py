"""Stratum test for PREREG_Z2_W2N_HARD (§5): F1-Hard, the undecided state, and the controls C1-C3, C5 and coverage loss.

It imports the frozen scorer's rules (w2n_score: CENSOR, bval, load, sign_p, EFF_P, EFF_RATIO) and changes none of them. The
all-task numbers (C4, F2, F4) come from the frozen w2n_score.py itself, run separately as in stage 2.
Values: pair value = w2n_score.bval (missing file = CENSOR); task value = median over the named seeds.
  test values    B and P over the test seeds (0-9 in the planned run);
  class value    B over the classification seeds (10-14), from CLASS_DIR.
Membership:
  primary (class)  stratum = tasks whose class value is >= N (CENSOR included);
  C2 (test)        stratum = tasks whose test B value is >= N, the in-sample path, reported only.
For each membership:
  S = stratum tasks both arms cover on the test seeds; n_S; P below / above B; exact one-sided sign test (ties dropped); median P/B.
  state "undecided" if n_S < 10; else F1_Hard = p > 0.05 or median ratio > 0.9 (true: H-Eff-hard fails).
  coverage loss: stratum tasks B covers and P does not, and the reverse (reported, not a falsifier).
Controls (primary membership): C1 median over S of B_test / B_class (tasks with class value CENSOR left out and counted);
  C3 on per-seed pairs in S where both solved: median (P.evals + P.skipped) / B.evals, share with equal accepted clauses;
  C5 the P skips on stratum tasks over all P skips, test seeds.
usage: w2n_hard_score.py TASKS_PY B_DIR P_DIR CLASS_DIR N TEST_SEEDS CLASS_SEEDS OUT_JSON
  seeds as "0-9" or "0,1,2"; B_DIR, P_DIR and CLASS_DIR hold <task>_<seed>.json.
"""
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2n_score import CENSOR, EFF_P, EFF_RATIO, bval, load, sign_p, tasks_of  # noqa: E402

N_MIN = 10


def seeds_of(s):
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def test_of(tasks, members, med):
    strat = [t for t in tasks if members(t)]
    S = [t for t in strat if med["B"][t] < CENSOR and med["P"][t] < CENSOR]
    below = [t for t in S if med["P"][t] < med["B"][t]]
    above = [t for t in S if med["P"][t] > med["B"][t]]
    ratio = st.median(med["P"][t] / med["B"][t] for t in S) if S else None
    p = sign_p(len(below), len(above))
    if len(S) < N_MIN:
        state, f1 = "undecided (stratum too small)", None
    else:
        f1 = p > EFF_P or ratio > EFF_RATIO
        state = "F1_Hard true: H-Eff-hard fails" if f1 else "F1_Hard false: H-Eff-hard not falsified"
    return {"stratum": len(strat), "n_S": len(S), "P_below_B": below, "P_above_B": above,
            "median_ratio_P_over_B": ratio, "sign_p": p, "F1_Hard": f1, "state": state,
            "coverage_loss": {"B_covers_P_not": [t for t in strat if med["B"][t] < CENSOR <= med["P"][t]],
                              "P_covers_B_not": [t for t in strat if med["P"][t] < CENSOR <= med["B"][t]]}}, S


def main(a):
    if len(a) != 8:
        sys.exit(__doc__)
    tasks_py, bdir, pdir, cdir, N, ts, cs, out = a
    N = float(N)
    tasks = tasks_of(tasks_py)
    T, C = seeds_of(ts), seeds_of(cs)
    if set(T) & set(C):
        sys.exit("test and classification seeds overlap")
    runs = {"B": {}, "P": {}}
    missing = {"B": 0, "P": 0, "class": 0}
    for t in tasks:
        for s in T:
            for arm, d in (("B", bdir), ("P", pdir)):
                r = load(os.path.join(d, "%s_%d.json" % (t, s)))
                missing[arm] += r is None
                runs[arm][(t, s)] = r
    med = {arm: {t: st.median(bval(runs[arm][(t, s)]) for s in T) for t in tasks} for arm in runs}
    cls = {}
    for t in tasks:
        v = []
        for s in C:
            r = load(os.path.join(cdir, "%s_%d.json" % (t, s)))
            missing["class"] += r is None
            v.append(bval(r))
        cls[t] = st.median(v)
    primary, S = test_of(tasks, lambda t: cls[t] >= N, med)
    c2, _ = test_of(tasks, lambda t: med["B"][t] >= N, med)
    c1v = [med["B"][t] / cls[t] for t in S if cls[t] < CENSOR]
    seen, same, pairs = [], 0, 0
    for t in S:
        for s in T:
            b, p = runs["B"][(t, s)], runs["P"][(t, s)]
            if b and p and b.get("solved") and p.get("solved"):
                pairs += 1
                sk = sum(p.get("w2n", {}).get("skipped", {}).values())
                seen.append((p["evals"] + sk) / b["evals"])
                same += b.get("accepted") == p.get("accepted")
    strat = set(t for t in tasks if cls[t] >= N)
    sk_all = sk_strat = 0
    for (t, s), r in runs["P"].items():
        if r:
            k = sum(r.get("w2n", {}).get("skipped", {}).values())
            sk_all += k
            sk_strat += k if t in strat else 0
    res = {"N": N, "test_seeds": T, "class_seeds": C, "tasks": len(tasks), "missing_files": missing,
           "primary_class_membership": primary,
           "C1_B_test_over_B_class": {"median": st.median(c1v) if c1v else None, "tasks": len(c1v),
                                      "left_out_class_CENSOR": sum(1 for t in S if cls[t] >= CENSOR)},
           "C2_test_membership": c2,
           "C3_mechanism": {"pairs_both_solved": pairs, "median_seen_over_B": st.median(seen) if seen else None,
                            "same_accepted": same},
           "C5_stratum_share_of_skips": round(sk_strat / sk_all, 4) if sk_all else None,
           "class_values": cls, "test_medians": med}
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"primary": primary["state"], "n_S": primary["n_S"], "C2": c2["state"]}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
