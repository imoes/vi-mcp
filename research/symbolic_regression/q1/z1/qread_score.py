"""Z1 question-aware reader: the gate and its controls (PREREG_Z1_qread.md). CPU; S1 from stored reads and the cached answers of its second reader.
  gate OUT.json RT MODEL_DIR ITEMS.json READ.jsonl SPAN.jsonl|- CONTROLS_DIR|- NAME=DEV:R3R:BASE:CACHE ...
N (decides): the two facts the 0.6B model writes, each kept only if its object stands in the gold paragraphs; today's program on these facts alone; where it gives no answer, S1's answer.
T (comparison): the span model's answer; where it gives none, S1's. Right = official alias EM. CONTROLS_DIR holds a.json, b.json, c.json and reads a.jsonl, b.jsonl, c.jsonl (and span_a.jsonl, ...)."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qread_rows import parse  # noqa: E402
GATE, BAR_A, BAR_B, BAR_C, MIN_A = 660, 1 / 3, 20, 1 / 2, 20


def jl(p):
    return {x["id"]: x for x in map(json.loads, open(p))}


def facts(Q, raw, paras, ground=True):
    text = " " + " ".join(Q.norm(t) + " " + Q.norm(x + " .") for t, x in paras) + " "
    return [t for t in parse(raw) if Q.norm(t[2]) and (not ground or f" {Q.norm(t[2])} " in text)]


def program(P, rt, ids, tr):
    """{id: (answer, right)} of today's program on these facts alone"""
    sc = rt.score({i: {"reads": [{"title": t[0], "raw": "", "triples": [t]} for t in tr[i]]} for i in ids}, ids, P.F)
    return {i: (sc[i]["pred"], sc[i]["em_alias"] == 1) for i in ids}


def em(P, rt, i, a):
    return any(P.S.normalize_answer(a) == P.S.normalize_answer(g) for g in rt.golds[i])


def outcome(n_right, n):
    return "UNDETERMINED" if n != 1000 else "PASS" if n_right >= GATE else "STOP"


def bars(a_base, a_old, b_right, c_base, c_right):
    """the three control bars; True = held"""
    return {"a": None if a_base < MIN_A else a_old <= BAR_A * a_base, "b": b_right <= BAR_B, "c": c_right <= BAR_C * c_base}


