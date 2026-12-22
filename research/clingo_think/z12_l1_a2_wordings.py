"""RESULT_Z12_L1_A2 (post hoc, written after the recount): which of A2's 80 wordings GR-P misreads, at the first try.

Every rule sentence of an item is one use of its wording: the two links, the target, the question and the distractor rules. A use is
RIGHT iff the generated clauses of that relation have the gold clauses' extension on 20 random fact sets, with every other relation
given as facts (so an error in one relation does not count against another). This differs from the frozen slot rule, which compares
clause text and only looks at items that fail C1.
usage: z12_l1_a2_wordings.py TEST_JSONL GRP_S0 GRP_S1 GRP_S2   (needs clingo)"""
import collections
import itertools
import json
import random
import re
import sys

import clingo

import z12_l1_data as D

ENT = [f"e{i}" for i in range(1, 8)]
ATOM = re.compile(r"\b([a-z]\w*)\(([^()]*)\)")


def norm(prog):
    out = []
    for x in prog.splitlines():
        x = re.sub(r"\s+", "", x)
        if x and not x.startswith("#"):
            out.append(x)
    return out


def own(prog, head):
    return sorted({x for x in norm(prog) if x.startswith(head + "(")})


def canon(clauses):
    """the clauses with variables renamed in order of appearance"""
    out = []
    for c in clauses:
        seen = {}
        out.append(re.sub(r"\b[A-Z]\w*\b", lambda m: seen.setdefault(m.group(), f"V{len(seen)}"), c))
    return sorted(set(out))


def extension(prog, head):
    ctl = clingo.Control(["--warn=none"], logger=lambda *a: None)
    ctl.add("base", [], prog)
    ctl.ground([("base", [])])
    res = []
    ctl.solve(on_model=lambda m: res.append(frozenset(str(a) for a in m.symbols(atoms=True) if a.name == head)))
    return res[0] if len(res) == 1 else None


def right(gold, gen, head):
    if canon(gold) == canon(gen):
        return True
    if not gen:
        return False
    preds = {(p, len(a.split(","))) for c in gold + gen for p, a in ATOM.findall(c) if p != head}
    rnd = random.Random("ct-z12-l1:a2:wordings:" + head + "".join(gen))
    for _ in range(20):
        facts = []
        for p, n in sorted(preds):
            facts += [f"{p}({','.join(t)})." for t in itertools.product(ENT, repeat=n) if rnd.random() < (0.25 if n == 2 else 0.5)]
        f = "\n".join(facts) + "\n"
        try:
            if extension(f + "\n".join(gold), head) != extension(f + "\n".join(gen), head):
                return False
        except RuntimeError:
            return False
    return True


def shape(gen, r):
    """how a wrong link or distractor relation was written"""
    h, a, b, c = r["name"], r["a"], r["b"], r["c"]
    forms = {"plain": [f"{h}(X,Y):-{a}(X,Y)."], "inverse": [f"{h}(X,Y):-{a}(Y,X)."], "filter": [f"{h}(X,Y):-{a}(X,Y),{c}(Y)."],
             "filter on the start": [f"{h}(X,Y):-{a}(X,Y),{c}(X)."], "negation": [f"{h}(X,Y):-{a}(X,Y),not{c}(Y)."],
             "chain": [f"{h}(X,Y):-{a}(X,Z),{b}(Z,Y)."], "chain, swapped": [f"{h}(X,Y):-{b}(X,Z),{a}(Z,Y)."],
             "union": [f"{h}(X,Y):-{a}(X,Y).", f"{h}(X,Y):-{b}(X,Y)."], "second branch only": [f"{h}(X,Y):-{b}(X,Y)."],
             "conjunction": [f"{h}(X,Y):-{a}(X,Y),{b}(X,Y)."]}
    if not gen:
        return "no clause"
    for k, v in forms.items():
        if canon(v) == canon(gen):
            return k
    return "other"


