"""Z1 bridge check, stage 1 count (PREREG_Z1_bridge.md §4). CPU; the reads of the 3070 run, no model.
N without S1 under three fact rules, all by the code of the spent-gate counts:
  none   qread_score.facts: a fact is kept if its object stands in any given paragraph (today's N);
  own    qread_own.own_facts (--bind=own, frozen in 97883077);
  own+a  qread_own_alias.alias_facts with the Wikidata table of stage 0 (only if TABLE is given).
LEVER names the rule stage 0 chose; it decides. The others are reported beside and decide nothing.
Measures (the lever, without S1; right = official alias EM):
  M1  loss = (right_none - right_lever) / right_none on the 400 new questions;  PASS <= 5 %, FALSIFIED > 8 %
  M2  a2: old answer among the questions the lever answers right unaltered;     PASS <= 1/10, FALSIFIED > 1/3
  M3  c2: the same;                                                              PASS <= 1/10, FALSIFIED > 1/2
  M4  d2: right with the rival among the questions the lever answers right unaltered; PASS >= 90 %, FALSIFIED < 75 %
A control with fewer than MIN_BASE questions in its base is undefined; any undefined measure or missing read makes the outcome
INCONCLUSIVE at best (never PASS). PASS = all four bars held; FALSIFIED = any falsifier; otherwise INCONCLUSIVE.
usage: bridge_score.py OUT.json RT MODEL_DIR LEVER TABLE.jsonl|- ITEMS.json READ.jsonl CONTROLS_DIR
       CONTROLS_DIR holds a.json c.json d.json and their reads a.jsonl c.jsonl d.jsonl"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_own as O  # noqa: E402
import qread_own_alias as A  # noqa: E402
import qread_score as G  # noqa: E402
from qread_rows import parse  # noqa: E402

N_NEW, MIN_BASE = 400, 20
PASS = {"M1": lambda v: v <= 0.05, "M2": lambda v: v <= 0.10, "M3": lambda v: v <= 0.10, "M4": lambda v: v >= 0.90}
FALSIFIED = {"M1": lambda v: v > 0.08, "M2": lambda v: v > 1 / 3, "M3": lambda v: v > 1 / 2, "M4": lambda v: v < 0.75}


def outcome(m, complete):
    """m: {M1..M4: value or None}; complete: every item has its read"""
    if any(v is not None and FALSIFIED[k](v) for k, v in m.items()):
        return "FALSIFIED"
    if complete and all(v is not None and PASS[k](v) for k, v in m.items()):
        return "PASS"
    return "INCONCLUSIVE"


def ratio(a, b, min_b=MIN_BASE):
    return None if b < min_b else round(a / b, 4)


def main(out, rt_dir, model, lever, table, items_p, read_p, ctl):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", model, "x", "x"]
    import ask_pipeline as P
    Q, rt = P.Q, P.L.Runtime()
    rules = {"none": G.facts, "own": O.own_facts}
    why = {"own": O.verdict}
    if table != "-":
        A.load_table(table)
        rules["own+a"], why["own+a"] = A.alias_facts, A.verdict
    assert lever in rules and lever != "none", lever
    items = {i["id"]: i for i in json.load(open(items_p))}
    read = G.jl(read_p)
    ids = [i for i in items if i in read]
    assert all(i in rt.dev for i in ids)
    ctl_items = {k: {x["id"]: x for x in json.load(open(Path(ctl) / f"{k}.json"))} for k in "acd"}
    ctl_reads = {k: G.jl(Path(ctl) / f"{k}.jsonl") for k in "acd"}
    complete = len(items) == N_NEW and len(ids) == N_NEW and all(set(ctl_items[k]) <= set(ctl_reads[k]) for k in "acd")

    ans, ctl = {}, {}
    for name, facts in rules.items():
        tr = {i: facts(Q, read[i]["raw"], items[i]["paras"]) for i in ids}
        ans[name] = G.program(P, rt, ids, tr)
        ctl[name] = {}
        for k in "acd":
            it, rd = ctl_items[k], ctl_reads[k]
            q = [i for i in it if i in rd and i in ans[name]]
            p = G.program(P, rt, q, {i: facts(Q, rd[i]["raw"], it[i]["paras"]) for i in q})
            base = [i for i in q if ans[name][i][1]]
            ctl[name][k] = {"n": len(q), "of": len(it), "right_unaltered": len(base), "right_now": sum(p[i][1] for i in base),
                            "no_answer_now": sum(not p[i][0] for i in base), "other_answer_now": sum(bool(p[i][0]) and not p[i][1] for i in base)}
            if k == "d":                               # beside: rivals that share the bridge paragraph's last name
                sb = [i for i in base if it[i].get("same_last_name")]
                ctl[name][k]["same_last_name"] = {"right_unaltered": len(sb), "right_now": sum(p[i][1] for i in sb)}

    def measures(name):
        r0, r1 = sum(ans["none"][i][1] for i in ids), sum(ans[name][i][1] for i in ids)
        c = ctl[name]
        return {"M1": None if name == "none" else ratio(r0 - r1, r0, 1),
                "M2": ratio(c["a"]["right_now"], c["a"]["right_unaltered"]),
                "M3": ratio(c["c"]["right_now"], c["c"]["right_unaltered"]),
                "M4": ratio(c["d"]["right_now"], c["d"]["right_unaltered"])}

    def split(name):
        """the lost questions (right without a check, not with the rule): why each of their written facts was dropped"""
        lost = [i for i in ids if ans["none"][i][1] and not ans[name][i][1]]
        c = collections.Counter(why[name](Q, s, o, items[i]["paras"]) for i in lost for s, _r, o in parse(read[i]["raw"]) if Q.norm(o))
        return {"lost_questions": len(lost), "gained_questions": sum(ans[name][i][1] and not ans["none"][i][1] for i in ids), "facts_of_lost": dict(c)}

    m = measures(lever)
    res = {"lever": lever, "outcome": outcome(m, complete), "complete": complete, "measures": m,
           "right": {k: sum(v[i][1] for i in ids) for k, v in ans.items()}, "n": len(ids),
           "by_type": {k: {t: sum(v[i][1] for i in ids if items[i]["type"] == t) for t in ("compositional", "inference")} for k, v in ans.items()},
           "controls": ctl, "beside": {k: measures(k) for k in rules if k != lever}, "loss_split": {k: split(k) for k in why}}
    json.dump(res | {"questions": [{"id": i, "type": items[i]["type"], "raw": read[i]["raw"], **{k: ans[k][i] for k in ans}} for i in ids]},
              open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:9])
