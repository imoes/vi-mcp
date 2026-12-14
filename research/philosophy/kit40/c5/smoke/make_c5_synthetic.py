"""C5 smoke test (synthetic reader answers built from gold; reads no model answer).
usage: make_c5_synthetic.py EVAL_KIT40 EVAL_C5 OUT_UNSPLIT OUT_SPLIT MODE   MODE = perfect | f2drop (split arm loses every
F2 fact that sits on a piece other than the first of its sentence)"""
import json, sys
k40, c5, ou, os_, mode = sys.argv[1:6]
def block(lines):
    return "Facts:\n" + "\n".join(lines) + "\n\nStatements: x"
with open(ou, "w") as f:
    for l in open(k40):
        x = json.loads(l)
        if x["meta"]["subset"] != "H":
            continue
        lines = [f"[{i}] " + "; ".join(s["facts"]) for i, s in enumerate(x["meta"]["sentences"], 1)]
        f.write(json.dumps({"id": x["id"], "tuned": block(lines), "tuned_finish": "block_end"}) + "\n")
with open(os_, "w") as f:
    for l in open(c5):
        x = json.loads(l)
        first, lines = {}, []
        for j, p in enumerate(x["meta"]["pieces"], 1):
            facts = []
            if p["orig"] not in first:
                first[p["orig"]] = j
                facts = x["meta"]["sentences"][p["orig"] - 1]["facts"]
                if mode == "f2drop" and x["meta"]["family"] == "F2":
                    facts = facts[:1]
            lines.append(f"[{j}] " + ("; ".join(facts) if facts else "unknown"))
        f.write(json.dumps({"id": x["id"], "tuned": block(lines), "tuned_finish": "block_end"}) + "\n")
