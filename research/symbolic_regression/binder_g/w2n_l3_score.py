"""Scoring of the Z2 L3 development gate (docs/PLAN_Z2_L3_GATE.md section 4), through the frozen w2n_score.py, after the last job.

Inputs are built as symlink directories, so that the frozen scorer reads exactly the runs that count:
  L3 (scorer arm "P")   the development run's l3/<set> files whose final label in exits.txt is ok. A job labelled wall, memory,
                        nofile-twice or a crash is CENSOR even if a result file exists (listed from stops.txt).
  P  (scorer arm "B")   blind_z2b: the stored stage 2 P files + L3-0's saffron seeds 6-9 + the development run's p/z2b files with
                        final label ok ("with all seeds launched"); blind_z2h: the stored P files.
  gp2 U (arm "G")       the stored gp2 U runs, unchanged.
A second scorer call over the stored stage 2 P files alone gives P's count of record on blind_z2b (31 in RESULT_Z2_W2N_STAGE2.md).

Gate (all thresholds from the plan):
  G1  target tasks {nettle, kelp, thistle, signalbox, fishery, printshop, roastery} covered by L3 and not by P   >= 2
  G2  sum over both sets of C(L3) - C(P)                                                                       >= +3
  H   tasks covered by P and not by L3, both sets                                                              <= 2
  W1  jobs P solved (pair value below CENSOR) that L3 stopped at the wall or memory limit, both sets           <= 5
  W2  median wall seconds per run of L3 <= 2 x P's (the scorer's median_wall_seconds, as stage 2's F4)         on both sets
Reported beside it: coverage per set, C(P) of record and with all seeds, W/L/T of L3 against gp2 U, wall and memory stops of
both arms separately (each with the other arm's state of the same job), CENSOR jobs with a result file, l3 sources, carry_skips,
combine triggers (search seconds, nodes, solutions with a bound entry), the L3/P evaluation ratio on co-solved runs, thistle.

Paths come from the environment (the repository is public):
  W2N_Z2B_TASKS, W2N_Z2H_TASKS   task files (sha256 pinned unless --made-up)
  W2N_Z2B_P, W2N_Z2H_P           stored P result dirs (exits.txt and exits_labels.txt two levels up)
  W2N_L3ZERO_P                   L3-0's P dir (saffron seeds 6-9)
  W2N_Z2B_G, W2N_Z2H_G           stored gp2 U dirs ({task}_{seed}_U.json)
usage: w2n_l3_score.py DEV_OUT SCORE_OUT [--made-up]
  --made-up  for the test on made-up files only: skips the task-file sha pins and marks every output MADE-UP
"""
import json
import os
import re
import statistics as stx
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from score_portfolio import CENSOR  # noqa: E402
from w2n_l3_v0 import Z2B_SHA, Z2H_SHA, sha, stamp  # noqa: E402

SCORER = os.path.join(HERE, "w2n_score.py")
SCORER_SHA = "bf306a38bbe4ecd2de94bfda8be248fc67737d401dbee558fdc3bd16684a0329"
PORTFOLIO_SHA = "4966039dbeb3961132f8d0abc4ef7d8539118a0055fdf2dff139104124213022"
TARGETS = ("nettle", "kelp", "thistle", "signalbox", "fishery", "printshop", "roastery")
THRESH = {"G1": 2, "G2": 3, "H": 2, "W1": 5, "W2_factor": 2.0}
FINAL = ("ok", "wall", "memory", "nofile-twice")
SETS = ("z2b", "z2h")


def load(p):
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        return json.load(f)


def pval(r):
    return r["evals"] if r and r.get("solved") and r["evals"] < CENSOR else CENSOR


def final_labels(path, arm_filter=None):
    """{(arm, set, task, seed): last label} from an exits file (development run: 'arm set task seed label stamp')"""
    lab = {}
    if os.path.isfile(path):
        for line in open(path):
            w = line.split()
            if arm_filter and w[0] != arm_filter:
                continue
            lab[(w[0], w[1], w[2], int(w[3]))] = w[4]
    return lab


