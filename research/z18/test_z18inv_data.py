"""Tests for z18inv_data.py (PREREG_Z18INV.md). Unit tests need only z18_fol; the identity test needs the Z18 source data."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D       # noqa: E402
import z18inv_data as I    # noqa: E402

SRC = Path.home() / "Dev/data/z18/src"
REPORT = Path.home() / "Dev/data/z18/step3/data_report.json"


def test_inventory_names_are_canonical_with_arity():
    p, c, fail = I.inventory(["∀x (Cat(x) → LikesFish(x, tom))", "Cat(Tom)"])
    assert fail == 0
    assert p == {("cat", 1), ("likes_fish", 2)}
    assert c == {"tom"}


def test_inventory_counts_failures_and_keeps_the_rest():
    p, c, fail = I.inventory(["Cat(tom)", "(((", ""])
    assert fail == 2 and p == {("cat", 1)} and c == {"tom"}


def test_inv_text_sorted_and_empty_constants():
    assert I.inv_text({("b", 2), ("a", 1)}, set()) == "Predicates: a/1, b/2\nConstants: (none)"
    assert I.inv_text({("a", 1)}, {"z", "m"}) == "Predicates: a/1\nConstants: m, z"


def test_prompt_shape():
    p = I.INV_PROMPT.format("Predicates: a/1\nConstants: (none)", "S.")
    assert p.startswith("Use only these predicates and constants.\nPredicates:")
    assert p.endswith("Write this sentence as one first-order logic formula.\nSentence: S.")


def test_covered():
    preds, consts = frozenset({("cat", 1)}), frozenset({"tom"})
    assert I.covered("cat(tom)", preds, consts)
    assert not I.covered("dog(tom)", preds, consts)
    assert not I.covered("cat(ann)", preds, consts)
    assert not I.covered("cat(tom, ann)", preds, consts)       # wrong arity


def test_derangement_no_fixed_point_and_deterministic():
    keys = [f"k{i}" for i in range(50)]
    d1, d2 = I.derangement(keys, 1818), I.derangement(keys, 1818)
    assert d1 == d2
    assert all(v != k for k, v in d1.items())
    assert sorted(d1.values()) == sorted(keys)                  # a permutation


def test_derangement_skips_identical_inventory():
    inv = {"a": 1, "b": 1, "c": 2, "d": 3}
    d = I.derangement(list(inv), 7, inv.get)
    assert all(v is not None and inv[v] != inv[k] for k, v in d.items())


def test_derangement_all_identical_gives_none():
    d = I.derangement(["a", "b"], 1, lambda k: 0)
    assert d == {"a": None, "b": None}


def test_derangement_single_key():
    assert I.derangement(["a"], 1) == {}


@pytest.mark.skipif(not (SRC.exists() and REPORT.exists()), reason="Z18 source data not on this host")
def test_rebuilt_z18_rows_are_identical_and_b_rows_differ_only_by_inventory():
    pairs, problems, _ = I.train_pairs(str(SRC))
    b, k, z, st = I.build_train_rows(pairs, problems)
    data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in z)
    from hashlib import sha256
    assert sha256(data.encode("utf-8")).hexdigest() == json.loads(REPORT.read_text())["pairs"]["r_train.jsonl_sha256"]
    for rb, rk, rz in zip(b[:200], k[:200], z[:200]):
        assert rb["messages"][1] == rk["messages"][1] == rz["messages"][1]
        sentence = rz["messages"][0]["content"].split("Sentence: ", 1)[1]
        assert rb["messages"][0]["content"].endswith("Sentence: " + sentence)
    assert st["b_coverage"] >= I.COVERAGE_FLOOR
    assert st["k_identical_inventory"] == {"proofwriter": 0, "folio": 0}
    assert D.R_PROMPT.split("\n")[0] in I.INV_PROMPT
