"""Z1 step 1 analysis (PLAN_Z1_step1.md). Merges by reader_merge.py pref (unchanged), answers by the frozen official_score.py
(`--title-anchor --tiebreak shortest`), coverage by step 0's definition (stated_recall.stated, eval_step0.has).
  pref   DEV R3R BASE SCORER G8 PY OUT
         PREF = pref(R3r, base) on all fresh5 questions, scored -> OUT/per_PREF.jsonl, OUT/pref400.json; then the teacher subset S:
         every PREF-wrong question plus 100 PREF-right ones drawn with random.Random("q1-step1-S-2026-12-01") from the sorted ids
         -> OUT/groups.json {wrong, right} and OUT/ids_S.json (wrong ids, then right ids, each sorted).
  cell   DEV TEACHER R3R BASE OUT_PREF SCORER G8 PY OUT LABEL
         one teacher cell: coverage of the stated gold facts that neither greedy 0.6B reader has; merges T-FIRST =
         pref(pref(teacher, R3r), base) and T-FIRST-F (the same after the value-in-text filter: a teacher triple is kept only if its
         object is stated in the read paragraph); T-ALONE (descriptive); per merge gain on S-wrong, harm on S-right, estimated EM on
         all questions = (PREF right + gain scaled to all PREF-wrong - harm rate x PREF right) / n; the teacher's triples in three
         classes (in gold / stated, not in gold / not stated); the cell gate of PLAN §4 -> OUT/cell_LABEL.json
  decide CELL_JSON... -> the outcome of PLAN §4 (8B cells are labelled 8-P0 / 8-P1, large-model cells L-P0 / L-P1).
OUT directories must be ABSOLUTE (the scorer runs with cwd = the scorer dir)."""
import json
import os
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from eval_step0 import has, load  # noqa: E402
from stated_recall import norm, stated  # noqa: E402

MERGE = str(HERE.parent / "reader_merge.py")
COV_MIN, EM_MIN, HARM_MAX, READ_MIN = 0.5, 0.80, 3.0, 0.8


def write(src, ids, path):
    with open(path, "w") as f:
        for i in ids:
            f.write(json.dumps(src[i], ensure_ascii=False) + "\n")


def pref(py, a, b, out):
    subprocess.run([py, "-I", MERGE, "pref", a, b, out], check=True, stdout=subprocess.DEVNULL)


def score(reads, per, scorer, g8, py, out):
    cmd = [py, "official_score.py", "../q1data/dev.json", reads, "kin_selected.jsonl", "../q1data/denote2.jsonl", "kin_inference_g2.json",
           "../q1data/train_sample_q1.json", "../ids/dev.json", "../ids/id_aliases.json", "--title-anchor", "--tiebreak", "shortest",
           "--per", per]
    with open(out, "w") as so:
        subprocess.run(cmd, cwd=scorer, check=True, stdout=so, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, PYTHONPATH=g8, OMP_NUM_THREADS="1"))
    return load(per)


def para_of(dev_q, title):
    ctx = {t: " ".join(x) for t, x in dev_q["context"]}
    return ctx.get(title) or next((v for t, v in ctx.items() if norm(t) == norm(title)), "")


def cmd_pref(dev_p, r3r_p, base_p, scorer, g8, py, out):
    os.makedirs(out, exist_ok=True)
    j = lambda n: os.path.join(out, n)                                   # noqa: E731
    R, B = load(r3r_p), load(base_p)
    ids = sorted(R)
    assert set(ids) == set(B), "R3r and base reads must cover the same questions"
    write(R, ids, j("r3r.jsonl")); write(B, ids, j("base.jsonl"))
    pref(py, j("r3r.jsonl"), j("base.jsonl"), j("reads_PREF.jsonl"))
    P = score(j("reads_PREF.jsonl"), j("per_PREF.jsonl"), scorer, g8, py, j("score_PREF.json"))
    wrong = sorted(i for i in ids if P[i]["em_alias"] != 1)
    right_all = sorted(i for i in ids if P[i]["em_alias"] == 1)
    right = sorted(random.Random("q1-step1-S-2026-12-01").sample(right_all, min(100, len(right_all))))
    json.dump({"wrong": wrong, "right": right}, open(j("groups.json"), "w"))
    json.dump(wrong + right, open(j("ids_S.json"), "w"))
    res = {"n": len(ids), "right": len(right_all), "wrong": len(wrong), "em": round(len(right_all) / len(ids), 4), "S": len(wrong) + len(right)}
    json.dump(res, open(j("pref400.json"), "w"), indent=1)
    print(json.dumps(res))


