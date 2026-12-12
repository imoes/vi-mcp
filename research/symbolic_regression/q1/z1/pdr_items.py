"""Z1 predicate-directed recovery (PLAN_Z1_pdr.md): the items. CPU; the reads exist; no model is loaded.
GOLD-FREE in what it uses: it runs today's program on N's kept facts (qread_own_alias.alias_facts, the runtime's score) and reads
only the predicted answer "pred" from it, never a right/wrong field, a gold field or an alias set (test_pdr.py checks the
source by ast).
Eligible: the program on N's kept facts gives NO answer (the system's answer is S1's fallback). For each eligible question the
goal template (the runtime's matcher, goal_templates.resolve as in z1_levers.Runtime.score) gives a relation path and the start
entity; walk() follows the path over N's kept facts; the first hop k without a fact r_k(s_k, .) is the missing atom.
  compositional (r1, r2)            path (r1, r2)
  inference one_hop (r1,)           path (r1,)
  inference with a kin label        KIN_PATH below; kin labels with two possible paths (uncle, aunt, sibling-in-law,
                                    child-in-law) are not walked ("kin path not unique"), counted
Paragraph T: the one paragraph s_k binds to by OWN+A's binding (reask_items.home_title, same code); none or two -> both.
Arms, one read each, the same paragraph(s), reader A1, the frozen reask_read.py:
  D   the question, prefix r_k("s_k", "                              (decides)
  N2  the question field "Q Read the question again: Q", no prefix   (control, RE2)
  X   as D with a seeded random relation of probe_qa.ASK other than r_k (beside, decides nothing)
usage: pdr_items.py RT MODEL TABLE ITEMS_GATE.json READS_A1_GATE.jsonl OUT_DIR
       writes OUT_DIR/plan.json (one row per eligible question), items_D.json, items_N2.json, items_X.json, counts.json"""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SEED = "z1-pdr-2026-12-11"
KIN_PATH = {"paternal grandfather": ("father", "father"), "paternal grandmother": ("father", "mother"),
            "maternal grandfather": ("mother", "father"), "maternal grandmother": ("mother", "mother"),
            "father-in-law": ("spouse", "father"), "mother-in-law": ("spouse", "mother"),
            "stepmother": ("father", "spouse"), "stepfather": ("mother", "spouse"), "grandchild": ("child", "child"),
            "father": ("father",), "mother": ("mother",), "child": ("child",)}


# ---------- pure parts (tested in test_pdr.py) ----------
def path_of(goal, question, kin_labels):
    """the relation path of a template goal, or (None, reason)"""
    if goal[0] == "compositional":
        return (tuple(goal[1]), None) if len(goal[1]) == 2 else (None, "compositional goal without two hops")
    if goal[0] == "inference":
        if goal[1] == "one_hop":
            return tuple(goal[2]), None
        kin = next((k for k in kin_labels if k in question.lower()), None)
        return (KIN_PATH[kin], None) if kin in KIN_PATH else (None, "kin path not unique")
    return None, "not a chain goal"


def walk(path, start, facts, joins):
    """the first missing atom {hop, relation, subject} on the path from start over facts (s, r, o); None if every hop has a fact.
    Several facts for one hop: the first in read order is followed."""
    cur = start
    for k, r in enumerate(path, 1):
        objs = [o for s, rr, o in facts if rr == r and joins(cur, s)]
        if not objs:
            return {"hop": k, "relation": r, "subject": cur}
        cur = objs[0]
    return None


def prefix(relation, subject):
    return f'{relation.replace(" ", "_")}("{subject.replace(chr(34), chr(39))}", "'


def arm_items(qid, question, paras, atom, relations):
    """(D, N2, X) items of one eligible question; paras = the paragraph(s) to read"""
    alt = random.Random(f"{SEED}:X:{qid}").choice(sorted(set(relations) - {atom["relation"]}))
    d = {"id": qid, "question": question, "paras": paras, "prefix": prefix(atom["relation"], atom["subject"])}
    n2 = {"id": qid, "question": f"{question} Read the question again: {question}", "paras": paras}
    x = {"id": qid, "question": question, "paras": paras, "prefix": prefix(alt, atom["subject"]), "x_relation": alt}
    return d, n2, x


# ---------- runtime part ----------
def classify(rt, P, L, A, GT, items, kept, ids):
    """per question: (reason, plan row or None)"""
    reads = {i: {"reads": [{"title": t[0], "raw": "", "triples": [t]} for t in kept[i]]} for i in ids}
    sc = rt.score(reads, ids, P.F)
    out = {}
    for i in ids:
        if sc[i]["pred"]:
            out[i] = ("N answers", None)
            continue
        x = rt.dev[i]
        fev = P.S.anchor(reads[i]["reads"])
        if "L1" in P.F or "L1s" in P.F:
            fev = L.bind_titles(fev, [t for t, _ in x["context"]], no_self="L1s" in P.F)
        mg = rt.matcher(items[i]["question"])
        if not mg:
            out[i] = ("no template match", None)
            continue
        path, why = path_of(mg[0], items[i]["question"], P.Q.KIN)
        if path is None:
            out[i] = (why, None)
            continue
        start = GT.resolve(mg[1], fev)[0]
        atom = walk(path, start, fev, L.joins)
        if atom is None:
            out[i] = ("chain complete, no answer", None)
            continue
        out[i] = ("missing atom", {"qid": i, "path": list(path), "start": start} | atom)
    return out


def main(rt_dir, model, table, items_p, reads_p, out_dir):
    import miss_gate as MG
    import qread_own_alias as A
    import qread_score as G
    from probe_qa import ASK
    from reask_items import home_title
    P, rt = MG.runtime(rt_dir, model)
    L, GT = P.L, P.L.GT
    A.load_table(table)
    items = {x["id"]: x for x in json.load(open(items_p))}
    ids = sorted(items)
    R = G.jl(reads_p)
    assert set(R) == set(ids) and len(ids) == 1000, "reads and items differ"
    kept = {i: A.alias_facts(P.Q, R[i]["raw"], items[i]["paras"]) for i in ids}
    cls = classify(rt, P, L, A, GT, items, kept, ids)
    plan, D, N2, X, why, bind = [], [], [], [], collections.Counter(), collections.Counter()
    for i in ids:
        reason, row = cls[i]
        why[reason] += 1
        if row is None:
            continue
        home, how = home_title(L, P.Q, A, row["subject"], items[i]["paras"])
        paras = [list(home)] if home is not None else [list(p) for p in items[i]["paras"]]
        bind[how] += 1
        row |= {"paragraphs": [t for t, _x in paras], "binding": how}
        d, n2, x = arm_items(i, items[i]["question"], paras, row, ASK)
        row["x_relation"] = x["x_relation"]
        plan.append(row); D.append(d); N2.append(n2); X.append(x)
    counts = {"questions": len(ids), "reasons": dict(sorted(why.items())), "binding": dict(sorted(bind.items())),
              "eligible_no_answer": len(ids) - why["N answers"], "items": len(plan),
              "hop": dict(sorted(collections.Counter(r["hop"] for r in plan).items()))}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, obj in (("plan.json", plan), ("items_D.json", D), ("items_N2.json", N2), ("items_X.json", X), ("counts.json", counts)):
        json.dump(obj, open(out / name, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 7:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
