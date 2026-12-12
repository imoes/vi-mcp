"""Z1 lever B (PLAN_Z1_reask.md): the re-ask items. GOLD-FREE: reads only the gate items (question + the 2 paragraphs the
reader saw), N's raw reads, and the alias table. It opens no dev file and no answer; test_reask.py checks the source.
For every question, every CHAIN fact of N's raw reads is re-asked: f2 = (s2, r2, o2) whose subject joins the object of another
fact f1 (z1_levers.joins), where s2 binds to exactly one of the 2 paragraphs by OWN+A's binding (copied from
qread_own_alias.verdict). That paragraph is T.
  B1 (decides): question = probe_qa.ASK[r2] with probe_match.entity(T's title), paras = [T]
  B0 (control):  the original question, paras = [T]
  Both arms carry the same answer prefix r2("entity(T)", " for reask_read.py, so the reader writes only the value; the arms
  differ only in the question.
usage: reask_items.py RT TABLE ITEMS_GATE.json READS_A1_GATE.jsonl OUT_DIR
       writes OUT_DIR/items_B1.json, items_B0.json, plan.json (one row per re-asked fact) and prints the counts"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def setup(rt_dir):
    """z1_levers' name rules without building its scoring runtime"""
    sys.argv = ["z1_levers.py", "x", "x", rt_dir]
    import z1_levers as L
    import qread_own_alias as A
    return L, L.Q, A


def home_title(L, Q, A, s, paras):
    """the one paragraph s binds to, by qread_own_alias.verdict's binding (same code); None if none or several"""
    names = {t: {Q.norm(t), Q.norm(re.sub(r"\s*\([^)]*\)\s*$", "", t))} | {Q.norm(a) for a in A.NAMES.get(t, ())} - {""} for t, _ in paras}

    def binds(v, t):
        return L.joins(v, t) or L.alias_match(v, t) or Q.norm(v) in names[t]

    home = [(t, x) for t, x in paras if binds(s, t)]
    return (home[0], "bound") if len(home) == 1 else (None, "no title binds" if not home else "two titles bind")


def chain_facts(L, facts):
    """indices k of facts whose subject joins the object of another fact"""
    return [k for k, (s2, _r2, _o2) in enumerate(facts)
            if any(j != k and L.joins(o1, s2) for j, (_s1, _r1, o1) in enumerate(facts))]


def build(L, Q, A, ASK, entity, item, raw, parse):
    """(plan rows, B1 items, B0 items, reason counts) for one question"""
    facts = parse(raw)
    rows, b1, b0, why = [], [], [], collections.Counter()
    ks = chain_facts(L, facts)
    if not ks:
        why["no chain fact"] += 1
    for k in ks:
        s2, r2, o2 = facts[k]
        home, how = home_title(L, Q, A, s2, item["paras"])
        if home is None:
            why[how] += 1
            continue
        t, x = home
        iid = f"{item['id']}#{k}"
        rows.append({"id": iid, "qid": item["id"], "k": k, "s2": s2, "r2": r2, "o2": o2, "title": t})
        pre = f'{r2.replace(" ", "_")}("{entity(t)}", "'
        b1.append({"id": iid, "question": ASK[r2].format(entity(t)), "paras": [[t, x]], "prefix": pre})
        b0.append({"id": iid, "question": item["question"], "paras": [[t, x]], "prefix": pre})
        why["re-asked"] += 1
    return rows, b1, b0, why


def main(rt_dir, table, items_p, reads_p, out_dir):
    L, Q, A = setup(rt_dir)
    A.load_table(table)
    from probe_match import entity
    from probe_qa import ASK
    from qread_rows import parse
    items = json.load(open(items_p))
    R = {x["id"]: x for x in map(json.loads, open(reads_p))}
    assert {i["id"] for i in items} == set(R), "reads and items differ"
    plan, B1, B0, why = [], [], [], collections.Counter()
    for it in sorted(items, key=lambda i: i["id"]):
        rows, b1, b0, w = build(L, Q, A, ASK, entity, it, R[it["id"]]["raw"], parse)
        plan += rows; B1 += b1; B0 += b0; why += w
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, obj in (("plan.json", plan), ("items_B1.json", B1), ("items_B0.json", B0)):
        json.dump(obj, open(out / name, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print({"questions": len(items), "questions_re_asked": len({r["qid"] for r in plan}), "facts_re_asked": len(plan), "reasons": dict(why)})


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
