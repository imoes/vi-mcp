"""Z18FB descriptive follow-up (after the verdict; post hoc, gates nothing): the constant-answer reference and per-label recall.

usage: z18fb_labels.py SLOT_OUT FB_BUILD DATA_DIR OUT.json

The constant answer says "Uncertain" for every item. For each arm and seed it reports:
- recall per gold label (right / items with that gold label);
- the distribution of predicted labels, for arms that carry a prediction ("none" = no answer);
- an exact one-sided McNemar test of the arm against the constant answer.

Arms:
- the baseline R1.7, per seed;
- W alone, per seed;
- the fallback, per seed (W, or the baseline's deciding run where W's theory is inconsistent; z18v_step1.fallback);
- the W-other fallback, per seed (complete files only, as in z18fb_score.control_block).

Every per-item list is built by the same frozen functions z18fb_score.score uses; nothing is re-decided here.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18fb_score as FS       # noqa: E402

CONSTANT = "Uncertain"
LABELS = ("True", "False", "Uncertain")


def constant_arm(ids, gold, label=CONSTANT):
    return [{"id": i, "pred": label, "correct": gold[i] == label} for i in ids]


def label_table(per_item, gold):
    """-> {label: {"right", "of", "recall"}} over the gold labels, plus the predicted-label counts when 'pred' is present."""
    of = Counter(gold[x["id"]] for x in per_item)
    right = Counter(gold[x["id"]] for x in per_item if x["correct"])
    out = {"recall": {g: {"right": right[g], "of": of[g], "recall": right[g] / of[g] if of[g] else None} for g in LABELS},
           "correct": sum(x["correct"] for x in per_item), "n": len(per_item)}
    if per_item and all("pred" in x for x in per_item):
        out["predicted"] = dict(sorted(Counter(x["pred"] if x["pred"] is not None else "none" for x in per_item).items()))
    return out


def arm_block(per_item, gold, const):
    return dict(label_table(per_item, gold), vs_constant=FS.IS.paired(per_item, const))


def run(slot_out, fb_build, data):
    so, data = Path(slot_out), Path(data)
    items = FS.S.load_jsonl(Path(fb_build) / f"v_items_{FS.BENCH}.jsonl")
    z_items, gold = FS.C.load_items(data, FS.BENCH)
    if [it["id"] for it in items] != [it["id"] for it in z_items]:
        raise SystemExit("v_items_medium and items_medium differ in their ids")
    testable = {it["id"] for it in items if it["testable"]}
    b_per, b_sums, b_dec = FS.baseline_runs(data, [it for it in z_items if it["id"] in testable], gold)
    if b_dec is None:
        raise SystemExit("a baseline run does not score")
    base_dec = b_per[b_dec]
    const = constant_arm(sorted(testable, key=str), gold)
    out = {"constant": dict(label_table(const, gold), answer=CONSTANT), "baseline_deciding_seed": b_dec, "seeds": {}}
    for s in FS.SEEDS:
        blk = {"baseline": arm_block(b_per[s], gold, const)}
        per = FS.VS.score_written(items, gold, FS.load(so / f"w_s{s}_{FS.BENCH}.jsonl"),
                                  FS.IS.keyed_rows(FS.load(so / f"inv_W_s{s}.jsonl")), "writer_unparsed")
        if per is not None:
            fb, _ = FS.ST.fallback(per, base_dec)
            blk["W"] = arm_block(per, gold, const)
            blk["fallback"] = arm_block(fb, gold, const)
        wo_items = FS.load(so / f"wother_s{s}_{FS.BENCH}.jsonl")
        rows = FS.load(so / f"inv_Wother_s{s}.jsonl")
        if wo_items is not None and FS.completeness(rows, FS.expected_reader_keys(wo_items))["state"] == "complete":
            wper = FS.VS.score_written(items, gold, wo_items, FS.IS.keyed_rows(rows), "partner_unparsed")
            if wper is not None:
                blk["W_other_fallback"] = arm_block(FS.ST.fallback(wper, base_dec)[0], gold, const)
        out["seeds"][str(s)] = blk
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        raise SystemExit(__doc__)
    res = run(*argv[:3])
    Path(argv[3]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    c = res["constant"]
    print(f"constant '{CONSTANT}': {c['correct']}/{c['n']}")
    for s, blk in res["seeds"].items():
        for arm, a in blk.items():
            r, v = a["recall"], a["vs_constant"]
            print(f"s{s} {arm:17s} {a['correct']:3d}  T {r['True']['right']}/{r['True']['of']}  F {r['False']['right']}/{r['False']['of']}"
                  f"  U {r['Uncertain']['right']}/{r['Uncertain']['of']}  vs const {v['a_only']}:{v['b_only']} p={v['p_one_sided']:.3g}"
                  + (f"  pred {a['predicted']}" if "predicted" in a else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
