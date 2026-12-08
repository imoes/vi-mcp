"""scripts/stagec_identity.py: the decision rule of docs/CHECK_Z13_STAGEC.md, on made-up finals (no model)."""
import importlib.util
from pathlib import Path

import pytest

_s = importlib.util.spec_from_file_location("stagec_identity", Path(__file__).resolve().parents[1] / "scripts" / "stagec_identity.py")
sc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sc)


def _pass(changed=(), n=100, value="goal(x).", err=None):
    return {str(i): {"id": str(i), "final": value if i in changed else "goal(a).", "error": err if i in changed else None} for i in range(n)}


@pytest.mark.parametrize("b, a2, same", [
    ((), (), True),                                        # no difference at all
    (range(10), range(10), True),                          # exactly the items that differ from themselves anyway
    (range(8), range(20, 28), True),                       # as many as the floor, others
    (range(12), (), False),                                # twelve only with logprobs, none by itself: p 0.0002
    (range(4), (), True),                                  # four: p 0.0625 — not detectable
    (range(5), (), False),                                 # five: p 0.03125
])
def test_the_rule_compares_with_the_models_own_variation(b, a2, same):
    assert sc.decide(_pass(), _pass(set(b)), _pass(set(a2)))["same"] is same


def test_a_faulty_model_or_a_missing_pass_is_no_result():
    r = sc.decide(_pass(), _pass({3}, value=None, err="unhealthy"), _pass())
    assert r["unhealthy_b"] == 1 and not r["valid"] and not r["same"]
    assert not sc.decide({}, {}, {})["same"]


def test_more_than_six_wrong_goals_are_not_the_passed_state():
    gold = {str(i): ["goal(a)."] for i in range(100)}
    six, seven = set(range(6)), set(range(7))
    assert sc.decide(_pass(six), _pass(six), _pass(six), gold)["same"] and sc.decide(_pass(six), _pass(six), _pass(six), gold)["wrong_b"] == 6
    assert not sc.decide(_pass(seven), _pass(seven), _pass(seven), gold)["same"]
    none = _pass(set(range(50)), value=sc.NONE)
    assert sc.decide(none, none, none, gold)["wrong_b"] == 0  # an abstention is never a wrong goal
