"""Z1 ask-back count (PLAN_Z1_askback.md): could the solver ask the reader for one missing fact? CPU only, no model, spent sets.

The solver's state is read WITHOUT gold: the goal comes from the question template, the facts from the reads (PREF + L1s+Bw+C+D). For
every question the goal's path is followed over the linked facts:
  answered   one answer, and every comparison candidate has a value
  missing    no answer (or a comparison candidate without a value), and the first empty slot(s) (relation, entity) are known
  ambiguous  several answers; the slots with more than one value are known
  no_goal    no question template, or no operator
  other      no answer, but no empty slot either (for example the gender filter of "aunt")
A slot is ASKABLE when a gold-supporting paragraph's title links to its entity: the code would ask the reader "relation(entity, ?)"
about that paragraph.

The BOUND uses gold, and only here: a perfect reader answers each asked slot with the gold fact for it, if there is one, and nothing
otherwise; the frozen pipeline runs again; up to 3 rounds. No real reader can do better, so this is "at most".

usage: askback.py W RT fresh5|fresh6 OUT.json [HAND.json EC.json]     (HAND and EC: the error count's classes, fresh6 only)"""
import collections
import json
import re
import sys
from pathlib import Path

W, RTD, NAME, OUT = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
HAND = sys.argv[5:7]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["z1_levers.py", "score", str(W), RTD]
import z1_levers as L  # noqa: E402

Q, GT, S, F = L.Q, L.GT, L.S, set(L.FINAL)
ROUNDS = 3


def kin_chains(prog):
    """the rule of a kin relation as two-hop chains (r1, r2) from the subject; gender literals are left out"""
    if ":-" not in prog:                                   # the one gp2 rule: uncle
        return [("father", "sibling"), ("mother", "sibling")]
    out = []
    for clause in prog.split("\n"):
        lit = [(r, a, b) for r, a, b in re.findall(r"(\w+)\((V\d),(V\d)\)", clause.split(":-")[1]) if r in Q.BASE]
        r1 = next(r for r, a, b in lit if (a, b) == ("V0", "V2"))
        r2 = next(r for r, a, b in lit if (a, b) == ("V2", "V1"))
        out.append((r1, r2))
    return out


def state(rt, x, reads, pred):
    """(state, slots): slots = [(relation, entity id)] with the id -> names map of this question"""
    titles = [t for t, _ in x["context"]]
    fev = L.bind_titles(S.anchor(reads), titles, no_self=True)
    mg = rt.matcher(x["question"])
    gev = GT.skeleton(mg[0], GT.resolve(mg[1], fev)) if mg else None
    if gev is None:
        return "no_goal", [], {}
    names = [e[0] for e in fev + gev] + [e[2] for e in fev + gev if e[1] in Q.ENTITY_RELS] + list(Q.GENDER.get(x["question"], {}))
    ids, _ = L.link_checked(names, fev, titles, weak_only=True)
    eid = lambda n: ids.get(n) or n  # noqa: E731
    members = collections.defaultdict(list)
    for n, e in ids.items():
        members[e].append(n)
    vals = collections.defaultdict(set)
    for s, r, o in fev:
        vals[(r, eid(s))].add(eid(o))
    typ = x["type"]
    empty, full = [], []

    def follow(chain, start):
        """first empty slots and the slots on complete paths"""
        front, used, miss, done = {start}, [], [], False
        for k, r in enumerate(chain):
            nxt = set()
            for e in sorted(front):
                v = vals.get((r, e), set())
                (used if v else miss).append((r, e))
                nxt |= v
            if not nxt:
                return miss, [], False
            front, done = nxt, k == len(chain) - 1
        return miss, used, done

    if typ in ("compositional", "inference"):
        start = eid(gev[0][0])
        rel = next((k for k in Q.KIN if k in x["question"].lower()), None) if typ == "inference" else None
        if typ == "compositional" or rel is None:
            chains = [tuple(r for _s, r, _o in gev)]
        elif rel in rt.kin:
            chains = kin_chains(rt.kin[rel])
        else:
            return "no_goal", [], members
        done = False
        for c in chains:
            m, u, d = follow(c, start)
            done |= d
            full += u if d else []
            empty += [] if d else m
        if pred:
            return "answered", [], members
        if not done:
            return "missing", list(dict.fromkeys(empty)), members
        amb = [s for s in dict.fromkeys(full) if len(vals[s]) > 1]
        return ("ambiguous", amb, members) if amb else ("other", [], members)
    op, special = Q.operator(x["question"], [e[0] for e in gev])
    if op is None:
        return "no_goal", [], members
    objs = {eid(o) for _s, _r, o in gev}
    cands = list(dict.fromkeys(eid(s) for s, _r, _o in gev if eid(s) not in objs))
    bridges = sorted({r for s, r, o in gev if eid(o) in {eid(s2) for s2, _r, _o in gev}})
    attrs = sorted({r for _s, r, _o in gev} - set(bridges))
    dated = {(r, eid(s)) for s, r, o in fev if Q.day(o) is not None}
    if special == "count":
        return ("answered" if pred else "other"), [], members
    has = (lambda r, e: (r, e) in dated) if op != "same" else (lambda r, e: bool(vals.get((r, e))))
    need = all if special == "lifespan" else any
    attrs = ["date of birth", "date of death"] if special == "lifespan" else attrs
    for c in cands:
        ends = {y for b in bridges for y in vals.get((b, c), set())} if bridges else {c}
        if not ends:
            empty += [(b, c) for b in bridges]
        elif not any(need(has(a, e) for a in attrs) for e in ends):
            empty += [(a, e) for e in sorted(ends) for a in attrs if not has(a, e)]
        full += [(b, c) for b in bridges] + [(a, e) for e in sorted(ends) for a in attrs]
    if empty:
        return "missing", list(dict.fromkeys(empty)), members
    if pred:
        return "answered", [], members
    amb = [s for s in dict.fromkeys(full) if len(vals.get(s, ())) > 1]
    return ("ambiguous", amb, members) if amb else ("other", [], members)


