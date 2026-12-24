"""Z18c (PREREG_Z18C.md): the ProverQA-hard and FOLIO breaks of the Z18 readers, classified by code against gold FOL.

usage: z18c_breaks.py step0 DATA_DIR OUT_DIR    blocking check: the frozen scorer reproduces score_primary.json (all six runs)
       z18c_breaks.py count DATA_DIR OUT_DIR    the counts of PREREG_Z18C §3-§6 (refuses to run unless step0 passed)
       z18c_breaks.py sample DATA_DIR OUT_DIR   §8 read-check: ids of 20 eligible lines per benchmark (R1.7 s3), no text

DATA_DIR is the data directory of Z18 (holding main/, kit/, step3/, src/). Everything written is counts, ids and class labels;
no sentence, formula or symbol text. Uses the frozen z18_fol / z18_score / z18_split unchanged.
"""
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F     # noqa: E402
import z18_score as S   # noqa: E402

BENCHES = ("proverh", "folio")
RUNS = [("R1.7", s) for s in (1, 2, 3)] + [("R0.6", s) for s in (1, 2, 3)]
PRIMARY = ("R1.7", 3)       # median seed on both benchmarks: RESULT_Z18.md lines 81 and 84
SURFACES = ("fact", "existential", "univ-plural", "univ-singular", "univ-unmarked", "other")
FAILS = ("runaway", "unparsed", "structure", "constant", "naming", "clean")
SHAPES = ("existential", "multi", "univ-biconditional", "univ-disj-or-xor", "univ-conj-antecedent", "univ-simple",
          "ground-literal", "ground-compound", "other")
FLOOR_ELIGIBLE, FLOOR_WRONG, FLOOR_LINES = 0.5, 30, 30
SAMPLE_SEED = 20261215

PATHS = {
    "fol": "main/rerun/final/fol_{arm}_s{seed}.jsonl",
    "items": "kit/items/items_{b}.jsonl",
    "gold": "step3/gold_{b}.jsonl",
    "score": "main/score/score_primary.json",
    "proverh_src": "src/ProverQA/dev/hard.json",
    "folio_src": "src/FOLIO/data/v0.0/folio-validation.jsonl",
    "r_train": "kit/data/r_train.jsonl",
}


# ---------------------------------------------------------------------------------------------------------------- loading
def load_items(data, b):
    items = S.load_jsonl(data / PATHS["items"].format(b=b))
    gold = {g["id"]: g["gold"] for g in S.load_jsonl(data / PATHS["gold"].format(b=b))}
    return items, gold


def load_fol(data, arm, seed):
    return {r["key"]: r for r in S.load_jsonl(data / PATHS["fol"].format(arm=arm, seed=seed))}


def _norm(text):
    return re.sub(r"[.!?]$", "", re.sub(r"\s+", " ", text.strip()))


def gold_lines(item, pairs, statement_fol):
    """item + [(sentence, fol)] of its record + the statement's gold FOL -> (list of fol or None per line, matches by rule 2).

    Rule 1: exact match after strip(); rule 2 (only if rule 1 finds nothing): whitespace runs -> one space, one trailing . ! ?
    removed. No match, or two different formulas for one sentence -> None ("no gold")."""
    exact, loose = defaultdict(set), defaultdict(set)
    for sent, fol in pairs:
        exact[sent.strip()].add(fol)
        loose[_norm(sent)].add(fol)
    out, by_rule2 = [], 0
    for s in item["sentences"]:
        found = exact.get(s.strip())
        if not found:
            found = loose.get(_norm(s))
            by_rule2 += bool(found)
        out.append(next(iter(found)) if found and len(found) == 1 else None)
    out.append(statement_fol)
    return out, by_rule2


def gold_records(data, b):
    """-> {item id: ([(sentence, fol)], statement fol)} from the source file; only the fields named in PREREG §2."""
    if b == "proverh":
        recs = json.loads((data / PATHS["proverh_src"]).read_text(encoding="utf-8"))
        return {r["id"]: (list(r["nl2fol"].items()), r["conclusion_fol"]) for r in recs}
    out = {}
    for i, line in enumerate((data / PATHS["folio_src"]).read_text(encoding="utf-8").splitlines()):
        if line.strip():
            r = json.loads(line)
            out[f"folio_val_{i}"] = (list(zip(r["premises"], r["premises-FOL"])), r["conclusion-FOL"])
    return out


