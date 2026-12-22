"""Z13 scoring (PREREG_Z13 §5–7): one summary of the translated rows against the anchor's both@4, paired by question.

  python3 scripts/z13_score.py --questions Q --searches S --z Z.jsonl [--u U.jsonl] [--repeat R.jsonl] --out OUT.json

Reported (counts only, no names):
  validity     invalid rows per arm (≤ 5 %), repeat check (identical atoms on the repeated questions, ≤ 1 mismatch of 20)
  goal         goal right first round / final, per relation × language, repairs (rounds > 1), repairs right → wrong
  answers      per cut (k4, all): right / wrong / each named state
  H1           answer-right(Z4) − both@4(A), paired: McNemar counts, exact two-sided p, 95 % VM-clustered bootstrap CI
               (10,000 resamples, seed "z13-2026"); holds iff the lower bound > −2.0 points
  H2           wrong in Z4 ≤ 1 % of scored rows and the one-sided 95 % Clopper–Pearson upper bound ≤ 2 %
  H3           every non-answer has a named state; every unknown names its missing fact
  U vs Z       goal right final, exact McNemar
Questions whose reference is empty ("reference drift", PREREG §5) are excluded from scoring and counted.
"""
import argparse
import json
import random
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

from z13_feasibility import place
from z13_verbal import check, verbalise

STATES = ("answered", "contradiction", "unknown_host", "unknown_attr", "unknown_entity", "no_goal")


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def cp_upper(k, n, alpha=0.05):
    """One-sided Clopper–Pearson upper bound by bisection on the binomial CDF (standard library only)."""
    if n == 0 or k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(100):
        p = (lo + hi) / 2
        cdf = sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
        lo, hi = (p, hi) if cdf > alpha else (lo, p)
    return hi


def boot_ci(pairs, groups, n=10_000, seed="z13-2026"):
    """95 % CI of mean(x − y) in points, resampling VMs (clusters) with replacement."""
    by = defaultdict(list)
    for (x, y), g in zip(pairs, groups):
        by[g].append(x - y)
    keys = sorted(by)
    rnd = random.Random(seed)
    stats = []
    for _ in range(n):
        tot = cnt = 0
        for _k in keys:
            d = by[keys[rnd.randrange(len(keys))]]
            tot += sum(d)
            cnt += len(d)
        stats.append(100 * tot / cnt)
    stats.sort()
    return round(stats[int(0.025 * n)], 2), round(stats[int(0.975 * n) - 1], 2)


def load(path):
    return {r["id"]: r for r in map(json.loads, open(path))} if path else {}


def summarise(rows, both4, qs):
    valid = {i: r for i, r in rows.items() if r.get("valid")}
    scored = {i: r for i, r in valid.items() if r.get("ref_n", 0) > 0}
    g = Counter()
    by_rl = defaultdict(Counter)
    for r in scored.values():
        g["n"] += 1
        g["goal_right_first"] += r["goal_right_first"]
        g["goal_right"] += r["goal_right"]
        g["repaired"] += len(r["rounds"]) > 1
        g["repair_right_to_wrong"] += r["goal_right_first"] and not r["goal_right"]
        g["repair_wrong_to_right"] += r["goal_right"] and not r["goal_right_first"]
        g["final_error"] += bool(r["final_error"])
        g["goal_none"] += r["goal"] is None
        if r["rounds"] and "format_exact" in r["rounds"][0]:      # rows written before dev change 3 lack the field: not counted
            g["format_recorded"] += 1
            g["format_exact_first"] += r["rounds"][0]["format_exact"]
        by_rl[f'{r["relation"]}/{r["lang"]}']["n"] += 1
        by_rl[f'{r["relation"]}/{r["lang"]}']["goal_right"] += r["goal_right"]
    ans = {c: Counter(r[c]["score"] for r in scored.values()) for c in ("k4", "all")}
    verbal_fail = sum(1 for r in scored.values() for c in ("k4", "all")
                      if not check(verbalise(r[c], tuple(r["goal"]) if r["goal"] else None, r["lang"]), r[c]))
    h3_bad = sum(1 for r in scored.values() for c in ("k4", "all")
                 if r[c]["state"] not in STATES or (r[c]["state"].startswith("unknown_") and r[c]["state"] != "unknown_entity"
                                                    and not r[c]["missing"]))
    ids = sorted(scored)
    z = [int(scored[i]["k4"]["score"] == "right") for i in ids]
    a = [int(both4[i]) for i in ids]
    b = sum(1 for x, y in zip(z, a) if x and not y)
    c = sum(1 for x, y in zip(z, a) if y and not x)
    lo, hi = boot_ci(list(zip(z, a)), [qs[i]["vm"] for i in ids])
    wrong = ans["k4"]["wrong"]
    n = len(ids)
    return {"rows": len(rows), "invalid": len(rows) - len(valid), "reference_drift": len(valid) - len(scored),
            "goal": dict(g), "goal_by_relation_lang": {k: dict(v) for k, v in sorted(by_rl.items())},
            "answers": {k: dict(v) for k, v in ans.items()},
            "H1": {"z4_right": sum(z), "a_both4": sum(a), "n": n, "z4_only": b, "a_only": c, "mcnemar_p": mcnemar(b, c),
                   "diff_points": round(100 * (sum(z) - sum(a)) / n, 2) if n else None, "ci95_points": [lo, hi],
                   "holds": lo > -2.0},
            "H2": {"wrong": wrong, "n": n, "rate": round(wrong / n, 4) if n else None, "cp_upper95": round(cp_upper(wrong, n), 4),
                   "holds": n > 0 and wrong <= 0.01 * n and cp_upper(wrong, n) <= 0.02},
            "H3": {"unexplained": h3_bad, "holds": h3_bad == 0},
            "verbal_check_failures": verbal_fail}


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("questions", "searches", "z", "out"):
        ap.add_argument("--" + x, required=True)
    ap.add_argument("--u")
    ap.add_argument("--repeat")
    a = ap.parse_args(argv)
    qs = load(a.questions)
    both4 = {}
    for r in map(json.loads, open(a.searches)):
        if r.get("valid") and r["id"] in qs:
            on = place(r["ranked"], r["plan"])
            both4[r["id"]] = all(gd in on[:4] for gd in qs[r["id"]]["gold"])
    z, u = load(a.z), load(a.u)
    out = {"z": summarise(z, both4, qs)}
    if u:
        out["u"] = summarise(u, both4, qs)
        common = [i for i in z if i in u and z[i].get("valid") and u[i].get("valid")]
        b = sum(1 for i in common if u[i]["goal_right"] and not z[i]["goal_right"])
        c = sum(1 for i in common if z[i]["goal_right"] and not u[i]["goal_right"])
        out["u_vs_z_goal"] = {"n": len(common), "u_only": b, "z_only": c, "mcnemar_p": mcnemar(b, c)}
    if a.repeat:
        rep = load(a.repeat)
        mism = sum(1 for i, r in rep.items() if r.get("valid") and z.get(i, {}).get("goal") != r["goal"])
        out["repeat"] = {"n": len(rep), "mismatch": mism, "valid": mism <= 1}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
