"""Z13-2 scoring (PREREG_Z13_2 §5–7): counts only, no names.

  python3 scripts/z13_2_score.py --items I --s S.jsonl --rf RF.jsonl [--rk RK.jsonl] [--o O.jsonl]
                                 [--s-small SS.jsonl --rf-small RFS.jsonl] [--s-unres SU.jsonl] [--repeat-s A.jsonl ...] --out OUT.json

  outcome per row: right | wrong | abstain (named state, unknown, no_answer) | invalid; items whose reference is a named state are
  reference drift (counted, not scored)
  H1   right(S) − right(R_f), paired, pooled; 95 % CI by resampling anchor entities (10,000, seed "z13-2-2026"); holds iff lower > 0
  H2   wrong(S) ≤ 1 % of scored items and the one-sided 95 % Clopper–Pearson upper bound ≤ 2 %
  H3   every S non-answer is a named state (and every coverage-qualified set carries its coverage)
  per type: the same difference with exact McNemar p, Holm over the types with ≥ 20 paired items except agree (descriptive)
  STAR: (S_small − R_f_small) − (S − R_f), paired, anchor-clustered CI
  by cause (descriptive): every translating arm's outcomes split by its goal atom (right, none, wrong type, wrong entity, ...)
  S_unres (descriptive): S with the grammar before development change 8; S − S_unres measures what the string match adds
  row sets: everything is scored over the item file's ids; per arm, rows whose id is no longer an item are named and not scored,
  and items without a row are counted. STAR states its common id set (count, sha256, how many scored items it leaves out)
"""
import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from z13_score import cp_upper, mcnemar

S_WRONG = ("wrong", "wrong_coverage")
R_WRONG = ("wrong", "wrong_bare_none", "malformed")
NAMED = ("unknown_entity", "ambiguous_entity", "fetch_cap_reached", "no_goal")
CLUSTER = {"count_guests": "node", "count_stopped": "node", "absent_unit": "node", "with_image": "node",
           "count_containers": "host", "agree": "guest", "node_os": "image"}


def outcome(row, reader):
    if row is None or not row.get("valid"):
        return "invalid"
    sc = row["score"]
    if sc == "reference_state":
        return "drift"
    if sc == "right":
        return "right"
    if sc in (R_WRONG if reader else S_WRONG):
        return "wrong"
    return "abstain"


def load(p):
    return {r["id"]: r for r in map(json.loads, open(p))} if p else {}


def boot(diffs, clusters, n=10_000, seed="z13-2-2026"):
    by = defaultdict(list)
    for d, c in zip(diffs, clusters):
        by[c].append(d)
    keys = sorted(by)
    if not keys:
        return None, None
    rnd, stats = random.Random(seed), []
    for _ in range(n):
        tot = cnt = 0
        for _k in keys:
            d = by[keys[rnd.randrange(len(keys))]]
            tot += sum(d)
            cnt += len(d)
        stats.append(100 * tot / cnt)
    stats.sort()
    return round(stats[int(0.025 * n)], 2), round(stats[int(0.975 * n) - 1], 2)


def holm(ps):
    order = sorted(ps, key=lambda k: ps[k])
    out, m, run = {}, len(ps), 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 6)
    return out


def paired(items, a, b, a_reader, b_reader, ids=None):
    ids = [i for i in (ids or items) if outcome(a.get(i), a_reader) not in ("invalid", "drift")
           and outcome(b.get(i), b_reader) not in ("invalid", "drift")]
    x = [int(outcome(a[i], a_reader) == "right") for i in ids]
    y = [int(outcome(b[i], b_reader) == "right") for i in ids]
    cl = [f'{items[i]["type"]}:{items[i]["args"][CLUSTER[items[i]["type"]]]}' for i in ids]
    lo, hi = boot([p - q for p, q in zip(x, y)], cl)
    b_ = sum(1 for p, q in zip(x, y) if p and not q)
    c_ = sum(1 for p, q in zip(x, y) if q and not p)
    n = len(ids)
    return {"n": n, "first_right": sum(x), "second_right": sum(y), "first_only": b_, "second_only": c_,
            "mcnemar_p": mcnemar(b_, c_), "diff_points": round(100 * (sum(x) - sum(y)) / n, 2) if n else None,
            "ci95_points": [lo, hi], "clusters": len(set(cl))}


