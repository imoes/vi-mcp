"""Z18 step B scoring (PREREG_Z18INV.md §5, §6), CPU, after the slot's hashes went to the coordinator and it gave its OK.

usage: z18inv_score.py DATA_DIR SLOT_OUT BUILD_DIR RELEASE CB_ITEMS OUT.json
  DATA_DIR   the Z18 data directory (baseline outputs, Z18 items, gold, sources; paths of z18c_breaks.PATHS)
  SLOT_OUT   the slot's out/ directory: inv_B_s*.jsonl, invshuf_B_s*.jsonl, invshuf_K_s*.jsonl, cc_R1.7_s*.jsonl
  BUILD_DIR  items_inv_{proverh,folio}.jsonl and items_cc.jsonl (z18inv_data.py)
  RELEASE    the corrected FOLIO release file (labels for C-c)
  CB_ITEMS   C-b's items.jsonl (RESULT_Z18C2): the C-c denominator = new arm decided, without background-knowledge items

Every failure class counts as wrong (as in Z18). A missing output line makes that arm/seed UNDETERMINED (None).
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F            # noqa: E402
import z18_score as S          # noqa: E402
import z18a_inventory as A     # noqa: E402
import z18c_breaks as C        # noqa: E402

ALPHA = 0.05
TESTABLE_FLOOR = 400
HC_BAND = 0.05
HC_REF = 76 / 204                 # R1.7 s3 on FOLIO v0.0 (RESULT_Z18.md line 84)
BASE_ARM = "R1.7"


def load(path):
    p = Path(path)
    return S.load_jsonl(p) if p.exists() else None


# ------------------------------------------------------------------------------------------------------------ per-item scoring
def keyed_rows(rows):
    return None if rows is None else {r["key"]: r for r in rows}


def item_lines(it, fol):
    """Reader rows of one inventory item, in order (sentences + statement); None if any is missing."""
    n = len(it["sentences"]) + 1
    out = [fol.get(f"{it['id']}#{i}") for i in range(n)]
    return None if any(x is None for x in out) else out


def score_keyed(items, gold, fol):
    """Like z18_score.score_reader, for keys '<id>#<i>'. Only testable items. None if any line is missing."""
    if fol is None:
        return None
    out = []
    for it in items:
        if not it["testable"]:
            continue
        lines = item_lines(it, fol)
        if lines is None:
            return None
        if any(x["end"] == "runaway" for x in lines):
            res = {"label": None, "failure": "runaway"}
        else:
            res = F.decide([x["raw"] for x in lines[:-1]], lines[-1]["raw"])
        out.append({"id": it["id"], "pred": res["label"], "failure": res["failure"], "correct": res["label"] == gold[it["id"]]})
    return out


def deciding(per_seed):
    """{seed: summary or None} -> deciding seed: the median of three (z18_score.median_seed), the only seed if one was run."""
    seeds = sorted(per_seed)
    if any(per_seed[s] is None for s in seeds) or not seeds:
        return None
    if len(seeds) == 1:
        return seeds[0]
    if seeds == [1, 2, 3]:
        return S.median_seed(per_seed)
    return None


def paired(a, b):
    """a, b: per-item lists. On the common ids: b_ = a right only, c_ = b right only; exact one-sided McNemar for 'a better'."""
    ra, rb = {x["id"]: x["correct"] for x in a}, {x["id"]: x["correct"] for x in b}
    ids = sorted(set(ra) & set(rb), key=str)
    b_ = sum(1 for i in ids if ra[i] and not rb[i])
    c_ = sum(1 for i in ids if rb[i] and not ra[i])
    return {"n": len(ids), "a_correct": sum(ra[i] for i in ids), "b_correct": sum(rb[i] for i in ids), "a_only": b_, "b_only": c_,
            "p_one_sided": S.mcnemar_one_sided(b_, c_)}


def hb_verdict(testable, b_ok, vs_k, vs_base):
    """The §5 table. vs_*: paired(B, X) on the deciding runs."""
    if testable < TESTABLE_FLOOR or not b_ok or vs_k is None or vs_base is None:
        return "NOT TESTABLE"
    if vs_k["a_correct"] <= vs_k["b_correct"] or vs_base["a_correct"] <= vs_base["b_correct"]:
        return "FALSIFIED"
    if vs_k["p_one_sided"] >= ALPHA or vs_base["p_one_sided"] >= ALPHA:
        return "NOT SHOWN"
    return "SUPPORTED"


# ------------------------------------------------------------------------------------------------------------ mechanism checks
def parse_inv(text):
    """'Predicates: a/1, b/2\\nConstants: c' -> ({(a,1),(b,2)}, {c})."""
    p_line, c_line = text.split("\n")
    preds = set()
    for part in p_line.removeprefix("Predicates: ").split(", "):
        if part:
            name, _, ar = part.rpartition("/")
            preds.add((name, int(ar)))
    cs = c_line.removeprefix("Constants: ")
    return preds, (set() if cs == "(none)" else set(cs.split(", ")))


def off_inventory(items, fol, field="inv"):
    """m3: of the reader lines that parse, the share using a name outside the prompt's inventory (canonical names)."""
    parsed = off = 0
    for it in items:
        if not it["testable"]:
            continue
        preds, consts = parse_inv(it[field])
        for r in item_lines(it, fol) or []:
            try:
                node = F.canonical(F.parse(r["raw"]))
            except F.Failure:
                continue
            parsed += 1
            off += not (F.predicates(node) <= preds and F.constants(node) <= consts)
    return {"lines_parsed": parsed, "lines_off_inventory": off, "share": off / parsed if parsed else None}


