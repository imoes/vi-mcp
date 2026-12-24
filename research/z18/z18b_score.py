"""Z18b scoring (PREREG_Z18B.md §6, §7), CPU, after the GPU slot. The coordinator counts first, then I recount.

usage: z18b_score.py ITEMS_DIR GATE_DIR OUTS_DIR OUT.json
  ITEMS_DIR  items_pfresh{U,W,A}.jsonl, gold_pfresh{U,W,A}.jsonl, rewrite_map.jsonl (z18b_fresh.py items)
  GATE_DIR   gate_report.json and goldfol.jsonl (z18b_fresh.py gate); W failing -> NO TEST; A failing -> arm A not scored
  OUTS_DIR   fol_<arm>_s<seed>.jsonl (R1.7, R0.6: one file over U, W, A) and label_E1.7_s<seed>.jsonl (one file over U, W, A)
Labels come from the frozen Z18 scorer's own functions (z18_score.score_reader / score_label): every failure class counts as
wrong, an Uncertain counts as wrong (ProntoQA has only True/False), a missing output makes the arm UNDETERMINED.
The median seed is chosen by Δ(W − U) on R1.7 alone; A and every other arm report on that same seed (PREREG_Z18B §7).
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F       # noqa: E402
import z18_score as S     # noqa: E402

SEEDS = (1, 2, 3)
READERS = ("R1.7", "R0.6")
ARMS = READERS + ("E1.7",)
SUPPORT_DELTA = 0.20       # SUPPORTED: gain of at least 20 points on the median seed ...
SUPPORT_P = 0.01           # ... with an exact one-sided McNemar p below 0.01, and a gain in every seed
NULL_DELTA = 0.05          # NOT SUPPORTED: gain below 5 points on the median seed, or p >= 0.05
NULL_P = 0.05
NAMES_AGREE = 0.90         # names "agree" on rewritten lines if at least 90 % of them carry exactly the gold predicate names


def paired(res_u, res_x):
    """Per-item results of U and a rewritten condition (same order, same item numbers) -> b, c, delta, McNemar p."""
    b = sum(1 for u, w in zip(res_u, res_x) if w["correct"] and not u["correct"])
    c = sum(1 for u, w in zip(res_u, res_x) if u["correct"] and not w["correct"])
    n = len(res_u)
    return {"n": n, "u_correct": sum(x["correct"] for x in res_u), "x_correct": sum(x["correct"] for x in res_x),
            "x_only": b, "u_only": c, "delta": (b - c) / n if n else 0.0, "mcnemar_p": S.mcnemar_one_sided(b, c)}


def median_delta_seed(per_seed):
    """{seed: paired dict or None} -> the seed with the median delta (ties by seed number); None if any seed is missing."""
    if any(per_seed.get(s) is None for s in SEEDS):
        return None
    return sorted(SEEDS, key=lambda s: (per_seed[s]["delta"], s))[1]


def verdict(per_seed, seed):
    """PREREG_Z18B §7 on a given seed: SUPPORTED / PARTIAL / NOT SUPPORTED."""
    if seed is None or any(per_seed.get(s) is None for s in SEEDS):
        return {"outcome": "UNDETERMINED (a seed is missing)", "seed": None}
    d, p = per_seed[seed]["delta"], per_seed[seed]["mcnemar_p"]
    every = all(per_seed[s]["delta"] > 0 for s in SEEDS)
    if d >= SUPPORT_DELTA and p < SUPPORT_P and every:
        out = "SUPPORTED"
    elif d < NULL_DELTA or p >= NULL_P:
        out = "NOT SUPPORTED"
    else:
        out = "PARTIAL"
    return {"outcome": out, "seed": seed, "delta": d, "mcnemar_p": p, "gain_in_every_seed": every}


def gains(v):
    return v["outcome"] in ("SUPPORTED", "PARTIAL")


def line_names(raw):
    """A line -> its set of (canonical predicate name, arity), or None if it does not parse."""
    try:
        return frozenset(F.predicates(F.canonical(F.parse(raw))))
    except F.Failure:
        return None


def _tolerant(got, want):
    """got with every p renamed to q when p is q+'s' or q+'es' and (q, arity) is a gold name: the plural merge's rule on one line."""
    names = set(want)
    out = set()
    for p, k in got:
        for suf in ("es", "s"):
            if p.endswith(suf) and (p[: -len(suf)], k) in names:
                p = p[: -len(suf)]
                break
        out.add((p, k))
    return frozenset(out)


def name_agreement(sentences, fol, goldfol):
    """Share of the sentences whose reader line has exactly the gold predicate names (canonical, with arity): strict (no plural
    merge) and plural-tolerant (the merge rule within the line). An unparsed or missing line does not agree."""
    lines = strict = tolerant = 0
    for s in sentences:
        lines += 1
        got = line_names(fol[s]["raw"]) if s in fol else None
        want = line_names(goldfol[s])
        if got is not None:
            strict += got == want
            tolerant += _tolerant(got, want) == want
    return {"lines": lines, "agree": strict, "share": strict / lines if lines else None,
            "agree_plural_tolerant": tolerant, "share_plural_tolerant": tolerant / lines if lines else None}


