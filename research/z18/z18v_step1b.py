"""Z18 step 1b: base rates for the spurious_link tag of step 1 (coordinator request 2026-12-19T19:28Z).
EXPLORATORY, POST HOC, CHOSEN AFTER SEEING THE DATA, NOT A TEST. Descriptive only; every number here depends on gold.

Why: a multi-sentence unsatisfiable core needs interacting sentences, so "two core sentences share a W predicate" is nearly built
in. The informative half is "their gold lines share none". This script gives that half a base rate.

Groups (ProverQA-hard; the same tag code as step 1, z18v_step1.tags; the same gold alignment, z18c_breaks.gold_lines):
  W_cores        the 171 minimal cores of step 1 (W s2, read from step 1's output by sentence index)
  B_cores        control 1: minimal cores of B s2's items whose frozen failure is `inconsistent` (B reads with the gold
                 vocabulary), extracted with the same deletion loop as step 1 (z18v_step1.core_item)
  W_random       control 2: random sentence sets from W s2's items that the frozen solver decided (failure None), one set per
                 W core, of the same size: random.Random(20261219); per W core in step-1 order an item is drawn uniformly from
                 the eligible items with at least that many premises, then the sentence indices with rng.sample
Metrics per group and per set size:
  - spurious_link rate: sets with the tag / sets whose core sentences all have gold (gold_missing sets are counted apart)
  - pair level (the base-rate-corrected view): over all sentence pairs of the evaluated sets whose W lines share a predicate
    name, the share whose gold lines share no predicate name
No text is written: counts, shares, item ids and sentence indices only.

usage: z18v_step1b.py DATA_DIR B_BUILD B_OUT A1_VIEW STEP1_JSON OUT.json
  B_OUT  Z18 B's slot out/ (inv_B_s2.jsonl)
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F             # noqa: E402
import z18_score as S           # noqa: E402
import z18c_breaks as C         # noqa: E402
import z18inv_score as IS       # noqa: E402
import z18v_score as VS         # noqa: E402
import z18v_step1 as T          # noqa: E402

LABEL = T.LABEL
BENCH = "proverh"
SEED = 2
RNG_SEED = 20261219


def item_nodes(premise_lines, conclusion_line):
    """Canonical, plural-merged premise nodes as in z18_fol.decide_ast; None if a line does not parse."""
    try:
        parsed = [F.canonical(F.parse(x)) for x in premise_lines] + [F.canonical(F.parse(conclusion_line))]
    except F.Failure:
        return None
    nodes, _ = F.plural_merge(parsed)
    return nodes[:-1]


def gold_nodes_for(z_it, sentences, src):
    pairs, concl = src.get(z_it["id"], ([], None))
    g_lines, _ = C.gold_lines(z_it, pairs, concl)
    aligned = list(z_it["sentences"]) == list(sentences)
    g = [C.parse_gold(x, BENCH) if aligned else None for x in g_lines[:len(sentences)]]
    return g + [None] * (len(sentences) - len(g))


def pair_counts(idx, w_nodes, g_nodes):
    """-> (pairs whose W lines share a name, of those the pairs whose gold lines share none)."""
    linked = unlinked = 0
    for x in idx:
        for y in idx:
            if x < y and T.names(w_nodes[x]) & T.names(w_nodes[y]):
                linked += 1
                if not (T.names(g_nodes[x]) & T.names(g_nodes[y])):
                    unlinked += 1
    return linked, unlinked


def summarize(sets):
    """sets: [(idx, w_nodes, g_nodes)] -> overall and per-size metrics."""
    def block(group):
        ev = [s for s in group if all(s[2][i] is not None for i in s[0])]
        tagged = sum(1 for s in ev if "spurious_link" in T.tags(s[0], s[1], s[2]))
        linked = unlinked = 0
        for s in ev:
            a, b = pair_counts(*s)
            linked, unlinked = linked + a, unlinked + b
        return {"sets": len(group), "gold_missing": len(group) - len(ev), "evaluated": len(ev), "spurious_link": tagged,
                "spurious_link_rate": tagged / len(ev) if ev else None, "w_linked_pairs": linked,
                "gold_unlinked_of_those": unlinked, "pair_share": unlinked / linked if linked else None}
    by = defaultdict(list)
    for s in sets:
        by[len(s[0])].append(s)
    return {"all": block(sets), "by_size": {str(k): block(v) for k, v in sorted(by.items())}}


def random_sets(sizes, eligible, rng):
    """sizes: core sizes in step-1 order; eligible: [(id, n_premises)] -> [(id, sorted indices)] or a named shortfall."""
    out, short = [], 0
    for k in sizes:
        pool = [e for e in eligible if e[1] >= k]
        if not pool:
            short += 1
            continue
        i, n = pool[rng.randrange(len(pool))]
        out.append((i, sorted(rng.sample(range(n), k))))
    return out, short


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 6:
        raise SystemExit(__doc__)
    data, b_build, b_out, view, step1, out = (Path(a) for a in argv)
    z_items, gold = C.load_items(data, BENCH)
    z_by = {it["id"]: it for it in z_items}
    src = C.gold_records(data, BENCH)
    inv_items = S.load_jsonl(b_build / f"items_inv_{BENCH}.jsonl")
    s1 = json.loads(step1.read_text(encoding="utf-8"))

    # W: per-item results, nodes and gold nodes
    w_items = {it["id"]: it for it in VS.load(view / f"w_s{SEED}_{BENCH}.jsonl")}
    w_fol = IS.keyed_rows(VS.load(view / f"inv_W_s{SEED}.jsonl"))
    per_w = VS.score_written(inv_items, gold, list(w_items.values()), w_fol, "writer_unparsed")

    def w_parts(i):
        it = w_items[i]
        lines = IS.item_lines(it, w_fol)
        return item_nodes([y["raw"] for y in lines[:-1]], lines[-1]["raw"]), gold_nodes_for(z_by[i], it["sentences"], src)

    w_core_sets = []
    for r in s1["cores"]["per_item"]:
        if r["outcome"] == "core":
            wn, gn = w_parts(r["id"])
            w_core_sets.append((r["core"], wn, gn))

    # control 1: B's own inconsistent items, same core extraction
    b_fol = IS.keyed_rows(S.load_jsonl(b_out / f"inv_B_s{SEED}.jsonl"))
    per_b = IS.score_keyed(inv_items, gold, b_fol)
    inv_by = {it["id"]: it for it in inv_items}
    b_core_sets, b_outcomes = [], defaultdict(int)
    for x in per_b:
        if x["failure"] != "inconsistent":
            continue
        it = inv_by[x["id"]]
        lines = IS.item_lines(it, b_fol)
        gn = gold_nodes_for(z_by[x["id"]], it["sentences"], src)
        r = T.core_item([y["raw"] for y in lines[:-1]], lines[-1]["raw"], gn)
        b_outcomes[r["outcome"]] += 1
        if r["outcome"] == "core":
            b_core_sets.append((r["core"], item_nodes([y["raw"] for y in lines[:-1]], lines[-1]["raw"]), gn))

    # control 2: random sentence sets of W's decided items, matched to the W core sizes
    decided = [x["id"] for x in per_w if x["failure"] is None]
    eligible = []
    for i in decided:
        wn, _ = w_parts(i)
        if wn is not None:
            eligible.append((i, len(wn)))
    rnd, short = random_sets([len(c[0]) for c in w_core_sets], eligible, random.Random(RNG_SEED))
    w_random_sets = []
    for i, idx in rnd:
        wn, gn = w_parts(i)
        w_random_sets.append((idx, wn, gn))

    res = {"label": LABEL, "bench": BENCH, "seed": SEED, "rng_seed": RNG_SEED, "gold_dependent": True,
           "B_core_outcomes": dict(sorted(b_outcomes.items())), "W_random_shortfall": short,
           "W_random_eligible_items": len(eligible),
           "groups": {"W_cores": summarize(w_core_sets), "B_cores": summarize(b_core_sets),
                      "W_random": summarize(w_random_sets)},
           "W_random_draws": [{"id": i, "idx": idx} for i, idx in rnd]}
    out.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: res["groups"][k]["all"] for k in res["groups"]} | {"B_core_outcomes": res["B_core_outcomes"],
                                                                            "W_random_shortfall": short}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
