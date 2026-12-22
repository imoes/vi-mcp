"""W2N diagnostic (descriptive, not preregistered; written 2026-12-11 before any of its output): shadow runs that cover P's whole path.

Why: a shadow run with the default budget of 15,000 checks a P run only up to B's budget. A P run that skips S candidates and evaluates
E of them walks a path of about E + S candidates on B's scale. This script reruns given task x seed pairs in shadow mode
(--prune p1,p2,p3 --shadow, the frozen binder_g2_w2n.py) with budget = ceil(1.05 * (E + S)) + 1000, taken from the stage 1 P file.

usage:
  w2n_diag_fullpath.py plan OUT P_ROOT "set:task" [...]             writes OUT/plan.txt (set task seed budget), before the start
  w2n_diag_fullpath.py run OUT P_ROOT PY WORKERS "set:task" [...]   one run per seed 0-9 of each pair; OUT/<set>/<task>_<seed>.json
  w2n_diag_fullpath.py report OUT P_ROOT "set:task" [...]           writes OUT/fullpath.json

Read-out, fixed before output:
  (a) violations per prune, summed and per run;
  (b) per run: shadow.solved == P.solved and shadow.program == P.program;
  (c) shadow.evals against P.evals + sum(P.skipped), reported only (the evaluator cache differs: shadow caches what P skipped).
Each run: own systemd user scope, MemoryMax 8G, no swap, nice 19, OMP 1, 3,600 s wall; gate MemAvailable >= 16 GB and load < 28.
Return codes below 0 are signal deaths and labelled sig<N>; the journal decides memory or not.
"""
import json
import math
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = {"g8e": "blind_g8e/blind_tasks.py", "g8h": "blind_g8h/blind_tasks.py", "z2": "blind_z2/blind_tasks.py"}


def p_file(p_root, s, t, sd):
    with open(os.path.join(p_root, s, f"{t}_{sd}.json")) as f:
        return json.load(f)


def budget_of(p):
    return math.ceil(1.05 * (p["evals"] + sum(p["w2n"]["skipped"].values()))) + 1000


def gate():
    while True:
        with open("/proc/meminfo") as f:
            avail = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:")) // 1048576
        with open("/proc/loadavg") as f:
            load = float(f.read().split()[0])
        if avail >= 16 and load < 28:
            return
        time.sleep(60)


def run(out, p_root, py, workers, *pairs):
    jobs = [(s, t, sd) for pr in pairs for s, t in [pr.split(":")] for sd in range(10)]
    lock = threading.Lock()

    def worker():
        while True:
            with lock:
                if not jobs:
                    return
                s, t, sd = jobs.pop(0)
            d = os.path.join(out, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if os.path.isfile(res):
                continue
            b = budget_of(p_file(p_root, s, t, sd))
            with lock:
                gate()
            argv = ["timeout", "3600", "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", os.path.join(HERE, "binder_g2_w2n.py"), os.path.join(HERE, TASKS[s]), t, str(sd), res,
                    "--budget", str(b), "--prune", "p1,p2,p3", "--shadow"]
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            if rc == 0 and os.path.isfile(res):
                st = "ok"
            elif rc == 124:
                st = "wall"
            elif rc < 0:
                st = f"sig{-rc}"
            else:
                st = f"exit{rc}"
            stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            with lock:
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"fullpath {s} {t} {sd} {st} budget={b} {stamp}\n")

    ths = [threading.Thread(target=worker) for _ in range(min(int(workers), 8))]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()


def report(out, p_root, *pairs):
    rows, viol = [], {"p1": 0, "p2": 0, "p3": 0}
    for pr in pairs:
        s, t = pr.split(":")
        for sd in range(10):
            p = p_file(p_root, s, t, sd)
            path = os.path.join(out, s, f"{t}_{sd}.json")
            if not os.path.isfile(path):
                rows.append({"set": s, "task": t, "seed": sd, "missing": True})
                continue
            with open(path) as f:
                g = json.load(f)
            v = g["w2n"]["violations"]
            for k in viol:
                viol[k] += v[k]
            rows.append({"set": s, "task": t, "seed": sd, "budget": budget_of(p), "violations": v,
                         "same_solved": g["solved"] == p["solved"], "same_program": g["program"] == p["program"],
                         "P_solved": p["solved"], "P_evals": p["evals"], "P_skipped": sum(p["w2n"]["skipped"].values()),
                         "shadow_evals": g["evals"], "shadow_flagged": g["w2n"]["flagged"]})
    rep = {"violations": viol, "runs": len(rows), "missing": sum(1 for r in rows if r.get("missing")),
           "same_solved_and_program": sum(1 for r in rows if r.get("same_solved") and r.get("same_program")),
           "rows": rows, "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(out, "fullpath.json"), "w") as f:
        json.dump(rep, f, indent=1)


def plan(out, p_root, *pairs):
    """the run list with the computed budgets, written before the start: OUT/plan.txt"""
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "plan.txt"), "w") as f:
        for pr in pairs:
            s, t = pr.split(":")
            for sd in range(10):
                f.write(f"{s} {t} {sd} {budget_of(p_file(p_root, s, t, sd))}\n")


if __name__ == "__main__":
    {"run": run, "report": report, "plan": plan}[sys.argv[1]](*sys.argv[2:])
