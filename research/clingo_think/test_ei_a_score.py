"""Tests for ei_a_score.py's decision logic (PREREG_CT_EI §12): the exact sign test and the three falsifiers, on made-up classes.
Run: python -m pytest -q test_ei_a_score.py"""
import ei_a_score as S


def seeds(n_seeds, n_items, new_only, old_only, wrong_new=0):
    out = {}
    for s in range(n_seeds):
        pairs = [("correct", "other")] * new_only + [("other", "correct")] * old_only
        pairs += [("wrong", "other")] * wrong_new
        pairs += [("correct", "correct")] * (n_items - len(pairs))
        out[s] = pairs
    return out


def test_sign_test_values():
    assert S.binom_two_sided(0, 0) == 1.0
    assert abs(S.binom_two_sided(5, 5) - 0.0625) < 1e-12
    assert abs(S.binom_two_sided(9, 10) - 22 / 1024) < 1e-12
    assert abs(S.binom_two_sided(1, 10) - 22 / 1024) < 1e-12


def test_clear_gain_holds():
    r = S.compare(seeds(10, 1000, 30, 5), S.X_POINTS, S.Y_POINTS, S.ALPHA_H1)
    assert r["pooled"]["difference_points"] == 2.5 and r["pooled"]["seeds_ahead"] == 10
    assert r["holds"]


def test_small_gain_below_x_is_refuted():
    r = S.compare(seeds(10, 1000, 15, 5), S.X_POINTS, S.Y_POINTS, S.ALPHA_H1)  # 1.0 point, significant
    assert r["pooled"]["p"] < 0.025 and r["falsifiers"]["1_difference_or_significance"] and not r["holds"]


def test_gain_only_in_few_seeds_is_refuted():
    per = seeds(10, 1000, 0, 0)
    for s in range(3):  # three weak seeds gain a lot, seven tie
        per[s] = [("correct", "other")] * 300 + [("correct", "correct")] * 700
    r = S.compare(per, S.X_POINTS, S.Y_POINTS, S.ALPHA_H1)
    assert r["pooled"]["difference_points"] == 9.0 and r["pooled"]["seeds_ahead"] == 3
    assert r["falsifiers"]["2_seeds_ahead"] and not r["holds"]


def test_more_wrong_answers_refutes():
    r = S.compare(seeds(10, 1000, 30, 5, wrong_new=25), S.X_POINTS, S.Y_POINTS, S.ALPHA_H1)
    assert r["falsifiers"]["3_wrong_answers"] and not r["holds"]
