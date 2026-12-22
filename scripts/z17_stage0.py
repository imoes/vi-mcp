"""Z17 stage 0 (PREREG_Z17, frozen ebcc8705): lexicon check, item generator with one checked derivation per atom, and the seal.

Definitions fixed here before any grammar rule exists (docs/Z17_STAGE0.md is the prose form):
- An item = a generated normal logic program over one lexicon (classes = nouns, properties = adjectives, relations = verbs), with
  exactly one answer set I, plus 1–3 shown derived atoms and one derivation tree per rendered atom.
- Derivation = an explanation in the sense of Cabalar & Muñiz, "Model explanation via support graphs", TPLP 24(6):1109–1122, 2024,
  Def. 1 (support graph, injective labelling, acyclic) and Def. 3 (the proof of an atom), selected deterministically by levels: an
  atom's level is the first step of the immediate-consequence operator of the reduct P^I that derives it (facts: 0); its support is
  the smallest label (rule index, then the ground arguments) among the ground rule instances with this head whose body is true in I
  and whose positive body atoms all have a smaller level. Acyclic by construction (levels decrease). Each selection is CHECKED by the
  encoding x(P,I) of Cabalar & Muñiz (p. 1117, eqs. 3–9) with the selected labels forced: satisfiable = an explanation (their Thm. 4).
- Default-negated body literals are not part of their explanation (p. 1120); we record them per support as `neg` and render them
  (PREREG_Z17 §3.1), a declared extension.
- Rendered atoms = the shown atoms, everything their trees reach, and the class atom of every entity named in them (the text refers to
  an entity by its class noun, §3.1). Target set (§4.1): holds(A) for every rendered atom, because(H,B) for every positive tree edge,
  because_not(H,N) for every default-negated literal of a selected support.

Usage:
  python -I scripts/z17_stage0.py check-lexicon LEXICON.json [--quiet]       # schema + quotas; --quiet prints no entry content
  python -I scripts/z17_stage0.py generate LEXICON.json --seed z17/dev --n 300 --names dev --out ITEMS.jsonl [--sealed]
  python -I scripts/z17_stage0.py selftest                                     # fixture lexicon, no real lexicon read
--sealed prints only counts, strata and the sha256 (for the test split, which the grammar author must not see).
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import sys

import clingo

NAMES = {"dev": ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta"],
         "test": ["kappa", "lambda", "sigma", "tau", "omega", "rho", "phi", "psi"]}
QUOTA = {("noun", "strong"): 3, ("noun", "weak"): 2, ("noun", "fem"): 3, ("noun", "neut"): 3, ("adjective", None): 6,
         ("verb", "acc"): 3, ("verb", "dat"): 2, ("verb", "prep_dat"): 2, ("verb", "prep_acc"): 2, ("verb", "sep_prep"): 2,
         ("verb", "sep_acc"): 2}
GENDER_OF = {"strong": "m", "weak": "m", "fem": "f", "neut": "n"}


def rng(seed: str) -> random.Random:
    return random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))


# ── lexicon ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def lex_class(e: dict):
    if e["kind"] == "noun":
        return ("noun", e["de"]["decl"])
    if e["kind"] == "adjective":
        return ("adjective", None)
    f = e["frame"]
    if f == "prep":
        return ("verb", "prep_" + e["de"]["case"])
    return ("verb", f)


def check_lexicon(lex: dict) -> list[str]:
    """Schema and quota errors (empty = valid). Messages name the class of a fault and the predicate's index, never its content."""
    err = []
    ents = lex.get("entries", [])
    req = {"noun": {"de": ["lemma", "gender", "decl", "gen_sg", "nom_pl", "dat_pl"], "en": ["sg", "pl"]},
           "adjective": {"de": ["lemma", "attr_stem"], "en": ["form"]},
           "verb": {"de": ["inf", "prefix", "pres_3sg", "pres_3pl", "prep", "case"], "en": ["base", "pres_3sg", "prep"]}}
    preds = set()
    for i, e in enumerate(ents):
        k = e.get("kind")
        if k not in req:
            err.append(f"entry {i}: unknown kind")
            continue
        for f in ("pred", "doc_en", "source", "templates"):
            if f not in e:
                err.append(f"entry {i}: missing {f}")
        for lang, fields in req[k].items():
            for f in fields:
                if not isinstance(e.get(lang, {}).get(f), str):
                    err.append(f"entry {i}: missing {lang}.{f}")
        if not isinstance(e.get("source", {}).get("revid"), int):
            err.append(f"entry {i}: source.revid not an integer")
        p = e.get("pred", "")
        if not p or not p.replace("_", "").isalpha() or p != p.lower():
            err.append(f"entry {i}: predicate name not lower-case snake_case")
        if p in preds:
            err.append(f"entry {i}: duplicate predicate")
        preds.add(p)
        if k == "noun" and GENDER_OF.get(e["de"].get("decl")) != e["de"].get("gender"):
            err.append(f"entry {i}: decl and gender disagree")
        if k == "verb":
            fr = e.get("frame")
            if fr not in ("acc", "dat", "prep", "sep_prep", "sep_acc"):
                err.append(f"entry {i}: unknown frame")
            elif fr.startswith("sep") != bool(e["de"].get("prefix")):
                err.append(f"entry {i}: prefix and frame disagree")
            elif ("prep" in fr) != bool(e["de"].get("prep")):
                err.append(f"entry {i}: preposition and frame disagree")
        t = e.get("templates", {})
        need = ["{X}", "{Y}"] if k == "verb" else ["{X}"]
        for lang in ("de", "en"):
            if not all(x in t.get(lang, "") for x in need):
                err.append(f"entry {i}: template {lang} lacks placeholders")
    counts = {}
    for e in ents:
        if e.get("kind") in req:
            try:
                counts[lex_class(e)] = counts.get(lex_class(e), 0) + 1
            except KeyError:
                err.append("an entry lacks the fields to classify it")
    for c, n in QUOTA.items():
        if counts.get(c, 0) != n:
            err.append(f"quota {c}: {counts.get(c, 0)} instead of {n}")
    for c in counts:
        if c not in QUOTA:
            err.append(f"class {c} not in the quota table")
    return err


