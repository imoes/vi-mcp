"""Z1: in-house numbers for a reader that sees the question and writes the evidence triples (DRAFT_PLAN_Z1_qread.md). CPU, no model, spent sets and TRAIN; exploratory.
  gold RT NAME=DEV:R3R:BASE ... OUT.json                 today's program on the gold triples (spent sets)
  miss MISS.json SCORE.json DEV RT OUT.json              is the gold answer a string in the gold paragraphs, per miss class?
  rows DATA_IDS.zip SAFE_TRAIN.txt TESTN OUT.json USED.json ...   TRAIN questions left under several exclusion rules, and how many have every value stated"""
import collections
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TYPES = ("compositional", "inference", "comparison", "bridge_comparison")


def runtime(rt_dir):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", "x", "x", "x"]
    import ask_pipeline as P
    return P, P.L.Runtime()


def gold_reads(x, Q):
    """the gold triples as a read: each under the paragraph its subject names"""
    ts = [t for t, _ in x["context"]]
    rd = collections.OrderedDict()
    for s, r, o in x["evidences"]:
        t = next((t for t in ts if t == s), None) or next((t for t in ts if Q.norm(t) == Q.norm(s)), s)
        rd.setdefault(t, []).append([s, r, o])
    return {"reads": [{"title": t, "raw": "", "triples": v} for t, v in rd.items()]}


def gold(rt_dir, sets, out):
    P, rt = runtime(rt_dir)
    L, Q, F = P.L, P.Q, P.F
    res, per = collections.defaultdict(collections.Counter), []
    for spec in sets:
        name, paths = spec.split("=")
        d, r, b = paths.split(":")
        dev = {q["_id"]: q for q in json.load(open(d))}
        R, B = L.jl(r), L.jl(b)
        order = [i for i in R if i in dev and i in B]
        G = {i: gold_reads(dev[i], Q) for i in order}
        lst = L.merged(dev, R, B, None, order, F)
        mix = {i: L.pref(G[i], lst[i], dev[i], F) for i in order}
        sL, sG, sM = rt.score(lst, order, F), rt.score(G, order, F), rt.score(mix, order, F)
        for i in order:
            x, t = dev[i], dev[i]["type"]
            mg = rt.matcher(x["question"])
            why = "right" if sG[i]["em_alias"] == 1 else "no goal template" if mg is None else "goal of another type" if mg[0][0] != t else "no answer" if not sG[i]["pred"] else "other answer"
            # the goal taken from the gold triples themselves instead of the question's template
            fev = P.S.anchor(G[i]["reads"])
            p = L.answer(x, L.bind_titles(fev, [a for a, _ in x["context"]], no_self=True), [tuple(e) for e in x["evidences"]], rt.kin, rt.den, F) or []
            g2 = len(p) == 1 and max(P.S.normalize_answer(p[0]) == P.S.normalize_answer(g) for g in rt.golds[i])
            for k in ((name, t), (name, "ALL"), ("all", t), ("all", "ALL")):
                c = res[k]; c["n"] += 1; c["L"] += sL[i]["em_alias"] == 1; c["gold"] += sG[i]["em_alias"] == 1; c["gold first, then list"] += sM[i]["em_alias"] == 1; c["gold, goal from triples"] += bool(g2)
                c["gold: " + why] += 1
            if why != "right":
                per.append({"set": name, "id": i, "type": t, "why": why, "q": x["question"], "answer": x["answer"], "pred": sG[i]["pred"], "ev": x["evidences"], "goal2": bool(g2)})
    json.dump({"table": {" ".join(k): dict(v) for k, v in res.items()}, "misses": per}, open(out, "w"), indent=1, ensure_ascii=False)
    for k, v in res.items():
        print(k, dict(v))


