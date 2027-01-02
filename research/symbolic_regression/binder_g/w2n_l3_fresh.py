"""Binder arms of the closing measurement on the fresh set blind_z2f (docs/PLAN_Z2_L3_GATE.md section 6).

Job list (800, frozen with this file before the set is written; only the task names come from the frozen set):
  l3 z2f  400   binder_g2_w2n_l3.py through w2n_l3_launch.py, --combine on --carry on, every task of blind_z2f, seeds 0-9
  p  z2f  400   binder_g2_w2n_window.py through w2n_fix_launch.py (stage 2 argv), every task of blind_z2f, seeds 0-9
Both with the P argv (--prune p1,p2,p3 --window evals --look 100), budget 15,000 (the binder default), and the limits of section 4:
3,600 s wall, systemd scope MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1, no retry after a wall or memory stop.
The third arm, gp2 U, is not run here. It runs with the frozen stage-2 route, unchanged, pointed at the same task file:
  W2N_HARD_TASKS=<blind_z2f tasks> W2N_HARD_SET=z2f python w2n_hard.py gp2prep GDIR        (400 jobs, random.Random(8) order)
  PY=<gp2u python> w2n_stage2_gp2_run.sh GDIR <G8d-1 code dir> 2099-12-31T00:00           (2 workers; 14,400 s cap, 4G/4G/8G)
  w2n_hard.py gp2resume GDIR                                                              (after a host failure only)

Order: one fixed order, written to jobs.txt before the first launch: the 800 jobs shuffled with random.Random(20270102).

Labels and what follows. Identical to w2n_l3_dev.py (whose classify() and journal_result() are imported unchanged), except for
crashes, which section 6 treats differently from section 5:
  ok              rc 0 and a result file
  wall, memory    CENSOR, no retry
  nofile          one rerun with the same argv; a second one is nofile-twice, CENSOR
  any other exit  a code crash: CENSOR, listed in stops.txt and crashes.txt (label, rc, scope and its journal result). The job
                  is not rerun and no frozen code is changed (section 6: "A code crash counts CENSOR and is listed").
A restart after a host failure runs only jobs without a label, as in w2n_l3_dev.py (old files move to .host1).

Pause against host trouble (coordinating session, 2027-01-01): no new launch after 3 consecutive crash labels (in the order the
labels are written; any other label resets the count), or at once when the output disk has less than 10 GB free. Running jobs
finish; a PAUSE line goes to stamps.txt; the end line says paused=True or False. A later `run` starts again (the count restarts).
Host ruling: only the coordinating session decides that a crash label had a host cause (the journal shows it). The ruling is
written with `rule` to rulings.txt (time and reason). The next `run` reruns that job once with the same argv (section 6: a host
failure means a rerun with identical argv); its old files move to .ruledN. Without a ruling a crash is never rerun. A ruling is
open while its job's last label is still the ruled crash.

The task file: W2N_Z2F_TASKS, whose sha256 must equal W2N_Z2F_SHA, the hash by which the coordinating session froze the set. The
driver imports the file only to read its task names, as w2n_l3_dev.py does.

Progress (status) gives job counts and exit labels only.

usage:
  w2n_l3_fresh.py jobs OUT              write OUT/jobs.txt (arm set task seed), print counts
  w2n_l3_fresh.py run OUT PY WORKERS    run the jobs that have no label and the ruled ones (at most 5 workers)
  w2n_l3_fresh.py status OUT            job counts and exit labels per arm, open rulings
  w2n_l3_fresh.py rule OUT ARM SET TASK SEED REASON…   record the coordinating session's host ruling for one crash label
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from w2n_l3_v0 import BINDER, LAUNCHER, P_ARGS, WALL, gate, heavy, sha, stamp  # noqa: E402
from w2n_l3_dev import classify, is_crash, read, task_names  # noqa: E402

P_LAUNCHER = os.path.join(HERE, "w2n_fix_launch.py")
P_BINDER = os.path.join(HERE, "binder_g2_w2n_window.py")
FIX = os.path.join(HERE, "notation_fixsolve.py")
ARMS = {"l3": (LAUNCHER, ["--combine", "on", "--carry", "on"]), "p": (P_LAUNCHER, [])}
SET = "z2f"
N_TASKS = 40
SEEDS = range(10)
ORDER_SEED = 20270102
EXPECT = {("l3", SET): N_TASKS * 10, ("p", SET): N_TASKS * 10}


def task_file():
    path, want = os.environ["W2N_Z2F_TASKS"], os.environ["W2N_Z2F_SHA"]
    if not re.fullmatch(r"[0-9a-f]{64}", want):
        sys.exit("refused: W2N_Z2F_SHA is not a sha256")
    if sha(path) != want:
        sys.exit(f"refused: task file has sha256 {sha(path)[:16]}, the frozen set is {want[:16]}")
    return path


def jobs(out):
    names = task_names(task_file())
    if len(names) != N_TASKS:
        sys.exit(f"refused: {len(names)} tasks, the plan says {N_TASKS}")
    rows = [(arm, SET, t, sd) for arm in ARMS for t in names for sd in SEEDS]
    cnt = {}
    for r in rows:
        cnt[r[:2]] = cnt.get(r[:2], 0) + 1
    if cnt != EXPECT:
        sys.exit(f"refused: counts {cnt} differ from the plan {EXPECT}")
    random.Random(ORDER_SEED).shuffle(rows)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "jobs.txt")):
        sys.exit("refused: jobs.txt exists; the order is written once")
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for r in rows:
            f.write(" ".join(map(str, r)) + "\n")
    print(json.dumps({"jobs": len(rows), "by_arm": {a: n for (a, _), n in sorted(cnt.items())},
                      "order": f"random.Random({ORDER_SEED}).shuffle", "jobs_sha256": sha(os.path.join(out, "jobs.txt"))}))


MIN_FREE = 10 * 1024 ** 3
CRASH_PAUSE = 3


def rulings(out):
    """{job: number of host rulings} from rulings.txt ('arm set task seed host stamp reason…')"""
    r = {}
    p = os.path.join(out, "rulings.txt")
    if os.path.isfile(p):
        for line in open(p):
            w = line.split()
            if len(w) >= 6 and w[4] == "host":
                r[tuple(w[:4])] = r.get(tuple(w[:4]), 0) + 1
    return r


def open_rulings(out):
    """jobs whose last label is a crash that a ruling covers and that has not been rerun since: rulings >= crash labels"""
    _, ex, _ = read(out)
    return sorted(j for j, n in rulings(out).items()
                  if ex.get(j) and is_crash(ex[j][-1]) and n >= sum(1 for lab in ex[j] if is_crash(lab)))


def rule(out, arm, s, t, sd, *reason):
    """the coordinating session's host ruling for the crash label of one job, with time and reason"""
    _, ex, _ = read(out)
    j = (arm, s, t, sd)
    if not reason:
        sys.exit("refused: a ruling needs a reason")
    if not ex.get(j) or not is_crash(ex[j][-1]):
        sys.exit(f"refused: {' '.join(j)} has no crash as its last label")
    if j in open_rulings(out):
        sys.exit(f"refused: {' '.join(j)} already has an open ruling")
    with open(os.path.join(out, "rulings.txt"), "a") as f:
        f.write(f"{arm} {s} {t} {sd} host {stamp()} {' '.join(reason)}\n")
    print(f"ruled host: {' '.join(j)} (rerun once by the next run)")


