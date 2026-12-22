"""Z12 lever 1b, balance check (Z12_L1B_BALANCE_CHECK.md, frozen before the CT-S2 adapters see testD7F4): does CT-S2's GR, trained on three
sentence frames evenly, write union links wrongly less often than GR-P, whose union sentences are 96 % one frame?

Primary rate: wrong union links / all union links (L1, L2) over ALL items, first-try programs; wrong = the relation's clauses differ from the
gold clauses (z12_l1b_slot_rule.clauses). SUPPORTED iff the CT-S2 rate is at most half the GR-P rate in at least 2 of 3 seeds.
Second version, reported only: the slot rule's rate (wrong links in items that fail C1). It selects different items in the two models.
usage: z12_l1b_balance_check.py TEST_JSONL SET S2_0 S2_1 S2_2 GRP_0 GRP_1 GRP_2   (eval.json files)"""
import collections
import json
import sys

import z12_l1b_slot_rule as Z

FORMS = ("plain", "join", "filter", "inv", "union", "neg")


def rates(gold, recs):
    """per link form: [wrong over all items, wrong in items that fail C1, links]"""
    if set(gold) != {r["id"] for r in recs} or len(recs) != len(gold):
        raise SystemExit("the eval file and the test file do not hold the same items")
    c = collections.defaultdict(lambda: [0, 0, 0])
    for r in recs:
        g = gold[r["id"]]
        for slot, head in Z.uses(g)[:2]:
            w = Z.clauses(r["gen"], head) != Z.clauses(g["G"], head)
            c[slot][0] += w; c[slot][1] += w and not r["info"]; c[slot][2] += 1
    return dict(c)


def supported(s2, grp):
    """both: three [wrong, _, links] lists for union; integer arithmetic, so the bar is exact"""
    return sum(2 * a[0] * b[2] <= b[0] * a[2] for a, b in zip(s2, grp, strict=True)) >= 2


def main():
    test, name, evals = sys.argv[1], sys.argv[2], sys.argv[3:]
    if len(evals) != 6:
        raise SystemExit("six eval files: CT-S2 GR seeds 0-2, then GR-P seeds 0-2")
    gold = {(j := json.loads(x))["id"]: j for x in open(test, encoding="utf-8")}
    R = [rates(gold, json.load(open(p, encoding="utf-8"))["sets"][name]["items"]) for p in evals]
    out = {"set": name, "primary (wrong union links, all items, first try)": {}, "second (in items that fail C1)": {}, "other forms, all items": {}}
    for tag, rs in (("CT-S2 GR", R[:3]), ("GR-P", R[3:])):
        u = [r["union"] for r in rs]
        out["primary (wrong union links, all items, first try)"][tag] = [f"{a}/{n} = {a / n:.3f}" for a, _, n in u]
        out["second (in items that fail C1)"][tag] = [f"{b}/{n} = {b / n:.3f}" for _, b, n in u]
        out["other forms, all items"][tag] = {f: [f"{r[f][0]}/{r[f][2]}" for r in rs] for f in FORMS if f != "union"}
    out["supported"] = supported([r["union"] for r in R[:3]], [r["union"] for r in R[3:]])
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
