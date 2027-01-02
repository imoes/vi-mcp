"""V0 of the Z2 L3 gate (docs/PLAN_Z2_L3_GATE.md section 3): switch-off reproduction (V0a) and S3 shadow (V0b).

Sample (plan section 3):
  - blind_z2b: every seed-0 task with a stored P result file (38);
  - blind_z2h: the first 20 tasks in sorted order whose seed-0 P result file exists.
Arms: a = --combine off --carry off (V0a), b = --combine off --carry shadow (V0b), with the stored P argv
(--prune p1,p2,p3 --window evals --look 100). Every job runs through w2n_l3_launch.py (the same pinned solver module as the stored
P runs) with the stage 2 limits: 3,600 s wall, systemd scope MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1.

Coordinator rules fixed before any V0 output:
  - a job stopped at the wall or by memory, or without a result file, is rerun once with the same argv; a second stop is
    "stopped-twice": V0 has not passed and the case goes to the coordinator unclassified;
  - a mismatch in any of the 11 fields or one shadow violation is a V0 failure.

Paths come from the environment (the repository is public):
  W2N_Z2B_TASKS, W2N_Z2H_TASKS   task files (their sha256 is checked against Z2B_SHA / Z2H_SHA)
  W2N_Z2B_P, W2N_Z2H_P           directories of the stored P result files ({task}_{seed}.json)
usage:
  w2n_l3_v0.py jobs OUT               write OUT/jobs.txt (arm set task), 2 x 58 lines
  w2n_l3_v0.py run OUT PY WORKERS     run the jobs not yet done; logs OUT/stamps.txt, OUT/launched.txt, OUT/exits.txt
  w2n_l3_v0.py compare OUT            OUT/v0_report.json: fields equal, violations, shadow_would_save, stops
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LAUNCHER = os.path.join(HERE, "w2n_l3_launch.py")
BINDER = os.path.join(HERE, "binder_g2_w2n_l3.py")
Z2B_SHA = "1c01a047e3c0453bf2205c802ceaa98203e3aed9a1abfba2c8c3f9b4ef7a1352"
Z2H_SHA = "c4b471f73b320bc96a24e93782169eb46d1da92d8c6bda96e566057b1781523c"
FIELDS = ("solved", "evals", "value", "program", "cex", "restarts", "accepted", "candidates", "fail", "w2n", "budget_stops")
P_ARGS = ["--prune", "p1,p2,p3", "--window", "evals", "--look", "100"]
ARMS = {"a": ["--combine", "off", "--carry", "off"], "b": ["--combine", "off", "--carry", "shadow"]}
WALL = "3600"
SEED = "0"
N_Z2H = 20


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sets():
    out = {}
    for s, env_t, env_p, want in (("z2b", "W2N_Z2B_TASKS", "W2N_Z2B_P", Z2B_SHA), ("z2h", "W2N_Z2H_TASKS", "W2N_Z2H_P", Z2H_SHA)):
        tasks, pdir = os.environ[env_t], os.environ[env_p]
        if sha(tasks) != want:
            sys.exit(f"refused: task file of {s} has sha256 {sha(tasks)[:16]}, expected {want[:16]}")
        out[s] = (tasks, pdir)
    return out


def sample(st):
    names = {}
    for s, (_, pdir) in st.items():
        ts = sorted(f[:-len("_0.json")] for f in os.listdir(pdir) if f.endswith("_0.json"))
        names[s] = ts if s == "z2b" else ts[:N_Z2H]
    return names


def jobs(out):
    st = sets()
    names = sample(st)
    os.makedirs(out, exist_ok=True)
    rows = [(arm, s, t) for s in ("z2b", "z2h") for t in names[s] for arm in ("a", "b")]
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for r in rows:
            f.write(" ".join(r) + "\n")
    print(f"jobs {len(rows)}: z2b {len(names['z2b'])} tasks, z2h {len(names['z2h'])} tasks, 2 arms")


def read_exits(out):
    ex = {}
    p = os.path.join(out, "exits.txt")
    if os.path.isfile(p):
        for line in open(p):
            arm, s, t, label = line.split()[:4]
            ex.setdefault((arm, s, t), []).append(label)
    return ex


RERUN = ("wall", "memory", "nofile")  # the only stops that get one rerun; any other label is a crash and stays
# anchored on the interpreter, so the wrappers (timeout, /usr/bin/time) are not counted (coordinator review 2026-12-31)
HEAVY = r"^[^ ]*python[0-9.]* .*(binder_g2|w2n_fix_launch|w2n_l3_launch)"


def state(labels):
    """todo | again | done for one job's exit labels: one rerun only after wall, memory or nofile"""
    if not labels:
        return "todo"
    if "ok" in labels or "stopped-twice" in labels or any(x not in RERUN for x in labels):
        return "done"
    return "again" if len(labels) == 1 else "done"


def heavy():
    return int(subprocess.run(["pgrep", "-fc", HEAVY], capture_output=True, text=True).stdout.strip() or 0)


def gate():
    """at most 8 heavy binder processes on the host and MemAvailable >= 16 GB before a launch"""
    while True:
        n = heavy()
        mem = 0
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                mem = int(line.split()[1]) // (1024 * 1024)
        if n < 8 and mem >= 16:
            return
        time.sleep(15)


