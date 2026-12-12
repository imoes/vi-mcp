"""Z1, post hoc idea from the ask-back list on fresh6: the other paragraph IS the bridge entity. CPU only, no model, no gold answer.
The pipeline reads only the question's supporting paragraphs. A two-hop question has two: one about the start entity, one about the
bridge entity. When the derivation gives no answer because hop 1 reached a name that links to no paragraph ("Vedley Knight" for the
paragraph "Beverley Knight") or reached nothing, the rule assumes hop 1 leads to the ONE read paragraph whose title links to neither
the start (or any comparison candidate) nor an entity that already has its value: it adds the fact r1(start, title) and answers again.
It fires only in the state "missing" (askback.state), so a compositional or inference question that has an answer is never touched.
It uses that the paragraphs are the gold ones, as every arm of Z1 does; with distractor paragraphs it would be weaker.
usage: bridge_title.py DEV.json R3R.jsonl BASE.jsonl RT NAME OUT.json"""
import json
import sys
from pathlib import Path

DEVP, RP, BP, RTD, NAME, OUT = sys.argv[1:7]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["askback.py", str(Path(DEVP).resolve().parent), RTD, NAME, OUT]
import askback as A  # noqa: E402
L, Q, GT, S, F = A.L, A.Q, A.GT, A.S, A.F


def linked(title, names):
    return any(L.joins(title, n) or L.alias_match(title, n) for n in names)


def rule(rt, x, reads, pred):
    """the facts to add: [[start title or name, r1, other title]]"""
    st, slots, mem = A.state(rt, x, reads, pred)
    if st != "missing":
        return []
    titles = list(dict.fromkeys(rd["title"] for rd in reads))
    fev = L.bind_titles(S.anchor(reads), [t for t, _ in x["context"]], no_self=True)
    mg = rt.matcher(x["question"])
    gev = GT.skeleton(mg[0], GT.resolve(mg[1], fev))
    missing = [mem.get(e, [e]) for _r, e in slots]
    if x["type"] in ("compositional", "inference"):
        start = gev[0][0]
        rel = next((k for k in Q.KIN if k in x["question"].lower()), None) if x["type"] == "inference" else None
        chains = A.kin_chains(rt.kin[rel]) if rel in rt.kin else [tuple(r for _s, r, _o in gev)]
        rest = [t for t in titles if not linked(t, [start] + next((m for m in mem.values() if start in m), []))]
        if len(rest) != 1:
            return []
        T = rest[0]
        own = {r for s, r, _o in fev if L.joins(s, T)}
        return [[start, c[0], T] for c in chains if len(c) == 2 and c[1] in own]
    bridges = sorted({r for s, r, o in gev if o in {s2 for s2, _r, _o in gev}})
    attrs = {r for _s, r, _o in gev} - set(bridges)
    if len(bridges) != 1:
        return []
    cands = list(dict.fromkeys(s for s, r, _o in gev if r == bridges[0]))
    ent = lambda n: next((m for m in mem.values() if n in m), [n])  # noqa: E731
    ends = {c: [o for s, r, o in fev if r == bridges[0] and linked(s, ent(c))] for c in cands}
    lack = [c for c in cands if any(linked(m, ent(c)) for ms in missing for m in ms) or any(linked(o, ms) for o in ends[c] for ms in missing)]
    used = [n for c in cands for n in ent(c)] + [o for c in cands if c not in lack for o in ends[c]]
    rest = [t for t in titles if not linked(t, used) and attrs & {r for s, r, _o in fev if L.joins(s, t)}]
    return [[lack[0], bridges[0], rest[0]]] if len(lack) == 1 and len(rest) == 1 else []


def main():
    dev = {q["_id"]: q for q in json.load(open(DEVP))}
    R, B = L.jl(RP), L.jl(BP)
    order = list(R)
    rt = L.Runtime()
    reads = L.merged(dev, R, B, None, order, F)
    base = rt.score(reads, order, F)
    add = {i: rule(rt, dev[i], reads[i]["reads"], base[i]["pred"]) for i in order}
    new = {i: ({"reads": reads[i]["reads"] + [{"title": add[i][0][0], "raw": "", "triples": add[i]}]} if add[i] else reads[i]) for i in order}
    sc = rt.score(new, order, F)
    ok = lambda s: {i for i in order if s[i]["em_alias"] == 1}  # noqa: E731
    g, lo = sorted(ok(sc) - ok(base)), sorted(ok(base) - ok(sc))
    print(json.dumps({"set": NAME, "levered_PREF": len(ok(base)), "with_rule": len(ok(sc)), "fired": sum(map(bool, add.values())), "gained": len(g), "lost": len(lo)}))
    rows = [{"id": i, "type": dev[i]["type"], "added": add[i], "before": base[i]["pred"], "after": sc[i]["pred"], "gold": dev[i]["answer"],
             "right": i in ok(sc)} for i in order if add[i]]
    json.dump({"gained": g, "lost": lo, "fired": rows}, open(OUT, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
