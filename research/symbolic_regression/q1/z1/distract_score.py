"""Z1 distractor training, the count (DRAFT_PREREG_Z1_distract.md §4). CPU; the reads of both arms, no model.
Arms A0 (existing adapter) and A1 (retrained with distractor rows) read the same items. Answers: today's program on the arm's facts,
N without S1. Primary fact rule: none (qread_score.facts: object in any given paragraph), so the reader is measured, not a check.
  D1  d3: right with a rival hop-2 paragraph among right unaltered     PASS A1 >= 85 % and A1 - A0 >= +15 pts; FALSIFIED A1 - A0 < +5 pts
  D2  the 1,000 gate questions: right                                   PASS A1 >= A0 - 20;  FALSIFIED A1 < A0 - 40
  D3  a3: old answer among right unaltered                              PASS A1 <= A0;       FALSIFIED A1 > A0 + 15 pts
  D4  c3: old answer among right unaltered                              PASS A1 <= A0;       FALSIFIED A1 > A0 + 15 pts
PASS = all four held; FALSIFIED = any falsifier; otherwise INCONCLUSIVE (a measure between its bars, e.g. D2 at A0 - 21 to A0 - 40,
gives no PASS and no FALSIFIED). A base under MIN_BASE, or a missing read, never gives PASS; a falsifier counts even then.
Beside (deciding nothing): the same with the code check OWN+A (TABLE); N with S1 (S1's answers per question from GATE_REF, the
recounted gate file); e3 (rival hop-1 paragraph); wrong answers with a rival; A0's re-read against its earlier gate read (OLD_A0).
usage: distract_score.py OUT.json RT MODEL_DIR TABLE.jsonl ITEMS_GATE.json CONTROLS_DIR READS_A0_DIR READS_A1_DIR GATE_REF.json OLD_A0_GATE.jsonl
       READS_*_DIR hold gate.jsonl a.jsonl c.jsonl d.jsonl e.jsonl"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_own_alias as A  # noqa: E402
import qread_score as G  # noqa: E402

N_GATE, MIN_BASE = 1000, 20


def rate(a, b):
    return None if b < MIN_BASE else a / b


def outcome(m, complete):
    """m: per measure (A0 value, A1 value); D1/D3/D4 rates or None, D2 counts"""
    (d1a, d1b), (d2a, d2b), (d3a, d3b), (d4a, d4b) = m["D1"], m["D2"], m["D3"], m["D4"]
    fals = [d1a is not None and d1b is not None and d1b - d1a < 0.05, d2b < d2a - 40,
            d3a is not None and d3b is not None and d3b > d3a + 0.15, d4a is not None and d4b is not None and d4b > d4a + 0.15]
    held = [d1a is not None and d1b is not None and d1b >= 0.85 and d1b - d1a >= 0.15, d2b >= d2a - 20,
            d3a is not None and d3b is not None and d3b <= d3a, d4a is not None and d4b is not None and d4b <= d4a]
    if any(fals):
        return "FALSIFIED", held, fals
    return ("PASS" if complete and all(held) else "INCONCLUSIVE"), held, fals


def main(out, rt_dir, model, table, items_p, ctl, r0, r1, gate_ref, old_a0):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", model, "x", "x"]
    import ask_pipeline as P
    Q, rt = P.Q, P.L.Runtime()
    A.load_table(table)
    rules = {"none": G.facts, "own+a": A.alias_facts}
    items = {i["id"]: i for i in json.load(open(items_p))}
    cit = {k: {x["id"]: x for x in json.load(open(Path(ctl) / f"{k}.json"))} for k in "acde"}
    reads = {arm: {k: G.jl(Path(d) / f"{k}.jsonl") for k in ("gate", *"acde")} for arm, d in (("A0", r0), ("A1", r1))}
    ids = [i for i in items if all(i in reads[a]["gate"] for a in reads)]
    complete = len(items) == N_GATE == len(ids) and all(set(cit[k]) <= set(reads[a][k]) for a in reads for k in "acde")
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}

    res = {}
    for rule, facts in rules.items():
        res[rule] = {}
        for arm in ("A0", "A1"):
            R = reads[arm]
            ans = G.program(P, rt, ids, {i: facts(Q, R["gate"][i]["raw"], items[i]["paras"]) for i in ids})
            line = {"right": sum(ans[i][1] for i in ids), "wrong": sum(bool(ans[i][0]) and not ans[i][1] for i in ids),
                    "right_with_S1": sum((ans[i] if ans[i][0] else s1[i])[1] for i in ids if i in s1), "n_with_S1": sum(i in s1 for i in ids),
                    "by_type": {t: sum(ans[i][1] for i in ids if items[i]["type"] == t) for t in ("compositional", "inference")}}
            for k in "acde":
                q = [i for i in cit[k] if i in R[k] and i in ans]
                p = G.program(P, rt, q, {i: facts(Q, R[k][i]["raw"], cit[k][i]["paras"]) for i in q})
                base = [i for i in q if ans[i][1]]
                line[k] = {"n": len(q), "of": len(cit[k]), "right_unaltered": len(base), "right_now": sum(p[i][1] for i in base),
                           "no_answer_now": sum(not p[i][0] for i in base), "other_answer_now": sum(bool(p[i][0]) and not p[i][1] for i in base),
                           "wrong_in_all": sum(bool(p[i][0]) and not p[i][1] for i in q)}
            res[rule][arm] = line

    def m(rule):
        L = res[rule]
        return {"D1": tuple(rate(L[a]["d"]["right_now"], L[a]["d"]["right_unaltered"]) for a in ("A0", "A1")),
                "D2": tuple(L[a]["right"] for a in ("A0", "A1")),
                "D3": tuple(rate(L[a]["a"]["right_now"], L[a]["a"]["right_unaltered"]) for a in ("A0", "A1")),
                "D4": tuple(rate(L[a]["c"]["right_now"], L[a]["c"]["right_unaltered"]) for a in ("A0", "A1"))}
    meas = m("none")
    verdict, held, fals = outcome(meas, complete)
    old = G.jl(old_a0)
    same = sum(old.get(i, {}).get("raw") == reads["A0"]["gate"][i]["raw"] for i in ids)
    rep = {"outcome": verdict, "complete": complete, "measures_A0_A1": meas, "held": dict(zip(("D1", "D2", "D3", "D4"), held)),
           "falsifier": dict(zip(("D1", "D2", "D3", "D4"), fals)), "lines": res, "beside_with_OWN+A": m("own+a"),
           "e3_rival_hop1": {r: tuple(rate(res[r][a]["e"]["right_now"], res[r][a]["e"]["right_unaltered"]) for a in ("A0", "A1")) for r in rules},
           "A0_reread_identical_to_old_gate_read": f"{same}/{len(ids)}"}
    json.dump(rep, open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:11])
