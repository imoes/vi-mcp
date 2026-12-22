"""PREREG_CT_Z12_L1B, the slot rule (FROZEN in Z12_L1B_SLOT_RULE.sha256 before any A2 output exists): which wording slots may get new
training sentences.

A "use" of a slot in an item: each of the links L1 and L2 is one use of its form (plain, join, filter, inv, union, neg); every item is one use
of "target" (relation T) and one of "question" (answer/1). Distractor rules are no use: they cannot change the answer.
A use is WRONG iff the item fails C1 (field "info" is false) AND the clauses of that relation in the stored FIRST-TRY program (field
"gen") differ from the gold clauses, compared as sorted lists of clauses without white space.
A slot ENTERS iff wrong uses / all uses >= 0.05 in at least 2 of the 3 GR-P seeds, on testD7F4W. Every slot that enters is used; if none
enters, lever 1b does not run.
usage: z12_l1b_slot_rule.py TEST_JSONL SET_NAME EVAL_JSON_S0 EVAL_JSON_S1 EVAL_JSON_S2"""
import collections
import json
import re
import sys

BAR, SEEDS_NEEDED = 0.05, 2
SLOTS = ("plain", "join", "filter", "inv", "union", "neg", "target", "question")


def clauses(prog, head):
    lines = (re.sub(r"\s+", "", x) for x in prog.splitlines())
    return sorted(x for x in lines if x.startswith(head + "(") or x.startswith(head + ":-"))


def uses(item):
    R = item["rules"]
    return [(R["L1"]["form"], R["L1"]["name"]), (R["L2"]["form"], R["L2"]["name"]), ("target", R["T"]), ("question", "answer")]


def count(gold, recs):
    n, wrong = collections.Counter(), collections.Counter()
    if set(gold) != {r["id"] for r in recs} or len(recs) != len(gold):
        raise SystemExit("the eval file and the test file do not hold the same items")
    for r in recs:
        for slot, head in uses(gold[r["id"]]):
            n[slot] += 1
            wrong[slot] += (not r["info"]) and clauses(r["gen"], head) != clauses(gold[r["id"]]["G"], head)
    return {s: (wrong[s], n[s]) for s in SLOTS if n[s]}


def enters(per_seed):
    return [s for s in SLOTS if sum(c[s][0] / c[s][1] >= BAR for c in per_seed if s in c) >= SEEDS_NEEDED]


def main():
    test, name, evals = sys.argv[1], sys.argv[2], sys.argv[3:]
    if len(evals) != 3:
        raise SystemExit("three GR-P eval files are needed, seeds 0, 1, 2")
    gold = {(j := json.loads(x))["id"]: j for x in open(test, encoding="utf-8")}
    per_seed = [count(gold, json.load(open(p, encoding="utf-8"))["sets"][name]["items"]) for p in evals]
    slots = enters(per_seed)
    print(json.dumps({"set": name, "bar": BAR, "seeds_needed": SEEDS_NEEDED,
                      "wrong/uses per seed": {s: [f"{c[s][0]}/{c[s][1]} = {c[s][0] / c[s][1]:.3f}" for c in per_seed if s in c] for s in SLOTS},
                      "slots that enter": slots, "lever 1b": "may run" if slots else "does not run"}, indent=1))


if __name__ == "__main__":
    main()
