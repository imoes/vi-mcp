"""Tests for z18fb_labels.py: per-label recall, predicted-label counts and the test against the constant answer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18fb_labels as L       # noqa: E402

GOLD = {0: "True", 1: "False", 2: "Uncertain", 3: "Uncertain", 4: "True"}


def test_constant_arm_is_right_exactly_on_uncertain_items():
    c = L.constant_arm(sorted(GOLD), GOLD)
    assert [x["correct"] for x in c] == [False, False, True, True, False]
    t = L.label_table(c, GOLD)
    assert t["correct"] == 2 and t["recall"]["Uncertain"] == {"right": 2, "of": 2, "recall": 1.0}
    assert t["recall"]["True"]["right"] == 0 and t["predicted"] == {"Uncertain": 5}


def test_label_table_counts_recall_and_no_answer():
    per = [{"id": 0, "pred": "True", "correct": True}, {"id": 1, "pred": None, "correct": False},
           {"id": 2, "pred": "Uncertain", "correct": True}, {"id": 3, "pred": "True", "correct": False},
           {"id": 4, "pred": "True", "correct": True}]
    t = L.label_table(per, GOLD)
    assert t["recall"]["True"] == {"right": 2, "of": 2, "recall": 1.0}
    assert t["recall"]["False"] == {"right": 0, "of": 1, "recall": 0.0}
    assert t["recall"]["Uncertain"]["right"] == 1
    assert t["predicted"] == {"True": 3, "Uncertain": 1, "none": 1}


def test_no_predicted_counts_without_pred_and_mcnemar_against_constant():
    per = [{"id": i, "correct": GOLD[i] != "Uncertain"} for i in sorted(GOLD)]      # right exactly where the constant is wrong
    a = L.arm_block(per, GOLD, L.constant_arm(sorted(GOLD), GOLD))
    assert "predicted" not in a
    assert a["vs_constant"]["a_only"] == 3 and a["vs_constant"]["b_only"] == 2


def test_integer_and_string_ids_behave_alike():
    gs = {str(k): v for k, v in GOLD.items()}
    for g in (GOLD, gs):
        c = L.constant_arm(sorted(g, key=str), g)
        assert L.label_table(c, g)["correct"] == 2
