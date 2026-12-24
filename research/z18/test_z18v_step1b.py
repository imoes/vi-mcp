"""Tests for z18v_step1b.py (synthetic nodes)."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F            # noqa: E402
import z18v_step1b as T        # noqa: E402


def n(text):
    return F.canonical(F.parse(text))


def test_pair_counts_and_summary():
    w = [n("p(a)"), n("¬p(a)"), n("r(b)")]
    g = [n("big(a)"), n("¬red(a)"), n("r(b)")]
    assert T.pair_counts([0, 1, 2], w, g) == (1, 1)
    s = T.summarize([([0, 1], w, g), ([0, 2], w, [None, None, None])])
    assert s["all"]["evaluated"] == 1 and s["all"]["gold_missing"] == 1
    assert s["all"]["spurious_link"] == 1 and s["all"]["pair_share"] == 1.0
    assert s["by_size"]["2"]["sets"] == 2


def test_gold_shared_is_not_spurious():
    w = [n("p(a)"), n("¬p(a)")]
    g = [n("p(a)"), n("¬p(a)")]
    s = T.summarize([([0, 1], w, g)])
    assert s["all"]["spurious_link"] == 0 and s["all"]["pair_share"] == 0.0


def test_random_sets_fixed_seed_and_shortfall():
    a, short_a = T.random_sets([2, 3, 9], [("x", 4), ("y", 5)], random.Random(1))
    b, short_b = T.random_sets([2, 3, 9], [("x", 4), ("y", 5)], random.Random(1))
    assert a == b and short_a == 1 and len(a) == 2
    assert all(len(idx) == k for (_, idx), k in zip(a, [2, 3]))


def test_item_nodes_plural_merge_and_unparsed():
    nodes = T.item_nodes(["dogs(a)", "¬dog(a)"], "q(a)")
    assert nodes[0] == nodes[1][1]
    assert T.item_nodes(["p(a"], "q(a)") is None
