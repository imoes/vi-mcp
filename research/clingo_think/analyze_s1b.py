"""Score CT S1 part B exactly as PREREG_CT_S1B.md says. Input: a directory with <arm>_s<seed>.eval.json for arms D, G, GR and
seeds 0, 1, 2 (s1b.py eval output). Primary: seed 0, paired by item, exact two-sided McNemar, Holm over H1B–H4B; a hypothesis holds
only if Holm p < 0.05 in seed 0 AND the same direction in seeds 1 and 2. Then descriptive tables.

usage: analyze_s1b.py RUNS_DIR"""
import json
import math
import sys
from pathlib import Path

ARMS = ("D", "G", "GR")
SEEDS = (0, 1, 2)


def binom_two_sided(k, n):
    if n == 0:
        return 1.0
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in pk if p <= pk[k] * (1 + 1e-12)))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def main():
    d = Path(sys.argv[1])
    res = {(a, s): json.loads((d / f"{a}_s{s}.eval.json").read_text()) for a in ARMS for s in SEEDS
           if (d / f"{a}_s{s}.eval.json").exists()}
    missing = [(a, s) for a in ARMS for s in SEEDS if (a, s) not in res]
    if missing:
        print("MISSING runs:", missing)

    def per_item(arm, seed, sets, cond):
        r = res.get((arm, seed))
        if r is None:
            return None
        return {it["id"]: bool(it.get(cond)) for t in sets for it in r["sets"][t]["items"]}

    tests = [("S1-H1B testD7: G none > D", ("G", ("testD7",), "none"), ("D", ("testD7",), "none")),
             ("S1-H2B testD5: G none > D", ("G", ("testD5",), "none"), ("D", ("testD5",), "none")),
             ("S1-H3B D5+D7: GR rep > GR none", ("GR", ("testD5", "testD7"), "rep"), ("GR", ("testD5", "testD7"), "none")),
             ("S1-H4B D5+D7: GR rep > GR perm", ("GR", ("testD5", "testD7"), "rep"), ("GR", ("testD5", "testD7"), "perm"))]
    rows = []
    for name, (a1, s1, c1), (a2, s2, c2) in tests:
        seedres = {}
        for s in SEEDS:
            x, y = per_item(a1, s, s1, c1), per_item(a2, s, s2, c2)
            if x is None or y is None:
                seedres[s] = None; continue
            ids = sorted(x)
            first = sum(1 for i in ids if x[i] and not y[i]); second = sum(1 for i in ids if y[i] and not x[i])
            seedres[s] = (sum(x.values()), sum(y.values()), first, second, binom_two_sided(min(first, second), first + second))
        rows.append((name, seedres))
    adj = holm([r[1][0][4] if r[1].get(0) else 1.0 for r in rows])
    print("tests (seed 0: exact two-sided McNemar by item, Holm over H1B-H4B; replication: same direction in seeds 1 and 2):")
    for (name, sr), pa in zip(rows, adj):
        s0 = sr.get(0)
        repl = all(sr.get(s) and sr[s][0] > sr[s][1] for s in (1, 2))
        holds = bool(s0) and pa < 0.05 and s0[0] > s0[1] and repl
        print(f"  {name}")
        for s in SEEDS:
            v = sr.get(s)
            print(f"    seed {s}: " + ("missing" if v is None else f"solved {v[0]} vs {v[1]}  only-first {v[2]}  only-second {v[3]}  p {v[4]:.4g}"))
        print(f"    Holm p (seed 0) {pa:.4g}; replicated in seeds 1 and 2: {repl} -> {'holds' if holds else 'not shown'}")
    print("\nsolved per arm, condition, test file and surface (seeds 0/1/2):")
    for arm in ARMS:
        for cond in ("none", "rep", "perm"):
            if (cond == "rep" and arm == "D") or (cond == "perm" and arm != "GR"):
                continue
            for t in ("testI", "testD5", "testD7"):
                cells = []
                for surf in ("sym", "nl"):
                    vals = []
                    for s in SEEDS:
                        r = res.get((arm, s))
                        vals.append("-" if r is None else str(sum(1 for it in r["sets"][t]["items"] if it["surface"] == surf and it.get(cond))))
                    cells.append(f"{surf} {'/'.join(vals)}")
                print(f"  {arm:3s} {cond:5s} {t:7s} " + "   ".join(cells) + "  (of 300 each)")
    # PREREG_CT_S1B_AMEND2: seeds 0 and 1 ran on the RTX 3070, seed 2 on the RTX 3060 (every arm the same GPU mix). Per GPU and
    # pooled; cross-GPU nondeterminism is not separated from seed variance.
    print("\nGPU per run (env.gpu, torch/transformers/peft/clingo):")
    for (arm, s), r in sorted(res.items()):
        e = r.get("env", {})
        print(f"  {arm:3s} s{s}: {e.get('gpu')}  {e.get('torch')} {e.get('transformers')} {e.get('peft')} {e.get('clingo')}")
    print("\nsolved (sym+nl, of 600 per test file): mean of seeds 0-1 (RTX 3070) | seed 2 (RTX 3060) | pooled mean of seeds 0-2:")
    for arm in ARMS:
        for cond in ("none", "rep", "perm"):
            if (cond == "rep" and arm == "D") or (cond == "perm" and arm != "GR"):
                continue
            cells = []
            for t in ("testI", "testD5", "testD7"):
                v = {s: sum(1 for it in res[(arm, s)]["sets"][t]["items"] if it.get(cond)) for s in SEEDS if (arm, s) in res}
                a01 = [v[s] for s in (0, 1) if s in v]
                f = lambda xs: f"{sum(xs) / len(xs):.1f}" if xs else "-"  # noqa: E731
                cells.append(f"{t} {f(a01)} | {v.get(2, '-')} | {f(list(v.values()))}")
            print(f"  {arm:3s} {cond:5s} " + "   ".join(cells))
    print("\nundertraining guard (seed 0 testI solved share, 'none'):")
    for arm in ARMS:
        r = res.get((arm, 0))
        if r:
            sh = r["sets"]["testI"]["solved"].get("none", 0) / r["sets"]["testI"]["n"]
            print(f"  {arm:3s} {sh:.3f}{'  < 0.5: not learned in one epoch' if sh < 0.5 else ''}")


if __name__ == "__main__":
    main()
