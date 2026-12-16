"""Unit tests of the Z19 Phase 0 weights (AMEND_Z19_3 rev. 2, C8): the exact logging support, the bias of the product-form
pseudoinverse under the shared hold-back coin, the general pseudoinverse and its identifiability check.

The setup is the coordinator's enumeration (pi_bias.py sha e0c782fe…, pi_general.py sha 6b4aa2b5…): q 0.2, eps 0.1, three top
places, a fourth at 1 - eps, five rest candidates; linear reward b + sum of d over the shown set. Expectations are exact sums over
the support, no sampling.  Run: python -m pytest -q scripts/test_z19_phase0.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z19_phase0 as z  # noqa: E402

Q, EPS, R = 0.2, 0.1, 5
D = [0.03, -0.02, 0.05, 0.01, 0.02, -0.04, 0.0, 0.06, -0.01]
B = 0.8
H = [f"h{i}" for i in range(4 + R)]


def offer():
    o = {H[i]: 1.0 for i in range(3)}
    o[H[3]] = round(1 - EPS, 6)
    for j in range(R):
        o[H[4 + j]] = round(EPS / R, 6)
    return o


def action_with(shown):
    a = {"offer": offer(), "q": Q, "shown": [H[i] for i in shown]}
    a["pairs"] = z.pairs_of(a)
    return a


def value(S):
    return B + sum(D[H.index(h)] for h in S)


def expectation(S_pi, weight):
    base = action_with([])
    total = 0.0
    for p, S in base["support"]:
        a = action_with([H.index(h) for h in S])
        total += p * weight(a, S_pi) * value(S)
    return total


def general(a, S_pi):
    return z.pi_weight(a, S_pi)[0]


def test_support_reproduces_the_logged_marginals():
    a = action_with([0, 1, 2, 3])
    assert a["case"] == "full"
    assert not a["marginal_mismatch"]
    assert a["x_in_support"]
    assert abs(sum(p for p, _ in a["support"]) - 1.0) < 1e-12


def test_product_form_is_biased_on_show_none():
    est = expectation(set(), z.w_product)
    assert abs(est - 0.651) < 5e-4, est  # true value 0.800, bias -0.149


@pytest.mark.parametrize("S_pi,true", [(set(), 0.800), ({H[0], H[1], H[2], H[3]}, 0.870), ({H[0], H[1], H[2], H[7]}, 0.920)])
def test_general_pi_is_exact_on_identifiable_policies(S_pi, true):
    assert abs(value(S_pi) - true) < 1e-12
    assert abs(expectation(S_pi, general) - true) < 1e-9
    assert z.pi_weight(action_with([]), S_pi)[1]


def test_dropping_a_top_hint_is_not_identifiable():
    S_pi = {H[1], H[2], H[3], H[4]}  # drop top1, add rest0
    assert not z.pi_weight(action_with([]), S_pi)[1]


def test_not_full_budget_adds_the_rest_pick():
    a = {"offer": {"t0": 1.0, "t1": 1.0, "r0": 0.05, "r1": 0.05}, "q": Q, "shown": ["t0", "t1"]}
    a["pairs"] = z.pairs_of(a)
    assert a["case"] == "not_full" and not a["marginal_mismatch"]
    assert frozenset({"t0", "t1", "r0"}) in {S for _, S in a["support"]}


def test_no_places_is_conditional_and_flagged():
    a = {"offer": {"r0": 0.05, "r1": 0.05}, "q": Q, "shown": ["r1"]}
    a["pairs"] = z.pairs_of(a)
    assert a["case"] == "no_places_conditional" and a["marginal_mismatch"]
    assert abs(next(p["ps"] for p in a["pairs"] if p["h"] == "r1") - (1 - Q) / 2) < 1e-12