def goal_cause(item, row):
    """Why a translating arm's goal atom was what it was: goal_right, goal_none, wrong_type, wrong_entity, wrong_second_arg."""
    g, want = row.get("goal"), tuple(item["goal"])
    if g is None:
        return "goal_none"
    g = tuple(g)
    if g == want:
        return "goal_right"
    if g[0] != want[0]:
        return "wrong_type"
    return "wrong_entity" if g[1] != want[1] else "wrong_second_arg"


def by_cause(items, rows, ids):
    """Outcomes of a translating arm (S, S_small, S_unres) split by the cause in its goal atom; every row lands in one cell."""
    c = Counter()
    for i in ids:
        r = rows.get(i)
        o = outcome(r, False)
        c[f"{o}/{goal_cause(items[i], r) if o not in ('invalid', 'drift') else '-'}"] += 1
    return dict(sorted(c.items()))


def row_sets(items, arms):
    """Every arm's rows against the item file: rows of ids that are no longer items (e.g. development change 7 left out two
    consistency items, whose rows stay in older run files) are counted and named, never scored; items without a row are counted.
    Scoring and every pairing run over the item file's ids only."""
    out = {}
    for name, rows in arms.items():
        if rows:
            outside = sorted(set(rows) - set(items))
            out[name] = {"rows": len(rows), "outside_items": outside, "items_without_row": len(set(items) - set(rows))}
    return out


def arm_table(items, rows, reader):
    t = defaultdict(Counter)
    for i, it in items.items():
        if i in rows:
            t[it["type"]][outcome(rows[i], reader)] += 1
            t[it["type"]]["score:" + str(rows[i].get("score"))] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(t.items())}


