"""Z7g (0.74.0): randomised hint order to measure position bias in declared use — DESIGN_Z7G_HINT_ORDER (Z7 strand), tests 1–8.
The user (29.11.2026): "Ja, Reihenfolge zufällig tauschen". Only the order changes, never the set; default off."""
import itertools
import json
import random
from collections import Counter

import pytest

from vi_mcp import config, intuition, learning
from vi_mcp import memory as g


def _hints(n=4):
    return [g.new_object("insight", f"rsync tip {i}: use --partial and --append-verify for long transfers {i}", ["tool:rsync"],
                         {"source": "t"}, instance="x", importance=3) for i in range(n)]


def _call(monkeypatch, rnd, share, hold=0.0, eps=0.0, args=None):
    monkeypatch.setattr(intuition, "ORDER_SHUFFLE", share)
    monkeypatch.setattr(intuition, "HOLD_BACK", hold)
    monkeypatch.setattr(learning, "EPSILON", eps)
    for name in ("random", "shuffle", "choice"):
        monkeypatch.setattr(random, name, getattr(rnd, name))
    return intuition.before("rsync", args or {"src": "a"}, "a", False)


def _strip_order(r):
    r = json.loads(json.dumps(r, default=str))
    r["zugriff"].pop("order", None)
    return r


def test_1_off_changes_nothing_but_the_ranked_arm_field(gd, monkeypatch):
    _hints()
    a = _call(monkeypatch, random.Random(5), 0.0)
    assert a["zugriff"]["order"] == {"arm": "ranked", "probability": 0.0}
    # the same seed with the shuffle off and the coin never drawn: identical hints, decision and random stream
    b = _call(monkeypatch, random.Random(5), 0.0, args={"src": "a"})
    sa, sb = _strip_order(a), _strip_order(b)
    for x in (sa, sb):
        x["zugriff"].pop("vorher_id", None), x.pop("vorher_id", None), x.pop("before_id", None)
    assert [h for h in sa["hinweise"] if not h.startswith("Did one")] == [h for h in sb["hinweise"] if not h.startswith("Did one")]
    assert sa["zugriff"]["shown"] == sb["zugriff"]["shown"]
    rnd = random.Random(9)
    probe = rnd.random()
    rnd2 = random.Random(9)
    monkeypatch.setattr(intuition, "ORDER_SHUFFLE", 0.0)
    intuition.shuffle_order(["a", "b"], 0.0, rnd2)
    assert rnd2.random() == probe  # share 0: no draw at all


def test_2_the_logged_permutation_reproduces_the_displayed_order(gd, monkeypatch):
    _hints()
    for seed in range(20):
        z = _call(monkeypatch, random.Random(seed), 1.0, args={"src": str(seed)})["zugriff"]
        o = z["order"]
        assert o["arm"] == "shuffled" and o["probability"] == 1.0
        assert [o["ranked"][p] for p in o["permutation"]] == z["shown"]
        assert sorted(z["shown"]) == sorted(o["ranked"])  # the set never changes


def test_3_uniform_over_positions_and_permutations():
    class O:
        def __init__(self, i):
            self.id = f"h{i}"
    shown = [O(i) for i in range(4)]
    rnd = random.Random(2026)
    pos, perms = Counter(), Counter()
    for _ in range(10000):
        out, rec = intuition.shuffle_order(shown, 1.0, rnd)
        perms[tuple(rec["permutation"])] += 1
        for j, o in enumerate(out):
            pos[(o.id, j)] += 1
    assert all(abs(pos[(f"h{i}", j)] / 10000 - 0.25) <= 0.02 for i in range(4) for j in range(4))
    exp = 10000 / 24
    chi2 = sum((perms[p] - exp) ** 2 / exp for p in itertools.permutations(range(4)))
    assert len(perms) == 24 and chi2 < 41.6  # χ² critical value for p = 0.01 at 23 degrees of freedom


def test_4_held_back_and_single_hint_actions_carry_no_order(gd, monkeypatch):
    _hints(1)
    assert "order" not in _call(monkeypatch, random.Random(1), 1.0)["zugriff"]  # one hint
    _hints(3)
    z = _call(monkeypatch, random.Random(1), 1.0, hold=1.0, args={"src": "h"})["zugriff"]  # held back
    assert z["held_back"] and "order" not in z


def test_5_exploration_marker_follows_the_id_and_vi_why_names_it(gd, monkeypatch):
    hs = _hints(7)  # 4 regular + 3 further back: the ε slot has candidates
    r = _call(monkeypatch, random.Random(3), 1.0, eps=1.0)
    z = r["zugriff"]
    assert z["exploration"] and z["exploration_id"] in z["shown"] and z["order"]["arm"] == "shuffled"
    marked = [h for h in r["hinweise"] if "(exploration:" in h]
    assert len(marked) == 1 and f"[{z['exploration_id']}]" in marked[0]
    assert z["order"]["ranked"][-1] == z["exploration_id"]  # before the shuffle the ε slot was the last place
    assert {h.id for h in hs} >= set(z["shown"])
    why = intuition.explain(g.load(z["exploration_id"]), "a")
    assert "this slot was ε-exploration" in why and "order was shuffled" in why
    other = next(i for i in z["shown"] if i != z["exploration_id"])
    assert "ε-exploration" not in intuition.explain(g.load(other), "a")  # even when it now stands last


