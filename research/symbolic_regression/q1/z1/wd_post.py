"""Z1 lever A, POST HOC and exploratory (written after the count of PLAN_Z1_wdlabel.md; decides nothing):
where the gold string stands (Ho et al. 2020 section 3.2: span extraction), what the 103 'same' questions are, and whether the
gold entity was among the resolver's candidates for each loss and gain.
usage: wd_post.py DATA_DIR   (DATA_DIR holds step1/rt/kin, planb/out/model, qread/, wdlabel/, wdlabel_mine/, miss_gate/, miss_gate_mine/)"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import miss_gate as MG
D = Path(sys.argv[1]).resolve()
P, rt = MG.runtime(str(D / "step1/rt/kin"), str(D / "planb/out/model"))
items = {i["id"]: i for i in json.load(open(D / "qread/items_gate.json"))}
res = json.load(open(D / "wdlabel/resolved.json"))
out = json.load(open(D / "wdlabel_mine/OUT.json"))
K = json.load(open(D / "miss_gate/key.json")); J = {r["n"]: r for r in json.load(open(D / "miss_gate/judge.json"))}
E = collections.defaultdict(list)
for n, v in sorted(K["judge"].items()):
    E[v["id"]].append((n, v["role"]))
rows = {r["id"]: r for r in json.load(open(D / "miss_gate_mine/miss_gate.json"))["rows"]["A1"]}
same, part = [], []
for i in K["missed"]["A1"]:
    lab = MG.labels_for(i, "A1", E, J)
    if lab and "other" not in (lab["facts"] or []):
        if lab["given"] == "same": same.append(i)
        if lab["given"] == "part": part.append(i)
norm = P.S.normalize_answer
def text(i):
    ps = items[i]["paras"]
    return " ".join((p if isinstance(p, str) else " ".join(x if isinstance(x, str) else " ".join(map(str, x)) for x in p)) for p in ps)
def inside(s, i):
    return bool(s) and f" {norm(s)} " in f" {norm(text(i))} "
print("same", len(same), "part", len(part))
print("same by class", dict(collections.Counter(rows[i]["cls"] for i in same)))
print("same by resolver reason", dict(collections.Counter(res[i]["reason"] for i in same)))
for name, S in (("same", same), ("part", part), ("all A1 misses", K["missed"]["A1"])):
    g = sum(inside(rt.dev[i]["answer"], i) for i in S)
    a = sum(inside(res[i]["answer"], i) for i in S)
    print(f"{name}: n={len(S)} gold string in the 2 gold paragraphs the reader saw {g}; system answer in them {a}")
# right answers: is gold in the 2 gold paragraphs at all? (a base rate)
right = [i for i in items if i not in set(K["missed"]["A1"])]
print("right: n", len(right), "gold in the 2 gold paragraphs", sum(inside(rt.dev[i]["answer"], i) for i in right))
print("--- losses and gains with gold")
for tag, ids in (("L", out["loss_ids"]), ("G", out["gain_ids"])):
    for i in ids:
        print(tag, i[:8], "| gold:", rt.dev[i]["answer"], "| aliases:", sorted(rt.golds[i] - {rt.dev[i]["answer"]})[:6], "| sys:", res[i]["answer"], "-> wd:", res[i]["new"], "| gold in paras:", inside(rt.dev[i]["answer"], i))
print("--- 12 seeded examples of the 97 same/gold-class, with the paragraph title and sentence holding gold")
import random, re
g97 = sorted(i for i in same if rows[i]["cls"] == "gold")
for i in random.Random("z1-wdlabel-post-2026-12-10").sample(g97, 12):
    gold = rt.dev[i]["answer"]; hit = None
    for p in rt.dev[i]["context"]:
        for s in p[1]:
            if f" {norm(gold)} " in f" {norm(s)} ":
                hit = (p[0], s.strip()); break
        if hit: break
    print(f"{i[:8]} [{items[i]['type']}] {items[i]['question']}\n   gold={gold!r} sys={res[i]['answer']!r} wd={res[i]['reason']}\n   in '{hit[0] if hit else None}': {hit[1][:220] if hit else None}")
print("--- gold entity (answer_id) among the resolver's candidates, losses and gains")
aid = {x["_id"]: x.get("answer_id") for x in json.load(open(D / "step1/rt/ids/dev.json")) if x["_id"] in set(out["loss_ids"]) | set(out["gain_ids"])}
for tag, ids in (("L", out["loss_ids"]), ("G", out["gain_ids"])):
    for i in ids:
        print(tag, i[:8], aid.get(i), res[i].get("candidates"), aid.get(i) in (res[i].get("candidates") or []))
print("--- resolver reason by right/missed before")
miss = set(K["missed"]["A1"])
c = collections.Counter((v["reason"], "missed" if i in miss else "right") for i, v in res.items())
for x in sorted(c):
    print(x, c[x])
