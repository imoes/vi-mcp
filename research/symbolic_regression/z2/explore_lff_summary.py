"""EXPLORATORY summary of the LFF shadow runs (binder_g/binder_g2_lff_shadow.py) on g8e (docs/RESEARCH_Z2_2026-12-03.md §3).
Per finished run: does it reproduce the original g8e binder-G2 run (solved, evals, program)? Totals of counted evaluations and of
shadow-skippable ones; per solved run the skippable share. For tasks with all 10 seeds finished: the task median of evals and of
lff_value (evals - skippable, solved runs only; CENSOR otherwise) against gp2's g8e median (RESULT_G8E.json), i.e. the Z2-style
count with and without the prune. A run that hit the budget unsolved might solve with the freed budget; the shadow cannot tell
(counted as 'budget_bound').
usage: explore_lff_summary.py LFF_DIR G8E_RUNS_DIR RESULT_G8E.json
"""
import glob
import json
import os
import statistics as st
import sys

CENSOR = 15100


def main(d, orig, result):
    gp2 = {t: v["gp2"] for t, v in json.load(open(result))["per_task"].items()}
    runs = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        if os.path.basename(f).startswith("smoke"):
            continue
        r = json.load(open(f)); runs[(r["task"], r["seed"])] = r
    same, diff, ev, sk, shares, budget_bound = 0, [], 0, 0, [], 0
    for (t, s), r in runs.items():
        o = json.load(open(os.path.join(orig, f"{t}_{s}.json")))
        if (o["solved"], o["evals"], o.get("program")) == (r["solved"], r["evals"], r.get("program")):
            same += 1
        else:
            diff.append([t, s])
        ev += r["evals"]; k = r.get("lff_skippable", 0); sk += k
        if r["solved"] and r["evals"]:
            shares.append(k / r["evals"])
        if not r["solved"] and k > 0:
            budget_bound += 1
    full = sorted({t for t, _s in runs if all((t, s) in runs for s in range(10))})
    per_task, cnt = {}, {"fewer_orig": 0, "fewer_lff": 0}
    for t in full:
        mo = st.median(runs[(t, s)]["evals"] if runs[(t, s)]["solved"] else CENSOR for s in range(10))
        ml = st.median(runs[(t, s)]["lff_value"] for s in range(10))
        per_task[t] = {"orig_median": mo, "lff_median": ml, "gp2_median": gp2[t]}
        cnt["fewer_orig"] += mo < gp2[t]; cnt["fewer_lff"] += ml < gp2[t]
    print(json.dumps({"label": "exploratory LFF shadow on g8e; not a registered test", "runs": len(runs),
                      "reproduce_original": same, "differ": diff, "evals_total": ev, "skippable_total": sk,
                      "skippable_share_of_all_evals": round(sk / ev, 4) if ev else None,
                      "solved_runs": len(shares), "solved_runs_with_skips": sum(x > 0 for x in shares),
                      "median_skippable_share_solved": round(st.median(shares), 4) if shares else None,
                      "unsolved_runs_with_skips_budget_bound": budget_bound,
                      "tasks_all_10_seeds": len(full), "z2_style_count_on_these_tasks": cnt, "per_task": per_task},
                     indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:4])