def parse_gold(text, b):
    """-> canonical AST or None. ProverQA: canonical(parse(.)); FOLIO: folio_formula (the frozen normaliser), parsed back."""
    if not isinstance(text, str):
        return None
    try:
        if b == "folio":
            return F.canonical(F.parse(F.folio_formula(text)))
        return F.canonical(F.parse(text))
    except F.Failure:
        return None


# ---------------------------------------------------------------------------------------------------------------- formulas
def walk(node):
    """AST nodes in traversal order (pre-order, left before right)."""
    yield node
    op = node[0]
    if op == "atom":
        return
    if op in ("all", "ex"):
        yield from walk(node[2])
    elif op == "not":
        yield from walk(node[1])
    else:
        yield from walk(node[1])
        yield from walk(node[2])


def skeleton(node):
    """Canonical AST with predicates P1.., constants c1.., variables v1.. renamed in order of first occurrence."""
    preds, consts, vars_ = {}, {}, {}

    def go(n):
        op = n[0]
        if op == "atom":
            p = preds.setdefault(n[1], f"P{len(preds) + 1}")
            args = tuple((k, consts.setdefault(v, f"c{len(consts) + 1}")) if k == "c"
                         else (k, vars_.setdefault(v, f"v{len(vars_) + 1}")) for k, v in n[2])
            return ("atom", p, args)
        if op in ("all", "ex"):
            v = vars_.setdefault(n[1], f"v{len(vars_) + 1}")
            return (op, v, go(n[2]))
        if op == "not":
            return ("not", go(n[1]))
        return (op, go(n[1]), go(n[2]))
    return go(node)


def strip_neg(node):
    op = node[0]
    if op == "atom":
        return node
    if op == "not":
        return strip_neg(node[1])
    if op in ("all", "ex"):
        return (op, node[1], strip_neg(node[2]))
    return (op, strip_neg(node[1]), strip_neg(node[2]))


def atoms(node):
    return [n for n in walk(node) if n[0] == "atom"]


def positions(gold, reader):
    """Two skeleton-equal formulas -> [(kind, gold name, reader name)] per atom position, kind 'p' (predicate, keyed with arity)
    or 'c' (constant), in traversal order."""
    out = []
    for ga, ra in zip(atoms(gold), atoms(reader)):
        out.append(("p", (ga[1], len(ga[2])), ra[1]))
        for (gk, gv), (_, rv) in zip(ga[2], ra[2]):
            if gk == "c":
                out.append(("c", gv, rv))
    return out


def quantifiers(node):
    return [n for n in walk(node) if n[0] in ("all", "ex")]


def shape(node):
    """PREREG §4.3, first match."""
    qs = quantifiers(node)
    ops = {n[0] for n in walk(node)}
    lit = lambda n: n[0] == "atom" or (n[0] == "not" and n[1][0] == "atom")  # noqa: E731
    if "ex" in ops:
        return "existential"
    if len(qs) >= 2 or (qs and any(len(a[2]) >= 2 for a in atoms(node))):
        return "multi"
    if "all" in ops and "iff" in ops:
        return "univ-biconditional"
    if "all" in ops and ({"or", "xor"} & ops):
        return "univ-disj-or-xor"
    if node[0] == "all" and node[2][0] == "imp":
        ante, cons = node[2][1], node[2][2]
        if any(n[0] == "and" for n in walk(ante)):
            return "univ-conj-antecedent"
        if ante[0] == "atom" and lit(cons):
            return "univ-simple"
    if not qs:
        return "ground-literal" if lit(node) else "ground-compound"
    return "other"


_PLURAL = ("aren't", "weren't", "haven't", "don't", "are", "were", "have", "do")
_SINGULAR = ("isn't", "wasn't", "hasn't", "doesn't", "is", "was", "has", "does")
_VERB = re.compile(r"(?<![A-Za-z'])(" + "|".join(re.escape(w) for w in _PLURAL + _SINGULAR) + r")(?![A-Za-z'])", re.I)