def canon(rt_dir, sets, out):
    """chain questions: the gold triples with one name per entity (the second triple's subject written as the first one's object); today's program, unchanged"""
    P, rt = runtime(rt_dir)
    L, Q, F = P.L, P.Q, P.F
    c = collections.Counter()
    for spec in sets:
        d = spec.split("=")[1].split(":")[0]
        dev = {q["_id"]: q for q in json.load(open(d)) if q["type"] in ("compositional", "inference")}
        order = list(dev)
        for mode in ("as given", "one name", "one name, start as in the question"):
            G = {}
            for i in order:
                x = dev[i]; ev = [list(e) for e in x["evidences"]]
                if mode != "as given" and len(ev) == 2:
                    ev[1][0] = ev[0][2]
                mg = rt.matcher(x["question"])
                if mode.endswith("question") and mg and mg[1]:
                    ev[0][0] = mg[1][0]
                G[i] = {"reads": [{"title": e[0], "raw": "", "triples": [e]} for e in ev]}
            sc = rt.score(G, order, F)
            for i in order:
                c[mode, dev[i]["type"], "right"] += sc[i]["em_alias"] == 1; c[mode, dev[i]["type"], "n"] += 1
                last = P.S.normalize_answer(dev[i]["evidences"][-1][2])
                if mode == "as given":
                    c["last object is the answer", dev[i]["type"]] += any(last == P.S.normalize_answer(g) for g in rt.golds[i]); c["two triples", dev[i]["type"]] += len(dev[i]["evidences"]) == 2
    for k, v in sorted(c.items(), key=str):
        print(k, v)


def miss(miss_p, score_p, dev_p, rt_dir, out):
    P, rt = runtime(rt_dir)
    Q = P.Q
    dev = {q["_id"]: q for q in json.load(open(dev_p))}
    m = json.load(open(miss_p))
    c, rows = collections.Counter(), []
    for r in m["rows"]:
        if not r["missed"]:
            continue
        x = dev[r["id"]]
        sup = {t for t, _ in x["supporting_facts"]}
        text = " " + Q.norm(" ".join(t + " . " + " ".join(s) for t, s in x["context"] if t in sup)) + " "
        n = lambda v: f" {re.sub(r'[^a-z0-9]+', ' ', Q.norm(v)).strip()} " in text  # noqa: E731
        k = "yes/no" if x["answer"] in ("yes", "no") else "gold string" if n(x["answer"]) else "only an accepted alias" if any(n(g) for g in rt.golds[r["id"]]) else "nowhere"
        c[r["cls"], k] += 1; c[r["cls"], k, "blind right"] += r["blind"]; c[r["cls"], k, "program right on gold"] += r["gold_facts_answer"]
        rows.append({"id": r["id"], "type": x["type"], "class": r["cls"], "judge": r["j"], "blind": r["blind"], "where": k, "q": x["question"], "answer": x["answer"], "ev": x["evidences"]})
    json.dump(rows, open(out, "w"), indent=1, ensure_ascii=False)
    for k, v in sorted(c.items(), key=str):
        print(k, v)


