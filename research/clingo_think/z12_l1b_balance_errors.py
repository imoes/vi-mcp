"""Z12 lever 1b, balance check, POST HOC and descriptive: how are the wrong union links of CT-S2's GR and of GR-P written (first try, all items)?
"conjunction" = exactly one clause whose body is both gold body atoms, in either order; "one branch" = exactly one clause and it is a gold one.
usage: z12_l1b_balance_errors.py TEST_JSONL SET S2_0 S2_1 S2_2 GRP_0 GRP_1 GRP_2"""
import collections
import json
import sys

import z12_l1b_slot_rule as Z


def kind(got, gold):
    if len(got) != 1:
        return f"{len(got)} clauses"
    if got[0] in gold:
        return "one clause: one branch, the other missing"
    head, body = gold[0].rstrip(".").split(":-")
    b = [g.rstrip(".").split(":-")[1] for g in gold]
    if got[0] in (f"{head}:-{b[0]},{b[1]}.", f"{head}:-{b[1]},{b[0]}."):
        return "one clause: conjunction of both"
    return "one clause: other"


def main():
    test, name, evals = sys.argv[1], sys.argv[2], sys.argv[3:]
    if len(evals) != 6:
        raise SystemExit("six eval files: CT-S2 GR seeds 0-2, then GR-P seeds 0-2")
    gold = {(j := json.loads(x))["id"]: j for x in open(test, encoding="utf-8")}
    out = {}
    for tag, paths in (("CT-S2 GR", evals[:3]), ("GR-P", evals[3:])):
        c, c1 = collections.Counter(), []
        for p in paths:
            recs = json.load(open(p, encoding="utf-8"))["sets"][name]["items"]
            c1.append(sum(bool(r["info"]) for r in recs))
            for r in recs:
                for slot, head in Z.uses(gold[r["id"]])[:2]:
                    got, g = Z.clauses(r["gen"], head), Z.clauses(gold[r["id"]]["G"], head)
                    if slot == "union" and got != g:
                        c["wrong"] += 1; c[kind(got, g)] += 1
        out[tag] = {"C1 per seed": c1, "wrong union links, three seeds": dict(c.most_common())}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
