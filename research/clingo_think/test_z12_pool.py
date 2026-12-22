"""CPU tests for PREREG_CT_Z12_L1 §3-§4 (pool rules); clingo needed for the equivalence tests."""
import re

import pytest

import z12_pool as P


def test_family4_matches_prereg_table():
    txt = open("PREREG_CT_Z12_L1_DRAFT.md", encoding="utf-8").read() if __import__("os").path.exists("PREREG_CT_Z12_L1_DRAFT.md") \
        else open("PREREG_CT_Z12_L1.md", encoding="utf-8").read()
    for slot, s in P.FAMILY4.items():
        assert s in txt, slot


def test_lexicon_holds_known_family3_and_4_words_only():
    held, _big = P.lexicon()
    for w in ("arrow", "around", "turning", "opposite", "direction", "trip", "lands"):
        assert w in held, w
    for w in ("link", "linked", "step", "each", "something", "connects"):
        assert w not in held, w


def test_placeholders():
    assert P.placeholders_ok("inv", "An {R} link runs from the end of an {A} link back to its start.")
    assert not P.placeholders_ok("inv", "An {R} link runs from the end of a link back to its start.")
    assert not P.placeholders_ok("inv", "{R}(X,Y) holds when {A}(Y,X).")
    assert not P.placeholders_ok("join", "An {A} link followed by another {A} link gives an {R} link.")
    assert P.placeholders_ok("question", "Question: an {T} link from {A} reaches which {C} thing?")
    assert not P.placeholders_ok("question", "an {T} link from {A} reaches which {C} thing?")


clingo = pytest.importorskip("clingo")


@pytest.mark.parametrize("slot", P.SLOTS)
def test_gold_is_equivalent_to_itself(slot):
    gold, _h, _a = P.gold_clauses(slot)
    assert P.equivalent(slot, gold)[0]


def test_inverse_written_as_plain_is_rejected():
    assert not P.equivalent("inv", ["s50(X,Y) :- p1(X,Y)."])[0]
    assert P.equivalent("inv", ["s50(A,B) :- p1(B,A)."])[0]


def test_join_order_matters():
    assert not P.equivalent("join", ["s50(X,Y) :- p2(X,Z), p1(Z,Y)."])[0]


def test_target_needs_recursion_and_given_relations_stay_given():
    assert not P.equivalent("target", ["s60(X,Y) :- s51(X,Y)."])[0]
    assert not P.equivalent("target", ["s60(X,Y) :- s51(X,Y).", "s60(X,Y) :- s60(X,Z), s52(Z,Y).", "s51(X,Y) :- p1(X,Y)."])[0]


def test_question():
    assert P.equivalent("question", ["answer(Y) :- s60(e1,Y), q1(Y)."])[0]
    assert not P.equivalent("question", ["answer(Y) :- s60(e1,Y)."])[0]


def test_extract_code():
    assert P.extract_code("```clingo\ns50(X,Y) :- p1(Y,X).\n```") == ["s50(X,Y) :- p1(Y,X)."]


def test_prompts_do_not_leak_held_out_families():
    held, _ = P.lexicon()
    for slot in P.SLOTS:
        g = P.gen_prompt(slot).lower()
        assert not (set(re.findall(r"[a-z]+", g)) & held), slot
