"""Z18 stage 1 scoring (PREREG_Z18V.md §4, §5), CPU, after the slot's hashes went to the coordinator and it gave its OK.

usage: z18v_score.py DATA_DIR B_OUT B_BUILD V_BUILD SLOT_OUT OUT.json
  DATA_DIR  the Z18 data directory (baseline outputs, items, gold; z18c_breaks.PATHS)
  B_OUT     Z18 B's slot out/ (inv_B_s*.jsonl): B per item, for the descriptive W vs B pairing
  B_BUILD   Z18 B's build (items_inv_{proverh,folio}.jsonl: the testable items and their gold inventories)
  V_BUILD   this stage's build (v_items_{proverh,folio}.jsonl)
  SLOT_OUT  this slot's out/: vocab_V_s*.jsonl, w_s*_*.jsonl, wother_s*_*.jsonl, inv_W_s*.jsonl, inv_Wother_s*.jsonl

Every failure counts as wrong. An item whose written inventory did not parse is wrong for W (`writer_unparsed`); an item whose
partner's inventory did not parse is wrong for W-other (`partner_unparsed`). A missing reader output line makes that seed
UNDETERMINED (an infrastructure failure: NOT TESTABLE).
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F            # noqa: E402
import z18_score as S          # noqa: E402
import z18c_breaks as C        # noqa: E402
import z18inv_score as IS      # noqa: E402
import z18v_items as VI        # noqa: E402

TAU = 0.5
BASELINE_DECIDING = 156        # R1.7 s3, ProverQA-hard (RESULT_Z18INV §1, vi-mcp-z18 08857ec6)
B_DECIDING = 260               # B s2, ProverQA-hard (RESULT_Z18INV §1, vi-mcp-z18 08857ec6)
ALPHA = 0.05
SEEDS = (1, 2, 3)


def load(path):
    p = Path(path)
    return S.load_jsonl(p) if p.exists() else None


def gap_share(w_correct):
    return (w_correct - BASELINE_DECIDING) / (B_DECIDING - BASELINE_DECIDING)


def score_written(inv_items, gold, w_items, fol, missing_class):
    """Per testable item: wrong with `missing_class` if the item has no written inventory; else the reader lines decide.
    None if a reader line of an item with an inventory is missing."""
    if w_items is None or fol is None:
        return None
    have = {it["id"]: it for it in w_items}
    out = []
    for it in inv_items:
        if not it["testable"]:
            continue
        if it["id"] not in have:
            out.append({"id": it["id"], "pred": None, "failure": missing_class, "correct": False})
            continue
        lines = IS.item_lines(have[it["id"]], fol)
        if lines is None:
            return None
        if any(x["end"] == "runaway" for x in lines):
            res = {"label": None, "failure": "runaway"}
        else:
            res = F.decide([x["raw"] for x in lines[:-1]], lines[-1]["raw"])
        out.append({"id": it["id"], "pred": res["label"], "failure": res["failure"], "correct": res["label"] == gold[it["id"]]})
    return out


def hv_verdict(w_ok, w_dec_correct, vs_base):
    """PREREG_Z18V §4. NOT TESTABLE only for an infrastructure failure (a missing seed or output)."""
    if not w_ok or w_dec_correct is None or vs_base is None:
        return "NOT TESTABLE"
    if gap_share(w_dec_correct) < TAU or vs_base["a_correct"] <= vs_base["b_correct"]:
        return "FALSIFIED"
    if vs_base["p_one_sided"] >= ALPHA:
        return "NOT SHOWN"
    return "SUPPORTED"


# ------------------------------------------------------------------------------------------------------------ inventory quality
def prf(hit, written, gold):
    p = hit / written if written else None
    r = hit / gold if gold else None
    f = 2 * p * r / (p + r) if p and r else 0.0
    return {"precision": p, "recall": r, "f1": f, "hit": hit, "written": written, "gold": gold}


def inventory_quality(inv_items, raw_rows):
    """§5: exact match on canonical (name, arity) and constants, micro-averaged; unparsed items add only to the recall
    denominator. Beside it the arity-signature match (multisets of arities)."""
    raw = {r["key"]: r for r in raw_rows}
    acc = Counter()
    for it in inv_items:
        if not it["testable"]:
            continue
        g_p, g_c = IS.parse_inv(it["inv"])
        r = raw.get(it["id"])
        parsed = VI.parse_v_line(r["raw"]) if r is not None and r["end"] != "runaway" else None
        acc["gold_p"] += len(g_p)
        acc["gold_c"] += len(g_c)
        g_ar = Counter(a for _, a in g_p)
        acc["gold_ar"] += sum(g_ar.values())
        if parsed is None:
            acc["unparsed"] += 1
            continue
        w_p = {(F.canon(n), a) for n, a in parsed[0]}
        w_c = {F.canon(c) for c in parsed[1]}
        acc["w_p"] += len(w_p)
        acc["w_c"] += len(w_c)
        acc["hit_p"] += len(w_p & g_p)
        acc["hit_c"] += len(w_c & g_c)
        w_ar = Counter(a for _, a in w_p)
        acc["w_ar"] += sum(w_ar.values())
        acc["hit_ar"] += sum((w_ar & g_ar).values())
    return {"items_unparsed": acc["unparsed"],
            "predicates": prf(acc["hit_p"], acc["w_p"], acc["gold_p"]),
            "constants": prf(acc["hit_c"], acc["w_c"], acc["gold_c"]),
            "pooled": prf(acc["hit_p"] + acc["hit_c"], acc["w_p"] + acc["w_c"], acc["gold_p"] + acc["gold_c"]),
            "arity_signature": prf(acc["hit_ar"], acc["w_ar"], acc["gold_ar"])}


# ------------------------------------------------------------------------------------------------------------ benches
def bench_block(data, b_out, b_build, slot_out, bench):
    z_items, gold = C.load_items(Path(data), bench)
    inv_items = S.load_jsonl(Path(b_build) / f"items_inv_{bench}.jsonl")
    testable = {it["id"] for it in inv_items if it["testable"]}
    so = Path(slot_out)
    runs = {"W": {}, "W_other": {}, "B": {}, "baseline": {}}
    for s in SEEDS:
        runs["W"][s] = score_written(inv_items, gold, load(so / f"w_s{s}_{bench}.jsonl"),
                                     IS.keyed_rows(load(so / f"inv_W_s{s}.jsonl")), "writer_unparsed")
        runs["W_other"][s] = score_written(inv_items, gold, load(so / f"wother_s{s}_{bench}.jsonl"),
                                           IS.keyed_rows(load(so / f"inv_Wother_s{s}.jsonl")), "partner_unparsed")
        runs["B"][s] = IS.score_keyed(inv_items, gold, IS.keyed_rows(load(Path(b_out) / f"inv_B_s{s}.jsonl")))
        runs["baseline"][s] = S.score_reader([it for it in z_items if it["id"] in testable], gold, C.load_fol(Path(data), "R1.7", s))
    out = {"testable": len(testable), "of": len(inv_items), "arms": {}}
    dec, pi = {}, {}
    for name, per in runs.items():
        sums = {s: (S.summarize(p, gold) if p is not None else None) for s, p in per.items()}
        dec[name] = IS.deciding(sums)
        pi[name] = per[dec[name]] if dec[name] is not None else None
        out["arms"][name] = {"seeds": {str(s): v for s, v in sums.items()}, "deciding_seed": dec[name]}
    w_ok = all(runs["W"][s] is not None for s in SEEDS)
    vs_base = IS.paired(pi["W"], pi["baseline"]) if pi["W"] and pi["baseline"] else None
    out["W_vs_baseline"] = vs_base
    out["W_vs_B"] = IS.paired(pi["W"], pi["B"]) if pi["W"] and pi["B"] else None
    out["W_vs_W_other_same_seed"] = (IS.paired(pi["W"], runs["W_other"][dec["W"]])
                                     if pi["W"] and runs["W_other"].get(dec["W"]) is not None else None)
    if bench == "proverh":
        w_dec = sum(x["correct"] for x in pi["W"]) if pi["W"] else None
        out["constants_check"] = {"baseline_deciding": sum(x["correct"] for x in pi["baseline"]) if pi["baseline"] else None,
                                  "B_deciding": sum(x["correct"] for x in pi["B"]) if pi["B"] else None,
                                  "frozen": [BASELINE_DECIDING, B_DECIDING]}
        out["gap_share"] = gap_share(w_dec) if w_dec is not None else None
        out["needed_for_tau"] = BASELINE_DECIDING + TAU * (B_DECIDING - BASELINE_DECIDING)
        out["verdict"] = hv_verdict(w_ok, w_dec, vs_base)
        if out["verdict"] == "SUPPORTED":
            out["robustness"] = ("stable over seeds" if all(gap_share(sum(x["correct"] for x in runs["W"][s])) >= TAU for s in SEEDS)
                                 else "median only")
        wo = out["W_vs_W_other_same_seed"]
        out["sanity_control"] = (None if wo is None else
                                 {"W_beats_W_other": wo["a_correct"] > wo["b_correct"], "note": "sanity control, not evidence"})
    else:
        out["verdict"] = "descriptive (FOLIO stays descriptive, as in Z18 B)"
    out["inventory_quality"] = {str(s): (inventory_quality(inv_items, load(so / f"vocab_V_s{s}.jsonl"))
                                         if load(so / f"vocab_V_s{s}.jsonl") is not None else None) for s in SEEDS}
    if pi["W"]:
        w_items = load(so / f"w_s{dec['W']}_{bench}.jsonl") or []
        out["m3_off_inventory_W"] = IS.off_inventory(w_items, IS.keyed_rows(load(so / f"inv_W_s{dec['W']}.jsonl")), "inv")
        out["m4_by_gold_label"] = {"W": S.summarize(pi["W"], gold)["by_gold_label"]}
        if pi["baseline"]:
            out["m4_by_gold_label"]["baseline"] = S.summarize(pi["baseline"], gold)["by_gold_label"]
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 6:
        raise SystemExit(__doc__)
    data, b_out, b_build, v_build, slot_out, out = argv
    res = {"proverh (primary)": bench_block(data, b_out, b_build, slot_out, "proverh"),
           "folio (secondary)": bench_block(data, b_out, b_build, slot_out, "folio")}
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v.get("verdict") for k, v in res.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