def disjoint(a: dict, b: dict) -> list[str]:
    """Overlap classes between two lexica (counts only)."""
    def words(lex):
        out = set()
        for e in lex["entries"]:
            out.add(("pred", e["pred"]))
            out.add(("de", (e["de"].get("lemma") or e["de"].get("inf")).lower()))
            out.add(("en", (e["en"].get("sg") or e["en"].get("form") or e["en"].get("base")).lower()))
        return out
    both = words(a) & words(b)
    return [f"{k} overlap: {sum(1 for x in both if x[0] == k)}" for k in ("pred", "de", "en") if any(x[0] == k for x in both)]


# ── programs ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

class Rule:
    """head (pred, args) :- pos [(pred, args, classical_neg)], neg [(pred, args)], neq [(V1, V2)]. Variables are upper-case."""

    def __init__(self, head, pos, neg=(), neq=()):
        self.head, self.pos, self.neg, self.neq = head, list(pos), list(neg), list(neq)

    def vars(self) -> list[str]:
        out = []
        for _p, args, *_ in [self.head] + self.pos + self.neg:
            for a in args:
                if a[0].isupper() and a not in out:
                    out.append(a)
        return out

    @staticmethod
    def lit(p, args, cneg=False) -> str:
        return ("-" if cneg else "") + f"{p}({','.join(args)})"

    def body(self) -> str:
        parts = [self.lit(p, a, c) for p, a, c in self.pos] + ["not " + self.lit(p, a) for p, a in self.neg]
        parts += [f"{x} != {y}" for x, y in self.neq]
        return ", ".join(parts)

    def text(self) -> str:
        return f"{self.lit(*self.head)} :- {self.body()}."


FORM_WEIGHTS = {"A": 3, "B": 2, "C": 3, "D": 2, "E": 2, "F": 2, "G": 2, "H": 3}


