"""Unit tests of the reader chain that need no data and no model (pytest). R0 on the stored outputs is r0_check.py."""
import hashlib
from collections import Counter
from pathlib import Path

import pytest

import reader_chain as RC

HERE = Path(__file__).resolve().parent


def test_splitter_copy_is_its_pin():
    assert hashlib.sha256((HERE / "split_s4.py").read_bytes()).hexdigest() == RC.CHAIN["splitter"]["sha256"]


def test_clause_split_is_off_until_gate_g1():
    assert RC.CHAIN["clause_split"] is False
    assert RC.pieces("s1 is closed, and s2 is closed.") == ["s1 is closed, and s2 is closed."]


def test_sentences_list_and_numbered():
    assert RC.sentences([" a. ", "", "b."]) == ["a.", "b."]
    assert RC.sentences("[1] a.\n[2] b.\n") == ["a.", "b."]


@pytest.mark.parametrize("text", ["A free text. It has two sentences.", "[1] a.\n[3] c.", "[2] b.", ""])
def test_free_text_and_bad_numbering_are_refused(text):
    with pytest.raises(RC.FreeTextRefused):
        RC.sentences(text)


def test_reply_parsing():
    reply = "Facts:\n[1] author(s1, x); closed(s1)\n[2] unknown\n\nStatements: s1"
    assert RC.reply_lines(reply) == {1: Counter({"author(s1,x)": 1, "closed(s1)": 1}), 2: Counter()}
    assert RC.reply_facts(reply) == Counter({"author(s1,x)": 1, "closed(s1)": 1})
    assert RC.sentence_facts(["Facts:\n[1] closed(s1)\n\nStatements: s1", "Facts:\n[1] closed(s1)\n\nStatements: s1"]) == \
        Counter({"closed(s1)": 2})


def test_atoms_after_statements_are_not_facts():
    assert RC.reply_facts("Facts:\n[1] unknown\n\nStatements: closed(s1)") == Counter()


def test_tuples_dedupe_in_first_order():
    assert RC._tuples(Counter({"closed(s2)": 2, "author(s1,x)": 1})) == [("closed", "s2"), ("author", "s1", "x")]


def test_void_reading_is_a_named_failure_without_a_solver_call():
    v = RC.derive_facts(Counter(), program=None, void="budget")
    assert (v.verdict, v.failure) == (None, "void")


def test_the_two_splitter_copies_are_identical():
    other = HERE.parents[0] / "philosophy" / "qread3s4" / "split_s4.py"
    assert other.read_bytes() == (HERE / "split_s4.py").read_bytes()


def test_one_sided_mcnemar():
    import g1_score as G
    assert G.one_sided(0, 0) == 1.0
    assert G.one_sided(48, 10) == pytest.approx(2.2583095815598142e-07)
    assert G.one_sided(5, 5) > 0.5
