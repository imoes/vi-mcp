"""Z1: how many of our spent 2Wiki questions does SAFE (arXiv 2604.01993, github.com/DaeyongKwon98/SAFE, data/2wiki_val_wrong.txt) call noisy? The list
holds question texts, not ids, so it is matched by text. A count, no influence on any outcome. CPU only.
usage: python -I safe_count.py WRONG.txt DEV.json DATA_Z1_DIR EC6.json HAND6.json ITEMS.json"""
import collections
import json
import sys
from pathlib import Path

WRONG, DEVP, Z, EC, HAND, ITEMS = sys.argv[1:7]
n = lambda s: " ".join(s.split())  # noqa: E731
wrong = {n(line) for line in open(WRONG) if line.strip()}
dev = json.load(open(DEVP))
by = collections.defaultdict(list)
for q in dev:
    by[n(q["question"])].append(q["_id"])
bad = {i for w in wrong for i in by.get(w, [])}
print("lines", len(wrong), "matched to a DEV question", sum(w in by for w in wrong), "DEV ids", len(bad), "of", len(dev), dict(collections.Counter(q["type"] for q in dev if q["_id"] in bad)))
for name, p in (("fresh3", "f3/dev_fresh3_400.json"), ("fresh4", "r3m4-3060/dev_fresh4_400.json"), ("fresh5", "step1/dev_fresh5_400.json"), ("fresh6", "fresh6/dev_fresh6_400.json")):
    s = {q["_id"]: q for q in json.load(open(Path(Z) / p))}
    print(name, "noisy", len(set(s) & bad), "of", len(s), dict(collections.Counter(s[i]["type"] for i in set(s) & bad)))
    if name == "fresh6":
        ids6 = set(s)
hand, ec = {h["id"]: h["to"] for h in json.load(open(HAND))}, json.load(open(EC))
cls = {r["id"]: (r["class"] if hand.get(r["id"], "confirm") == "confirm" else hand[r["id"]]) for r in ec["questions"]}
print("fresh6: noisy among the 111 wrong", len(set(cls) & bad), dict(collections.Counter(cls[i] for i in set(cls) & bad)), "| among the 289 right", len((ids6 - set(cls)) & bad))
print("fresh6 without the noisy ones:", len(ids6 - set(cls) - bad), "right of", len(ids6 - bad))
it = json.load(open(ITEMS))
for g in ("missed", "unstated", "harm"):
    x = [y for y in it if y["group"] == g]
    print("ask probe,", g, "from a noisy question:", sum(y["qid"] in bad for y in x), "of", len(x))