def rule_forms(rnd, cls, props, rels, have):
    """One random rule of the fixed forms A–H (docs/Z17_STAGE0.md §2). Body predicates come from `have` (predicates with facts or
    heads of earlier rules, by kind), so rules chain and derivations get deeper; the head is another predicate of its kind."""
    forms = [f for f in "ABCDEFGH" for _ in range(FORM_WEIGHTS[f])]
    while True:
        form = rnd.choice(forms)
        need = {"A": ("cls", "prop"), "B": ("cls",), "C": ("rel", "prop"), "D": ("rel",), "E": ("rel",), "F": ("rel",),
                "G": ("cls", "negprop"), "H": ("rel", "prop")}[form]
        if all(have[k] for k in need):
            break
    def pick(pool):  # prefer a head of an earlier rule (a chain), else any predicate that has atoms
        heads = sorted(set(pool) & have["heads"])
        return rnd.choice(heads) if heads and rnd.random() < 0.75 else rnd.choice(sorted(pool))
    c = rnd.choice(sorted(have["cls"]))
    q = rnd.choice(sorted(have["negprop"])) if form == "G" else pick(have["prop"] or set(props))
    p = rnd.choice([x for x in props if x != q])
    s = pick(have["rel"]) if have["rel"] else rnd.choice(rels)
    r = s if form in "EF" else rnd.choice([x for x in rels if x != s])
    if form == "C":
        r = s
    if form == "A":
        return form, Rule((p, ["X"]), [(c, ["X"], False), (q, ["X"], False)])
    if form == "B":
        return form, Rule((p, ["X"]), [(c, ["X"], False)], neg=[(q, ["X"])])
    if form == "C":
        return form, Rule((p, ["X"]), [(r, ["X", "Y"], False), (q, ["Y"], False)])
    if form == "D":
        return form, Rule((r, ["X", "Y"]), [(s, ["Y", "X"], False)])
    if form == "E":
        return form, Rule((r, ["X", "Z"]), [(r, ["X", "Y"], False), (r, ["Y", "Z"], False)])
    if form == "F":
        return form, Rule((p, ["X"]), [(r, ["X", "Y"], False), (r, ["X", "Z"], False)], neq=[("Y", "Z")])
    if form == "G":
        return form, Rule((p, ["X"]), [(c, ["X"], False), (q, ["X"], True)])
    return form, Rule((r, ["X", "Y"]), [(s, ["X", "Y"], False), (q, ["Y"], False)])


def solve(text: str, n: int = 2):
    ctl = clingo.Control(["--warn=none", str(n)])
    ctl.add("base", [], text)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda m: models.append([str(s) for s in m.symbols(atoms=True)]))
    return models


def fire_text(k: int, r: Rule) -> str:
    vs = r.vars()
    return f"z17fire({k},({','.join(vs)}{',' if len(vs) == 1 else ''})) :- {r.body()}."


def ground_instances(rules, fire_atoms):
    """Ground supports from the z17fire atoms of the answer set: (k, args, head, pos atoms, neg atoms)."""
    out = []
    for a in fire_atoms:
        sym = clingo.parse_term(a)
        k = sym.arguments[0].number
        args = [str(x) for x in sym.arguments[1].arguments]
        r = rules[k]
        sub = dict(zip(r.vars(), args))
        g = lambda xs: [sub.get(x, x) for x in xs]
        out.append((k, tuple(args), Rule.lit(r.head[0], g(r.head[1])),
                    tuple(Rule.lit(p, g(a_), c) for p, a_, c in r.pos), tuple(Rule.lit(p, g(a_)) for p, a_ in r.neg)))
    return out


