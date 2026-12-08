"""scripts/stagec_identity.py: the decision rule of docs/CHECK_Z13_STAGEC.md, on made-up finals (no model)."""
import importlib.util
from pathlib import Path

import pytest

_s = importlib.util.spec_from_file_location("stagec_identity", Path(__file__).resolve().parents[1] / "scripts" / "stagec_identity.py")
sc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sc)
N = 100
GOLD = {str(i): ["goal(a).", "goal(x)."] for i in range(N)}


def _pass(changed=(), value="goal(x).", err=None):
    return {str(i): {"id": str(i), "final": value if i in changed else "goal(a).", "error": err if i in changed else None} for i in range(N)}


def _d(a1=(), b=(), a2=(), gold=GOLD):
    return sc.decide(_pass(set(a1)), _pass(set(b)), _pass(set(a2)), gold)


@pytest.mark.parametrize("b, a2, same", [
    ((), (), True),                                        # no difference at all
    (range(10), range(10), True),                          # exactly the items that differ from themselves anyway
    (range(8), range(20, 28), True),                       # as many as the floor, others
    (range(12), (), False),                                # twelve only with logprobs, none by itself: p 0.0002
    (range(4), (), True),                                  # four: p 0.0625 — not detectable
    (range(5), (), False),                                 # five: p 0.03125
])
def test_the_rule_compares_with_the_models_own_variation(b, a2, same):
    r = _d(b=b, a2=a2)
    assert r["valid"] and r["same"] is same


@pytest.mark.parametrize("which", ["a1", "b", "a2"])
def test_a_failed_or_unhealthy_call_in_any_pass_makes_the_run_void(which):
    """1f: a fault in a plain pass would make "same" easier — the repeat then differs, and the sign test cannot reject."""
    for err in ("call:Unhealthy", "call:HTTPError", "call:TimeoutError", "something new"):
        passes = {k: _pass() for k in ("a1", "b", "a2")}
        passes[which] = _pass({3}, value=None, err=err)
        r = sc.decide(passes["a1"], passes["b"], passes["a2"], GOLD)
        assert not r["valid"] and not r["same"] and "failed or unhealthy" in r["why"]
    stays_wrong = _pass({3}, value=None, err="outcome:unknown_name")  # a goal that stays wrong after three rounds is an outcome, not a failure
    assert sc.decide(stays_wrong, stays_wrong, stays_wrong, GOLD)["valid"]


def test_a_faulty_repeat_cannot_turn_a_real_difference_into_the_same():
    """Thirty items differ with logprobs. With a clean repeat the rule sees it; a noisy repeat hides it from the sign test, so the run
    must be void instead."""
    assert not _d(b=range(30))["same"]
    noisy = _d(b=range(30), a2=range(40, 70))
    assert noisy["p_one_sided"] > 0.05 and not noisy["valid"] and not noisy["same"] and "differs in 30 > 20" in noisy["why"]
    assert _d(b=range(20), a2=range(40, 60))["valid"]  # twenty is still within the ceiling


def test_more_than_six_wrong_goals_are_not_the_passed_state():
    gold = {str(i): ["goal(a)."] for i in range(N)}
    six, seven = range(6), range(7)
    assert _d(six, six, six, gold)["same"] and _d(six, six, six, gold)["wrong_b"] == 6
    r = _d(seven, seven, seven, gold)
    assert r["valid"] and not r["same"] and "7 wrong goals" in r["why"]
    none = _pass(set(range(50)), value=sc.NONE)
    assert sc.decide(none, none, none, gold)["wrong_b"] == 0  # an abstention is never a wrong goal


def test_missing_questions_or_gold_are_no_result():
    assert not sc.decide({}, {}, {}, {})["same"]
    half = {k: v for k, v in _pass().items() if int(k) < 50}
    assert not sc.decide(_pass(), half, _pass(), GOLD)["valid"] and not sc.decide(_pass(), _pass(), _pass(), {})["valid"]
    with pytest.raises(SystemExit):  # compare without --gold is refused
        import sys
        argv, sys.argv = sys.argv, ["x", "compare", "--out", "d"]
        try:
            exec(compile(Path(sc.__file__).read_text(), sc.__file__, "exec"), {"__name__": "__main__", "__file__": sc.__file__})
        finally:
            sys.argv = argv