def gold_asts(it, recs, bench):
    """Gold line ASTs of an item (z18c_breaks alignment), or None if any is missing."""
    pairs, stmt = recs[it["id"]]
    glines, _ = C.gold_lines(it, pairs, stmt)
    gn = [C.parse_gold(x, bench) if isinstance(x, str) else None for x in glines]
    return None if any(x is None for x in gn) else gn


def reader_asts(lines):
    try:
        return [F.canonical(F.parse(r["raw"])) for r in lines]
    except F.Failure:
        return None


def gold_decides(gn, label, excluded):
    """Amendment 1: does the gold formalisation decide to the gold label? A solver failure counts as no (Z18 A's class
    gold_oracle_differs) and is counted in `excluded` by failure class."""
    try:
        return F.decide_ast(gn[:-1], gn[-1]) == label
    except F.Failure as e:
        excluded[e.cls] += 1
        return False


def mechanism(items, gold, fol_lines, per_item, base_per_item, recs, bench):
    """m1 (error inventory of decided-wrong items, Z18 A classes), m2 (lines equal to gold), m5 (gain items whose lines mostly differ).

    fol_lines: item -> list of reader rows (B's deciding run). per_item / base_per_item: B's and the baseline's per-item results.
    """
    right = {x["id"]: x for x in per_item}
    base_right = {x["id"]: x["correct"] for x in base_per_item}
    line_c, item_c, n_items, n_lines = Counter(), Counter(), 0, 0
    eq_lines = all_lines = 0
    gain, gain_mostly_differ = 0, 0
    excluded_gold_failure = Counter()
    for it in items:
        if it["id"] not in right:                # only scored (testable) items
            continue
        lines = fol_lines(it)
        gn = gold_asts(it, recs, bench)
        rn = reader_asts(lines) if lines and not any(r["end"] == "runaway" for r in lines) else None
        if gn is None or rn is None:
            continue
        equal = [F.to_text(r) == F.to_text(g) for r, g in zip(rn, gn)]
        eq_lines += sum(equal)
        all_lines += len(equal)
        if right[it["id"]]["correct"] and not base_right.get(it["id"], False):
            gain += 1
            gain_mostly_differ += sum(equal) < len(equal) / 2
        res = right[it["id"]]
        if res["failure"] is None and not res["correct"] and gold_decides(gn, gold[it["id"]], excluded_gold_failure):
            n_items += 1
            seen = set()
            for r, g in zip(rn, gn):
                n_lines += 1
                fl = A.flags(r, g)
                line_c.update(fl)
                seen |= fl - {"equal"}
            item_c.update(seen)
    m1 = {"items_decided_wrong_with_gold": n_items, "lines": n_lines,
          "line_share": {f: round(line_c[f] / n_lines, 4) if n_lines else None for f in A.FLAGS},
          "item_share": {f: round(item_c[f] / n_items, 4) if n_items else None for f in A.FLAGS if f != "equal"},
          "excluded_gold_failure": dict(sorted(excluded_gold_failure.items()))}
    m2 = {"lines_with_gold": all_lines, "equal": eq_lines, "share": eq_lines / all_lines if all_lines else None}
    m5 = {"gain_items_with_gold": gain, "gain_items_mostly_differ": gain_mostly_differ,
          "red_flag": gain > 0 and gain_mostly_differ > gain / 2}
    return m1, m2, m5


