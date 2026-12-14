"""C7 smoke test: synthetic reader answers built from gold (no model answer is read; M is sealed, so V stands in for M).

usage: make_c7_synthetic.py ITEMS.jsonl OUT.jsonl MODE [SUBSET]
MODE = perfect (every sentence's facts on its own line) | drop1 (the last fact of the item's first non-empty sentence is left out)
     | empty (an empty Facts block). SUBSET (optional) keeps only items with meta.subset == SUBSET (kit40: H)."""
import json
import sys

items, out, mode = sys.argv[1:4]
subset = sys.argv[4] if len(sys.argv) > 4 else None
with open(out, "w", encoding="utf-8", newline="\n") as f:
    for line in open(items, encoding="utf-8"):
        x = json.loads(line)
        if subset and x["meta"]["subset"] != subset:
            continue
        facts = [list(s["facts"]) for s in x["meta"]["sentences"]]
        if mode == "drop1":
            i = next(i for i, fs in enumerate(facts) if fs)
            facts[i] = facts[i][:-1]
        lines = [] if mode == "empty" else [f"[{i}] " + ("; ".join(fs) if fs else "unknown") for i, fs in enumerate(facts, 1)]
        f.write(json.dumps({"id": x["id"], "tuned": "Facts:\n" + "\n".join(lines) + "\n\nStatements: x", "tuned_finish": "block_end"})
                + "\n")
