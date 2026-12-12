"""Z1 predicate-directed recovery, POST HOC (after the frozen count, decides nothing): why OWN+A drops D's gold facts, D's losses
and gains by class, and what the arms' "gold fact" counts contain. CPU; reads exist.
  - per arm: facts read, gold facts read, gold facts that are the asked atom (relation r_k, subject joining s_k), gold facts that
    N's kept facts already held (miss_count.has against N's kept facts)
  - D's facts by qread_own_alias.verdict class (kept / no title binds / two titles bind / object not in its own paragraph), split
    gold / not gold, and by the binding of the paragraph read (plan.json "binding")
  - D's gains and losses: before (S1) and after answers, D's fact gold or not, its verdict
usage: pdr_post.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF PDR_DIR OUT.json"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main(rt_dir, model, table, items_p, r1, gate_ref, pdr_dir, out_p):
    import miss_count as M
    import miss_gate as MG
    import qread_own_alias as A
    import qread_score as G
    from qread_rows import parse
    P, rt = MG.runtime(rt_dir, model)
    Q, L = P.Q, P.L
    A.load_table(table)
    items = {x["id"]: x for x in json.load(open(items_p))}
    R = G.jl(r1)
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    D = Path(pdr_dir)
    plan = {r["qid"]: r for r in json.load(open(D / "plan.json"))}
    E = sorted(plan)
    kept = {i: A.alias_facts(Q, R[i]["raw"], items[i]["paras"]) for i in E}
    ev = {i: rt.dev[i]["evidences"] for i in E}
    gold = lambda f, i: any(M.has(rt, L, Q, [(f[0], f[0], f[1], f[2])], *e) == "read" for e in ev[i])  # noqa: E731
    in_n = lambda e, i: M.has(rt, L, Q, [(s, s, r, o) for s, r, o in kept[i]], *e) == "read"  # noqa: E731
    rep = {}
    for arm in ("D", "N2", "X"):
        out = G.jl(D / f"reads_{arm}.jsonl")
        c = collections.Counter()
        for i in E:
            fs = parse(out[i]["raw"])
            c["facts"] += len(fs)
            g = [f for f in fs if gold(f, i)]
            c["questions_with_gold_fact"] += bool(g)
            atom = [f for f in g if f[1] == plan[i]["relation"] and L.joins(f[0], plan[i]["subject"])]
            c["questions_with_gold_atom"] += bool(atom)
            hit_ev = [e for e in ev[i] if any(M.has(rt, L, Q, [(f[0], f[0], f[1], f[2])], *e) == "read" for f in g)]
            c["questions_whose_gold_facts_N_already_kept_all"] += bool(hit_ev) and all(in_n(e, i) for e in hit_ev)
            c["questions_with_a_gold_fact_N_had_not_kept"] += any(not in_n(e, i) for e in hit_ev)
        rep[arm] = dict(c)
    out = G.jl(D / "reads_D.jsonl")
    by = collections.Counter()
    for i in E:
        for f in parse(out[i]["raw"]):
            v = A.verdict(Q, f[0], f[2], items[i]["paras"]) if Q.norm(f[2]) else "empty object"
            by[(("gold" if gold(f, i) else "not gold"), v, plan[i]["binding"], f"hop {plan[i]['hop']}")] += 1
    rep["D_facts_by_class"] = [{"gold": k[0], "verdict": k[1], "binding": k[2], "hop": k[3], "n": n} for k, n in sorted(by.items())]
    S = json.load(open(Path(out_p).parent / "OUT.json"))
    fin = {}
    n = G.program(P, rt, sorted(items), {i: A.alias_facts(Q, R[i]["raw"], items[i]["paras"]) + ([] if i not in plan else [
        f for f in A.alias_facts(Q, out[i]["raw"], items[i]["paras"]) if list(f) not in [list(k) for k in kept[i]]]) for i in sorted(items)})
    for i in sorted(items):
        fin[i] = MG.final_answer(n[i], s1[i])
    rows = []
    for kind in ("gain_ids", "loss_ids"):
        for i in S["D"][kind]:
            fs = parse(out[i]["raw"])
            rows.append({"kind": kind[:4], "id": i, "question": items[i]["question"], "before_S1": s1[i][0], "after": fin[i][0],
                         "gold_answer": rt.dev[i]["answer"], "asked": [plan[i]["relation"], plan[i]["subject"], plan[i]["hop"]],
                         "D_fact": fs, "D_fact_gold": [gold(f, i) for f in fs],
                         "verdict": [A.verdict(Q, f[0], f[2], items[i]["paras"]) for f in fs if Q.norm(f[2])],
                         "evidences": ev[i]})
    rep["D_gains_losses"] = rows
    json.dump(rep, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({k: v for k, v in rep.items() if k in ("D", "N2", "X")}, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 9:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
