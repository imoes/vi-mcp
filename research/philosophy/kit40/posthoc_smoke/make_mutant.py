"""synthetic answers with planted errors: F2 sentences with k>=2 lose their last fact to line [1]; L items lose sentence 1's atom"""
import json, sys
sys.path.insert(0, sys.argv[1])
import score_k40 as K
items = K.S.load(sys.argv[2])
with open(sys.argv[3], "w") as out:
    for x in items:
        sents = [list(s["facts"]) for s in x["meta"]["sentences"]]
        moved = []
        if x["meta"]["family"] == "F2":
            for s in sents:
                if len(s) >= 2:
                    moved.append(s.pop())
            sents[0] += moved
        if x["meta"]["subset"] == "L":
            sents[0] = []
        lines = [f"[{i}] " + ("; ".join(s) if s else "unknown") for i, s in enumerate(sents, 1)]
        out.write(json.dumps({"id": x["id"], "tuned": "Facts:\n" + "\n".join(lines) + "\n\nStatements: x\n", "tuned_finish": "stop"}) + "\n")