def verb_number(sentence):
    """First finite form of be/have/do (whole word, case-insensitive) -> 'plural' | 'singular' | 'unmarked'."""
    m = _VERB.search(sentence.replace("’", "'"))
    if not m:
        return "unmarked"
    return "plural" if m.group(1).lower() in _PLURAL else "singular"


def surface(sentence, gold):
    """PREREG §4.2, first match."""
    if not quantifiers(gold):
        return "fact"
    if gold[0] == "ex":
        return "existential"
    if gold[0] == "all":
        return "univ-" + verb_number(sentence)
    return "other"


FIRST_WORDS = ("all", "every", "each", "any", "anyone", "everyone", "no", "if", "some")


def first_word(sentence):
    m = re.match(r"\s*([A-Za-z]+)", sentence)
    w = m.group(1).lower() if m else ""
    return w if w in FIRST_WORDS else "other"


def disagrees(sentence, surf):
    """§4.2 beside: a plural quantifier word with univ-singular, or a singular one with univ-plural."""
    w = first_word(sentence)
    return (w == "all" and surf == "univ-singular") or (w in ("every", "each", "any", "anyone", "everyone")
                                                       and surf == "univ-plural")


# ---------------------------------------------------------------------------------------------------------------- naming kinds
_FUNC = {"is", "are", "a", "an", "the", "be", "been", "being"}
_NEG = {"not", "non", "no"}


def _lemma(tok):
    if tok.endswith("ies") and len(tok) > 3:
        return tok[:-3] + "y"
    for suf in ("es", "s", "ed", "ing"):
        if tok.endswith(suf) and len(tok) > len(suf):
            return tok[: -len(suf)]
    return tok


def naming_kind(a, b):
    """PREREG §4.1 step 5, first match, on canonical names split at '_'."""
    ta, tb = [t for t in a.split("_") if t], [t for t in b.split("_") if t]
    if [t for t in ta if t not in _FUNC] == [t for t in tb if t not in _FUNC]:
        return "function-word"
    if [_lemma(t) for t in ta] == [_lemma(t) for t in tb]:
        return "inflection"
    if [t for t in ta if t not in _NEG] == [t for t in tb if t not in _NEG]:
        return "negation"
    sa, sb = set(ta), set(tb)
    if sa < sb or sb < sa:
        return "granularity"
    if not sa & sb:
        return "different-word"
    return "other"


# ---------------------------------------------------------------------------------------------------------------- one item
def merged(nodes):
    """Plural merge over the non-None nodes of one item, positions kept."""
    idx = [i for i, n in enumerate(nodes) if n is not None]
    out, _ = F.plural_merge([nodes[i] for i in idx])
    res = list(nodes)
    for i, n in zip(idx, out):
        res[i] = n
    return res


def name_map(pairs):
    """[(kind, gold key, reader name)] over the skeleton-equal lines -> {(kind, gold key): reader name} by majority; tie: the
    reader name equal to the gold name if tied, else the lexicographically first."""
    counts = defaultdict(Counter)
    for kind, g, r in pairs:
        counts[(kind, g)][r] += 1
    out = {}
    for key, c in counts.items():
        top = max(c.values())
        tied = sorted(n for n, v in c.items() if v == top)
        gname = key[1][0] if key[0] == "p" else key[1]
        out[key] = gname if gname in tied else tied[0]
    return out


def rename(gold, nmap):
    """Gold AST -> the same formula in the reader's vocabulary (names the map does not hold stay canonical gold names)."""
    def fp(p, arity):
        return nmap.get(("p", (p, arity)), p)

    def go(n):
        op = n[0]
        if op == "atom":
            args = tuple((k, nmap.get(("c", v), v)) if k == "c" else (k, v) for k, v in n[2])
            return ("atom", fp(n[1], len(n[2])), args)
        if op in ("all", "ex"):
            return (op, n[1], go(n[2]))
        if op == "not":
            return ("not", go(n[1]))
        return (op, go(n[1]), go(n[2]))
    return go(gold)


