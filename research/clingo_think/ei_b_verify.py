"""PREREG_CT_EI_B: the one verifier of stage B, shared by the loop (run_ei_b.py), the scorer (ei_b_score.py) and the hand check.
verify_informative (ei_verifier.py, unchanged) with N_INF = 200 informative dense fact sets, drawn with the tag "ct-ei:v2" within
INF_TRIES = 1,200 draws. These are audit2's sizes (ei_verifier.AUDIT2_SETS, AUDIT2_TRIES); audit2 draws its sets with its own tag
"ct-ei:audit2" and its sensitivity sets with "ct-ei:sens", so the loop's sets and audit2's are separate draws.
Chosen after pre-check V3 (n = 40 let 13 of 772 rule_extra mutants through; their first differing informative set had index 44-152),
validated on a fresh mutant draw (ei_b_mutants.py, tag "ct-ei:mutant-B2"); PREREG_CT_EI_B §8a.
A question that does not reach N_INF informative sets within INF_TRIES draws is UNINFORMATIVE. Rule (§4): it is removed before any
training or scoring, from every arm, and counted (training sample in run_ei_b.py, blind set in ei_b_score.py)."""
import ei_verifier as V

N_INF, INF_TRIES, INF_TAG = 200, 1200, "ct-ei:v2"
_SETS = {}


def inf_sets(item):
    if item["id"] not in _SETS:
        _SETS[item["id"]] = V.informative_sets(item, N_INF, INF_TAG, INF_TRIES)
    return _SETS[item["id"]]


def informative(item):
    return len(inf_sets(item)) >= N_INF


def verify(item, text, runner=None):
    return V.verify_informative(item, text, n=N_INF, tag=INF_TAG, runner=runner, sets_cache=inf_sets(item))
