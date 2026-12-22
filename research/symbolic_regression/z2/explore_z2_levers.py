"""Exploratory (after RESULT_Z2_HY / RESULT_Z2_TR; decides nothing): where do the Z2 arms lose, and which single lever could move
the count? Reads only our own outputs (teacher rows, arm result files, prior files, scorer outputs), never the blind task text.

Prints one JSON object:
  vocab       for every solved TB fallback pair: number of input predicates (the prior's keys = task.inputs) and how many of them
              the TB program uses; the count of pairs that use every input (why a top-k0 restriction can only lose here);
  stage_rule  TH's stage sets for k0 = 3 by input count (binder_g3_prior.stages: range(min(k0, n), n + 1), last = full);
  oracle      per task, the best task median over the arms T, TB, TH, TF, TR against G; the count of tasks the best arm wins;
  losses      the tasks the best arm does not win, classed: none_solves / only_gp2 / gp2_cheaper (with G and the best arm);
  teacher_on_losses  for every loss task: per seed, the 1-based first verified sample of this teacher and of OTHER.jsonl
              ("none" = 8 samples, none verified; null = no rows), i.e. what a stronger first sample would have to reach.
usage: explore_z2_levers.py TEACHER.jsonl OTHER.jsonl TB_DIR TH_DIR Z2HY.json Z2TR.json
Standard library only.
"""
import collections
import json
import os
import re
import sys

CENSOR, K, SEEDS = 15100, 8, range(10)


def pairs_of(path):
    by = collections.defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        by[(r["task"], r["seed"])].append(r)
    return by


def first_verified(rs):
    if not rs:
        return None
    rs = sorted(rs, key=lambda r: r["sample"])
    for i, r in enumerate(rs):
        if r.get("verified"):
            return i + 1
    return "none" if len(rs) == K else "incomplete"


def main(tj, oj, tb, th, hy, trj):
    by, ob = pairs_of(tj), pairs_of(oj)
    vocab = collections.Counter()
    for f in sorted(os.listdir(th)):
        if not f.endswith(".prior.json"):
            continue
        pr = json.load(open(os.path.join(th, f)))
        b = os.path.join(tb, f.replace(".prior", ""))
        if not os.path.exists(b):
            continue
        r = json.load(open(b))
        if not r.get("solved"):
            continue
        ins = set(pr["pred_share"])
        used = {p for p in ins if re.search(r"\b" + re.escape(p) + r"\(", r["program"])}
        vocab[f"inputs={len(ins)} used={len(used)}"] += 1
    stage_rule = {n: [min(3, n) + i for i in range(n - min(3, n) + 1)] for n in (2, 3, 4, 5)}

    med = dict(json.load(open(hy))["task_medians"])
    med["TR"] = json.load(open(trj))["task_medians"]["TR"]
    arms = ["T", "TB", "TH", "TF", "TR"]
    oracle, losses = {}, {"none_solves": [], "only_gp2": [], "gp2_cheaper": []}
    for t in sorted(med["G"]):
        best = min(arms, key=lambda a: (med[a][t], arms.index(a)))
        g, v = med["G"][t], med[best][t]
        oracle[t] = [best, v, g]
        if v < g:
            continue
        if v >= CENSOR and g >= CENSOR:
            losses["none_solves"].append(t)
        elif v >= CENSOR:
            losses["only_gp2"].append([t, g])
        else:
            losses["gp2_cheaper"].append([t, best, v, g])
    tol = {}
    loss_tasks = losses["none_solves"] + [x[0] for x in losses["only_gp2"]] + [x[0] for x in losses["gp2_cheaper"]]
    for t in loss_tasks:
        tol[t] = {str(s): [first_verified(by.get((t, s))), first_verified(ob.get((t, s)))] for s in SEEDS}
    print(json.dumps({"vocab": dict(vocab), "stage_rule_k0_3": stage_rule, "oracle": oracle,
                      "oracle_wins": sum(v[1] < v[2] for v in oracle.values()), "losses": losses,
                      "teacher_on_losses (this, other)": tol}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:7])
