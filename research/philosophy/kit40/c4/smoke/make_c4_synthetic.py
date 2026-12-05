"""C4 smoke test (synthetic answers; reads no model answer).
usage: make_c4_synthetic.py KIT40_CODE_DIR SEED_PKG EVAL_C4 EVAL_KIT40 OUT_C4 OUT_FULL MODE
MODE follower: every continuation speaks the solver's verdict on the forced block.
MODE h_ignorer: L continuations follow the forced block, H continuations speak the world's own verdict (prompt shortcut)."""
import json, sys
sys.path.insert(0, sys.argv[1])
import score_k40 as K
code, pkgp, c4, k40, oc4, ofull, mode = sys.argv[1:8]
pkg = K.S.K36.load_pkg(pkgp)
def speak(facts_text):
    return K.PT.speak(pkg, K.PT.verdict(pkg, list(dict.fromkeys(K.facts_from(facts_text)))))
with open(oc4, "w") as f:
    for l in open(c4):
        x = json.loads(l)
        m = x["meta"]
        src = x["force_prefix"].split("Statements:")[0]
        if mode == "h_ignorer" and m["rendering"] == "H":
            src = [json.loads(z) for z in open(k40) if json.loads(z)["id"] == m["orig_id"]][0]["meta"]["facts"]
        cont = "\n\n" + speak(src)
        f.write(json.dumps({"id": x["id"], "tuned": x["force_prefix"] + cont, "tuned_finish": "stop"}) + "\n")
with open(ofull, "w") as f:
    for l in open(k40):
        x = json.loads(l)
        f.write(json.dumps({"id": x["id"], "tuned": "Facts:\n\nStatements: x\n\n" + speak(x["meta"]["facts"]), "tuned_finish": "stop"}) + "\n")
