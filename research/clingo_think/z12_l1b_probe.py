"""PREREG_CT_Z12_L1B_PROBE: why does GR-P+ read family 4's union sentence as a chain? The sentence is edited in 20 testD7F4 items; everything else stays.
8 frames x 7 cells. Cells: the phrase "wherever <relation> leads" kept or replaced (both words), crossed with no noun "link" or "an <R> link" (the 2 x 2);
three extra cells, reported only: one word of the phrase replaced, or every relation written with "link".
  make TESTD7F4 OUTDIR       -> OUTDIR/testPROBE.jsonl (1,120 items)
  score PROBE PP PR          the two eval files (first try) -> the registered reading; needs clingo"""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import z12_l1_a2_wordings as W
import z12_l1_data as D
import z12_pool as P

N_ITEMS, BAR = 20, 0.25
ALT_W, ALT_V = "everywhere", "points"        # in no rule sentence of either arm's training rows
FRAMES = (                                    # {X} {x} the new relation, {W} {w} "wherever", {V} "leads", {a} {b} the two source relations
    "{X} {V} {w} {a} {V} and {w} {b} {V}.",
    "{W} {a} {V} and {w} {b} {V}, {x} {V}.",
    "{X} {V} {w} {a} {V}, and {x} {V} {w} {b} {V}.",
    "{W} {a} {V}, {x} {V}, and {w} {b} {V}, {x} {V}.",
    "{X} {V} {w} {a} {V} and also {w} {b} {V}.",
    "{X} {V} both {w} {a} {V} and {w} {b} {V}.",
    "{W} {a} {V}, {x} {V} too, and the same goes for {b}.",
    "{X} {V} {w} {a} {V}. {X} also {V} {w} {b} {V}.",
)
CELLS = {                                     # (wherever kept, leads kept, link: 0 none, 1 the new relation, 2 all three)
    "phrase, no link": (1, 1, 0), "phrase, link": (1, 1, 1), "no phrase, no link": (0, 0, 0), "no phrase, link": (0, 0, 1),
    "extra: only leads": (0, 1, 0), "extra: only wherever": (1, 0, 0), "extra: phrase words, all links": (1, 1, 2),
}


def sentence(frame, cell, R, A, B):
    kw, kv, link = CELLS[cell]
    w, v = "wherever" if kw else ALT_W, "leads" if kv else ALT_V
    x = f"an {R} link" if link else R
    a, b = (f"an {A} link", f"an {B} link") if link == 2 else (A, B)
    return FRAMES[frame].format(X=x[0].upper() + x[1:] if link else x, x=x, W=w.capitalize(), w=w, V=v, a=a, b=b)


def union_rule(it):
    R = it["rules"]
    u = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"] if r["form"] == "union"}
    return next(iter(u.values())) if len(u) == 1 else None


def pick(items):
    ok = [it for it in items if union_rule(it)]
    return sorted(ok, key=lambda it: hashlib.sha256(f"ct-z12-l1b:probe:{it['id']}".encode()).hexdigest())[:N_ITEMS]


def make(src, out):
    res = []
    for f, c in itertools.product(range(len(FRAMES)), CELLS):
        for it in pick(src):
            r = union_rule(it)
            old = P.FAMILY4["union"].format(R=r["name"], A=r["a"], B=r["b"])
            assert it["problem"].split("\n").count(old) == 1, it["id"]
            new = sentence(f, c, r["name"], r["a"], r["b"])
            res.append({**it, "id": f"probe-{f}-{list(CELLS).index(c)}-{it['id']}", "problem": it["problem"].replace("\n" + old + "\n", "\n" + new + "\n"),
                        "probe": [f, c]})
    out.mkdir(parents=True, exist_ok=False)
    D.write(out / "testPROBE.jsonl", res)
    return res


def read(it, gen):
    r = union_rule(it)
    mine = W.own(gen, r["name"])
    if W.right(W.own(it["G"], r["name"]), mine, r["name"]):
        return "right"
    return "chain" if W.shape(mine, r).startswith("chain") else "other"


def shares(items, path):
    """{(frame, cell): {reading: share}}"""
    recs = {x["id"]: x for x in json.load(open(path, encoding="utf-8"))["sets"]["testPROBE"]["items"]}
    assert set(recs) == {it["id"] for it in items}
    out = {}
    for it in items:
        c = out.setdefault(tuple(it["probe"]), {"right": 0, "chain": 0, "other": 0})
        c[read(it, recs[it["id"]]["gen"])] += 1 / N_ITEMS
    return out


def effect(d):
    """d: one difference per frame -> mean, exact two-sided sign-flip p"""
    t = abs(sum(d)) - 1e-9
    flips = list(itertools.product((1, -1), repeat=len(d)))
    return sum(d) / len(d), sum(abs(sum(s * x for s, x in zip(f, d))) >= t for f in flips) / len(flips)


def verdict(pp, pr):
    d = {k: pp[k]["chain"] - pr[k]["chain"] for k in pp}
    n, (PN, PL, NN, NL) = range(len(FRAMES)), list(CELLS)[:4]
    ph, ph_p = effect([(d[f, PN] + d[f, PL] - d[f, NN] - d[f, NL]) / 2 for f in n])
    st, st_p = effect([(d[f, PN] + d[f, NN] - d[f, PL] - d[f, NL]) / 2 for f in n])
    a, b = ph >= BAR and ph_p < 0.05, st >= BAR and st_p < 0.05
    valid = pp[0, PN]["chain"] >= 0.8 - 1e-9 and pr[0, PN]["chain"] <= 0.3 + 1e-9
    return {"unchanged sentence, chains GR-P+ / GR-Pr": [round(pp[0, PN]["chain"], 3), round(pr[0, PN]["chain"], 3)],
            "phrase effect (A)": [round(ph, 3), ph_p], "style effect (B)": [round(st, 3), st_p],
            "reading": "void: the failure is not reproduced" if not valid else "A and B" if a and b else "A, the phrase" if a else "B, the style" if b else "neither"}


def main():
    if sys.argv[1] == "make":
        print(len(make(D.rows(sys.argv[2]), Path(sys.argv[3]))))
        return
    items = D.rows(sys.argv[2])
    pp, pr = (shares(items, p) for p in sys.argv[3:5])
    table = {c: {t: {k: round(sum(s[f, c][k] for f in range(len(FRAMES))) / len(FRAMES), 3) for k in ("right", "chain", "other")}
                 for t, s in (("GR-P+", pp), ("GR-Pr", pr))} for c in CELLS}
    per = {f"{f}: {c}": [round(pp[f, c]["chain"], 2), round(pr[f, c]["chain"], 2)] for f, c in pp}
    print(json.dumps({**verdict(pp, pr), "cells": table, "chains per sentence [GR-P+, GR-Pr]": per}, indent=1))


if __name__ == "__main__":
    main()