def derive(facts: list[str], inst, I: set[str]):
    """Levels and the selected support per atom (see the module docstring)."""
    level = {f: 0 for f in facts}
    i = 0
    while len(level) < len(I):
        i += 1
        new = {h for (_k, _a, h, pos, _n) in inst if h not in level and all(level.get(q, i) < i for q in pos)}
        if not new:
            raise ValueError("an atom of the answer set has no level: not a stable model of a normal program")
        for h in new:
            level[h] = i
    sup = {}
    for a, lv in level.items():
        if lv == 0:
            sup[a] = {"label": ["fact"], "pos": [], "neg": []}
            continue
        cands = sorted((k, args, pos, neg) for (k, args, h, pos, neg) in inst if h == a and all(level[q] < lv for q in pos))
        k, args, pos, neg = cands[0]
        sup[a] = {"label": [k, list(args)], "pos": list(pos), "neg": list(neg)}
    return level, sup


def check_explanation(I: set[str], facts: list[str], inst, sup) -> bool:
    """Cabalar & Muñiz x(P,I) (TPLP 2024 p. 1117) with the selected labels forced; satisfiable = an explanation (Thm. 4)."""
    q = lambda s: json.dumps(s)
    lines = [f"as({q(a)})." for a in sorted(I)]
    lab = {}
    for f in facts:
        lab[("fact", f)] = f'fact({q(f)})'
        lines.append(f'inst(fact({q(f)}),{q(f)}).')
    for (k, args, h, pos, _neg) in inst:
        L = f'l({k},({",".join(q(x) for x in args)}{"," if len(args) == 1 else ""}))'
        lab[(k, args)] = L
        lines.append(f"inst({L},{q(h)}).")
        lines += [f"pos({L},{q(p)})." for p in pos]
    lines += ["{f(L,H)} :- inst(L,H), as(H), f(Q) : pos(L,Q).", "f(A) :- f(L,A).", ":- as(A), not f(A).",
              ":- f(L1,A), f(L2,A), L1 < L2.", ":- f(L,A), f(L,B), A < B."]
    for a, s in sup.items():
        key = ("fact", a) if s["label"] == ["fact"] else (s["label"][0], tuple(s["label"][1]))
        lines.append(f":- not f({lab[key]},{q(a)}).")
    return len(solve("\n".join(lines), 1)) == 1


