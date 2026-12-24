"""Z18 exploratory counts (NOT preregistered). Run only after the coordinator's GO for reading the scored outputs.

usage: z18_explore.py preds   ITEMS_DIR OUTS_DIR   predicted label x gold label per reader arm, seed, bench
       z18_explore.py pw      ITEMS_DIR OUTS_DIR   the T-PW items the clingo label gets wrong: same items in every run?
       z18_explore.py overlap ITEMS_DIR OUTS_DIR   symbol overlap between the statement's formula and the context formulas
       z18_explore.py chain   ITEMS_DIR OUTS_DIR   does the statement's predicate connect to the facts through implications?
       z18_explore.py train_overlap ITEMS_DIR OUTS_DIR   test sentences that occur verbatim among the reader training sentences
       z18_explore.py sample  ITEMS_DIR OUTS_DIR   RESULT §5.5: ids of 20 not-connected ProntoQA items (R1.7 s3, fixed seed)
       z18_explore.py breaks  ITEMS_DIR OUTS_DIR   RESULT §5.5: name deviations in those 20 items, by the fixed categories (a)-(f)
       z18_explore.py breaks_d_first ITEMS_DIR OUTS_DIR   the same with (d) spelling checked before (a) English word

Prints counts only: no sentence, formula or symbol text. Uses the frozen scorer's own functions (z18_score.score_reader,
z18_fol.parse/canonical/plural_merge) so the labels are exactly the scored ones.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F     # noqa: E402
import z18_score as S   # noqa: E402

READERS = ("R1.7", "R0.6")


def load(items_dir, outs_dir):
    items = {b: S.load_jsonl(Path(items_dir) / f"items_{b}.jsonl") for b in S.BENCHES}
    gold = {b: {g["id"]: g["gold"] for g in S.load_jsonl(Path(items_dir) / f"gold_{b}.jsonl")} for b in S.BENCHES}
    fols = {}
    for arm in READERS:
        for seed in S.SEEDS:
            fols[(arm, seed)] = {r["key"]: r for r in S.load_jsonl(Path(outs_dir) / f"fol_{arm}_s{seed}.jsonl")}
    return items, gold, fols


def preds(items, gold, fols):
    out = {}
    for (arm, seed), fol in fols.items():
        for b in S.BENCHES:
            res = S.score_reader(items[b], gold[b], fol)
            c = Counter((gold[b][x["id"]], x["pred"] if x["pred"] else f"fail:{x['failure']}") for x in res)
            out[f"{arm} s{seed} {b}"] = {f"gold {g} -> {p}": n for (g, p), n in sorted(c.items())}
            out[f"{arm} s{seed} {b}"]["pred_totals"] = dict(sorted(Counter(p for (_, p), n in c.items() for _ in range(n)).items()))
    return out


def pw(items, gold, fols):
    wrong = {}
    classes = {}
    for (arm, seed), fol in fols.items():
        res = S.score_reader(items["pw"], gold["pw"], fol)
        wrong[(arm, seed)] = {x["id"] for x in res if not x["correct"]}
        classes[f"{arm} s{seed}"] = dict(Counter(
            f"gold {gold['pw'][x['id']]} -> {x['pred'] or 'fail:' + str(x['failure'])}" for x in res if not x["correct"]))
    sets = list(wrong.values())
    same = all(s == sets[0] for s in sets)
    # how many T-PW sentence lines are byte-identical across all six reader runs
    keys = sorted({s for it in items["pw"] for s in it["sentences"] + [it["statement"]]})
    ident = sum(1 for k in keys if len({fols[r][k]["raw"] for r in fols}) == 1)
    return {"wrong_per_run": {f"{a} s{s}": len(v) for (a, s), v in wrong.items()},
            "same_wrong_items_in_all_runs": same, "union_of_wrong_items": len(set().union(*sets)),
            "wrong_classes": classes, "pw_sentence_lines": len(keys), "lines_identical_in_all_6_runs": ident}


def symbols(raw):
    """-> (set of (predicate, arity), set of constants) after canonical names; None if the line does not parse."""
    try:
        node = F.canonical(F.parse(raw))
    except F.Failure:
        return None
    return node


def overlap(items, gold, fols):
    out = {}
    for (arm, seed), fol in fols.items():
        for b in S.BENCHES:
            res = {x["id"]: x for x in S.score_reader(items[b], gold[b], fol)}
            n = full_pred = full_name = full_const = unparsed = 0
            share_sum = 0.0
            by_outcome = Counter()
            for it in items[b]:
                lines = [fol[s]["raw"] for s in it["sentences"]]
                ctx = [symbols(x) for x in lines]
                st = symbols(fol[it["statement"]]["raw"])
                if st is None or any(c is None for c in ctx):
                    unparsed += 1
                    continue
                nodes, _ = F.plural_merge(ctx + [st])
                ctx_nodes, st_node = nodes[:-1], nodes[-1]
                cp, cc = set(), set()
                for c in ctx_nodes:
                    F.predicates(c, cp)
                    F.constants(c, cc)
                sp, sc = F.predicates(st_node), F.constants(st_node)
                n += 1
                hit = sum(1 for p in sp if p in cp)
                share_sum += hit / len(sp) if sp else 1.0
                fp = all(p in cp for p in sp)
                full_pred += fp
                full_name += all(p[0] in {q[0] for q in cp} for p in sp)
                full_const += all(c in cc for c in sc)
                r = res[it["id"]]
                outcome = "correct" if r["correct"] else ("pred " + str(r["pred"]) if r["pred"] else "fail")
                by_outcome[("all_statement_predicates_in_context" if fp else "some_statement_predicate_missing", outcome)] += 1
            out[f"{arm} s{seed} {b}"] = {
                "items_parsed": n, "items_with_an_unparsed_line": unparsed,
                "mean_share_of_statement_predicates_in_context": round(share_sum / n, 4) if n else None,
                "items_all_statement_predicates_in_context": full_pred,
                "items_all_statement_predicate_names_in_context_any_arity": full_name,
                "items_all_statement_constants_in_context": full_const,
                "by_overlap_and_outcome": {f"{a} | {o}": v for (a, o), v in sorted(by_outcome.items())}}
    return out


def _edges(node, acc):
    """Implication edges between predicate names: every predicate of an antecedent -> every predicate of its consequent
    (both ways for ↔). Quantifiers and negation are looked through; this is a name graph, not a proof."""
    op = node[0]
    if op == "atom":
        return
    if op in ("all", "ex"):
        _edges(node[2], acc)
    elif op == "not":
        _edges(node[1], acc)
    else:
        if op in ("imp", "iff"):
            a = {p for p, _ in F.predicates(node[1])}
            b = {p for p, _ in F.predicates(node[2])}
            acc.update((x, y) for x in a for y in b)
            if op == "iff":
                acc.update((y, x) for x in a for y in b)
        _edges(node[1], acc)
        _edges(node[2], acc)


def _reach(start, edges, undirected=False):
    adj = {}
    for x, y in edges:
        adj.setdefault(x, set()).add(y)
        if undirected:
            adj.setdefault(y, set()).add(x)
    seen, todo = set(start), list(start)
    while todo:
        for y in adj.get(todo.pop(), ()):
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return seen


def _has_imp(node):
    op = node[0]
    if op == "atom":
        return False
    if op in ("all", "ex"):
        return _has_imp(node[2])
    if op == "not":
        return _has_imp(node[1])
    return op in ("imp", "iff") or _has_imp(node[1]) or _has_imp(node[2])


def _lev(a, b):
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def _stem(name):
    s = name
    for pre in ("is_", "are_", "a_", "an_"):
        if s.startswith(pre):
            s = s[len(pre):]
    s = s.replace("_", "")
    if s.endswith("ies"):
        s = s[:-3] + "y"
    elif s.endswith("es"):
        s = s[:-2]
    elif s.endswith("s"):
        s = s[:-1]
    return s


def chain(items, gold, fols):
    """Does the statement's predicate connect to the facts about its constant through the context's implications?
    start = predicates of context formulas that mention a constant of the statement; reach = forward along implication
    edges, and undirected (contraposition allowed). orphan = a context predicate in exactly one context formula and not in
    the statement (in a connected chain, an intermediate predicate occurs at least twice)."""
    out = {}
    for (arm, seed), fol in fols.items():
        for b in S.BENCHES:
            res = {x["id"]: x for x in S.score_reader(items[b], gold[b], fol)}
            c = Counter()
            orphan_share = []
            for it in items[b]:
                ctx = [symbols(fol[s]["raw"]) for s in it["sentences"]]
                st = symbols(fol[it["statement"]]["raw"])
                if st is None or any(x is None for x in ctx):
                    c["items_with_an_unparsed_line"] += 1
                    continue
                nodes, _ = F.plural_merge(ctx + [st])
                ctx_nodes, st_node = nodes[:-1], nodes[-1]
                consts = F.constants(st_node)
                start, edges, occ = set(), set(), Counter()
                for n in ctx_nodes:
                    names = {p for p, _ in F.predicates(n)}
                    occ.update(names)
                    if F.constants(n) & consts:
                        start |= names
                    _edges(n, edges)
                goal = {p for p, _ in F.predicates(st_node)}
                fwd = goal <= _reach(start, edges)
                und = goal <= _reach(start, edges, undirected=True)
                orphans = [p for p, k in occ.items() if k == 1 and p not in goal]
                orphan_share.append(len(orphans) / len(occ) if occ else 0.0)
                # an orphan that equals another predicate of the item under a looser stem (no underscores, ies->y,
                # trailing es/s dropped, a leading "is_"/"are_"/"a_"/"an_" dropped) points to a spelling drift
                cc = set()
                for n in ctx_nodes:
                    F.constants(n, cc)
                c["context_constants_total"] += len(cc)
                c["context_formulas"] += len(ctx_nodes)
                c["context_formulas_with_a_quantifier"] += sum(1 for n in ctx_nodes if F.quantifiers(n))
                c["context_formulas_with_an_implication"] += sum(1 for n in ctx_nodes if _has_imp(n))
                stems = Counter(_stem(p) for p in set(occ) | goal)
                c["orphans"] += len(orphans)
                c["orphans_matching_another_predicate_by_loose_stem"] += sum(1 for p in orphans if stems[_stem(p)] > 1)
                others = set(occ) | goal
                c["orphans_within_edit_distance_2_of_another_predicate"] += sum(
                    1 for p in orphans if any(q != p and _lev(_stem(p), _stem(q)) <= 2 for q in others))
                r = res[it["id"]]
                outcome = "correct" if r["correct"] else ("pred " + str(r["pred"]) if r["pred"] else "fail")
                c["items_parsed"] += 1
                c["goal_reached_forward"] += fwd
                c["goal_reached_undirected"] += und
                c[f"{'connected' if und else 'not_connected'} | {outcome}"] += 1
            row = dict(sorted(c.items()))
            row["mean_orphan_predicate_share"] = round(sum(orphan_share) / len(orphan_share), 4) if orphan_share else None
            out[f"{arm} s{seed} {b}"] = row
    return out


def train_overlap(items, gold, fols, items_dir):
    """How many distinct test sentences (context sentences and statements) occur verbatim as a reader training sentence
    (r_train.jsonl in ITEMS_DIR, user message after z18_data.R_PROMPT), and for those, whether each reader run's raw output
    equals the training target formula byte for byte."""
    import z18_data as D
    head = D.R_PROMPT.split("{}")[0]
    target = {}
    for r in S.load_jsonl(Path(items_dir) / "r_train.jsonl"):
        user, assistant = r["messages"][0]["content"], r["messages"][1]["content"]
        target[user[len(head):] if user.startswith(head) else user] = assistant
    out = {"training_sentences": len(target)}
    forms = Counter()
    for sent in target:
        w = sent.split()
        if not w:
            continue
        first = w[0].lower()
        if first in ("each", "every", "all"):
            forms["each/every/all X"] += 1
        elif len(w) > 1 and w[1].lower() == "are" and first.endswith("s"):
            forms["plural Xs are"] += 1
        else:
            forms["other"] += 1
    out["training_sentence_forms"] = dict(sorted(forms.items()))
    for b in S.BENCHES:
        keys = sorted({s for it in items[b] for s in it["sentences"] + [it["statement"]]})
        seen = [k for k in keys if k in target]
        row = {"distinct_test_sentences": len(keys), "verbatim_in_training": len(seen)}
        for (arm, seed), fol in fols.items():
            row[f"{arm} s{seed} output_equals_training_target"] = sum(1 for k in seen if fol[k]["raw"].strip() == target[k].strip())
        out[b] = row
    return out


SAMPLE_SEED = 20261214
SAMPLE_RUN = ("R1.7", 3)   # the median seed on ProntoQA
SAMPLE_N = 20


def _connected_ids(items, fol, b):
    """ids of parsed items whose statement connects to the facts (the undirected test of chain())."""
    ok, bad = [], []
    for it in items[b]:
        ctx = [symbols(fol[s]["raw"]) for s in it["sentences"]]
        st = symbols(fol[it["statement"]]["raw"])
        if st is None or any(x is None for x in ctx):
            continue
        nodes, _ = F.plural_merge(ctx + [st])
        consts = F.constants(nodes[-1])
        start, edges = set(), set()
        for n in nodes[:-1]:
            if F.constants(n) & consts:
                start |= {p for p, _ in F.predicates(n)}
            _edges(n, edges)
        goal = {p for p, _ in F.predicates(nodes[-1])}
        (ok if goal <= _reach(start, edges, undirected=True) else bad).append(it["id"])
    return ok, bad


def sample(items, gold, fols):
    """RESULT §5.5: 20 not-connected ProntoQA items of R1.7 seed 3, drawn with a fixed seed. Prints ids only."""
    import random
    ok, bad = _connected_ids(items, fols[SAMPLE_RUN], "pronto")
    ids = sorted(random.Random(SAMPLE_SEED).sample(sorted(bad), SAMPLE_N))
    return {"run": f"{SAMPLE_RUN[0]} s{SAMPLE_RUN[1]}", "seed": SAMPLE_SEED, "connected": len(ok),
            "not_connected": len(bad), "sample_ids": ids}


DICT = Path("/usr/share/dict/american-english")   # sha256 9e66281f… on workstation (Ubuntu wamerican), fixed for §5.5
CATEGORY = re.compile(r"^[a-z]*pus(es)?$")


def _sentence_names(sentence):
    """Expected names from a ProntoQA sentence by fixed rules: invented category words (…pus/…puses, singular = drop 'es'),
    property adjectives after is/are [not] [a|an], constants = capitalised first word of 'Name is …'."""
    words = re.findall(r"[A-Za-z]+", sentence)
    low = [w.lower() for w in words]
    preds, consts, negated = [], [], "not" in low
    for i, w in enumerate(low):
        if CATEGORY.match(w):
            preds.append(w[:-2] if w.endswith("uses") else w)
        elif i > 0 and low[i - 1] in ("is", "are", "not") and w not in ("not", "a", "an"):
            preds.append(w)
    if words and words[0][0].isupper() and low[0] not in ("each", "every") and len(low) > 1 and low[1] == "is":
        consts.append(low[0])
        preds = [x for x in preds if x != low[0]]
    return preds, consts, negated


def _atoms(node, acc):
    op = node[0]
    if op == "atom":
        acc.append((node[1], tuple(v for k, v in node[2])))
    elif op in ("all", "ex"):
        _atoms(node[2], acc)
    elif op == "not":
        _atoms(node[1], acc)
    else:
        _atoms(node[1], acc)
        _atoms(node[2], acc)
    return acc


def breaks(items, gold, fols, d_first=False):
    """RESULT §5.5: every deviation of a formula's names from the names its sentence asks for, in the 20 sampled items,
    assigned by fixed rules in the order (c) negation folded, (e) wrong argument/constant, (a) a different real word,
    (b) compound/phrase, (d) plural or spelling variant, (f) other."""
    words = {w.strip().lower() for w in DICT.read_text(encoding="utf-8").splitlines()}
    fol = fols[SAMPLE_RUN]
    ids = set(sample(items, gold, fols)["sample_ids"])
    per_item, per_cat, examples = {}, Counter(), {}
    lines_total = lines_dev = 0
    by_form = Counter()
    for it in items["pronto"]:
        if it["id"] not in ids:
            continue
        cats = Counter()
        for s in it["sentences"] + [it["statement"]]:
            lines_total += 1
            exp_p, exp_c, neg = _sentence_names(s)
            try:
                node = F.canonical(F.parse(fol[s]["raw"]))
            except F.Failure:
                cats["unparsed"] += 1
                continue
            atoms = _atoms(node, [])
            got_p = [a[0] for a in atoms]
            got_c = {c for a in atoms for c in a[1]}
            missing = [e for e in exp_p if e not in got_p]
            extra = [g for g in got_p if g not in exp_p]
            dev = False
            for e in missing:
                dev = True
                if e in got_c:
                    cat = "e"
                    v = e
                elif extra:
                    v = extra.pop(0)
                    vs = v.replace("_", "")
                    spelling = _lev(vs, e) <= 3 or vs[:2] == e[:2]
                    if neg and ("non" in v or "not" in v):
                        cat = "c"
                    elif d_first and spelling and not ("_" in v and e in vs and len(vs) > len(e) + 2):
                        cat = "d"
                    elif v in words and v != e:
                        cat = "a"
                    elif "_" in v and e in vs and len(vs) > len(e) + 2:
                        cat = "b"
                    elif spelling:
                        cat = "d"
                    else:
                        cat = "f"
                else:
                    v, cat = "", "f"
                cats[cat] += 1
                examples.setdefault(cat, []).append(f"{it['id']}: {s!r} -> {fol[s]['raw']!r}")
            for e in exp_c:
                if e not in got_c:
                    dev = True
                    cats["e"] += 1
                    examples.setdefault("e", []).append(f"{it['id']}: {s!r} -> {fol[s]['raw']!r}")
            if any(len(a[1]) == 0 for a in atoms):
                dev = True
                cats["f"] += 1
                examples.setdefault("f", []).append(f"{it['id']}: {s!r} -> {fol[s]['raw']!r} (atom without argument)")
            lines_dev += dev
            first = s.split()[0].lower()
            form = "each/every X" if first in ("each", "every") else ("Name is" if exp_c else "plural Xs are")
            by_form[(form, dev)] += 1
        per_item[it["id"]] = dict(sorted(cats.items()))
        per_cat.update(cats)
    return {"run": f"{SAMPLE_RUN[0]} s{SAMPLE_RUN[1]}", "rule_order": "c, d, a, b, f" if d_first else "c, e, a, b, d, f",
            "dictionary": str(DICT), "lines": lines_total,
            "lines_with_a_deviation": lines_dev,
            "lines_by_form": {f"{f} | {'deviation' if d else 'clean'}": n for (f, d), n in sorted(by_form.items())},
            "per_category": dict(sorted(per_cat.items())),
            "items_with_category": {k: sum(1 for v in per_item.values() if v.get(k)) for k in sorted(per_cat)},
            "per_item": per_item, "examples_first_3": {k: v[:3] for k, v in sorted(examples.items())},
            "category_names": {"a": "a different real word", "b": "compound or phrase in the name",
                               "c": "negation folded into the name", "d": "plural/singular or spelling variant",
                               "e": "wrong argument or constant", "f": "other", "unparsed": "line did not parse"}}


def main(argv):
    cmd, items_dir, outs_dir = argv
    items, gold, fols = load(items_dir, outs_dir)
    fn = {"preds": preds, "pw": pw, "overlap": overlap, "chain": chain,
          "train_overlap": lambda i, g, f: train_overlap(i, g, f, items_dir),
          "sample": sample, "breaks": breaks,
          "breaks_d_first": lambda i, g, f: breaks(i, g, f, d_first=True)}[cmd]
    print(json.dumps(fn(items, gold, fols), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