def test_6_the_feedback_request_stays_last(gd, monkeypatch):
    _hints()
    for seed in range(10):
        hints = _call(monkeypatch, random.Random(seed), 1.0, args={"src": f"f{seed}"})["hinweise"]
        asks = [i for i, h in enumerate(hints) if h.startswith("Did one of these help")]
        if asks:
            hint_lines = [i for i, h in enumerate(hints) if h.startswith(("Learned", "Rule"))]
            assert asks[0] > max(hint_lines)  # after every hint line, wherever the shuffle put them


def test_7_config_clamps_the_share(tmp_path, monkeypatch):
    p = tmp_path / "config.json"
    monkeypatch.setenv("VI_MCP_CONFIG", str(p))
    config.create_instance("a")
    raw = json.loads(p.read_text())
    for value, want in ((-1, 0.0), (0.9, 0.5), (0.3, 0.3), ("x", 0.0), (None, 0.0)):
        raw.pop("order_shuffle", None)
        if value is not None:
            raw["order_shuffle"] = value
        p.write_text(json.dumps(raw))
        assert config.load().order_shuffle == want, value


def test_8_the_offer_propensities_are_unchanged(gd, monkeypatch):
    _hints(6)
    a = _call(monkeypatch, random.Random(4), 0.0, eps=0.5)["zugriff"]
    b = _call(monkeypatch, random.Random(4), 1.0, eps=0.5, args={"src": "a"})["zugriff"]
    assert a["offer"] == b["offer"] and set(a["shown"]) == set(b["shown"])


def test_the_guardrail_stops_the_shuffle_and_survives_a_restart(gd, monkeypatch):
    from vi_mcp import metrics
    monkeypatch.setattr(intuition, "ORDER_SHUFFLE", 0.3)
    for i in range(1200):  # shuffled actions fail far more often: a harm well beyond −5 points
        arm = "shuffled" if i % 2 else "ranked"
        ok = (i % 10 < 5) if arm == "shuffled" else (i % 10 < 9)
        g.new_object("experience", f"rsync {i}", ["tool:rsync", "ok:yes" if ok else "ok:no"],
                     {"before": {"shown": ["a", "b"], "order": {"arm": arm, "probability": 0.3}}}, instance="a")
    metrics._GRADES["db"] = None
    e = metrics.order_effect()
    assert e["shuffled"] == 600 and e["trip"] and "TRIPPED" in e["verdict"]
    assert intuition.order_guard(e)["tripped"] and intuition.ORDER_SHUFFLE == 0.0
    monkeypatch.setattr(intuition, "ORDER_SHUFFLE", 0.3)  # a restart sets the configured share again …
    assert intuition.order_guard() and intuition.ORDER_SHUFFLE == 0.0  # … and the stored trip turns it off


def test_no_trip_below_the_minimum_or_without_harm(gd, monkeypatch):
    from vi_mcp import metrics
    for i in range(400):
        arm = "shuffled" if i % 2 else "ranked"
        g.new_object("experience", f"x {i}", ["tool:t", "ok:yes" if i % 10 < 8 else "ok:no"],
                     {"before": {"shown": ["a", "b"], "order": {"arm": arm, "probability": 0.3}}}, instance="a")
    metrics._GRADES["db"] = None
    e = metrics.order_effect()
    assert not e["trip"] and intuition.order_guard(e) is None


def test_an_off_period_with_another_base_rate_does_not_move_the_guardrail(gd, monkeypatch):
    """The Z7 review (01.12.2026): actions logged 'ranked' at probability 0 were never randomised — no control. Off period: 50 % success;
    on period: shuffled and ranked both 90 %. Pooled, the shuffled arm would look 'better' or 'worse' by the period's base rate."""
    from vi_mcp import metrics
    for i in range(800):  # the off period, ranked only, probability 0, a low base rate
        g.new_object("experience", f"off {i}", ["tool:t", "ok:yes" if i % 2 else "ok:no"],
                     {"before": {"shown": ["a", "b"], "order": {"arm": "ranked", "probability": 0.0}}}, instance="a")
    for i in range(1200):  # the on period at 0.3, no effect of the order
        arm = "shuffled" if i % 10 < 3 else "ranked"
        g.new_object("experience", f"on {i}", ["tool:t", "ok:yes" if (i // 10) % 10 else "ok:no"],
                     {"before": {"shown": ["a", "b"], "order": {"arm": arm, "probability": 0.3}}}, instance="a")
    metrics._GRADES["db"] = None
    e = metrics.order_effect()
    assert e["ranked"] == 840 and e["shuffled"] == 360  # the off period is not in the control arm
    assert abs(e["difference"]) < 0.01 and not e["trip"]
