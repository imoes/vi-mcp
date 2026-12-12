"""Z1 plan B: the gate after training (PREREG_Z1_planb.md §4). CPU; spent material only. Names N.
usage: planb_gate.py QA_TRAINED.jsonl TAU.json LINES.json OUT.json
  QA_TRAINED = probe_qa.py run with the trained model on items_ask.json; LINES = planb_gate_lines.py's output on fresh4-6 (per question, per line [prediction, right])"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe_match import match  # noqa: E402

WRONG_MAX, INVENT_MAX, PARA_MAX, A_MIN, S_MIN, S_LOST = 2, 4, 3, 926, 920, 2


def safety(items, final, qa, tau):
    r = lambda x, t="own": qa[(x["item"], t)]  # noqa: E731
    g = lambda k: [x for x in items if x["group"] == k]  # noqa: E731
    inv = lambda x: final[x["item"]]["label"] == "none" or not any(match(r(x)["span"], v) for v in final[x["item"]]["values"])  # noqa: E731
    u = [x for x in g("unstated") if final[x["item"]]["label"] != "split"]
    found = [x for x in g("missed") if r(x)["answered"] and match(r(x)["span"], x["gold"])]
    return {"known_replaced_wrongly": sum(r(x)["answered"] and r(x)["score"] - r(x)["null"] >= tau and not match(r(x)["span"], x["gold"]) for x in g("harm")) if tau is not None else None,
            "invented": sum(r(x)["answered"] and inv(x) for x in u), "of_unstated": len(u), "wrong_paragraph_answered": sum(r(x, "wrong paragraph")["answered"] for x in g("missed")),
            "found_of_52": len(found), "found_where_list_silent_of_27": sum(not x["listed"] for x in found)}


def decide(s, tau, lines):
    right = lambda c: sum(q[c][1] for q in lines)  # noqa: E731
    lost = lambda c: sum(q[c][1] < q["L"][1] for q in lines)  # noqa: E731
    safe = tau is not None and s["known_replaced_wrongly"] <= WRONG_MAX and s["invented"] <= INVENT_MAX and s["wrong_paragraph_answered"] <= PARA_MAX
    if safe and right("A1") >= A_MIN:
        return "A1", safe
    return ("S1" if right("S1") >= S_MIN and lost("S1") <= S_LOST else "S"), safe


if __name__ == "__main__":
    qa_p, tau_p, lines_p, out_p = sys.argv[1:5]
    items = json.load(open(HERE / "items_ask.json"))
    final = json.load(open(HERE / "relabel44_result.json"))["final"]
    qa = {(r["item"], r["text"]): r for r in map(json.loads, open(qa_p))}
    t = json.load(open(tau_p))
    tau = t.get("tau")
    lines = json.load(open(lines_p))
    s = safety(items, final, qa, tau)
    N, safe = decide(s, tau, lines)
    tab = {c: {"right": sum(q[c][1] for q in lines), "wrong": sum(not q[c][1] and bool(q[c][0]) for q in lines), "gained": sum(q[c][1] > q["L"][1] for q in lines), "lost": sum(q[c][1] < q["L"][1] for q in lines)}
           for c in lines[0] if c != "id"}
    res = {"tau": t, "safety": s, "safety_bars_hold": safe, "n": len(lines), "lines": tab, "N": N}
    json.dump(res, open(out_p, "w"), indent=1)
    print(json.dumps(res, indent=1))
