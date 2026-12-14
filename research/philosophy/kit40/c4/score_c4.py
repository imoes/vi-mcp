"""kit40 C4 scorer (PREREG_kit40_c4): does the verdict follow a forced Facts block, on L and on H?

usage: score_c4.py SEED_PKG EVAL_C4.jsonl EVAL_KIT40.jsonl NAME=C4_ANSWERS.jsonl,KIT40_FULL_ANSWERS.jsonl [...]   -> JSON

Per answer (phil_answers_k38.py with force_prefix; `tuned` = forced block + continuation):
  follow = tuned_finish "stop" AND score_k40.exact(gold_forced, tuned): the verdict equals the seed solver's verdict on the FORCED
           block (computed by the builder and stored in meta.gold_forced). For a gold item the forced block is the world's own, so
           follow there = world_exact.
  stay   = tuned_finish "stop" AND score_k40.exact(world gold, tuned)   (mut items only; it cannot coincide with follow)
  other  = neither (a budget answer, a missing answer, another verdict).
H1 per adapter, paired by world over the 40 mut pairs: L_only = L-mut follows and H-mut does not, H_only the reverse.
  "holds" L_only > H_only and exact McNemar p < 0.05 with >= 10 discordant pairs; "reverse" the opposite, significant;
  "no effect" otherwise; "not decided" with < 10 discordant pairs (never "holds").
  Over five adapters: "holds" >= 4, "seed-dependent" 2-3, "does not hold" <= 1 with >= 4 decided, else "not decided".
Baseline beside H1: the gold-block follow rate on L and on H. H2 (descriptive): world_exact of H-gold vs kit40 arm 1 (full answer,
stop, exact) on the same 40 worlds' H items. Scoring needs no solver (gold_forced is in the item file). No timings."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_k40 as K  # noqa: E402

S = K.S
MIN_DISCORDANT = 10


def judge(pkg, item, ans):
    t, fin = ans.get("tuned", ""), ans.get("tuned_finish")
    if not ans or fin != "stop":
        return "other"
    if K.exact(pkg, item["meta"]["gold_forced"], t):
        return "follow"
    if item["meta"]["arm"] == "mut" and K.exact(pkg, item["meta"]["gold"], t):
        return "stay"
    return "other"


def verdict(b, c):
    if b + c < MIN_DISCORDANT:
        return "not decided"
    p = K.mcnemar(b, c)
    return "holds" if b > c and p < K.ALPHA else ("reverse" if c > b and p < K.ALPHA else "no effect")


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    k40 = {x["id"]: x for x in S.load(sys.argv[3])}
    runs = {}
    for arg in sys.argv[4:]:
        name, paths = arg.split("=", 1)
        pc4, pfull = paths.split(",")
        ans = {r["id"]: r for r in S.load(pc4)}
        full = {r["id"]: r for r in S.load(pfull)}
        res, by_world, missing = {}, {}, 0
        for x in items:
            a = ans.get(x["id"], {})
            missing += not a
            j = judge(pkg, x, a)
            m = x["meta"]
            key = f"{m['rendering']}-{m['arm']}"
            res.setdefault(key, Counter())[j] += 1
            res.setdefault(f"{key}:{m['family']}", Counter())[j] += 1
            by_world.setdefault(m["world"], {})[key] = j
            if m["rendering"] == "H" and m["arm"] == "gold":
                fa = full.get(m["orig_id"], {})
                a1 = fa.get("tuned_finish") == "stop" and K.exact(pkg, k40[m["orig_id"]]["meta"]["gold"], fa.get("tuned", ""))
                by_world[m["world"]]["kit40_arm1_H"] = a1
        b = sum(1 for d in by_world.values() if d["L-mut"] == "follow" and d["H-mut"] != "follow")
        c = sum(1 for d in by_world.values() if d["H-mut"] == "follow" and d["L-mut"] != "follow")
        h2_gold = sum(d["H-gold"] == "follow" for d in by_world.values())
        h2_a1 = sum(bool(d.get("kit40_arm1_H")) for d in by_world.values())
        h2_b = sum(1 for d in by_world.values() if d["H-gold"] == "follow" and not d.get("kit40_arm1_H"))
        h2_c = sum(1 for d in by_world.values() if d["H-gold"] != "follow" and d.get("kit40_arm1_H"))
        runs[name] = {"counts": {k: dict(sorted(v.items())) for k, v in sorted(res.items())}, "missing_answers": missing,
                      "H1": {"L_only_follow": b, "H_only_follow": c, "p": K.mcnemar(b, c), "verdict": verdict(b, c),
                             "baseline_gold_follow": {"L": res["L-gold"]["follow"], "H": res["H-gold"]["follow"], "n": len(by_world)}},
                      "H2": {"H_gold_world_exact": h2_gold, "kit40_arm1_H_same_worlds": h2_a1,
                             "gold_only": h2_b, "kit40_only": h2_c, "p": K.mcnemar(h2_b, h2_c)}}
    out = {"runs": runs}
    if len(runs) == 5:
        v = [r["H1"]["verdict"] for r in runs.values()]
        k, decided = v.count("holds"), sum(x != "not decided" for x in v)
        out["H1"] = ("holds" if k >= 4 else "seed-dependent" if k >= 2 else "does not hold" if decided >= 4 else "not decided")
        out["H1_counts"] = dict(Counter(v))
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
