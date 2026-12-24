"""Driver for PREREG_Z2_W2N_HARD (docs/PREREG_Z2_W2N_HARD_draft.md §4): no deadline, b and p interleaved, classification seeds,
and a resume rule. DRAFT: written before any freeze; it runs nothing by itself.

It reuses the frozen stage 2 code without changing a file:
  - w2n_window_fix.py: gate() (MemAvailable >= 16 GB and load < 28 before every job), task_names(), load(), stamp();
  - w2n_stage2.py: ARGS (the arm options), shadow(), solvestats() and gp2prep(), with its SET and task file set from here;
  - every binder job runs through w2n_fix_launch.py with exactly the stage 2 limits (3,600 s wall, MemoryMax 8G, no swap, nice 19,
    OMP_NUM_THREADS 1).
The task file and the set name are given in the environment, so no host path is in the repository:
  W2N_HARD_TASKS   the new set's blind_tasks.py (only its task names are read here)
  W2N_HARD_SET     the set name used in the output paths (OUT/<arm>/<set>/<task>_<seed>.json)

usage:
  w2n_hard.py jobs OUT          OUT/jobs.txt in the order of §4.3:
                                  1. shadow, seed 0, every task;
                                  2. seeds 0-9 seed-major, then task, with b and p adjacent per (task, seed);
                                  3. b on the classification seeds 10-14, seed-major, then task.
  w2n_hard.py run OUT PY WORKERS  run the job list; no deadline. Resume rule (§4.4), applied whenever run starts:
                                  - refuses while any w2n_fix_launch.py process for OUT is alive (a stopped driver's jobs may still run);
                                  - a job with an exit line is never launched again (ok, wall, memory, ...: as in stage 2);
                                  - a job launched but without an exit line and with a parseable result file was finished when the
                                    driver stopped: exit line "ok", listed as "recovered" in driver_stamps.txt;
                                  - a job launched once without an exit line or result: launched once more from the start, its old log
                                    kept as .log.stop1, listed as "relaunch";
                                  - a job launched twice without an exit line: not launched again; exit line "stopped-twice" (CENSOR).
  w2n_hard.py plan OUT          print what run would do now (queue, recovered, relaunch, stopped-twice), and launch nothing
  w2n_hard.py gp2prep GDIR      as w2n_stage2.py gp2prep (seeds 0-9, the g8f recipe) on the new set
  w2n_hard.py gp2resume GDIR    release the claims of gp2 jobs that a stop interrupted (no result file and no terminal exit line),
                                listed; the worker reruns them from the start with its full retry sequence. Terminal means: an exit=0
                                line, or two lines not both exit=137, or three lines (the 8 GB run). Run only with no worker alive.
  w2n_hard.py compare OUT REF   smoke tests only: results equal to the same runs under REF (fields of w2n_window_fix.COMPARE)
  w2n_hard.py shadow OUT        as w2n_stage2.py shadow (F3 over the shadow runs)
  w2n_hard.py solvestats OUT GDIR   as w2n_stage2.py solvestats
gp2 workers: PY=<gp2u python> w2n_stage2_gp2_run.sh GDIR <G8d-1 code dir> 2099-12-31T00:00 — a cutoff that is never reached, so every
job's cap is the frozen 14,400 s and there is no deadline.
The stratum test: w2n_hard_score.py $W2N_HARD_TASKS OUT/b/<set> OUT/p/<set> OUT/b/<set> N 0-9 10-14 OUT/hard.json
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["W2N_Z2B_TASKS"] = os.environ.get("W2N_HARD_TASKS", "")  # w2n_stage2.tasks_py() reads this name; never a stale value
import w2n_window_fix as wf  # noqa: E402
import w2n_stage2 as s2  # noqa: E402

s2.SET = os.environ.get("W2N_HARD_SET", "hard")
TEST_SEEDS = range(10)
CLASS_SEEDS = range(10, 15)
SHADOW_SEEDS = (0,)
WALL = "3600"


def key(arm, s, t, sd):
    return (arm, s, t, str(sd))


def jobs(out):
    s2.setup()
    names = wf.task_names(s2.SET)
    os.makedirs(out, exist_ok=True)
    rows = [("shadow", t, sd) for sd in SHADOW_SEEDS for t in names]
    rows += [(arm, t, sd) for sd in TEST_SEEDS for t in names for arm in ("b", "p")]
    rows += [("b", t, sd) for sd in CLASS_SEEDS for t in names]
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for arm, t, sd in rows:
            f.write(f"{arm} {s2.SET} {t} {sd}\n")
    print(json.dumps({"tasks": len(names), "jobs": len(rows), "shadow": len(names) * len(SHADOW_SEEDS),
                      "test": 2 * len(names) * len(TEST_SEEDS), "class": len(names) * len(CLASS_SEEDS)}))


def lines(p):
    if not os.path.isfile(p):
        return []
    with open(p) as f:
        return [l.split() for l in f if l.strip()]


def alive(out):
    out = os.path.abspath(out)
    pids = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if "w2n_fix_launch.py" in cmd and out in cmd:
            pids.append(int(pid))
    return pids


def resfile(out, arm, s, t, sd):
    return os.path.join(out, arm, s, f"{t}_{sd}.json")


def classify(out):
    """the resume rule: -> queue (list of (job, relaunch flag)), recovered, relaunch, stopped_twice"""
    jl = [tuple(l[:4]) for l in lines(os.path.join(out, "jobs.txt"))]
    exited = {tuple(l[:4]) for l in lines(os.path.join(out, "exits.txt"))}
    launched = {}
    for l in lines(os.path.join(out, "launched.txt")):
        launched[tuple(l[:4])] = launched.get(tuple(l[:4]), 0) + 1
    queue, recovered, relaunch, twice = [], [], [], []
    for j in jl:
        if j in exited:
            continue
        n = launched.get(j, 0)
        if n == 0:
            queue.append((j, False))
            continue
        r = wf.load(resfile(out, *j)) if os.path.isfile(resfile(out, *j)) else None
        if isinstance(r, dict):
            recovered.append(j)
        elif n == 1:
            relaunch.append(j)
            queue.append((j, True))
        else:
            twice.append(j)
    return queue, recovered, relaunch, twice


def plan(out):
    q, rec, rel, tw = classify(out)
    print(json.dumps({"queue": len(q), "recovered": rec, "relaunch": rel, "stopped_twice": tw, "alive_launchers": alive(out)},
                     indent=1))


def run(out, py, workers):
    s2.setup()
    pids = alive(out)
    if pids:
        sys.exit(f"refused: launcher processes for {out} still alive: {pids}")
    queue, rec, rel, tw = classify(out)
    lock = threading.Lock()
    workers = min(int(workers), 8)
    with open(os.path.join(out, "driver_stamps.txt"), "a") as f:
        f.write(f"start {wf.stamp()} workers={workers} deadline=none queue={len(queue)} recovered={len(rec)} "
                f"relaunch={len(rel)} stopped_twice={len(tw)}\n")
        for j in rec:
            f.write("recovered " + " ".join(j) + "\n")
        for j in rel:
            f.write("relaunch " + " ".join(j) + "\n")
        for j in tw:
            f.write("stopped-twice " + " ".join(j) + "\n")
    with open(os.path.join(out, "exits.txt"), "a") as f:
        for j in rec:
            f.write(" ".join(j) + f" ok {wf.stamp()}\n")
        for j in tw:
            f.write(" ".join(j) + f" stopped-twice {wf.stamp()}\n")

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                (arm, s, t, sd), again = queue.pop(0)
            d = os.path.join(out, arm, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if again:
                for ext in (".log", ".time"):
                    if os.path.isfile(res + ext):
                        shutil.move(res + ext, res + ext + ".stop1")
            with lock:
                wf.gate()
                with open(os.path.join(out, "launched.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {wf.stamp()}\n")
            argv = ["timeout", WALL, "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", os.path.join(HERE, "w2n_fix_launch.py"), os.path.join(HERE, wf.SETS[s][0]), t, sd, res] + wf.ARGS[arm]
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            if rc == 0 and os.path.isfile(res):
                st = "ok"
            elif rc == 124:
                st = "wall"
            elif rc in (137, 143):
                st = "memory"
            elif rc < 0:
                st = f"sig{-rc}"
            else:
                st = f"exit{rc}"
            with lock:
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {st} {wf.stamp()}\n")

    ths = [threading.Thread(target=worker) for _ in range(workers)]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()
    with open(os.path.join(out, "driver_stamps.txt"), "a") as f:
        f.write(f"end {wf.stamp()} left_in_queue={len(queue)}\n")


def compare(out, ref):
    """smoke tests only: every result in OUT that has a file of the same arm, set, task and seed under REF must equal it in the fields
    of w2n_window_fix.COMPARE; prints counts and the differing rows"""
    rep = {"compared": 0, "equal": 0, "no_reference": 0, "missing_result": 0, "differ": []}
    for arm, s, t, sd in (tuple(l[:4]) for l in lines(os.path.join(out, "jobs.txt"))):
        r = wf.load(resfile(out, arm, s, t, sd))
        q = wf.load(resfile(ref, arm, s, t, sd))
        if r is None:
            rep["missing_result"] += 1
            continue
        if q is None:
            rep["no_reference"] += 1
            continue
        rep["compared"] += 1
        d = [k for k in wf.COMPARE if r.get(k) != q.get(k)]
        if d:
            rep["differ"].append([arm, s, t, sd, d])
        else:
            rep["equal"] += 1
    print(json.dumps(rep))


def gp2resume(gdir):
    runs = os.path.join(gdir, "runs")
    claims = os.path.join(runs, ".claims")
    ex = {}
    for l in lines(os.path.join(runs, "exits.txt")):
        if len(l) >= 5 and l[3].startswith("mem=") and l[4].startswith("exit="):
            ex.setdefault((l[0], l[1]), []).append(int(l[4][5:]))
    released, kept = [], 0
    for c in sorted(os.listdir(claims)) if os.path.isdir(claims) else []:
        t, s = c.rsplit("_", 1)
        if os.path.isfile(os.path.join(runs, f"{t}_{s}_U.json")):
            kept += 1
            continue
        codes = ex.get((t, s), [])
        terminal = (0 in codes) or len(codes) >= 3 or (len(codes) == 2 and codes != [137, 137])
        if terminal:
            kept += 1
            continue
        os.rmdir(os.path.join(claims, c))
        released.append([t, s, codes])
    with open(os.path.join(runs, "resume_stamps.txt"), "a") as f:
        f.write(f"gp2resume {wf.stamp()} released={len(released)} kept={kept}\n")
        for t, s, codes in released:
            f.write(f"released {t} {s} codes={codes}\n")
    print(json.dumps({"released": released, "kept": kept}))


if __name__ == "__main__":
    cmds = {"jobs": jobs, "run": run, "plan": plan, "compare": compare, "gp2prep": s2.gp2prep, "gp2resume": gp2resume, "shadow": s2.shadow,
            "solvestats": s2.solvestats}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
