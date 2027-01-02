"""Development run of the Z2 L3 gate (docs/PLAN_Z2_L3_GATE.md section 4, branches section 5).

Jobs (1,141):
  l3 z2b  400   binder_g2_w2n_l3.py through w2n_l3_launch.py, --combine on --carry on, seeds 0-9 on blind_z2b
  l3 z2h  600   the same on blind_z2h
  p  z2b  141   binder_g2_w2n_window.py through w2n_fix_launch.py (stage 2 argv): every blind_z2b seed 6-9 job without a stored P
                file = 160 - the 15 seed-6 jobs of stage 2 - saffron's seeds 6-9 from L3-0
All with the stored P argv (--prune p1,p2,p3 --window evals --look 100), budget 15,000 (the binder default), and the stage 2 limits:
3,600 s wall, systemd scope MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1. The launchers and the binders are frozen
(docs/PLAN_Z2_L3_GATE_v0_clarification.md).

Order: one fixed order, written to jobs.txt before the first launch: the 1,141 jobs shuffled with random.Random(20261231). It mixes
sets and arms and does not depend on any result.

Labels (exits.txt) and what follows (plan section 5, coordinator rules of 2026-12-31):
  ok              rc 0 and a result file (a result file with a non-zero rc is not ok: it is labelled by the rules below)
  wall            rc 124 (timeout): CENSOR, no retry
  memory          the journal's "Failed with result 'oom-kill'" for this launch's scope (classify(); in this launch layout a
                  memory kill reaches the driver as rc -15): CENSOR, no retry
  nofile          exit 0 without a result file: one rerun with the same argv; a second one is nofile-twice, CENSOR
  any other exit  a crash, labelled sigN:<journal result> or exitN[:<journal result>]: no new launch after it (running jobs finish), HALT in stamps.txt, the case goes to the coordinator;
                  run refuses to start again while a crash label exists
A restart after a host failure runs only jobs without a label: never-launched ones, and launched ones whose label is missing (their
old .log/.time move to .host1, logged); the rerun counts. It never touches a job with a label.
Every label other than ok also goes to stops.txt with rc, scope, journal result and whether a result file exists.

Progress (status) gives job counts and exit labels only. No coverage, no gate value before the last job: scoring goes through the
frozen w2n_score.py afterwards.

Paths come from the environment (the repository is public):
  W2N_Z2B_TASKS, W2N_Z2H_TASKS   task files (sha256 checked as in w2n_l3_v0.py)
  W2N_Z2B_P                      stored stage 2 P results of blind_z2b ({task}_{seed}.json, exits.txt one level up)
  W2N_L3ZERO_P                   L3-0's P results (saffron seeds 6-9)
usage:
  w2n_l3_dev.py jobs OUT              write OUT/jobs.txt (arm set task seed), print counts and the stored-file check
  w2n_l3_dev.py run OUT PY WORKERS    run the jobs that have no label (at most 5 workers)
  w2n_l3_dev.py status OUT            job counts and exit labels per arm and set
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
from w2n_l3_v0 import BINDER, LAUNCHER, P_ARGS, WALL, gate, heavy, sets, sha, stamp  # noqa: E402

P_LAUNCHER = os.path.join(HERE, "w2n_fix_launch.py")
P_BINDER = os.path.join(HERE, "binder_g2_w2n_window.py")
FIX = os.path.join(HERE, "notation_fixsolve.py")
ARMS = {"l3": (LAUNCHER, ["--combine", "on", "--carry", "on"]), "p": (P_LAUNCHER, [])}
SEEDS = range(10)
P_SEEDS = range(6, 10)
ORDER_SEED = 20261231
CENSOR_LABELS = ("wall", "memory", "nofile-twice")
EXPECT = {("l3", "z2b"): 400, ("l3", "z2h"): 600, ("p", "z2b"): 141}


def task_names(tasks_py):
    import importlib.util
    spec = importlib.util.spec_from_file_location("blind_tasks_names", tasks_py)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return sorted(m.TASKS)


def stored_p_jobs():
    """the stage 2 P jobs of blind_z2b that have a label (launched), and the result files, from the stored directory"""
    pdir = os.environ["W2N_Z2B_P"]
    labelled = set()
    exits = os.path.join(pdir, "..", "..", "exits.txt")
    for line in open(exits):
        w = line.split()
        if w[0] == "p" and w[1] == "z2b":
            labelled.add((w[2], int(w[3])))
    files = {f[:-len(".json")] for f in os.listdir(pdir) if f.endswith(".json") and not f.endswith(".solve.json")}
    zero = {f[:-len(".json")] for f in os.listdir(os.environ["W2N_L3ZERO_P"]) if f.startswith("z2b_") and f.endswith(".json")
            and not f.endswith(".solve.json")}
    return labelled, files, zero


def jobs(out):
    st = sets()
    names = {s: task_names(st[s][0]) for s in st}
    labelled, files, zero = stored_p_jobs()
    rows = [("l3", s, t, sd) for s in ("z2b", "z2h") for t in names[s] for sd in SEEDS]
    p = []
    for t in names["z2b"]:
        for sd in P_SEEDS:
            if (t, sd) in labelled or f"{t}_{sd}" in zero:
                continue
            p.append(("p", "z2b", t, sd))
    rows += p
    cnt = {}
    for r in rows:
        cnt[r[:2]] = cnt.get(r[:2], 0) + 1
    print("jobs", len(rows), {f"{a} {s}": n for (a, s), n in sorted(cnt.items())})
    if cnt != EXPECT:
        sys.exit(f"refused: counts {cnt} differ from the plan {EXPECT}")
    clash = [f"{t}_{sd}" for (_, _, t, sd) in p if f"{t}_{sd}" in files or f"{t}_{sd}" in zero]
    seed6 = sorted(t for (t, sd) in labelled if sd == 6)
    print(f"stored-file check: {len(clash)} of the {len(p)} P jobs have a stored result file; stage 2 seed-6 jobs left out "
          f"{len(seed6)}; L3-0 files left out {sorted(zero & {f'z2b_saffron_{s}' for s in P_SEEDS})}")
    if clash:
        sys.exit(f"refused: P jobs with a stored file: {clash}")
    random.Random(ORDER_SEED).shuffle(rows)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "jobs.txt")):
        sys.exit("refused: jobs.txt exists; the order is written once")
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for r in rows:
            f.write(" ".join(map(str, r)) + "\n")
    print(f"order: random.Random({ORDER_SEED}).shuffle; first 5: {[' '.join(map(str, r)) for r in rows[:5]]}")


def read(out):
    rows = [tuple(line.split()) for line in open(os.path.join(out, "jobs.txt"))]
    ex, launched = {}, set()
    p = os.path.join(out, "exits.txt")
    if os.path.isfile(p):
        for line in open(p):
            w = line.split()
            ex.setdefault(tuple(w[:4]), []).append(w[4])
    p = os.path.join(out, "launched.txt")
    if os.path.isfile(p):
        for line in open(p):
            launched.add(tuple(line.split()[:4]))
    return rows, ex, launched


def is_crash(label):
    return label not in ("ok", "wall", "memory", "nofile", "nofile-twice")


def journal_result(time_path, since_epoch, tries=10):
    """(scope, result) of this job's systemd scope, by the evidence rule of w2n_exit_labels.py: the scope whose Started line names
    time_path, among the lines since this launch (a rerun has an older Started line for the same path: the newest one is taken),
    then that scope's "Failed with result '...'" line. In this launch layout a scope killed at MemoryMax reaches subprocess as rc -15
    (stage 2 z2h: 60 'sig15', all 'oom-kill' in the journal), so the return code alone cannot tell a memory kill from a crash.
    Waits up to tries x 2 s for the journal; then ('-' or the scope, 'no-journal-line')."""
    scope = None
    for _ in range(tries):
        j = subprocess.run(["journalctl", "--user", "--since", f"@{int(since_epoch) - 1}", "--no-pager", "-o", "short-iso"],
                           capture_output=True, text=True).stdout.splitlines()
        for line in j:
            m = re.search(r"Started (run-[\w-]+\.scope) .*?-o (\S+\.json\.time) ", line)
            if m and m.group(2) == time_path:
                scope = m.group(1)
        if scope:
            for line in j:
                m = re.search(r"(run-[\w-]+\.scope): Failed with result '([^']+)'", line)
                if m and m.group(1) == scope:
                    return scope, m.group(2)
        time.sleep(2)
    return scope or "-", "no-journal-line"


def classify(rc, res, why, t_launch):
    """(label, scope, journal result). ok only with rc 0 and a result file; wall = rc 124; memory only with the journal's
    oom-kill for this launch's scope; exit 0 without a file = nofile (nofile-twice on the rerun); anything else is a crash."""
    if rc == 0:
        if os.path.isfile(res):
            return "ok", "-", "-"
        return ("nofile-twice" if why == "again" else "nofile"), "-", "-"
    scope, jr = journal_result(res + ".time", t_launch)
    if rc == 124:
        return "wall", scope, jr
    if jr == "oom-kill":
        return "memory", scope, jr
    return (f"sig{-rc}" if rc < 0 else f"exit{rc}") + f":{jr}", scope, jr


