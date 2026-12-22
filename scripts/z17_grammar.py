"""Z17 stage 1: the rule-level prototype runner (no model). PREREG_Z17 §6, frozen ebcc8705 + Amendment 1.

All linguistic decisions are clingo rules in research/z17/grammar/{de,en}.lp (case, agreement, declension, contraction, word order);
research/z17/grammar/common.lp holds the provenance constraints (H3). This script only
- turns the lexicon and a plan (here: a minimal-pair spec) into facts,
- solves (asking for 2 models: the grammar must give exactly one),
- prints: the morphemes of one word (same key K1,K2,K3) are concatenated in Part order, words are joined by one space in key order.

Usage:
  python -I scripts/z17_grammar.py suite LEXICON SUITE.jsonl [SUITE2.jsonl …]    # gold match, uniqueness, per line
  python -I scripts/z17_grammar.py m3 LEXICON SUITE.jsonl                          # provenance mutation M3 (PREREG §4.3)
"""
from __future__ import annotations

import json
import os
import sys

import clingo

HERE = os.path.dirname(os.path.abspath(__file__))
GRAMMAR = os.path.join(HERE, "..", "research", "z17", "grammar")


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def lexicon_facts(lex: dict) -> str:
    out = []
    for e in lex["entries"]:
        p, d, en = e["pred"], e["de"], e["en"]
        if e["kind"] == "noun":
            out.append(f'noun({p},{q(d["lemma"])},{d["gender"]},{d["decl"]},{q(d["gen_sg"])},{q(d["nom_pl"])},{q(d["dat_pl"])}).')
            out.append(f'en_noun({p},{q(en["sg"])},{q(en["pl"])}).')
            first = en["sg"]
        elif e["kind"] == "adjective":
            out.append(f'adj({p},{q(d["lemma"])},{q(d["attr_stem"])}).')
            out.append(f'en_adj({p},{q(en["form"])}).')
            first = en["form"]
        else:
            out.append(f'verb({p},{e["frame"]},{q(d["inf"])},{q(d["prefix"])},{q(d["pres_3sg"])},{q(d["pres_3pl"])},'
                       f'{q(d["prep"])},{d["case"]}).')
            if d.get("part2"):
                out.append(f'part2({p},{q(d["part2"])}).')
            out.append(f'en_verb({p},{q(en["base"])},{q(en["pres_3sg"])},{q(en["prep"])}).')
            first = ""
        if first[:1].lower() in "aeiou" and first:
            out.append(f"en_vowel({p}).")  # spelling fact of the English word: it begins with a vowel letter
    return "\n".join(out)


def load_lexicon(path: str, part2: str | None = None) -> dict:
    """A lexicon file, with the German participles of a second file ({pred: form}, scripts/z17_lexcheck.py --part2) added."""
    lex = json.load(open(path, encoding="utf-8"))
    if part2:
        forms = json.load(open(part2, encoding="utf-8"))
        for e in lex["entries"]:
            if e["pred"] in forms:
                e["de"]["part2"] = forms[e["pred"]]
    return lex


def np_facts(n: str, s: dict, out: list, plan: list, case: bool) -> None:
    out.append(f"np({n}).")
    if s.get("noun"):
        out.append(f"np_noun({n},{s['noun']}).")
        plan.append(f"np({n})")
    out.append(f"np_det({n},{s.get('det') or 'none'}).")
    out.append(f"np_num({n},{s.get('number') or 'sg'}).")
    if s.get("adj"):
        out.append(f"np_adj({n},{s['adj']}).")
        plan.append(f"adj({n})")
    names = s.get("name")
    names = [] if names is None else ([names] if isinstance(names, str) else names)
    for i, nm in enumerate(names):
        out.append(f"np_name({n},{i},{q(nm)}).")
        plan.append(f"name({n},{i})")
    if case:
        out.append(f"np_case({n},{s['case']}).")


def clause_facts(c: str, s: dict, out: list, plan: list, comp: str | None) -> None:
    out.append(f"clause({c}). cpred({c},{s['pred']}). order({c},{s['order']}).")
    out.append(f"pol({c},{'cneg' if s['polarity'] == 'classical_neg' else 'pos'}).")
    plan.append(f"pred({c})")
    if s["polarity"] == "classical_neg":
        plan.append(f"neg({c})")
    np_facts("n1", s["subj"], out, plan, case=False)
    out.append(f"subj({c},n1).")
    if s.get("obj"):
        np_facts("n2", s["obj"], out, plan, case=False)
        out.append(f"obj({c},n2).")
    if comp:
        out.append(f"comp({c},{comp}).")
        plan.append(f"comp({c})")


