"""Z1 ask probe: build items_ask.json from spent sets (PREREG_Z1_ask.md §2). CPU, no model.
usage: probe_items.py DATA_Z1_DIR OUT.json"""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe_match import entity, match, norm  # noqa: E402
from stated_recall import stated  # noqa: E402
from d0_docs import FACT, PRED  # noqa: E402

SEED = "z1-ask-2026-12-08"
Z = Path(sys.argv[1])
jl = lambda p: {json.loads(line)["id"]: json.loads(line) for line in open(p)}  # noqa: E731
SRC = {"step0b": ("r3m4-3060/dev_fresh4_400.json", "r3m4-3060/read_fresh4_r3r.jsonl"), "step1": ("step1/dev_fresh5_400.json", "step1/read_fresh5_r3r.jsonl"),
       "fresh6": ("fresh6/dev_fresh6_400.json", "fresh6/read_fresh6_r3r.jsonl")}
DEV = {k: {q["_id"]: q for q in json.load(open(Z / d))} for k, (d, _r) in SRC.items()}
READ = {k: jl(Z / r) for k, (_d, r) in SRC.items()}
lab = lambda p: {x["item"]: x["label"] for x in json.load(open(HERE / p))}  # noqa: E731
key, A, B = json.load(open(HERE / "blind_key.json")), lab("labels_A_session.json"), lab("blind_labels_B.json")


def paragraph(q, s):
    t = next((t for t, _ in q["context"] if t == s), None) or next(t for t, _ in q["context"] if norm(t) == norm(s))
    return t, " ".join(next(x for u, x in q["context"] if u == t))


def listed(st, i, title, rel):
    return [o for rd in READ[st][i]["reads"] if rd["title"] == title for _s, p, o in rd["triples"] if p == rel]


items = []
for k in sorted(key):
    f = key[k]
    group = "missed" if A[k] in "YI" and B[k] in "YI" else "unstated" if A[k] == B[k] == "N" else None
    if group is None:
        continue                                                             # 4 split labels, excluded as in COVERAGE_Z1_v2.md
    q = DEV[f["set"]][f["id"]]
    t, text = paragraph(q, f["s"])
    v = listed(f["set"], f["id"], t, f["p"])
    items.append({"item": k, "group": group, "qid": f["id"], "title": t, "subj": entity(t), "rel": f["p"], "gold": f["o"], "text": text, "listed": v, "label": A[k] + B[k]})

# wrong-paragraph control for the missed facts: the next other paragraph, in a seeded order, that does not hold the gold string
rnd = random.Random(SEED)
missed = [x for x in items if x["group"] == "missed"]
order = missed[:]; rnd.shuffle(order)
for n, x in enumerate(order):
    x["ctrl_text"] = next(y["text"] for y in order[n + 1:] + order[:n] if y["title"] != x["title"] and not stated(x["gold"], y["text"]))

# harm set: a fresh6 gold fact, its string in the paragraph, that R3r's list holds as the ONLY value of the relation, and not on the list's first line
pool, plumb = collections.defaultdict(list), []
for i in sorted(DEV["fresh6"]):
    q = DEV["fresh6"][i]
    for rd in READ["fresh6"][i]["reads"]:
        m = FACT.match(rd["raw"])
        text = next((" ".join(x) for t, x in q["context"] if t == rd["title"]), "")
        if m and m.group(1) in PRED.values() and m.group(2) == entity(rd["title"]):
            plumb.append({"item": f"P{len(plumb)}", "group": "plumb", "qid": i, "title": rd["title"], "subj": m.group(2), "rel": m.group(1).replace("_", " "), "gold": m.group(3),
                          "text": text, "listed": [m.group(3)]})
        for s, p, o in q["evidences"]:
            if p not in PRED or norm(s) != norm(rd["title"]) or not stated(o, text):
                continue
            v = listed("fresh6", i, rd["title"], p)
            if len(v) == 1 and match(v[0], o) and m and m.group(1) != PRED[p]:
                pool[q["type"]].append({"group": "harm", "qid": i, "title": rd["title"], "subj": entity(rd["title"]), "rel": p, "gold": o, "text": text, "listed": v, "type": q["type"]})
for t in sorted(pool):
    by_q = collections.defaultdict(list)
    for x in pool[t]:
        by_q[x["qid"]].append(x)
    one = [rnd.choice(by_q[i]) for i in sorted(by_q)]                          # at most one fact per question
    for x in rnd.sample(one, 50):
        items.append({"item": f"H{sum(y['group'] == 'harm' for y in items) + 1:03d}", **x})
for n, x in enumerate(rnd.sample(plumb, 20), 1):
    items.append({**x, "item": f"P{n:02d}"})
json.dump(items, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
c = collections.Counter(x["group"] for x in items)
assert c["missed"] == 52 and c["unstated"] == 44 and c["harm"] == 200 and c["plumb"] == 20, c
print(json.dumps({"items": c, "harm_pool_questions": {t: len({x["qid"] for x in pool[t]}) for t in pool}, "missed_unique": len({(x["title"], x["rel"], x["gold"]) for x in missed}),
                  "missed_R3r_listed_nothing": sum(not x["listed"] for x in missed), "missed_R3r_listed_another_value": sum(bool(x["listed"]) for x in missed),
                  "harm_relations": collections.Counter(x["rel"] for x in items if x["group"] == "harm")}, indent=1))
