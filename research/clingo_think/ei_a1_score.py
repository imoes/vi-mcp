"""PREREG_CT_EI_A Amendment 1 analysis (frozen with PREREG_CT_EI_A_AMEND1.md; CPU host, after the coordinator's count). As
ei_a_score.py (frozen stage A), with these changes:
- the seeds are the eligible ones of pre-check E (RESULTS_DIR/precheck_e.json), S of them;
- correct = verify_informative (40 informative dense fact sets) accepts the greedy program; confident wrong = refused with
  exactly "answer set differs on item facts";
- X by S from ei_power.py (alpha 0.025 two-sided, power 0.8, discordance 0.20, 1,000 items per seed); falsifier 2: b strictly
  ahead in at least ceil(S/2) + 1 seeds;
- arm a2 (summed token match) is reported only: a2 against a (steps), b against a2;
- invalidity: audit2 (200 informative dense sets plus per-rule sensitivity sets) on every kept self-generated program; invalid
  if more than max(5, 0.5 %) fail.
usage: ei_a1_score.py BLIND2.jsonl TRAIN.jsonl RESULTS_DIR -> JSON on stdout"""
import argparse
import gzip
import json
import math
from pathlib import Path

import ei_verifier as V

Y_POINTS, ALPHA_H1, ALPHA_H1C = 2.0, 0.025, 0.05
X_BY_S = {3: 2.6, 4: 2.3, 5: 2.0, 6: 1.8, 7: 1.7, 8: 1.6, 9: 1.5, 10: 1.4}  # ei_power.mde(S*1000, 0.20)
MIN_SEEDS_AHEAD = None  # set from S in main
WEAK = {0, 1, 9}


def jload(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def binom_two_sided(k, n):
    """exact two-sided sign test p for k successes of n at 1/2"""
    if n == 0:
        return 1.0
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in pk if p <= pk[k] * (1 + 1e-12)))


INF = {}


def vi(item, text, pv):
    if item["id"] not in INF:
        INF[item["id"]] = V.informative_sets(item)
    return V.verify_informative(item, text, runner=pv, sets_cache=INF[item["id"]])


def classify(item, g, pv):
    if g["budget_hit"]:
        return "budget"
    r = vi(item, g["text"], pv)
    if r["accept"]:
        return "correct"
    return "wrong" if r["reason"] == "answer set differs on item facts" else "other"