def stored_p_labels(pdir):
    """stored P labels (stage 2 / w2n_hard): exits_labels.txt's final label for non-ok exits, else exits.txt"""
    root = os.path.join(pdir, "..", "..")
    lab = final_labels(os.path.join(root, "exits.txt"), "p")
    p = os.path.join(root, "exits_labels.txt")
    if os.path.isfile(p):
        for line in open(p):
            w = line.split()
            if w[0] == "p":
                lab[("p", w[1], w[2], int(w[3]))] = w[5]
    return {(k[2], k[3]): v for k, v in lab.items()}


def link(src, dst):
    if os.path.lexists(dst):
        sys.exit(f"refused: two sources for {os.path.basename(dst)}")
    os.symlink(os.path.abspath(src), dst)


def build_inputs(dev, out, labels):
    """symlink directories for the scorer; returns the directory map"""
    d = {k: os.path.join(out, "in", k) for k in ("l3_z2b", "l3_z2h", "p_z2b", "p_z2h")}
    for p in d.values():
        os.makedirs(p)
    for (arm, s, t, sd), lab in labels.items():
        if lab != "ok":
            continue
        src = os.path.join(dev, arm, s, f"{t}_{sd}.json")
        if not os.path.isfile(src):
            sys.exit(f"refused: label ok without a result file: {arm} {s} {t} {sd}")
        link(src, os.path.join(d[f"{arm}_{s}"], f"{t}_{sd}.json"))
    for s, env in (("z2b", "W2N_Z2B_P"), ("z2h", "W2N_Z2H_P")):
        for f in sorted(os.listdir(os.environ[env])):
            if re.fullmatch(r".+_\d+\.json", f):
                link(os.path.join(os.environ[env], f), os.path.join(d[f"p_{s}"], f))
    zero = os.environ["W2N_L3ZERO_P"]
    for sd in range(6, 10):
        link(os.path.join(zero, f"z2b_saffron_{sd}.json"), os.path.join(d["p_z2b"], f"z2b_saffron_{sd}.json"))
    return d


def run_scorer(args, out_json):
    r = subprocess.run([sys.executable, "-I", SCORER] + args + ["--out", out_json], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"refused: w2n_score.py failed: {r.stderr[-2000:]}")
    return load(out_json)


