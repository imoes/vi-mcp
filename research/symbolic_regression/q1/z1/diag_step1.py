"""Z1 proposal 3 (PLAN_Z1_diag.md): no-GPU conversion diagnosis on the existing step-1 reads.

  gold  W PY      score the gold evidence triples of the 213 S questions as one read per question (the gold-fact ceiling) with the
                  frozen scorer call of eval_step1.score -> W/diag/gold_reads.jsonl, per_GOLD.jsonl, score_GOLD.json
  diag  W KEY LA LB OUT.json
                  for PREF and each cell's best merge (8-P0 TFIRST, 8-P1 TFIRSTF, L-P0 TFIRST, L-P1 TFIRSTF), classify every S question
                  (classes in PLAN_Z1_diag.md §2), using z1_diag.classify for the fact classes and the blind-annotation labels
                  (blind_key.json + both label files) to split "missed" questions (plan §2).
W = the step-1 work dir (dev_fresh5_400.json, pref/, cells/, rt/kin). Read only except W/diag/."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from eval_step0 import has, load  # noqa: E402
from eval_step1 import score  # noqa: E402
from z1_diag import classify  # noqa: E402

ARMS = [("PREF", "pref/reads_PREF.jsonl", "pref/per_PREF.jsonl"),
        ("8-P0 TFIRST", "cells/8-P0_reads_TFIRST.jsonl", "cells/8-P0_per_TFIRST.jsonl"),
        ("8-P1 TFIRSTF", "cells/8-P1_reads_TFIRSTF.jsonl", "cells/8-P1_per_TFIRSTF.jsonl"),
        ("L-P0 TFIRST", "cells/L-P0_reads_TFIRST.jsonl", "cells/L-P0_per_TFIRST.jsonl"),
        ("L-P1 TFIRSTF", "cells/L-P1_reads_TFIRSTF.jsonl", "cells/L-P1_per_TFIRSTF.jsonl")]
ORDER = ["right", "gold_wrong", "not_stated", "missed_N", "missed_split", "lost_in_merge", "missed_unlabelled", "missed_YI",
         "conflict", "read_ok"]


def s_ids(w):
    g = json.load(open(w / "pref/groups.json"))
    return g["wrong"], g["right"]


def cmd_gold(w, py):
    w = Path(w); d = w / "diag"; d.mkdir(exist_ok=True)
    dev = {q["_id"]: q for q in json.load(open(w / "dev_fresh5_400.json"))}
    per = load(w / "pref/per_PREF.jsonl")
    wrong, right = s_ids(w)
    with open(d / "gold_reads.jsonl", "w") as f:
        for i in wrong + right:
            f.write(json.dumps({"id": i, "type": per[i]["type"], "reads": [{"title": "gold", "raw": "",
                                "triples": [list(t) for t in dev[i]["evidences"]], "stats": {}}]}) + "\n")
    score(str(d / "gold_reads.jsonl"), str(d / "per_GOLD.jsonl"), str(w / "rt/kin"), str(w / "rt/kin"), py, str(d / "score_GOLD.json"))
    pg = load(d / "per_GOLD.jsonl")
    print(json.dumps({"S": len(pg), "gold_right": {g: sum(pg[i]["em_alias"] == 1 for i in ids) for g, ids in (("wrong", wrong), ("right", right))}}))


def fact_label(key, la, lb):
    m = {}
    for it, v in key.items():
        if v["set"] != "step1":
            continue
        a, b = la[it] in "YI", lb[it] in "YI"
        m[(v["id"], v["s"], v["p"], v["o"])] = "YI" if a and b else "N" if not a and not b else "split"
    return m


def question_class(q, trip, per_ok, gold_ok, lab, small):
    """plan §2: right / gold_wrong / z1_diag class; a "missed" question is split by its missed facts, most excusable first:
    missed_N (both annotators: not stated) > missed_split (annotators disagree) > lost_in_merge (a 0.6B reader had the fact, the
    merged reads do not) > missed_YI (both: stated or inferable, and no reader has it — a reading loss)"""
    if per_ok:
        return "right", []
    if not gold_ok:
        return "gold_wrong", []
    c, kinds = classify(q, trip)
    if c != "missed":
        return c, kinds
    labs = set()
    for (k, _), (s, p, o) in zip(kinds, q["evidences"]):
        if k != "missed":
            continue
        lb = lab.get((q["_id"], s, p, o))
        labs.add({"N": "missed_N", "split": "missed_split", "YI": "missed_YI"}[lb] if lb else
                 "lost_in_merge" if has(small, s, p, o) else "missed_unlabelled")
    for name in ("missed_N", "missed_split", "lost_in_merge", "missed_unlabelled", "missed_YI"):
        if name in labs:
            return name, kinds


def cmd_diag(w, key_p, la_p, lb_p, out_p):
    w = Path(w)
    dev = {q["_id"]: q for q in json.load(open(w / "dev_fresh5_400.json"))}
    pg = load(w / "diag/per_GOLD.jsonl")
    key = json.load(open(key_p))
    la = {x["item"]: x["label"] for x in json.load(open(la_p))}
    lb = {x["item"]: x["label"] for x in json.load(open(lb_p))}
    lab = fact_label(key, la, lb)
    R, B = load(w / "read_fresh5_r3r.jsonl"), load(w / "read_fresh5_base.jsonl")
    wrong, right = s_ids(w)
    res = {"gold_ceiling": {"wrong_group": sum(pg[i]["em_alias"] == 1 for i in wrong), "right_group": sum(pg[i]["em_alias"] == 1 for i in right),
                            "n": [len(wrong), len(right)]}, "arms": {}, "questions": {}}
    for arm, rp, pp in ARMS:
        reads, per = load(w / rp), load(w / pp)
        cnt = {"wrong_group": collections.Counter(), "right_group": collections.Counter()}
        for grp, ids in (("wrong_group", wrong), ("right_group", right)):
            for i in ids:
                trip = [(s, p, o) for rd in reads[i]["reads"] for s, p, o in rd["triples"]]
                small = [t for rd in R[i]["reads"] for t in rd["triples"]] + [t for rd in B[i]["reads"] for t in rd["triples"]]
                c, kinds = question_class(dev[i], trip, per[i]["em_alias"] == 1, pg[i]["em_alias"] == 1, lab, small)
                cnt[grp][c] += 1
                res["questions"].setdefault(i, {"group": grp, "type": per[i]["type"]})[arm] = c
        res["arms"][arm] = {g: {k: cnt[g][k] for k in ORDER} for g in cnt}
    json.dump(res, open(out_p, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: res[k] for k in ("gold_ceiling", "arms")}, indent=1))


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "gold":
        cmd_gold(*sys.argv[2:4])
    elif c == "diag":
        cmd_diag(*sys.argv[2:7])
    else:
        print(__doc__); sys.exit(2)
