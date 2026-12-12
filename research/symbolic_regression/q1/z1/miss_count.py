"""Z1: what the questions that S1 misses are lost to (PLAN_Z1_miss.md). CPU, cached answers of the second reader, spent sets, exploratory.

  prep  DEV R3R BASE RT SCORE.json TRAINED_DIR CACHE2 OUTDIR     every missed question and 40 controls (S1 right), shuffled under neutral numbers:
        answer_items.json  question + matching paragraphs                                  (for the blind answerer: no gold, no prediction)
        judge_items.json   the same + gold answer, gold facts, S1's answer                 (for the judge)
        key.json           number -> id, control or missed, the code's findings            (for nobody until both label files are in)
  final OUTDIR RT DEV  reads answers.json and judge.json from OUTDIR and applies the plan's rule
Python needs clingo, torch and transformers (the reader is loaded only if an answer is not in the cache)."""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, CONTROLS = "z1-miss-2026-12-08", 40
FACT = ("stated", "inferable", "other", "not_stated")
SAME = ("same", "part", "different", "none")
NEED = 36                                        # 640 - 604


def has(rt, L, Q, trip, s, p, o):
    """error_count.has: a read holds the gold fact; generous on purpose"""
    tok = lambda z: set(Q.norm(z).split()) - L.STOPW  # noqa: E731

    def same_obj(a, b):
        ta, tb = tok(a), tok(b)
        if ta and tb and (ta <= tb or tb <= ta):
            return True
        if Q.day(a) is not None and Q.day(a) == Q.day(b):
            return True
        return bool(({Q.norm(a)} | {Q.norm(x) for x in rt.den.get(a, [])}) & ({Q.norm(b)} | {Q.norm(x) for x in rt.den.get(b, [])}) - {""})
    other = False
    for t, s2, p2, o2 in trip:
        subj = bool(tok(s) & (tok(s2) | tok(t)))
        if p2 == p and subj:
            if same_obj(o, o2):
                return "read"
            other = True
        inv = (p in ("spouse", "sibling") and p2 == p) or (p in ("father", "mother") and p2 == "child") or (p == "child" and p2 in ("father", "mother"))
        if inv and same_obj(s, o2) and same_obj(o, s2):
            return "read"
    return "other value" if other else "missing"


def prep(dev_p, r3r_p, base_p, rt_dir, score_p, model, cache, outdir):
    out = Path(outdir).resolve(); out.mkdir(parents=True, exist_ok=True)
    dev_p, r3r_p, base_p = (str(Path(p).resolve()) for p in (dev_p, r3r_p, base_p))
    d = json.load(open(score_p))
    score = {q["id"]: q for q in (d["questions"] if isinstance(d, dict) else d)}
    sys.path.insert(0, str(HERE))
    sys.argv = ["ask_pipeline.py", dev_p, r3r_p, base_p, rt_dir, "miss", model, cache, "unused"]
    import ask_pipeline as P
    L, Q = P.L, P.Q
    dev = {q["_id"]: q for q in json.load(open(dev_p))}
    R, B = L.jl(r3r_p), L.jl(base_p)
    order = [i for i in R if i in dev and i in B]
    rt = L.Runtime()
    sc, _n, _d, reads = P.run(rt, dev, L.merged(dev, R, B, None, order, P.F), order, "S", P.Reader())
    bad = [i for i in order if [sc[i]["pred"], int(sc[i]["em_alias"] == 1)] != score[i]["S1"]]
    assert not bad and len(order) == len(score), f"{len(bad)} answers differ from the score file"
    gold = rt.score({i: {"reads": [{"title": "gold", "raw": "", "triples": [list(t) for t in dev[i]["evidences"]]}]} for i in order}, order, P.F)
    missed = [i for i in order if sc[i]["em_alias"] != 1]
    rng = random.Random(SEED)
    control = rng.sample(sorted(i for i in order if sc[i]["em_alias"] == 1 and dev[i]["type"] in ("compositional", "inference")), CONTROLS)
    items = sorted(missed) + control
    rng.shuffle(items)
    A, J, K = [], [], {}
    for n, i in enumerate(items, 1):
        x, k = dev[i], f"n{n:03d}"
        sup = {t for t, _ in x["supporting_facts"]}
        paras = [{"title": t, "text": " ".join(s)} for t, s in x["context"] if t in sup]
        fin = [(rd["title"], *t) for rd in reads[i] for t in rd["triples"]]
        raw = [(rd["title"], *t) for X in (R, B) for rd in X[i]["reads"] for t in rd["triples"]]
        A.append({"n": k, "question": x["question"], "paragraphs": paras})
        J.append({"n": k, "question": x["question"], "paragraphs": paras, "expected_answer": x["answer"], "facts": x["evidences"], "given_answer": sc[i]["pred"]})
        K[k] = {"id": i, "type": x["type"], "missed": i in set(missed), "pred": sc[i]["pred"], "gold": x["answer"], "gold_facts_answer": gold[i]["em_alias"] == 1,
                "in_final": [has(rt, L, Q, fin, *e) for e in x["evidences"]], "in_either": [has(rt, L, Q, raw, *e) for e in x["evidences"]]}
    for f, v in (("answer_items.json", A), ("judge_items.json", J), ("key.json", K)):
        json.dump(v, open(out / f, "w"), indent=1, ensure_ascii=False)
    print(len(missed), "missed,", len(control), "controls")


