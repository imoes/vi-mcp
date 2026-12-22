"""Stage 0 of PREREG_Z2_W2N (reproduction and shadow soundness), no counted run.

usage:
  w2n_stage0.py jobs   OUT_DIR                 write OUT_DIR/jobs.txt (reproduction + shadow) and OUT_DIR/selection.json
  w2n_stage0.py run    OUT_DIR PY [WORKERS]    run the jobs (at most 8 workers), skip finished ones, append OUT_DIR/exits.txt
  w2n_stage0.py report OUT_DIR                 compare with the stored B runs, sum the shadow counters, write OUT_DIR/stage0.json
  w2n_stage0.py jobs1  OUT_DIR                 stage 1 (prereg §Stage 1): write OUT_DIR/jobs.txt with P (--prune p1,p2,p3) on g8e, g8h
                                               and blind_z2, 40 tasks x seeds 0-9 (1,200 runs); results in OUT_DIR/stage1/<set>/; then `run`

Stored B runs (read only), given as directories in the environment so no host path is in the repository:
  W2N_B_G8E  (g8e: binder_g/g8e_runs), W2N_B_G8H (g8h), W2N_B_Z2 (blind_z2). File layout: <task>_<seed>.json.

Selection (prereg §Stage 0, item 2):
  g8e: sorted task positions 0, 3, ..., 39, seed 0; g8h: positions 1, 4, ..., 37, seed 1;
  blind_z2: cavesurvey_noted, pottery_queued, scorelibrary_tagged, vineyard_queued at seeds 0 and 1, positions 2, 10, 18, 26, 34 at seed 2.
  A run without a stored B file moves to the same task at the next seed (up to seed 9); every replacement is listed.
Shadow (item 3): blind_z2, all 40 tasks x seeds 0, 1, 2, --prune p1,p2,p3 --shadow.

Each run: its own systemd user scope, MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1, 3,600 s wall, /usr/bin/time.
Start gate before every run: MemAvailable >= 16 GB and load < 28.
"""
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {"g8e": ("blind_g8e/blind_tasks.py", "W2N_B_G8E"),
        "g8h": ("blind_g8h/blind_tasks.py", "W2N_B_G8H"),
        "z2": ("blind_z2/blind_tasks.py", "W2N_B_Z2")}
CLASS4 = ["cavesurvey_noted", "pottery_queued", "scorelibrary_tagged", "vineyard_queued"]
COMPARE = ("evals", "program", "solved", "accepted", "candidates", "cex", "restarts", "value")


def task_names(s):
    spec = importlib.util.spec_from_file_location("bt_" + s, os.path.join(HERE, SETS[s][0]))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return sorted(m.TASKS)


def b_path(s, t, seed):
    return os.path.join(os.environ[SETS[s][1]], f"{t}_{seed}.json")


def select():
    names = {s: task_names(s) for s in SETS}
    want = ([("g8e", names["g8e"][i], 0) for i in range(0, 40, 3)]
            + [("g8h", names["g8h"][i], 1) for i in range(1, 40, 3)]
            + [("z2", t, s) for t in CLASS4 for s in (0, 1)]
            + [("z2", names["z2"][i], 2) for i in (2, 10, 18, 26, 34)])
    chosen, replaced = [], []
    for s, t, seed in want:
        sd = seed
        while sd <= 9 and (not os.path.isfile(b_path(s, t, sd)) or (s, t, sd) in chosen):
            sd += 1
        if sd > 9:
            replaced.append({"set": s, "task": t, "seed": seed, "to": None})
            continue
        if sd != seed:
            replaced.append({"set": s, "task": t, "seed": seed, "to": sd})
        chosen.append((s, t, sd))
    shadow = [("z2", t, sd) for t in names["z2"] for sd in (0, 1, 2)]
    return chosen, replaced, shadow


def cmd_jobs(out):
    chosen, replaced, shadow = select()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for s, t, sd in chosen:
            f.write(f"repro {s} {t} {sd}\n")
        for s, t, sd in shadow:
            f.write(f"shadow {s} {t} {sd}\n")
    with open(os.path.join(out, "selection.json"), "w") as f:
        json.dump({"repro": chosen, "replaced": replaced, "shadow_n": len(shadow)}, f, indent=1)
    print(f"repro {len(chosen)} (replaced {len(replaced)}: {replaced}), shadow {len(shadow)}")


def cmd_jobs1(out):
    os.makedirs(out, exist_ok=True)
    n = 0
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for s in SETS:
            for t in task_names(s):
                for sd in range(10):
                    f.write(f"stage1 {s} {t} {sd}\n")
                    n += 1
    print(f"stage1 {n}")