def baseline_mechanism(items, gold, fol, per_item, recs, bench):
    """m1 and m2 for the baseline's deciding run (Z18 keys: the sentence)."""
    def lines(it):
        rows = [fol.get(s) for s in it["sentences"] + [it["statement"]]]
        return None if any(r is None for r in rows) else rows
    m1, m2, _ = mechanism(items, gold, lines, per_item, per_item, recs, bench)
    return m1, m2


# ------------------------------------------------------------------------------------------------------------ benches
def bench_block(data, slot_out, build, bench):
    z_items, gold = C.load_items(Path(data), bench)
    inv_items = S.load_jsonl(Path(build) / f"items_inv_{bench}.jsonl")
    testable_ids = {it["id"] for it in inv_items if it["testable"]}
    recs = C.gold_records(Path(data), bench)
    runs = {}

    def arm(prefix, seeds):
        per = {}
        for s in seeds:
            fol = keyed_rows(load(Path(slot_out) / f"{prefix}_s{s}.jsonl"))
            per[s] = (score_keyed(inv_items, gold, fol), fol)
        return per
    runs["B"] = arm("inv_B", (1, 2, 3))
    runs["B_shuf"] = arm("invshuf_B", (1, 2, 3))
    k_seeds = tuple(s for s in (1, 2, 3) if (Path(slot_out) / f"invshuf_K_s{s}.jsonl").exists())
    runs["K"] = arm("invshuf_K", k_seeds)
    base = {}
    for s in (1, 2, 3):
        fol = C.load_fol(Path(data), BASE_ARM, s)
        sub = [it for it in z_items if it["id"] in testable_ids]
        base[s] = (S.score_reader(sub, gold, fol), fol)
    runs["baseline"] = base

    out = {"testable": len(testable_ids), "of": len(inv_items), "arms": {}}
    dec = {}
    for name, per in runs.items():
        sums = {s: (S.summarize(p, gold) if p is not None else None) for s, (p, _) in per.items()}
        d = deciding(sums)
        dec[name] = d
        out["arms"][name] = {"seeds": {str(s): v for s, v in sums.items()}, "deciding_seed": d}
    pi = {name: (runs[name][dec[name]][0] if dec[name] is not None else None) for name in runs}
    b_ok = all(runs["B"][s][0] is not None for s in (1, 2, 3))
    vs_k = paired(pi["B"], pi["K"]) if pi["B"] and pi["K"] else None
    vs_base = paired(pi["B"], pi["baseline"]) if pi["B"] and pi["baseline"] else None
    out["B_vs_K"], out["B_vs_baseline"] = vs_k, vs_base
    out["verdict"] = hb_verdict(len(testable_ids), b_ok, vs_k, vs_base)
    if out["verdict"] == "SUPPORTED":
        k_acc = vs_k["b_correct"]
        base_acc = vs_base["b_correct"]
        stable = all(sum(x["correct"] for x in runs["B"][s][0] if x["id"] in {y["id"] for y in pi["K"]}) > k_acc and
                     sum(x["correct"] for x in runs["B"][s][0] if x["id"] in {y["id"] for y in pi["baseline"]}) > base_acc
                     for s in (1, 2, 3))
        out["robustness"] = ("stable over seeds" if stable else "median only") + (" (K: one seed)" if len(k_seeds) == 1 else "")
    if pi["B"] and dec["B"] is not None and runs["B_shuf"].get(dec["B"], (None,))[0] is not None:
        shuf = runs["B_shuf"][dec["B"]][0]
        d = paired(pi["B"], shuf)
        gain_b = vs_base["a_correct"] - vs_base["b_correct"] if vs_base else None
        shuf_vs_base = paired(shuf, pi["baseline"]) if pi["baseline"] else None
        gain_s = shuf_vs_base["a_correct"] - shuf_vs_base["b_correct"] if shuf_vs_base else None
        out["B_shuf_same_seed"] = {"seed": dec["B"], "B_vs_B_shuf": d, "B_gain_over_baseline": gain_b,
                                   "B_shuf_gain_over_baseline": gain_s,
                                   "red_flag": bool(gain_b and gain_b > 0 and gain_s is not None and gain_s >= gain_b / 2)}
    if pi["B"]:
        fol_b = runs["B"][dec["B"]][1]
        out["m3_off_inventory"] = {"B": off_inventory(inv_items, fol_b, "inv")}
        if dec["B"] in runs["B_shuf"] and runs["B_shuf"][dec["B"]][1] is not None:
            out["m3_off_inventory"]["B_shuf"] = off_inventory(inv_items, runs["B_shuf"][dec["B"]][1], "inv_shuf")
        by_id = {it["id"]: it for it in inv_items}
        m1, m2, m5 = mechanism(z_items, gold, lambda it: item_lines(by_id[it["id"]], fol_b) if it["id"] in by_id else None,
                               pi["B"], pi["baseline"] or [], recs, bench)
        out["m1_error_inventory"] = {"B": m1}
        out["m2_lines_equal_gold"] = {"B": m2}
        out["m5_gain_items"] = m5
        out["m4_by_gold_label"] = {"B": S.summarize(pi["B"], gold)["by_gold_label"]}
        if pi["baseline"]:
            bm1, bm2 = baseline_mechanism([it for it in z_items if it["id"] in testable_ids], gold,
                                          runs["baseline"][dec["baseline"]][1], pi["baseline"], recs, bench)
            out["m1_error_inventory"]["baseline"] = bm1
            out["m2_lines_equal_gold"]["baseline"] = bm2
            out["m4_by_gold_label"]["baseline"] = S.summarize(pi["baseline"], gold)["by_gold_label"]
    return out


