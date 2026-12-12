"""Z1 lever B, post hoc (after the frozen count, PLAN_Z1_reask.md §6.4): a readable sheet of the questions lever B changed, for
reading by hand. Uses reask_score.py's own functions and runtime unchanged; adds nothing to the decision.
Per arm (B1, B0) and per gained or lost question: the question, gold, the answer before and after, and every replaced fact
(s2, r2: o2 -> new value) with the other arm's value for the same fact and a snippet of T around the new value.
usage: reask_losses.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF REASK_DIR OUT.txt"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import miss_gate as MG  # noqa: E402
import reask_score as RS  # noqa: E402


def snippet(text, v, width=110):
    i = text.lower().find(v.lower())
    if i < 0:
        return "(value not found letter for letter)"
    return "…" + text[max(0, i - width):i + len(v) + width].replace("\n", " ") + "…"


def main(rt_dir, model, table, items_p, r1, gate_ref, reask_dir, out_p):
    import qread_own_alias as A
    import qread_score as G
    from qread_rows import lines, parse
    P, rt = MG.runtime(rt_dir, model)
    A.load_table(table)
    items = {i["id"]: i for i in json.load(open(items_p))}
    ids = sorted(items)
    ref = {q["id"]: q for q in json.load(open(gate_ref))["questions"]}
    s1 = {i: tuple(ref[i]["S1"]) for i in ids}
    R = G.jl(r1)
    D = Path(reask_dir)
    plan = json.load(open(D / "plan.json"))

    def run(raws):
        n = G.program(P, rt, ids, {i: A.alias_facts(P.Q, raws[i], items[i]["paras"]) for i in ids})
        return {i: MG.final_answer(n[i], s1[i]) for i in ids}

    base = run({i: R[i]["raw"] for i in ids})
    assert sum(r for _p, r in base.values()) == RS.BASE
    val, fin = {}, {}
    for arm in ("B1", "B0"):
        out = G.jl(D / f"reads_{arm}.jsonl")
        changes = {}
        for row in plan:
            para = dict(items[row["qid"]]["paras"])[row["title"]]
            v, w = RS.decide(P.Q, A, row, out[row["id"]]["raw"], [[row["title"], para]], parse)
            val[arm, row["id"]] = (v, w, out[row["id"]]["raw"])
            if v is not None:
                changes.setdefault(row["qid"], {})[row["k"]] = v
        fin[arm] = (run({i: RS.apply(R[i]["raw"], changes[i], parse, lines) if i in changes else R[i]["raw"] for i in ids}), changes)
    by_q = {}
    for row in plan:
        by_q.setdefault(row["qid"], []).append(row)
    with open(out_p, "w") as f:
        for arm, other in (("B1", "B0"), ("B0", "B1")):
            after, changes = fin[arm]
            for kind, test in (("LOST", lambda i: base[i][1] and not after[i][1]), ("GAINED", lambda i: after[i][1] and not base[i][1])):
                sel = [i for i in ids if test(i)]
                f.write(f"\n===== {arm} {kind}: {len(sel)} =====\n")
                for i in sel:
                    f.write(f"\n[{arm} {kind}] {i} ({items[i]['type']})\n  Q: {items[i]['question']}\n  gold: {ref[i]['gold']}\n"
                            f"  before: {base[i][0]!r}   after: {after[i][0]!r}\n")
                    for row in by_q.get(i, []):
                        v, w, _raw = val[arm, row["id"]]
                        vo, wo, _ = val[other, row["id"]]
                        if v is None and vo is None:
                            continue
                        para = dict(items[i]["paras"])[row["title"]]
                        f.write(f"  fact {row['k']}: {row['r2']}({row['s2']!r}) {row['o2']!r} -> {arm}: {v!r} [{w}] | {other}: {vo!r} [{wo}]\n")
                        if v is not None:
                            f.write(f"    T={row['title']!r}: {snippet(para, v)}\n")
    print(out_p)


if __name__ == "__main__":
    if len(sys.argv) != 9:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
