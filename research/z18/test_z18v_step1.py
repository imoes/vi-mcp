"""Tests for z18v_step1.py (synthetic items; the core tests use the frozen solver with clingo)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F            # noqa: E402
import z18v_step1 as T         # noqa: E402


def it(i, correct, failure=None):
    return {"id": i, "correct": correct, "failure": failure}


def test_fallback_routes_only_inconsistent():
    w = [it(1, False, "inconsistent"), it(2, True), it(3, False, "unparsed"), it(4, False, "inconsistent")]
    base = [it(1, True), it(2, False), it(3, True), it(4, False)]
    fb, routed = T.fallback(w, base)
    assert routed == 2
    assert [x["correct"] for x in fb] == [True, True, False, False]   # unparsed stays wrong


def test_oracle_and_block():
    w = [it(1, False, "inconsistent"), it(2, True), it(3, False)]
    base = [it(1, True), it(2, False), it(3, False)]
    blk = T.arm_block(w, base)
    assert blk["correct"] == 1 and blk["routed_to_baseline"] == 1 and blk["routed_baseline_correct"] == 1
    assert blk["fallback_correct"] == 2 and blk["oracle_upper_correct"] == 2
    assert blk["fallback_vs_baseline"]["a_only"] == 1 and blk["fallback_vs_baseline"]["b_only"] == 0


def core(premises, conclusion="q(a)", gold=None):
    gold = gold if gold is not None else [None] * len(premises)
    return T.core_item(premises, conclusion, gold)


def test_complementary_facts_core_is_minimal():
    r = core(["p(a)", "r(b)", "¬p(a)", "s(a)"])
    assert r["outcome"] == "core" and r["core"] == [0, 2] and r["class"] == "S2_complementary_facts"


def test_fact_and_rule():
    r = core(["∀x (p(x) → r(x))", "p(a)", "¬r(a)", "s(b)"])
    assert r["core"] == [0, 1, 2] and r["class"] == "S3_fact_and_rule"


def test_single_line_and_consistent():
    assert core(["p(a) ∧ ¬p(a)", "r(a)"])["class"] == "S1_single_line"
    assert core(["p(a)", "r(a)"])["outcome"] == "recheck_consistent"


def test_tags_gold_dependent():
    w = ["p(a)", "¬p(a)"]
    gold = [F.canonical(F.parse("big(a)")), F.canonical(F.parse("¬red(a)"))]
    r = core(w, gold=gold)
    assert "spurious_link" in r["tags"] and "negations_differ" not in r["tags"]
    r2 = core(w, gold=[F.canonical(F.parse("p(a)")), None])
    assert r2["tags"] == ["gold_missing"]


def test_arity_clash_tag():
    r = core(["p(a)", "p(a, b) → ¬p(a)", "p(a, b)"])
    assert r["outcome"] == "core" and "arity_clash" in r["tags"]


def test_unparsed_line_is_extraction_failed():
    r = core(["p(a", "¬p(a)"])
    assert r["outcome"] == "extraction_failed" and r["reason_class"] == "unparsed"