def rows(zip_p, safe_p, testn, out, used_p):
    import precheck as C
    ns = C.rules(zip_p); norm = ns["norm"]
    used = {q["_id"] for p in used_p for q in json.load(open(p))}
    dev, ctx_t, ctx_x, sup_id, sup_t, sup_x, pairs, trip, dq = [], set(), set(), set(), set(), set(), set(), set(), set()
    key = lambda s: norm(s)[:400]  # noqa: E731

    def info(x):
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"])); ctx = {t: " ".join(s) for t, s in x["context"]}
        return {"ids": {i for i in x["entity_ids"].split("_") if i}, "t": {norm(t) for t in sup}, "x": {key(ctx[t]) for t in sup if t in ctx},
                "pairs": {frozenset((s, o)) for s, r, o in ns["triples"](x) if r not in ns["DATES"]}, "trip": set(ns["triples"](x)), "q": norm(x["question"])}
    devs = {}
    for x in ns["stream"]("data_ids/dev.json"):
        devs[x["_id"]] = (x["type"], info(x))
        for t, s in x["context"]:
            ctx_t.add(norm(t)); ctx_x.add(key(" ".join(s)))
    tst_t, tst_x = set(ctx_t), set(ctx_x)
    for x in ns["stream"]("data_ids/test.json"):
        for t, s in x["context"]:
            tst_t.add(norm(t)); tst_x.add(key(" ".join(s)))
    rnd = random.Random("z1-qread-count")                     # a stand-in for a future test set, only to count
    free = collections.defaultdict(list)
    for i, (t, _) in sorted(devs.items()):
        if i not in used:
            free[t].append(i)
    fut = {i for t in TYPES for i in rnd.sample(free[t], int(testn) // 4)}
    spent = [i for i in used if i in devs]
    U = lambda ids: {k: set().union(*[devs[i][1][k] for i in ids]) for k in ("ids", "t", "x", "pairs", "trip")} | {"q": {devs[i][1]["q"] for i in ids}}  # noqa: E731
    sets = {"C all DEV gold paragraphs": U(list(devs)), "D spent + future test": U(spent + sorted(fut)), "E fresh4-7-size gate + future test": U(sorted(fut))}
    noisy = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    n, st, ex = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    tok = collections.defaultdict(list)
    for x in ns["stream"]("data_ids/train.json"):
        f, t = info(x), x["type"]
        ctx = {a: " ".join(s) for a, s in x["context"]}
        sup = [a for a in dict.fromkeys(a for a, _ in x["supporting_facts"]) if a in ctx]
        noise = " ".join(x["question"].split()) in noisy
        text = " " + norm(" ".join(a + " . " + ctx[a] for a in sup)) + " "
        lit = all(f" {norm(o)} " in text for _s, _r, o in x["evidences"])
        own = all(any((norm(a) == norm(s) or norm(C.entity(a)) == norm(C.entity(s))) and C.spot(ns, r, o, ctx[a]) >= 0 for a in sup) for s, r, o in x["evidences"])
        rule = {"0 none": True, "A no gold title in a DEV/TEST context": not (f["t"] & tst_t), "B no gold title in a DEV context": not (f["t"] & ctx_t)}
        for name, u in sets.items():
            para = not (f["ids"] & u["ids"] or f["t"] & u["t"] or f["x"] & u["x"])
            rule[name + ", paragraph"] = para
            rule[name + ", paragraph or fact pair"] = para and not (f["pairs"] & u["pairs"]) and f["q"] not in u["q"]
        for name, ok in rule.items():
            if ok:
                n[name][t] += 1; n[name][t + " / not SAFE-noisy"] += not noise
                n[name][t + " / every value in the gold paragraphs"] += lit and not noise
                n[name][t + " / every value stated in its own paragraph"] += own and not noise
        if len(tok[t]) < 3000:
            tok[t].append((len(x["question"]) + sum(len(a) + len(ctx[a]) for a in sup), sum(len(s) + len(r) + len(o) + 8 for s, r, o in x["evidences"]), len(x["evidences"])))
    res = {"dev": len(devs), "used": len(used), "unused_dev": {t: len(v) for t, v in free.items()}, "future_test": len(fut), "rules": {k: dict(v) for k, v in n.items()},
           "chars_per_row": {t: {"question+gold paragraphs": round(sum(a for a, _b, _c in v) / len(v)), "target": round(sum(b for _a, b, _c in v) / len(v)), "triples": round(sum(c for _a, _b, c in v) / len(v), 2)} for t, v in tok.items()}}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    if c == "gold":
        gold(a[0], a[1:-1], a[-1])
    elif c == "canon":
        canon(a[0], a[1:-1], a[-1])
    elif c == "miss":
        miss(*a)
    elif c == "rows":
        rows(a[0], a[1], a[2], a[3], a[4:])