def main(dev, out, made_up=False):
    tag = "MADE-UP TEST" if made_up else "development run"
    if sha(SCORER) != SCORER_SHA or sha(os.path.join(HERE, "score_portfolio.py")) != PORTFOLIO_SHA:
        sys.exit("refused: the frozen scorer files differ from their pinned sha256")
    tasks = {"z2b": os.environ["W2N_Z2B_TASKS"], "z2h": os.environ["W2N_Z2H_TASKS"]}
    if not made_up and (sha(tasks["z2b"]) != Z2B_SHA or sha(tasks["z2h"]) != Z2H_SHA):
        sys.exit("refused: task file sha256 differs from the pin")
    # the run must be complete: every job has a final label, no crash label, the last driver start has its end line
    jobs = [tuple(line.split()) for line in open(os.path.join(dev, "jobs.txt"))]
    labels = final_labels(os.path.join(dev, "exits.txt"))
    open_jobs = [j for j in jobs if labels.get((j[0], j[1], j[2], int(j[3]))) not in FINAL]
    if open_jobs:
        sys.exit(f"refused: {len(open_jobs)} jobs without a final label (first: {' '.join(open_jobs[0])})")
    stamps = open(os.path.join(dev, "stamps.txt")).read().splitlines()
    starts = [i for i, s in enumerate(stamps) if s.startswith("start ")]
    if not starts or not any(s.startswith("end ") and "halted=False" in s for s in stamps[starts[-1]:]):
        sys.exit("refused: the last driver start has no clean end line")
    os.makedirs(out)
    d = build_inputs(dev, out, labels)
    g = {"z2b": os.environ["W2N_Z2B_G"], "z2h": os.environ["W2N_Z2H_G"]}
    main_args = []
    for s in SETS:
        main_args += ["--set", s, tasks[s], d[f"p_{s}"], d[f"l3_{s}"], g[s]]
    sc = run_scorer(main_args, os.path.join(out, "w2n_score_main.json"))
    rec = run_scorer(["--set", "z2b_record", tasks["z2b"], os.environ["W2N_Z2B_P"], os.environ["W2N_Z2B_P"], g["z2b"]],
                     os.path.join(out, "w2n_score_record.json"))
    by = {x["set"]: x for x in sc["sets"]}

    # coverage and the task-level gate parts, from the scorer's task medians (arm B = P, arm P = L3)
    rep = {"tag": tag, "stamp": stamp(), "sets": {}, "gate": {}}
    g1, g2, harm = [], 0, []
    for s in SETS:
        x = by[s]
        medP, medL, medG = x["task_medians"]["B"], x["task_medians"]["P"], x["task_medians"]["G"]
        cP, cL = x["coverage"]["B"], x["coverage"]["P"]
        g2 += cL - cP
        for t in medP:
            if medP[t] < CENSOR <= medL[t]:
                harm.append(t)
            if t.split("_")[1] in TARGETS and medL[t] < CENSOR <= medP[t]:
                g1.append(t)
        wlt = {"W": sum(1 for t in medL if medL[t] < medG[t]), "L": sum(1 for t in medL if medL[t] > medG[t]),
               "T": sum(1 for t in medL if medL[t] == medG[t])}
        wall = x["median_wall_seconds"]
        rep["sets"][s] = {"C_L3": cL, "C_P_all_seeds": cP, "C_G": x["coverage"]["G"], "WLT_L3_vs_G": wlt,
                          "Z2_L3_below_G": x["vs_G"]["P"]["Z2"], "median_wall_seconds": {"L3": wall["P"], "P": wall["B"]},
                          "W2_holds": wall["P"] is not None and wall["B"] is not None
                          and wall["P"] <= THRESH["W2_factor"] * wall["B"],
                          "missing_files": {"L3": len(x["missing_files"]["P"]), "P": len(x["missing_files"]["B"]),
                                            "G": len(x["missing_files"]["G"])},
                          "targets_present": sorted(t for t in medP if t.split("_")[1] in TARGETS)}
    rep["C_P_of_record_z2b"] = rec["sets"][0]["coverage"]["B"]

    # job-level: W1, stops of both arms, CENSOR with a result file
    pst = {"z2b": stored_p_labels(os.environ["W2N_Z2B_P"]), "z2h": stored_p_labels(os.environ["W2N_Z2H_P"])}
    for (arm, s, t, sd), lab in labels.items():
        if arm == "p":
            pst[s][(t, sd)] = lab

    def p_state(s, t, sd):
        r = load(os.path.join(d[f"p_{s}"], f"{t}_{sd}.json"))
        if r is None:
            return f"P {pst[s].get((t, sd), 'no-file-no-label')}"
        return f"P solved={r.get('solved')} evals={r.get('evals')} budget_stops={r.get('budget_stops')}"

    def l3_state(s, t, sd):
        lab = labels.get(("l3", s, t, sd))
        r = load(os.path.join(d[f"l3_{s}"], f"{t}_{sd}.json"))
        if r is None:
            return f"L3 {lab}"
        return f"L3 solved={r.get('solved')} evals={r.get('evals')} budget_stops={r.get('budget_stops')}"

    w1, stops = [], {"L3": {"wall": [], "memory": [], "nofile-twice": []}, "P": {"wall": [], "memory": [], "other": []}}
    for (arm, s, t, sd), lab in sorted(labels.items()):
        if arm == "l3" and lab in ("wall", "memory", "nofile-twice"):
            stops["L3"][lab].append(f"{s} {t} {sd} | {p_state(s, t, sd)}")
            if lab in ("wall", "memory") and pval(load(os.path.join(d[f"p_{s}"], f"{t}_{sd}.json"))) < CENSOR:
                w1.append(f"{s} {t} {sd} {lab}")
    for s in SETS:
        for (t, sd), lab in sorted(pst[s].items()):
            if lab != "ok":
                key = lab if lab in ("wall", "memory") else "other"
                stops["P"][key].append(f"{s} {t} {sd} {lab} | {l3_state(s, t, sd)}")
    censor_with_file = []
    sp = os.path.join(dev, "stops.txt")
    if os.path.isfile(sp):
        censor_with_file = [line.strip() for line in open(sp) if "result_file=yes" in line]

    # reported l3 details
    src, skips, trig = {}, 0, {"count": 0, "found": 0, "by_kind": {}, "seconds": 0.0, "nodes": 0, "bound_solutions": 0}
    ratios, thistle = [], []
    for (arm, s, t, sd), lab in sorted(labels.items()):
        if arm != "l3" or lab != "ok":
            continue
        r = load(os.path.join(d[f"l3_{s}"], f"{t}_{sd}.json"))
        l3 = r.get("l3", {})
        for v in l3.get("source", {}).values():
            src[v] = src.get(v, 0) + 1
        skips += l3.get("carry_skips", 0)
        for tr in l3.get("triggers", []):
            trig["count"] += 1
            trig["by_kind"][tr["kind"]] = trig["by_kind"].get(tr["kind"], 0) + 1
            trig["seconds"] += tr.get("seconds", 0.0)
            trig["nodes"] += sum(tr.get("nodes", []))
            if tr.get("found"):
                trig["found"] += 1
                tgt = tr["target"]
                if any(re.search(rf"\b{re.escape(tgt)}\(", c.split("<=", 1)[1]) for c in tr.get("clauses", []) if "<=" in c):
                    trig["bound_solutions"] += 1
        q = load(os.path.join(d[f"p_{s}"], f"{t}_{sd}.json"))
        if pval(r) < CENSOR and pval(q) < CENSOR:
            ratios.append(r["evals"] / q["evals"])
        if t.split("_")[1] == "thistle":
            thistle.append({"seed": sd, "L3_evals": r.get("evals"), "L3_solved": r.get("solved"),
                            "P": p_state(s, t, sd)})
    trig["seconds"] = round(trig["seconds"], 1)
    rep["reported"] = {"l3_source": src, "carry_skips": skips, "combine_triggers": trig,
                       "evals_ratio_L3_over_P_co_solved": {"runs": len(ratios),
                                                           "median": stx.median(ratios) if ratios else None},
                       "thistle": thistle}
    rep["stops"] = {a: {k: {"count": len(v), "jobs": v} for k, v in m.items()} for a, m in stops.items()}
    rep["censor_with_result_file"] = censor_with_file
    w2_all = all(rep["sets"][s]["W2_holds"] for s in SETS)
    rep["gate"] = {
        "G1": {"value": len(g1), "tasks": sorted(g1), "threshold": f">= {THRESH['G1']}", "pass": len(g1) >= THRESH["G1"]},
        "G2": {"value": g2, "threshold": f">= +{THRESH['G2']}", "pass": g2 >= THRESH["G2"]},
        "H": {"value": len(harm), "tasks": sorted(harm), "threshold": f"<= {THRESH['H']}", "pass": len(harm) <= THRESH["H"]},
        "W1": {"value": len(w1), "jobs": w1, "threshold": f"<= {THRESH['W1']}", "pass": len(w1) <= THRESH["W1"]},
        "W2": {"value": {s: rep["sets"][s]["median_wall_seconds"] for s in SETS}, "threshold": "L3 <= 2 x P on both sets",
               "pass": w2_all},
    }
    rep["gate_passed_without_V0"] = all(v["pass"] for v in rep["gate"].values())
    with open(os.path.join(out, "l3_gate.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    print(f"[{tag}] gate parts (V0 is counted apart):")
    for k, v in rep["gate"].items():
        print(f"  {k}: {v['value']}  threshold {v['threshold']}  {'PASS' if v['pass'] else 'FAIL'}")
    print(f"  all five: {'PASS' if rep['gate_passed_without_V0'] else 'FAIL'}")
    for s in SETS:
        x = rep["sets"][s]
        print(f"  {s}: C(L3) {x['C_L3']}, C(P) all seeds {x['C_P_all_seeds']}, C(G) {x['C_G']}, W/L/T vs G {x['WLT_L3_vs_G']}")
    print(f"  C(P) z2b of record {rep['C_P_of_record_z2b']} (RESULT_Z2_W2N_STAGE2.md: 31), with all seeds "
          f"{rep['sets']['z2b']['C_P_all_seeds']}")
    for a in ("L3", "P"):
        print(f"  stops {a}: " + ", ".join(f"{k} {len(v)}" for k, v in stops[a].items()))
    print(f"  CENSOR jobs with a result file: {len(censor_with_file)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "--made-up" in sys.argv[3:])
