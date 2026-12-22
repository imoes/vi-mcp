"""Score CT S0 exactly as PREREG_CT_S0.md says: paired exact McNemar (two-sided binomial on discordant pairs), Holm over H1–H4,
then the descriptive tables. Reads one or more result files of ct_s0.py (the shards) and the items file.

usage: analyze_s0.py ITEMS.jsonl OUT1.jsonl [OUT2.jsonl ...]"""
import collections
import json
import math
import sys


def binom_two_sided(k, n):
    """exact two-sided binomial test p for k successes in n trials at p = 0.5"""
    if n == 0:
        return 1.0
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    obs = pk[k]
    return min(1.0, sum(p for p in pk if p <= obs * (1 + 1e-12)))


def mcnemar(a, b, ids):
    """a, b: dict id -> bool. Returns (a only, b only, p)"""
    a_only = sum(1 for i in ids if a[i] and not b[i])
    b_only = sum(1 for i in ids if b[i] and not a[i])
    return a_only, b_only, binom_two_sided(min(a_only, b_only), a_only + b_only)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def failure_class(call):
    fb = call.get("feedback")
    if fb is None:
        return "ok"
    if fb == "budget":
        return "budget"
    for key, name in (("clingo error", "syntax/ground error"), ("did not finish", "timeout"), ("UNSATISFIABLE", "unsat"),
                      ("more than one answer set", "several models"), ("no answer/1", "no answer"), ("holds for", "several answers")):
        if key in fb:
            return name
    return "other"


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[1])}
    res = {}
    for path in sys.argv[2:]:
        for l in open(path):
            r = json.loads(l)
            if r["sample"] == 0:
                res[(r["id"], r["arm"])] = r
    ids = sorted(i for i in items if all((i, a) in res for a in ("Pcot", "P", "C1", "C1sim")))
    missing = len(items) - len(ids)
    corr = {arm: {i: res[(i, arm)]["correct"] for i in ids} for arm in ("Pcot", "P", "C1", "C1sim")}
    corr["C0"] = {i: res[(i, "C1")]["C0_correct"] for i in ids}
    corr["C1sim_run"] = {i: res[(i, "C1sim")]["program_correct"] for i in ids}
    tests = [("S0-H1 C1 > Pcot", "C1", "Pcot"), ("S0-H2 C1sim run > C1sim stated", "C1sim_run", "C1sim"),
             ("S0-H3 C1 > C0", "C1", "C0"), ("S0-H4 C1 > P (thinking)", "C1", "P")]
    rows = [(name, *mcnemar(corr[a], corr[b], ids)) for name, a, b in tests]
    adj = holm([r[3] for r in rows])
    print(f"items scored: {len(ids)} of {len(items)} (missing {missing})")
    print("\naccuracy per arm:")
    for arm in ("Pcot", "P", "C0", "C1", "C1sim", "C1sim_run"):
        print(f"  {arm:10s} {sum(corr[arm].values()):3d}/{len(ids)}")
    print("\ntests (exact McNemar, two-sided; Holm over H1–H4):")
    for (name, ao, bo, p), pa in zip(rows, adj):
        direction = "as predicted" if ao > bo else ("opposite" if bo > ao else "tie")
        print(f"  {name:32s} first-only {ao:3d}  second-only {bo:3d}  p {p:.3g}  Holm p {pa:.3g}  {direction}"
              f"  -> {'holds' if pa < 0.05 and ao > bo else 'not shown'}")
    print("\naccuracy by depth × surface (C1 / Pcot / P / C1sim / C0):")
    cells = collections.defaultdict(list)
    for i in ids:
        cells[(items[i]["depth"], items[i]["surface"])].append(i)
    for key in sorted(cells):
        g = cells[key]
        f = lambda arm: f"{sum(corr[arm][i] for i in g)}/{len(g)}"  # noqa: E731
        edge = 0.1 < sum(corr["C1"][i] for i in g) / len(g) < 0.9
        print(f"  depth {key[0]} {key[1]:3s}: {f('C1'):6s} {f('Pcot'):6s} {f('P'):6s} {f('C1sim'):6s} {f('C0'):6s}"
              f"{'  edge' if edge else ''}")
    print("\nbudget hits, tokens, seconds (mean):")
    for arm in ("Pcot", "P", "C1", "C1sim"):
        rs = [res[(i, arm)] for i in ids]
        print(f"  {arm:6s} hits {sum(r['budget_hit'] for r in rs):3d}  tokens {sum(r['tokens'] for r in rs) / len(rs):7.1f}"
              f"  sec {sum(r['sec'] for r in rs) / len(rs):6.1f}")
    print("\nC1 call outcomes (all calls) and rounds used:")
    cls = collections.Counter(failure_class(c) for i in ids for c in res[(i, "C1")]["calls"])
    print("  " + ", ".join(f"{k} {v}" for k, v in cls.most_common()))
    print("  rounds: " + ", ".join(f"{k}: {v}" for k, v in sorted(collections.Counter(res[(i, 'C1')]['rounds_used'] for i in ids).items())))


if __name__ == "__main__":
    main()