def gate():
    while True:
        with open("/proc/meminfo") as f:
            avail = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:")) // 1048576
        with open("/proc/loadavg") as f:
            load = float(f.read().split()[0])
        if avail >= 16 and load < 28:
            return
        time.sleep(60)


def cmd_run(out, py, workers=6):
    workers = min(int(workers), 8)
    with open(os.path.join(out, "jobs.txt")) as f:
        jobs = [l.split() for l in f if l.strip()]
    lock = threading.Lock()
    queue = list(jobs)

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                kind, s, t, sd = queue.pop(0)
            d = os.path.join(out, kind, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if os.path.isfile(res):
                continue
            extra = {"repro": ["--prune", "none"], "shadow": ["--prune", "p1,p2,p3", "--shadow"],
                     "stage1": ["--prune", "p1,p2,p3"]}[kind]
            with lock:
                gate()
            argv = ["timeout", "3600", "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", os.path.join(HERE, "binder_g2_w2n.py"), os.path.join(HERE, SETS[s][0]), t, sd, res] + extra
            with open(res + ".log", "w") as lg:
                rc = subprocess.call(argv, stdout=lg, stderr=subprocess.STDOUT)
            st = "ok" if rc == 0 and os.path.isfile(res) else {124: "wall", 137: "memory", 143: "memory"}.get(rc, f"exit{rc}")
            stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            with lock:
                with open(os.path.join(out, "exits.txt"), "a") as f:
                    f.write(f"{kind} {s} {t} {sd} {st} {stamp}\n")

    ths = [threading.Thread(target=worker) for _ in range(workers)]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()


def cmd_report(out):
    with open(os.path.join(out, "jobs.txt")) as f:
        jobs = [l.split() for l in f if l.strip()]
    rep = {"repro": {"n": 0, "equal": 0, "missing_run": [], "diff": []},
           "shadow": {"n": 0, "missing_run": [], "equal_to_B": 0, "no_B": [], "diff_to_B": [],
                      "candidates_evaluated": 0, "flagged": {"p1": 0, "p2": 0, "p3": 0},
                      "violations": {"p1": 0, "p2": 0, "p3": 0}, "p2_excluded": 0, "examples": []}}
    for kind, s, t, sd in jobs:
        r = rep[kind]
        r["n"] += 1
        p = os.path.join(out, kind, s, f"{t}_{sd}.json")
        if not os.path.isfile(p):
            r["missing_run"].append([s, t, sd])
            continue
        with open(p) as f:
            got = json.load(f)
        bp = b_path(s, t, sd)
        b = None
        if os.path.isfile(bp):
            with open(bp) as f:
                b = json.load(f)
        if kind == "repro":
            diff = [k for k in COMPARE if b is None or got.get(k) != b.get(k)]
            if diff:
                r["diff"].append({"set": s, "task": t, "seed": sd, "fields": diff})
            else:
                r["equal"] += 1
        else:
            w = got.get("w2n", {})
            r["candidates_evaluated"] += got.get("evals", 0)
            for k in ("p1", "p2", "p3"):
                r["flagged"][k] += w.get("flagged", {}).get(k, 0)
                r["violations"][k] += w.get("violations", {}).get(k, 0)
            r["p2_excluded"] += w.get("p2_excluded", 0)
            for e in w.get("examples", []):
                if len(r["examples"]) < 20:
                    r["examples"].append({"task": t, "seed": sd, **e})
            if b is None:
                r["no_B"].append([t, sd])
            else:
                diff = [k for k in COMPARE if got.get(k) != b.get(k)]
                if diff:
                    r["diff_to_B"].append({"task": t, "seed": sd, "fields": diff})
                else:
                    r["equal_to_B"] += 1
    sh = rep["shadow"]
    ev = max(sh["candidates_evaluated"], 1)
    sh["flagged_share"] = {k: round(v / ev, 4) for k, v in sh["flagged"].items()}
    rep["pass"] = (rep["repro"]["equal"] == rep["repro"]["n"] and not rep["repro"]["missing_run"]
                   and sum(sh["violations"].values()) == 0 and not sh["missing_run"])
    rep["written"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(out, "stage0.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps({k: (v if k != "shadow" else {x: v[x] for x in v if x != "examples"}) for k, v in rep.items()}, indent=1))


if __name__ == "__main__":
    c = sys.argv[1]
    {"jobs": cmd_jobs, "jobs1": cmd_jobs1, "run": cmd_run, "report": cmd_report}[c](*sys.argv[2:])
