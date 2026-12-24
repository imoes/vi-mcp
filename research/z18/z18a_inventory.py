"""Z18 A1 development: error inventory by code on ProverQA-hard only (reader line vs aligned gold line). Counts only, no text.

usage: z18a_inventory.py DATA_DIR ARM SEED

Population: items decided wrong by the frozen scorer whose every line has a parsed gold line (the Z18c eligibility rule without the
oracle condition) and whose gold reproduces the label. Per line pair (reader, gold), all canonical, flags (not exclusive):
  fact_to_universal   gold has no quantifier, the reader line has one
  wrong_constant      both lines have constants and the sets differ (after s-stemming of names)
  xor_or_swap         gold has more ⊕ than the reader and the reader has more ∨ than gold, or the reverse
  dropped_conjunct    the reader line has fewer atoms than the gold line
  dropped_arg_or_mod  both lines have exactly one atom; the reader predicate's stemmed tokens (plus a folded constant object) are a
                      strict subset of the gold predicate's stemmed tokens
  decomposed          both lines have one atom; the reader atom is two-place with a constant object whose fold equals gold's tokens
  other_name          both lines have one atom, none of the above, and the stemmed token sets differ
  polarity            both lines have one atom and exactly one of them is negated
  equal               the canonical texts are equal after the v1 normaliser
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F          # noqa: E402
import z18a_norm as N        # noqa: E402
import z18c_breaks as B      # noqa: E402

FLAGS = ("fact_to_universal", "wrong_constant", "xor_or_swap", "dropped_conjunct", "dropped_arg_or_mod", "decomposed",
         "other_name", "polarity", "equal")


def ops(node, acc):
    op = node[0]
    acc[op] += 1
    if op == "atom":
        return acc
    if op in ("all", "ex"):
        return ops(node[2], acc)
    if op == "not":
        return ops(node[1], acc)
    ops(node[1], acc)
    return ops(node[2], acc)


def atoms(node):
    return N._atoms(node, [])


def consts(node):
    return {N.stem_name(v) for a in atoms(node) for k, v in a[2] if k == "c"}


def toks(name):
    return set(N.stem_name(name).split("_"))


def literal(node):
    """-> (negated, atom) if the line is a single possibly negated atom, else None."""
    neg = False
    while node[0] == "not":
        neg, node = not neg, node[1]
    return (neg, node) if node[0] == "atom" else None


def flags(r, g):
    out = set()
    orr, og = ops(r, Counter()), ops(g, Counter())
    if not (og["all"] or og["ex"]) and (orr["all"] or orr["ex"]):
        out.add("fact_to_universal")
    cr, cg = consts(r), consts(g)
    if cr and cg and cr != cg:
        out.add("wrong_constant")
    if (og["xor"] > orr["xor"] and orr["or"] > og["or"]) or (orr["xor"] > og["xor"] and og["or"] > orr["or"]):
        out.add("xor_or_swap")
    if orr["atom"] < og["atom"]:
        out.add("dropped_conjunct")
    lr, lg = literal(r), literal(g)
    if lr and lg:
        (nr, ar), (ng, ag) = lr, lg
        if nr != ng:
            out.add("polarity")
        tr, tg = toks(ar[1]), toks(ag[1])
        if len(ar[2]) == 2 and ar[2][1][0] == "c":
            folded = tr | toks(ar[2][1][1])
            if folded == tg:
                out.add("decomposed")
            elif folded < tg:
                out.add("dropped_arg_or_mod")
            elif folded != tg:
                out.add("other_name")
        elif tr < tg:
            out.add("dropped_arg_or_mod")
        elif tr != tg:
            out.add("other_name")
    rn, _ = N.normalise([r, g])
    if F.to_text(rn[0]) == F.to_text(rn[1]):
        out.add("equal")
    return out


def main(argv):
    data, arm, seed = Path(argv[0]), argv[1], int(argv[2])
    items, gold = B.load_items(data, "proverh")
    fol = B.load_fol(data, arm, seed)
    recs = B.gold_records(data, "proverh")
    line_c, item_c, n_lines, n_items = Counter(), Counter(), 0, 0
    excluded = Counter()
    for it in items:
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        if any(r["end"] == "runaway" for r in rows):
            excluded["runaway"] += 1
            continue
        lines = [r["raw"] for r in rows]
        res = F.decide(lines[:-1], lines[-1])
        if res["failure"] is not None:
            excluded["reader_failure"] += 1
            continue
        if res["label"] == gold[it["id"]]:
            continue
        pairs, stmt = recs[it["id"]]
        glines, _ = B.gold_lines(it, pairs, stmt)
        gn = [B.parse_gold(x, "proverh") if isinstance(x, str) else None for x in glines]
        if any(x is None for x in gn):
            excluded["gold_missing"] += 1
            continue
        if F.decide_ast(gn[:-1], gn[-1]) != gold[it["id"]]:
            excluded["gold_oracle_differs"] += 1
            continue
        try:
            rn = [F.canonical(F.parse(x)) for x in lines]
        except F.Failure:
            excluded["reader_unparsed"] += 1
            continue
        n_items += 1
        seen = set()
        for r, g in zip(rn, gn):
            n_lines += 1
            fl = flags(r, g)
            for f in fl:
                line_c[f] += 1
            seen |= fl - {"equal"}
        for f in seen:
            item_c[f] += 1
    out = {"run": f"{arm} s{seed}", "items_decided_wrong_with_gold": n_items, "lines": n_lines, "excluded": dict(excluded),
           "lines_flagged": {f: line_c[f] for f in FLAGS},
           "line_share": {f: round(line_c[f] / n_lines, 4) if n_lines else None for f in FLAGS},
           "items_with_flag": {f: item_c[f] for f in FLAGS if f != "equal"},
           "item_share": {f: round(item_c[f] / n_items, 4) if n_items else None for f in FLAGS if f != "equal"}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])


def cooccurrence(data, arm, seed):
    """Per decided-wrong item with gold (the inventory population): how many distinct flag classes (without 'equal') it carries."""
    items, gold = B.load_items(data, "proverh")
    fol = B.load_fol(data, arm, seed)
    recs = B.gold_records(data, "proverh")
    dist = Counter()
    for it in items:
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        if any(r["end"] == "runaway" for r in rows):
            continue
        lines = [r["raw"] for r in rows]
        res = F.decide(lines[:-1], lines[-1])
        if res["failure"] is not None or res["label"] == gold[it["id"]]:
            continue
        pairs, stmt = recs[it["id"]]
        glines, _ = B.gold_lines(it, pairs, stmt)
        gn = [B.parse_gold(x, "proverh") if isinstance(x, str) else None for x in glines]
        if any(x is None for x in gn) or F.decide_ast(gn[:-1], gn[-1]) != gold[it["id"]]:
            continue
        try:
            rn = [F.canonical(F.parse(x)) for x in lines]
        except F.Failure:
            continue
        seen = set()
        for r, g in zip(rn, gn):
            seen |= flags(r, g) - {"equal"}
        dist[len(seen)] += 1
    return dict(sorted(dist.items()))
