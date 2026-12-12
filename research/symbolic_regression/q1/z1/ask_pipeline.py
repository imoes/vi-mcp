"""Z1 plan B through the whole pipeline (PLAN_Z1_askpipe.md): the 0.6B reader's list as today, plus an extractive reader (not trained by us) that is asked for
the facts on the question's path. CPU. No gold at answer time (the paragraphs are the gold ones, as in every Z1 arm).

  L  the list as it is: PREF (R3r + base) with the levers L1s+Bw+C+D
  S  asked only where the list is silent: the slots (relation, entity) at which the derivation stops (askback.state "missing")
  L+b, A+b  description only: L and A with the bridge rule (bridge_title.rule) on top
  A  asked at every slot on the path; the asked value replaces the list's, except that
       - "no answer" keeps the list's value,
       - an asked value that means the same as a listed one keeps the list's form (token subset, same date, same lexicon meaning)
Path: the question's goal template, followed hop by hop over the linked facts, new values included, at most 4 rounds. A slot is asked only in
the paragraph whose title links to its entity. Counting questions ("more directors") are never asked. For director, producer and composer an answer
naming several people is split at "and" and commas.
usage: ask_pipeline.py DEV.json R3R.jsonl BASE.jsonl RT NAME MODEL_DIR CACHE.jsonl OUT.json"""
import collections
import json
import re
import sys
from pathlib import Path

DEVP, RP, BP, RTD, NAME, MODEL, CACHE, OUT = sys.argv[1:9]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["askback.py", str(Path(DEVP).resolve().parent), RTD, NAME, OUT]
import askback as AB  # noqa: E402
sys.argv = ["bridge_title.py", DEVP, RP, BP, RTD, NAME, OUT]
import bridge_title as BT  # noqa: E402
from probe_match import entity  # noqa: E402
from probe_qa import ASK  # noqa: E402
L, Q, GT, S, F = AB.L, AB.Q, AB.GT, AB.S, AB.F
MULTI = {"director", "producer", "composer"}
TAU_REPLACE = 0.0      # configuration A: the asked value replaces a listed one only at this margin over "no answer" (0 = the model's own threshold)