def classify_item(item, rows, golds, b):
    """item, its reader rows per line, gold FOL text per line (None = no gold) ->
    dict with per-line classes and what the repairs need. Lines = sentences + statement."""
    sents = item["sentences"] + [item["statement"]]
    g_nodes = [parse_gold(t, b) if t is not None else None for t in golds]
    g_nodes = merged(g_nodes)
    r_nodes = []
    for row in rows:
        try:
            r_nodes.append(F.canonical(F.parse(row["raw"])) if row["end"] != "runaway" else None)
        except F.Failure:
            r_nodes.append(None)
    r_nodes = merged(r_nodes)
    sk_equal = [g is not None and r is not None and skeleton(g) == skeleton(r) for g, r in zip(g_nodes, r_nodes)]
    pairs = [p for i, (g, r) in enumerate(zip(g_nodes, r_nodes)) if sk_equal[i] for p in positions(g, r)]
    nmap = name_map(pairs)
    lines = []
    for i, (s, row, gt, g, r) in enumerate(zip(sents, rows, golds, g_nodes, r_nodes)):
        rec = {"i": i, "statement": i == len(sents) - 1, "gold": "ok" if g is not None else
               ("no_gold" if gt is None else "gold_unparsed")}
        if g is not None:
            rec["surface"] = surface(s, g)
            rec["shape"] = shape(g)
            rec["first_word"] = first_word(s)
            rec["disagree"] = disagrees(s, rec["surface"])
        if row["end"] == "runaway":
            rec["fail"] = "runaway"
        elif r is None:
            rec["fail"] = "unparsed"
            try:
                F.parse(row["raw"])
            except F.Failure as e:
                rec["sub"] = re.sub(r"[^a-z ]", "", e.reason.lower()).split(" ")[0] or "other"
        elif g is None:
            rec["fail"] = None
        elif not sk_equal[i]:
            rec["fail"] = "structure"
            if skeleton(strip_neg(g)) == skeleton(strip_neg(r)):
                rec["sub"] = "polarity"
            elif len(atoms(g)) != len(atoms(r)):
                rec["sub"] = "granularity"
            else:
                rec["sub"] = "connective"
        else:
            dev = [(k, gk, rn) for k, gk, rn in positions(g, r) if nmap[(k, gk)] != rn]
            if any(k == "c" for k, _, _ in dev):
                rec["fail"] = "constant"
            elif dev:
                rec["fail"] = "naming"
                kinds = [naming_kind(rn, nmap[(k, gk)]) for k, gk, rn in dev]
                rec["sub"], rec["pair_kinds"] = kinds[0], kinds
            else:
                rec["fail"] = "clean"
        lines.append(rec)
    return {"lines": lines, "g_nodes": g_nodes, "r_nodes": r_nodes, "nmap": nmap,
            "merge": len(set(nmap.values())) < len(nmap)}


def repair(info, L):
    """PREREG §5: lines in L get the gold formula in the reader's vocabulary; decide again -> {'label', 'failure'}."""
    kept = [rec["fail"] for i, rec in enumerate(info["lines"]) if i not in L]
    for cls in ("runaway", "unparsed"):      # the scorer's order: runaway over all lines first, then parsing
        if cls in kept:
            return {"label": None, "failure": cls}
    nodes = [rename(info["g_nodes"][i], info["nmap"]) if i in L else info["r_nodes"][i] for i in range(len(info["lines"]))]
    try:
        return {"label": F.decide_ast(nodes[:-1], nodes[-1]), "failure": None}
    except F.Failure as e:
        return {"label": None, "failure": e.cls}


def repair_sets(info):
    """name -> set of line indices, per PREREG §5 (classes of not-clean lines; 'all' = every line)."""
    ls = info["lines"]
    sets = {"all": set(range(len(ls)))}
    for s in SURFACES:
        sets[f"surface:{s}"] = {r["i"] for r in ls if r.get("surface") == s and r["fail"] != "clean"}
    for f in FAILS[:-1]:
        sets[f"fail:{f}"] = {r["i"] for r in ls if r["fail"] == f}
    for sh in SHAPES:
        sets[f"shape:{sh}"] = {r["i"] for r in ls if r.get("shape") == sh and r["fail"] != "clean"}
    return sets


