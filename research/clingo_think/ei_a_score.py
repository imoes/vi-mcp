"""PREREG_CT_EI stage A analysis (FROZEN with §12 of PREREG_CT_EI_DRAFT.md; runs on the CPU host after the coordinator's recount).
Input: the blind set and the 3060 results dir (sN/eval_{start,a,b,c}.jsonl.gz, sN/kept_{b,c}.jsonl.gz).
- correct = the greedy program did not hit the budget and ei_verifier.verify accepts it (the one primary metric);
- confident wrong = refused with exactly "answer set differs on item facts" (one answer set, a wrong answer/1 set);
- pass@8 = any of the 8 samples on the seeded 200-item subsample accepted (reported only).
Tests: per seed the exact two-sided McNemar on discordant items; pooled = the exact two-sided sign test on all discordant pairs of
all seeds. H1 (b vs a) at alpha 0.025; H1c (c vs b) at 0.05 only if H1 holds (§5, the frozen order).
Falsifiers of H1 (any refutes): (1) pooled difference b - a below X = 1.4 points or p >= 0.025; (2) b strictly ahead of a in fewer
than 6 of 10 seeds (a tie is not ahead); (3) pooled confident-wrong rate of b above a's by more than Y = 2 points. H1c alike.
Strata (reported only): weak {0, 1, 9}, strong the other seeds (published CT S1A testI counts < 200 of 300).
Invalidity rule: audit() on every kept (self-generated, accepted) program of arms b and c; the run is INVALID if more than
max(5, 0.5 % of them) fail the audit (variants are code-made from G and are not audited).
usage: ei_a_score.py BLIND.jsonl TRAIN.jsonl RESULTS_DIR [--seeds 0,...,9] -> JSON on stdout"""
import argparse
import gzip
import json
import math
from pathlib import Path

import ei_verifier as V

X_POINTS, Y_POINTS, ALPHA_H1, ALPHA_H1C, MIN_SEEDS_AHEAD = 1.4, 2.0, 0.025, 0.05, 6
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


def classify(item, g, pv):
    if g["budget_hit"]:
        return "budget"
    r = pv.verify(item, g["text"])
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
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9")
    a = ap.parse_args()
    blind = {(j := json.loads(x))["id"]: j for x in open(a.blind, encoding="utf-8")}
    train = {(j := json.loads(x))["id"]: j for x in open(a.train, encoding="utf-8")}
    seeds = [int(s) for s in a.seeds.split(",")]
    cls, pass8, entropy = {}, {}, {}
    audit_n = audit_fail = 0
    with V.PersistentVerifier() as pv:
        for s in seeds:
            d = Path(a.results) / f"s{s}"
            for arm in ("start", "a", "b", "c"):
                recs = jload(d / f"eval_{arm}.jsonl.gz")
                cls[(s, arm)] = {r["id"]: classify(blind[r["id"]], r["greedy"], pv) for r in recs}
                sub = [r for r in recs if r["samples"]]
                pass8[(s, arm)] = round(sum(any((not x["budget_hit"]) and pv.verify(blind[r["id"]], x["text"])["accept"]
                                                for x in r["samples"]) for r in sub) / len(sub), 4) if sub else None
                ents = [x["entropy"] for r in sub for x in r["samples"] if x.get("entropy") is not None]
                entropy[(s, arm)] = round(sum(ents) / len(ents), 6) if ents else None
            for arm in ("b", "c"):
                for r in jload(d / f"kept_{arm}.jsonl.gz"):
                    if r["id"] == "variant":
                        continue
                    for prog in r["programs"]:
                        audit_n += 1
                        audit_fail += not V.audit(train[r["id"]], prog)["accept"]

    def pairs(new, old, subset=None):
        return {s: [(cls[(s, new)][i], cls[(s, old)][i]) for i in blind] for s in seeds if subset is None or s in subset}

    h1 = compare(pairs("b", "a"), X_POINTS, Y_POINTS, ALPHA_H1)
    h1c = compare(pairs("c", "b"), X_POINTS, Y_POINTS, ALPHA_H1C) if h1["holds"] else {"tested": False, "reason": "H1 does not hold"}
    strata = {name: compare(pairs("b", "a", sub), X_POINTS, Y_POINTS, ALPHA_H1)["pooled"]
              for name, sub in (("weak", WEAK & set(seeds)), ("strong", set(seeds) - WEAK)) if sub}
    acc = {f"s{s}": {arm: round(sum(v == "correct" for v in cls[(s, arm)].values()) / len(blind), 4) for arm in ("start", "a", "b", "c")}
           for s in seeds}
    limit = max(5, 0.005 * audit_n)
    print(json.dumps({"engine": V.check_engine(), "X": X_POINTS, "Y": Y_POINTS,
                      "invalidity": {"kept_programs_audited": audit_n, "audit_failures": audit_fail, "limit": limit,
                                     "invalid": audit_fail > limit},
                      "accuracy_greedy": acc, "H1_b_vs_a": h1, "H1c_c_vs_b": h1c, "strata_b_vs_a_reported_only": strata,
                      "pass_at_8_reported_only": {f"s{s}:{arm}": pass8[(s, arm)] for s in seeds for arm in ("start", "a", "b", "c")},
                      "sample_entropy_reported_only": {f"s{s}:{arm}": entropy[(s, arm)] for s in seeds for arm in ("start", "a", "b", "c")}},
                     indent=1))


if __name__ == "__main__":
    main()
