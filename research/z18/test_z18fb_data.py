"""Tests for z18fb_data.py (PREREG_Z18FB.md §2, §3). Synthetic records only; no test set text is read."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18fb_data as FB    # noqa: E402
import z18inv_data as ID   # noqa: E402
import z18v_data as VD     # noqa: E402


def rec(i, pred, good=True):
    """A ProverQA-shaped record: two context sentences, a question, gold FOL per sentence."""
    return {"id": f"m{i}", "context": f"Ann is {pred}. If someone is {pred}, then they are glad.",
            "question": "Based on the above information, is the following statement true, false, or unknown? Ann is glad.",
            "options": ["A) True", "B) False", "C) Unknown"], "answer": "A",
            "nl2fol": {f"Ann is {pred}.": f"{pred.capitalize()}(ann)",
                       f"If someone is {pred}, then they are glad.": f"∀x ({pred.capitalize()}(x) → Glad(x))" if good else "((("},
            "conclusion_fol": "Glad(ann)"}


def test_fols_of_takes_proverqa_fields_and_refuses_folio():
    r = rec(0, "red")
    assert FB.fols_of("medium", r) == ["Red(ann)", "∀x (Red(x) → Glad(x))", "Glad(ann)"]
    with pytest.raises(ValueError):
        FB.fols_of("folio", r)


def test_items_order_fields_and_prompt():
    recs = [rec(0, "red"), rec(1, "blue"), rec(2, "green")]
    items = FB.items_from_records("medium", recs)
    assert [it["id"] for it in items] == ["m0", "m1", "m2"]
    assert set(items[0]) == {"id", "sentences", "statement", "testable", "partner", "v_prompt"}
    assert items[0]["sentences"] == ["Ann is red.", "If someone is red, then they are glad."]
    assert items[0]["statement"] == "Ann is glad."
    assert items[0]["v_prompt"] == VD.v_prompt(items[0]["sentences"] + ["Ann is glad."])


def test_untestable_item_has_no_partner_and_is_never_a_partner():
    recs = [rec(0, "red"), rec(1, "blue", good=False), rec(2, "green"), rec(3, "tall")]
    items = {it["id"]: it for it in FB.items_from_records("medium", recs)}
    assert items["m1"]["testable"] is False and items["m1"]["partner"] is None
    partners = {it["partner"] for it in items.values() if it["testable"]}
    assert "m1" not in partners


def test_partner_is_the_frozen_derangement_never_self_never_same_inventory():
    recs = [rec(i, p) for i, p in enumerate(["red", "blue", "green", "tall", "red"])]   # m0 and m4 share an inventory
    items = FB.items_from_records("medium", recs)
    by = {it["id"]: it for it in items}
    for it in items:
        assert it["partner"] != it["id"]
        assert it["partner"] is not None
    assert by["m0"]["partner"] != "m4" and by["m4"]["partner"] != "m0"
    inv = {it["id"]: ID.inventory(FB.fols_of("medium", r))[:2] for it, r in zip(items, recs)}
    expected = ID.derangement([it["id"] for it in items], ID.SHUFFLE_SEED, lambda k: inv[k])
    assert {it["id"]: it["partner"] for it in items} == expected


def test_train_sentences_reader_and_v_rows():
    b = {"messages": [{"role": "user", "content": ID.INV_PROMPT.format("Predicates: a/1\nConstants: x", "Ann is red.")},
                      {"role": "assistant", "content": "Red(ann)"}]}
    v = {"messages": [{"role": "user", "content": VD.v_prompt(["Ann is red.", "Bob is blue."])},
                      {"role": "assistant", "content": "Predicates: red/1 | Constants: ann"}]}
    assert FB.train_sentences(b) == ["Ann is red."]
    assert FB.train_sentences(v) == ["Ann is red.", "Bob is blue."]
    with pytest.raises(ValueError):
        FB.train_sentences({"messages": [{"role": "user", "content": "nothing"}]})


def test_overlap_counts_exact_and_near():
    items = FB.items_from_records("medium", [rec(0, "red"), rec(1, "blue")])
    rows = [{"messages": [{"role": "user", "content": "Write this.\nSentence: ann is RED"}]},          # exact after norm
            {"messages": [{"role": "user", "content": "Write this.\nSentence: Ann is glad!"}]},        # near only (punctuation)
            {"messages": [{"role": "user", "content": "Write this.\nSentence: Something else."}]}]
    o = FB.overlap(items, rows)
    assert o["test_lines"] == 6
    assert o["exact_line_hits"] == 1
    assert o["near_line_hits"] == 1 + 2          # 'Ann is red.' and 'Ann is glad.' in both items
    assert o["items_with_exact_hit"] == 1
    assert o["train_rows"] == 3


def test_loose_key():
    assert FB.loose("Ann, is  RED!") == FB.loose("ann is red.") == "annisred"
