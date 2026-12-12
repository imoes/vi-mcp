"""Z1 fresh7: draw, score and self-test (DRAFT_PREREG_Z1_fresh7.md). The reads in between are z1_slot_7.sh.
  draw  DEV.json OUT.json SEED PER_TYPE USED.json ...        questions per type, disjoint by id from the USED files, from the sorted remaining ids
  score DEV7 R3R BASE RT MODEL_DIR CACHE OUT.json SAFE.txt N GOAL [TRAINED_DIR CACHE2 TAU]
        lines L, S, L+b, and with a trained reader S1 and A1 (S and A asked with it, A replacing a listed value only at margin TAU); N+b. N = S, S1 or A1 is the line the gate has
        named; outcome of N against L; the goal on line GOAL (N or N+b)
  check DEV R3R BASE RT MODEL_DIR CACHE OUT.json STORED.json ...   the same lines on a spent set; every stored prediction must come out the same
CPU; Python with clingo, torch and transformers."""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPLETE, ALPHA, GOAL_SHARE = 0.95, 0.05, 0.80


def draw(dev_p, out_p, seed, per_type, used_p):
    dev = json.load(open(dev_p))
    used = {q["_id"] for p in used_p for q in json.load(open(p))}
    rng, out = random.Random(seed), []
    for t in ("bridge_comparison", "comparison", "compositional", "inference"):
        pick = set(rng.sample(sorted(q["_id"] for q in dev if q["type"] == t and q["_id"] not in used), int(per_type)))
        out += [q for q in dev if q["_id"] in pick]
    json.dump(out, open(out_p, "w"), ensure_ascii=False)
    print(json.dumps({"n": len(out), "used_excluded": len(used), "overlap": sum(q["_id"] in used for q in out)}))


def lines(dev_p, r3r_p, base_p, rt_dir, model, cache, trained=None, cache2=None, tau=0.0):
    """{line: {id: [prediction, right]}}, the dev questions, and how many each reader has read; an unread question is wrong in every line"""
    sys.path.insert(0, str(HERE))
    sys.argv = ["ask_pipeline.py", dev_p, r3r_p, base_p, rt_dir, "fresh7", model, cache, "unused"]
    import ask_pipeline as P
    L = P.L
    dev = {q["_id"]: q for q in json.load(open(dev_p))}
    R, B = L.jl(r3r_p), L.jl(base_p)
    order = [i for i in R if i in dev and i in B]
    rt, ask = L.Runtime(), P.Reader()
    reads0 = L.merged(dev, R, B, None, order, P.F)
    pred = {"L": rt.score(reads0, order, P.F)}
    pred["S"], n, done, fin = P.run(rt, dev, reads0, order, "S", ask)
    fins = {"S": fin}
    if trained:
        P.MODEL, P.CACHE, P.TAU_REPLACE = trained, cache2, float(tau)
        ask2 = P.Reader()
        for c, conf in (("S1", "S"), ("A1", "A")):
            pred[c], _n, _d, fins[c] = P.run(rt, dev, reads0, order, conf, ask2)
    for c in list(fins):
        pred[c + "+b"] = P.bridged(rt, dev, fins[c], pred[c], order)
    pred["L+b"] = P.bridged(rt, dev, {i: reads0[i]["reads"] for i in order}, pred["L"], order)
    out = {c: {i: ([s[i]["pred"], int(s[i]["em_alias"] == 1)] if i in s else ["", 0]) for i in dev} for c, s in pred.items()}
    return out, dev, {"r3r": len(set(R) & set(dev)) / len(dev), "base": len(set(B) & set(dev)) / len(dev)}, dict(n), L.mcnemar_one_sided


def table(pred, ids):
    res = {}
    for c, s in pred.items():
        r = sum(s[i][1] for i in ids); w = sum(not s[i][1] and bool(s[i][0]) for i in ids)
        new = [i for i in ids if not pred["L"][i][0] and s[i][0]]
        res[c] = {"right": r, "share": round(r / len(ids), 4), "wrong": w, "none": len(ids) - r - w, "gained": sum(s[i][1] > pred["L"][i][1] for i in ids),
                  "lost": sum(s[i][1] < pred["L"][i][1] for i in ids), "new_answers": len(new), "new_answers_right": sum(s[i][1] for i in new)}
    return res


def outcome(t, n, reads, p, N="S"):
    """PREREG §4, the first line that applies"""
    if min(reads.values()) < COMPLETE:
        return "UNDETERMINED"
    if p >= ALPHA:
        return "FAIL"
    return "GUESS" if 2 * t[N]["new_answers_right"] < t[N]["new_answers"] else "PASS"


def score(dev_p, r3r_p, base_p, rt_dir, model, cache, out_p, safe_p, N, goal, *trained):
    assert N in (("S", "S1", "A1") if trained else ("S",)) and goal in (N, N + "+b") and len(trained) in (0, 3)
    pred, dev, reads, asks, mc = lines(dev_p, r3r_p, base_p, rt_dir, model, cache, *trained)
    ids = list(dev)
    bad = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    clean = [i for i in ids if " ".join(dev[i]["question"].split()) not in bad]
    t = table(pred, ids)
    p = mc(t[N]["gained"], t[N]["lost"])
    res = {"n": len(ids), "reads": reads, "asks": asks, "lines": t, "N": N, "mcnemar_N_over_L": p, "outcome": outcome(t, len(ids), reads, p, N),
           "goal_line": goal, "goal_needs": int(-(-GOAL_SHARE * len(ids) // 1)), "goal_reached": t[goal]["right"] >= GOAL_SHARE * len(ids),
           "by_type": {k: table(pred, [i for i in ids if dev[i]["type"] == k]) for k in sorted({q["type"] for q in dev.values()})},
           "without_noisy": {"n": len(clean)} | table(pred, clean)}
    json.dump(res | {"questions": [{"id": i, "type": dev[i]["type"], "gold": dev[i]["answer"]} | {c: pred[c][i] for c in pred} for i in ids]}, open(out_p, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1))


def check(dev_p, r3r_p, base_p, rt_dir, model, cache, out_p, stored):
    pred, dev, reads, _a, mc = lines(dev_p, r3r_p, base_p, rt_dir, model, cache)
    diff = collections.Counter()
    for f in stored:
        d = json.load(open(f))
        for q in d["questions"] if isinstance(d, dict) else d:
            for c in pred:
                if c in q:
                    diff[c, "compared"] += 1; diff[c, "differ"] += q[c] != pred[c][q["id"]]
    t = table(pred, list(dev))
    json.dump(t, open(out_p, "w"))
    print(Path(dev_p).name, {f"{c} {k}": v for (c, k), v in sorted(diff.items())}, {c: (v["right"], v["wrong"], v["none"]) for c, v in t.items()},
          outcome(t, len(dev), reads, mc(t["S"]["gained"], t["S"]["lost"])), reads)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "draw":
        draw(*a[1:5], a[5:])
    elif a[0] == "score":
        score(*a[1:])
    elif a[0] == "check":
        check(*a[1:8], a[8:])
