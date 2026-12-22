"""PREREG_CT_EI_B analysis (DRAFT until frozen with PREREG_CT_EI_B.md; CPU host, after the coordinator's recount of the outputs).
Input: blind_BF4.jsonl, train_BF4.jsonl and the results dir (sN/eval_{start,a_tot,a_fin,b,c}.jsonl.gz, sN/kept_{b,c}.jsonl.gz).
- correct = the greedy program did not hit the budget and ei_b_verify.verify (200 informative dense fact sets) accepts it;
- blind items that do not reach 200 informative sets within 1,200 draws are removed from every arm and counted;
- the blind item ei-blind-BF4-D5-0 is EXCLUDED (seen by the researcher before the freeze): n = 999 per seed and arm;
- confident wrong = refused with exactly "answer set differs on item facts";
- pass@8 = any of the 8 samples on the seeded 200-item subsample accepted (reported only).
Tests: per seed the exact two-sided McNemar on discordant items; pooled = the exact two-sided sign test on all discordant pairs.
Fixed-sequence (hierarchical) testing: H1 = b against a_tot (equal TOTAL trained tokens) first, at alpha 0.025; H1c = c against b at
0.05, tested only if H1 holds. The tests are two-sided; H1 holds only if p < 0.025 AND the pooled difference b - a_tot >= X > 0;
reading R2 (the opposite) needs p < 0.025 AND a negative difference. H1c alike at 0.05.
Time-outs (the verifier's 10 s limit per program, ei_verifier.py:246 and :307, verdict "timeout on ..." at :350-351) are never
correct; they are counted per arm and seed, and above 0.5 % of scored items in any arm they are flagged as a named limit.
Falsifiers (any refutes): (1) pooled difference below X = 2.6 points or p >= alpha; (2) the new arm strictly ahead in fewer than
3 of the 3 seeds (a tie is not ahead); (3) pooled confident-wrong rate above the old arm's by more than Y = 2 points.
Reported only: b against a_fin (equal FINAL steps), a_tot against a_fin (steps on the same gold data), depth strata 5 and 7.
Invalidity: audit2 (200 informative dense sets plus per-rule sensitivity sets) on every kept self-generated program of b and c;
INVALID if more than max(5, 0.5 %) fail.
usage: ei_b_score.py BLIND.jsonl TRAIN.jsonl RESULTS_DIR [--seeds 0,1,2] -> JSON on stdout"""
import argparse
import gzip
import json
import math
from pathlib import Path

import ei_b_verify as BV
import ei_verifier as V

X_POINTS, Y_POINTS, ALPHA_H1, ALPHA_H1C = 2.6, 2.0, 0.025, 0.05  # X: ei_power.mde(2,943 or 2,946 scored items, 0.20) = 0.026 (PREREG_CT_EI_B §4)
TIMEOUT_FLAG = 0.005  # share of scored items per arm and seed above which time-outs are a named limit (PREREG_CT_EI_B §5)
SEEDS = (0, 1, 2)
MIN_SEEDS_AHEAD = math.ceil(len(SEEDS) / 2) + 1  # 3 of 3
ARMS = ("start", "a_tot", "a_fin", "b", "c")
EXCLUDED = frozenset({"ei-blind-BF4-D5-0"})  # PREREG_CT_EI_B §4: read by the researcher on 13.12.2026; dropped from every arm and seed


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


def vi(item, text, pv):
    return BV.verify(item, text, runner=pv)


def classify(item, g, pv):
    if g["budget_hit"]:
        return "budget"
    r = vi(item, g["text"], pv)
    if r["accept"]:
        return "correct"
    if r["reason"].startswith("timeout"):
        return "timeout"
    return "wrong" if r["reason"] == "answer set differs on item facts" else "other"


def compare(per_seed, x, y, alpha, min_ahead):
    """per_seed: {seed: [(cls_new, cls_old) per item]} -> the test of new against old with the three falsifiers"""
    rows = {}
    dn = do = n_all = wrong_new = wrong_old = ahead = 0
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
    f1 = not (p < alpha and d_points >= x)  # holds only if significant AND in b's direction by at least X
    f2 = ahead < min_ahead
    f3 = wrong_diff > y
    return {"per_seed": rows, "pooled": {"new_only": dn, "old_only": do, "items": n_all, "difference_points": round(d_points, 3),
                                         "p": p, "alpha": alpha, "seeds_ahead": ahead, "min_seeds_ahead": min_ahead,
                                         "wrong_rate_difference_points": round(wrong_diff, 3)},
            "falsifiers": {"1_difference_or_significance": f1, "2_seeds_ahead": f2, "3_wrong_answers": f3},
            "holds": not (f1 or f2 or f3), "opposite_significant": p < alpha and d_points < 0}


