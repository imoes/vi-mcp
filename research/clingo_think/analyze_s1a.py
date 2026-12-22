"""Score CT S1 part A exactly as PREREG_CT_S1.md says. Input: a directory with <arm>_s<seed>.eval.json for arms D, F, G, GR and
seeds 0–9. Exact two-sided Wilcoxon signed-rank test on per-seed solved counts (pairs with difference 0 dropped, average ranks for
ties, exact null distribution by enumerating all sign assignments), Holm over H1–H4, then descriptive tables.

usage: analyze_s1a.py RUNS_DIR"""
import itertools
import json
import sys
from pathlib import Path

ARMS = ("D", "F", "G", "GR")
SEEDS = range(10)


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def wilcoxon_exact(a, b):
    """two-sided exact p for paired samples a, b; returns (W+, n_nonzero, p, median difference)"""
    d = [x - y for x, y in zip(a, b) if x != y]
    if not d:
        return 0.0, 0, 1.0, 0.0
    rk = ranks([abs(x) for x in d])
    wplus = sum(r for r, x in zip(rk, d) if x > 0)
    total = sum(rk)
    null = [sum(r for r, s in zip(rk, signs) if s) for signs in itertools.product((0, 1), repeat=len(d))]
    dev = abs(wplus - total / 2)
    p = sum(1 for w in null if abs(w - total / 2) >= dev - 1e-9) / len(null)
    srt = sorted(x - y for x, y in zip(a, b))
    med = (srt[len(srt) // 2] + srt[(len(srt) - 1) // 2]) / 2
    return wplus, len(d), p, med


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def main():
    d = Path(sys.argv[1])
    res = {}
    for arm in ARMS:
        for s in SEEDS:
            p = d / f"{arm}_s{s}.eval.json"
            res[(arm, s)] = json.loads(p.read_text()) if p.exists() else None
    missing = [k for k, v in res.items() if v is None]
    if missing:
        print("MISSING runs:", missing)
    incomplete = [k for k, v in res.items() if v is not None and any(x not in v["sets"] for x in ("testI", "testD5", "testD7"))]
    if incomplete:
        print("INCOMPLETE runs (a test file missing):", incomplete)

    def solved(arm, sset, cond):
        out = []
        for s in SEEDS:
            r = res[(arm, s)]
            if r is None or any(x not in r["sets"] for x in sset):
                out.append(None)  # missing run or test file: excluded from the pair, listed above
            else:
                out.append(sum(r["sets"][x]["solved"].get(cond, 0) for x in sset))
        return out

    tests = [("S1-H1 testD7: G none > D", ("G", ("testD7",), "none"), ("D", ("testD7",), "none")),
             ("S1-H2 testD5: G none > D", ("G", ("testD5",), "none"), ("D", ("testD5",), "none")),
             ("S1-H3 D5+D7: GR rep > GR none", ("GR", ("testD5", "testD7"), "rep"), ("GR", ("testD5", "testD7"), "none")),
             ("S1-H4 D5+D7: GR rep > GR perm", ("GR", ("testD5", "testD7"), "rep"), ("GR", ("testD5", "testD7"), "perm"))]
    rows = []
    for name, x, y in tests:
        a, b = solved(*x), solved(*y)
        pairs = [(u, v) for u, v in zip(a, b) if u is not None and v is not None]
        wp, n, p, med = wilcoxon_exact([u for u, _ in pairs], [v for _, v in pairs])
        rows.append((name, a, b, wp, n, p, med))
    adj = holm([r[5] for r in rows])
    print("tests (exact two-sided Wilcoxon over seeds; Holm over H1-H4):")
    for (name, a, b, wp, n, p, med), pa in zip(rows, adj):
        verdict = "holds" if pa < 0.05 and med > 0 else "not shown"
        print(f"  {name:32s} first {a}\n  {'':32s} second {b}\n  {'':32s} W+ {wp} n {n} median diff {med} p {p:.4g} Holm {pa:.4g} -> {verdict}")
    print("\nmean solved per seed (of 300) by arm, condition and test file:")
    for arm in ARMS:
        for cond in ("none", "rep", "perm"):
            line = []
            for sset in ("testI", "testD5", "testD7"):
                v = [x for x in solved(arm, (sset,), cond) if x is not None]
                if v and (cond == "none" or arm in ("G", "GR") and (cond == "rep" or arm == "GR")):
                    line.append(f"{sset} {sum(v) / len(v):6.1f}")
            if line:
                print(f"  {arm:3s} {cond:5s} " + "  ".join(line))
    print("\nbudget hits (mean per seed) and train seconds:")
    for arm in ARMS:
        rs = [res[(arm, s)] for s in SEEDS if res[(arm, s)]]
        if rs:
            bh = sum(sum(r["sets"][x]["budget_hits"] for x in r["sets"]) for r in rs) / len(rs)
            print(f"  {arm:3s} budget hits {bh:6.1f}")


if __name__ == "__main__":
    main()