def test_the_power_statement_is_computed_not_claimed():
    e = sc.detectable(8)
    assert sc.power(8, e) >= 0.80 > sc.power(8, e - 1) and sc.power(8, 0) < 0.06  # the false-alarm rate stays near alpha
    assert sc.detectable(2) < e  # a quieter model shows smaller differences


class _Fake:
    """What the script needs of inventory_auto, with a model that answers as told."""
    def __init__(self, reply):
        self.reply = reply

    def _post(self, cfg, msgs, grammar):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply

    @staticmethod
    def healthy(r):
        from vi_mcp import inventory_auto
        return inventory_auto.healthy(r)


@pytest.mark.parametrize("reply, ok", [({"text": "same", "logprobs": [{"logprob": -0.1}]}, True), ({"text": "different", "logprobs": [{"logprob": -0.1}]}, False),
                                       ({"text": "same", "logprobs": [{"logprob": None}]}, False), (OSError("down"), False)])
def test_the_health_probe(reply, ok):
    from vi_mcp import inventory_lvc
    assert sc.probe_ok(_Fake(reply), inventory_lvc, {}) is ok


def _run(tmp_path, monkeypatch, post=None, plain=None, n=60):
    """The whole run with a fake model: three passes over n questions without known names, so every final is goal(none)."""
    import json
    from types import SimpleNamespace
    from vi_mcp import inventory_auto as A, inventory_lvc as L, inventory_shadow as S
    good = {"s": 0.0, "grammar": True, "logprobs": [{"logprob": -0.1}]}
    probes = []

    def _post(cfg, m, gr):
        if "alpha7" in m[1]["content"]:
            probes.append(1)
            return post("probe", len(probes)) if post else {**good, "text": "same"}
        return post("item", len(probes)) if post else {**good, "text": L.NONE_EN}
    monkeypatch.setattr(A, "_post", _post)
    monkeypatch.setattr(A, "probe_fn", lambda base: {"ids": ["m"], "build": "b0", "speculative": "none"})
    monkeypatch.setattr(S, "client_fn", lambda cfg: (lambda m, gr: plain() if plain else {**good, "text": L.NONE_EN}))
    monkeypatch.setattr(sc, "_wait", lambda base: True)
    (tmp_path / "kb.lp").write_text("")
    (tmp_path / "q.jsonl").write_text("".join(json.dumps({"id": f"q{i}", "q": f"what about {i}?"}) + "\n" for i in range(n)))
    (tmp_path / "g.jsonl").write_text("".join(json.dumps({"id": f"q{i}", "gold": ["goal(none)."]}) + "\n" for i in range(n)))
    rc = sc.run(SimpleNamespace(kb=tmp_path / "kb.lp", questions=tmp_path / "q.jsonl", url="http://m.example.org/v1", expect="m", out=tmp_path / "out"))
    return rc, len(probes), SimpleNamespace(out=tmp_path / "out", gold=tmp_path / "g.jsonl")


def test_the_whole_run_probes_every_pass_and_compares(tmp_path, monkeypatch, capsys):
    rc, probes, a = _run(tmp_path, monkeypatch)
    assert rc == 0 and probes == 3 * 4  # per pass: before question 1, 26 and 51, and at the end
    assert sc.compare(a) == 0 and '"same": true' in capsys.readouterr().out


@pytest.mark.parametrize("post, plain, says", [
    (lambda kind, k: {"text": "same", "s": 0, "grammar": True, "logprobs": [{"logprob": None if k == 6 else -0.1}]} if kind == "probe"
     else {"text": "none of these", "s": 0, "grammar": True, "logprobs": [{"logprob": -0.1}]}, None, "health probe failed"),     # in pass B
    (None, lambda: {"text": "none of these", "s": 0, "grammar": False}, "failed call (GrammarOff)"),                             # A1, no grammar
    (None, lambda: (_ for _ in ()).throw(TimeoutError()), "failed call (TimeoutError)"),                                         # in A1
])
def test_a_fault_stops_the_run_as_void(tmp_path, monkeypatch, capsys, post, plain, says):
    rc, _n, _a = _run(tmp_path, monkeypatch, post, plain)
    out = capsys.readouterr().out
    assert rc == 2 and says in out and "void" in out