def run(out, py, workers):
    tasks = task_file()
    rows, ex, launched = read(out)
    ruled = set(open_rulings(out))
    queue, restart = [], 0
    for r in rows:
        labs = ex.get(r, [])
        if r in ruled:
            queue.append((r, f"ruled{sum(1 for lab in labs if is_crash(lab))}"))
        elif labs == ["nofile"]:
            queue.append((r, "again"))
        elif not labs:
            if r in launched:
                restart += 1
                queue.append((r, "host"))
            else:
                queue.append((r, None))
    workers = min(int(workers), 5)
    lock = threading.Lock()
    pause = threading.Event()
    consec = [0]
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"start {stamp()} workers={workers} queue={len(queue)} restart_unlabelled={restart} ruled={len(ruled)} "
                f"heavy_now={heavy()}\n"
                f"  sha256 driver={sha(os.path.abspath(__file__))} dev_module={sha(os.path.join(HERE, 'w2n_l3_dev.py'))} "
                f"v0_module={sha(os.path.join(HERE, 'w2n_l3_v0.py'))} l3_launcher={sha(LAUNCHER)} l3_binder={sha(BINDER)} "
                f"p_launcher={sha(P_LAUNCHER)} p_binder={sha(P_BINDER)} notation_fixsolve={sha(FIX)} z2f_tasks={sha(tasks)} "
                f"jobs={sha(os.path.join(out, 'jobs.txt'))}\n")

    def set_pause(why):  # called under the lock
        if not pause.is_set():
            pause.set()
            with open(os.path.join(out, "stamps.txt"), "a") as f:
                f.write(f"PAUSE {stamp()} {why}: no new launches, running jobs finish; to the coordinating session\n")

    def worker():
        while True:
            with lock:
                if not queue or pause.is_set():
                    return
                free = shutil.disk_usage(out).free
                if free < MIN_FREE:
                    set_pause(f"free space {free / 1024 ** 3:.1f} GB < {MIN_FREE // 1024 ** 3} GB on the output disk")
                    return
                (arm, s, t, sd), why = queue.pop(0)
            d = os.path.join(out, arm, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if why:
                tag = {"again": ".stop1", "host": ".host1"}.get(why, "." + str(why))
                for ext in ("", ".log", ".time", ".solve.json"):
                    if os.path.isfile(res + ext):
                        shutil.move(res + ext, res + ext + tag)
            with lock:
                gate()
                if pause.is_set():
                    queue.insert(0, ((arm, s, t, sd), why))
                    return
                with open(os.path.join(out, "launched.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {stamp()}{' ' + why if why else ''}\n")
            launcher, extra = ARMS[arm]
            argv = ["timeout", WALL, "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", launcher, tasks, t, sd, res] + P_ARGS + extra
            t_launch = time.time()
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            lab, scope, jr = classify(rc, res, why, t_launch)
            with lock:
                if lab != "ok":
                    with open(os.path.join(out, "stops.txt"), "a") as f:
                        f.write(f"{arm} {s} {t} {sd} {lab} rc={rc} scope={scope} journal={jr} "
                                f"result_file={'yes' if os.path.isfile(res) else 'no'} {stamp()}\n")
                if is_crash(lab):
                    with open(os.path.join(out, "crashes.txt"), "a") as f:
                        f.write(f"{arm} {s} {t} {sd} {lab} rc={rc} scope={scope} journal={jr} CENSOR unless ruled host "
                                f"{stamp()}\n")
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {lab} {stamp()}\n")
                consec[0] = consec[0] + 1 if is_crash(lab) else 0
                if consec[0] >= CRASH_PAUSE:
                    set_pause(f"{consec[0]} consecutive crash labels")
                if lab == "nofile":
                    queue.append(((arm, s, t, sd), "again"))

    ths = [threading.Thread(target=worker) for _ in range(workers)]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"end {stamp()} paused={pause.is_set()}\n")


def status(out):
    """job counts and exit labels only (no coverage, no criterion value), and the open host rulings"""
    rows, ex, launched = read(out)
    rep = {}
    for r in rows:
        c = rep.setdefault(f"{r[0]} {r[1]}", {"jobs": 0, "launched": 0})
        c["jobs"] += 1
        c["launched"] += r in launched
        for lab in ex.get(r, []):
            c[lab] = c.get(lab, 0) + 1
    print(json.dumps({"stamp": stamp(), "by_arm_set": rep, "open_rulings": [" ".join(j) for j in open_rulings(out)]},
                     sort_keys=True))


if __name__ == "__main__":
    cmds = {"jobs": jobs, "run": run, "status": status, "rule": rule}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
