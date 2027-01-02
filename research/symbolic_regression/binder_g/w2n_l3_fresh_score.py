"""Scoring of the closing measurement on blind_z2f (docs/PLAN_Z2_L3_GATE.md section 6), through the frozen w2n_score.py, once,
after the last job. Written and frozen before the set exists (coordinating session, 2027-01-01).

Inputs are symlink directories, so that the frozen scorer reads exactly the runs that count:
  L3 (scorer arm "P")  the run's l3/z2f files whose final label in exits.txt is ok
  P  (scorer arm "B")  the run's p/z2f files whose final label is ok
  gp2 U (arm "G")      the gp2 U runs directory, unchanged ({task}_{seed}_U.json)
A job labelled wall, memory, nofile-twice or a crash is CENSOR even if a result file exists (section 6: "a code crash counts CENSOR
and is listed"); such files are listed.

Refuses unless: all 800 L3/P jobs of jobs.txt have a final label; the last driver start has an end line; no host ruling is open;
the task file has the frozen sha256 (W2N_Z2F_SHA); w2n_score.py and score_portfolio.py have their pinned sha256.

The criterion (section 6), from the frozen scorer's coverage only: C(L3) >= 35 -> "met under the goal changed on 2026-12-31",
otherwise "not met under the goal changed on 2026-12-31". The old goal stays recorded as not met, 21 of 40.
Reported beside it, never in the verdict: the count with at least 6 of 10 seeds solved for both binder arms; C(P), C(G); W/L/T of
L3 against gp2 U and against P; stops of all arms; median wall seconds of L3 and P (files present, and with every wall stop at
3,600 s); gp2 U gaps (missing files, named; they do not block the verdict); the chance stated beforehand.

Paths come from the environment (the repository is public):
  W2N_Z2F_TASKS, W2N_Z2F_SHA   the frozen task file and its sha256
  W2N_Z2F_G                    the gp2 U runs directory
usage: w2n_l3_fresh_score.py RUN_OUT SCORE_OUT [--made-up]
  --made-up  marks every output MADE-UP (test on made-up files); nothing else changes
"""
import json
import os
import statistics as stx
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from score_portfolio import CENSOR, gval  # noqa: E402
from w2n_l3_v0 import sha, stamp  # noqa: E402
from w2n_l3_fresh import N_TASKS, SET, open_rulings, task_file  # noqa: E402

SCORER = os.path.join(HERE, "w2n_score.py")
SCORER_SHA = "bf306a38bbe4ecd2de94bfda8be248fc67737d401dbee558fdc3bd16684a0329"
PORTFOLIO_SHA = "4966039dbeb3961132f8d0abc4ef7d8539118a0055fdf2dff139104124213022"
CRITERION = 35
WALL_S = 3600.0
CHANCE = {"pooled 79/100": 0.1271, "blind_z2b 34/40": 0.4325,
          "note": "point estimates under independence at a fixed rate; the rate is probably optimistic; not a strict upper "
                  "bound (docs/RESULT_Z2_L3_GATE.md section 4, corrected in 095a5a38)"}
SEEDS = range(10)


def load(p):
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        return json.load(f)


def bval(r):
    """the frozen scorer's binder pair value (w2n_score.bval): evals if solved below CENSOR, else CENSOR"""
    return r["evals"] if r and r.get("solved") and r["evals"] < CENSOR else CENSOR


def final_labels(path):
    lab = {}
    if os.path.isfile(path):
        for line in open(path):
            w = line.split()
            lab[(w[0], w[1], w[2], int(w[3]))] = w[4]
    return lab


def is_final(label):
    return label is not None and label != "nofile"


