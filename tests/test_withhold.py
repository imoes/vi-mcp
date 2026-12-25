"""Z19 Phase 1 (PREREG_Z19_PHASE1 §3): per-hint withholding with a logged probability. Each would-be shown hint of an eligible action
that was not held back as a whole gets its own coin; the user's rules (topic:requirement) get none; the record carries rho, the coin
set, the withheld and the exempt ids. Off (the default) draws nothing."""
import json
import random

from vi_mcp import config, intuition
from vi_mcp import memory as g


def _hint(text, tags, instance="x"):
    return g.new_object("insight", text, tags, {"source": "t"}, instance=instance)


class Seq:
    """A random source that returns the given values in order, then 0.99 (never below a probability)."""

    def __init__(self, values):
        self.values = list(values)
        self.calls = 0

    def random(self):
        self.calls += 1
        return self.values.pop(0) if self.values else 0.99


def test_off_draws_nothing_and_records_nothing(gd):
    h = [_hint("a", ["tool:rsync"]), _hint("b", ["tool:rsync"])]
    rnd = Seq([0.0, 0.0])
    kept, rec = intuition.withhold_coins(h, 0.0, rnd)
    assert kept == h and rec == {} and rnd.calls == 0


def test_each_hint_its_own_coin_in_order(gd):
    a, b, c = (_hint(t, ["tool:rsync"]) for t in ("a", "b", "c"))
    rnd = Seq([0.9, 0.1, 0.9])  # only the second coin falls below rho
    kept, rec = intuition.withhold_coins([a, b, c], 0.25, rnd)
    assert kept == [a, c] and rnd.calls == 3
    assert rec == {"withhold_probability": 0.25, "withhold_coins": [a.id, b.id, c.id], "withheld": [b.id], "withhold_exempt": []}


def test_requirement_hints_are_exempt_in_every_spelling(gd):
    rule = _hint("never set max_tokens", ["tool:rsync", "topic:requirement"])
    other = _hint("rsync needs --partial", ["tool:rsync"])
    rnd = Seq([0.0, 0.0])
    kept, rec = intuition.withhold_coins([rule, other], 0.25, rnd)
    assert kept == [rule] and rnd.calls == 1  # the rule draws no coin and stays
    assert rec["withhold_coins"] == [other.id] and rec["withheld"] == [other.id] and rec["withhold_exempt"] == [rule.id]
    assert {"topic:requirement", "thema:vorgabe", "thema:requirement", "topic:vorgabe"} <= intuition.WITHHOLD_EXEMPT


def test_the_share_is_rho_with_a_real_generator(gd):
    hs = [_hint(f"h{i}", ["tool:rsync"]) for i in range(4)]
    rng = random.Random(20261225)
    withheld = coins = 0
    for _ in range(5000):
        _kept, rec = intuition.withhold_coins(hs, 0.25, rng)
        coins += len(rec["withhold_coins"])
        withheld += len(rec["withheld"])
    assert coins == 20000 and abs(withheld / coins - 0.25) < 0.01  # 4.6 standard errors at n = 20,000


def test_before_logs_the_coins_and_hides_the_withheld_hint(gd, monkeypatch):
    h = _hint("rsync needs --partial to resume interrupted transfers", ["tool:rsync"])
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.25)
    draws = iter([0.9, 0.1])  # the whole-set coin does not fire (0.9 ≥ 0.2), the hint's coin does (0.1 < 0.25)
    monkeypatch.setattr(random, "random", lambda: next(draws, 0.99))
    r = intuition.before("rsync", {"src": "a"}, "a", False)
    z = r["zugriff"]
    assert z["shown"] == [] and z["held_back"] == [] and z["hold_probability"] == 0.2
    assert z["withhold_probability"] == 0.25 and z["withhold_coins"] == [h.id] and z["withheld"] == [h.id]
    assert z["withhold_exempt"] == []
    assert not any(h.id in line for line in r["hinweise"] if line.startswith(("Learned", "Rule")))
    assert not any("vi_feedback" in line for line in r["hinweise"])  # no feedback request for a hint it did not see


def test_before_without_coin_firing_shows_the_hint_and_still_logs(gd, monkeypatch):
    h = _hint("rsync needs --partial to resume interrupted transfers", ["tool:rsync"])
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.25)
    monkeypatch.setattr(random, "random", lambda: 0.9)
    z = intuition.before("rsync", {"src": "b"}, "a", False)["zugriff"]
    assert z["shown"] == [h.id] and z["withhold_coins"] == [h.id] and z["withheld"] == []


def test_a_held_back_action_draws_no_per_hint_coin(gd, monkeypatch):
    h = _hint("rsync needs --partial to resume interrupted transfers", ["tool:rsync"])
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.25)
    calls = []
    monkeypatch.setattr(random, "random", lambda: calls.append(1) or 0.01)  # every coin fires: the whole set is held back first
    z = intuition.before("rsync", {"src": "c"}, "a", False)["zugriff"]
    assert z["held_back"] == [h.id] and z["shown"] == []
    assert "withhold_probability" not in z and "withhold_coins" not in z and "withheld" not in z


def test_off_in_before_keeps_the_record_as_it_was(gd, monkeypatch):
    _hint("rsync needs --partial to resume interrupted transfers", ["tool:rsync"])
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.0)
    monkeypatch.setattr(random, "random", lambda: 0.9)
    z = intuition.before("rsync", {"src": "d"}, "a", False)["zugriff"]
    assert not any(k.startswith("withhold") or k == "withheld" for k in z)


def test_the_record_reaches_the_stored_experience(gd, monkeypatch):
    h = _hint("rsync needs --partial to resume interrupted transfers", ["tool:rsync"])
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.25)
    draws = iter([0.9, 0.1])
    monkeypatch.setattr(random, "random", lambda: next(draws, 0.99))
    r = intuition.before("rsync", {"src": "e"}, "a", False)
    out = intuition.after("rsync", {"src": "e"}, True, 5, None, "done", r["vorher_id"], "a")
    o = g.load(out["experience"]) if isinstance(out, dict) and out.get("experience") else None
    rows = [o] if o is not None else [x for _, x, _g in g.recall("kind:experience", limit=20)]
    stored = [x.data["before"] for x in rows if (x.data.get("before") or {}).get("withheld")]
    assert stored and stored[0]["withheld"] == [h.id] and stored[0]["withhold_probability"] == 0.25


def test_config_takes_only_values_in_range(tmp_path):
    def load(value):
        p = tmp_path / "c.json"
        raw = {}
        if value is not None:
            raw["withhold"] = value
        p.write_text(json.dumps(raw))
        return config.load(p).withhold
    assert load(None) == 0.0
    assert load(0.25) == 0.25 and load(0.1) == 0.1 and load(0) == 0.0
    assert load(0.3) == 0.0 and load(-0.1) == 0.0 and load("x") == 0.0 and load(None) == 0.0