# ------------------------------------------------------------------------------------------------------------ C-c
def cc_block(slot_out, build, release, cb_items):
    recs = {r["id"]: r for r in S.load_jsonl(release)}
    items = S.load_jsonl(Path(build) / "items_cc.jsonl")
    cb = {r["id"]: r for r in S.load_jsonl(cb_items)}
    denom = {i for i, r in cb.items() if r["new"]["failure"] is None and not r["has_bk"]}
    gold = {it["id"]: recs[it["id"]]["label"] for it in items}
    per = {}
    for s in (1, 2, 3):
        fol = keyed_rows(load(Path(slot_out) / f"cc_R1.7_s{s}.jsonl"))
        if fol is None:
            per[s] = None
            continue
        per[s] = S.score_reader(items, gold, fol)
    if all(v is None for v in per.values()):
        return {"run": False}
    out = {"run": True, "denominator_decided_without_bk": len(denom), "seeds": {}}
    sums = {}
    for s, p in per.items():
        if p is None:
            sums[s] = None
            continue
        sub = [x for x in p if x["id"] in denom]
        sums[s] = S.summarize(sub, gold)
        out["seeds"][str(s)] = {"decided_set": sums[s], "all_202": S.summarize(p, gold)}
    d = deciding(sums)
    out["deciding_seed"] = d
    if d is not None:
        acc = sums[d]["accuracy"]
        out["HC"] = {"accuracy": acc, "reference_v0": HC_REF, "band": HC_BAND,
                     "within": abs(acc - HC_REF) <= HC_BAND, "note": "descriptive; no verdict on the reader"}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 6:
        raise SystemExit(__doc__)
    data, slot_out, build, release, cb_items, out = argv
    res = {"proverh (primary)": bench_block(data, slot_out, build, "proverh"),
           "folio (secondary)": bench_block(data, slot_out, build, "folio"),
           "C-c": cc_block(slot_out, build, release, cb_items)}
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v.get("verdict", v.get("HC")) for k, v in res.items()}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
