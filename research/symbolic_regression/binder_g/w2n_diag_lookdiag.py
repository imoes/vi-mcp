"""W2N diagnostic 3 (descriptive, not preregistered; written 2026-12-11 before any of its output): does the look-ahead window explain
why P's path differs from the full-path shadow?

Hypothese under test: binder_g2_w2n.py counts the look-ahead window in evaluations (:840, :885-886). In P a flagged candidate is skipped
before :886 (:868-870), so it costs no window; in the shadow it is evaluated and does cost window. P therefore looks further down the same
ranking and may accept a different clause.

binder_g2_w2n_lookdiag.py is a copy of the frozen binder_g2_w2n.py with ONE changed line (:885): in shadow mode `look` grows only for a
candidate without flags. The frozen file is untouched.

The run list is the 12 task x seed rows of diagnostic 2 (w2n_diag_fullpath, fullpath.json) whose shadow run differed from P in solved or
program. Their budgets are copied by code from diagnostic 2's plan.txt, unchanged.

usage:
  w2n_diag_lookdiag.py plan OUT FULLPATH_DIR                     writes OUT/plan.txt (set task seed budget), before the start
  w2n_diag_lookdiag.py run OUT PY WORKERS                        one shadow run per plan row; OUT/<set>/<task>_<seed>.json
  w2n_diag_lookdiag.py report OUT P_ROOT                         writes OUT/lookdiag.json

Read-out, fixed before output:
  (a) per row: lookdiag.solved == P.solved and lookdiag.program == P.program; the count of 12 that agree;
  (b) violations per prune, summed and per row (0 means soundness holds on P's whole path for the agreeing rows);
  (c) a row that still differs is named. Two residual sources are named in advance:
      R1 the shadow appends evaluated flagged candidates to dead/incons, which P never does, so later flag sets can differ;
      R2 :853 flags only candidates not in ev.cache, and the shadow caches what P skipped, so flag sets can differ after restarts.
      A differing row is attributed to R1 or R2 only if its log shows it; otherwise it is called unexplained.
Each run: own systemd user scope, MemoryMax 8G, no swap, nice 19, OMP 1, 3,600 s wall; gate MemAvailable >= 16 GB and load < 28.
Wall hits and memory kills are censored, with no retry. Return codes below 0 are signal deaths and labelled sig<N>.
"""
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = {"g8e": "blind_g8e/blind_tasks.py", "g8h": "blind_g8h/blind_tasks.py", "z2": "blind_z2/blind_tasks.py"}


def read_plan(out):
    with open(os.path.join(out, "plan.txt")) as f:
        return [(s, t, int(sd), int(b)) for s, t, sd, b in (l.split() for l in f if l.strip())]


def plan(out, fullpath_dir):
    """the 12 differing rows of diagnostic 2, budgets copied from its plan.txt"""
    with open(os.path.join(fullpath_dir, "fullpath.json")) as f:
        fp = json.load(f)
    differ = [(r["set"], r["task"], r["seed"]) for r in fp["rows"]
              if not r.get("missing") and not (r["same_solved"] and r["same_program"])]
    budgets = {(s, t, sd): b for s, t, sd, b in read_plan(fullpath_dir)}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "plan.txt"), "w") as f:
        for key in differ:
            f.write(f"{key[0]} {key[1]} {key[2]} {budgets[key]}\n")


def gate():
    while True:
        with open("/proc/meminfo") as f:
            avail = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:")) // 1048576
        with open("/proc/loadavg") as f:
            load = float(f.read().split()[0])
        if avail >= 16 and load < 28:
            return
        time.sleep(60)


def run(out, py, workers):
    jobs = read_plan(out)
    lock = threading.Lock()

    def worker():
        while True:
            with lock:
                if not jobs:
                    return
                s, t, sd, b = jobs.pop(0)
            d = os.path.join(out, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if os.path.isfile(res):
                continue
            with lock:
                gate()
            argv = ["timeout", "3600", "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", os.path.join(HERE, "binder_g2_w2n_lookdiag.py"), os.path.join(HERE, TASKS[s]), t, str(sd), res,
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
                    f.write(f"lookdiag {s} {t} {sd} {st} budget={b} {stamp}\n")

    ths = [threading.Thread(target=worker) for _ in range(min(int(workers), 8))]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()


def report(out, p_root):
    rows, viol = [], {"p1": 0, "p2": 0, "p3": 0}
    for s, t, sd, b in read_plan(out):
        with open(os.path.join(p_root, s, f"{t}_{sd}.json")) as f:
            p = json.load(f)
        path = os.path.join(out, s, f"{t}_{sd}.json")
        if not os.path.isfile(path):
            rows.append({"set": s, "task": t, "seed": sd, "budget": b, "missing": True})
            continue
        with open(path) as f:
            g = json.load(f)
        v = g["w2n"]["violations"]
        for k in viol:
            viol[k] += v[k]
        rows.append({"set": s, "task": t, "seed": sd, "budget": b, "violations": v,
                     "same_solved": g["solved"] == p["solved"], "same_program": g["program"] == p["program"],
                     "P_solved": p["solved"], "P_evals": p["evals"], "lookdiag_solved": g["solved"], "lookdiag_evals": g["evals"]})
    rep = {"violations": viol, "runs": len(rows), "missing": sum(1 for r in rows if r.get("missing")),
           "same_solved_and_program": sum(1 for r in rows if r.get("same_solved") and r.get("same_program")),
           "rows": rows, "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(out, "lookdiag.json"), "w") as f:
        json.dump(rep, f, indent=1)


if __name__ == "__main__":
    {"run": run, "report": report, "plan": plan}[sys.argv[1]](*sys.argv[2:])
