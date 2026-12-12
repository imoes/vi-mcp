"""Z1 bridge identity check, post hoc (RESULT_Z1_bridge_dev.md section 2): for the questions N had right and N with OWN (--bind=own) has wrong,
why each fact whose object stands in some gold paragraph was kept or dropped. usage: qread_own_why.py RT_DIR"""
import json, sys, collections
sys.path.insert(0, ".")
sys.argv = ["ask_pipeline.py", "x", "x", "x", sys.argv[1], "q", "x", "x", "x"]
import ask_pipeline as P
from qread_rows import parse
L, Q = P.L, P.Q
from pathlib import Path
O = str(Path.home() / "Dev/data/z1/qread")
items = {i["id"]: i for i in json.load(open(f"{O}/items_gate.json"))}
read = {x["id"]: x for x in map(json.loads, open(f"{O}/reads/gate.jsonl"))}
a = {x["id"]: x for x in json.load(open(f"{O}/z1_gate_qwen.json"))["questions"]}
b = {x["id"]: x for x in json.load(open(f"{O}/own/z1_gate_own.json"))["questions"]}
why, ex = collections.Counter(), collections.defaultdict(list)
for i in b:
    if not (a[i]["N"][1] and not b[i]["N"][1]):
        continue
    paras = items[i]["paras"]
    text = " " + " ".join(Q.norm(t) + " " + Q.norm(x + " .") for t, x in paras) + " "
    for k, (s, r, o) in enumerate(parse(read[i]["raw"])):
        if f" {Q.norm(o)} " not in text:
            continue
        home = [t for t, x in paras if L.joins(s, t) or L.alias_match(s, t)]
        if len(home) == 0:
            c = "no binding"
        elif len(home) > 1:
            c = "two bindings"
        else:
            x = dict(paras)[home[0]]
            c = "kept" if f" {Q.norm(o)} " in f" {Q.norm(home[0])} {Q.norm(x + ' .')} " else "object not in own paragraph"
        why[(k, c)] += 1
        if c != "kept" and len(ex[c]) < 6:
            ex[c].append((items[i]["question"], [s, r, o], [t for t, _ in paras]))
print("lost questions:", sum(a[i]["N"][1] and not b[i]["N"][1] for i in b), "gained:", sum(b[i]["N"][1] and not a[i]["N"][1] for i in b))
for k, v in sorted(why.items()): print("fact", k[0] + 1, k[1], v)
for c, l in ex.items():
    print("==", c)
    for e in l: print("  ", e)
