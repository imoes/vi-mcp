"""Z1 lever 4 (user decision 07.12.2026, "Alle vier"): the material for the hand read of the read_ok questions of RESULT_Z1_diag.md.
Read only; development on the spent set fresh5. For every question an arm classes read_ok (diag/diag_step1.json) it prints:
question, gold, the arm's prediction and the gold-fact prediction; the gold evidence; every read triple of the gold relations; the values
of the last gold relation in each reader's own reads (R3r, base, the 8B and the large teacher, P0); and a trace of the frozen answer
program on the arm's reads: the goal, the name clusters q1_oracle.link forms (only clusters of 2 or more names) and, for comparisons, the
country facts with their denote-lexicon entries. The verdict per question is the hand read (HANDREAD_Z1_readok.md), not this script.

usage: python -I handread_readok.py W RT [ARM]
  W  the step-1 work dir (dev_fresh5_400.json, diag/, cells/, read_fresh5_*.jsonl, teacher*_P0.jsonl)
  RT the frozen scorer runtime dir (q1_oracle.py, official_score.py, goal_templates.py; ../q1data, kin files); run with its Python
  ARM default "L-P0 TFIRST" (reads cells/L-P0_reads_TFIRST.jsonl)"""
import collections
import json
import os
import sys

W, RT = sys.argv[1], sys.argv[2]
ARM = sys.argv[3] if len(sys.argv) > 3 else "L-P0 TFIRST"
READS = {"L-P0 TFIRST": "cells/L-P0_reads_TFIRST.jsonl", "8-P0 TFIRST": "cells/8-P0_reads_TFIRST.jsonl",
         "8-P1 TFIRSTF": "cells/8-P1_reads_TFIRSTF.jsonl", "L-P1 TFIRSTF": "cells/L-P1_reads_TFIRSTF.jsonl", "PREF": "pref/reads_PREF.jsonl"}
PER = READS[ARM].replace("_reads_", "_per_").replace("reads_PREF", "per_PREF")
sys.path.insert(0, RT)
sys.argv = [sys.argv[0]]          # official_score reads its flags from sys.argv at import
os.chdir(RT)
import goal_templates as GT  # noqa: E402
import official_score as S  # noqa: E402
import q1_oracle as Q  # noqa: E402


def jl(p):
    return {json.loads(line)["id"]: json.loads(line) for line in open(os.path.join(W, p))}


def main():
    d = json.load(open(os.path.join(W, "diag/diag_step1.json")))
    dev = {q["_id"]: q for q in json.load(open(os.path.join(W, "dev_fresh5_400.json")))}
    reads, per, gold = jl(READS[ARM]), jl(PER), jl("diag/per_GOLD.jsonl")
    own = {"r3r": jl("read_fresh5_r3r.jsonl"), "base": jl("read_fresh5_base.jsonl"), "teacher 8B P0": jl("teacher8_P0.jsonl"),
           "teacher L P0": jl("teacherL_P0.jsonl")}
    kin = Q.load_kin("kin_selected.jsonl"); den = Q.load_denote("../q1data/denote2.jsonl", "typed"); Q.load_gender("kin_inference_g2.json")
    matcher = GT.build(json.load(open("../q1data/train_sample_q1.json")))
    ids = sorted((i for i, v in d["questions"].items() if v.get(ARM) == "read_ok"), key=lambda i: (d["questions"][i]["group"] != "wrong_group", i))
    print(f"{ARM}: {len(ids)} read_ok questions")
    for n, i in enumerate(ids, 1):
        q, r = dev[i], reads[i]
        rels = {p for _s, p, _o in q["evidences"]}
        print(f"\n=== {n} {i} [{q['type']}] {d['questions'][i]['group']}; classes per arm:",
              {k: v for k, v in d["questions"][i].items() if k not in ("group", "type")})
        print(" Q:", q["question"]); print(" gold:", q["answer"], "| pred:", repr(per[i]["pred"]), "| gold-fact pred:", repr(gold[i]["pred"]))
        print(" evidence:", q["evidences"])
        for rd in r["reads"]:
            for s, p, o in rd["triples"]:
                if p in rels:
                    print("   read:", rd["title"], "|", s, "|", p, "|", o)
        last = q["evidences"][-1][1]
        for k, R in own.items():
            print(f"   {k} values of '{last}':", sorted({t[2] for rd in R.get(i, {"reads": []})["reads"] for t in rd["triples"] if t[1] == last}))
        fev = S.anchor(r["reads"])
        mg = matcher(q["question"])
        goal = GT.skeleton(mg[0], GT.resolve(mg[1], fev)) if mg else None
        names = [e[0] for e in fev + (goal or [])] + [e[2] for e in fev + (goal or []) if e[1] in Q.ENTITY_RELS] + list(Q.GENDER.get(q["question"], {}))
        cl = collections.defaultdict(set)
        for nm, e in Q.link(names)[0].items():
            cl[e].add(nm)
        print(" trace goal:", mg[0] if mg else None, goal)
        print(" trace clusters:", [sorted(v) for v in cl.values() if len(v) > 1])
        res, wr = collections.defaultdict(collections.Counter), collections.defaultdict(list)
        print(" trace answer:", Q.answer(q, fev, goal, kin, den, "typed", res, wr) if goal else None)
        if q["type"] in ("comparison", "bridge_comparison"):
            cf = [t for t in fev if t[1] in ("country of citizenship", "country of origin")]
            print(" trace country facts:", cf)
            print(" trace denote:", {v: den.get(v) for v in sorted({t[2] for t in cf})})


if __name__ == "__main__":
    main()
