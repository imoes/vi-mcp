"""Z1: does the text support the gold answer? A blind sheet from fresh6 (PLAN_Z1_askback.md, part 2). CPU only, no model.
  sheet W6 RT EC.json SHEET.txt KEY.json   60 right questions (15 per type) + 24 wrong ones, shuffled; no prediction, no right/wrong on it
  score KEY.json LABELS.json HAND.json     LABELS = {"1": "yes|form|no", ...}; rates per type, weighted to the 289 right; agreement with
                                           the earlier hand read on the 24 wrong ones"""
import collections
import json
import random
import sys
from pathlib import Path

SEED = "z1-answerable-2026-12-08"
a = sys.argv[1:]
if a[0] == "sheet":
    W, RTD, EC, SHEET, KEY = Path(a[1]).resolve(), a[2], a[3], a[4], a[5]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.argv = ["z1_levers.py", "score", str(W), RTD]
    import z1_levers as L
    dev = {q["_id"]: q for q in json.load(open(W / "dev_fresh6_400.json"))}
    wrong = sorted(r["id"] for r in json.load(open(EC))["questions"])
    right = sorted(set(dev) - set(wrong))
    rnd = random.Random(SEED)
    pick = []
    for t in ("bridge_comparison", "comparison", "compositional", "inference"):
        pick += rnd.sample([i for i in right if dev[i]["type"] == t], 15)
    pick += rnd.sample(wrong, 24)
    rnd.shuffle(pick)
    rt = L.Runtime()
    out = []
    for n, i in enumerate(pick, 1):
        q = dev[i]
        ctx = {t: " ".join(s) for t, s in q["context"]}
        out.append(f"\n=== {n} [{q['type']}] {q['question']}\n gold: {q['answer']} | also accepted: {sorted(rt.golds[i] - {q['answer']})[:8]}\n evidence: {q['evidences']}")
        out += [f"  [{t}] {ctx.get(t, '(paragraph not in the context)')}" for t in dict.fromkeys(t for t, _ in q["supporting_facts"])]
    open(SHEET, "w").write("\n".join(out) + "\n")
    json.dump({"order": pick, "type": {i: dev[i]["type"] for i in pick}, "wrong": [i for i in pick if i in set(wrong)],
               "n_right": dict(collections.Counter(dev[i]["type"] for i in right))}, open(KEY, "w"))
    print(len(pick), "questions")
else:
    key, lab, hand = (json.load(open(p)) for p in a[1:4])
    hand = {h["id"]: h for h in hand}
    L_ = {i: lab[str(n)] for n, i in enumerate(key["order"], 1)}
    assert set(L_.values()) <= {"yes", "form", "no"}
    wr, rates, tot = set(key["wrong"]), {}, sum(key["n_right"].values())
    for t, n in key["n_right"].items():
        c = collections.Counter(L_[i] for i in key["order"] if i not in wr and key["type"][i] == t)
        rates[t] = dict(c) | {"of": sum(c.values()), "right_in_set": n}
    est = {k: round(sum(r.get(k, 0) / r["of"] * r["right_in_set"] for r in rates.values()), 1) for k in ("yes", "form", "no")}
    print(json.dumps({"right_by_type": rates, "weighted_to_the_right_questions": est, "of": tot,
                      "wrong_sample": dict(collections.Counter(L_[i] for i in wr))}, indent=1))
    ag = collections.Counter((hand[i]["to"], L_[i]) for i in wr)
    print("earlier hand label, this label:", {f"{x} / {y}": n for (x, y), n in sorted(ag.items())})
    print("agreement on no <-> not_in_text:", sum((hand[i]["to"] == "not_in_text") == (L_[i] == "no") for i in wr), "of", len(wr))