# ---------------------------------------------------------------------------------------------------------------- statistics
def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def verdict(eligible, n_items, wrong, rec, plural_rate, singular_rate, n_plural, n_singular):
    """PREREG §6 table, first matching row. rec: {surface class: recovered, 'all': recovered}."""
    others = [rec[s] for s in SURFACES if s != "univ-plural"]
    f1 = rec["univ-plural"] <= max(others)
    f2_decided = n_plural >= FLOOR_LINES and n_singular >= FLOOR_LINES
    f2 = f2_decided and plural_rate <= singular_rate
    share = rec["univ-plural"] / rec["all"] if rec["all"] else 0.0
    if eligible < FLOOR_ELIGIBLE * n_items or wrong < FLOOR_WRONG:
        v, row = "NOT TESTABLE", 1
    elif f1:
        v, row = "FALSIFIED", 2
    elif not f2_decided:
        v, row = "NOT TESTABLE", 3
    elif f2:
        v, row = "FALSIFIED", 4
    elif share >= 0.5:
        v, row = "SUPPORTED", 5
    else:
        v, row = "PARTLY", 6
    return {"verdict": v, "row": row, "F1": f1, "F2": f2 if f2_decided else "undecided", "share": share}


# ---------------------------------------------------------------------------------------------------------------- the runs
def scorer_results(data, b, arm, seed):
    items, gold = load_items(data, b)
    return S.score_reader(items, gold, load_fol(data, arm, seed))