def cmd_cell(dev_p, t_p, r3r_p, base_p, out_pref, scorer, g8, py, out, label):
    os.makedirs(out, exist_ok=True)
    j = lambda n: os.path.join(out, f"{label}_{n}")                     # noqa: E731
    dev = {q["_id"]: q for q in json.load(open(dev_p))}
    T, R, B = load(t_p), load(r3r_p), load(base_p)
    P = load(os.path.join(out_pref, "per_PREF.jsonl"))
    groups = json.load(open(os.path.join(out_pref, "groups.json")))
    p400 = json.load(open(os.path.join(out_pref, "pref400.json")))
    S = groups["wrong"] + groups["right"]
    ids = [i for i in S if i in T]
    # value-in-text filter
    TF = {}
    for i in ids:
        q = dict(T[i]); q["reads"] = []
        for rd in T[i]["reads"]:
            para = para_of(dev[i], rd["title"])
            q["reads"].append(dict(rd, triples=[t for t in rd["triples"] if stated(t[2], para)]))
        TF[i] = q
    write(T, ids, j("t.jsonl")); write(TF, ids, j("tf.jsonl")); write(R, ids, j("r3r.jsonl")); write(B, ids, j("base.jsonl"))
    pref(py, j("t.jsonl"), j("r3r.jsonl"), j("tr.jsonl")); pref(py, j("tr.jsonl"), j("base.jsonl"), j("reads_TFIRST.jsonl"))
    pref(py, j("tf.jsonl"), j("r3r.jsonl"), j("tfr.jsonl")); pref(py, j("tfr.jsonl"), j("base.jsonl"), j("reads_TFIRSTF.jsonl"))
    per = {"TFIRST": score(j("reads_TFIRST.jsonl"), j("per_TFIRST.jsonl"), scorer, g8, py, j("score_TFIRST.json")),
           "TFIRSTF": score(j("reads_TFIRSTF.jsonl"), j("per_TFIRSTF.jsonl"), scorer, g8, py, j("score_TFIRSTF.json")),
           "TALONE": score(j("t.jsonl"), j("per_TALONE.jsonl"), scorer, g8, py, j("score_TALONE.json"))}
    cov_n = cov_hit = 0
    classes = {"in_gold": 0, "stated_not_in_gold": 0, "not_stated": 0}
    secs, skipped, loops, nreads = 0.0, 0, 0, 0
    for i in ids:
        q = dev[i]
        small = [t for rd in R[i]["reads"] for t in rd["triples"]] + [t for rd in B[i]["reads"] for t in rd["triples"]]
        teach = [t for rd in T[i]["reads"] for t in rd["triples"]]
        for s, p, o in q["evidences"]:
            para = para_of(q, s)
            if not para or not stated(o, para) or has(small, s, p, o):
                continue
            cov_n += 1; cov_hit += has(teach, s, p, o)
        for rd in T[i]["reads"]:
            nreads += 1; secs += rd["stats"].get("seconds", 0.0)
            skipped += "skipped_prompt_size" in rd["stats"]; loops += bool(rd["stats"].get("stopped_repetition"))
            para = para_of(q, rd["title"])
            for s, p, o in rd["triples"]:
                if has(q["evidences"], s, p, o):
                    classes["in_gold"] += 1
                elif stated(o, para):
                    classes["stated_not_in_gold"] += 1
                else:
                    classes["not_stated"] += 1
    wrong_done = [i for i in ids if i in set(groups["wrong"])]
    right_done = [i for i in ids if i in set(groups["right"])]
    arms = {}
    for arm, pa in per.items():
        gain = sum(pa[i]["em_alias"] == 1 for i in wrong_done)
        kept = sum(pa[i]["em_alias"] == 1 for i in right_done)
        harm_rate = (len(right_done) - kept) / len(right_done) if right_done else 0.0
        gain_scaled = gain / len(wrong_done) * len(groups["wrong"]) if wrong_done else 0.0
        est = (p400["right"] + gain_scaled - harm_rate * p400["right"]) / p400["n"]
        arms[arm] = {"wrong_done": len(wrong_done), "gain": gain, "right_done": len(right_done), "kept": kept,
                     "harm_per_100_right": round(100 * harm_rate, 2), "estimated_em": round(est, 4)}
    share = round(cov_hit / cov_n, 4) if cov_n else None
    read_share = len(ids) / len(S) if S else 0.0
    best = max(("TFIRSTF", "TFIRST"), key=lambda a: arms[a]["estimated_em"])     # tie -> TFIRSTF (listed first)
    if read_share < READ_MIN:
        gate = "UNDETERMINED"
    elif share is not None and share >= COV_MIN and arms[best]["estimated_em"] >= EM_MIN and arms[best]["harm_per_100_right"] <= HARM_MAX:
        gate = "PASS"
    else:
        gate = "FAIL"
    res = {"label": label, "S": len(S), "read": len(ids), "read_share": round(read_share, 4), "pref400": p400,
           "coverage_unread_facts": {"n": cov_n, "in_teacher": cov_hit, "share": share}, "arms": arms, "best_merge": best,
           "gate": gate, "teacher_triples": classes,
           "reads": {"n": nreads, "seconds": round(secs, 1), "skipped_prompt_size": skipped, "stopped_repetition": loops}}
    json.dump(res, open(j("result.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def cmd_decide(*paths):
    cells = {c["label"]: c for c in (json.load(open(p)) for p in paths)}
    passes = [k for k, c in cells.items() if c["gate"] == "PASS"]
    und = [k for k, c in cells.items() if c["gate"] == "UNDETERMINED"]
    det = {k: c for k, c in cells.items() if c["gate"] != "UNDETERMINED"}
    if any(k.startswith("8-") for k in passes):
        out = "GO, BabyLM-valid: propose distilling " + ", ".join(k for k in passes if k.startswith("8-")) + " into R3r (user's go)"
    elif passes:
        out = "DIAGNOSTIC ONLY: only large-model cells pass (" + ", ".join(passes) + "); the user decides"
    elif any((c["coverage_unread_facts"]["share"] or 0) >= COV_MIN for c in det.values()):
        out = "NO-GO: teacher reads, pipeline does not convert"
    else:
        out = "NO-GO: reading gap not closed by size or prompt"
    if und and not any(k.startswith("8-") for k in passes):
        out = f"PROVISIONAL ({', '.join(und)} UNDETERMINED): {out}"
    res = {"outcome": out, "cells": {k: {"gate": c["gate"], "coverage": c["coverage_unread_facts"]["share"],
                                         "best": c["best_merge"], "estimated_em": c["arms"][c["best_merge"]]["estimated_em"],
                                         "harm": c["arms"][c["best_merge"]]["harm_per_100_right"]} for k, c in cells.items()}}
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "pref":
        cmd_pref(*sys.argv[2:9])
    elif cmd == "cell":
        cmd_cell(*sys.argv[2:12])
    elif cmd == "decide":
        cmd_decide(*sys.argv[2:])
    else:
        print(__doc__); sys.exit(2)