def run(out, py, workers):
    st = sets()
    rows = [tuple(line.split()) for line in open(os.path.join(out, "jobs.txt"))]
    ex = read_exits(out)
    queue = []
    for r in rows:
        js = state(ex.get(r, []))
        if js != "done":
            queue.append((r, js == "again"))
    workers = min(int(workers), 5)
    lock = threading.Lock()
    fix = os.path.join(HERE, "notation_fixsolve.py")
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"start {stamp()} workers={workers} queue={len(queue)} heavy_now={heavy()}\n"
                f"  sha256 driver={sha(os.path.abspath(__file__))} launcher={sha(LAUNCHER)} binder={sha(BINDER)} "
                f"notation_fixsolve={sha(fix)} z2b_tasks={sha(st['z2b'][0])} z2h_tasks={sha(st['z2h'][0])}\n")

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                (arm, s, t), again = queue.pop(0)
            d = os.path.join(out, arm, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{SEED}.json")
            if again:
                for ext in ("", ".log", ".time", ".solve.json"):
                    if os.path.isfile(res + ext):
                        shutil.move(res + ext, res + ext + ".stop1")
            with lock:
                gate()
                with open(os.path.join(out, "launched.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {SEED} {stamp()}{' rerun' if again else ''}\n")
            argv = ["timeout", WALL, "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", LAUNCHER, st[s][0], t, SEED, res] + P_ARGS + ARMS[arm]
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            if rc == 0 and os.path.isfile(res):
                lab = "ok"
            elif rc == 124:
                lab = "wall"
            elif rc in (137, 143):
                lab = "memory"
            elif rc == 0:
                lab = "nofile"
            elif rc < 0:
                lab = f"sig{-rc}"
            else:
                lab = f"exit{rc}"
            lab2 = "stopped-twice" if lab in RERUN and again else None
            with lock:
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"{arm} {s} {t} {lab} {SEED} {stamp()}\n")
                    if lab2:
                        f.write(f"{arm} {s} {t} {lab2} {SEED} {stamp()}\n")
                if lab in RERUN and not again:
                    queue.append(((arm, s, t), True))

    ths = [threading.Thread(target=worker) for _ in range(workers)]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()
    with open(os.path.join(out, "stamps.txt"), "a") as f:
        f.write(f"end {stamp()}\n")


def compare(out):
    st = sets()
    rows = [tuple(line.split()) for line in open(os.path.join(out, "jobs.txt"))]
    ex = read_exits(out)
    rep = {"runs": {}, "count": {}, "stamp": stamp()}
    for arm in ("a", "b"):
        c = {"jobs": 0, "final_ok": 0, "result": 0, "fields_equal": 0, "mismatch": [], "missing": [], "first_stops": [],
             "not_final_ok": [], "violations": 0, "shadow_checked": 0, "shadow_would_save": 0}
        for (a, s, t) in rows:
            if a != arm:
                continue
            c["jobs"] += 1
            labels = ex.get((a, s, t), [])
            # one rerun after wall/memory/nofile is allowed and its result counts (coordinator rule); listed apart
            if labels and labels[-1] == "ok":
                c["final_ok"] += 1
                if len(labels) > 1:
                    c["first_stops"].append(f"{s} {t} {' '.join(labels)}")
            else:
                c["not_final_ok"].append(f"{s} {t} {' '.join(labels) or 'never-run'}")
            res = os.path.join(out, arm, s, f"{t}_{SEED}.json")
            ref = os.path.join(st[s][1], f"{t}_{SEED}.json")
            if not os.path.isfile(res):
                c["missing"].append(f"{s} {t}")
                continue
            c["result"] += 1
            r, q = json.load(open(res)), json.load(open(ref))
            diff = [k for k in FIELDS if r.get(k) != q.get(k)]
            l3 = r.get("l3", {})
            row = {"diff": diff, "violations": l3.get("shadow_violations"), "would_save": l3.get("shadow_would_save"),
                   "checked": l3.get("shadow_checked"), "evals": r.get("evals"), "seconds": r.get("seconds")}
            rep["runs"][f"{arm} {s} {t}"] = row
            if diff:
                c["mismatch"].append(f"{s} {t}: {','.join(diff)}")
            else:
                c["fields_equal"] += 1
            if arm == "b":
                v = l3.get("shadow_violations")
                c["violations"] += len(v) if isinstance(v, list) else int(v or 0)
                c["shadow_checked"] += int(l3.get("shadow_checked") or 0)
                c["shadow_would_save"] += int(l3.get("shadow_would_save") or 0)
        rep["count"][arm] = c
    # pass: a final ok for every job, all 11 fields equal, 0 violations (no stopped-twice, no crash: both leave no final ok)
    ok = all(rep["count"][a]["final_ok"] == rep["count"][a]["jobs"] == rep["count"][a]["fields_equal"] for a in ("a", "b"))
    ok = ok and rep["count"]["b"]["violations"] == 0
    rep["v0_runs_pass"] = ok
    with open(os.path.join(out, "v0_report.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    for arm in ("a", "b"):
        c = rep["count"][arm]
        print(arm, {k: (v if not isinstance(v, list) else len(v)) for k, v in c.items()})
    print("v0_runs_pass", ok)


if __name__ == "__main__":
    cmds = {"jobs": jobs, "run": run, "compare": compare}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