def main(run, out, made_up=False):
    tag = "MADE-UP TEST" if made_up else "closing measurement blind_z2f"
    if sha(SCORER) != SCORER_SHA or sha(os.path.join(HERE, "score_portfolio.py")) != PORTFOLIO_SHA:
        sys.exit("refused: the frozen scorer files differ from their pinned sha256")
    tasks = task_file()  # refuses unless sha256 == W2N_Z2F_SHA
    jobs = [tuple(line.split()) for line in open(os.path.join(run, "jobs.txt"))]
    if len(jobs) != 2 * N_TASKS * 10:
        sys.exit(f"refused: jobs.txt has {len(jobs)} rows, the plan says {2 * N_TASKS * 10}")
    labels = final_labels(os.path.join(run, "exits.txt"))
    open_jobs = [j for j in jobs if not is_final(labels.get((j[0], j[1], j[2], int(j[3]))))]
    if open_jobs:
        sys.exit(f"refused: {len(open_jobs)} jobs without a final label (first: {' '.join(open_jobs[0])})")
    stamps = open(os.path.join(run, "stamps.txt")).read().splitlines()
    starts = [i for i, s in enumerate(stamps) if s.startswith("start ")]
    if not starts or not any(s.startswith("end ") for s in stamps[starts[-1]:]):
        sys.exit("refused: the last driver start has no end line")
    if open_rulings(run):
        sys.exit(f"refused: open host rulings {open_rulings(run)}")
    gdir = os.environ["W2N_Z2F_G"]

    os.makedirs(out)
    d = {arm: os.path.join(out, "in", arm) for arm in ("l3", "p")}
    for p in d.values():
        os.makedirs(p)
    censor_with_file = []
    for (arm, s, t, sd), lab in sorted(labels.items()):
        src = os.path.join(run, arm, s, f"{t}_{sd}.json")
        if lab == "ok":
            if not os.path.isfile(src):
                sys.exit(f"refused: label ok without a result file: {arm} {s} {t} {sd}")
            os.symlink(os.path.abspath(src), os.path.join(d[arm], f"{t}_{sd}.json"))
        elif os.path.isfile(src):
            censor_with_file.append(f"{arm} {s} {t} {sd} {lab}")
    r = subprocess.run([sys.executable, "-I", SCORER, "--set", SET, tasks, d["p"], d["l3"], gdir,
                        "--out", os.path.join(out, "w2n_score.json")], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"refused: w2n_score.py failed: {r.stderr[-2000:]}")
    x = load(os.path.join(out, "w2n_score.json"))["sets"][0]
    medL, medP, medG = x["task_medians"]["P"], x["task_medians"]["B"], x["task_medians"]["G"]
    names = sorted(medL)
    cL, cP, cG = x["coverage"]["P"], x["coverage"]["B"], x["coverage"]["G"]

    # beside the verdict: seeds solved per task, coverage with at least 6 of 10 seeds, both binder arms
    nsol = {arm: {t: sum(bval(load(os.path.join(d[arm], f"{t}_{sd}.json"))) < CENSOR for sd in SEEDS) for t in names}
            for arm in d}
    six = {arm: sum(1 for t in names if nsol[arm][t] >= 6) for arm in d}
    five_cov = {arm: sorted(t for t in names if nsol[arm][t] == 5 and (medL if arm == "l3" else medP)[t] < CENSOR)
                for arm in d}

    def wlt(a, b):
        return {"W": sum(1 for t in names if a[t] < b[t]), "L": sum(1 for t in names if a[t] > b[t]),
                "T": sum(1 for t in names if a[t] == b[t])}

    stops = {arm: {} for arm in d}
    for (arm, s, t, sd), lab in labels.items():
        if lab != "ok":
            stops[arm].setdefault(lab, []).append(f"{t} {sd}")
    walls = {}
    for arm in d:
        secs = [load(os.path.join(d[arm], f))["seconds"] for f in sorted(os.listdir(d[arm]))]
        n_wall = len(stops[arm].get("wall", []))
        walls[arm] = {"files": len(secs), "median_files_only": stx.median(secs) if secs else None,
                      "wall_stops": n_wall, "median_wall_as_3600": stx.median(secs + [WALL_S] * n_wall) if secs else None}
    g_missing = [f"{t} {sd}" for t in names for sd in SEEDS if not os.path.isfile(os.path.join(gdir, f"{t}_{sd}_U.json"))]
    g_unsolved_with_file = sum(1 for t in names for sd in SEEDS
                               if os.path.isfile(os.path.join(gdir, f"{t}_{sd}_U.json"))
                               and gval(load(os.path.join(gdir, f"{t}_{sd}_U.json"))) >= CENSOR)

    met = cL >= CRITERION
    rep = {
        "tag": tag, "stamp": stamp(), "set": SET, "tasks": len(names), "task_file_sha256": sha(tasks),
        "criterion": {"C_L3": cL, "threshold": f">= {CRITERION} of {N_TASKS}", "met": met,
                      "verdict": ("met" if met else "not met") + " under the goal changed on 2026-12-31",
                      "old_goal": "not met, 21 of 40 (recorded, unchanged)"},
        "reported": {
            "C_P": cP, "C_G": cG,
            "C_at_least_6_of_10": {"L3": six["l3"], "P": six["p"]},
            "covered_with_5_of_10": {"L3": five_cov["l3"], "P": five_cov["p"]},
            "pairs_solved": {"L3": sum(nsol["l3"].values()), "P": sum(nsol["p"].values())},
            "WLT_L3_vs_G": wlt(medL, medG), "WLT_L3_vs_P": wlt(medL, medP),
            "median_wall_seconds": {"L3": walls["l3"], "P": walls["p"], "scorer": x["median_wall_seconds"]},
            "stops": {"L3": {k: {"count": len(v), "jobs": sorted(v)} for k, v in stops["l3"].items()},
                      "P": {k: {"count": len(v), "jobs": sorted(v)} for k, v in stops["p"].items()}},
            "censor_with_result_file": censor_with_file,
            "gp2_U_gaps": {"missing_files": len(g_missing), "jobs": g_missing,
                           "unsolved_with_file": g_unsolved_with_file,
                           "note": "a missing gp2 U file counts CENSOR in the frozen scorer; it does not touch the verdict"},
            "chance_stated_before": CHANCE,
        },
        "task_medians": {"L3": medL, "P": medP, "G": medG},
    }
    with open(os.path.join(out, "l3_fresh.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    print(f"[{tag}] {rep['criterion']['verdict']}: C(L3) {cL} of {len(names)}, threshold {CRITERION}")
    print(f"  beside it: at least 6 of 10 seeds L3 {six['l3']}, P {six['p']}; C(P) {cP}, C(G) {cG}; "
          f"W/L/T L3 vs G {rep['reported']['WLT_L3_vs_G']}, vs P {rep['reported']['WLT_L3_vs_P']}")
    print(f"  stops L3 {({k: len(v) for k, v in stops['l3'].items()})}, P {({k: len(v) for k, v in stops['p'].items()})}; "
          f"CENSOR with a result file {len(censor_with_file)}; gp2 U missing files {len(g_missing)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "--made-up" in sys.argv[3:])
