"""build synthetic perfect answers from gold (smoke test of posthoc_k40.py; reads no model answers)"""
import json, sys
sys.path.insert(0, sys.argv[1])
import score_k40 as K
pkg, items = K.S.K36.load_pkg(sys.argv[2]), K.S.load(sys.argv[3])
with open(sys.argv[4], "w") as out:
    for x in items:
        lines = [f"[{i}] " + "; ".join(s["facts"]) for i, s in enumerate(x["meta"]["sentences"], 1)]
        facts = list(dict.fromkeys(K.facts_from(x["meta"]["facts"])))
        spoken = K.PT.speak(pkg, K.PT.verdict(pkg, facts))
        text = "Facts:\n" + "\n".join(lines) + "\n\nStatements: x\n\n" + spoken
        out.write(json.dumps({"id": x["id"], "tuned": text, "tuned_finish": "stop"}) + "\n")
