"""Z18 step 2 scorer (PREREG_Z18FB.md §4, §5, §6), CPU, after the slot's hashes went to the coordinator and it unsealed them.

usage: z18fb_score.py baseline DATA_DIR                        the R1.7 medium counts per seed and the pin check (no slot data)
       z18fb_score.py gate SLOT_OUT FB_BUILD DATA_DIR OUT.json  the one gate list (§4) only
       z18fb_score.py score SLOT_OUT FB_BUILD DATA_DIR OUT.json gate, then verdict (§5) and controls (§6)
  SLOT_OUT  the slot's out/: lstar.json, vocab_V_s*.jsonl, w_s*_medium.jsonl, wother_s*_medium.jsonl, inv_W_s*.jsonl,
            inv_Wother_s*.jsonl
  FB_BUILD  the build of z18fb_data.py (v_items_medium.jsonl: ids, testable flags, partners)
  DATA_DIR  the Z18 data directory (z18c_breaks.PATHS: the frozen R1.7 outputs, items_medium, gold_medium)

The gate can only make the result NOT TESTABLE; it never changes a count. Every failure of W counts as wrong; only `inconsistent`
is routed (z18v_step1.fallback). W-other is a control: it is used only when complete, and it never changes the verdict.
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_score as S          # noqa: E402
import z18c_breaks as C        # noqa: E402
import z18inv_score as IS      # noqa: E402
import z18v_gate_a1 as G       # noqa: E402
import z18v_score as VS        # noqa: E402
import z18v_step1 as ST        # noqa: E402

BENCH = "medium"
SEEDS = (1, 2, 3)
ALPHA = 0.05
MAX_INFRA = G.MAX_INFRA        # 5 items = 1 % of the 500 medium items
BASELINE = "R1.7"
BASELINE_PINS = {              # the frozen Z18 R1.7 outputs (combined over benches, keyed by sentence text)
    1: "422e8c4fee322da6298b2e9b3c2a06ee520dc340954afffc61032bc253eecf5c",
    2: "3245d82a8f3fff61734384b88746727fdd0c76ae39dec8ba1a25be3c44cedda0",
    3: "daaec4308ebfefb8403f43dbe42d942034402c24bbc45f68f7ebe357809d1e17",
}
BASELINE_EXPECTED = {"deciding_seed": 2, "correct": {1: 193, 2: 195, 3: 199}}   # RESULT_Z18 lines 91-93, already known (§2)


def load(path):
    p = Path(path)
    return S.load_jsonl(p) if p.exists() else None


def file_sha(path):
    p = Path(path)
    return sha256(p.read_bytes()).hexdigest() if p.exists() else None


def expected_reader_keys(w_items):
    return {f"{it['id']}#{i}" for it in w_items for i in range(len(it["sentences"]) + 1)}


def completeness(rows, expected):
    """-> 'missing' | 'partial' | 'complete', with the counts (a row key outside `expected` is counted, never used)."""
    if rows is None:
        return {"state": "missing", "rows": 0, "expected": len(expected), "missing_keys": len(expected)}
    keys = {str(r["key"]) for r in rows}
    gap = len(expected - keys)
    return {"state": "complete" if gap == 0 else "partial", "rows": len(rows), "expected": len(expected), "missing_keys": gap,
            "unexpected_keys": len(keys - expected)}


# ------------------------------------------------------------------------------------------------------------ gate (§4)
def gate(slot_out, testable, data):
    """The one gate list. testable: the set of testable item ids (all 500 for medium)."""
    so = Path(slot_out)
    res = {"max_infra": MAX_INFRA, "seeds": {}, "reasons": [], "baseline_pins": {}}
    for s in SEEDS:
        got = file_sha(Path(data) / C.PATHS["fol"].format(arm=BASELINE, seed=s))
        res["baseline_pins"][str(s)] = got == BASELINE_PINS[s]
        if got != BASELINE_PINS[s]:
            res["reasons"].append(f"baseline {BASELINE} s{s}: the frozen output file is missing or differs from its pin")
    ls = G.lstar(so / "lstar.json")
    res["lstar"] = ls
    if ls is None:
        res["reasons"].append("preflight L* missing")
        res["gate"] = "NOT TESTABLE"
        return res
    threshold = G.LONG_SHARE * ls["L_star"]
    res["threshold_total_len"] = threshold
    # Row keys are compared as strings (completeness: str(key); G.touched: G.item_of -> str), the medium item ids are
    # integers: compare both as strings (amendment 1, PREREG_Z18FB §12).
    testable = {str(i) for i in testable}
    for s in SEEDS:
        blk = {}
        vocab = load(so / f"vocab_V_s{s}.jsonl")
        w_items = load(so / f"w_s{s}_{BENCH}.jsonl")
        inv_w = load(so / f"inv_W_s{s}.jsonl")
        blk["vocab_V"] = completeness(vocab, set(testable))
        blk["w_items"] = {"state": "missing" if w_items is None else "present", "rows": len(w_items or [])}
        blk["inv_W"] = (completeness(inv_w, expected_reader_keys(w_items)) if w_items is not None
                        else {"state": "missing" if inv_w is None else "unusable (no item file)", "rows": len(inv_w or [])})
        for name, st in (("vocab V", blk["vocab_V"]), ("W item file", blk["w_items"]), ("W reader", blk["inv_W"])):
            if st["state"] not in ("complete", "present"):
                res["reasons"].append(f"seed {s}: {name} output is {st['state']}")
        tv, tw = G.touched(vocab, testable, threshold), G.touched(inv_w, testable, threshold)
        blk["oom"] = {"vocab_V": {k: len(v) for k, v in tv.items()}, "inv_W": {k: len(v) for k, v in tw.items()}}
        blk["gate_infra_items"] = len(tv["infra"] | tw["infra"])
        if blk["gate_infra_items"] > MAX_INFRA:
            res["reasons"].append(f"seed {s}: {blk['gate_infra_items']} items touched by infrastructure OOM (> {MAX_INFRA})")
        res["seeds"][str(s)] = blk
    res["gate"] = "NOT TESTABLE" if res["reasons"] else "TESTABLE"
    return res


# ------------------------------------------------------------------------------------------------------------ verdict (§5)
def verdict(gate_ok, vs_base):
    if not gate_ok or vs_base is None:
        return "NOT TESTABLE"
    if vs_base["a_correct"] <= vs_base["b_correct"]:
        return "FALSIFIED"
    if vs_base["p_one_sided"] >= ALPHA:
        return "NOT SHOWN"
    return "SUPPORTED"


def acc(per_item):
    n = len(per_item)
    k = sum(x["correct"] for x in per_item)
    return {"n": n, "correct": k, "accuracy": k / n if n else 0.0}


def baseline_runs(data, items, gold):
    per = {s: S.score_reader(items, gold, C.load_fol(Path(data), BASELINE, s)) for s in SEEDS}
    sums = {s: (S.summarize(p, gold) if p is not None else None) for s, p in per.items()}
    return per, sums, S.median_seed(sums)


def control_block(slot_out, s, items, gold, base_dec):
    """W-other with the same fallback; used only if its item file and its reader file are complete."""
    so = Path(slot_out)
    wo_items = load(so / f"wother_s{s}_{BENCH}.jsonl")
    rows = load(so / f"inv_Wother_s{s}.jsonl")
    if wo_items is None:
        return {"state": "missing", "reader_rows": len(rows or []), "used": False}
    st = completeness(rows, expected_reader_keys(wo_items))
    if st["state"] != "complete":
        return dict(st, used=False)
    per = VS.score_written(items, gold, wo_items, IS.keyed_rows(rows), "partner_unparsed")
    if per is None:
        return dict(st, state="partial", used=False)
    blk = ST.arm_block(per, base_dec)
    return dict(st, used=True, summary=S.summarize(per, gold), **blk)


def score(slot_out, fb_build, data):
    so, data = Path(slot_out), Path(data)
    items = S.load_jsonl(Path(fb_build) / f"v_items_{BENCH}.jsonl")
    z_items, gold = C.load_items(data, BENCH)
    if [it["id"] for it in items] != [it["id"] for it in z_items]:
        raise SystemExit("v_items_medium and items_medium differ in their ids")
    testable = {it["id"] for it in items if it["testable"]}
    g = gate(so, testable, data)
    out = {"gate": g, "testable": len(testable), "of": len(items), "seeds": {}}
    b_per, b_sums, b_dec = baseline_runs(data, [it for it in z_items if it["id"] in testable], gold)
    out["baseline"] = {"seeds": {str(s): b_sums[s] for s in SEEDS}, "deciding_seed": b_dec,
                       "expected": BASELINE_EXPECTED}
    if b_dec is None:
        out["verdict"] = "NOT TESTABLE"
        out["reason"] = "a baseline run does not score"
        return out
    base_dec = b_per[b_dec]
    fb_per, fb_acc = {}, {}
    for s in SEEDS:
        w_items = load(so / f"w_s{s}_{BENCH}.jsonl")
        per = VS.score_written(items, gold, w_items, IS.keyed_rows(load(so / f"inv_W_s{s}.jsonl")), "writer_unparsed")
        blk = {"W": None, "fallback": None, "W_other": control_block(so, s, items, gold, base_dec)}
        if per is not None:
            fb, routed = ST.fallback(per, base_dec)
            fb_per[s], fb_acc[s] = fb, acc(fb)
            blk["W"] = S.summarize(per, gold)
            blk["fallback"] = dict(ST.arm_block(per, base_dec), vs_baseline=IS.paired(fb, base_dec))
        out["seeds"][str(s)] = blk
    dec = S.median_seed({s: fb_acc.get(s) for s in SEEDS})
    vs_base = IS.paired(fb_per[dec], base_dec) if dec is not None else None
    out["deciding_seed"] = dec
    out["fallback_vs_baseline"] = vs_base
    out["verdict"] = verdict(g["gate"] == "TESTABLE", vs_base)
    if dec is not None:
        out["robustness"] = ("stable over seeds" if all(out["seeds"][str(s)]["fallback"]["vs_baseline"]["a_correct"] >
                                                        out["seeds"][str(s)]["fallback"]["vs_baseline"]["b_correct"] and
                                                        out["seeds"][str(s)]["fallback"]["vs_baseline"]["p_one_sided"] < ALPHA
                                                        for s in SEEDS) else "median only")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "baseline":
        data = Path(argv[1])
        z_items, gold = C.load_items(data, BENCH)
        _, sums, dec = baseline_runs(data, z_items, gold)
        pins = {s: file_sha(data / C.PATHS["fol"].format(arm=BASELINE, seed=s)) == BASELINE_PINS[s] for s in SEEDS}
        print(json.dumps({"pins_ok": pins, "correct": {s: sums[s]["correct"] if sums[s] else None for s in SEEDS},
                          "n": {s: sums[s]["n"] if sums[s] else None for s in SEEDS}, "deciding_seed": dec}))
        return 0
    if len(argv) == 5 and argv[0] in ("gate", "score"):
        slot_out, fb_build, data, out = argv[1:]
        if argv[0] == "gate":
            items = S.load_jsonl(Path(fb_build) / f"v_items_{BENCH}.jsonl")
            res = gate(slot_out, {it["id"] for it in items if it["testable"]}, data)
            summary = {"gate": res["gate"], "reasons": res["reasons"]}
        else:
            res = score(slot_out, fb_build, data)
            summary = {"gate": res["gate"]["gate"], "verdict": res["verdict"], "deciding_seed": res.get("deciding_seed")}
        Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(json.dumps(summary))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
