"""Z1: the tables of PLAN_Z1_chain.md. usage: chain_table.py EC6_HAND.json EC6.json CHAIN.json ..."""
import collections
import json
import sys

hand, ec = {h["id"]: h["to"] for h in json.load(open(sys.argv[1]))}, json.load(open(sys.argv[2]))
cls = {r["id"]: (r["class"] if hand.get(r["id"], "confirm") == "confirm" else hand[r["id"]]) for r in ec["questions"]}
rows = [r for p in sys.argv[3:] for r in json.load(open(p))]
C = ["unsupported", "goal", "shape", "form", "hop1 none", "hop1 wrong", "hop2 none", "hop2 wrong", "join", "several"]
print("class | all | compositional | inference | empty answer | hop 2 read right | plan B right at the failing hop")
for c in C:
    k = [r for r in rows if r["class"] == c]
    if not k:
        continue
    f = "planB_hop1" if c.startswith("hop1") else "planB_hop2"
    pb = [r.get(f) for r in k if r.get(f) is not None] if c.startswith("hop") else []
    print(f"{c:12} | {len(k)} | {sum(r['type'] == 'compositional' for r in k)} | {sum(r['type'] == 'inference' for r in k)} | {sum(not r['pred'] for r in k)} | {sum(bool(r.get('hop2_right')) for r in k)} | {sum(pb)} of {len(pb)} asked")
print("total", len(rows), dict(collections.Counter(r["type"] for r in rows)))
w = [r for r in rows if r["class"] == "hop2 wrong"]
print("hop2 wrong by relation:", collections.Counter(r["rel2"] for r in w).most_common(), "| place pair", sum(r["place_pair"] for r in w))
print("hop1 wrong/none by relation:", collections.Counter(r["rel1"] for r in rows if r["class"].startswith("hop1")).most_common())
f6 = [r for r in rows if r["id"] in cls]
print("fresh6, the hand read's 'not in the text' inside each class:", {c: [sum(cls[r["id"]] == "not_in_text" for r in f6 if r["class"] == c), sum(r["class"] == c for r in f6)] for c in C if any(r["class"] == c for r in f6)})
