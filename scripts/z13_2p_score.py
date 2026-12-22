"""Z13-2P scoring (PREREG_Z13_2P frozen 2dbc0b29, §6 and §6a). Written and committed before any Z13-2P score was looked at
(29.11.2026). Uses the frozen Z13-2 scorer's helpers unchanged (outcome, boot, mcnemar, cp_upper, by_cause, holm). Counts only.

  python3 z13_2p_score.py --items T.jsonl --p1 P1.jsonl --p2 P2.jsonl \
      --s-t S_T --s-p1 S_P1 --s-p2 S_P2 --rf-t RF_T --rf-p1 RF_P1 --rf-p2 RF_P2 \
      [--ss-t SS_T --ss-p1 SS_P1 --ss-p2 SS_P2 --rfs-t RFS_T --rfs-p1 RFS_P1 --rfs-p2 RFS_P2] \
      [--s-27b S --rf-27b RF] --out OUT.json

T1  goal right per arm and level, paired with the same items' template rows (exact McNemar; anchor-clustered bootstrap CI of the
    difference, 10,000 resamples, seed "z13-2p-2026"). Threshold for S on P1: goal right >= 90 % of the non-excluded P1 items with
    a valid S row; the one-sided 95 % Clopper-Pearson lower bound reported next to it; no verdict if more than 163 of 490 P1 items
    are excluded; per type descriptive if a type loses more than a third of its items at a level; S_T reported next to it, and
    flagged if below 95 %. Prediction [direction]: S loses less than S_small (loss = template rate - paraphrase rate, points).
T2  S - R_f on the non-excluded P1 ids where both rows are valid: right(S) - right(R_f), anchor-clustered bootstrap CI as above;
    holds iff the lower bound > 0. P2 and the template baseline (S_T - R_f_T) are reported the same way; Z13-2's 27B H1 is
    recomputed descriptively when its rows are given.
T3  losses by cause (by_cause) per translating arm and level. Descriptive.
6a  invalid rows per arm and level (<= 5 %), reader rounds with finish = length, retried rows.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from z13_2_score import CLUSTER, boot, by_cause, load, outcome  # noqa: E402
from z13_score import cp_upper, mcnemar  # noqa: E402

SEED = "z13-2p-2026"
P1_THRESHOLD, ST_FLAG, EXCLUSION_BOUND, INVALID_MAX = 0.90, 0.95, 163, 0.05


def cp_lower(k, n, alpha=0.05):
    """One-sided lower Clopper-Pearson bound: 1 - upper bound of the complementary count."""
    return 0.0 if k == 0 else 1 - cp_upper(n - k, n, alpha)


def clusters(items, ids):
    return [f'{items[i]["type"]}:{items[i]["args"][CLUSTER[items[i]["type"]]]}' for i in ids]


def diff_test(items, ids, x, y):
    """x, y: 0/1 per id. Exact McNemar on the discordant pairs and the anchor-clustered CI of x - y in points."""
    b = sum(1 for p, q in zip(x, y) if p and not q)
    c = sum(1 for p, q in zip(x, y) if q and not p)
    lo, hi = boot([p - q for p, q in zip(x, y)], clusters(items, ids), seed=SEED) if ids else (None, None)
    n = len(ids)
    return {"n": n, "first": sum(x), "second": sum(y), "first_only": b, "second_only": c, "mcnemar_p": mcnemar(b, c),
            "diff_points": round(100 * (sum(x) - sum(y)) / n, 2) if n else None, "ci95_points": [lo, hi]}


def goal_right(row):
    return bool(row and row.get("valid") and row.get("goal_right"))


def t1(items, level_ids, para, tmpl):
    """Goal right on a level, paired with the template rows on the same ids (both rows valid)."""
    ids = [i for i in level_ids if para.get(i, {}).get("valid") and tmpl.get(i, {}).get("valid")]
    x = [int(goal_right(para[i])) for i in ids]
    y = [int(goal_right(tmpl[i])) for i in ids]
    k = sum(int(goal_right(para.get(i))) for i in level_ids if para.get(i, {}).get("valid"))
    n = sum(1 for i in level_ids if para.get(i, {}).get("valid"))
    per_type = {}
    for t in sorted(CLUSTER):
        tid = [i for i in level_ids if items[i]["type"] == t]
        kk = sum(int(goal_right(para.get(i))) for i in tid if para.get(i, {}).get("valid"))
        nn = sum(1 for i in tid if para.get(i, {}).get("valid"))
        per_type[t] = {"n": nn, "goal_right": kk, "rate": round(kk / nn, 4) if nn else None}
    return {"n_valid": n, "goal_right": k, "rate": round(k / n, 4) if n else None,
            "cp_lower95_one_sided": round(cp_lower(k, n), 4) if n else None,
            "paired_with_template": diff_test(items, ids, x, y), "per_type": per_type}


def end_to_end(items, level_ids, s, rf):
    ids = [i for i in level_ids if outcome(s.get(i), False) not in ("invalid", "drift")
           and outcome(rf.get(i), True) not in ("invalid", "drift")]
    x = [int(outcome(s[i], False) == "right") for i in ids]
    y = [int(outcome(rf[i], True) == "right") for i in ids]
    r = diff_test(items, ids, x, y)
    r["holds"] = r["ci95_points"][0] is not None and r["ci95_points"][0] > 0
    return r


def validity(rows, reader):
    n = len(rows)
    inv = sum(1 for r in rows.values() if not r.get("valid"))
    out = {"rows": n, "invalid": inv, "invalid_share": round(inv / n, 4) if n else None,
           "within_5_percent": n > 0 and inv / n <= INVALID_MAX}
    if reader:
        rounds = [x for r in rows.values() for x in r.get("rounds") or []]
        out.update(rounds=len(rounds), finish_length=sum(1 for x in rounds if x.get("finish") == "length"),
                   retried_rows=sum(1 for r in rows.values() if len(r.get("rounds") or []) > 1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("items", "p1", "p2", "s-t", "s-p1", "s-p2", "rf-t", "rf-p1", "rf-p2", "out"):
        ap.add_argument("--" + x, required=True)
    for x in ("ss-t", "ss-p1", "ss-p2", "rfs-t", "rfs-p1", "rfs-p2", "s-27b", "rf-27b"):
        ap.add_argument("--" + x)
    a = ap.parse_args(argv)
    items = load(a.items)
    scored = [i for i in items if "state" not in items[i]["reference"]]
    lv = {"P1": load(a.p1), "P2": load(a.p2)}
    ids = {k: [i for i in scored if i in v] for k, v in lv.items()}
    excl = {k: len(scored) - len(v) for k, v in ids.items()}
    excl_type = {k: {t: sum(1 for i in scored if items[i]["type"] == t and i not in lv[k]) for t in sorted(CLUSTER)} for k in lv}
    n_type = {t: sum(1 for i in scored if items[i]["type"] == t) for t in sorted(CLUSTER)}
    rows = {n: load(getattr(a, n.replace("-", "_"))) for n in ("s-t", "s-p1", "s-p2", "rf-t", "rf-p1", "rf-p2")}
    small = {n: load(getattr(a, n.replace("-", "_"))) for n in ("ss-t", "ss-p1", "ss-p2", "rfs-t", "rfs-p1", "rfs-p2")
             if getattr(a, n.replace("-", "_"))}
    out = {"items": len(items), "scored": len(scored), "reference_drift": len(items) - len(scored),
           "excluded": excl, "excluded_by_type": excl_type,
           "types_descriptive": {k: [t for t in n_type if n_type[t] and excl_type[k][t] > n_type[t] / 3] for k in lv},
           "overall_exclusion_bound_exceeded": excl["P1"] > EXCLUSION_BOUND}
    # T1
    st_rate = t1(items, scored, rows["s-t"], rows["s-t"])
    out["S_T"] = {k: st_rate[k] for k in ("n_valid", "goal_right", "rate", "cp_lower95_one_sided", "per_type")}
    out["S_T"]["below_95"] = st_rate["rate"] is not None and st_rate["rate"] < ST_FLAG
    out["T1"] = {"S": {k: t1(items, ids[k], rows["s-" + k.lower()], rows["s-t"]) for k in lv}}
    p1 = out["T1"]["S"]["P1"]
    out["T1"]["threshold"] = {"rate": p1["rate"], "required": P1_THRESHOLD,
                              "verdict": None if out["overall_exclusion_bound_exceeded"] else
                              bool(p1["rate"] is not None and p1["rate"] >= P1_THRESHOLD),
                              "reported_with_S_T": out["S_T"]["below_95"]}
    if {"ss-t", "ss-p1", "ss-p2"} <= set(small):
        out["T1"]["S_small"] = {k: t1(items, ids[k], small["ss-" + k.lower()], small["ss-t"]) for k in lv}
        loss = {}
        for k in lv:
            big, sm = out["T1"]["S"][k]["paired_with_template"], out["T1"]["S_small"][k]["paired_with_template"]
            loss[k] = {"S_loss_points": round(100 * (big["second"] - big["first"]) / big["n"], 2) if big["n"] else None,
                       "S_small_loss_points": round(100 * (sm["second"] - sm["first"]) / sm["n"], 2) if sm["n"] else None}
            loss[k]["S_loses_less"] = (None if None in loss[k].values() else
                                       loss[k]["S_loss_points"] < loss[k]["S_small_loss_points"])
        out["T1"]["prediction_S_loses_less_than_S_small"] = loss
    # T2
    out["T2"] = {"S_minus_R_f": {k: end_to_end(items, ids[k], rows["s-" + k.lower()], rows["rf-" + k.lower()]) for k in lv},
                 "template_baseline_S_T_minus_R_f_T": end_to_end(items, scored, rows["s-t"], rows["rf-t"])}
    out["T2"]["verdict_P1"] = None if out["overall_exclusion_bound_exceeded"] else out["T2"]["S_minus_R_f"]["P1"]["holds"]
    if a.s_27b and a.rf_27b:
        out["T2"]["z13_2_27b_H1_recomputed"] = end_to_end(items, scored, load(a.s_27b), load(a.rf_27b))
    if {"ss-p1", "rfs-p1"} <= set(small):
        out["T2"]["small_S_minus_R_f"] = {k: end_to_end(items, ids[k], small["ss-" + k.lower()], small["rfs-" + k.lower()])
                                          for k in lv if "ss-" + k.lower() in small and "rfs-" + k.lower() in small}
    # T3
    out["T3"] = {"S_T": by_cause(items, rows["s-t"], scored),
                 **{f"S_{k}": by_cause(items, rows["s-" + k.lower()], ids[k]) for k in lv}}
    for k in ("ss-t", "ss-p1", "ss-p2"):
        if k in small:
            out["T3"]["S_small_" + k[3:].upper()] = by_cause(items, small[k], ids.get(k[3:].upper(), scored))
    # 6a
    out["validity"] = {n: validity(r, n.startswith("rf")) for n, r in {**rows, **small}.items()}
    out["arm_outcomes"] = {n: dict(Counter(outcome(r.get(i), n.startswith("rf")) for i in scored if i in r))
                           for n, r in {**rows, **small}.items()}
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
