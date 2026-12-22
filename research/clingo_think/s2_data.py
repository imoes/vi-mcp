"""CT S2 items (PROPOSAL_CT_S2.md): the model must FORMALIZE English rules, and depth lives only in the facts.

Every item has the same program shape at every depth:
- two link relations L1, L2 (fresh names), each of one form: plain, join, filter, inv, union (two clauses), neg (negation as
  failure);
- a recursive target T: T(X,Y) :- L1(X,Y).  T(X,Y) :- T(X,Z), L2(Z,Y).
- the question: answer(Y) :- T(eA,Y), qK(Y).
- n_distract distractor relations of random forms over the same base predicates, used by nothing.
Depth d = number of T steps of the answer's shortest derivation (1 = L1 alone). The facts are built so that exactly one Y
answers, and its shortest derivation has exactly d steps. Python closure + clingo determinacy check (the clingo check needs the
`clingo` module; build with a Python that has it).

Surfaces: English only. Every rule form and the question have several templates. TRAIN_TEMPLATES are used for training and for
the in-template test files; the template HELD_OUT is used only by the held-out-template test files.
Facts are listed in a fixed notation ("p2(e3,e5)"); the model's program is run together with them.

Fields per item: id, depth, problem (text), answer, facts (list), facts_prog, G (gold program), D (gold derivation trace,
"use <rule>: <premises> ⇒ <conclusion>" lines + "answer: eN"), rules (structured, for the scorers), setting.

usage: s2_data.py OUT.jsonl --depths 1,2,3 --n N --seed S --templates train|heldout [--setting easy|mid|hard] [--dist main|alt]
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

N_ENT = 12
BIN = [f"p{i}" for i in range(1, 7)]
UN = [f"q{i}" for i in range(1, 4)]
FORMS_EASY = ("plain", "join", "filter")
FORMS_ALL = ("plain", "join", "filter", "inv", "union", "neg")
SETTINGS = {  # difficulty knobs, calibrated in the unscored pilot (PREREG_CT_S2)
    "easy": {"forms": FORMS_EASY, "n_distract": (0, 1)},
    "mid": {"forms": FORMS_ALL, "n_distract": (1, 2)},
    "hard": {"forms": FORMS_ALL, "n_distract": (2, 4)},
    # calibration part 2 (28.11.2026, user decision "C2 zuerst"): mid and hard were at the ceiling because every template reads the
    # clause aloud with X, Y, Z; the prose settings state the rules without variables (T_FORM_P / T_TARGET_P / T_QUESTION_P)
    "c2": {"forms": FORMS_ALL, "n_distract": (2, 4), "style": "prose", "target": "reach"},
    "c3": {"forms": FORMS_ALL, "n_distract": (2, 4), "style": "prose", "target": "reach", "near_copy": True},
    "c1": {"forms": FORMS_ALL, "n_distract": (2, 4), "style": "prose", "target": "steps"},
}
DISTS = {  # sampling distributions of the noise (the Paradox check uses "alt")
    "main": {"bin_noise": (14, 22), "un_noise": (3, 6)},
    "alt": {"bin_noise": (24, 34), "un_noise": (6, 9)},
}
TRAIN_TEMPLATES = (0, 1, 2)
HELD_OUT = 3

T_FORM = {
    "plain": ["X is {R} of Y if X is {A} of Y.",
              "Whenever X is {A} of Y, X is {R} of Y.",
              "Every {A} pair is a {R} pair: X is {R} of Y if X is {A} of Y.",
              "X stands in {R} to Y when X stands in {A} to Y."],
    "join": ["X is {R} of Y if X is {A} of some Z and Z is {B} of Y.",
             "Whenever X is {A} of Z and Z is {B} of Y, X is {R} of Y.",
             "If X is {A} of something and that thing is {B} of Y, then X is {R} of Y.",
             "X stands in {R} to Y when X stands in {A} to some Z that stands in {B} to Y."],
    "filter": ["X is {R} of Y if X is {A} of Y and Y is {C}.",
               "Whenever X is {A} of Y and Y is {C}, X is {R} of Y.",
               "X is {R} of Y when X is {A} of Y, provided that Y is {C}.",
               "X stands in {R} to Y when X stands in {A} to Y and Y has the property {C}."],
    "inv": ["X is {R} of Y if Y is {A} of X.",
            "Whenever Y is {A} of X, X is {R} of Y.",
            "{R} is the reverse of {A}: X is {R} of Y if Y is {A} of X.",
            "X stands in {R} to Y when Y stands in {A} to X."],
    "union": ["X is {R} of Y if X is {A} of Y or X is {B} of Y.",
              "Whenever X is {A} of Y, and also whenever X is {B} of Y, X is {R} of Y.",
              "X is {R} of Y if either X is {A} of Y or X is {B} of Y.",
              "X stands in {R} to Y when X stands in {A} to Y or in {B} to Y."],
    "neg": ["X is {R} of Y if X is {A} of Y, unless Y is {C}.",
            "Whenever X is {A} of Y and Y is not {C}, X is {R} of Y.",
            "X is {R} of Y if X is {A} of Y and it is not known that Y is {C}.",
            "X stands in {R} to Y when X stands in {A} to Y, except when Y has the property {C}."],
}
T_TARGET = ["X is {T} of Y if X is {L1} of Y. Also, X is {T} of Y if X is {T} of some Z and Z is {L2} of Y.",
            "Whenever X is {L1} of Y, X is {T} of Y; and whenever X is {T} of Z and Z is {L2} of Y, X is {T} of Y.",
            "{T} starts with one {L1} step and continues with any number of {L2} steps: X is {T} of Y if X is {L1} of Y, "
            "or if X is {T} of some Z and Z is {L2} of Y.",
            "X stands in {T} to Y when X stands in {L1} to Y, or when X stands in {T} to some Z that stands in {L2} to Y."]
T_QUESTION = ["Question: Find the Y such that {A} is {T} of Y and Y is {C}.",
              "Question: Which Y that is {C} does {A} reach through {T}? That is, {A} is {T} of Y and Y is {C}.",
              "Question: Name the {C} thing Y with {A} being {T} of Y.",
              "Question: Find the entity Y with the property {C} such that {A} stands in {T} to Y."]

# variable-free prose (settings c1, c2, c3); family 3 ("arrow") is the held-out family. The reading line is the same in every item.
READING = ("Reading: a fact R(a,b) is an R link (also: step, arrow) from a to b; a is its start and b its end; a is R-linked to b; "
           "R connects a to b and leads from a to b; the arrow points at b. A fact q(a) means a is q.")
T_FORM_P = {
    "plain": ["Every {A} link is also an {R} link.",
              "When one thing is {A}-linked to another, it is also {R}-linked to it.",
              "{R} connects every start to every end that {A} connects it to.",
              "Each {A} arrow counts as an {R} arrow."],
    "join": ["An {A} link followed by a {B} link makes an {R} link from the start of the first to the end of the second.",
             "One thing is {R}-linked to another when it is {A}-linked to some middle thing that is {B}-linked to the other.",
             "{R} connects a start to an end when {A} leads from the start to some point and {B} leads from that point to the end.",
             "Going along an {A} arrow and then a {B} arrow gives an {R} arrow from where you began to where you stopped."],
    "filter": ["An {A} link whose end is {C} is an {R} link.",
               "One thing is {R}-linked to another when it is {A}-linked to it and the other is {C}.",
               "{R} connects a start to an end when {A} does and the end is {C}.",
               "An {A} arrow that points at something {C} is an {R} arrow."],
    "inv": ["An {A} link read backwards is an {R} link: the {R} link goes from the end of the {A} link to its start.",
            "One thing is {R}-linked to another exactly when the other is {A}-linked to the first.",
            "{R} connects a start to an end when {A} connects that end to that start.",
            "Turning an {A} arrow around gives an {R} arrow."],
    "union": ["Every {A} link and every {B} link is an {R} link.",
              "One thing is {R}-linked to another when it is {A}-linked or {B}-linked to it.",
              "{R} connects a start to an end whenever {A} or {B} does.",
              "Both the {A} arrows and the {B} arrows are {R} arrows."],
    "neg": ["An {A} link is an {R} link unless its end is {C}.",
            "One thing is {R}-linked to another when it is {A}-linked to it, as long as the other is not {C}.",
            "{R} connects a start to an end when {A} does, except where the end is {C}.",
            "An {A} arrow is an {R} arrow, but not when it points at something {C}."],
}
T_TARGET_P = {
    "reach": ["An {T} link is one {L1} link followed by any number (possibly none) of {L2} links, from the start of the first to "
              "the end of the last.",
              "One thing is {T}-linked to another when the other can be reached from it by one {L1} step and then zero or more "
              "{L2} steps.",
              "{T} connects a start to every end reachable from it by first one {L1} step and then any number of {L2} steps.",
              "A path of one {L1} arrow followed by as many {L2} arrows as you like (even none) gives an {T} arrow from where it "
              "starts to where it ends."],
    "steps": ["Every {L1} link is an {T} link, and an {T} link followed by an {L2} link is again an {T} link.",
              "One thing is {T}-linked to another when it is {L1}-linked to it, or when it is {T}-linked to some middle thing "
              "that is {L2}-linked to the other.",
              "{T} connects a start to an end when {L1} does, and also when {T} connects the start to some point from which "
              "{L2} leads to the end.",
              "Each {L1} arrow counts as an {T} arrow, and an {T} arrow followed by an {L2} arrow gives an {T} arrow again."],
}
T_QUESTION_P = ["Question: an {T} link from {A} ends at which {C} thing?",
                "Question: {A} is {T}-linked to which thing that is {C}?",
                "Question: {T} connects {A} to which end that is {C}?",
                "Question: which {C} thing does an {T} arrow from {A} point at?"]


def sem_key(r):
    """what a relation means, independent of its name and of the fields its form ignores"""
    f = r["form"]
    return (f, r["a"], r["b"] if f in ("join", "union") else None, r["c"] if f in ("filter", "neg") else None)


def near_copy(base, links, name, rnd):
    """a distractor relation that reuses a link relation's base predicate with one change (form, second predicate or condition;
    FLD-style near copy, setting c3); it never means the same as either link relation"""
    a = base["a"]
    while True:
        form = rnd.choice(FORMS_ALL)
        r = {"name": name, "form": form, "a": a, "b": rnd.choice([p for p in BIN if p != a]), "c": rnd.choice(UN)}
        if all(sem_key(r) != sem_key(x) for x in links):
            return r


def clauses(name, form, a, b, c):
    """ASP clauses of one relation; a, b binary base predicates, c unary"""
    h = f"{name}(X,Y)"
    return {"plain": [f"{h} :- {a}(X,Y)."],
            "join": [f"{h} :- {a}(X,Z), {b}(Z,Y)."],
            "filter": [f"{h} :- {a}(X,Y), {c}(Y)."],
            "inv": [f"{h} :- {a}(Y,X)."],
            "union": [f"{h} :- {a}(X,Y).", f"{h} :- {b}(X,Y)."],
            "neg": [f"{h} :- {a}(X,Y), not {c}(Y)."]}[form]


def extension(rel, bf, uf):
    """pairs of one link relation, given binary facts bf {(p,x,y)} and unary facts uf {(q,x)}"""
    f, a, b, c = rel["form"], rel["a"], rel["b"], rel["c"]
    pa = {(x, y) for p, x, y in bf if p == a}
    if f == "plain":
        return pa
    if f == "inv":
        return {(y, x) for x, y in pa}
    if f == "filter":
        return {(x, y) for x, y in pa if (c, y) in uf}
    if f == "neg":
        return {(x, y) for x, y in pa if (c, y) not in uf}
    pb = {(x, y) for p, x, y in bf if p == b}
    if f == "union":
        return pa | pb
    if f == "join":
        return {(x, y) for x, z in pa for z2, y in pb if z == z2}
    raise ValueError(f)


def t_depths(src, l1, l2):
    """shortest number of T steps from src to every reachable Y"""
    dist = {y: 1 for x, y in l1 if x == src}
    frontier = set(dist)
    k = 1
    while frontier:
        k += 1
        nxt = {y for z in frontier for z2, y in l2 if z == z2 and y not in dist}
        for y in nxt:
            dist[y] = k
        frontier = nxt
    return dist


def realize(rel, x, y, rnd, ents, bf, uf, forbid_un):
    """add base facts so that rel(x,y) holds; returns the premises (strings) used by the gold derivation"""
    f, a, b, c = rel["form"], rel["a"], rel["b"], rel["c"]
    if f == "plain":
        bf.add((a, x, y)); return [f"{a}({x},{y})"]
    if f == "inv":
        bf.add((a, y, x)); return [f"{a}({y},{x})"]
    if f == "filter":
        bf.add((a, x, y)); uf.add((c, y)); return [f"{a}({x},{y})", f"{c}({y})"]
    if f == "neg":
        bf.add((a, x, y)); forbid_un.add((c, y)); return [f"{a}({x},{y})", f"not {c}({y})"]
    if f == "union":
        if rnd.random() < 0.5:
            bf.add((a, x, y)); return [f"{a}({x},{y})"]
        bf.add((b, x, y)); return [f"{b}({x},{y})"]
    if f == "join":
        z = rnd.choice([e for e in ents if e not in (x, y)])
        bf.add((a, x, z)); bf.add((b, z, y)); return [f"{a}({x},{z})", f"{b}({z},{y})"]
    raise ValueError(f)


def make_item(rnd, depth, setting, dist, templates, idx):
    S, D = SETTINGS[setting], DISTS[dist]
    ents = [f"e{i}" for i in range(1, N_ENT + 1)]
    names = rnd.sample(range(10, 99), 3 + 4)
    n_d = rnd.randint(*S["n_distract"])

    def rel(name):
        form = rnd.choice(S["forms"])
        a, b = rnd.sample(BIN, 2)
        return {"name": name, "form": form, "a": a, "b": b, "c": rnd.choice(UN)}
    L1, L2 = rel(f"s{names[0]}"), rel(f"s{names[1]}")
    T = f"s{names[2]}"
    if S.get("near_copy"):
        distract = [near_copy(rnd.choice([L1, L2]), (L1, L2), f"s{names[3 + i]}", rnd) for i in range(n_d)]
    else:
        distract = [rel(f"s{names[3 + i]}") for i in range(n_d)]
    k = rnd.choice(UN)
    for _ in range(200):  # build facts until exactly one answer at exactly `depth`
        path = rnd.sample(ents, depth + 1)
        bf, uf, forbid = set(), set(), set()
        steps = []
        prem = realize(L1, path[0], path[1], rnd, ents, bf, uf, forbid)
        steps.append((L1["name"], prem, f"{L1['name']}({path[0]},{path[1]})"))
        steps.append((T, [f"{L1['name']}({path[0]},{path[1]})"], f"{T}({path[0]},{path[1]})"))
        for i in range(1, depth):
            prem = realize(L2, path[i], path[i + 1], rnd, ents, bf, uf, forbid)
            steps.append((L2["name"], prem, f"{L2['name']}({path[i]},{path[i + 1]})"))
            steps.append((T, [f"{T}({path[0]},{path[i]})", f"{L2['name']}({path[i]},{path[i + 1]})"],
                          f"{T}({path[0]},{path[i + 1]})"))
        uf.add((k, path[-1]))
        if (k, path[-1]) in forbid:
            continue
        # decoys: 2-4 other entities with the asked property, so the answer cannot be read off the unary facts alone
        # (the Paradox paper's shortcut); they must stay unreachable through T, checked below
        for e in rnd.sample([e for e in ents if e not in path], rnd.randint(2, 4)):
            if (k, e) not in forbid:
                uf.add((k, e))
        for _n in range(rnd.randint(*D["bin_noise"])):
            bf.add((rnd.choice(BIN), rnd.choice(ents), rnd.choice(ents)))
        for _n in range(rnd.randint(*D["un_noise"])):
            u = (rnd.choice(UN), rnd.choice(ents))
            if u not in forbid:
                uf.add(u)
        l1, l2 = extension(L1, bf, uf), extension(L2, bf, uf)
        dd = t_depths(path[0], l1, l2)
        answers = {y for y in dd if (k, y) in uf}
        if answers == {path[-1]} and dd[path[-1]] == depth and not (forbid & uf):
            break
    else:
        return None
    steps.append(("answer", [f"{T}({path[0]},{path[-1]})", f"{k}({path[-1]})"], f"answer({path[-1]})"))
    facts = sorted([f"{p}({x},{y})" for p, x, y in bf] + [f"{q}({x})" for q, x in uf])
    rels = [L1, L2] + distract
    rnd.shuffle(rels)
    prog = []
    for r in rels:
        prog += clauses(r["name"], r["form"], r["a"], r["b"], r["c"])
    prog += [f"{T}(X,Y) :- {L1['name']}(X,Y).", f"{T}(X,Y) :- {T}(X,Z), {L2['name']}(Z,Y).",
             f"answer(Y) :- {T}({path[0]},Y), {k}(Y).", "#show answer/1."]
    tpl = templates if isinstance(templates, int) else None
    pick = (lambda n: tpl) if tpl is not None else (lambda n: rnd.choice(TRAIN_TEMPLATES))
    prose = S.get("style") == "prose"
    t_form, t_target, t_question = ((T_FORM_P, T_TARGET_P[S["target"]], T_QUESTION_P) if prose
                                    else (T_FORM, T_TARGET, T_QUESTION))
    sent = [READING] if prose else []
    target_pos = rnd.randint(0, len(rels))
    for i, r in enumerate(rels):
        if i == target_pos:
            sent.append(t_target[pick(0)].format(T=T, L1=L1["name"], L2=L2["name"]))
        sent.append(t_form[r["form"]][pick(0)].format(R=r["name"], A=r["a"], B=r["b"], C=r["c"]))
    if target_pos == len(rels):
        sent.append(t_target[pick(0)].format(T=T, L1=L1["name"], L2=L2["name"]))
    question = t_question[pick(0)].format(A=path[0], T=T, C=k)
    problem = "Facts: " + "; ".join(facts) + "\nRules:\n" + "\n".join(sent) + "\n" + question
    trace = "\n".join(f"use {r}: {', '.join(p)} ⇒ {c}" for r, p, c in steps) + f"\nanswer: {path[-1]}"
    return {"id": idx, "depth": depth, "problem": problem, "answer": path[-1], "facts": facts,
            "facts_prog": "".join(f + ".\n" for f in facts), "G": "\n".join(prog) + "\n", "D": trace,
            "rules": {"T": T, "L1": L1, "L2": L2, "distract": distract, "k": k, "src": path[0]},
            "n_candidates": sum(1 for q, _x in uf if q == k),  # entities with the asked property: answer-only chance = 1/n
            "setting": setting, "dist": dist, "templates": "heldout" if tpl == HELD_OUT else "train"}


def clingo_answers(program):
    import clingo  # noqa: PLC0415
    ctl = clingo.Control(["--warn=none", "-n", "2"])
    ctl.add("base", [], program)
    ctl.ground([("base", [])])
    out = []
    ctl.solve(on_model=lambda m: out.append(sorted(str(s.arguments[0]) for s in m.symbols(shown=True) if s.name == "answer")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--depths", required=True); ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", required=True); ap.add_argument("--templates", choices=("train", "heldout"), required=True)
    ap.add_argument("--setting", default="mid", choices=tuple(SETTINGS)); ap.add_argument("--dist", default="main", choices=tuple(DISTS))
    ap.add_argument("--prefix", default="item"); ap.add_argument("--no-clingo", action="store_true")
    a = ap.parse_args()
    depths = [int(x) for x in a.depths.split(",")]
    rnd = random.Random(f"ct-s2:{a.seed}")
    items, dropped = [], 0
    i = 0
    while len(items) < a.n:
        d = depths[len(items) % len(depths)]
        it = make_item(rnd, d, a.setting, a.dist, HELD_OUT if a.templates == "heldout" else "train", f"{a.prefix}-{len(items)}")
        i += 1
        if it is None:
            dropped += 1; continue
        if not a.no_clingo:
            ans = clingo_answers(it["G"] + it["facts_prog"])
            if ans != [[it["answer"]]]:
                dropped += 1; continue
        items.append(it)
    Path(a.out).write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
    print(json.dumps({"out": a.out, "items": len(items), "dropped": dropped, "tries": i, "seed": a.seed, "setting": a.setting,
                      "dist": a.dist, "templates": a.templates, "depths": depths}), file=sys.stderr)


if __name__ == "__main__":
    main()
