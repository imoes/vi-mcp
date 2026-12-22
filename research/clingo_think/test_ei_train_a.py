"""Tests for ei_train_a.py and the pure helpers of run_ei_a_3060.py (PREREG_CT_EI stage A). Needs torch and the CT S1A kit's gpt.py
(skipped without them). Run: python -m pytest -q test_ei_train_a.py"""
import random
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
KIT = Path.home() / "Dev/data/ct/watch/kits/ct-s1a"
if not (KIT / "gpt.py").exists():
    pytest.skip("no CT S1A kit on this host", allow_module_level=True)
sys.path.insert(0, str(KIT))

import ei_train_a as T  # noqa: E402
import run_ei_a_3060 as R  # noqa: E402

VOCAB = ["<pad>", "<bos>", "<eos>", "<unk>", "<sep>", "\n", "(", ")", ",", ".", ":-", "X", "Y", "a", "b", "p1", "s10"]


def test_encode_rows_refuses_unknown_tokens():
    flat, meta, mt = T.encode_rows(VOCAB, [("p1(X,Y)", "s10(X,Y) :- p1(X,Y).")])
    assert meta == [(0, 1 + 6 + 1, 1 + 6 + 1 + 14 + 1)]  # <bos> p1 ( X , Y ) <sep> | s10 ( X , Y ) :- p1 ( X , Y ) . (14) <eos>
    assert mt == 15
    with pytest.raises(ValueError):
        T.encode_rows(VOCAB, [("p1(X,Y)", "s10(X,Z) :- p1(X,Z).")])  # Z is not in this vocabulary


def test_plan_steps_replays_the_training_order():
    meta = [(0, 3, 3 + n) for n in range(1, 200)]
    steps, total = T.plan_steps(meta, "tag", 5000, bs=8)
    o = T.Order(meta, 8, random.Random("tag"))
    tot = sum(T.batch_tokens(meta, o.next()) for _ in range(steps))
    assert tot == total >= 5000
    o2 = T.Order(meta, 8, random.Random("tag"))
    assert sum(T.batch_tokens(meta, o2.next()) for _ in range(steps - 1)) < 5000


def test_keep_caps_and_prefers_shortest_over_rounds():
    r1 = {"q1": ["s10(X,Y) :- p1(X,Y), p1(Y,X).", "s10(X,Y) :- p1(X,Y)."], "q2": []}
    r2 = {"q1": ["s10(X,Y):-p1(X,Y)."], "q3": ["a."]}
    k = R.keep(r1, r2)
    assert set(k) == {"q1", "q3"}
    assert len(k["q1"]) == R.KEEP
    assert k["q1"][0] in ("s10(X,Y) :- p1(X,Y).", "s10(X,Y):-p1(X,Y).")
    assert "s10(X,Y) :- p1(X,Y), p1(Y,X)." not in k["q1"]


def test_variant_rows_only_for_no_hit_questions():
    G = "s10(X,Y) :- p1(X,Z), p2(Z,Y).\nanswer(Y) :- s10(e1,Y), q1(Y).\n#show answer/1.\n"
    items = [{"id": "q1", "problem": "Rules: s10 ...", "G": G}, {"id": "q2", "problem": "Rules: s10 ...", "G": G}]
    rows = R.variant_rows(items, {"q2"}, "t")
    assert rows and all(p == "Rules: s10 ..." for p, _ in rows) and len(rows) <= R.N_VARIANTS


def test_seed_int_stays_in_range():
    assert all(0 <= R.seed_int(f"x{i}") < 1_000_003 for i in range(200))
