"""PREREG_portfolio_g8f analysis: sequential portfolio (binder-G2 + gp2 U fallback) vs gp2 U alone, computed from recorded runs.

One binder-G2 run (budget 15,000, unchanged) and one gp2 U run per task and seed. The portfolio is binder-G2 as configured,
interrupted after B evaluations; gp2 runs are interrupted nowhere (gp2 uses its budget only as a loop stop).
- P1 (binder first): binder-G2 solved with evals <= B -> value = binder evals; otherwise value = b_used + gp2 value.
- P2 (gp2 start phase first): gp2 solved in its start phase -> value = gp2 value; else binder-G2 solved with evals <= B ->
  value = S + binder evals (S = gp2 start_evals); otherwise value = b_used + gp2 value.
b_used = binder evals when it ended unsolved below B, else B; B for a binder run without result file. gp2 unsolved or missing,
or a value >= CENSOR -> CENSOR = 15,100. Task value = median over seeds.
H-P1 (primary, per portfolio): portfolio < gp2 U on task medians, scipy wilcoxon(alternative="less", zero_method="wilcox").
Z2 (counted): tasks with portfolio median < gp2 median >= 35. H-P2: solved seeds per task, portfolio > gp2, exact sign test.
Descriptive comparators from the portfolio literature (no decision attached):
- VBS (virtual best / oracle, cf. SATzilla's Oracle(S)): per run min(binder value, gp2 value); a bound no real schedule beats.
- IL (interleaving on one processor, cf. Gomes & Selman 2001): binder and gp2 alternate evaluations 1:1, binder first; when one
  engine has stopped, the other runs alone. Time of binder's k-th evaluation = 2k-1 while gp2 is still running, else G_tot + k;
  of gp2's k-th = 2k while binder is still running, else B_tot + k (G_tot/B_tot = total evaluations of the recorded run; a run
  without result file never stops). Value = the earlier solve time; CENSOR as above.
usage: score_portfolio.py BINDER_DIR GP2_GLOB GP2_REGEX TASKS_PY [--B 3200] [--seeds 10]"""
import argparse, glob, importlib.util, json, os, re, statistics as st
from math import comb
from scipy.stats import wilcoxon

CENSOR = 15100


def gval(g):
    fs = (g or {}).get("first_solution")
    return fs["evals"] if g and g.get("solved") and fs else CENSOR


def port(b, g, B, order):
    gv = gval(g)
    bsolved = b is not None and b["solved"] and b["evals"] <= B
    bused = B if b is None or b["solved"] or b["evals"] >= B else b["evals"]
    rest = bused + gv if gv < CENSOR else CENSOR
    if order == "P2":
        if g and g.get("first_in_start"):
            return gv
        S = g["start"]["start_evals"] if g else 0
        v = S + b["evals"] if bsolved else rest
    else:
        v = b["evals"] if bsolved else rest
    return v if v < CENSOR else CENSOR


def interleave(b, g):
    inf = float("inf")
    btot = b["evals"] if b is not None else inf
    gtot = g["evals"] if g is not None else inf
    tb = inf
    if b is not None and b["solved"]:
        k = b["evals"]; tb = 2 * k - 1 if k - 1 <= gtot else gtot + k
    tg = inf; k = gval(g)
    if k < CENSOR:
        tg = 2 * k if k <= btot else btot + k
    v = min(tb, tg)
    return v if v < CENSOR else CENSOR


