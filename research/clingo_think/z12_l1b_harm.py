"""RESULT_Z12_L1B_STAGE1 (post hoc, written after the recount): what breaks GR-P+ on testD7F4, and what its training rows say about it.
A "use" is one rule sentence of an item; right as in z12_l1_a2_wordings.py (same extension as the gold clauses on 20 fact sets).
1. testD7F4: right uses per slot, how the union sentence is written, and first-try failures by where the item has a union sentence.
2. testD7F4W: union uses per A2 wording.
   and right uses per slot (GR-P's stored A2 runs beside them).
3. Training: in which slots the rule sentences of GR-Pr and GR-P+ contain the family-4 union sentence's words (distinct items, no repeats).
4. The verdict without the inv slot, and with the 17 similar inverse wordings (all but 4, 6 and 17) counted as one unit.
usage: z12_l1b_harm.py CT_DATA_DIR     (~/Dev/data/ct; needs clingo and numpy)"""
import collections
import json
import re
import sys
from pathlib import Path

import z12_l1_a2_wordings as W
import z12_l1_data as D
import z12_l1b_analyze as A

C = Path(sys.argv[1])
B = C / "z12_l1b"
RUNS = {"GR-P+": B / "stage1/runs/PP_s0/eval.json", "GR-Pr": B / "stage1/runs/PR_s0/eval.json",
        **{f"GR-P s{s}": C / f"z12_l1_results/GRP_s{s}/eval.json" for s in (0, 1, 2)}}


def load(p, name):
    return json.load(open(p, encoding="utf-8"))["sets"].get(name, {}).get("items", [])


def slots_of(it):
    """[(sentence, slot, rule or None)] of the rule sentences"""
    R = it["rules"]
    by = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"]}
    out = []
    for s in D.split_problem(it["problem"])[1]:
        names = set(D.NAME.findall(s))
        out.append((s, "target", None) if R["T"] in names else (s, (r := by[next(iter(names))])["form"], r))
    return out


def f4(items):
    out = {}
    for tag, p in RUNS.items():
        per, shp, fail = collections.defaultdict(lambda: [0, 0]), collections.Counter(), collections.defaultdict(lambda: [0, 0])
        for x in load(p, "testD7F4"):
            it = items[x["id"]]; R = it["rules"]
            for _, slot, r in slots_of(it):
                head = r["name"] if r else R["T"]
                gen = W.own(x["gen"], head)
                ok = W.right(W.own(it["G"], head), gen, head)
                per[slot][0] += ok; per[slot][1] += 1
                if slot == "union":
                    shp["right" if ok else W.shape(gen, r)] += 1
            link = "union" in (R["L1"]["form"], R["L2"]["form"])
            k = "union is a link" if link else "union only in a distractor" if any(r["form"] == "union" for r in R["distract"]) else "no union"
            fail[k][0] += not x["none"]; fail[k][1] += 1
        out[tag] = {"right uses per slot": {k: f"{a}/{n}" for k, (a, n) in sorted(per.items())}, "union written as": dict(shp.most_common()),
                    "first-try failures": {k: f"{a}/{n}" for k, (a, n) in fail.items()}}
    return out


def a2(items):
    out = {}
    for tag in ("GR-P+", "GR-Pr"):
        per = collections.defaultdict(lambda: [0, 0, collections.Counter()])
        for x in load(RUNS[tag], "testD7F4W"):
            for slot, idx, head, gold, r in W.uses(items[x["id"]]):
                if slot == "union":
                    gen = W.own(x["gen"], head); ok = W.right(gold, gen, head); c = per[idx]
                    c[0] += ok; c[1] += 1
                    if not ok:
                        c[2][W.shape(gen, r)] += 1
        out[tag] = {i: [f"{a}/{n}", dict(s)] for i, (a, n, s) in sorted(per.items())}
    return out


def a2_slots(items):
    out = {}
    for tag, p in {"GR-P+": RUNS["GR-P+"], "GR-Pr": RUNS["GR-Pr"], **{f"GR-P s{s}": C / f"z12_l1_a2_results/GRP_s{s}.json" for s in (0, 1, 2)}}.items():
        per, join = collections.defaultdict(lambda: [0, 0]), 0
        for x in load(p, "testD7F4W"):
            for slot, _, head, gold, r in W.uses(items[x["id"]]):
                gen = W.own(x["gen"], head); ok = W.right(gold, gen, head)
                per[slot][0] += ok; per[slot][1] += 1
                join += slot != "join" and r is not None and not ok and W.shape(gen, r) == "chain"
        out[tag] = {**{k: f"{a}/{n}" for k, (a, n) in sorted(per.items())}, "other relations written as a join": join}
    return out


def sensitivity():
    test = {it["id"]: it for it in D.rows(B / "dataT/testL1B.jsonl")}
    pp, pr = (A.by_wording(test, A.load(RUNS[t])) for t in ("GR-P+", "GR-Pr"))

    def one(c):
        out = {}
        for (s, i), (k, n) in c.items():
            o = out.setdefault((s, "17" if s == "inv" and i not in (4, 6, 17) else str(i)), [0, 0]); o[0] += k; o[1] += n
        return out

    noinv = [{w: v for w, v in c.items() if w[0] != "inv"} for c in (pp, pr)]
    return {"without inv": A.stage1(*noinv), f"17 inverse wordings as one ({len(one(pp))} units)": A.stage1(one(pp), one(pr))}


def train():
    pats = {"wherever": r"\bwherever\b", "lead(s)": r"\bleads?\b", "wherever <rel> leads": r"\bwherever (?:an? |the )?[ps]\d+ leads\b",
            "two source relations, no noun 'link'": None}
    gold = {it["id"]: it for it in D.rows(C / "z12_l1/data/train_items.jsonl")} if (C / "z12_l1/data/train_items.jsonl").exists() else \
        {it["id"]: it for it in D.rows(next((C / "z12_l1").rglob("train_items.jsonl")))}
    out = {}
    for arm in ("PR", "PP"):
        cnt = collections.defaultdict(collections.Counter)
        for row in D.rows(B / f"data/{arm}/train_GR.jsonl"):
            if row["id"].endswith("-rep"):
                continue
            it = {**gold[row["id"]], "problem": row["prompt"]}
            for s, slot, _ in slots_of(it):
                for k, p in pats.items():
                    if (re.search(p, s, re.I) if p else slot in ("join", "union") and not re.search(r"\blinks?\b", s)):
                        cnt[k][slot] += 1
        out[arm] = {k: dict(v.most_common()) for k, v in cnt.items()}
    return out


def main():
    f = {it["id"]: it for it in D.rows(B / "dataT/testD7F4.jsonl")}
    w = {it["id"]: it for it in D.rows(B / "dataT/testD7F4W.jsonl")}
    print(json.dumps({"testD7F4": f4(f), "testD7F4W, union wordings": a2(w), "testD7F4W, right uses per slot": a2_slots(w),
                      "training sentences by slot": train(), "verdict, sensitivity": sensitivity()}, indent=1))


if __name__ == "__main__":
    main()
