"""Post hoc, descriptive only (RESULTS_kit38 Part B): length in characters of the generated part per kit38 set and run
(the continuation for forced-prefix items, otherwise the whole answer). Also checks that the run34/run35 blocks of the
three-run score file equal the earlier two-run file. usage: posthoc_lengths_k38.py ANSWERS_DIR"""
import json
import statistics as st
import sys

d = sys.argv[1]
old = json.load(open(f"{d}/scores_kit38_34_35.json"))["runs"]
new = json.load(open(f"{d}/scores_kit38.json"))["runs"]
print("run34 block unchanged:", old["run34"] == new["run34"], "| run35 block unchanged:", old["run35"] == new["run35"])
for r in ["run34", "run35", "run35s43"]:
    by = {}
    for line in open(f"{d}/answers_{r}.jsonl"):
        o = json.loads(line)
        by.setdefault(o["set"].replace("kit38_", ""), []).append(len(o["continuation"] if o.get("continuation") is not None else o["tuned"]))
    cells = [f"{k}: n={len(v)} median={int(st.median(v))} mean={int(st.mean(v))}" for k, v in by.items()]
    print(r, "|", " ; ".join(cells))