def compare(xm, ym, xs, ys):
    diffs = [x - y for x, y in zip(xm, ym)]
    w = wilcoxon(xm, ym, alternative="less", zero_method="wilcox") if any(diffs) else None
    fewer = sum(x < y for x, y in zip(xm, ym)); more = sum(x > y for x, y in zip(xm, ym))
    up = sum(x > y for x, y in zip(xs, ys)); down = sum(x < y for x, y in zip(xs, ys))
    p2 = sum(comb(up + down, i) for i in range(up, up + down + 1)) / 2 ** (up + down) if up + down else 1.0
    return {"H1": {"statistic": None if w is None else float(w.statistic), "p_one_sided": None if w is None else float(w.pvalue),
                   "fewer": fewer, "more": more, "tie": len(xm) - fewer - more},
            "Z2": {"fewer": fewer, "needed": 35, "met": fewer >= 35},
            "H2": {"more_seeds": up, "fewer_seeds": down, "p_one_sided": p2, "holds": p2 < 0.05},
            "solved_runs": [sum(xs), sum(ys)], "median_of_task_medians": [st.median(xm), st.median(ym)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binder_dir"); ap.add_argument("gp2_glob"); ap.add_argument("gp2_regex"); ap.add_argument("tasks_py")
    ap.add_argument("--B", type=int, default=3200); ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("bt", a.tasks_py); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    tasks, kinds, n = list(m.TASKS), getattr(m, "KINDS", {}), a.seeds
    G = {}
    for f in glob.glob(a.gp2_glob):
        mm = re.search(a.gp2_regex, os.path.basename(f))
        if mm and mm.group(1) in m.TASKS and int(mm.group(2)) < n:
            G[(mm.group(1), int(mm.group(2)))] = json.load(open(f))
    Br = {}
    for t in tasks:
        for s in range(n):
            f = os.path.join(a.binder_dir, f"{t}_{s}.json")
            Br[(t, s)] = json.load(open(f)) if os.path.exists(f) else None
    gv = {k: gval(G.get(k)) for k in Br}
    bv = {k: (b["evals"] if b and b["solved"] else CENSOR) for k, b in Br.items()}
    gm = [st.median(gv[(t, s)] for s in range(n)) for t in tasks]
    gs = [sum(gv[(t, s)] < CENSOR for s in range(n)) for t in tasks]
    out = {"tasks": len(tasks), "seeds": n, "B": a.B, "CENSOR": CENSOR,
           "missing_binder_runs": sum(b is None for b in Br.values()), "missing_gp2_runs": sum(k not in G for k in Br)}
    per_task = {t: {"kind": kinds.get(t, "?"), "gp2": gm[i]} for i, t in enumerate(tasks)}
    for order in ("P1", "P2"):
        pv = {k: port(Br[k], G.get(k), a.B, order) for k in Br}
        pm = [st.median(pv[(t, s)] for s in range(n)) for t in tasks]
        ps = [sum(pv[(t, s)] < CENSOR for s in range(n)) for t in tasks]
        r = compare(pm, gm, ps, gs)
        r["by_kind_fewer"] = {k: sum(x < y for t, x, y in zip(tasks, pm, gm) if kinds.get(t) == k) for k in sorted(set(kinds.values()))}
        r["fallback_runs"] = sum(1 for k in Br if not (Br[k] and Br[k]["solved"] and Br[k]["evals"] <= a.B)
                                 and not (order == "P2" and G.get(k) and G[k].get("first_in_start")))
        out[order] = r
        for i, t in enumerate(tasks):
            per_task[t][order] = pm[i]
    # Holm over the two co-primary hypotheses H-W1 (P1) and H-W2 (P2), alpha 0.05 (PREREG_portfolio_g8f)
    ps = {k: (out[k]["H1"]["p_one_sided"] if out[k]["H1"]["p_one_sided"] is not None else 1.0) for k in ("P1", "P2")}
    (k1, p1), (k2, p2) = sorted(ps.items(), key=lambda x: x[1])
    adj = {k1: min(1.0, 2 * p1), k2: min(1.0, max(2 * p1, p2))}
    first = p1 < 0.025
    holds = {k1: first, k2: first and p2 < 0.05}
    out["holm"] = {"raw_p": ps, "adjusted_p": adj, "holds": holds,
                   "candidate": (min((k for k in holds if holds[k]), key=lambda k: adj[k]) if any(holds.values()) else None)}
    bm = [st.median(bv[(t, s)] for s in range(n)) for t in tasks]
    bs = [sum(bv[(t, s)] < CENSOR for s in range(n)) for t in tasks]
    out["binder_alone_descriptive"] = compare(bm, gm, bs, gs)
    for name, fn in (("vbs_descriptive", lambda k: min(bv[k], gv[k])), ("interleave_descriptive", lambda k: interleave(Br[k], G.get(k)))):
        v = {k: fn(k) for k in Br}
        xm = [st.median(v[(t, s)] for s in range(n)) for t in tasks]
        out[name] = compare(xm, gm, [sum(v[(t, s)] < CENSOR for s in range(n)) for t in tasks], gs)
        for i, t in enumerate(tasks):
            per_task[t][name.split("_")[0]] = xm[i]
    for i, t in enumerate(tasks):
        per_task[t]["binder"] = bm[i]
    out["per_task"] = per_task
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