def interpret(primary, names):
    """PREREG_Z18B §7, the reading table for W: primary outcome x names on the rewritten W lines."""
    agree = names is not None and names >= NAMES_AGREE
    if primary == "SUPPORTED":
        return ("(ii) supported: the plural form was the main break on ProntoQA" if agree else
                "gain without agreeing names: reported, no claim")
    if primary == "PARTIAL":
        return "(ii) contributes; the rest stays open" if agree else "(ii) contributes; names still drift"
    if primary == "NOT SUPPORTED":
        return ("names drift on singular sentences too: consistent with (i), not a test of it" if not agree else
                "names agree, yet the chains do not decide: neither (i) nor (ii); the break is elsewhere")
    return "no reading"


def interpret_a(v_w, v_a):
    """PREREG_Z18B §7, the secondary reading: W ('Every X is', rare frame, no plural) against A ('All Xs are', frequent frame,
    plural kept), both against U on R1.7's median seed. 'gain' = SUPPORTED or PARTIAL."""
    if not v_a["outcome"] in ("SUPPORTED", "PARTIAL", "NOT SUPPORTED") or not v_w["outcome"] in ("SUPPORTED", "PARTIAL", "NOT SUPPORTED"):
        return "no reading"
    w, a = gains(v_w), gains(v_a)
    if w and a:
        return "both gain: determiner frame (a determiner frame repairs the reading although A keeps the plural nouns; not training coverage, since W's frame is rare)"
    if w:
        return "W gains, A does not: invented-noun plural morphology"
    if a:
        return "A gains, W does not: coverage of the frequent 'All' frame"
    return "neither gains: neither the frame nor the plural morphology"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    items_dir, gate_dir, outs_dir, out_path = (Path(a) for a in argv)
    gate = json.loads((gate_dir / "gate_report.json").read_text(encoding="utf-8"))
    report = {"gate_pass": gate.get("pass"), "arm_A_gate_pass": gate.get("arm_A_pass"), "arms": {}, "decision": {}}
    if not gate.get("pass"):
        report["decision"]["outcome"] = "NO TEST (gate G1 failed for W)"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return 0
    conds = ("W", "A") if gate.get("arm_A_pass") else ("W",)
    items = {c: S.load_jsonl(items_dir / f"items_pfresh{c}.jsonl") for c in ("U", *conds)}
    gold = {c: {g["id"]: g["gold"] for g in S.load_jsonl(items_dir / f"gold_pfresh{c}.jsonl")} for c in items}
    rmap = {r["sentence"]: r for r in S.load_jsonl(items_dir / "rewrite_map.jsonl")}
    goldfol = {r["sentence"]: r["formula"] for r in S.load_jsonl(gate_dir / "goldfol.jsonl")}
    line_sets = {f"rewritten_{c}_lines": sorted({r[c] for r in rmap.values() if r["cls"] == "rewritten"}) for c in conds}
    line_sets["plural_U_lines"] = sorted(s for s, r in rmap.items() if r["cls"] == "rewritten")
    line_sets["singular_U_lines"] = sorted(s for s, r in rmap.items() if r["cls"] == "unchanged" and s.split()[0] in ("Every", "Each"))
    per = {}
    for arm in ARMS:
        report["arms"][arm] = {}
        for seed in SEEDS:
            if arm == "E1.7":
                path = outs_dir / f"label_{arm}_s{seed}.jsonl"
                rows = S.load_jsonl(path) if path.exists() else None
                res = {c: (S.score_label(items[c], gold[c], rows) if rows is not None else None) for c in items}
            else:
                path = outs_dir / f"fol_{arm}_s{seed}.jsonl"
                fol = {r["key"]: r for r in S.load_jsonl(path)} if path.exists() else {}
                res = {c: S.score_reader(items[c], gold[c], fol) for c in items}
            row = {c: (S.summarize(res[c], gold[c]) if res[c] is not None else None) for c in items}
            for c in conds:
                per[(arm, c, seed)] = paired(res["U"], res[c]) if res["U"] is not None and res[c] is not None else None
                row[f"paired_{c}"] = per[(arm, c, seed)]
            if arm != "E1.7":
                row["names"] = {k: name_agreement(v, fol, goldfol) for k, v in line_sets.items()}
            report["arms"][arm][seed] = row
    m = median_delta_seed({s: per[("R1.7", "W", s)] for s in SEEDS})
    for arm in ARMS:
        for c in conds:
            report["arms"][arm][f"verdict_{c}"] = verdict({s: per[(arm, c, s)] for s in SEEDS}, m)
    v_w = report["arms"]["R1.7"]["verdict_W"]
    names = report["arms"]["R1.7"][m]["names"]["rewritten_W_lines"]["share"] if m else None
    report["decision"] = {"outcome": v_w["outcome"], "median_seed": m, "names_on_rewritten_W_lines": names,
                          "reading": interpret(v_w["outcome"], names),
                          "R0.6_secondary": report["arms"]["R0.6"]["verdict_W"]["outcome"],
                          "E1.7_control": report["arms"]["E1.7"]["verdict_W"]}
    if "A" in conds:
        v_a = report["arms"]["R1.7"]["verdict_A"]
        report["decision"]["arm_A"] = {"outcome": v_a["outcome"], "delta_A_minus_delta_W": (v_a.get("delta") or 0) - (v_w.get("delta") or 0)
                                       if m else None, "reading": interpret_a(v_w, v_a)}
    else:
        report["decision"]["arm_A"] = {"outcome": "NO TEST for A (gate G1 failed for A)"}
    report["counts"] = {k: len(v) for k, v in line_sets.items()}
    report["counts"]["gold"] = dict(Counter(gold["U"].values()))
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
