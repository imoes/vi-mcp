"""Window test of W2N (docs/PREREG_Z2_W2N_WINDOW.md): B / B-seen / P-seen / B-wide on the spent sets g8e, g8h and blind_z2.

FIX RERUN COPY (docs/PREREG_Z2_W2N_WINDOW_amendment_fix.md): identical to w2n_window.py (sha256 47ccc9c8...) except that "run"
starts w2n_fix_launch.py, which installs the solver fix (notation_fixsolve.py) and then runs the frozen binder unchanged.

binder_g2_w2n_window.py is a copy of the frozen binder_g2_w2n.py (sha256 73b0f4cc...) with two switches and one counter:
  --window evals|seen   evals = the frozen behaviour (the look-ahead window grows by the evaluations a candidate costs);
                        seen  = the window grows by one for every ranked candidate reached after a partial clause exists,
                                evaluated, cached, unsafe or skipped by a prune alike;
  --look N              the window length (frozen: 100);
  budget_stops          counts how often a budget or pass-1 cap check stopped a covering round (instrumentation only).

Arms (all with the frozen budget 15,000 and rank):
  B       stored runs (W2N_B_G8E, W2N_B_G8H, W2N_B_Z2)
  P       stored stage 1 runs (P_ROOT/<set>/)
  bseen   --prune none     --window seen  --look 100
  pseen   --prune p1,p2,p3 --window seen  --look 100
  bwide   --prune none     --window evals --look 200

usage:
  w2n_window.py checkjobs OUT SELECTION_JSON         pre-freeze check: the stage 0 reproduction rows x {repro_b, repro_p, bseen, pseen}
  w2n_window.py jobs OUT                             main run: seeds 0-4, seed-major, then set, task, arm (bseen, pseen, bwide)
  w2n_window.py run OUT PY WORKERS [DEADLINE_H]      run OUT/jobs.txt; no new run starts after DEADLINE_H hours (default: none)
  w2n_window.py checkreport OUT P_ROOT               reproduction (repro_b = stored B, repro_p = stored P) and M1 on the check rows
  w2n_window.py report OUT P_ROOT G8E_G G8H_G Z2_G   main read-out: complete seed prefix, contrasts, M1, readings -> OUT/window.json

M1 (path identity, a consequence of the code, checked): for a (set, task, seed) whose bseen run has budget_stops == 0 and
evals < budget, the pseen run has the same solved, program, accepted and cex, and evals <= the bseen evals.

Each run: own systemd user scope, MemoryMax 8G, no swap, nice 19, OMP 1, 3,600 s wall; gate MemAvailable >= 16 GB and load < 28 before
every start; at most 8 workers. Wall hits and memory kills are censored, no retry.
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
ARGS = {"repro_b": ["--prune", "none", "--window", "evals", "--look", "100"],
        "repro_p": ["--prune", "p1,p2,p3", "--window", "evals", "--look", "100"],
        "bseen": ["--prune", "none", "--window", "seen", "--look", "100"],
        "pseen": ["--prune", "p1,p2,p3", "--window", "seen", "--look", "100"],
        "bwide": ["--prune", "none", "--window", "evals", "--look", "200"]}
MAIN_ARMS = ("bseen", "pseen", "bwide")
MAIN_SEEDS = range(5)
MIN_SEEDS = 3
COMPARE = ("evals", "program", "solved", "accepted", "candidates", "cex", "restarts", "value")
M1_SAME = ("solved", "program", "accepted", "cex")


def task_names(s):
    spec = importlib.util.spec_from_file_location("bt_" + s, os.path.join(HERE, SETS[s][0]))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return sorted(m.TASKS)


def load(p):
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        return json.load(f)


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def checkjobs(out, selection_json):
    with open(selection_json) as f:
        rows = json.load(f)["repro"]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for s, t, sd in rows:
            for arm in ("repro_b", "repro_p", "bseen", "pseen"):
                f.write(f"{arm} {s} {t} {sd}\n")
    print(f"check rows {len(rows)}, runs {4 * len(rows)}")


def jobs(out):
    names = {s: task_names(s) for s in SETS}
    os.makedirs(out, exist_ok=True)
    n = 0
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for sd in MAIN_SEEDS:
            for s in SETS:
                for t in names[s]:
                    for arm in MAIN_ARMS:
                        f.write(f"{arm} {s} {t} {sd}\n")
                        n += 1
    print(f"main runs {n}")


def gate():
    while True:
        with open("/proc/meminfo") as f:
            avail = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:")) // 1048576
        with open("/proc/loadavg") as f:
            load_ = float(f.read().split()[0])
        if avail >= 16 and load_ < 28:
            return
        time.sleep(60)


def run(out, py, workers, deadline_h=None):
    with open(os.path.join(out, "jobs.txt")) as f:
        queue = [l.split() for l in f if l.strip()]
    lock = threading.Lock()
    t_end = time.time() + float(deadline_h) * 3600 if deadline_h else None
    with open(os.path.join(out, "driver_stamps.txt"), "a") as f:
        f.write(f"start {stamp()} workers={min(int(workers), 8)} deadline_h={deadline_h}\n")

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                if t_end is not None and time.time() >= t_end:
                    return
                arm, s, t, sd = queue.pop(0)
            d = os.path.join(out, arm, s)
            os.makedirs(d, exist_ok=True)
            res = os.path.join(d, f"{t}_{sd}.json")
            if os.path.isfile(res):
                continue
            with lock:
                gate()
            argv = ["timeout", "3600", "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
                    "nice", "-n", "19", "env", "OMP_NUM_THREADS=1", "/usr/bin/time", "-o", res + ".time", "-f", "%e %M",
                    py, "-I", os.path.join(HERE, "w2n_fix_launch.py"), os.path.join(HERE, SETS[s][0]), t, sd, res] + ARGS[arm]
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
                    f.write(f"{arm} {s} {t} {sd} {st} {stamp()}\n")

    ths = [threading.Thread(target=worker) for _ in range(min(int(workers), 8))]
    for th in ths:
        th.start()
        time.sleep(2)
    for th in ths:
        th.join()
    with open(os.path.join(out, "driver_stamps.txt"), "a") as f:
        f.write(f"end {stamp()} left_in_queue={len(queue)}\n")


def m1(bs, ps):
    """None if M1 does not apply, else the list of differing fields (empty = holds)"""
    if bs is None or ps is None or bs.get("budget_stops", 0) != 0 or bs["evals"] >= bs["budget"]:
        return None
    diff = [k for k in M1_SAME if bs.get(k) != ps.get(k)]
    if ps["evals"] > bs["evals"]:
        diff.append("evals_P_above_B")
    return diff


def exits(out):
    """(arm, set, task, seed) -> label of the last exit line"""
    lab = {}
    p = os.path.join(out, "exits.txt")
    if os.path.isfile(p):
        with open(p) as f:
            for l in f:
                arm, s, t, sd, st, _ts = l.split()
                lab[(arm, s, t, int(sd))] = st
    return lab


def checkreport(out, p_root):
    with open(os.path.join(out, "jobs.txt")) as f:
        rows = sorted({(s, t, int(sd)) for _a, s, t, sd in (l.split() for l in f if l.strip())})
    rep = {"rows": [], "repro_b_equal": 0, "repro_p_equal": 0, "m1_applies": 0, "m1_holds": 0, "m1_exceptions": [], "missing": []}
    for s, t, sd in rows:
        r = {a: load(os.path.join(out, a, s, f"{t}_{sd}.json")) for a in ("repro_b", "repro_p", "bseen", "pseen")}
        ref_b = load(os.path.join(os.environ[SETS[s][1]], f"{t}_{sd}.json"))
        ref_p = load(os.path.join(p_root, s, f"{t}_{sd}.json"))
        row = {"set": s, "task": t, "seed": sd}
        for a, ref in (("repro_b", ref_b), ("repro_p", ref_p)):
            if r[a] is None or ref is None:
                rep["missing"].append([a, s, t, sd, "run" if r[a] is None else "stored"])
                row[a] = None
                continue
            d = [k for k in COMPARE if r[a].get(k) != ref.get(k)]
            row[a] = d
            if not d:
                rep[a + "_equal"] += 1
        if r["bseen"] is None or r["pseen"] is None:
            rep["missing"].append(["bseen/pseen", s, t, sd, "run"])
        d = m1(r["bseen"], r["pseen"])
        row["m1"] = d
        row["bseen_budget_stops"] = r["bseen"].get("budget_stops") if r["bseen"] else None
        row["bseen_same_as_B"] = (r["bseen"] is not None and ref_b is not None
                                  and all(r["bseen"].get(k) == ref_b.get(k) for k in ("evals", "program")))
        if d is not None:
            rep["m1_applies"] += 1
            if d:
                rep["m1_exceptions"].append(row)
            else:
                rep["m1_holds"] += 1
        rep["rows"].append(row)
    rep["n_rows"] = len(rows)
    rep["bseen_differs_from_B"] = sum(1 for x in rep["rows"] if not x["bseen_same_as_B"])
    rep["written"] = stamp()
    with open(os.path.join(out, "check.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps({k: rep[k] for k in ("n_rows", "repro_b_equal", "repro_p_equal", "m1_applies", "m1_holds",
                                          "bseen_differs_from_B")} | {"m1_exceptions": len(rep["m1_exceptions"]),
                                                                      "missing": len(rep["missing"])}))


def report(out, p_root, g8e_g, g8h_g, z2_g):
    sys.path.insert(0, HERE)
    import w2n_score as ws  # frozen scorer; only its seed range is set here, the file is unchanged
    names = {s: task_names(s) for s in SETS}
    lab = exits(out)
    # complete seed prefix: every run of every main arm on every task of every set has an exit line (ok, wall, memory, ...)
    k = -1
    for sd in MAIN_SEEDS:
        if all((a, s, t, sd) in lab for a in MAIN_ARMS for s in SETS for t in names[s]):
            k = sd
        else:
            break
    rep = {"seeds_complete": list(range(k + 1)), "written": stamp()}
    gdir = {"g8e": g8e_g, "g8h": g8h_g, "z2": z2_g}
    # M1 over every finished main pair
    m1r = {"applies": 0, "holds": 0, "exceptions": []}
    for sd in MAIN_SEEDS:
        for s in SETS:
            for t in names[s]:
                bs = load(os.path.join(out, "bseen", s, f"{t}_{sd}.json"))
                ps = load(os.path.join(out, "pseen", s, f"{t}_{sd}.json"))
                d = m1(bs, ps)
                if d is None:
                    continue
                m1r["applies"] += 1
                if d:
                    m1r["exceptions"].append({"set": s, "task": t, "seed": sd, "fields": d})
                else:
                    m1r["holds"] += 1
    rep["m1"] = m1r
    if k + 1 < MIN_SEEDS:
        rep["readings"] = None
        rep["why_no_readings"] = f"only {k + 1} complete seeds, the prereg needs {MIN_SEEDS}"
    else:
        ws.SEEDS = range(k + 1)
        dirs = {"B": lambda s: os.environ[SETS[s][1]], "P": lambda s: os.path.join(p_root, s),
                "bseen": lambda s: os.path.join(out, "bseen", s), "pseen": lambda s: os.path.join(out, "pseen", s),
                "bwide": lambda s: os.path.join(out, "bwide", s)}
        contrasts = {"C1_prune_neutral_window": ("bseen", "pseen"), "C2_window_wider": ("B", "bwide"),
                     "C3_stage1_on_these_seeds": ("B", "P"), "C4_counting_change": ("B", "bseen"),
                     "C5_P_against_wider_B": ("bwide", "P")}
        rep["contrasts"] = {}
        for cname, (base, arm) in contrasts.items():
            sets = [ws.score_set(s, os.path.join(HERE, SETS[s][0]), dirs[base](s), dirs[arm](s), gdir[s]) for s in SETS]
            for x in sets:
                x["base"], x["arm"] = base, arm
                x["gain_by"] = ("coverage" if x["coverage"]["P"] >= x["coverage"]["B"] + 1 else
                                "ratio" if x["stage1_gain"] else None)
            g = {"gain_sets": [x["set"] for x in sets if x["stage1_gain"]],
                 "harm_ok_all": all(x["stage1_harm_ok"] for x in sets)}
            g["passed"] = len(g["gain_sets"]) >= 2 and g["harm_ok_all"]
            rep["contrasts"][cname] = {"base": base, "arm": arm, "gate": g, "sets": sets}
        c = rep["contrasts"]
        prune = c["C1_prune_neutral_window"]["gate"]["passed"]
        window = c["C2_window_wider"]["gate"]["passed"]
        rep["readings"] = {
            "valid": not m1r["exceptions"],
            "C3_reproduces_stage1_gate": c["C3_stage1_on_these_seeds"]["gate"]["passed"],
            "prune_effect_under_neutral_window": prune,
            "window_effect_alone": window,
            "case": {(True, False): "A prune", (False, True): "B window", (True, True): "C both", (False, False): "D neither"}[
                (prune, window)],
        }
    with open(os.path.join(out, "window.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    print(json.dumps({"seeds_complete": rep["seeds_complete"], "m1": {k_: (len(v) if isinstance(v, list) else v)
                                                                       for k_, v in m1r.items()},
                      "readings": rep["readings"]}))


if __name__ == "__main__":
    {"checkjobs": checkjobs, "jobs": jobs, "run": run, "checkreport": checkreport, "report": report}[sys.argv[1]](*sys.argv[2:])
