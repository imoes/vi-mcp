"""Z1 step 1, post hoc and descriptive (written 02.12.2026 after the frozen outcome): audit of the coverage base set.

Coverage (PLAN_Z1_step1 §3, step 0's definition) counts a gold fact as "stated" when its object string occurs in the subject's
paragraph (stated_recall.stated). This script lists the 58 base-set facts with the sentences that contain the object, which teacher
cells contain each fact, and coverage per cell split by a manual label from coverage_labels_step1.json:
  Y = the relation is stated in the sentence; I = a light inference is needed (nationality adjective, "X's sons", the star's own
  company); N = the object string occurs, the relation is not stated.
The labels are one annotator's (the session that ran step 1), made from the matching sentences only, after the outcome was known.
usage: audit_coverage_step1.py WORKDIR LABELS [--dump OUT.json]   (WORKDIR holds dev_fresh5_400.json, the reads, pref/groups.json)"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from eval_step0 import has, load  # noqa: E402
from stated_recall import stated  # noqa: E402
from eval_step1 import para_of  # noqa: E402

CELLS = [("8-P0", "teacher8_P0.jsonl"), ("8-P1", "teacher8_P1.jsonl"), ("L-P0", "teacherL_P0.jsonl"), ("L-P1", "teacherL_P1.jsonl")]


def facts(w):
    dev = {q["_id"]: q for q in json.load(open(w / "dev_fresh5_400.json"))}
    R, B = load(w / "read_fresh5_r3r.jsonl"), load(w / "read_fresh5_base.jsonl")
    g = json.load(open(w / "pref/groups.json"))
    T = {c: load(w / f) for c, f in CELLS}
    out = []
    for i in g["wrong"] + g["right"]:
        q = dev[i]
        small = [t for rd in R[i]["reads"] for t in rd["triples"]] + [t for rd in B[i]["reads"] for t in rd["triples"]]
        for s, p, o in q["evidences"]:
            para = para_of(q, s)
            if not para or not stated(o, para) or has(small, s, p, o):
                continue
            sents = re.split(r"(?<=[.!?])\s+", para)
            hit = [x for x in sents if o.lower() in x.lower()] or [x for x in sents if o.split()[0].lower() in x.lower()]
            cov = [c for c in T if has([t for rd in T[c][i]["reads"] for t in rd["triples"]], s, p, o)]
            out.append({"k": len(out), "id": i, "s": s, "p": p, "o": o, "covered_by": cov, "sentences": hit[:2]})
    return out


def main():
    w, labels = Path(sys.argv[1]), json.load(open(sys.argv[2]))
    F = facts(w)
    lab = {(x["id"], x["s"], x["p"], x["o"]): x["label"] for x in labels}
    assert len(lab) == len(F) and all((f["id"], f["s"], f["p"], f["o"]) in lab for f in F), "labels do not match the base set"
    if "--dump" in sys.argv:
        json.dump(F, open(sys.argv[sys.argv.index("--dump") + 1], "w"), ensure_ascii=False, indent=0)
    cls = {c: {f["k"] for f in F if lab[(f["id"], f["s"], f["p"], f["o"])] == c} for c in "YIN"}
    res = {"n": len(F), "labels": {c: len(v) for c, v in cls.items()}, "cells": {}}
    for c, _ in CELLS:
        cov = {f["k"] for f in F if c in f["covered_by"]}
        yi = cls["Y"] | cls["I"]
        res["cells"][c] = {"all": [len(cov), len(F)], "Y": [len(cov & cls["Y"]), len(cls["Y"])], "Y+I": [len(cov & yi), len(yi)],
                           "Y+I_share": round(len(cov & yi) / len(yi), 4), "N": [len(cov & cls["N"]), len(cls["N"])]}
    anyc = {f["k"] for f in F if f["covered_by"]}
    res["covered_by_any"] = len(anyc); res["covered_by_all"] = sum(len(f["covered_by"]) == len(CELLS) for f in F)
    res["by_label_covered_by_any"] = {c: [len(v & anyc), len(v)] for c, v in cls.items()}
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
