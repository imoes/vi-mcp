"""Sizing for the DRAFT preregistration of H-Eff on a hard stratum (docs/PREREG_Z2_W2N_HARD_draft.md). Decides nothing.

Reads the stage 2 binder run of blind_z2b (OUT = the stage 2 output directory) and measures the cost of one job per arm:
  - every line of OUT/exits.txt is one launched job: "<arm> <set> <task> <seed> <status> <time>";
  - an ok job costs the `seconds` its result file records; a wall job costs the frozen per-run wall of 3,600 s;
  - the driver's own span (OUT/driver_stamps.txt, start and end lines) gives the measured throughput of 5 workers.
Then it projects a design: T tasks, S test seeds for arms b and p, K classification seeds for arm b, one shadow run per task.
  - mean cost per job of arm b, p and shadow, scaled by the job counts, divided by the workers;
  - the worst-case bound: every job at the 3,600 s wall.
  - optional N: post hoc stratum sizing on blind_z2b (seeds as run), for sizing the new set only.
usage: w2n_stage3_budget.py OUT T S K WORKERS [N]
"""
import datetime as dt
import json
import os
import statistics as st
import sys

WALL_S = 3600


def stamps(out):
    start = end = None
    with open(os.path.join(out, "driver_stamps.txt")) as f:
        for line in f:
            w = line.split()
            if not w:
                continue
            if w[0] == "start" and start is None:
                start = w[1]
            if w[0] == "end":
                end = w[1]
    return start, end


def parse(t):
    return dt.datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")


def main(out, T, S, K, workers, N=None):
    cost = {}
    with open(os.path.join(out, "exits.txt")) as f:
        for line in f:
            w = line.split()
            if len(w) < 5:
                continue
            arm, sset, task, seed, status = w[:5]
            if status == "ok":
                with open(os.path.join(out, arm, sset, "%s_%s.json" % (task, seed))) as g:
                    s = json.load(g)["seconds"]
            else:
                s = WALL_S
            cost.setdefault(arm, []).append((float(s), status))
    arms = {}
    for arm, v in sorted(cost.items()):
        xs = sorted(s for s, _ in v)
        arms[arm] = {"jobs": len(xs), "wall_jobs": sum(1 for _, k in v if k != "ok"),
                     "sum_h": round(sum(xs) / 3600, 2), "mean_s": round(st.mean(xs), 1),
                     "median_s": round(st.median(xs), 1), "p90_s": round(xs[int(0.9 * (len(xs) - 1))], 1)}
    start, end = stamps(out)
    span_h = (parse(end) - parse(start)).total_seconds() / 3600
    launched = sum(a["jobs"] for a in arms.values())
    job_sum_h = sum(a["sum_h"] for a in arms.values())
    measured = {"driver_start": start, "driver_end": end, "span_h": round(span_h, 2), "jobs_launched": launched,
                "jobs_per_16h": round(launched / span_h * 16, 1), "job_seconds_sum_h": round(job_sum_h, 2),
                "worker_h_available_5": round(5 * span_h, 2),
                "utilisation_5": round(job_sum_h / (5 * span_h), 3)}
    jobs = {"shadow": T, "b_test": T * S, "p_test": T * S, "b_class": T * K}
    work_h = (jobs["shadow"] * arms["shadow"]["mean_s"] + (jobs["b_test"] + jobs["b_class"]) * arms["b"]["mean_s"]
              + jobs["p_test"] * arms["p"]["mean_s"]) / 3600
    util = measured["utilisation_5"]
    n = sum(jobs.values())
    proj = {"T": T, "S": S, "K": K, "workers": workers, "jobs": jobs, "jobs_total": n,
            "job_seconds_h_at_stage2_means": round(work_h, 1),
            "wall_h_at_stage2_utilisation": round(work_h / workers / util, 1),
            "worst_case_wall_h_every_job_at_3600s": round(n * WALL_S / 3600 / workers, 1)}
    res = {"source": "stage 2 binder run, blind_z2b, arms as launched", "arms": arms, "measured": measured,
           "projection": proj}
    if N is not None:
        res["stratum_sizing"] = stratum(out, N)
    print(json.dumps(res, indent=1))


def stratum(out, N):
    """Sizing only, post hoc on a spent set: how many blind_z2b tasks have a B task median >= N over the seeds that were run?
    Task value per arm = median over the seeds that have a result file (seeds 7-9 were never launched and are left out here, unlike
    the frozen scorer, which counts them CENSOR). A task is co-covered when both medians are below CENSOR."""
    CENSOR = 15100
    vals = {}
    for arm in ("b", "p"):
        d = os.path.join(out, arm, "z2b")
        for fn in os.listdir(d):
            if not fn.endswith(".json") or fn.endswith(".solve.json"):
                continue
            task, seed = fn[:-5].rsplit("_", 1)
            with open(os.path.join(d, fn)) as g:
                r = json.load(g)
            vals.setdefault(task, {}).setdefault(arm, []).append(r["evals"] if r.get("solved") else CENSOR)
    co = {}
    for task, v in vals.items():
        if "b" in v and "p" in v:
            mb, mp = st.median(v["b"]), st.median(v["p"])
            if mb < CENSOR and mp < CENSOR:
                co[task] = (mb, mp)
    hard = {t: x for t, x in co.items() if x[0] >= N}
    return {"N": N, "tasks_with_files": len(vals), "co_covered": len(co), "co_covered_B_median_ge_N": len(hard),
            "P_below_B_in_stratum": sum(1 for x in hard.values() if x[1] < x[0]),
            "P_above_B_in_stratum": sum(1 for x in hard.values() if x[1] > x[0]),
            "median_ratio_in_stratum": round(st.median(x[1] / x[0] for x in hard.values()), 4) if hard else None,
            "note": "post hoc on blind_z2b; for sizing the new set only; never a verdict on stage 2"}


if __name__ == "__main__":
    if len(sys.argv) not in (6, 7):
        sys.exit(__doc__)
    N = int(sys.argv[6]) if len(sys.argv) == 7 else None
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), N)