def spec_facts(line: dict) -> str:
    out, plan = [], []
    k, s = line["construct"], line["spec"]
    if k == "np":
        np_facts("n0", s, out, plan, case=True)
        out.append("top_np(n0).")
    elif k == "clause":
        clause_facts("c1", s, out, plan, "reason" if s["order"] == "sub" else None)
        out.append("top(c1).")
    else:
        clause_facts("c1", s["clause"], out, plan, "that")
        out.append("top(c1). nd(c1).")
        plan.append("nd(c1)")
    out += [f"plan({p})." for p in plan]
    return "\n".join(out)


def solve(lang: str, facts: str, extra: str = "", provenance: bool = True) -> list[list]:
    ctl = clingo.Control(["--warn=none", "2"])
    files = [os.path.join(GRAMMAR, f"{lang}.lp")] + ([os.path.join(GRAMMAR, "common.lp")] if provenance else [])
    for f in files:
        ctl.load(f)
    ctl.add("base", [], facts + "\n" + extra)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda m: models.append([s for s in m.symbols(atoms=True) if s.name == "w" and len(s.arguments) == 6]))
    return models


def print_words(ws: list) -> str:
    """The printer: morphemes of one word concatenated in Part order; words joined by one space in key order."""
    words = {}
    for s in ws:
        k1, k2, k3, part, string, _src = s.arguments
        words.setdefault((k1.number, k2.number, k3.number), []).append((part.number, string.string))
    return " ".join("".join(x for _p, x in sorted(parts)) for _k, parts in sorted(words.items()))


def run_suite(lex: dict, lines: list[dict]) -> dict:
    base = lexicon_facts(lex)
    res = {"n": 0, "exact": 0, "unsat": 0, "not_unique": 0, "wrong": []}
    for line in lines:
        res["n"] += 1
        models = solve(line["lang"], base + "\n" + spec_facts(line))
        if not models:
            res["unsat"] += 1
            res["wrong"].append({"id": line["id"], "gold": line["gold"], "got": None, "why": "no answer set"})
            continue
        if len(models) > 1:
            res["not_unique"] += 1
        got = print_words(models[0])
        if got == line["gold"] and len(models) == 1:
            res["exact"] += 1
        else:
            res["wrong"].append({"id": line["id"], "gold": line["gold"], "got": got, "models": len(models)})
    return res


def m3(lex: dict, lines: list[dict]) -> dict:
    """M3: inject one token whose source is no plan atom, and one plan atom no token realises. With common.lp both must be refused
    (no answer set); without it both must pass (so it is the constraint that refuses, not something else)."""
    base = lexicon_facts(lex)
    inj = {"extra_token": 'w(9,9,9,0,"extra",injected).', "unrealised_plan": "plan(injected)."}
    out = {k: {"refused_with": 0, "accepted_without": 0, "n": 0} for k in inj}
    for line in lines:
        facts = base + "\n" + spec_facts(line)
        for k, extra in inj.items():
            out[k]["n"] += 1
            out[k]["refused_with"] += int(not solve(line["lang"], facts, extra))
            out[k]["accepted_without"] += int(bool(solve(line["lang"], facts, extra, provenance=False)))
    return out


# ── stage 2: whole items (sentence plan in research/z17/grammar/plan.lp + plan_<lang>.lp) ───────────────────────────────────────────

def parse_atom(a: str):
    neg = a.startswith("-")
    sym = clingo.parse_term(a.lstrip("-"))
    return neg, sym.name, [str(x) for x in sym.arguments]