def compare(per_seed, x, y, alpha):
    """per_seed: {seed: (list of (cls_new, cls_old) per item)} -> test of new vs old"""
    rows, disc_new = {}, 0
    dn = do = n_all = wrong_new = wrong_old = 0
    ahead = 0
    for s, pairs in sorted(per_seed.items()):
        n10 = sum(1 for a, b in pairs if a == "correct" and b != "correct")
        n01 = sum(1 for a, b in pairs if a != "correct" and b == "correct")
        acc_new = sum(a == "correct" for a, _ in pairs) / len(pairs)
        acc_old = sum(b == "correct" for _, b in pairs) / len(pairs)
        rows[str(s)] = {"items": len(pairs), "acc_new": round(acc_new, 4), "acc_old": round(acc_old, 4), "new_only": n10,
                        "old_only": n01, "mcnemar_p": round(binom_two_sided(n10, n10 + n01), 6), "ahead": acc_new > acc_old}
        ahead += acc_new > acc_old
        dn += n10
        do += n01
        n_all += len(pairs)
        wrong_new += sum(a == "wrong" for a, _ in pairs)
        wrong_old += sum(b == "wrong" for _, b in pairs)
    d_points = 100 * (dn - do) / n_all if n_all else 0.0
    p = binom_two_sided(dn, dn + do)
    wrong_diff = 100 * (wrong_new - wrong_old) / n_all if n_all else 0.0
    f1 = d_points < x or p >= alpha
    f2 = ahead < MIN_SEEDS_AHEAD
    f3 = wrong_diff > y
    return {"per_seed": rows, "pooled": {"new_only": dn, "old_only": do, "items": n_all, "difference_points": round(d_points, 3),
                                         "p": round(p, 8), "alpha": alpha, "seeds_ahead": ahead,
                                         "wrong_rate_difference_points": round(wrong_diff, 3)},
            "falsifiers": {"1_difference_or_significance": f1, "2_seeds_ahead": f2, "3_wrong_answers": f3},
            "holds": not (f1 or f2 or f3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blind"); ap.add_argument("train"); ap.add_argument("results")
    a = ap.parse_args()
    global MIN_SEEDS_AHEAD
    elig = json.loads((Path(a.results) / "precheck_e.json").read_text())
    a.seeds = ",".join(str(x) for x in elig["eligible"])
    S = len(elig["eligible"])
    MIN_SEEDS_AHEAD = math.ceil(S / 2) + 1
    X_POINTS = X_BY_S[S]
    blind = {(j := json.loads(x))["id"]: j for x in open(a.blind, encoding="utf-8")}
    train = {(j := json.loads(x))["id"]: j for x in open(a.train, encoding="utf-8")}
    seeds = [int(s) for s in a.seeds.split(",")]
    cls, pass8, entropy = {}, {}, {}
    audit_n = audit_fail = 0
    A2 = {}
    with V.PersistentVerifier() as pv:
        for s in seeds:
            d = Path(a.results) / f"s{s}"
            for arm in ("start", "a", "a2", "b", "c"):
                recs = jload(d / f"eval_{arm}.jsonl.gz")
                cls[(s, arm)] = {r["id"]: classify(blind[r["id"]], r["greedy"], pv) for r in recs}
                sub = [r for r in recs if r["samples"]]
                pass8[(s, arm)] = round(sum(any((not x["budget_hit"]) and vi(blind[r["id"]], x["text"], pv)["accept"]
                                                for x in r["samples"]) for r in sub) / len(sub), 4) if sub else None
                ents = [x["entropy"] for r in sub for x in r["samples"] if x.get("entropy") is not None]
                entropy[(s, arm)] = round(sum(ents) / len(ents), 6) if ents else None
            for arm in ("b", "c"):
                for r in jload(d / f"kept_{arm}.jsonl.gz"):
                    if r["id"] == "variant":
                        continue
                    if r["id"] not in A2:
                        A2[r["id"]] = V.audit2_sets(train[r["id"]])[0]
                    for prog in r["programs"]:
                        audit_n += 1
                        audit_fail += not V.audit2(train[r["id"]], prog, sets=A2[r["id"]], runner=pv)["accept"]

    def pairs(new, old, subset=None):
        return {s: [(cls[(s, new)][i], cls[(s, old)][i]) for i in blind] for s in seeds if subset is None or s in subset}

    h1 = compare(pairs("b", "a"), X_POINTS, Y_POINTS, ALPHA_H1)
    h1c = compare(pairs("c", "b"), X_POINTS, Y_POINTS, ALPHA_H1C) if h1["holds"] else {"tested": False, "reason": "H1 does not hold"}
    steps = {"a2_vs_a (steps, same gold data)": compare(pairs("a2", "a"), X_POINTS, Y_POINTS, ALPHA_H1)["pooled"],
             "b_vs_a2": compare(pairs("b", "a2"), X_POINTS, Y_POINTS, ALPHA_H1)["pooled"]}
    strata = {name: compare(pairs("b", "a", sub), X_POINTS, Y_POINTS, ALPHA_H1)["pooled"]
              for name, sub in (("weak", WEAK & set(seeds)), ("strong", set(seeds) - WEAK)) if sub}
    acc = {f"s{s}": {arm: round(sum(v == "correct" for v in cls[(s, arm)].values()) / len(blind), 4) for arm in ("start", "a", "a2", "b", "c")}
           for s in seeds}
    limit = max(5, 0.005 * audit_n)
    print(json.dumps({"engine": V.check_engine(), "X": X_POINTS, "Y": Y_POINTS,
                      "invalidity": {"kept_programs_audited": audit_n, "audit_failures": audit_fail, "limit": limit,
                                     "invalid": audit_fail > limit},
                      "seeds_eligible": elig["eligible"], "S": S, "min_seeds_ahead": MIN_SEEDS_AHEAD,
                      "accuracy_greedy": acc, "H1_b_vs_a": h1, "H1c_c_vs_b": h1c, "steps_reported_only": steps, "strata_b_vs_a_reported_only": strata,
                      "pass_at_8_reported_only": {f"s{s}:{arm}": pass8[(s, arm)] for s in seeds for arm in ("start", "a", "a2", "b", "c")},
                      "sample_entropy_reported_only": {f"s{s}:{arm}": entropy[(s, arm)] for s in seeds for arm in ("start", "a", "a2", "b", "c")}},
                     indent=1))


if __name__ == "__main__":
    main()
