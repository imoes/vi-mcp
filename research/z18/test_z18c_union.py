"""Tests for z18c_union.py (ADD2, exploratory) on a synthetic item only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18c_union as U   # noqa: E402

ITEM = {"id": "u1", "sentences": ["Dogs are mammals.", "Mammals breathe.", "Rex is a dog."], "statement": "Rex breathes."}
GOLD = ["∀x (dog(x) → mammal(x))", "∀x (mammal(x) → breathe(x))", "dog(rex)", "breathe(rex)"]
READER = ["∀x (doge(x) → mammal(x))", "∀x (mammel(x) → breathe(x))", "dog(rex)", "breathe(rex)"]


def run(reader):
    sents = ITEM["sentences"] + [ITEM["statement"]]
    fol = {s: {"key": s, "raw": r, "end": "eos"} for s, r in zip(sents, reader)}
    return U.recover_counts([ITEM], {"u1": "True"}, fol, {"u1": GOLD}, "proverh")


def test_surfaces_of_the_fixture():
    import z18c_breaks as B
    rows = [{"raw": r, "end": "eos"} for r in READER]
    info = B.classify_item(ITEM, rows, GOLD, "proverh")
    assert [r["surface"] for r in info["lines"]] == ["univ-plural", "univ-unmarked", "fact", "fact"]
    assert [r["fail"] for r in info["lines"]] == ["naming", "naming", "clean", "clean"]
    assert U.union_set(info, ("univ-plural", "univ-unmarked")) == {0, 1}
    assert U.union_set(info, ("fact",)) == set()


def test_union_recovers_what_no_single_class_recovers():
    c = run(READER)
    assert c["W"] == 1
    assert c["single:univ-plural"] == 0 and c["single:univ-unmarked"] == 0 and c["single:fact"] == 0
    assert c["E1:univ-plural+univ-unmarked"] == 1 and c["E2:all-universal"] == 1


def test_a_correct_item_is_not_counted():
    c = run(GOLD)
    assert c["W"] == 0 and c["E1:univ-plural+univ-unmarked"] == 0


def test_singular_lines_enter_e2_only():
    item_reader = ["∀x (dog(x) → mammal(x))", "∀x (mammel(x) → breathe(x))", "dog(rex)", "breathe(rex)"]
    global ITEM
    saved = ITEM
    ITEM = {**saved, "sentences": ["Dogs are mammals.", "Every mammal is a breather.", "Rex is a dog."]}
    try:
        c = run(item_reader)
    finally:
        ITEM = saved
    assert c["W"] == 1 and c["E1:univ-plural+univ-unmarked"] == 0 and c["E2:all-universal"] == 1
