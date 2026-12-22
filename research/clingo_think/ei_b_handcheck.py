"""PREREG_CT_EI_B §6 hand-check sets (DRAFT until frozen; CPU host, after the recount, before any report). Same classify as
ei_b_score.py (ei_b_verify.verify via PersistentVerifier; a budget hit is never correct; uninformative blind items removed).
Set 1 (the rule of PREREG_CT_EI_A §4): per seed and depth, if the start adapter solves 0 blind items at that depth, every blind
item at that depth that a final arm (a_tot, a_fin, b, c) solves.
Set 2 (seeded sample, tag "ct-ei:B:hand:s<seed>"): per seed up to 10 blind items that b solves and a_tot does not, up to 10 that
c solves and b does not, and up to 10 kept self-generated programs each of b and c.
Every listed program also gets a code search for a counter-example on 2,000 dense fact sets of another tag ("ct-ei:B:hand");
a found one is reported with the fact set. The hand reading compares each program with gold rule by rule.
usage: ei_b_handcheck.py BLIND.jsonl TRAIN.jsonl RESULTS_DIR OUT.json [--seeds 0,1,2]"""
import argparse
import gzip
import json
import random
from collections import defaultdict
from pathlib import Path

import ei_verifier as V

N_PER_CLASS, N_SEARCH = 10, 2000


def jload(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def ok(item, g, pv):
    import ei_b_verify as BV  # noqa: PLC0415
    return (not g["budget_hit"]) and BV.verify(item, g["text"], runner=pv)["accept"]


def counter_example(item, prog, pv):
    """first of N_SEARCH dense fact sets (own tag) where prog and gold differ, or None"""
    rnd = random.Random(f"ct-ei:B:hand:{item['id']}")
    sets = [V.dense_facts(rnd, item) for _ in range(N_SEARCH)]
    for lo in range(0, N_SEARCH, 200):  # chunks of 200, so the runner's per-call time limit holds as in audit2
        r = V._decide(item, prog, sets[lo:lo + 200], V.check_engine(), V.TIME_LIMIT_S, item_first=False, runner=pv)
        if not r["accept"]:
            named = r["checked"] and not r["reason"].startswith("timeout")  # a timeout names no single fact set
            return {"reason": r["reason"], "facts": sets[lo + r["checked"] - 1] if named else None}
    return None


def entry(kind, s, arm, it, prog, pv):
    return {"set": kind, "seed": s, "arm": arm, "id": it["id"], "depth": it["depth"], "problem": it["problem"], "gold": it["G"],
            "program": prog, "counter_example": counter_example(it, prog, pv)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blind"); ap.add_argument("train"); ap.add_argument("results"); ap.add_argument("out")
    ap.add_argument("--seeds", default="0,1,2")
    a = ap.parse_args()
    import ei_b_score  # noqa: PLC0415
    blind = {(j := json.loads(x))["id"]: j for x in open(a.blind, encoding="utf-8")}
    import ei_b_verify as BV  # noqa: PLC0415
    blind = {i: it for i, it in blind.items() if i not in ei_b_score.EXCLUDED and BV.informative(it)}
    train = {(j := json.loads(x))["id"]: j for x in open(a.train, encoding="utf-8")}
    res = Path(a.results)
    rep = {"seeds": {}, "items": []}
    with V.PersistentVerifier() as pv:
        for s in [int(x) for x in a.seeds.split(",")]:
            d = res / f"s{s}"
            ev = {arm: {r["id"]: r["greedy"] for r in jload(d / f"eval_{arm}.jsonl.gz") if r["id"] in blind} for arm in ("start", "a_tot", "a_fin", "b", "c")}
            right = {arm: {i for i, g in gs.items() if ok(blind[i], g, pv)} for arm, gs in ev.items()}
            n_d, c_d = defaultdict(int), defaultdict(int)
            for i in ev["start"]:
                n_d[blind[i]["depth"]] += 1
                c_d[blind[i]["depth"]] += i in right["start"]
            zero = sorted(k for k in n_d if c_d[k] == 0)
            rep["seeds"][s] = {"start_correct_by_depth": {k: [c_d[k], n_d[k]] for k in sorted(n_d)}, "zero_depths": zero}
            for arm in ("a_tot", "a_fin", "b", "c"):
                for i in sorted(right[arm]):
                    if blind[i]["depth"] in zero:
                        rep["items"].append(entry("1 start-zero depth", s, arm, blind[i], ev[arm][i]["text"], pv))
            rnd = random.Random(f"ct-ei:B:hand:s{s}")
            for arm, other in (("b", "a_tot"), ("c", "b")):
                pool = sorted(right[arm] - right[other])
                for i in rnd.sample(pool, min(N_PER_CLASS, len(pool))):
                    rep["items"].append(entry(f"2 {arm} right, {other} not", s, arm, blind[i], ev[arm][i]["text"], pv))
            for arm in ("b", "c"):
                kept = [(r["id"], p) for r in jload(d / f"kept_{arm}.jsonl.gz") if r["id"] != "variant" for p in r["programs"]]
                for qid, prog in rnd.sample(kept, min(N_PER_CLASS, len(kept))):
                    rep["items"].append(entry(f"2 kept {arm}", s, arm, train[qid], prog, pv))
            print(s, rep["seeds"][s], flush=True)
    ce = [e["counter_example"] for e in rep["items"] if e["counter_example"]]
    rep["counter_examples_found"] = sum(1 for c in ce if not c["reason"].startswith("timeout"))  # a candidate false positive (G3)
    rep["search_timeouts"] = sum(1 for c in ce if c["reason"].startswith("timeout"))  # not a counter-example; read by hand, named
    Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("items", len(rep["items"]), "counter-examples", rep["counter_examples_found"], "search time-outs", rep["search_timeouts"])


if __name__ == "__main__":
    main()