def make_item(rnd, lex, names, iid):
    ents = lex["entries"]
    cls = [e["pred"] for e in ents if e["kind"] == "noun"]
    props = [e["pred"] for e in ents if e["kind"] == "adjective"]
    rels = [e["pred"] for e in ents if e["kind"] == "verb"]
    all_cls, all_props, all_rels = cls, props, rels
    for _try in range(200):
        # a small vocabulary per item, so facts and rules meet on the same entities and derivations chain
        cls, props, rels = rnd.sample(all_cls, 2), rnd.sample(all_props, 3), rnd.sample(all_rels, 3)
        es = rnd.sample(names, rnd.randint(3, 5))
        facts = [f"{rnd.choice(cls)}({x})" for x in es]
        for _ in range(rnd.randint(3, 8)):
            if rnd.random() < 0.6:
                x, y = rnd.sample(es, 2)
                facts.append(f"{rnd.choice(rels)}({x},{y})")
            else:
                facts.append(("-" if rnd.random() < 0.3 else "") + f"{rnd.choice(props)}({rnd.choice(es)})")
        facts = sorted(set(facts))
        pred_of = lambda f: f.lstrip("-").split("(")[0]
        have = {"cls": {pred_of(f) for f in facts if pred_of(f) in cls},
                "prop": {pred_of(f) for f in facts if pred_of(f) in props and not f.startswith("-")},
                "negprop": {pred_of(f) for f in facts if f.startswith("-")},
                "rel": {pred_of(f) for f in facts if pred_of(f) in rels}, "heads": set()}
        rules, forms = [], []
        for _ in range(rnd.randint(3, 6)):
            f, r = rule_forms(rnd, cls, props, rels, have)
            if r.text() not in [x.text() for x in rules]:
                rules.append(r)
                forms.append(f)
                have["rel" if r.head[0] in rels else "prop"].add(r.head[0])
                have["heads"].add(r.head[0])
        prog = "\n".join(f + "." for f in facts) + "\n" + "\n".join(r.text() for r in rules)
        full = prog + "\n" + "\n".join(fire_text(k, r) for k, r in enumerate(rules))
        models = solve(full, 2)
        if len(models) != 1:
            continue
        atoms = models[0]
        I = {a for a in atoms if not a.startswith("z17fire(")}
        inst = ground_instances(rules, [a for a in atoms if a.startswith("z17fire(")])
        level, sup = derive(facts, inst, I)
        derived = sorted(a for a in I if level[a] > 0)
        if not derived:
            continue
        top = max(level[a] for a in derived)
        first = rnd.choice([a for a in derived if level[a] == top])
        rest = [a for a in derived if a != first]
        shown = sorted([first] + rnd.sample(rest, min(len(rest), rnd.randint(0, 2))))
        if not check_explanation(I, facts, inst, sup):
            raise AssertionError(f"{iid}: selected supports are not an explanation")
        rendered, stack = set(), list(shown)
        while stack:
            a = stack.pop()
            if a not in rendered:
                rendered.add(a)
                stack += sup[a]["pos"]
        named = {arg for a in rendered for arg in clingo.parse_term(a.lstrip("-")).arguments for arg in [str(arg)]}
        rendered |= {f for f in facts if f.split("(")[0] in cls and f[f.index("(") + 1:-1] in named}
        target = [f"holds({a})" for a in sorted(rendered)]
        for a in sorted(rendered):
            target += [f"because({a},{b})" for b in sup[a]["pos"]] + [f"because_not({a},{n})" for n in sup[a]["neg"]]

        def height(a):
            return 0 if level[a] == 0 else 1 + max([height(b) for b in sup[a]["pos"]] or [0])
        cls_of = {f[f.index("(") + 1:-1]: f.split("(")[0] for f in facts if f.split("(")[0] in cls}
        named_cls = [cls_of[x] for x in named if x in cls_of]
        strata = {"depth": max(height(a) for a in shown), "default_neg": any(sup[a]["neg"] for a in rendered),
                  "classical_neg": any(a.startswith("-") for a in rendered), "shared_noun": len(named_cls) != len(set(named_cls))}
        return {"id": iid, "lexicon": lex["lexicon"], "program": prog, "rule_forms": forms, "answer_set": sorted(I),
                "shown": shown, "support": {a: sup[a] for a in sorted(rendered)}, "level": {a: level[a] for a in sorted(rendered)},
                "target": target, "strata": strata}
    raise RuntimeError(f"{iid}: no program with exactly one answer set and a derived atom in 200 tries")


def generate(lex, seed, n, names):
    rnd = rng(seed)
    prefix = "d" if lex["lexicon"] == "dev" else "t"
    return [make_item(rnd, lex, names, f"{prefix}{i:03d}") for i in range(1, n + 1)]