def uses(item):
    """[(slot, wording index, head, gold clauses, rule or None)], in the order of the problem's sentences"""
    R = item["rules"]
    by = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"]}
    _, sents, _ = D.split_problem(item["problem"])
    out = []
    for s, (slot, idx) in zip(sents + ["q"], item["a2_wordings"], strict=True):
        if slot == "question":
            head, r = "answer", None
        elif slot == "target":
            head, r = R["T"], None
        else:
            head = next(iter(set(D.NAME.findall(s))))
            r = by[head]
        out.append((slot, idx, head, own(item["G"], head), r))
    return out


def main():
    items = {it["id"]: it for it in D.rows(sys.argv[1])}
    per = collections.defaultdict(lambda: [[0, 0], [0, 0], [0, 0]])
    shapes = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(collections.Counter)
    none, info, rel_ok, bad = [], [], [], []
    for s, p in enumerate(sys.argv[2:5]):
        recs = json.load(open(p, encoding="utf-8"))["sets"]["testD7F4W"]["items"]
        none.append({r["id"]: r["none"] for r in recs}); info.append({r["id"]: r["info"] for r in recs})
        ok, wrong_at = {}, {}
        for r in recs:
            it = items[r["id"]]
            key = {it["rules"]["L1"]["name"], it["rules"]["L2"]["name"], it["rules"]["T"], "answer"}
            good, wr = True, []
            for slot, idx, head, gold, rule in uses(it):
                gen = own(r["gen"], head)
                o = right(gold, gen, head)
                c = per[f"{slot}:{idx}"][s]; c[0] += not o; c[1] += 1
                if not o:
                    if rule:
                        shapes[f"{slot}:{idx}"][shape(gen, rule)] += 1
                    elif slot == "target":
                        t = " ".join(gen)
                        for n, x in ((it["rules"]["T"], "T"), (it["rules"]["L1"]["name"], "L1"), (it["rules"]["L2"]["name"], "L2")):
                            t = t.replace(n, x)
                        examples[f"{slot}:{idx}"][t] += 1
                    if head in key:
                        good = False; wr.append(f"{slot}:{idx}")
            ok[r["id"]] = good; wrong_at[r["id"]] = wr
        rel_ok.append(ok); bad.append(wrong_at)
    rate = {w: sum(x[0] for x in v) / sum(x[1] for x in v) for w, v in per.items()}
    worst = sorted(rate, key=lambda w: -rate[w])
    relevant = {i: {f"{s}:{k}" for s, k, h, _, _ in uses(it)
                    if h in {it["rules"]["L1"]["name"], it["rules"]["L2"]["name"], it["rules"]["T"], "answer"}} for i, it in items.items()}
    out = {"per wording": {w: {"wrong/uses per seed": [f"{a}/{n}" for a, n in per[w]], "pooled": round(rate[w], 3),
                               "written as": dict(shapes[w].most_common(4)), "target written as": dict(examples[w].most_common(3))}
                           for w in worst},
           "first try stored vs all four relations right, per seed": [
               dict(collections.Counter(f"stored {none[s][i]}, relations {rel_ok[s][i]}" for i in items)) for s in range(3)],
           "seeds at >= 10 % wrong (wordings by number of seeds)": dict(collections.Counter(
               sum(a / n >= 0.10 for a, n in v) for v in per.values())),
           "C1 in items without the k worst wordings in a relation that matters": {
               k: [f"{sum(info[s][i] for i in keep)}/{len(keep)} = {sum(info[s][i] for i in keep) / len(keep):.3f}" for s in range(3)]
               for k in (0, 1, 2, 3, 5, 8, 10, 15) for keep in [[i for i in items if not relevant[i] & set(worst[:k])]]},
           "first-try items whose every wrong relation is one of the k worst wordings (per seed, of all wrong items)": {
               k: [f"{sum(bool(bad[s][i]) and set(bad[s][i]) <= set(worst[:k]) for i in items)}/{sum(bool(bad[s][i]) for i in items)}"
                   for s in range(3)] for k in (3, 5, 8, 10, 15)},
           "first try over the three seeds: right in 0/1/2/3 seeds": dict(sorted(collections.Counter(
               sum(none[s][i] for s in range(3)) for i in items).items()))}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