def gold_for(x, slot, members):
    r, e = slot
    ms = members.get(e, [e])
    return [o for s, r2, o in x["evidences"] if r2 == r and any(L.joins(s, m) or L.alias_match(s, m) for m in ms)]


def own_paragraph(x, slot, members):
    ms = members.get(slot[1], [slot[1]])
    return next((t for t in dict.fromkeys(t for t, _ in x["supporting_facts"]) if any(L.joins(t, m) or L.alias_match(t, m) for m in ms)), None)


def main():
    dev = {q["_id"]: q for q in json.load(open(W / f"dev_{NAME}_400.json"))}
    R, B = L.jl(W / f"read_{NAME}_r3r.jsonl"), L.jl(W / f"read_{NAME}_base.jsonl")
    order = list(R)
    rt = L.Runtime()
    reads0 = L.merged(dev, R, B, None, order, F)
    base = rt.score(reads0, order, F)
    cls = {}
    if HAND:
        hand, ec = {h["id"]: h["to"] for h in json.load(open(HAND[0]))}, json.load(open(HAND[1]))
        cls = {r["id"]: (r["class"] if hand.get(r["id"], "confirm") == "confirm" else hand[r["id"]]) for r in ec["questions"]}
    info = {}
    for i in order:
        st, slots, mem = state(rt, dev[i], reads0[i]["reads"], base[i]["pred"])
        info[i] = {"id": i, "type": dev[i]["type"], "right": base[i]["em_alias"] == 1, "pred": base[i]["pred"], "class": cls.get(i),
                   "state": st, "slots": [[r, mem.get(e, [e])[0]] for r, e in slots],
                   "askable": [bool(own_paragraph(dev[i], s, mem)) for s in slots]}

    def ask(kinds, only_one, need_own):
        """the bound: perfect answers to the asked slots, frozen pipeline rerun; returns the final scores and the asks per question"""
        reads, sc, asked = dict(reads0), base, collections.Counter()
        active = set(order)
        for _ in range(ROUNDS):
            todo = {}
            for i in sorted(active):
                x = dev[i]
                st, slots, mem = state(rt, x, reads[i]["reads"], sc[i]["pred"])
                if st not in kinds or (only_one and len(slots) != 1):
                    continue
                slots = [s for s in slots if not need_own or own_paragraph(x, s, mem)]
                asked[i] += len(slots)
                new = list(reads[i]["reads"])
                added = False
                for s in slots:
                    g = gold_for(x, s, mem)
                    if not g:
                        continue
                    ms = mem.get(s[1], [s[1]])
                    if st == "ambiguous":
                        new = [dict(rd, triples=[t for t in rd["triples"] if not (t[1] == s[0] and any(L.joins(t[0], m) for m in ms))]) for rd in new]
                    new = new + [{"title": ms[0], "raw": "", "triples": [[ms[0], s[0], o] for o in g]}]
                    added = True
                if added:
                    todo[i] = {"reads": new}
            active = set(todo)
            if not todo:
                break
            reads.update(todo)
            sc = rt.score(reads, order, F)
        return sc, asked

    wrong = [i for i in order if not info[i]["right"]]
    right = [i for i in order if info[i]["right"]]
    res = {"set": NAME, "wrong": len(wrong), "right": len(right),
           "state_of_wrong": dict(collections.Counter(info[i]["state"] for i in wrong)),
           "state_of_right": dict(collections.Counter(info[i]["state"] for i in right)),
           "wrong_with_answer": sum(bool(info[i]["pred"]) for i in wrong),
           "state_by_class": {str(c): dict(collections.Counter(info[i]["state"] for i in wrong if info[i]["class"] == c)) for c in sorted({info[i]["class"] for i in wrong}, key=str)},
           "missing_slots_of_wrong": dict(collections.Counter(len(info[i]["slots"]) for i in wrong if info[i]["state"] == "missing")),
           "bounds": {}}
    for name, kinds, one, own in (("A one missing fact, own paragraph", {"missing"}, True, True), ("B one missing fact, any paragraph", {"missing"}, True, False),
                                  ("C any missing facts, any paragraph", {"missing"}, False, False),
                                  ("D missing or ambiguous, any paragraph", {"missing", "ambiguous"}, False, False)):
        sc, asked = ask(kinds, one, own)
        won = [i for i in wrong if sc[i]["em_alias"] == 1]
        res["bounds"][name] = {"questions_asked_wrong": sum(i in asked for i in wrong), "questions_asked_right": sum(i in asked for i in right),
                               "won": len(won), "lost": sum(sc[i]["em_alias"] != 1 for i in right),
                               "total_right": sum(sc[i]["em_alias"] == 1 for i in order),
                               "won_by_class": dict(collections.Counter(str(info[i]["class"]) for i in won)),
                               "won_by_type": dict(collections.Counter(info[i]["type"] for i in won)), "won_ids": won}
    json.dump(res | {"questions": [info[i] for i in order]}, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res | {"bounds": {k: {a: b for a, b in v.items() if a != "won_ids"} for k, v in res["bounds"].items()}}, indent=1))


if __name__ == "__main__":
    main()
