"""Z13-3 scoring (PREREG_Z13_3 frozen 780e1303, §5, §6, §8). Written after the freeze and committed with its sha256 before any
Z13-3 test row was opened (30.11.2026). Uses the frozen Z13-2 scorer's helpers unchanged (outcome, boot, load, CLUSTER) and Z13's
exact McNemar. Counts only; standard library.

  python3 z13_3_score.py --items TEST_ITEMS --s-t S_T --rf-t RF_T --a-sql A_SQL --a-page A_PAGE --out OUT.json

Arms: S_T and R_f_T are Z13-2P's reused rows; A_sql and A_page are this study's agent rows, scored at run time by the frozen
score_reader (reader outcomes). S_T is scored with the translating arm's outcome classes, the others with the reader's.

Pairing: a comparison of X and Y uses the ids where X's and Y's rows both exist and are valid (not invalid, not drift). An agent row
missing because the cap bound is counted per type as missing (§8); an invalid row is counted per type and not scored (§6).
"Right" is 1 on outcome "right", else 0. The CI is the anchor-clustered bootstrap of Z13-2 (10,000 resamples, seed "z13-3-2026"),
two-sided 95 %, of the paired difference X - Y in points.

C1 (primary)  S_T - A_sql on all paired ids. "beats" iff lower > 0; "practically equal" iff the CI lies inside (-5, +5);
              else inconclusive. No directional prediction.
C2            S_T - A_page, the same way.
Per-type predictions (secondary, no multiplicity correction; fewer than 10 paired ids -> descriptive, verdict null):
  P_sql_count_<t>  A_sql >= S_T - 5 on each counting type and on the set type: holds iff lower(A_sql - S_T) > -5.
  P_sql_absence    A_sql below S_T on absent_unit items with uncovered guests (coverage not_inventoried > 0 or
                   units_not_listed > 0): holds iff upper(A_sql - S_T) < 0.
  P_page_<t>       A_page above R_f_T on absence (absent_unit) and set (with_image): holds iff lower(A_page - R_f_T) > 0.
  P_page_count_<t> A_page below A_sql on each counting type: holds iff upper(A_page - A_sql) < 0.
  D_hops           descriptive only, no verdict: A_sql - S_T on node_os (the > 2-hop type), labelled
                   "descriptive: definition chosen after the pilot (§4a.1)".
C3 (descriptive) per type: S_T - A_sql and S_T - A_page, and every arm's outcome counts.
C4 (descriptive) cost per arm and type: rounds used (tool calls + format errors), tool calls, model calls, seconds; and the
              distribution of rounds used per arm and type (§4a, the stand-in for a cap sweep).
§6            invalid rows per arm (<= 5 %) and per type; how rows ended (cap rows counted apart, right or wrong); format errors;
              rounds with finish = length; the largest prompt.
§8            items finished and missing per arm and type.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from z13_2_score import CLUSTER, boot, load, outcome  # noqa: E402
from z13_score import mcnemar  # noqa: E402

SEED = "z13-3-2026"
EQUAL_BAND, INVALID_MAX, MIN_N = 5.0, 0.05, 10
COUNTING = ("count_containers", "count_guests", "count_stopped")
SET, ABSENCE, HOPS = "with_image", "absent_unit", "node_os"
HOPS_LABEL = "descriptive: definition chosen after the pilot (§4a.1)"
READER = {"S_T": False, "R_f_T": True, "A_sql": True, "A_page": True}


def clusters(items, ids):
    return [f'{items[i]["type"]}:{items[i]["args"][CLUSTER[items[i]["type"]]]}' for i in ids]


def scorable(row, reader):
    return outcome(row, reader) not in ("invalid", "drift")


def right(row, reader):
    return int(outcome(row, reader) == "right")


def diff(items, ids, arms, x, y):
    """Paired difference x - y in points on the ids where both rows exist and are valid."""
    rx, ry = arms[x], arms[y]
    ids = [i for i in ids if i in rx and i in ry and scorable(rx[i], READER[x]) and scorable(ry[i], READER[y])]
    a = [right(rx[i], READER[x]) for i in ids]
    b = [right(ry[i], READER[y]) for i in ids]
    n = len(ids)
    lo, hi = boot([p - q for p, q in zip(a, b)], clusters(items, ids), seed=SEED) if ids else (None, None)
    first_only = sum(1 for p, q in zip(a, b) if p and not q)
    second_only = sum(1 for p, q in zip(a, b) if q and not p)
    return {"x": x, "y": y, "n": n, "x_right": sum(a), "y_right": sum(b), "x_only": first_only, "y_only": second_only,
            "mcnemar_p": mcnemar(first_only, second_only),
            "diff_points": round(100 * (sum(a) - sum(b)) / n, 2) if n else None, "ci95_points": [lo, hi]}


def verdict_primary(d):
    lo, hi = d["ci95_points"]
    if lo is None:
        return None
    if lo > 0:
        return "beats"
    if lo > -EQUAL_BAND and hi < EQUAL_BAND:
        return "practically_equal"
    return "inconclusive"


def prediction(d, rule):
    """rule: ('lower_above', v) holds iff lower > v; ('upper_below', v) holds iff upper < v."""
    lo, hi = d["ci95_points"]
    out = dict(d, rule=f"{'lower' if rule[0] == 'lower_above' else 'upper'} of {d['x']} - {d['y']} "
                       f"{'>' if rule[0] == 'lower_above' else '<'} {rule[1]}")
    if d["n"] < MIN_N or lo is None:
        out.update(verdict=None, note=f"fewer than {MIN_N} paired items: descriptive only")
    else:
        out["verdict"] = bool(lo > rule[1]) if rule[0] == "lower_above" else bool(hi < rule[1])
    return out


def uncovered(item):
    c = item["reference"].get("coverage") or {}
    return c.get("not_inventoried", 0) > 0 or c.get("units_not_listed", 0) > 0


def by_type(items, ids):
    out = {}
    for i in ids:
        out.setdefault(items[i]["type"], []).append(i)
    return dict(sorted(out.items()))


def dist(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "mean": round(sum(xs) / len(xs), 2), "median": xs[len(xs) // 2], "max": xs[-1],
            "counts": dict(sorted(Counter(xs).items()))}


def agent_report(items, rows, ids):
    """§6, §8 and C4 for one agent arm."""
    used = lambda r: r.get("tool_calls", 0) + r.get("format_errors", 0)  # noqa: E731
    present = [i for i in ids if i in rows]
    inv = [i for i in present if not rows[i].get("valid")]
    valid = [i for i in present if rows[i].get("valid")]
    rounds = [x for i in present for x in rows[i].get("rounds") or []]
    out = {"items": len(ids), "rows": len(present), "missing": len(ids) - len(present), "invalid": len(inv),
           "invalid_share": round(len(inv) / len(present), 4) if present else None,
           "within_5_percent": bool(present) and len(inv) / len(present) <= INVALID_MAX,
           "ended": dict(sorted(Counter(rows[i].get("ended") or "error" for i in present).items())),
           "cap_rows_by_outcome": dict(sorted(Counter(outcome(rows[i], True) for i in present
                                                      if (rows[i].get("ended") or "").startswith("cap")).items())),
           "format_errors": sum(rows[i].get("format_errors", 0) for i in present),
           "rows_with_format_errors": sum(1 for i in present if rows[i].get("format_errors")),
           "tool_errors": sum(1 for x in rounds if x.get("tool_error")),
           "finish_length": sum(1 for x in rounds if x.get("finish") == "length"),
           "max_prompt_tokens": max((x.get("prompt_tokens") or 0 for x in rounds), default=0),
           "model_calls": sum(rows[i].get("model_calls", 0) for i in present),
           "cost": {"rounds_used": dist([used(rows[i]) for i in valid]),
                    "tool_calls": dist([rows[i].get("tool_calls", 0) for i in valid]),
                    "model_calls": dist([rows[i].get("model_calls", 0) for i in present]),
                    "seconds_total": round(sum(rows[i].get("seconds", 0) for i in present), 1)},
           "per_type": {}}
    for t, tid in by_type(items, ids).items():
        p = [i for i in tid if i in rows]
        v = [i for i in p if rows[i].get("valid")]
        out["per_type"][t] = {"items": len(tid), "rows": len(p), "missing": len(tid) - len(p),
                              "invalid": len(p) - len(v), "right": sum(right(rows[i], True) for i in v),
                              "ended": dict(sorted(Counter(rows[i].get("ended") or "error" for i in p).items())),
                              "rounds_used": dist([used(rows[i]) for i in v]),
                              "model_calls": dist([rows[i].get("model_calls", 0) for i in p]),
                              "seconds": round(sum(rows[i].get("seconds", 0) for i in p), 1)}
    return out


def score(items, arms):
    ids = sorted(items)
    T = by_type(items, ids)
    out = {"seed": SEED, "items": len(ids), "items_by_type": {t: len(v) for t, v in T.items()},
           "reference_drift_items": sum(1 for i in ids if "state" in items[i]["reference"])}
    c1, c2 = diff(items, ids, arms, "S_T", "A_sql"), diff(items, ids, arms, "S_T", "A_page")
    out["C1_S_T_minus_A_sql"] = dict(c1, verdict=verdict_primary(c1))
    out["C2_S_T_minus_A_page"] = dict(c2, verdict=verdict_primary(c2))
    pred = {}
    for t in COUNTING + (SET,):
        pred[f"P_sql_count_{t}" if t != SET else f"P_sql_set_{t}"] = prediction(
            diff(items, T.get(t, []), arms, "A_sql", "S_T"), ("lower_above", -EQUAL_BAND))
    sub = [i for i in T.get(ABSENCE, []) if uncovered(items[i])]
    pred["P_sql_absence_uncovered"] = dict(prediction(diff(items, sub, arms, "A_sql", "S_T"), ("upper_below", 0)),
                                           subgroup_items=len(sub))
    for t in (ABSENCE, SET):
        pred[f"P_page_{t}"] = prediction(diff(items, T.get(t, []), arms, "A_page", "R_f_T"), ("lower_above", 0))
    for t in COUNTING:
        pred[f"P_page_count_{t}"] = prediction(diff(items, T.get(t, []), arms, "A_page", "A_sql"), ("upper_below", 0))
    out["predictions_secondary"] = pred
    out["predictions_met"] = {k: v["verdict"] for k, v in pred.items()}
    out["D_hops_node_os"] = dict(diff(items, T.get(HOPS, []), arms, "A_sql", "S_T"), label=HOPS_LABEL, verdict=None)
    out["C3_per_type"] = {t: {"S_T_minus_A_sql": diff(items, tid, arms, "S_T", "A_sql"),
                              "S_T_minus_A_page": diff(items, tid, arms, "S_T", "A_page"),
                              "outcomes": {a: dict(sorted(Counter(outcome(arms[a].get(i), READER[a]) if i in arms[a]
                                                                  else "missing" for i in tid).items()))
                                           for a in READER}}
                          for t, tid in T.items()}
    out["agents"] = {a: agent_report(items, arms[a], ids) for a in ("A_sql", "A_page")}
    out["reused_rows"] = {a: {"rows": sum(1 for i in ids if i in arms[a]),
                              "invalid": sum(1 for i in ids if i in arms[a] and not arms[a][i].get("valid"))}
                          for a in ("S_T", "R_f_T")}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("items", "s-t", "rf-t", "a-sql", "a-page", "out"):
        ap.add_argument("--" + x, required=True)
    a = ap.parse_args(argv)
    items = load(a.items)
    arms = {"S_T": load(a.s_t), "R_f_T": load(a.rf_t), "A_sql": load(a.a_sql), "A_page": load(a.a_page)}
    for name, rows in arms.items():
        extra = set(rows) - set(items)
        assert not extra, f"{name}: {len(extra)} ids not in the items"
    Path(a.out).write_text(json.dumps(score(items, arms), indent=1, sort_keys=True, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
