"""Tests for ei_variants.py (PREREG_CT_EI_DRAFT arm c'): variants differ from G as text and every one passes the hardened verifier.
Items from the code generator (s2_data.make_item), depths 1-5. Run: python -m pytest -q test_ei_variants.py"""
import random

import pytest

import ei_variants as E
import ei_verifier as V
import s2_data


@pytest.fixture(scope="module")
def items():
    rnd, out = random.Random("ct-ei:test:variants"), []
    while len(out) < 40:
        it = s2_data.make_item(rnd, 1 + len(out) % 5, "c2", "main", "train", f"ei-var-{len(out)}")
        if it is not None:
            out.append(it)
    return out


def test_every_variant_is_accepted_and_new(items):
    n = 0
    for it in items:
        vs = E.variants(it["G"], it["id"], n=3, used_names=set(s2_data.re.findall(r"\bs\d{2}\b", it["problem"])))
        assert vs, it["id"]
        for v in vs:
            assert v != it["G"]
            r = V.verify(it, v)
            assert r["accept"], (it["id"], r, v)
            n += 1
    assert n >= 80


def test_aux_introduces_a_fresh_relation(items):
    it = next(i for i in items if any(len(b) >= 2 for _h, b in E.parse(i["G"])[0] if not _h.startswith("answer")))
    rules, other = E.parse(it["G"])
    out = E.aux(rules, random.Random(0), set(E.REL.findall(it["G"])) and {f"s{m}" for m in E.REL.findall(it["G"])})
    assert len(out) == len(rules) + 1
    assert V.verify(it, E.render(out, other))["accept"]


def test_variants_are_seeded():
    G = "s10(X,Y) :- p1(X,Z), p2(Z,Y).\nanswer(Y) :- s10(e1,Y), q1(Y).\n#show answer/1.\n"
    assert E.variants(G, "a", 3) == E.variants(G, "a", 3)
    assert E.parse(G)[1] == ["#show answer/1."]


def test_stage_a_variants_stay_in_the_s1a_vocabulary():
    """CT S1A's closed vocabulary (s1a_train.TOK): variables W X Y Z X1..X6, relation names s10..s98"""
    import re
    tok = re.compile(r":-|<=|!=|⇒|[A-Za-z_][A-Za-z0-9_]*|\d+|\n|\S")
    G = "s10(X,Y) :- p1(X,Z), p2(Z,Y).\ns11(X,Y) :- s10(X,Y), not q1(Y).\nanswer(Y) :- s11(e1,Y), q1(Y).\n#show answer/1.\n"
    for v in E.variants(G, "s1a", 6, var_pool=E.S1A_VARS):
        for t in tok.findall(v):
            if re.fullmatch(r"[A-Z]\w*", t):
                assert t in E.S1A_VARS, (t, v)
