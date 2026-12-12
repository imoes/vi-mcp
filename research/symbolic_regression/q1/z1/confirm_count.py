"""Z1, exploratory, spent sets, CPU: what would code rules on top of S1 gain? No training. Ideas from reading fresh7's misses, so fresh4-6 is the fairer number.
  G  a listed value whose words do not all stand in its own paragraph (or one of its lexicon forms) is dropped before the merge
  V  at every hop the trained reader is asked; its value replaces a listed one if the OTHER list reader (base) had read the same value (two of three agree)
  T  the same, if its value is a name that leads to another given paragraph and no listed value does
  M  the same, at the margin tau (that is A1's rule)
Everything else as in S1: where the derivation stops at a missing fact, the trained reader is asked.
usage: confirm_count.py DEV R3R BASE RT NAME MODEL_DIR CACHE OUT.json TAU"""
import collections
import json
import re
import sys
from pathlib import Path

TAU = float(sys.argv[9])
NAME, OUT = sys.argv[5], sys.argv[8]
sys.argv = sys.argv[:1] + [str(Path(p).resolve()) for p in sys.argv[1:4]] + sys.argv[4:9]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask_pipeline as P  # noqa: E402
L, Q, S, AB = P.L, P.Q, P.S, P.AB
tok = lambda z: set(Q.norm(z).split())  # noqa: E731


def ground(rt, x, r):
    """the read without values that are not in their paragraph"""
    out = []
    for rd in r["reads"]:
        para = tok(rd["title"] + " " + L.para_of(x, rd["title"]))
        ok = lambda v: any(tok(f) and tok(f) <= para for f in [v] + list(L.den_get(rt.den, v, P.F)))  # noqa: E731
        out.append(dict(rd, triples=[t for t in rd["triples"] if not para or ok(t[2])]))
    return dict(r, reads=out)


def run(rt, dev, reads0, B, order, rules, ask):
    reads, n, done = {i: reads0[i]["reads"] for i in order}, collections.Counter(), collections.defaultdict(set)
    for _ in range(4):
        sc = rt.score({i: {"reads": reads[i]} for i in order}, order, P.F)
        moved = False
        for i in order:
            x = dev[i]
            st, miss, mem = AB.state(rt, x, reads[i], sc[i]["pred"])
            todo = [(s, mem, "fill") for s in miss] if st == "missing" else []
            if rules & {"V", "T", "M"}:
                slots, mem2 = P.path(rt, x, reads[i])
                todo += [(s, mem2, "check") for s in slots]
            ctx = {t: " ".join(s) for t, s in x["context"]}
            sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
            for (r, e), m, kind in todo:
                T = AB.own_paragraph(x, (r, e), m)
                if T is None or T not in ctx or r not in P.ASK or (r, T, kind) in done[i]:
                    continue
                done[i].add((r, T, kind))
                a = ask(r, T, ctx[T])
                if not a["answered"]:
                    continue
                new = [v for v in re.split(r"\s+and\s+|,\s*", a["span"]) if v] if r in P.MULTI else [a["span"]]
                ms = m.get(e, [e]) + [T]
                mine = lambda rd, t: t[1] == r and (any(Q.norm(t[0]) == Q.norm(q) for q in ms) or (rd["title"] == T and S.name_tokens(t[0]) & S.name_tokens(T)))  # noqa: E731
                old = [t[2] for rd in reads[i] for t in rd["triples"] if mine(rd, t)]
                if old and any(P.same(rt, o, v) for o in old for v in new):
                    continue
                if kind == "check" and not old:
                    continue                                    # filling stays S1's: only where the derivation stops
                why = ""
                if old and kind == "check":
                    other = [t[2] for rd in B[i]["reads"] for t in rd["triples"] if mine(rd, t)]
                    lead = lambda v: any(t != T and (L.joins(v, t) or L.alias_match(v, t)) for t in sup)  # noqa: E731
                    if "V" in rules and any(P.same(rt, o, v) for o in other for v in new):
                        why = "V"
                    elif "T" in rules and r in Q.ENTITY_RELS and any(map(lead, new)) and not any(map(lead, old)):
                        why = "T"
                    elif "M" in rules and a["score"] - a["null"] >= TAU:
                        why = "M"
                    if not why:
                        continue
                n[why or "fill"] += 1
                reads[i] = [dict(rd, triples=[t for t in rd["triples"] if not mine(rd, t)]) for rd in reads[i]] + [{"title": T, "raw": "", "triples": [[T, r, v] for v in new]}]
                moved = True
        if not moved:
            break
    return rt.score({i: {"reads": reads[i]} for i in order}, order, P.F), dict(n)


def main():
    dev = {q["_id"]: q for q in json.load(open(P.DEVP))}
    R, B = L.jl(P.RP), L.jl(P.BP)
    order, rt, ask = [i for i in R if i in dev and i in B], L.Runtime(), P.Reader()
    Rg, Bg = ({i: ground(rt, dev[i], X[i]) for i in order} for X in (R, B))
    base = {"": L.merged(dev, R, B, None, order, P.F), "G": L.merged(dev, Rg, Bg, None, order, P.F)}
    res, pred = {}, {"L": (rt.score(base[""], order, P.F), {}), "L+G": (rt.score(base["G"], order, P.F), {})}
    for rules in ("", "G", "V", "T", "M", "GV", "GVT", "GVTM", "VT"):
        g = "G" if "G" in rules else ""
        pred["S1" + ("+" + rules if rules else "")] = run(rt, dev, base[g], Bg if g else B, order, set(rules), ask)
    ok = {c: {i for i in order if s[i]["em_alias"] == 1} for c, (s, _n) in pred.items()}
    for c, (s, n) in pred.items():
        res[c] = {"right": len(ok[c]), "wrong": sum(bool(s[i]["pred"]) for i in set(order) - ok[c]), "gained": len(ok[c] - ok["S1"]), "lost": len(ok["S1"] - ok[c]), "fired": n}
    json.dump({"set": NAME, "n": len(order), "lines": res, "right": {c: sorted(v) for c, v in ok.items()}}, open(OUT, "w"), indent=1)
    print(NAME, len(order), json.dumps(res))


main()