def gate(out, rt_dir, model, items_p, read_p, span_p, ctl, sets):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", model, "x", "x"]
    import ask_pipeline as P
    L, Q = P.L, P.Q
    rt, items, read = L.Runtime(), {i["id"]: i for i in json.load(open(items_p))}, jl(read_p)
    span = jl(span_p) if span_p != "-" else {}
    s1, dev, lists = {}, {}, {}
    for spec in sets:
        d, r, b, cache = spec.split("=")[1].split(":")
        ds = {q["_id"]: q for q in json.load(open(d))}
        R, B = L.jl(r), L.jl(b)
        order = [i for i in R if i in ds and i in B]
        P.CACHE = cache
        lst = L.merged(ds, R, B, None, order, P.F)
        sc, _n, _d, fin = P.run(rt, ds, lst, order, "S", P.Reader())
        s1 |= {i: (sc[i]["pred"], sc[i]["em_alias"] == 1) for i in order}
        dev |= ds; lists |= {i: fin[i] for i in order}
    ids = [i for i in items if i in read and i in s1]
    tr = {i: facts(Q, read[i]["raw"], items[i]["paras"]) for i in ids}
    own = program(P, rt, ids, tr)
    N = {i: own[i] if own[i][0] else s1[i] for i in ids}
    T = {i: ((span[i]["span"], em(P, rt, i, span[i]["span"])) if span.get(i, {}).get("span") else s1[i]) for i in ids} if span else {}

    def line(X, sel):
        r = sum(X[i][1] for i in sel)
        return {"n": len(sel), "right": r, "wrong": sum(bool(X[i][0]) and not X[i][1] for i in sel), "gained_over_S1": sum(X[i][1] > s1[i][1] for i in sel), "lost": sum(X[i][1] < s1[i][1] for i in sel)}
    types = {t: [i for i in ids if items[i]["type"] == t] for t in ("compositional", "inference")} | {"all": ids}
    res = {"gate": outcome(sum(N[i][1] for i in ids), len(ids)), "needs": GATE, "lines": {k: {t: line(X, sel) for t, sel in types.items()} for k, X in (("S1", s1), ("N", N), ("N without S1", own), ("T", T)) if X},
           "facts": {"written": sum(len(parse(read[i]["raw"])) for i in ids), "kept": sum(len(t) for t in tr.values()), "two_kept": sum(len(t) == 2 for t in tr.values()), "answer_from_S1": sum(not own[i][0] for i in ids),
                     "stopped_in_a_loop": sum(read[i]["stopped_repetition"] for i in ids)},
           "seconds_per_question": round(sum(read[i]["seconds"] for i in ids) / max(1, len(ids)), 2), "answer_tokens_per_question": round(sum(read[i]["answer_tokens"] for i in ids) / max(1, len(ids)), 1)}
    if ctl != "-":
        c = {}
        for k in "abc":
            it, rd = {x["id"]: x for x in json.load(open(Path(ctl) / f"{k}.json"))}, jl(Path(ctl) / f"{k}.jsonl")
            q = [i for i in it if i in rd and i in own]
            p = program(P, rt, q, {i: facts(Q, rd[i]["raw"], it[i]["paras"], ground=k != "b") for i in q})
            base = [i for i in q if own[i][1]]
            c[k] = {"n": len(q), "of": len(it), "right_unaltered": len(base), "still_the_old_answer": sum(p[i][1] for i in base), "old_answer_in_all": sum(p[i][1] for i in q), "no_answer": sum(not p[i][0] for i in q)}
            sp = Path(ctl) / f"span_{k}.jsonl"
            if sp.exists() and span:
                sv = jl(sp)
                b2 = [i for i in q if i in sv and em(P, rt, i, span[i]["span"] or "")]
                c[k]["T"] = {"right_unaltered": len(b2), "still_the_old_answer": sum(em(P, rt, i, sv[i]["span"]) for i in b2)}
            if k in "ac":                                  # the same on S1's stored facts: a, the name changed in the facts of paragraph 1; c, those facts dropped
                alt = {}
                for i in q:
                    start = {t for t, _ in items[i]["paras"]} - {t for t, _ in it[i]["paras"]} if k == "c" else {t for (t, x), (_t, y) in zip(items[i]["paras"], it[i]["paras"]) if x != y}
                    alt[i] = {"reads": [rd2 if rd2["title"] not in start else dict(rd2, triples=[] if k == "c" else [[a, r, o.replace(it[i]["old"], it[i]["new"])] for a, r, o in rd2["triples"]]) for rd2 in lists[i]]}
                sc = rt.score(alt, q, P.F)
                b1 = [i for i in q if s1[i][1]]
                c[k]["S1_simulated"] = {"right_unaltered": len(b1), "still_the_old_answer": sum(sc[i]["em_alias"] == 1 for i in b1)}
        res["controls"] = c
        res["bars_held"] = bars(c["a"]["right_unaltered"], c["a"]["still_the_old_answer"], c["b"]["old_answer_in_all"], c["c"]["right_unaltered"], c["c"]["still_the_old_answer"])
    json.dump(res | {"questions": [{"id": i, "type": items[i]["type"], "q": items[i]["question"], "gold": dev[i]["answer"], "raw": read[i]["raw"], "own": own[i], "N": N[i], "S1": s1[i], "T": T.get(i)} for i in ids]}, open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    v = sys.argv[1:]
    assert v[0] == "gate"
    gate(*v[1:8], v[8:])
