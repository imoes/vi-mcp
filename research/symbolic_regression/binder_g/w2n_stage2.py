"""Stage 2 of PREREG_Z2_W2N on the blind set blind_z2b, with amendment 3 (docs/PREREG_Z2_W2N_amendment_stage2.md).

The binder runs reuse the fix runner w2n_window_fix.py unchanged: only its set, arms and seeds are set from outside. Every binder run goes
through w2n_fix_launch.py (notation_fixsolve.py, then the frozen binder_g2_w2n_window.py). gp2 U runs through w2n_stage2_gp2_run.sh,
which starts w2n_fix_gp2.py (the same fix, then the frozen gp2_arms_d1.py). The scores come from the frozen w2n_score.py, unchanged.

The task file is given in the environment, so no host path is in the repository:
  W2N_Z2B_TASKS   blind_z2b's blind_tasks.py (sha256 1c01a047..., docs/Z2B_FREEZE.md). Only its task names are read here.

Arms (binder_g2_w2n_window.py options):
  b       B, binder-G2 without prunes      --prune none     --window evals --look 100   (reproduces binder_g2_w2n.py --prune none)
  p       P, binder-G2 with the prunes     --prune p1,p2,p3 --window evals --look 100   (reproduces binder_g2_w2n.py)
  bseen   B-seen, the reported pair        --prune none     --window seen  --look 100
  pseen   P-seen, the reported pair        --prune p1,p2,p3 --window seen  --look 100
  shadow  the F3 shadow sample             --prune p1,p2,p3 --window evals --look 100 --shadow   (seed 0 only)

usage:
  w2n_stage2.py jobs OUT                        OUT/jobs.txt: the 40 shadow runs (seed 0) first, then seeds 0-9 seed-major, task, arm
                                                (b, p, bseen, pseen): 1,640 runs
  w2n_stage2.py run OUT PY WORKERS [DEADLINE_H] as w2n_window_fix.py run (exits.txt, driver_stamps.txt)
  w2n_stage2.py gp2prep GDIR                    the gp2 U work dir: blind_tasks.py (copied), g8f.sha256, jobs_g8f_U.txt by the g8f recipe
                                                (seed-major [(t, s) for s in range(10) for t in module.TASKS], random.Random(8).shuffle,
                                                lines "t s U")
  w2n_stage2.py shadow OUT                      F3: the prune violations summed over the shadow runs -> OUT/shadow.json, in the form
                                                w2n_score.py --stage0 reads ({"shadow": {"violations": ...}}), with runs and missing
  w2n_stage2.py pair OUT GDIR                   the reported pair: M1 over B-seen/P-seen and w2n_score.score_set(B-seen, P-seen, G)
                                                -> OUT/pair.json
  w2n_stage2.py solvestats OUT GDIR             the fix counters per arm and the sha check of every solve.json -> OUT/solvestats.json
The falsifiers: w2n_score.py --set z2b $W2N_Z2B_TASKS OUT/b/z2b OUT/p/z2b GDIR/runs --stage0 OUT/shadow.json --out OUT/score.json
"""
import hashlib
import importlib.util
import json
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w2n_window_fix as wf  # noqa: E402

SET = "z2b"
ARMS = ("b", "p", "bseen", "pseen")
SHADOW_SEEDS = (0,)
FIXED = os.path.join(HERE, "notation_fixsolve.py")
BINDER = os.path.join(HERE, "binder_g2_w2n_window.py")
GP2_D1_SHA = "76ac5a72a7ba13004a7071f62e3d7bdf303fffcbef060105c787f8c285379c14"  # the frozen gp2_arms_d1.py (G8d-1 d1.sha256)
ARGS = {"b": ["--prune", "none", "--window", "evals", "--look", "100"],
        "p": ["--prune", "p1,p2,p3", "--window", "evals", "--look", "100"],
        "bseen": ["--prune", "none", "--window", "seen", "--look", "100"],
        "pseen": ["--prune", "p1,p2,p3", "--window", "seen", "--look", "100"],
        "shadow": ["--prune", "p1,p2,p3", "--window", "evals", "--look", "100", "--shadow"]}


def tasks_py():
    return os.environ["W2N_Z2B_TASKS"]


def setup():
    wf.SETS = {SET: (tasks_py(), None)}  # os.path.join(HERE, absolute path) is the absolute path
    wf.ARGS = ARGS


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def jobs(out):
    setup()
    names = wf.task_names(SET)
    os.makedirs(out, exist_ok=True)
    rows = [("shadow", t, sd) for sd in SHADOW_SEEDS for t in names]
    rows += [(arm, t, sd) for sd in range(10) for t in names for arm in ARMS]
    with open(os.path.join(out, "jobs.txt"), "w") as f:
        for arm, t, sd in rows:
            f.write(f"{arm} {SET} {t} {sd}\n")
    print(f"tasks {len(names)}, runs {len(rows)}")


def run(out, py, workers, deadline_h=None):
    setup()
    wf.run(out, py, workers, deadline_h)


