"""DESCRIPTIVE ceiling of Z2 on g8h (docs/RESEARCH_Z2_2026-12-03.md §1), from the finished CPU arms only:
gp2 U (arm G, first_solution.evals via score_portfolio.gval) and binder-G2 alone (the TB fallback run, all 400 pairs).
No teacher output is read. Not a registered analysis; it does not replace score_z2hy.py.
Per task: gp2's median over seeds 0-9 and binder-G2's median (CENSOR 15,100).
- unbeatable: gp2 median <= 1 (every arm counts at least 1 evaluation per seed, so no median can be lower);
- gp2_censor: gp2 median = CENSOR (any method whose median is a solve wins);
- band of gp2's median, and binder-G2 alone vs gp2, and '8 + binder-G2' (a teacher that never verifies) vs gp2.
usage: ceiling_g8h.py TASKS_PY GP2_DIR BINDER_DIR
"""
import importlib.util
import json
import os
import statistics as st
import sys
from collections import Counter

SEEDS, K = range(10), 8
CENSOR = 15100  # = score_portfolio.CENSOR (not imported: score_portfolio needs scipy, the clingo venv has none)


def gval(g):  # = score_portfolio.gval, unchanged
    fs = (g or {}).get("first_solution")
    return fs["evals"] if g and g.get("solved") and fs else CENSOR


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def band(m):
    if m <= 1: return "<=1"
    if m <= 2: return "(1,2]"
    if m <= 4: return "(2,4]"
    if m <= 8: return "(4,8]"
    if m <= 100: return "(8,100]"
    if m < CENSOR: return "(100,CENSOR)"
    return "CENSOR"


def main(tasks_py, gdir, bdir):
    spec = importlib.util.spec_from_file_location("bt", tasks_py); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    tasks, kinds = sorted(m.TASKS), getattr(m, "KINDS", {})
    rows, missing = {}, []
    for t in tasks:
        g, b, b8 = [], [], []
        for s in SEEDS:
            gr = load(os.path.join(gdir, f"{t}_{s}_U.json"))
            if gr is None: missing.append(f"G {t} {s}")
            g.append(gval(gr))
            br = load(os.path.join(bdir, f"{t}_{s}.json"))
            if br is None: missing.append(f"B {t} {s}")
            bv = br["evals"] if br and br.get("solved") and br["evals"] < CENSOR else CENSOR
            b.append(bv); b8.append(K + bv if bv < CENSOR and K + bv < CENSOR else CENSOR)
        gm, bm, b8m = st.median(g), st.median(b), st.median(b8)
        cmp = lambda x: "fewer" if x < gm else ("tie" if x == gm else "more")
        rows[t] = {"kind": kinds.get(t, "?"), "gp2_median": gm, "gp2_solved_seeds": sum(v < CENSOR for v in g),
                   "binder_median": bm, "binder_solved_seeds": sum(v < CENSOR for v in b), "band": band(gm),
                   "binder_vs_gp2": cmp(bm), "eight_plus_binder_vs_gp2": cmp(b8m)}
    n = len(tasks)
    unbeat = [t for t, r in rows.items() if r["gp2_median"] <= 1]
    cens = [t for t, r in rows.items() if r["gp2_median"] >= CENSOR]
    both_cens = [t for t in cens if rows[t]["binder_median"] >= CENSOR]
    out = {"label": "descriptive ceiling from gp2 U and binder-G2 alone on g8h; no teacher output read; not a registered test",
           "tasks": n, "missing": missing,
           "unbeatable_gp2_median_le_1": len(unbeat), "unbeatable_tasks": unbeat,
           "upper_bound_any_method": n - len(unbeat),
           "gp2_censor": len(cens), "gp2_censor_tasks": cens, "gp2_and_binder_censor": both_cens,
           "gp2_median_bands": dict(Counter(r["band"] for r in rows.values())),
           "gp2_median_bands_by_kind": {k: dict(Counter(r["band"] for r in rows.values() if r["kind"] == k)) for k in sorted(set(kinds.values()))},
           "binder_alone_vs_gp2": dict(Counter(r["binder_vs_gp2"] for r in rows.values())),
           "eight_plus_binder_vs_gp2": dict(Counter(r["eight_plus_binder_vs_gp2"] for r in rows.values())),
           "rows": rows}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:4])
