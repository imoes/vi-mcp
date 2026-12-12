"""Z1 question-aware reader, control (a), post hoc (RESULT_Z1_qread.md §3): what the model writes when the bridge person gets another first name in paragraph 1.
For the questions N had right unaltered: the name in fact 1 (new, old, other), how many facts, and for the old name whether the old full name stands (title or text) in the altered paragraph or in the unaltered one (the bridge person's own).
Paragraphs are in the order of the question's ten paragraphs, not of the hops; the altered one is found by comparing with ITEMS.
usage: qread_ctl_a.py CTL_DIR GATE_OUT.json ITEMS_GATE.json"""
import collections
import json
import sys
from pathlib import Path

ctl, gate_p = Path(sys.argv[1]), sys.argv[2]
orig = {x["id"]: x for x in json.load(open(sys.argv[3]))}
items = {x["id"]: x for x in json.load(open(ctl / "a.json"))}
reads = {x["id"]: x for x in map(json.loads, open(ctl / "a.jsonl"))}
gate = {x["id"]: x for x in json.load(open(gate_p))["questions"]}
count, where = collections.Counter(), collections.Counter()
for i, it in items.items():
    if i not in gate or i not in reads or not gate[i]["own"][1]:
        continue
    lines = [x for x in reads[i]["raw"].strip().split("\n") if x.strip()]
    first = lines[0] if lines else ""
    name = "new" if it["new"] in first else "old" if it["old"] in first else "other"
    count[(name, len(lines))] += 1
    if name == "old":
        alt = [x != y for (_t, x), (_t2, y) in zip(orig[i]["paras"], it["paras"])]
        at = sorted({"altered" if alt[k] else "unaltered" for k, (t, x) in enumerate(it["paras"]) if it["old"] in t or it["old"] in x})
        where[" and ".join(at) or "none"] += 1
        print(i, it["old"], "->", it["new"], "| old full name in paragraph(s)", at, "|", " / ".join(lines))
print(json.dumps({"right_unaltered": sum(count.values()), "fact1_name_and_lines": {f"{a}, {b} line(s)": n for (a, b), n in sorted(count.items())}, "old_name_where": dict(where)}, indent=1))
