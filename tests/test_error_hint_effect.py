"""0.63.0: what vi_after shows after a failed action is recorded and held back at random, so its effect on recovery can be measured."""
import random

from vi_mcp import intuition, metrics, session
from vi_mcp import memory as g


def _known_error():
    g.new_object("insight", "pkill -f kills its own shell (exit 144): use pgrep and kill the PID",
                 ["topic:pkill", "error:Exit_code_144"], {"source": "test", "content": "pkill -f pattern matches the shell itself, exit 144"},
                 reason="T")


def _fail_then_retry(s, ok_after):
    with session.on_behalf(s):
        v = intuition.before("Bash", {"command": "pkill -f worker.py"}, s.instance)
        out = intuition.after("Bash", {"command": "pkill -f worker.py"}, False, 1, "Exit code 144", None, v["vorher_id"], s.instance)
        v2 = intuition.before("Bash", {"command": "kill 4242"}, s.instance)
        intuition.after("Bash", {"command": "kill 4242"}, ok_after, 1, None if ok_after else "Exit code 1", "ok" if ok_after else None,
                        v2["vorher_id"], s.instance)
    return out


def test_error_hints_are_recorded_and_can_be_held_back(gd, monkeypatch):
    _known_error()
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.0)
    shown = _fail_then_retry(session.begin("a", "t"), True)
    assert any("After this error" in h for h in shown["hinweise"])
    d = g.load(shown["erfahrung"]).data
    assert d["error_hints"] and d["error_held_back"] is False
    monkeypatch.setattr(intuition, "HOLD_BACK", 1.0)
    held = _fail_then_retry(session.begin("a", "t2"), True)
    assert not any("After this error" in h for h in held["hinweise"])
    assert g.load(held["erfahrung"]).data["error_held_back"] is True


def _arm(monkeypatch, held: bool):
    """One hold probability for both arms (0.5, as production holds one probability), the coin forced to the wanted arm. Before
    84's C2 the arms were drawn with probabilities 0 and 1 — now different probabilities are different strata and never compared."""
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.5)
    monkeypatch.setattr(random, "random", lambda: 0.1 if held else 0.9)


def test_recovery_is_compared_between_shown_and_held_back(gd, monkeypatch):
    _known_error()
    rnd = random.Random(5)
    outcomes = [rnd.random() for _ in range(200)]
    _arm(monkeypatch, held=False)
    for i in range(40):
        _fail_then_retry(session.begin("a", f"s{i}"), outcomes[i] < 0.9)
    _arm(monkeypatch, held=True)
    for i in range(10):
        _fail_then_retry(session.begin("a", f"h{i}"), outcomes[50 + i] < 0.4)
    few = metrics.error_hint_effect()
    assert few["zustand"] == "zu_wenig" and few["zurueckgehalten"] == 10 and "at least 30" in few["urteil"]
    for i in range(30):
        _fail_then_retry(session.begin("a", f"k{i}"), outcomes[100 + i] < 0.4)
    r = metrics.error_hint_effect()
    assert r["zustand"] == "gemessen" and r["zurueckgehalten"] == 40 and r["differenz"] > 0.2 and "raise recovery" in r["urteil"]
    assert r["konversationen"] == 80 and "clustered by 80 conversations" in r["urteil"]


def test_strata_hold_one_probability_and_the_unconditional_outcome_counts_no_retry_as_not_recovered(gd, monkeypatch):
    """84's C2: strata (instance, tool, error_hold_probability); a second outcome where a failure without a retry counts 0; per arm the
    retry share and the next actions without an outcome."""
    _known_error()
    _arm(monkeypatch, held=False)
    for i in range(35):
        _fail_then_retry(session.begin("a", f"s{i}"), True)
    _arm(monkeypatch, held=True)
    for i in range(35):
        _fail_then_retry(session.begin("a", f"h{i}"), i % 2 == 0)
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.25)  # another probability: its failures form their own stratum, never compared
    monkeypatch.setattr(random, "random", lambda: 0.1)
    for i in range(20):
        _fail_then_retry(session.begin("a", f"p{i}"), False)
    r = metrics.error_hint_effect()
    assert r["zustand"] == "gemessen" and r["zurueckgehalten"] == 35 and r["gezeigt"] == 35 and r["schichten"] == 1
    assert abs(r["differenz"] - (1 - 18 / 35)) < 1e-3
    assert r["unbedingt"] is not None and r["unbedingt"]["zurueckgehalten"] == 35
    assert r["arms"]["shown"]["retry_share"] == 1.0 and r["arms"]["held_back"]["failures"] == 55


def test_the_standard_error_is_clustered_by_conversation(gd, monkeypatch):
    """Several failures in one conversation are not independent: the clustered SE is reported (and decides), the independent one kept."""
    _known_error()
    for k in range(22):
        s = session.begin("a", f"c{k}")
        for j in range(3):  # three failures per conversation, all in one arm
            _arm(monkeypatch, held=(k % 2 == 1))
            _fail_then_retry(s, (k % 3 != 0) if k % 2 == 0 else (k % 4 == 1))
    r = metrics.error_hint_effect()  # 11 held-back conversations × 3 failures = 33 ≥ 30
    assert r["zustand"] == "gemessen" and r["zurueckgehalten"] == 33 and r["konversationen"] == 22
    assert r["standardfehler"] > r["standardfehler_unabhaengig"]  # failures share conversations: the clustered SE is wider


def test_the_error_hint_effect_reads_every_experience_not_a_ranked_cut(gd, monkeypatch):
    """84's finding C1 (04.12.2026): error_hint_effect read g.recall("kind:experience", limit=50000), a ranked cut; production holds more
    experiences than that in 30 days. Without a viewer it now reads every experience of the window from the database — the ranked search
    is not called at all."""
    _known_error()
    _arm(monkeypatch, held=False)
    for i in range(35):
        _fail_then_retry(session.begin("a", f"s{i}"), i % 5 != 0)
    _arm(monkeypatch, held=True)
    for i in range(35):
        _fail_then_retry(session.begin("a", f"h{i}"), i % 2 == 0)
    before = metrics.error_hint_effect()

    def no_ranked_cut(*a, **k):
        raise AssertionError("error_hint_effect must not read a ranked cut without a viewer")
    monkeypatch.setattr(g, "recall", no_ranked_cut)
    after = metrics.error_hint_effect()
    assert after == before and after["zurueckgehalten"] == 35
