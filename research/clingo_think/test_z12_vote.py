"""CPU tests for PREREG_CT_Z12_L2: selection rules, seed derivation, gold-free voting, the S2 flag on real reports."""
import inspect

import z12_vote as V


def test_vote_majority():
    assert V.select_vote(["e1", "e2", "e2"]) == (1, "e2")


def test_vote_tie_goes_to_earliest_answer():
    assert V.select_vote(["e3", None, "e5"]) == (0, "e3")
    assert V.select_vote([None, "e5", "e3"]) == (1, "e5")


def test_vote_none_keeps_first_try():
    assert V.select_vote([None, None, None]) == (0, None)


def test_vote_all_agree_takes_first():
    assert V.select_vote(["e4", "e4", "e4"]) == (0, "e4")


def test_vote_final_is_earliest_with_winner():
    assert V.select_vote([None, "e2", "e2"]) == (1, "e2")
    assert V.select_vote(["e1", "e2", "e1"]) == (0, "e1")


def test_single_answer():
    assert V.single_answer(("ok", ["e2"])) == "e2"
    assert V.single_answer(("ok", ["e2", "e3"])) is None
    assert V.single_answer(("ok", [])) is None
    assert V.single_answer(("multi", [])) is None
    assert V.single_answer(("error", "syntax error")) is None


def test_retry():
    assert V.select_retry([True, False, False]) == 1
    assert V.select_retry([True, True, True]) == 2
    assert V.select_retry([False, True, True]) == 0


def test_seed_is_stable_and_distinct():
    a = V.seed_for("GR_s0", "testD7", 1, 0)
    assert a == V.seed_for("GR_s0", "testD7", 1, 0)
    assert len({a, V.seed_for("GR_s0", "testD7", 2, 0), V.seed_for("GR_s1", "testD7", 1, 0), V.seed_for("GR_s0", "testD5", 1, 0),
                V.seed_for("GR_s0", "testD7", 1, 16)}) == 5
    assert 0 <= a < 2 ** 32


def test_selection_is_gold_free():
    for fn in (V.select_vote, V.select_retry, V.single_answer):
        src = inspect.getsource(fn)
        assert "answer\"]" not in src and "gold" not in src.lower().replace("gold-free", "") and "\"G\"" not in src


def test_sampling_settings_match_prereg():
    assert (V.TEMPERATURE, V.TOP_P, V.TOP_K) == (0.7, 0.8, 20)


def test_flag_on_real_report_shapes():
    import s2
    assert not s2.flagged("answer/1 holds for e5.")
    assert s2.flagged("answer/1 holds for e5; these relations derive nothing on the facts: s20.")
    assert s2.flagged("no answer/1 atom is derived.")
    assert s2.flagged("budget")