def step0(data, out):
    ref = json.loads((data / PATHS["score"]).read_text(encoding="utf-8"))["arms"]
    import clingo
    rep = {"cells": {}, "pass": True, "interpreter": sys.executable, "sys_version": sys.version,
           "clingo_version": clingo.__version__}
    for arm, seed in RUNS:
        for b in BENCHES:
            items, gold = load_items(data, b)
            res = S.score_reader(items, gold, load_fol(data, arm, seed))
            mine = S.summarize(res, gold) if res is not None else None
            same = mine == ref[arm][b][str(seed)]
            rep["cells"][f"{arm} s{seed} {b}"] = {"reproduced": same, "correct": mine["correct"] if mine else None}
            rep["pass"] &= same
    (out / "step0.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def analyse_run(data, b, arm, seed, golds_by_id, items, gold):
    fol = load_fol(data, arm, seed)
    r0 = {x["id"]: x for x in S.score_reader(items, gold, fol)}
    per_item, line_rows = [], []
    for it in items:
        golds = golds_by_id[it["id"]]
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        info = classify_item(it, rows, golds, b)
        gl = [r["gold"] for r in info["lines"]]
        rec = {"id": it["id"], "gold_label": gold[it["id"]], "r0_correct": r0[it["id"]]["correct"],
               "r0_pred": r0[it["id"]]["pred"], "r0_failure": r0[it["id"]]["failure"]}
        if "no_gold" in gl:
            rec["eligible"], rec["reason"] = False, "no_gold"
        elif "gold_unparsed" in gl:
            rec["eligible"], rec["reason"] = False, "gold_unparsed"
        else:
            try:
                oracle = F.decide_ast(info["g_nodes"][:-1], info["g_nodes"][-1])
            except F.Failure as e:
                oracle = f"failure:{e.cls}"
            rec["eligible"] = oracle == gold[it["id"]]
            rec["reason"] = None if rec["eligible"] else "oracle_differs"
        if rec["eligible"]:
            rec["merge"] = info["merge"]
            rec["classes"] = sorted({r["surface"] for r in info["lines"] if r["fail"] != "clean"})
            if not rec["r0_correct"]:
                none = repair(info, set())
                rec["none_consistent"] = (none["label"] == rec["r0_pred"] and none["failure"] == rec["r0_failure"])
                rec["recovered"] = {}
                if rec["none_consistent"]:
                    for name, L in repair_sets(info).items():
                        rec["recovered"][name] = bool(L) and repair(info, L)["label"] == gold[it["id"]]
            for r in info["lines"]:
                line_rows.append({"id": it["id"], **{k: v for k, v in r.items()}})
        per_item.append(rec)
    return per_item, line_rows


def summarize_run(per_item, line_rows, n_items):
    elig = [x for x in per_item if x["eligible"]]
    wrong = [x for x in elig if not x["r0_correct"] and x.get("none_consistent")]
    rec = {name: sum(x["recovered"].get(name, False) for x in wrong)
           for name in ["all"] + [f"surface:{s}" for s in SURFACES] + [f"fail:{f}" for f in FAILS[:-1]]
           + [f"shape:{s}" for s in SHAPES]}
    lines = line_rows
    rate = {}
    for s in SURFACES:
        ls = [r for r in lines if r.get("surface") == s]
        k = sum(r["fail"] != "clean" for r in ls)
        rate[s] = {"lines": len(ls), "broken": k, "rate": k / len(ls) if ls else 0.0, "wilson95": wilson(k, len(ls))}
    surf_rec = {s: rec[f"surface:{s}"] for s in SURFACES}
    surf_rec["all"] = rec["all"]
    v = verdict(len(elig), n_items, len(wrong), surf_rec, rate["univ-plural"]["rate"], rate["univ-singular"]["rate"],
                rate["univ-plural"]["lines"], rate["univ-singular"]["lines"])
    one = [x for x in wrong if len(x["classes"]) == 1]
    overlap = {"one_class": len(one), "two_or_more": sum(len(x["classes"]) >= 2 for x in wrong),
               "none": sum(len(x["classes"]) == 0 for x in wrong),
               "univ_plural_recovered_in_one_class": sum(x["recovered"].get("surface:univ-plural", False) for x in one)}
    cross = Counter(f"{r['fail']} | {r.get('surface')} | {r.get('shape')}" for r in lines)
    return {
        "items": n_items, "eligible": len(elig),
        "not_eligible": dict(Counter(x["reason"] for x in per_item if not x["eligible"])),
        "wrong_eligible": len(wrong),
        "none_inconsistent": sum(1 for x in elig if not x["r0_correct"] and not x.get("none_consistent")),
        "merge_items": sum(bool(x.get("merge")) for x in elig),
        "recovered": rec, "break_rate": rate, "decision": v, "overlap": overlap,
        "fail_counts": dict(Counter(r["fail"] for r in lines)),
        "fail_sub": dict(Counter(f"{r['fail']}:{r['sub']}" for r in lines if "sub" in r)),
        "naming_pair_kinds": dict(Counter(k for r in lines for k in r.get("pair_kinds", []))),
        "surface_counts": dict(Counter(r.get("surface") for r in lines)),
        "shape_counts": dict(Counter(r.get("shape") for r in lines)),
        "first_word_by_surface": dict(Counter(f"{r.get('first_word')} | {r.get('surface')}" for r in lines
                                              if str(r.get("surface", "")).startswith("univ"))),
        "first_word_verb_disagree": sum(bool(r.get("disagree")) for r in lines),
        "fail_x_surface_x_shape": dict(sorted(cross.items())),
    }


def statement_absent(items, fol):
    """RESULT_Z18 §5.4 beside: parsed items whose statement has a predicate absent from the context (reader, merged)."""
    n = absent = 0
    for it in items:
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        try:
            nodes = [F.canonical(F.parse(r["raw"])) for r in rows]
        except F.Failure:
            continue
        nodes, _ = F.plural_merge(nodes)
        n += 1
        ctx = set().union(*(F.predicates(x) for x in nodes[:-1])) if len(nodes) > 1 else set()
        absent += bool(F.predicates(nodes[-1]) - ctx)
    return {"parsed_items": n, "statement_predicate_absent": absent}


def training_forms(data):
    """§6 beside: training sentences whose target has an outer ∀, by the §4.2 verb rule."""
    c = Counter()
    for r in S.load_jsonl(data / PATHS["r_train"]):
        user, target = r["messages"][0]["content"], r["messages"][1]["content"]
        sent = user.split("Sentence: ", 1)[-1]
        try:
            node = F.canonical(F.parse(target))
        except F.Failure:
            c["target_unparsed"] += 1
            continue
        c[surface(sent, node)] += 1
    return dict(c)


def count(data, out):
    s0 = out / "step0.json"
    if not s0.exists() or not json.loads(s0.read_text(encoding="utf-8"))["pass"]:
        print("step0 has not passed; nothing counted", file=sys.stderr)
        return 1
    rep = {"primary": f"{PRIMARY[0]} s{PRIMARY[1]}", "benches": {}, "training_forms": training_forms(data)}
    prep = {}
    for b in BENCHES:
        items, gold = load_items(data, b)
        src = gold_records(data, b)
        golds_by_id, rule2 = {}, 0
        for it in items:
            pairs, concl = src[it["id"]] if it["id"] in src else ([], None)
            g, k = gold_lines(it, pairs, concl)
            golds_by_id[it["id"]], rule2 = g, rule2 + k
        rep["benches"][b] = {"alignment_rule2_matches": rule2, "runs": {}}
        prep[b] = (items, gold, golds_by_id)
    # ADD1: the deciding run (R1.7 s3) of both benchmarks first; any empty-repair mismatch there stops everything
    order = [(b, PRIMARY) for b in BENCHES] + [(b, r) for b in BENCHES for r in RUNS if r != PRIMARY]
    for b, (arm, seed) in order:
        items, gold, golds_by_id = prep[b]
        per_item, line_rows = analyse_run(data, b, arm, seed, golds_by_id, items, gold)
        summ = summarize_run(per_item, line_rows, len(items))
        if (arm, seed) == PRIMARY and summ["none_inconsistent"]:
            stop = {"stopped": "ADD1: empty-repair mismatch on the deciding run", "bench": b, "run": f"{arm} s{seed}",
                    "mismatches": summ["none_inconsistent"]}
            (out / "stop.json").write_text(json.dumps(stop, indent=2), encoding="utf-8")
            print(json.dumps(stop), file=sys.stderr)
            return 1
        summ["statement_absent"] = statement_absent(items, load_fol(data, arm, seed))
        rep["benches"][b]["runs"][f"{arm} s{seed}"] = summ
        with open(out / f"items_{b}_{arm}_s{seed}.jsonl", "w", encoding="utf-8") as f:
            for x in per_item:
                f.write(json.dumps(x, sort_keys=True) + "\n")
        with open(out / f"lines_{b}_{arm}_s{seed}.jsonl", "w", encoding="utf-8") as f:
            for x in line_rows:
                f.write(json.dumps(x, sort_keys=True) + "\n")
    for b in BENCHES:
        runs = rep["benches"][b]["runs"]
        p = runs[f"{PRIMARY[0]} s{PRIMARY[1]}"]["decision"]["verdict"]
        same = all(runs[f"R1.7 s{s}"]["decision"]["verdict"] == p for s in (1, 2))
        rep["benches"][b]["verdict"] = {"primary": p, "robustness": "stable over seeds" if same else "seed-dependent"}
    (out / "counts.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({b: rep["benches"][b]["verdict"] for b in BENCHES}, indent=1))
    return 0


def sample(data, out):
    """§8: 20 eligible lines per benchmark of R1.7 s3, drawn by code; ids and line indices only."""
    res = {}
    for b in BENCHES:
        path = out / f"lines_{b}_{PRIMARY[0]}_s{PRIMARY[1]}.jsonl"
        elig = {x["id"] for x in S.load_jsonl(out / f"items_{b}_{PRIMARY[0]}_s{PRIMARY[1]}.jsonl") if x["eligible"]}
        keys = sorted((x["id"], x["i"]) for x in S.load_jsonl(path) if x["id"] in elig)
        res[b] = random.Random(SAMPLE_SEED).sample(keys, min(20, len(keys)))
    (out / "sample.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


def main(argv):
    if len(argv) != 3 or argv[0] not in ("step0", "count", "sample"):
        print(__doc__, file=sys.stderr)
        return 2
    data, out = Path(argv[1]), Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if argv[0] == "step0":
        rep = step0(data, out)
        print(json.dumps({"pass": rep["pass"]}))
        return 0 if rep["pass"] else 1
    return count(data, out) if argv[0] == "count" else sample(data, out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
