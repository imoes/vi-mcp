"""Z18 step 1 after Z18V (coordinator approval 2026-12-19T19:23Z). EXPLORATORY, POST HOC, CHOSEN AFTER SEEING THE DATA, NOT A TEST.
It leaves the frozen Z18V verdict (FALSIFIED) untouched. CPU only, on the spent Amendment-1 outputs, ProverQA-hard only.

(a) FALLBACK (exact rule). Per item and seed: the answer is W's answer, unless W's frozen failure class is `inconsistent` (the
    frozen solver finds W's premises without a model); then it is the baseline's answer on that item. The baseline is the
    frozen comparator of HV, R1.7 seed 3 (its deciding run). Correct = that answer equals gold; W's other failures stay wrong.
    Controls, computed by the same code:
    - W-other with the same fallback, seeds 1 and 2 (seed 3 is missing: cut at HARD_END, ruling 1d1ace6b);
    - the oracle upper bound: per item, right if W or the baseline is right (descriptive ceiling);
    - per seed: how many items the fallback routes to the baseline, and the exact one-sided McNemar against the baseline.

(b) CORES (W, seed 2, the items whose frozen failure is `inconsistent`).
    Extraction: the item's premise lines are parsed, made canonical and plural-merged as in the frozen `z18_fol.decide_ast`;
    the domain is the FULL item's domain (`z18_fol.domain` of all premises + conclusion), so every subset is judged in the same
    finite domain as the verdict. A subset is inconsistent iff the frozen ASP encoding (`z18_fol.Ground`, `asp_program`,
    `_solve`) has no model with the conclusion true and none with it false. clingo's own on_core is NOT used: the core is
    found by an own deletion loop over premise sentences (start with all; drop a sentence whenever the rest stays
    inconsistent). Inconsistency is monotone in the premise set, so the result is a minimal (not minimum) unsatisfiable subset.
    Named outcomes besides a core: `extraction_failed` (a solver timeout or too_big during the loop), `recheck_consistent`
    (the full set is found consistent again: would be an anomaly).

    STRUCTURE CLASS (exclusive, first rule that holds, gold-free):
      S1 single_line        the core has 1 sentence
      S2 complementary_facts the core has 2 sentences, both ground literals (an atom or a negated atom, no quantifier),
                            same predicate and arguments, opposite sign
      S3 fact_and_rule      the core has a quantified sentence and a sentence without quantifier
      S4 rules_only         every core sentence has a quantifier
      S5 ground_only        no core sentence has a quantifier (and not S2)
      other                 none of the above (cannot happen by construction; kept as a named class)
    TAGS (not exclusive):
      arity_clash           gold-free: a predicate name occurs with two arities across the core's W lines
      spurious_link         GOLD-DEPENDENT, descriptive only: two core sentences share a W predicate name, but their gold FOL
                            lines (ProverQA nl2fol, aligned by z18c_breaks.gold_lines) share no predicate name
      negations_differ      GOLD-DEPENDENT, descriptive only: the number of `not` nodes in the core's W lines differs from
                            that in the same sentences' gold lines
      gold_missing          a core sentence has no aligned gold line, so the gold-dependent tags are not evaluated
    Per item the output keeps the id, the core's sentence indices, the premise count, the class and the tags; no text.

usage: z18v_step1.py DATA_DIR B_BUILD A1_VIEW OUT.json
  DATA_DIR  the Z18 data directory; B_BUILD  Z18 B's build (items_inv_proverh.jsonl);
  A1_VIEW   the A1 view without inv_Wother_s3 (score/a1_in)
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clingo                   # noqa: E402
import z18_fol as F             # noqa: E402
import z18_score as S           # noqa: E402
import z18c_breaks as C         # noqa: E402
import z18inv_score as IS       # noqa: E402
import z18v_score as VS         # noqa: E402

LABEL = "exploratory, post hoc, chosen after seeing the data, not a test"
BENCH = "proverh"
BASELINE = ("R1.7", 3)
CORE_SEED = 2


# ------------------------------------------------------------------------------------------------------------------ (a)
def fallback(primary, baseline):
    """Per-item lists -> fallback per-item list and the number routed to the baseline. Rule in the module docstring."""
    base = {x["id"]: x for x in baseline}
    out, routed = [], 0
    for x in primary:
        if x["failure"] == "inconsistent":
            routed += 1
            out.append({"id": x["id"], "correct": base[x["id"]]["correct"], "routed": True})
        else:
            out.append({"id": x["id"], "correct": x["correct"], "routed": False})
    return out, routed


def oracle(primary, baseline):
    base = {x["id"]: x["correct"] for x in baseline}
    return [{"id": x["id"], "correct": bool(x["correct"] or base[x["id"]])} for x in primary]


def arm_block(per_item, baseline):
    fb, routed = fallback(per_item, baseline)
    return {"correct": sum(x["correct"] for x in per_item), "routed_to_baseline": routed,
            "routed_baseline_correct": sum(x["correct"] for x in fb if x["routed"]),
            "fallback_correct": sum(x["correct"] for x in fb), "fallback_vs_baseline": IS.paired(fb, baseline),
            "oracle_upper_correct": sum(x["correct"] for x in oracle(per_item, baseline))}


# ------------------------------------------------------------------------------------------------------------------ (b)
def has_quantifier(node):
    op = node[0]
    if op in ("all", "ex"):
        return True
    if op == "atom":
        return False
    if op == "not":
        return has_quantifier(node[1])
    return has_quantifier(node[1]) or has_quantifier(node[2])


def ground_literal(node):
    """-> (sign, predicate, args) for an atom or a negated atom without quantifier; else None."""
    if node[0] == "atom":
        return (True, node[1], node[2])
    if node[0] == "not" and node[1][0] == "atom":
        return (False, node[1][1], node[1][2])
    return None


def negations(node):
    op = node[0]
    if op == "atom":
        return 0
    if op in ("all", "ex"):
        return negations(node[2])
    if op == "not":
        return 1 + negations(node[1])
    return negations(node[1]) + negations(node[2])


def names(node):
    return {p for p, _ in F.predicates(node)}


def make_checker(prem, concl, dom):
    """-> inconsistent(indices): no model with the conclusion true and none with it false, in the fixed domain."""
    def inconsistent(idx):
        g = F.Ground()
        roots = [g.build(prem[i], {}, dom) for i in idx]
        croot = g.build(concl, {}, dom)
        ctl = clingo.Control(["--warn=none"])
        ctl.add("base", [], F.asp_program(g, roots, croot))
        ctl.ground([("base", [])])
        return not (F._solve(ctl, True) or F._solve(ctl, False))
    return inconsistent


def minimal_core(n, inconsistent):
    """Deletion loop -> sorted indices of a minimal unsatisfiable subset, or None if the full set is consistent."""
    core = list(range(n))
    if not inconsistent(core):
        return None
    for i in range(n):
        rest = [j for j in core if j != i]
        if i in core and inconsistent(rest):
            core = rest
    return core


def structure_class(core_nodes):
    if len(core_nodes) == 1:
        return "S1_single_line"
    lits = [ground_literal(n) for n in core_nodes]
    if len(core_nodes) == 2 and all(lits) and lits[0][1:] == lits[1][1:] and lits[0][0] != lits[1][0]:
        return "S2_complementary_facts"
    q = [has_quantifier(n) for n in core_nodes]
    if any(q) and not all(q):
        return "S3_fact_and_rule"
    if all(q):
        return "S4_rules_only"
    if not any(q):
        return "S5_ground_only"
    return "other"


def tags(core, w_nodes, gold_nodes):
    t = []
    arities = {}
    for i in core:
        for p, a in F.predicates(w_nodes[i]):
            arities.setdefault(p, set()).add(a)
    if any(len(a) > 1 for a in arities.values()):
        t.append("arity_clash")
    if any(gold_nodes[i] is None for i in core):
        t.append("gold_missing")
        return t
    for x in core:
        for y in core:
            if x < y and names(w_nodes[x]) & names(w_nodes[y]) and not (names(gold_nodes[x]) & names(gold_nodes[y])):
                t.append("spurious_link")
                break
        if "spurious_link" in t:
            break
    if sum(negations(w_nodes[i]) for i in core) != sum(negations(gold_nodes[i]) for i in core):
        t.append("negations_differ")
    return t


def core_item(premise_lines, conclusion_line, gold_nodes):
    """One W item -> {'outcome', 'core', 'n_premises', 'class', 'tags'}."""
    try:
        parsed = [F.canonical(F.parse(x)) for x in premise_lines] + [F.canonical(F.parse(conclusion_line))]
        nodes, _ = F.plural_merge(parsed)
        prem, concl = nodes[:-1], nodes[-1]
        dom = F.domain(prem, concl)
        core = minimal_core(len(prem), make_checker(prem, concl, dom))
    except F.Failure as e:
        return {"outcome": "extraction_failed", "reason_class": e.cls, "n_premises": len(premise_lines)}
    if core is None:
        return {"outcome": "recheck_consistent", "n_premises": len(prem)}
    return {"outcome": "core", "core": core, "n_premises": len(prem), "class": structure_class([prem[i] for i in core]),
            "tags": tags(core, prem, gold_nodes)}


# ------------------------------------------------------------------------------------------------------------------ main
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        raise SystemExit(__doc__)
    data, b_build, view, out = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3])
    z_items, gold = C.load_items(data, BENCH)
    inv_items = S.load_jsonl(b_build / f"items_inv_{BENCH}.jsonl")
    testable = {it["id"] for it in inv_items if it["testable"]}
    baseline = S.score_reader([it for it in z_items if it["id"] in testable], gold, C.load_fol(data, *BASELINE))
    res = {"label": LABEL, "bench": BENCH, "baseline": f"{BASELINE[0]} s{BASELINE[1]}",
           "baseline_correct": sum(x["correct"] for x in baseline), "fallback": {"W": {}, "W_other": {}}}
    per_w = {}
    for s in (1, 2, 3):
        per_w[s] = VS.score_written(inv_items, gold, VS.load(view / f"w_s{s}_{BENCH}.jsonl"),
                                    IS.keyed_rows(VS.load(view / f"inv_W_s{s}.jsonl")), "writer_unparsed")
        res["fallback"]["W"][str(s)] = arm_block(per_w[s], baseline) if per_w[s] is not None else None
    for s in (1, 2):
        wo = VS.score_written(inv_items, gold, VS.load(view / f"wother_s{s}_{BENCH}.jsonl"),
                              IS.keyed_rows(VS.load(view / f"inv_Wother_s{s}.jsonl")), "partner_unparsed")
        res["fallback"]["W_other"][str(s)] = arm_block(wo, baseline) if wo is not None else None
    res["fallback"]["W_other"]["3"] = "missing (cut at HARD_END, ruling 1d1ace6b)"

    src = C.gold_records(data, BENCH)
    z_by = {it["id"]: it for it in z_items}
    w_items = {it["id"]: it for it in VS.load(view / f"w_s{CORE_SEED}_{BENCH}.jsonl")}
    fol = IS.keyed_rows(VS.load(view / f"inv_W_s{CORE_SEED}.jsonl"))
    items, outcomes, classes, tag_counts, sizes = [], Counter(), Counter(), Counter(), Counter()
    for x in per_w[CORE_SEED]:
        if x["failure"] != "inconsistent":
            continue
        w_it = w_items[x["id"]]
        lines = IS.item_lines(w_it, fol)
        z_it = z_by[x["id"]]
        pairs, concl = src.get(x["id"], ([], None))
        g_lines, _ = C.gold_lines(z_it, pairs, concl)
        aligned = list(z_it["sentences"]) == list(w_it["sentences"])
        g_nodes = [C.parse_gold(g, BENCH) if aligned else None for g in g_lines[:len(w_it["sentences"])]]
        g_nodes += [None] * (len(w_it["sentences"]) - len(g_nodes))
        r = core_item([y["raw"] for y in lines[:-1]], lines[-1]["raw"], g_nodes)
        r["id"] = x["id"]
        items.append(r)
        outcomes[r["outcome"]] += 1
        if r["outcome"] == "core":
            classes[r["class"]] += 1
            sizes[len(r["core"])] += 1
            for t in r["tags"]:
                tag_counts[t] += 1
    res["cores"] = {"label": LABEL, "seed": CORE_SEED, "items": len(items), "outcomes": dict(sorted(outcomes.items())),
                    "minimised_by": "own deletion loop over premise sentences in the full item domain (clingo on_core not used)",
                    "classes": dict(sorted(classes.items())), "tags": dict(sorted(tag_counts.items())),
                    "gold_dependent_tags": ["spurious_link", "negations_differ"],
                    "core_size": {str(k): v for k, v in sorted(sizes.items())}, "per_item": items}
    out.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"label": LABEL, "fallback_W": {s: (v and {k: v[k] for k in ("correct", "routed_to_baseline",
                                                                                 "fallback_correct", "oracle_upper_correct")})
                                                    for s, v in res["fallback"]["W"].items()},
                      "cores": {k: res["cores"][k] for k in ("items", "outcomes", "classes", "tags", "core_size")}},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
