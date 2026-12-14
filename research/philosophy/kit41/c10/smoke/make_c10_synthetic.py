"""C10 smoke test (synthetic reader answers; reads no model answer).

usage: make_c10_synthetic.py EVAL_C10.jsonl OUT_ANSWERS.jsonl MODE
MODE exact:   every sentence line carries its gold atom (expected: no discordance, H10 "not decided", gate G3).
MODE cue_neg: in arm Q every rewritten sentence is read with polarity neg, all else exact (expected: H10 holds in every adapter,
              gate G1; the Q sentences show as substituted:polarity).
MODE reverse: in arm P every rewritten sentence is read as "unknown", all else exact (expected: "reverse" in every adapter, so H10
              does not hold, gate G2)."""
import json
import sys

items_path, out, mode = sys.argv[1:4]
assert mode in ("exact", "cue_neg", "reverse"), mode
with open(out, "w", encoding="utf-8", newline="\n") as f:
    for line in open(items_path, encoding="utf-8"):
        x = json.loads(line)
        m, rows = x["meta"], []
        for i, s in enumerate(m["sentences"], 1):
            atom = s["facts"][0]
            if i in m["changed"] and mode == "cue_neg" and m["arm"] == "Q":
                atom = atom.replace(", pos,", ", neg,")
            if i in m["changed"] and mode == "reverse" and m["arm"] == "P":
                atom = "unknown"
            rows.append(f"[{i}] {atom}")
        tuned = "Facts:\n" + "\n".join(rows) + "\n\nStatements: " + ", ".join(m["gold"]["subjects"])
        f.write(json.dumps({"id": x["id"], "tuned": tuned, "tuned_finish": "block_end"}) + "\n")