def summary(items):
    s = {"n": len(items), "depth": {}, "default_neg": 0, "classical_neg": 0, "shared_noun": 0, "target_atoms_median": None}
    for it in items:
        d = str(min(it["strata"]["depth"], 3)) + ("+" if it["strata"]["depth"] >= 3 else "")
        s["depth"][d] = s["depth"].get(d, 0) + 1
        for k in ("default_neg", "classical_neg", "shared_noun"):
            s[k] += int(it["strata"][k])
    sizes = sorted(len(it["target"]) for it in items)
    s["target_atoms_median"] = sizes[len(sizes) // 2] if sizes else None
    return s


# ── selftest on a fixture lexicon (never a real one) ──────────────────────────────────────────────────────────────────────────────

def fixture() -> dict:
    ents = []
    for i, (k, c) in enumerate([(k, c) for (k, c), n in QUOTA.items() for _ in range(n)]):
        e = {"pred": f"p{chr(97 + i // 26)}{chr(97 + i % 26)}", "kind": k, "doc_en": "fixture", "source": {"url": "", "revid": 0}}
        if k == "noun":
            e["de"] = {"lemma": "N", "gender": GENDER_OF[c], "decl": c, "gen_sg": "N", "nom_pl": "N", "dat_pl": "N"}
            e["en"] = {"sg": "n", "pl": "ns"}
            e["templates"] = {"de": "{X} ist N", "en": "{X} is n"}
        elif k == "adjective":
            e["de"] = {"lemma": "a", "attr_stem": "a"}
            e["en"] = {"form": "a"}
            e["templates"] = {"de": "{X} ist a", "en": "{X} is a"}
        else:
            fr, case = (("prep", c.split("_")[1]) if c.startswith("prep_") else (c, "acc" if c != "dat" else "dat"))
            e["frame"] = fr
            e["de"] = {"inf": "v", "prefix": "ab" if fr.startswith("sep") else "", "pres_3sg": "v", "pres_3pl": "v",
                       "prep": "von" if "prep" in fr else "", "case": case if fr != "sep_prep" else "dat"}
            e["en"] = {"base": "v", "pres_3sg": "vs", "prep": ""}
            e["templates"] = {"de": "{X} v {Y}", "en": "{X} vs {Y}"}
        ents.append(e)
    return {"lexicon": "dev", "entries": ents}


def selftest() -> dict:
    lex = fixture()
    assert check_lexicon(lex) == [], check_lexicon(lex)
    # a positive loop: p <- q, q <- p, p <- r, q <- r, r. The selection must not pick the cycle (TPLP p. 1116; reader note).
    rules = [Rule(("p", ["X"]), [("q", ["X"], False)]), Rule(("q", ["X"]), [("p", ["X"], False)]),
             Rule(("p", ["X"]), [("r", ["X"], False)]), Rule(("q", ["X"]), [("r", ["X"], False)])]
    facts = ["r(a)"]
    full = "r(a).\n" + "\n".join(r.text() for r in rules) + "\n" + "\n".join(fire_text(k, r) for k, r in enumerate(rules))
    (atoms,) = solve(full, 2)
    I = {a for a in atoms if not a.startswith("z17fire(")}
    inst = ground_instances(rules, [a for a in atoms if a.startswith("z17fire(")])
    level, sup = derive(facts, inst, I)
    assert sup["p(a)"]["label"][0] == 2 and sup["q(a)"]["label"][0] == 3, sup
    assert check_explanation(I, facts, inst, sup)
    bad = dict(sup, **{"p(a)": {"label": [0, ["a"]], "pos": ["q(a)"], "neg": []}, "q(a)": {"label": [1, ["a"]], "pos": ["p(a)"], "neg": []}})
    assert not check_explanation(I, facts, inst, bad), "the checker must refuse the cyclic support graph"
    items = generate(lex, "z17/selftest", 40, NAMES["dev"])
    assert generate(lex, "z17/selftest", 40, NAMES["dev"]) == items, "not deterministic"
    return {"loop_case": "ok (cycle refused, level selection acyclic)", "fixture_items": summary(items)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check-lexicon")
    c.add_argument("lexicon")
    c.add_argument("--other", help="a second lexicon to check disjointness against")
    c.add_argument("--quiet", action="store_true")
    g = sub.add_parser("generate")
    g.add_argument("lexicon")
    g.add_argument("--seed", required=True)
    g.add_argument("--n", type=int, required=True)
    g.add_argument("--names", choices=sorted(NAMES), required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--sealed", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        print(json.dumps(selftest(), indent=1))
        return
    lex = json.load(open(a.lexicon, encoding="utf-8"))
    if a.cmd == "check-lexicon":
        err = check_lexicon(lex)
        if a.other:
            err += disjoint(lex, json.load(open(a.other, encoding="utf-8")))
        print(json.dumps({"valid": not err, "errors": err, "entries": len(lex.get("entries", []))}))
        sys.exit(0 if not err else 1)
    err = check_lexicon(lex)
    if err:
        print(json.dumps({"valid": False, "errors": err}))
        sys.exit(1)
    items = generate(lex, a.seed, a.n, NAMES[a.names])
    with open(a.out, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n")
    sha = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    print(json.dumps({"out": a.out, "sha256": sha, "summary": summary(items), "sealed": a.sealed}))


if __name__ == "__main__":
    main()
