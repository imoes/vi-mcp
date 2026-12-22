"""Tests of the lever 1b code (no model, no GPU). Run with a Python that has clingo, numpy and pytest, or as a script."""
import copy
import json
import random

import s2 as S
import s2_data as SD
import z12_l1_data as D
import z12_l1b_analyze as AN
import z12_l1b_data as DA
import z12_l1b_eval as EV
import z12_l1b_pool as PO
import z12_l1b_test as T
import z12_pool as P


def item(slot, k=0):
    rnd = random.Random(f"test:{slot}:{k}")
    while True:
        it = SD.make_item(rnd, 7, "c2", "main", "train", f"t-{slot}-{k}")
        if it and (slot == "target" or slot in (it["rules"]["L1"]["form"], it["rules"]["L2"]["form"])):
            return it, rnd


def test_numbered():
    assert T.numbered("Sure!\n1. {A} x {R}.\n 2) \"b\"\n**3.** c\n- d\n4. `e`") == ["{A} x {R}.", "b", "c", "e"]


def test_letters():
    for s in ("{R}-linked things, don't you", "Every {A} fact is an {R} fact.", "{R}: the mirror of {A}; always.", "that {A}’s end"):
        assert T.letters_ok(s), s
    for s in ("uses p1 and {R}", "{A} → {R}", "café {A} {R}", "{A}/{R} pairs", "a 2nd {A} {R}"):
        assert not T.letters_ok(s), s


def test_prompts_render():
    held = P.lexicon()[0]
    for slot in T.SLOTS:
        assert "{" in T.author_prompt(slot) and SD.READING in T.author_prompt(slot)
        for f in PO.FRAMES:
            g = PO.gen_prompt(slot, f, held)
            assert P.family(slot, 0) not in g and all("{" + x + "}" in g for x in P.PLACEHOLDER.findall(P.family(slot, 0)))
            assert not (slot == "target" and "{A}" in g)
    assert len(PO.FRAMES) == 12


def test_place_changes_one_line():
    sent = {"plain": "ZZ {A} {R}", "join": "ZZ {A} {B} {R}", "inv": "ZZ {A} {R}", "neg": "ZZ {A} {C} {R}", "target": "ZZ {T} {L1} {L2}"}
    for slot, s in sent.items():
        for k in range(20):
            it, rnd = item(slot, k)
            new = T.place(it, slot, s, rnd)
            a, b = it["problem"].split("\n"), new["problem"].split("\n")
            diff = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
            assert len(diff) == 1 and diff[0][1].startswith("ZZ") and new["G"] == it["G"]
            assert new["l1b_name"] in diff[0][0] and new["l1b_name"] in diff[0][1]


def test_verdict():
    assert T.verdict("inv", ["s50(X,Y) :- p1(Y,X)."])[0] and not T.verdict("inv", ["s50(X,Y) :- p1(X,Y)."])[0]
    assert T.verdict("target", ["s60(X,Y) :- s51(X,Y).", "s60(X,Y) :- s60(X,Z), s52(Z,Y)."])[0]
    assert not T.verdict("target", ["s60(X,Y) :- s51(X,Y)."])[0] and not T.verdict("plain", [])[0]


def test_drop_reasons():
    ban, held = {("ordered", "pair")}, {"arrow"}
    w = lambda s: PO.why_drop("plain", s, ban, {"every {a} fact is an {r} fact."}, held, set())  # noqa: E731
    assert w("Every {A} edge is an {R} edge.") is None
    assert w("Every {A} arrow is {R}.").startswith("held-out word") and w("Each ordered pair of {A} is in {R}.").startswith("banned bigram")
    assert w("Every {A} fact is an {R} fact.") == "duplicate" and w("Every {A} edge.") == "placeholders or syntax"
    assert w("Every {A} edge is {Q} {R}.") == "placeholders or syntax" and w("Every {A} edge 是 {R}.").startswith("letters")


def test_link_cap():
    res = {"slots": {"plain": {f: {"kept": [{"s": f"{f} {i} {{A}} {'link' if i else 'edge'} {{R}}"} for i in range(5)]} for f in PO.FRAMES}}}
    out = PO.finalize(res)
    rows = [s for v in out["slots"]["plain"].values() for s in v]
    assert len(rows) == 16 and sum("link" in s for s in rows) == 4 and out["short (the coordinator decides before any training)"]["plain"]["kept"] == 16


def test_reword_arms():
    it, _ = item("inv", 3)
    old = {s: [P.family(s, i) for i in range(3)] for s in P.SLOTS}
    new = {"inv": {"f1": ["NEW1 {A} {R}"], "f2": ["NEW2 {A} {R}"]}, "target": {"f1": ["NEWT {T} {L1} {L2}"]}}
    c = {}
    ctl, plus = DA.reword(it, old, new, c)
    assert "NEW" not in ctl and ctl.count("\n") == plus.count("\n") == it["problem"].count("\n")
    for a, b, o in zip(ctl.split("\n"), plus.split("\n"), it["problem"].split("\n")):
        assert a == b or b.startswith("NEW")
        assert a == o or b == a or b.startswith("NEW")
    assert (ctl, plus) == tuple(DA.reword(it, old, new, {}))


def test_rounds_equal_the_frozen_repair():
    items = [item("plain", k)[0] for k in range(6)]
    bad = lambda it, k: it["G"] if k % 3 == 0 else (it["G"].replace(":-", ":- q9(X),", 1) if k % 3 == 1 else "nonsense(")  # noqa: E731
    recs = []
    for k, it in enumerate(items):
        g = bad(it, k + 1)
        recs.append({"gen": g, "report": S.SC.report(it, g)})

    def gen():
        n = [0]

        def g(prompts):
            out = []
            for _ in prompts:
                n[0] += 1; out.append((bad(items[n[0] % 6], n[0]), n[0] == 4))
            return out
        return g
    a, b = copy.deepcopy(recs), copy.deepcopy(recs)
    frozen = S.repair if S.repair is not EV.repair else None
    frozen(items, a, "info", gen(), "t"); EV.repair(items, b, "info", gen(), "t"); EV.repair(items, b, "perm", gen(), "t")
    assert all(len(r["info_rounds"]) == r["info_calls"] - 1 for r in b) and "perm" not in b[0]
    assert [{k: v for k, v in r.items() if k != "info_rounds"} for r in b] == a and any(r["info_calls"] > 1 for r in b)


def test_stage1_rule():
    w = [("inv", i) for i in range(100)]
    pr = {x: [8, 10] for x in w}
    assert AN.stage1({x: [10, 10] for x in w}, pr)["stage 1"] == "passes"
    assert AN.stage1({x: [9, 10] for x in w}, pr)["stage 1"] == "passes"
    few = {x: [9 if x[1] < 60 else 8, 10] for x in w}  # 60 of 200 failures removed: below a third
    r = AN.stage1(few, pr)
    assert r["stage 1"] == "ends the lever" and r["p (sign-flip over wordings)"] < 0.05
    assert AN.stage1({x: [7, 10] for x in w}, pr)["stage 1"] == "ends the lever"
    one = {x: ([10, 10] if x[1] == 0 else [8, 10]) for x in w}
    assert AN.stage1(one, pr)["stage 1"] == "ends the lever"


def test_by_wording_and_gate_counts():
    test = {f"a{i}": {"l1b": ["inv", i % 2]} for i in range(4)}
    recs = {f"a{i}": {"none": i < 1} for i in range(4)}
    assert AN.by_wording(test, recs) == {("inv", 0): [1, 2], ("inv", 1): [0, 2]} and AN.failures(AN.by_wording(test, recs)) == 3


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