def item_facts(item: dict) -> str:
    """The item's target as facts (mechanical: atoms get integer ids in sorted order; names become strings)."""
    holds = [t[6:-1] for t in item["target"] if t.startswith("holds(")]
    edges, nedges = [], []
    for t in item["target"]:
        if t.startswith("because_not("):
            inner = t[len("because_not("):-1]
        elif t.startswith("because("):
            inner = t[len("because("):-1]
        else:
            continue
        depth, cut = 0, None
        for i, ch in enumerate(inner):
            depth += ch == "("
            depth -= ch == ")"
            if ch == "," and depth == 0:
                cut = i
                break
        pair = (inner[:cut], inner[cut + 1:])
        (nedges if t.startswith("because_not(") else edges).append(pair)
    atoms = sorted(set(holds) | {n for _h, n in nedges})
    ids = {a: i + 1 for i, a in enumerate(atoms)}
    out = []
    for a, i in ids.items():
        neg, p, args = parse_atom(a)
        out.append(f"atom({i},{p},{len(args)}).")
        out += [f"arg({i},{k + 1},{q(x)})." for k, x in enumerate(args)]
        if neg:
            out.append(f"cneg({i}).")
    for a in holds:
        out.append(f"holds_t({ids[a]}). plan(holds({ids[a]})).")
        if item["level"].get(a, 0) > 0:
            out.append(f"derived({ids[a]}). level({ids[a]},{item['level'][a]}).")
    for a in item["shown"]:
        out.append(f"shown({ids[a]}).")
    for h, b in edges:
        out.append(f"because_t({ids[h]},{ids[b]}). plan(because({ids[h]},{ids[b]})).")
    for h, n in nedges:
        out.append(f"because_not_t({ids[h]},{ids[n]}). plan(because_not({ids[h]},{ids[n]})).")
    return "\n".join(out)


def solve_item(lang: str, facts: str, extra: str = "", provenance: bool = True) -> list[list]:
    ctl = clingo.Control(["--warn=none", "2"])
    files = ["plan.lp", f"{lang}.lp", f"plan_{lang}.lp"] + (["common_item.lp"] if provenance else [])
    for f in files:
        ctl.load(os.path.join(GRAMMAR, f))
    ctl.add("base", [], facts + "\n" + extra)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda m: models.append([s for s in m.symbols(atoms=True) if s.name == "w" and len(s.arguments) == 6]))
    return models


def print_text(ws: list) -> str:
    """The printer for whole texts: as print_words, plus identical morphemes on one key (one token standing for several target atoms,
    e.g. an aggregated predicate) are printed once."""
    words = {}
    for s in ws:
        k1, k2, k3, part, string, _src = s.arguments
        words.setdefault((k1.number, k2.number, k3.number), set()).add((part.number, string.string))
    return " ".join("".join(x for _p, x in sorted(parts)) for _k, parts in sorted(words.items()))


def run_items(lex: dict, items: list[dict], show: int = 0) -> dict:
    base = lexicon_facts(lex)
    res = {lang: {"n": 0, "rendered": 0, "no_output": 0, "not_unique": 0} for lang in ("de", "en")}
    texts = []
    for it in items:
        facts = base + "\n" + item_facts(it)
        row = {"id": it["id"]}
        for lang in ("de", "en"):
            res[lang]["n"] += 1
            models = solve_item(lang, facts)
            if not models:
                res[lang]["no_output"] += 1
                row[lang] = None
                continue
            res[lang]["not_unique"] += int(len(models) > 1)
            res[lang]["rendered"] += 1
            row[lang] = print_text(models[0])
        texts.append(row)
    return {"summary": res, "texts": texts[:show] if show else texts}


def m3_items(lex: dict, items: list[dict]) -> dict:
    """M3 on whole items: an injected token whose source is no target atom, and a target atom no token realises."""
    base = lexicon_facts(lex)
    inj = {"extra_token": 't(999999,1,0,"extra",injected).', "unrealised_plan": "plan(injected)."}
    out = {f"{k}_{lang}": {"refused_with": 0, "accepted_without": 0, "n": 0} for k in inj for lang in ("de", "en")}
    for it in items:
        facts = base + "\n" + item_facts(it)
        for k, extra in inj.items():
            for lang in ("de", "en"):
                r = out[f"{k}_{lang}"]
                r["n"] += 1
                r["refused_with"] += int(not solve_item(lang, facts, extra))
                r["accepted_without"] += int(bool(solve_item(lang, facts, extra, provenance=False)))
    return out


def main():
    cmd, lexf, *suites = sys.argv[1:]
    lex = json.load(open(lexf, encoding="utf-8"))
    lines = [json.loads(l) for f in suites for l in open(f, encoding="utf-8") if l.strip()]
    if cmd == "suite":
        r = run_suite(lex, lines)
        print(json.dumps({k: v for k, v in r.items() if k != "wrong"}))
        for w in r["wrong"]:
            print(json.dumps(w, ensure_ascii=False))
    elif cmd == "m3":
        print(json.dumps(m3(lex, lines)))
    elif cmd == "m3-items":
        print(json.dumps(m3_items(lex, lines)))
    elif cmd == "items":
        r = run_items(lex, lines)
        print(json.dumps(r["summary"]))
        for row in r["texts"]:
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
