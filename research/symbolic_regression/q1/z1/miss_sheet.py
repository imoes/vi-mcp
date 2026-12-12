"""Z1: a sheet of S1's missed questions by class, with what each reader gave for the missing fact (exploratory, after miss_count.py final).
usage: miss_sheet.py DEV R3R BASE RT SCORE.json TRAINED_DIR CACHE2 CACHE_UNTRAINED MISS.json OUT.json"""
import collections
import json
import sys
from pathlib import Path

DEVP, RP, BP, RTD, SCORE, MODEL, CACHE, CACHE0, MISS, OUT = sys.argv[1:11]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["ask_pipeline.py", str(Path(DEVP).resolve()), str(Path(RP).resolve()), str(Path(BP).resolve()), RTD, "miss", MODEL, CACHE, "unused"]
import ask_pipeline as P  # noqa: E402
import miss_count as M  # noqa: E402
L, Q = P.L, P.Q
dev = {q["_id"]: q for q in json.load(open(DEVP))}
R, B = L.jl(RP), L.jl(BP)
order, rt = [i for i in R if i in dev], L.Runtime()
_sc, _n, _d, reads = P.run(rt, dev, L.merged(dev, R, B, None, order, P.F), order, "S", P.Reader())
score = {q["id"]: q for q in json.load(open(SCORE))["questions"]}
caches = {n: {(r["q"], r["text"]): r for r in map(json.loads, open(p))} for n, p in (("trained", CACHE), ("untrained", CACHE0))}
tok = lambda z: set(Q.norm(z).split()) - L.STOPW  # noqa: E731
out = []
for r in json.load(open(MISS))["rows"]:
    if not r["missed"]:
        continue
    i, x = r["id"], dev[r["id"]]
    ctx = {t: " ".join(s) for t, s in x["context"]}
    facts = []
    for (s, p, o), st in zip(x["evidences"], r["in_final"]):
        f = {"fact": [s, p, o], "state": st}
        for n, rr in (("final", reads[i]), ("r3r", R[i]["reads"]), ("base", B[i]["reads"])):
            f[n] = [t[2] for rd in rr for t in rd["triples"] if t[1] == p and tok(s) & (tok(t[0]) | tok(rd["title"]))]
        T = next((t for t in dict.fromkeys(t for t, _ in x["supporting_facts"]) if L.joins(t, s) or tok(t) & tok(s)), None)
        for n, c in caches.items():
            a = c.get((P.ASK[p].format(P.entity(T)), ctx.get(T))) if T and p in P.ASK else None
            f[n] = None if a is None else [a["span"] if a["answered"] else "", round(a["score"] - a["null"], 1)]
        facts.append(f)
    out.append({"n": r["n"], "id": i, "type": r["type"], "class": r["cls"], "question": x["question"], "gold": x["answer"], "S1": r["pred"], "A1": score[i]["A1"], "S1+b": score[i]["S1+b"],
                "blind": [r["answer"], r["blind"]], "gold_facts_answer": r["gold_facts_answer"], "judge": r["j"], "facts": facts})
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
C = collections.Counter
for c in ("read", "gold", "derivation", "text"):
    X = [r for r in out if r["class"] == c]
    print(c, len(X), "| A1 right", sum(r["A1"][1] for r in X), "| S1+b right", sum(r["S1+b"][1] for r in X), "| blind right", sum(r["blind"][1] for r in X), "| relations", C(f["fact"][1] for r in X for f in r["facts"] if f["state"] != "read").most_common(8))