def score(blind, train, results, seeds, pv):
    cls, pass8, entropy = {}, {}, {}
    audit_n = audit_fail = audit_timeout = 0
    a2sets = {}
    for s in seeds:
        d = Path(results) / f"s{s}"
        for arm in ARMS:
            recs = [r for r in jload(d / f"eval_{arm}.jsonl.gz") if r["id"] in blind]
            if {r["id"] for r in recs} != set(blind):  # decision gate G1: every scored item in every arm and seed, else no verdict
                raise SystemExit(f"G1 INCOMPLETE: s{s} {arm} has {len(recs)} of {len(blind)} scored blind items")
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
                if r["id"] not in a2sets:
                    a2sets[r["id"]] = V.audit2_sets(train[r["id"]])[0]
                for prog in r["programs"]:
                    audit_n += 1
                    v = V.audit2(train[r["id"]], prog, sets=a2sets[r["id"]], runner=pv)
                    audit_fail += not v["accept"]  # a time-out is a failure
                    audit_timeout += v["reason"].startswith("timeout")

    def pairs(new, old, depth=None):
        return {s: [(cls[(s, new)][i], cls[(s, old)][i]) for i in blind if depth is None or blind[i]["depth"] == depth]
                for s in seeds}

    def cmp(new, old, alpha=ALPHA_H1, depth=None):
        return compare(pairs(new, old, depth), X_POINTS, Y_POINTS, alpha, MIN_SEEDS_AHEAD)

    h1 = cmp("b", "a_tot")
    reading = "R1" if h1["holds"] else ("R2" if h1["opposite_significant"] else "R3")
    h1c = cmp("c", "b", ALPHA_H1C) if h1["holds"] else {"tested": False, "reason": "H1 does not hold"}
    reported = {"b_vs_a_fin (equal final steps)": cmp("b", "a_fin")["pooled"],
                "a_tot_vs_a_fin (steps, same gold data)": cmp("a_tot", "a_fin")["pooled"],
                "b_vs_start": cmp("b", "start")["pooled"], "a_tot_vs_start": cmp("a_tot", "start")["pooled"]}
    strata = {f"depth {k}": cmp("b", "a_tot", depth=k)["pooled"] for k in sorted({it["depth"] for it in blind.values()})}
    acc = {f"s{s}": {arm: round(sum(v == "correct" for v in cls[(s, arm)].values()) / len(blind), 4) for arm in ARMS} for s in seeds}
    limit = max(5, 0.005 * audit_n)
    tout = {f"s{s}:{arm}": sum(v == "timeout" for v in cls[(s, arm)].values()) for s in seeds for arm in ARMS}
    flagged = sorted(k for k, n in tout.items() if n > TIMEOUT_FLAG * len(blind))
    return {"engine": V.check_engine(), "X": X_POINTS, "excluded_blind_items": sorted(EXCLUDED), "blind_items": len(blind), "Y": Y_POINTS, "seeds": list(seeds), "min_seeds_ahead": MIN_SEEDS_AHEAD,
            "invalidity": {"kept_programs_audited": audit_n, "audit_failures": audit_fail, "of_which_timeouts": audit_timeout, "limit": limit,
                           "invalid": audit_fail > limit},
            "timeouts_greedy": tout, "timeout_limit_flagged": flagged, "reading_H1": reading,
            "accuracy_greedy": acc, "H1_b_vs_a_tot": h1, "H1c_c_vs_b": h1c, "reported_only": reported,
            "depth_strata_b_vs_a_tot_reported_only": strata,
            "pass_at_8_reported_only": {f"s{s}:{arm}": pass8[(s, arm)] for s in seeds for arm in ARMS},
            "sample_entropy_reported_only": {f"s{s}:{arm}": entropy[(s, arm)] for s in seeds for arm in ARMS}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blind"); ap.add_argument("train"); ap.add_argument("results")
    ap.add_argument("--seeds", default=",".join(str(s) for s in SEEDS), help="dry runs only; the frozen run scores 0,1,2")
    ap.add_argument("--dry-limit", action="store_true", help="dry runs only: score just the items in the first seed's eval_start")
    a = ap.parse_args()
    blind = {(j := json.loads(x))["id"]: j for x in open(a.blind, encoding="utf-8")}
    n_blind = len(blind)
    n_seen = sum(i in blind for i in EXCLUDED)
    blind = {i: it for i, it in blind.items() if i not in EXCLUDED}
    uninformative = sorted(i for i, it in blind.items() if not BV.informative(it))  # §4: removed from every arm, counted
    blind = {i: it for i, it in blind.items() if i not in uninformative}
    if a.dry_limit:
        first = Path(a.results) / f"s{a.seeds.split(',')[0]}" / "eval_start.jsonl.gz"
        keep_ids = {r["id"] for r in jload(first)}
        blind = {i: it for i, it in blind.items() if i in keep_ids}
    train = {(j := json.loads(x))["id"]: j for x in open(a.train, encoding="utf-8")}
    seeds = [int(s) for s in a.seeds.split(",")]
    with V.PersistentVerifier() as pv:
        out = score(blind, train, a.results, seeds, pv)
    out["blind_counts"] = {"file": n_blind, "excluded_seen": n_seen, "uninformative_removed": len(uninformative), "scored": len(blind)}
    if seeds != list(SEEDS) or a.dry_limit:
        out["note"] = "DRY RUN: not the frozen seed set or item set"
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
