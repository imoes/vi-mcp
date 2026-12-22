"""Exploratory (after RESEARCH_Z2_2026-12-04; decides nothing): what would combinations of the existing components have counted
on g8h? Reads only our own outputs (two teacher row files, binder-G2 result files, repair result files, gp2 result files), never
the blind task text, and prints no program text.

The unit is the pair (task, seed) on which the OTHER teacher (the stopped 27B run) is complete: 8 rows, or a verified row. On those
pairs every arm below can be computed from files that exist:
  T35+B      the registered TB: 35B samples (K = 8), then binder-G2: first verified index, else 8 + binder evals
  T27+B      the same with the 27B rows
  U16+B      27B and 35B samples interleaved, 27B first (27B#1, 35B#1, 27B#2, ...), 16 calls, then binder-G2: 16 + evals
  U8+B       the same, 4 samples of each (8 calls), then 8 + binder evals
  U16+RB     U16, then repair and binder-G2 interleaved one evaluation each (repair first) instead of binder alone; the repair
             result is TR's (seeded with the 35B samples only: a proxy, since a real U arm would also seed it with the 27B samples)
  T35+RB     the same fallback after the 35B samples alone (TR's repair, binder-G2 interleaved)
A binder or repair run that does not solve, or a total at or above CENSOR, counts CENSOR. G is gp2 U (score_portfolio.gval).
Per task: the median over the common seeds for every arm and for G, and also G's median over all 10 seeds. Count: tasks with
arm median < G median (same seeds). These are post hoc, descriptive, on 6-7 seeds per task: not a test.
Also: a paired seed bootstrap of the count (how thin it is), and the mean teacher calls per pair (calls up to the first verified
sample, else all of the arm's calls).
usage: explore_z2_union.py T35.jsonl T27.jsonl TB_DIR TR_DIR GP2_DIR
Standard library only (score_portfolio for gval and CENSOR).
"""
import collections
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "binder_g"))
from score_portfolio import CENSOR, gval  # noqa: E402

K, SEEDS = 8, range(10)


def rows_of(path):
    by = collections.defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        by[(r["task"], r["seed"])].append(r)
    return {k: sorted(v, key=lambda r: r["sample"]) for k, v in by.items()}


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def complete(rs):
    return rs is not None and (len(rs) >= K or any(r.get("verified") for r in rs))


def hits(rs, k):
    """verified flags of the first k samples (missing rows after a verified one do not matter: the arm stops there)."""
    out = [bool(r.get("verified")) for r in rs[:k]]
    return out + [False] * (k - len(out))


def first(flags):
    return next((i + 1 for i, f in enumerate(flags) if f), None)


def interleave(a, b):
    out = []
    for x, y in zip(a, b):
        out += [x, y]
    return out


def binder(tb, t, s):
    b = load(os.path.join(tb, f"{t}_{s}.json"))
    return b["evals"] if b and b.get("solved") else None


def repair_binder(tr, tb, t, s):
    """repair and binder interleaved one evaluation each, repair first; repair stops at its cap."""
    r, b = load(os.path.join(tr, f"{t}_{s}.json")), binder(tb, t, s)
    if r is None:
        return b
    rs = r["repair_evals"] if r.get("solved") else None
    cap = r.get("cap", 600)
    cands = []
    if rs is not None:
        bdone = min(rs - 1, b) if b is not None else rs - 1
        cands.append(rs + bdone)
    if b is not None:
        rdone = min(b, rs - 1 if rs is not None else cap)
        cands.append(b + rdone)
    return min(cands) if cands else None


def val(teacher_first, fallback, calls):
    if teacher_first is not None:
        return teacher_first
    if fallback is None or calls + fallback >= CENSOR:
        return CENSOR
    return calls + fallback


def main(t35p, t27p, tb, tr, g2):
    a35, a27 = rows_of(t35p), rows_of(t27p)
    tasks = sorted({t for t, _ in a35})
    arms = ["T35+B", "T27+B", "U16+B", "U8+B", "U16+RB", "T35+RB"]
    med, gmed, gall, nseeds = {a: {} for a in arms}, {}, {}, {}
    pairs, ncalls = {}, {a: [] for a in arms}
    for t in tasks:
        common = [s for s in SEEDS if complete(a27.get((t, s))) and complete(a35.get((t, s)))]
        nseeds[t] = len(common)
        v = {a: [] for a in arms}
        g = []
        for s in common:
            h35, h27 = hits(a35[(t, s)], K), hits(a27[(t, s)], K)
            b = binder(tb, t, s)
            rb = repair_binder(tr, tb, t, s)
            v["T35+B"].append(val(first(h35), b, K))
            v["T27+B"].append(val(first(h27), b, K))
            v["U16+B"].append(val(first(interleave(h27, h35)), b, 2 * K))
            v["U8+B"].append(val(first(interleave(h27[:4], h35[:4])), b, K))
            v["U16+RB"].append(val(first(interleave(h27, h35)), rb, 2 * K))
            v["T35+RB"].append(val(first(h35), rb, K))
            g.append(gval(load(os.path.join(g2, f"{t}_{s}_U.json"))))
            for a, flags in (("T35+B", h35), ("T27+B", h27), ("U16+B", interleave(h27, h35)), ("U8+B", interleave(h27[:4], h35[:4])),
                             ("U16+RB", interleave(h27, h35)), ("T35+RB", h35)):
                ncalls[a].append(first(flags) or len(flags))
        pairs[t] = {**v, "G": g}
        if not common:
            continue
        for a in arms:
            med[a][t] = st.median(v[a])
        gmed[t] = st.median(g)
        gall[t] = st.median(gval(load(os.path.join(g2, f"{t}_{s}_U.json"))) for s in SEEDS)
    counted = sorted(gmed)
    # how thin is the count? paired seed bootstrap: per task, draw 10 of its common seeds with replacement (the same draw for
    # the arm and G), take both medians, count wins; 2,000 replicates, random.Random(72).
    rng = random.Random(72)
    boot = {a: [] for a in arms}
    for _ in range(2000):
        draw = {t: [rng.randrange(nseeds[t]) for _ in SEEDS] for t in counted}
        for a in arms:
            boot[a].append(sum(st.median(pairs[t][a][i] for i in draw[t]) < st.median(pairs[t]["G"][i] for i in draw[t])
                               for t in counted))
    calls = {a: round(st.mean(c), 2) for a, c in ncalls.items()}
    out = {
        "bootstrap_count": {a: {"p_ge_35": sum(c >= 35 for c in boot[a]) / len(boot[a]),
                                "quantiles_5_50_95": [sorted(boot[a])[int(q * (len(boot[a]) - 1))] for q in (0.05, 0.5, 0.95)]}
                            for a in arms},
        "mean_teacher_calls_per_pair": calls,
        "tasks_with_common_seeds": len(counted),
        "common_seeds_per_task": dict(collections.Counter(nseeds[t] for t in counted)),
        "wins_vs_G_same_seeds": {a: sum(med[a][t] < gmed[t] for t in counted) for a in arms},
        "wins_vs_G_all_10_seeds": {a: sum(med[a][t] < gall[t] for t in counted) for a in arms},
        "per_task": {t: {"n": nseeds[t], "G_same": gmed[t], "G_all": gall[t], **{a: med[a][t] for a in arms}} for t in counted},
    }
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:6])