def shortcut(items):
    """A constant most-frequent answer per type (MuSiQue's DiRe point): its right count over the scored items."""
    out = {}
    by = defaultdict(list)
    for it in items.values():
        if "answer" in it["reference"]:
            by[it["type"]].append(json.dumps(it["reference"]["answer"], sort_keys=True))
    for t, answers in sorted(by.items()):
        c = Counter(answers).most_common(1)[0]
        out[t] = {"n": len(answers), "right": c[1]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("items", "s", "rf", "out"):
        ap.add_argument("--" + x, required=True)
    for x in ("rk", "o", "s-small", "rf-small", "s-unres"):
        ap.add_argument("--" + x)
    ap.add_argument("--repeat-s", nargs="*", default=[])
    a = ap.parse_args(argv)
    items = load(a.items)
    S, RF, RK, O = load(a.s), load(a.rf), load(a.rk), load(a.o)
    SS, RFS, SU = load(a.s_small), load(a.rf_small), load(a.s_unres)
    scored = [i for i in items if "state" not in items[i]["reference"]]
    out = {"items": len(items), "reference_drift": len(items) - len(scored)}
    out["row_sets"] = row_sets(items, {"S": S, "R_f": RF, "R_k": RK, "O": O, "S_small": SS, "R_f_small": RFS, "S_unres": SU})
    so = Counter(outcome(S.get(i), False) for i in scored)
    out["S"] = dict(so)
    out["arms"] = {"S": arm_table(items, S, False), "R_f": arm_table(items, RF, True)}
    if RK:
        out["arms"]["R_k"] = arm_table(items, RK, True)
    if O:
        out["arms"]["O"] = arm_table(items, O, False)
    out["H1"] = paired(items, S, RF, False, True, scored)
    out["H1"]["holds"] = out["H1"]["ci95_points"][0] is not None and out["H1"]["ci95_points"][0] > 0
    n = sum(v for k, v in so.items() if k in ("right", "wrong", "abstain"))
    w = so.get("wrong", 0)
    out["H2"] = {"wrong": w, "n": n, "cp_upper95": round(cp_upper(w, n), 4) if n else None,
                 "holds": n > 0 and w <= 0.01 * n and cp_upper(w, n) <= 0.02}
    bad = 0
    for i in scored:
        r = S.get(i)
        if not r or not r.get("valid") or r["score"] == "right":
            continue
        st = r["result"]["state"]
        if st not in ("answered",) + NAMED or (st == "fetch_cap_reached" and not r["result"].get("needs")):
            bad += 1
    out["H3"] = {"unexplained": bad, "holds": bad == 0}
    out["S_by_cause"] = by_cause(items, S, scored)
    per = {t: paired(items, S, RF, False, True, [i for i in scored if items[i]["type"] == t]) for t in sorted(CLUSTER)}
    ps = {t: v["mcnemar_p"] for t, v in per.items() if t != "agree" and v["n"] >= 20}
    out["per_type"] = per
    out["per_type_holm"] = holm(ps) if ps else {}
    if RK:
        out["R_k_vs_R_f"] = paired(items, RK, RF, True, True, scored)
    if O:
        out["O_vs_S"] = paired(items, O, S, False, False, scored)
        out["goal"] = {"right_first": sum(1 for i in scored if S.get(i, {}).get("goal_right_first")),
                       "right_final": sum(1 for i in scored if S.get(i, {}).get("goal_right")), "n": len(scored),
                       "by_type_lang_form": {k: dict(v) for k, v in sorted(_goal_cells(items, S, scored).items())}}
    if SS and RFS:
        out["arms"]["S_small"] = arm_table(items, SS, False)
        out["arms"]["R_f_small"] = arm_table(items, RFS, True)
        sso = Counter(outcome(SS.get(i), False) for i in scored)
        out["S_small"] = dict(sso)
        out["S_small_by_cause"] = by_cause(items, SS, scored)
        out["small_H1"] = paired(items, SS, RFS, False, True, scored)
        out["small_per_type"] = {t: paired(items, SS, RFS, False, True, [i for i in scored if items[i]["type"] == t])
                                 for t in sorted(CLUSTER)}
        out["small_goal"] = {"right_first": sum(1 for i in scored if SS.get(i, {}).get("goal_right_first")),
                             "right_final": sum(1 for i in scored if SS.get(i, {}).get("goal_right")), "n": len(scored)}
        ids = [i for i in scored if all(outcome(r.get(i), rd) not in ("invalid", "drift")
                                        for r, rd in ((S, False), (RF, True), (SS, False), (RFS, True)))]
        r = lambda rows, rd, i: int(outcome(rows[i], rd) == "right")  # noqa: E731
        d = [(r(SS, False, i) - r(RFS, True, i)) - (r(S, False, i) - r(RF, True, i)) for i in ids]
        cl = [f'{items[i]["type"]}:{items[i]["args"][CLUSTER[items[i]["type"]]]}' for i in ids]
        out["STAR"] = {"n": len(ids), "ids": "item-file ids where S, R_f, S_small and R_f_small all have a scored row",
                       "ids_sha256": hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest(),
                       "excluded": len(scored) - len(ids),"gain_small_points": round(100 * sum(r(SS, False, i) - r(RFS, True, i) for i in ids) / len(ids), 2)
                       if ids else None,
                       "gain_27b_points": round(100 * sum(r(S, False, i) - r(RF, True, i) for i in ids) / len(ids), 2) if ids else None,
                       "difference_ci95_points": list(boot(d, cl))}
    if SU:
        out["arms"]["S_unres"] = arm_table(items, SU, False)
        out["S_unres_by_cause"] = by_cause(items, SU, scored)
        out["S_unres_goal"] = {"right_first": sum(1 for i in scored if SU.get(i, {}).get("goal_right_first")),
                               "right_final": sum(1 for i in scored if SU.get(i, {}).get("goal_right")), "n": len(scored)}
        out["S_vs_S_unres"] = paired(items, S, SU, False, False, scored)
    out["shortcut"] = shortcut({i: items[i] for i in scored})
    if a.repeat_s:
        rep = [load(p) for p in a.repeat_s]
        out["repeat_goal"] = [{"n": len(rr), "mismatch": sum(1 for i, x in rr.items() if x.get("valid") and S.get(i, {}).get("goal") != x["goal"])}
                              for rr in rep]
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def _goal_cells(items, S, ids):
    c = defaultdict(Counter)
    for i in ids:
        if i in S and S[i].get("valid"):
            k = f'{items[i]["type"]}/{items[i]["lang"]}/{items[i]["form"]}'
            c[k]["n"] += 1
            c[k]["right"] += bool(S[i]["goal_right"])
    return c


if __name__ == "__main__":
    main()
