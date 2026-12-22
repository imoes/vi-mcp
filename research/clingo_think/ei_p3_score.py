"""PREREG_CT_EI_DRAFT P3 scoring, on the CPU host (the generating hosts only write programs). For each question: the greedy
program accepted by ei_verifier.verify? how many of the K samples are accepted (a hit = at least one)? "learnable" = a hit while
greedy is wrong; distinct sample texts; distinct accepted texts; mean token entropy of the samples. Per (band, seed) the shares,
per band the median over seeds, and the P3 rule fixed in the draft (§7):
  a band qualifies iff median greedy accuracy <= 0.8 AND median hit share >= 0.10 AND median learnable share >= 0.05;
  the selected band is the first qualifying one in the order given (shallowest first); none -> the stage is not frozen.
A sample that hit the token budget counts as not accepted. The coordinator runs this before anyone else reads the outputs.
usage: ei_p3_score.py QUESTIONS.jsonl --bands A13,A4,A5 OUT1.jsonl [OUT2.jsonl ...] -> JSON on stdout"""
import argparse
import collections
import json
import statistics

import ei_verifier as V

RULE = {"greedy_max": 0.8, "hit_min": 0.10, "learnable_min": 0.05}


def score_question(item, rec):
    g = rec["greedy"]
    g_ok = (not g["budget_hit"]) and V.verify(item, g["text"])["accept"]
    acc = []
    for s in rec["samples"]:
        acc.append((not s["budget_hit"]) and V.verify(item, s["text"])["accept"])
    ents = [s["entropy"] for s in rec["samples"] if s.get("entropy") is not None]
    return {"id": item["id"], "band": item["band"], "seed": rec["seed"], "greedy_ok": g_ok, "accepted": sum(acc), "k": len(acc),
            "hit": any(acc), "learnable": any(acc) and not g_ok,
            "distinct": len({s["text"] for s in rec["samples"]}),
            "distinct_accepted": len({s["text"] for s, ok in zip(rec["samples"], acc) if ok}),
            "budget_hits": sum(1 for s in rec["samples"] if s["budget_hit"]),
            "mean_entropy": round(statistics.fmean(ents), 6) if ents else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("questions"); ap.add_argument("outs", nargs="+"); ap.add_argument("--bands", required=True)
    a = ap.parse_args()
    items = {(j := json.loads(x))["id"]: j for x in open(a.questions, encoding="utf-8")}
    per = []
    for p in a.outs:
        for line in open(p, encoding="utf-8"):
            rec = json.loads(line)
            per.append(score_question(items[rec["id"]], rec))
    groups = collections.defaultdict(list)
    for q in per:
        groups[(q["band"], q["seed"])].append(q)
    by = {}
    for (band, seed), qs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        n = len(qs)
        ents = [q["mean_entropy"] for q in qs if q["mean_entropy"] is not None]
        by.setdefault(band, {})[str(seed)] = {
            "questions": n, "greedy_acc": round(sum(q["greedy_ok"] for q in qs) / n, 4),
            "hit_share": round(sum(q["hit"] for q in qs) / n, 4), "learnable_share": round(sum(q["learnable"] for q in qs) / n, 4),
            "mean_accepted_of_k": round(statistics.fmean(q["accepted"] for q in qs), 3),
            "mean_distinct": round(statistics.fmean(q["distinct"] for q in qs), 3),
            "mixed_groups_share": round(sum(0 < q["accepted"] < q["k"] for q in qs) / n, 4),
            "budget_hit_samples": sum(q["budget_hits"] for q in qs),
            "mean_token_entropy": round(statistics.fmean(ents), 6) if ents else None,
            "max_token_entropy": round(max(ents), 6) if ents else None}
    bands = {}
    selected = None
    for band in a.bands.split(","):
        seeds = by.get(band, {})
        if not seeds:
            bands[band] = {"measured": False}
            continue
        med = {k: statistics.median(s[k] for s in seeds.values()) for k in ("greedy_acc", "hit_share", "learnable_share")}
        ok = med["greedy_acc"] <= RULE["greedy_max"] and med["hit_share"] >= RULE["hit_min"] and med["learnable_share"] >= RULE["learnable_min"]
        bands[band] = {"median_over_seeds": med, "qualifies": ok}
        if ok and selected is None:
            selected = band
    print(json.dumps({"engine": V.check_engine(), "rule": RULE, "by_band_and_seed": by, "bands": bands, "selected_band": selected,
                      "questions_scored": len(per)}, indent=1))


if __name__ == "__main__":
    main()
