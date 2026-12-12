"""Z1, exploratory, spent sets, CPU: when several names are joined to one entity, which of them does the program print? Today the first one seen, subject or object, of any fact. No model of ours is run anew
(the trained second reader's cached answers). The idea came from reading fresh7's misses, so fresh4 to fresh6 is the fairer number.
  O   chain questions: a name that was read as an object comes before one read as a subject
  X   chain questions: an object of a fact about another entity than the question's start first. A two-hop answer comes from the second entity's paragraph, so it is printed as that paragraph's fact has it
  OR  as O, and an object of the question's last relation first (compositional only; for kinship: any kinship relation)
usage: surface_count.py DEV R3R BASE RT NAME MODEL_DIR CACHE OUT.json"""
import inspect
import json
import sys
from pathlib import Path

NAME, OUT = sys.argv[5], sys.argv[8]
sys.argv = sys.argv[:1] + [str(Path(p).resolve()) for p in sys.argv[1:4]] + sys.argv[4:9]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask_pipeline as P  # noqa: E402
L = P.L
OLD = "    for s, r, o in fev + gev:\n        surface.setdefault(eid(s), s); surface.setdefault(eid(o), o)\n"
src = inspect.getsource(L.answer)
assert src.count(OLD) == 1
CHAIN = '    chain = typ in ("compositional", "inference")\n'
NEW = {"": OLD,
       "O": CHAIN + "    for s, r, o in fev if chain else []:\n        surface.setdefault(eid(o), o)\n" + OLD,
       "X": CHAIN + "    for s, r, o in fev if chain and gev else []:\n        if eid(s) != eid(gev[0][0]):\n            surface.setdefault(eid(o), o)\n" + OLD,
       "OR": CHAIN + "    last = ({gev[-1][1]} if typ == 'compositional' else Q.BASE) if chain and gev else set()\n    for s, r, o in fev:\n        if r in last:\n            surface.setdefault(eid(o), o)\n"
             "    for s, r, o in fev if chain else []:\n        surface.setdefault(eid(o), o)\n" + OLD}


def main():
    dev = {q["_id"]: q for q in json.load(open(P.DEVP))}
    R, B = L.jl(P.RP), L.jl(P.BP)
    order, rt, ask = [i for i in R if i in dev and i in B], L.Runtime(), P.Reader()
    lst = L.merged(dev, R, B, None, order, P.F)
    pred = {}
    for v in NEW:
        ns = {}
        exec(src.replace(OLD, NEW[v]), L.__dict__, ns)
        L.answer = ns["answer"]
        L.__dict__["answer"] = ns["answer"]
        pred["L" + v] = rt.score(lst, order, P.F)
        pred["S1" + v] = P.run(rt, dev, lst, order, "S", ask)[0]
    ok = {c: {i for i in order if s[i]["em_alias"] == 1} for c, s in pred.items()}
    res = {}
    for c in pred:
        base = "L" if c.startswith("L") else "S1"
        res[c] = {"right": len(ok[c]), "gained": len(ok[c] - ok[base]), "lost": len(ok[base] - ok[c]), "changed": sum(pred[c][i]["pred"] != pred[base][i]["pred"] for i in order)}
    ch = [{"id": i, "q": dev[i]["question"], "gold": dev[i]["answer"], "S1": pred["S1"][i]["pred"], "X": pred["S1X"][i]["pred"], "right": [i in ok["S1"], i in ok["S1X"]]}
          for i in order if len({pred[c][i]["pred"] for c in ("S1", "S1X")}) > 1]
    json.dump({"set": NAME, "n": len(order), "lines": res, "changed": ch}, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(NAME, len(order), json.dumps(res))


main()