def run(out, py, workers):
    st = sets()
    rows, ex, launched = read(out)
    crashes = [(r, lab) for r, labs in ex.items() for lab in labs if is_crash(lab)]
    if crashes:
        sys.exit(f"refused: crash labels exist ({len(crashes)}); the coordinating session decides (plan section 5)")
    queue, restart = [], 0
    for r in rows:
        labs = ex.get(r, [])
        if labs == ["nofile"]:
            queue.append((r, "again"))
        elif not labs:
            if r in launched:
                restart += 1
                queue.append((r, "host"))
            else:
                queue.append((r, None))
    workers = min(int(workers), 5)
    lock = threading.Lock()
    halt = threading.Event()
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"start {stamp()} workers={workers} queue={len(queue)} restart_unlabelled={restart} heavy_now={heavy()}\n"
                f"  sha256 driver={sha(os.path.abspath(__file__))} v0_module={sha(os.path.join(HERE, 'w2n_l3_v0.py'))} "
                f"l3_launcher={sha(LAUNCHER)} l3_binder={sha(BINDER)} p_launcher={sha(P_LAUNCHER)} p_binder={sha(P_BINDER)} "
                f"notation_fixsolve={sha(FIX)} z2b_tasks={sha(st['z2b'][0])} z2h_tasks={sha(st['z2h'][0])} "
                f"jobs={sha(os.path.join(out, 'jobs.txt'))}\n")

    def worker():
        while True:
            with lock:
                if not queue or halt.is_set():
                    return
                (arm, s, t, sd), why = queue.pop(0)
            d = os.path.join(out, arm, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if why:
                tag = ".stop1" if why == "again" else ".host1"
                for ext in ("", ".log", ".time", ".solve.json"):
                    if os.path.isfile(res + ext):
                        shutil.move(res + ext, res + ext + tag)
            with lock:
                gate()
                if halt.is_set():
                    return
                with open(os.path.join(out, "launched.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {stamp()}{' ' + why if why else ''}\n")
            launcher, extra = ARMS[arm]
            argv = ["timeout", WALL, "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", launcher, st[s][0], t, sd, res] + P_ARGS + extra
            t_launch = time.time()
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            lab, scope, jr = classify(rc, res, why, t_launch)
            if lab != "ok":
                with lock:
                    with open(os.path.join(out, "stops.txt"), "a") as f:
                        f.write(f"{arm} {s} {t} {sd} {lab} rc={rc} scope={scope} journal={jr} "
                                f"result_file={'yes' if os.path.isfile(res) else 'no'} {stamp()}\n")
            with lock:
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {sd} {lab} {stamp()}\n")
                if lab == "nofile":
                    queue.append(((arm, s, t, sd), "again"))
                if is_crash(lab):
                    halt.set()
                    with open(os.path.join(out, "stamps.txt"), "a") as f:
                        f.write(f"HALT {stamp()} crash {arm} {s} {t} {sd} {lab}: no new launches; to the coordinating session\n")

    ths = [threading.Thread(target=worker) for _ in range(workers)]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"end {stamp()} halted={halt.is_set()}\n")


def status(out):
    """job counts and exit labels only (no coverage, no gate value)"""
    rows, ex, launched = read(out)
    rep = {}
    for r in rows:
        k = f"{r[0]} {r[1]}"
        c = rep.setdefault(k, {"jobs": 0, "launched": 0})
        c["jobs"] += 1
        c["launched"] += r in launched
        for lab in ex.get(r, []):
            c[lab] = c.get(lab, 0) + 1
    print(json.dumps({"stamp": stamp(), "by_arm_set": rep}, sort_keys=True))


if __name__ == "__main__":
    cmds = {"jobs": jobs, "run": run, "status": status}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
