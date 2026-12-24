"""Z18 scoring (PREREG_Z18.md §7, §8 step 5), CPU, after both slots. The coordinator counts first, then I recount.

usage: z18_score.py ITEMS_DIR OUTS_DIR GATE0_SUMMARY OUT.json
  ITEMS_DIR      items_<bench>.jsonl and gold_<bench>.jsonl (z18_data.py items)
  OUTS_DIR       fol_<arm>_s<seed>.jsonl (reader arms, one file over all benches) and label_<arm>_s<seed>_<bench>.jsonl (arm E)
  GATE0_SUMMARY  gate0_summary.json: G0-PW failed -> NO TEST; G0-PQ failed -> ProverQA-hard not scored; G0-FO failed -> FOLIO not scored
Every failure class counts as wrong; a missing output makes that arm/seed/bench UNDETERMINED.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F    # noqa: E402
import z18_pwfc as P   # noqa: E402

ARMS = {"R1.7": "reader", "R0.6": "reader", "E1.7": "label"}
SEEDS = (1, 2, 3)
BENCHES = ("pronto", "proverh", "folio", "pw", "easy", "medium")
BAR = {"pronto": 0.6440, "proverh": 0.4300, "folio": 0.4039}
PW_CLAUSE = 0.6867
Z = 1.959963984540054


def wilson_lower(k, n, z=Z):
    if n == 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def mcnemar_one_sided(b, c):
    """Exact one-sided p for 'first better': P(X >= b), X ~ Binomial(b + c, 1/2). b: first right only, c: second right only."""
    n = b + c
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(b, n + 1)) / 2 ** n


def needed(bar, n):
    """Smallest k whose Wilson lower bound exceeds the bar, or None if no k of n can."""
    return next((k for k in range(n + 1) if wilson_lower(k, n) > bar), None)


def load_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def score_reader(items, gold, fol, label_fn="clingo"):
    """-> per item {'id', 'pred', 'failure', 'correct'}; None if any needed line is missing."""
    out = []
    for it in items:
        lines = []
        for s in it["sentences"] + [it["statement"]]:
            if s not in fol:
                return None
            lines.append(fol[s])
        if any(x["end"] == "runaway" for x in lines):
            res = {"label": None, "failure": "runaway"}
        elif label_fn == "clingo":
            res = F.decide([x["raw"] for x in lines[:-1]], lines[-1]["raw"])
        else:
            res = P.label([x["raw"] for x in lines[:-1]], lines[-1]["raw"])
        out.append({"id": it["id"], "pred": res["label"], "failure": res["failure"], "correct": res["label"] == gold[it["id"]]})
    return out


def score_label(items, gold, rows):
    by = {r["key"]: r for r in rows}
    out = []
    for it in items:
        r = by.get(it["id"])
        if r is None:
            return None
        if r["end"] == "runaway":
            pred, fail = None, "runaway"
        else:
            letter = r["raw"].strip()[:1]
            pred = it["letters"].get(letter)
            fail = None if pred else "unparsed"
        out.append({"id": it["id"], "pred": pred, "failure": fail, "correct": pred == gold[it["id"]]})
    return out


def summarize(per_item, gold):
    n = len(per_item)
    k = sum(x["correct"] for x in per_item)
    answered = [x for x in per_item if x["failure"] is None]
    by_label = Counter((gold[x["id"]], x["correct"]) for x in per_item)
    return {"n": n, "correct": k, "accuracy": k / n if n else 0.0, "wilson_lower": wilson_lower(k, n),
            "yield": len(answered) / n if n else 0.0,
            "accuracy_on_answered": sum(x["correct"] for x in answered) / len(answered) if answered else 0.0,
            "failures": dict(Counter(x["failure"] for x in per_item if x["failure"])),
            "by_gold_label": {f"{g}:{'right' if c else 'wrong'}": v for (g, c), v in sorted(by_label.items())}}


def median_seed(results):
    """results: {seed: summary or None}. The seed with the median accuracy (ties by seed number); None if any seed is missing."""
    if any(results.get(s) is None for s in SEEDS):
        return None
    order = sorted(SEEDS, key=lambda s: (results[s]["accuracy"], s))
    return order[1]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    items_dir, outs_dir, gate_path, out_path = (Path(a) for a in argv)
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    report = {"gate0": {k: gate.get(k, {}).get("pass") for k in ("G0-PW", "G0-PQ", "G0-FO")}, "arms": {}, "decision": {}}
    if not report["gate0"]["G0-PW"]:
        report["decision"]["outcome"] = "NO TEST (G0-PW failed)"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return 0
    items = {b: load_jsonl(items_dir / f"items_{b}.jsonl") for b in BENCHES}
    gold = {b: {g["id"]: g["gold"] for g in load_jsonl(items_dir / f"gold_{b}.jsonl")} for b in BENCHES}
    per = {}
    for arm, kind in ARMS.items():
        report["arms"][arm] = {}
        for seed in SEEDS:
            if kind == "reader":
                path = outs_dir / f"fol_{arm}_s{seed}.jsonl"
                fol = {r["key"]: r for r in load_jsonl(path)} if path.exists() else {}
            for b in BENCHES:
                if kind == "reader":
                    res = score_reader(items[b], gold[b], fol)
                else:
                    path = outs_dir / f"label_{arm}_s{seed}_{b}.jsonl"
                    res = score_label(items[b], gold[b], load_jsonl(path)) if path.exists() else None
                per[(arm, seed, b)] = res
                report["arms"][arm].setdefault(b, {})[seed] = summarize(res, gold[b]) if res is not None else None
                if kind == "reader" and b == "pw":
                    fc = score_reader(items[b], gold[b], fol, label_fn="forward") if res is not None else None
                    report["arms"][arm][b][f"{seed}_forward_chaining_secondary"] = summarize(fc, gold[b]) if fc else None
    for arm in ARMS:
        for b in BENCHES:
            report["arms"][arm][b]["median_seed"] = median_seed({s: report["arms"][arm][b][s] for s in SEEDS})
    d = report["decision"]
    scored = {"pronto": True, "proverh": bool(report["gate0"]["G0-PQ"]), "folio": bool(report["gate0"]["G0-FO"])}
    d["needed"] = {b: f"{needed(BAR[b], len(items[b]))}/{len(items[b])}" for b in BAR}
    beaten = {}
    for b in ("pronto", "proverh", "folio"):
        ms = report["arms"]["R1.7"][b]["median_seed"]
        if not scored[b]:
            beaten[b] = "not scored (gate failed)"
            continue
        if ms is None:
            beaten[b] = "UNDETERMINED (missing output)"
            continue
        s = report["arms"]["R1.7"][b][ms]
        beaten[b] = s["wilson_lower"] > BAR[b]
        em = report["arms"]["E1.7"][b]["median_seed"]
        if em is not None:
            r_items, e_items = per[("R1.7", ms, b)], per[("E1.7", em, b)]
            bb = sum(r["correct"] and not e["correct"] for r, e in zip(r_items, e_items))
            cc = sum(e["correct"] and not r["correct"] for r, e in zip(r_items, e_items))
            diff = s["accuracy"] - report["arms"]["E1.7"][b][em]["accuracy"]
            p = mcnemar_one_sided(bb, cc)
            d.setdefault("clingo_qualifier", {})[b] = {"R_minus_E": diff, "b": bb, "c": cc, "p_one_sided": p,
                                                       "clingo_not_shown": diff <= 0 or p >= 0.05}
    d["beaten"] = beaten
    fo = report["arms"]["R1.7"]["folio"]
    if scored["folio"] and fo["median_seed"] is not None:
        k = fo[fo["median_seed"]]["correct"]
        d["folio_203"] = {"k_minus_1_over_203": (k - 1) / 203, "wilson_lower": wilson_lower(max(k - 1, 0), 203)}
    main_two = [beaten["pronto"], beaten["proverh"]]
    if any(not isinstance(x, bool) for x in main_two):
        d["outcome"] = "UNDETERMINED (" + "; ".join(f"{b}: {beaten[b]}" for b in ("pronto", "proverh")
                                                  if not isinstance(beaten[b], bool)) + ")"
    elif all(main_two):
        d["outcome"] = "PASS"
    else:
        d["outcome"] = "FALSIFIED (" + ", ".join(b for b in ("pronto", "proverh") if not beaten[b]) + " not beaten)"
    pw = report["arms"]["R0.6"]["pw"]
    if pw["median_seed"] is not None:
        acc = pw[pw["median_seed"]]["accuracy"]
        d["clause_0_6B"] = {"accuracy": acc, "bar": PW_CLAUSE, "falsified": acc < PW_CLAUSE, "label": "weak, in-distribution"}
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(d, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