class Reader:
    """probe_qa.py's reader with a cache on disk; only new questions load the model"""
    def __init__(self):
        self.cache, self.qa = {}, None
        if Path(CACHE).exists():
            for line in open(CACHE):
                r = json.loads(line); self.cache[(r["q"], r["text"])] = r

    def __call__(self, rel, title, text):
        q = ASK[rel].format(entity(title))
        if (q, text) not in self.cache:
            if self.qa is None:
                import torch
                from transformers import AutoModelForQuestionAnswering, AutoTokenizer
                self.torch, self.tok = torch, AutoTokenizer.from_pretrained(MODEL)
                self.qa = AutoModelForQuestionAnswering.from_pretrained(MODEL).float().eval()
            r = {"q": q, "text": text} | self.ask(q, text)
            self.cache[(q, text)] = r
            with open(CACHE, "a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return self.cache[(q, text)]

    def ask(self, q, ctx):                                          # identical to probe_qa.run.ask
        torch, tok = self.torch, self.tok
        enc = tok(q, ctx, truncation="only_second", max_length=384, stride=128, return_overflowing_tokens=True, return_offsets_mapping=True)
        best, null = (-1e9, ""), 1e9
        for w in range(len(enc["input_ids"])):
            with torch.no_grad():
                o = self.qa(input_ids=torch.tensor([enc["input_ids"][w]]), attention_mask=torch.tensor([enc["attention_mask"][w]]))
            s, e = o.start_logits[0].tolist(), o.end_logits[0].tolist()
            null = min(null, s[0] + e[0])
            sid, off = enc.sequence_ids(w), enc["offset_mapping"][w]
            ok = [k for k, v in enumerate(sid) if v == 1]
            for i in ok:
                for j in range(i, min(i + 30, ok[-1] + 1)):
                    if s[i] + e[j] > best[0]:
                        best = (s[i] + e[j], ctx[off[i][0]:off[j][1]].strip())
        return {"span": best[1], "score": best[0], "null": null, "answered": best[0] > null}


def same(rt, a, b):
    ta, tb = set(Q.norm(a).split()) - L.STOPW, set(Q.norm(b).split()) - L.STOPW
    if ta and tb and (ta <= tb or tb <= ta):
        return True
    if Q.day(a) is not None and Q.day(a) == Q.day(b):
        return True
    m = lambda v: {Q.norm(v)} | {Q.norm(x) for x in L.den_get(rt.den, v, F)}  # noqa: E731
    return bool((m(a) & m(b)) - {""})


def path(rt, x, reads):
    """(slots on the path, members, linked values) for configuration A"""
    titles = [t for t, _ in x["context"]]
    fev = L.bind_titles(S.anchor(reads), titles, no_self=True)
    mg = rt.matcher(x["question"])
    gev = GT.skeleton(mg[0], GT.resolve(mg[1], fev)) if mg else None
    if gev is None:
        return [], {}
    names = [e[0] for e in fev + gev] + [e[2] for e in fev + gev if e[1] in Q.ENTITY_RELS] + list(Q.GENDER.get(x["question"], {}))
    ids, _ = L.link_checked(names, fev, titles, weak_only=True)
    eid = lambda n: ids.get(n) or n  # noqa: E731
    mem = collections.defaultdict(list)
    for n, e in ids.items():
        mem[e].append(n)
    vals = collections.defaultdict(set)
    for s, r, o in fev:
        vals[(r, eid(s))].add(eid(o))
    slots = []
    if x["type"] in ("compositional", "inference"):
        rel = next((k for k in Q.KIN if k in x["question"].lower()), None) if x["type"] == "inference" else None
        if rel is not None and rel not in rt.kin:
            return [], mem
        for c in (AB.kin_chains(rt.kin[rel]) if rel else [tuple(r for _s, r, _o in gev)]):
            front = {eid(gev[0][0])}
            for r in c:
                slots += [(r, e) for e in sorted(front)]
                front = {v for e in front for v in vals.get((r, e), ())}
        return list(dict.fromkeys(slots)), mem
    op, special = Q.operator(x["question"], [e[0] for e in gev])
    if op is None or special == "count":
        return [], mem
    objs = {eid(o) for _s, _r, o in gev}
    bridges = sorted({r for s, r, o in gev if eid(o) in {eid(s2) for s2, _r, _o in gev}})
    attrs = ["date of birth", "date of death"] if special == "lifespan" else sorted({r for _s, r, _o in gev} - set(bridges))
    for c in dict.fromkeys(eid(s) for s, _r, _o in gev if eid(s) not in objs):
        slots += [(b, c) for b in bridges]
        for e in sorted({y for b in bridges for y in vals.get((b, c), ())} if bridges else {c}):
            known = [a for a in attrs if vals.get((a, e))]
            slots += [(a, e) for a in (attrs if special == "lifespan" else known or attrs)]
    return list(dict.fromkeys(slots)), mem


def run(rt, dev, reads0, order, conf, ask):
    reads, n = {i: reads0[i]["reads"] for i in order}, collections.Counter()
    done = collections.defaultdict(set)
    for _ in range(4):
        sc = rt.score({i: {"reads": reads[i]} for i in order}, order, F) if conf == "S" else None
        moved = False
        for i in order:
            x = dev[i]
            if conf == "S":
                st, slots, mem = AB.state(rt, x, reads[i], sc[i]["pred"])
                slots = slots if st == "missing" else []
            else:
                slots, mem = path(rt, x, reads[i])
            ctx = {t: " ".join(s) for t, s in x["context"]}
            for r, e in slots:
                T = AB.own_paragraph(x, (r, e), mem)
                if T is None or T not in ctx or r not in ASK or (r, T) in done[i]:
                    n["not askable"] += T is None
                    continue
                done[i].add((r, T))
                a = ask(r, T, ctx[T])
                n["asked"] += 1
                if not a["answered"]:
                    n["no answer"] += 1
                    continue
                new = [v for v in re.split(r"\s+and\s+|,\s*", a["span"]) if v] if r in MULTI else [a["span"]]
                ms = mem.get(e, [e]) + [T]
                mine = lambda rd, t: t[1] == r and (any(Q.norm(t[0]) == Q.norm(m) for m in ms) or (rd["title"] == T and S.name_tokens(t[0]) & S.name_tokens(T)))  # noqa: E731
                old = [t[2] for rd in reads[i] for t in rd["triples"] if mine(rd, t)]
                if old and any(same(rt, o, v) for o in old for v in new):
                    n["agrees with the list"] += 1
                    continue
                if old and a["score"] - a["null"] < TAU_REPLACE:
                    n["unsure, the list stays"] += 1
                    continue
                n["replaces" if old else "fills"] += 1
                reads[i] = [dict(rd, triples=[t for t in rd["triples"] if not mine(rd, t)]) for rd in reads[i]] + [{"title": T, "raw": "", "triples": [[T, r, v] for v in new]}]
                moved = True
        if not moved:
            break
    return rt.score({i: {"reads": reads[i]} for i in order}, order, F), n, done, reads


def bridged(rt, dev, reads, sc, order):
    add = {i: BT.rule(rt, dev[i], reads[i], sc[i]["pred"]) for i in order}
    return rt.score({i: {"reads": reads[i] + ([{"title": add[i][0][0], "raw": "", "triples": add[i]}] if add[i] else [])} for i in order}, order, F)


def main():
    dev = {q["_id"]: q for q in json.load(open(DEVP))}
    R, B = L.jl(RP), L.jl(BP)
    order = list(R)
    rt = L.Runtime()
    reads0 = L.merged(dev, R, B, None, order, F)
    res = {"set": NAME, "conf": {}}
    pred = {"L": rt.score(reads0, order, F)}
    ask = Reader()
    for c in ("S", "A"):
        pred[c], n, done, final = run(rt, dev, reads0, order, c, ask)
        res["conf"][c] = dict(n) | {"questions_asked": sum(bool(v) for v in done.values())}
    pred["L+b"] = bridged(rt, dev, {i: reads0[i]["reads"] for i in order}, pred["L"], order)
    pred["A+b"] = bridged(rt, dev, final, pred["A"], order)
    res["questions"] = [{"id": i, "type": dev[i]["type"], "gold": dev[i]["answer"]} | {c: [pred[c][i]["pred"], int(pred[c][i]["em_alias"] == 1)] for c in pred} for i in order]
    json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(NAME, "L right", sum(q["L"][1] for q in res["questions"]), "rows", len(order), json.dumps(res["conf"]))


if __name__ == "__main__":
    main()