def gp2prep(gdir):
    src = tasks_py()
    os.makedirs(os.path.join(gdir, "runs"), exist_ok=True)
    dst = os.path.join(gdir, "blind_tasks.py")
    shutil.copyfile(src, dst)
    with open(os.path.join(gdir, "g8f.sha256"), "w") as f:
        f.write(f"{sha(dst)}  blind_tasks.py\n")
    spec = importlib.util.spec_from_file_location("bt_gp2prep", dst)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rows = [(t, s) for s in range(10) for t in m.TASKS]
    random.Random(8).shuffle(rows)
    with open(os.path.join(gdir, "jobs_g8f_U.txt"), "w") as f:
        for t, s in rows:
            f.write(f"{t} {s} U\n")
    print(json.dumps({"jobs": len(rows), "blind_tasks_sha256": sha(dst), "jobs_sha256": sha(os.path.join(gdir, "jobs_g8f_U.txt"))}))


def shadow(out):
    setup()
    names = wf.task_names(SET)
    viol = {"p1": 0, "p2": 0, "p3": 0}
    n, missing = 0, []
    for sd in SHADOW_SEEDS:
        for t in names:
            r = wf.load(os.path.join(out, "shadow", SET, f"{t}_{sd}.json"))
            if r is None:
                missing.append([t, sd])
                continue
            n += 1
            for k in viol:
                viol[k] += r.get("w2n", {}).get("violations", {}).get(k, 0)
    rep = {"shadow": {"violations": viol, "runs": n, "missing": missing, "planned": len(names) * len(SHADOW_SEEDS)},
           "written": wf.stamp()}
    with open(os.path.join(out, "shadow.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep["shadow"] | {"missing": len(missing)}))


def pair(out, gdir):
    setup()
    import w2n_score as ws  # frozen scorer, unchanged (seeds 0-9)
    names = wf.task_names(SET)
    m1 = {"applies": 0, "holds": 0, "exceptions": []}
    for t in names:
        for sd in range(10):
            bs = wf.load(os.path.join(out, "bseen", SET, f"{t}_{sd}.json"))
            ps = wf.load(os.path.join(out, "pseen", SET, f"{t}_{sd}.json"))
            d = wf.m1(bs, ps)
            if d is None:
                continue
            m1["applies"] += 1
            if d:
                m1["exceptions"].append({"task": t, "seed": sd, "differs": d})
            else:
                m1["holds"] += 1
    sc = ws.score_set(SET, tasks_py(), os.path.join(out, "bseen", SET), os.path.join(out, "pseen", SET), os.path.join(gdir, "runs"))
    rep = {"m1": m1, "valid": not m1["exceptions"], "pair": sc, "written": wf.stamp()}
    with open(os.path.join(out, "pair.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps({"m1_applies": m1["applies"], "m1_holds": m1["holds"], "m1_exceptions": len(m1["exceptions"]),
                      "coverage": sc["coverage"], "harm": len(sc["harm"]), "median_ratio": sc["median_ratio_P_over_B"]}))


def solvestats(out, gdir):
    want = {"notation_fixsolve_sha256": sha(FIXED)}
    rep = {}
    rows = []
    with open(os.path.join(out, "exits.txt")) as f:
        for l in f:
            arm, s, t, sd, st, _ts = l.split()
            if st == "ok":
                rows.append((arm, os.path.join(out, arm, s, f"{t}_{sd}.json.solve.json"), {"binder_sha256": sha(BINDER)}))
    gruns = os.path.join(gdir, "runs")
    for fn in sorted(os.listdir(gruns)):
        if fn.endswith("_U.json"):
            rows.append(("G", os.path.join(gruns, fn + ".solve.json"), {"gp2_arms_d1_sha256": GP2_D1_SHA}))
    for arm, p, extra in rows:
        a = rep.setdefault(arm, {"ok_runs": 0, "calls": 0, "early_false": 0, "runs_early_false": 0, "rewaits": 0,
                                 "runs_timeouts": 0, "bad": []})
        a["ok_runs"] += 1
        try:
            with open(p) as f:
                d = json.load(f)
            ok = all(d.get(k) == v for k, v in (want | extra).items())
        except (OSError, ValueError):
            d, ok = None, False
        if not ok:
            a["bad"].append(os.path.basename(p))
            continue
        st = d["solve_stats"]
        a["calls"] += st["calls"]
        a["early_false"] += st["early_false"]
        a["runs_early_false"] += st["early_false"] > 0
        a["rewaits"] += st["rewaits"]
        a["runs_timeouts"] += st["timeouts"] > 0
    out_rep = {"arms": rep, "bad_total": sum(len(a["bad"]) for a in rep.values()), "written": wf.stamp()}
    with open(os.path.join(out, "solvestats.json"), "w") as f:
        json.dump(out_rep, f, indent=1)
    print(json.dumps({k: {x: v[x] for x in ("ok_runs", "calls", "early_false", "runs_timeouts")} | {"bad": len(v["bad"])}
                      for k, v in rep.items()}))


if __name__ == "__main__":
    {"jobs": jobs, "run": run, "gp2prep": gp2prep, "shadow": shadow, "pair": pair, "solvestats": solvestats}[sys.argv[1]](*sys.argv[2:])