def classify(k, j):
    """the plan's rule, the first that applies"""
    if j is None or len(j.get("facts", [])) != len(k["in_final"]) or any(f not in FACT for f in j["facts"]) or j.get("given") not in SAME:
        return "unclear"
    if "not_stated" in j["facts"]:
        return "text"
    if "other" in j["facts"] or (k["pred"] and j["given"] in ("same", "part")):
        return "gold"
    return "derivation" if all(v == "read" for v in k["in_final"]) else "read"


def summary(K, A, J, right):
    C = collections.Counter
    rows = [dict(k, n=n, cls=classify(k, J.get(n)), j=J.get(n), answer=A.get(n, ""), blind=right(k["id"], A.get(n, ""))) for n, k in K.items()]
    M, O = [r for r in rows if r["missed"]], [r for r in rows if not r["missed"]]
    sup = lambda r: bool(r["j"]) and bool(r["j"]["facts"]) and all(f in ("stated", "inferable") for f in r["j"]["facts"])  # noqa: E731
    strict = lambda r: bool(r["j"]) and bool(r["j"]["facts"]) and all(f == "stated" for f in r["j"]["facts"])  # noqa: E731
    base = 640 - NEED                            # S1 on fresh7
    return {"missed": len(M), "classes": dict(C(r["cls"] for r in M)), "by_type": {t: dict(C(r["cls"] for r in M if r["type"] == t)) for t in sorted({r["type"] for r in M})},
            "empty_answers": dict(C(r["cls"] for r in M if not r["pred"])),
            "read_kinds": dict(C(" + ".join(sorted({v for v in r["in_final"] if v != "read"})) for r in M if r["cls"] == "read")),
            "read_but_other_reader_had_it": sum(r["cls"] == "read" and all(v == "read" for v in r["in_either"]) for r in M),
            "read_position": dict(C("+".join(str(a + 1) for a, v in enumerate(r["in_final"]) if v != "read") + f" of {len(r['in_final'])}" for r in M if r["cls"] == "read")),
            "gold_kinds": dict(C("text gives another value" if "other" in r["j"]["facts"] else r["j"]["given"] for r in M if r["cls"] == "gold")),
            "ceilings": {"C1 blind strong reader": base + sum(r["blind"] for r in M), "C2 text states or implies every fact": base + sum(map(sup, M)),
                         "C2s every fact stated": base + sum(map(strict, M)), "C3 = C2 and today's program answers on the gold facts": base + sum(sup(r) and r["gold_facts_answer"] for r in M)},
            "blind_right_by_class": dict(C(r["cls"] for r in M if r["blind"])), "gold_facts_answer_by_class": dict(C(r["cls"] for r in M if r["gold_facts_answer"])),
            "controls": {"n": len(O), "classes": dict(C(r["cls"] for r in O)), "blind_right": sum(r["blind"] for r in O), "supported": sum(map(sup, O)), "given": dict(C((r["j"] or {}).get("given") for r in O))}}, rows


def final(outdir, rt_dir, dev_p):
    out = Path(outdir).resolve()
    sys.path.insert(0, str(HERE))
    sys.argv = ["z1_levers.py", "score", str(Path(dev_p).resolve().parent), rt_dir]
    import z1_levers as L
    rt = L.Runtime()
    load = lambda f: {r["n"]: r for r in json.load(open(out / f))}  # noqa: E731
    K, A, J = json.load(open(out / "key.json")), {n: r["answer"] for n, r in load("answers.json").items()}, load("judge.json")
    norm = L.S.normalize_answer
    res, rows = summary(K, A, J, lambda i, a: bool(a) and any(norm(a) == norm(g) for g in rt.golds[i]))
    json.dump(res | {"rows": rows}, open(out / "miss.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["prep"] and len(a) == 9:
        prep(*a[1:])
    elif a[:1] == ["final"] and len(a) == 4:
        final(*a[1:])
    else:
        print(__doc__); sys.exit(2)
