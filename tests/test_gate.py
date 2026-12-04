"""Z7i (L2): the abstention gate gate-v1 (vi_mcp/gate.py) — the Beta quantile, the rule (G1 ∧ G2) ∨ G3, the stages, its place in
intuition.before, before_received on vi_after, and the stage-S aggregate. Spec: docs/PREREG_Z7H_ERROR_HINTS_AND_GATE.md §2.2, §2.10."""
import json
import math
import random

import pytest

from vi_mcp import config, gate, intuition, session, usage_stats, use_rate
from vi_mcp import memory as g


@pytest.fixture(autouse=True)
def _stage(monkeypatch):
    monkeypatch.setattr(gate, "STAGE", "off")
    monkeypatch.setattr(gate, "SHARE", 0.5)
    monkeypatch.setattr(gate, "TAU", None)
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.0)


def _k(text, tags, kind="insight"):
    return g.new_object(kind, text, tags, {"source": "test 05.12.2026"}, instance="b")


def _before(cmd, conv, before_id=None, tool="Bash", args=None, context=None):
    s = session.begin("a", conv)
    with session.on_behalf(s):
        return intuition.before(tool, args if args is not None else {"command": cmd}, "a", False, context, before_id)


# ---- the Beta quantile ------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, want", [
    (1.0, 1.0, 0.2),                                  # uniform: the quantile is q
    (3.0, 1.0, 0.2 ** (1 / 3)),                       # Beta(a, 1): F(x) = x^a
    (1.0, 4.0, 1 - 0.8 ** (1 / 4)),                   # Beta(1, b): F(x) = 1 − (1 − x)^b
    (2.15, 7.85, 0.10438949717086386),                # scipy 1.18.1 stats.beta.ppf(0.2, a, b), computed 05.12.2026
    (5.4, 30.6, 0.09898126065433074),                 # same source
    (0.15, 7.85, 1.855779787319378e-06),              # same source: a small a (a kind rate near 0, no counters)
])
def test_beta_ppf_matches_tabulated_values(a, b, want):
    assert math.isclose(gate.beta_ppf(0.2, a, b), want, rel_tol=1e-7, abs_tol=1e-12)


def test_beta_ppf_refuses_what_has_no_quantile():
    for q, a, b in ((0.0, 1, 1), (1.0, 1, 1), (0.2, 0, 1), (0.2, 1, -1)):
        with pytest.raises(ValueError):
            gate.beta_ppf(q, a, b)


def test_lower80_is_the_20th_percentile_of_the_kind_prior_plus_the_counters(gd, monkeypatch):
    h = _k("nginx -t before a reload on web1", ["host:web1", "topic:nginx"])
    g.update_data(h.id, lambda d: d.__setitem__("use_rate", {"used": 3, "shown": 10, "method": use_rate.METHOD_ID}))
    h = g.load(h.id)
    rates = ({"insight": 0.03}, 0.05)
    want = gate.beta_ppf(0.2, 0.03 * 5 + 3, 0.97 * 5 + 7)
    assert math.isclose(gate.lower80(h, rates), want, rel_tol=1e-12)
    cold = _k("a new hint without counters", ["host:web1"])
    assert math.isclose(gate.lower80(cold, rates), gate.beta_ppf(0.2, 0.15, 4.85), rel_tol=1e-12)


# ---- the rule ---------------------------------------------------------------------------------------------------------------------------

def test_g1_counts_host_program_error_and_context_never_the_tool_or_common_words(gd):
    trig = intuition.triggers("Bash", {"command": "ssh web1.example true; nginx -t | grep ok"})
    assert "host:web1.example" in trig and "topic:nginx" in trig and "topic:grep" in trig
    rates = ({}, 0.5)
    only_tool = _k("Bash in general", ["tool:Bash", "skill:Bash", "topic:grep", "topic:ssh"])
    host = _k("web1 notes", ["host:web1.example"])
    prog = _k("nginx notes", ["topic:nginx"])
    both = _k("nginx on web1", ["host:web1.example", "topic:nginx"])
    v = {o.id: gate.verdict(o, trig, "Bash", rates) for o in (only_tool, host, prog, both)}
    assert (v[only_tool.id]["g1"], v[host.id]["g1"], v[prog.id]["g1"], v[both.id]["g1"]) == ([], ["host"], ["program"], ["host", "program"])
    assert (v[host.id]["g3"], v[prog.id]["g3"], v[both.id]["g3"]) == (False, False, True)  # G3: host AND program
    # every tool, not only shells: a context hashtag is specific, the tool and its skill are not; an error: tag is G3
    context = ["topic:oom", "error:Connection_refused"]
    trig2 = intuition.triggers("proxmox_get_vms", {}, context)
    ctx = _k("oom on the cluster", ["topic:oom"])
    err = _k("connection refused: the API port", ["error:Connection_refused"])
    tool = _k("the proxmox tool", ["tool:proxmox_get_vms", "skill:proxmox"])
    vc = gate.verdict(ctx, trig2, "proxmox_get_vms", rates, context)
    assert vc["g1"] == ["context"] and not vc["g3"]  # a broad context tag carries G1 — and says so
    ve = gate.verdict(err, trig2, "proxmox_get_vms", rates, context)
    assert ve["g1"] == ["error"] and ve["g3"]
    assert gate.verdict(tool, trig2, "proxmox_get_vms", rates, context)["g1"] == []
    # a context topic: tag on a shell command is context, never a program — so it cannot make G3 with a host
    trig3 = intuition.triggers("Bash", {"command": "ssh web1.example uptime"}, ["topic:deploy"])
    hc = _k("deploy on web1", ["host:web1.example", "topic:deploy"])
    v3 = gate.verdict(hc, trig3, "Bash", rates, ["topic:deploy"])
    assert v3["g1"] == ["context", "host"] and not v3["g3"]


def test_passes_is_g1_and_g2_or_g3():
    assert gate.passes({"g1": ["host"], "lower80": 0.06, "g3": False}, 0.05)
    assert not gate.passes({"g1": ["host"], "lower80": 0.04, "g3": False}, 0.05)
    assert not gate.passes({"g1": [], "lower80": 0.90, "g3": False}, 0.05)
    assert gate.passes({"g1": [], "lower80": 0.0, "g3": True}, 0.20)
    assert not gate.passes({"g1": ["context"], "lower80": None, "g3": False}, 0.02)  # no verdict on G2: never shown by G1 alone


# ---- stages -----------------------------------------------------------------------------------------------------------------------------

def test_off_computes_nothing_and_randomised_without_tau_runs_as_shadow(gd, monkeypatch):
    h = _k("nginx on web1", ["host:web1.example", "topic:nginx"])
    trig = intuition.triggers("Bash", {"command": "ssh web1.example \"nginx -t\""})
    assert gate.decide([h], trig, "Bash", "c1") == ([h], None)
    monkeypatch.setattr(gate, "STAGE", "randomised")
    places, rec = gate.decide([h], trig, "Bash", "c1")
    assert places == [h] and rec["stage"] == "shadow" and rec["arm"] == "control" and rec["tau"] is None and rec["gated_ids"] is None
    assert "without gate_tau" in gate.head()


def test_the_gate_draws_no_random_number(gd, monkeypatch):
    h = _k("nginx on web1", ["host:web1.example", "topic:nginx"])
    trig = intuition.triggers("Bash", {"command": "ssh web1.example \"nginx -t\""})
    monkeypatch.setattr(random, "random", lambda: (_ for _ in ()).throw(AssertionError("a random number was drawn")))
    for stage, tau in (("shadow", None), ("randomised", 0.05)):
        monkeypatch.setattr(gate, "STAGE", stage)
        monkeypatch.setattr(gate, "TAU", tau)
        gate.decide([h], trig, "Bash", "c1")


def test_randomised_gate_arm_removes_places_and_leaves_them_empty(gd, monkeypatch):
    weak = _k("web1 has a reverse proxy", ["host:web1.example"])                       # G1, no evidence, no G3 → removed
    strong = _k("nginx -t on web1 before every reload", ["host:web1.example", "topic:nginx"])  # G3 → kept
    trig = intuition.triggers("Bash", {"command": "ssh web1.example \"nginx -t\""})
    monkeypatch.setattr(gate, "STAGE", "randomised")
    # an empty memory has no counters: every kind rate is the Laplace 0.5, so lower80 = the 20th percentile of Beta(2.5, 2.5) ≈ 0.32
    monkeypatch.setattr(gate, "TAU", 0.5)
    monkeypatch.setattr(gate, "SHARE", 0.5)
    monkeypatch.setattr(gate, "arm", lambda conv, stage: "gate")
    places, rec = gate.decide([weak, strong], trig, "Bash", "c1")
    assert places == [strong] and rec["shown_ids"] == [strong.id] and rec["gated_ids"] == [weak.id] and rec["arm"] == "gate"
    monkeypatch.setattr(gate, "arm", lambda conv, stage: "control")
    places, rec = gate.decide([weak, strong], trig, "Bash", "c1")
    assert places == [weak, strong] and rec["gated_ids"] == [weak.id]  # control: would remove, shows all


def test_arm_is_stable_per_conversation_and_splits_by_share(monkeypatch):
    monkeypatch.setattr(gate, "SHARE", 0.5)
    arms = [gate.arm(f"conv{i}", "randomised") for i in range(2000)]
    assert arms == [gate.arm(f"conv{i}", "randomised") for i in range(2000)]
    assert 900 < arms.count("gate") < 1100
    assert gate.arm(None, "randomised") == "no_conversation" and gate.arm("c", "shadow") == "control"


def test_config_reads_stage_share_and_tau_and_never_switches_on_by_accident(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{}")
    k = config.load(p)
    assert (k.gate_stage, k.gate_share, k.gate_tau) == ("off", 0.5, None)
    for raw, want in (({"gate_stage": "SHADOW"}, "shadow"), ({"gate_stage": "on"}, "off"), ({"gate_stage": "randomised"}, "randomised")):
        p.write_text(json.dumps(raw))
        assert config.load(p).gate_stage == want
    for raw, want in ((0.9, 0.5), (-1, 0.0), ("x", 0.5)):
        p.write_text(json.dumps({"gate_share": raw}))
        assert config.load(p).gate_share == want
    for raw, want in ((0.05, 0.05), (0, None), (1.5, None), ("x", None)):
        p.write_text(json.dumps({"gate_tau": raw}))
        assert config.load(p).gate_tau == want


# ---- in intuition.before / after --------------------------------------------------------------------------------------------------------

def _hints():
    return [_k(f"nginx note {i} for web1", ["host:web1.example", "topic:nginx"] if i % 2 else ["host:web1.example"]) for i in range(6)]


def test_shadow_shows_exactly_what_off_shows_and_logs_the_verdict(gd, monkeypatch):
    _hints()
    cmd = "ssh web1.example \"nginx -t\""
    seen = {}
    for stage in ("off", "shadow"):
        monkeypatch.setattr(gate, "STAGE", stage)
        intuition._daily.clear()
        random.seed(7)
        z = _before(cmd, f"conv-{stage}")["zugriff"]
        seen[stage] = (z["shown"], z["offer"], z.get("exploration"))
        if stage == "off":
            assert "gate" not in z
        else:
            rec = z["gate"]
            assert rec["rule"] == "gate-v1" and rec["stage"] == "shadow" and rec["arm"] == "control"
            assert {v["id"] for v in rec["cand"]} >= set(z["shown"])  # every shown hint has its verdict (ε pick included)
            assert all(set(v) >= {"id", "g1", "lower80", "g3"} for v in rec["cand"])
    assert seen["off"] == seen["shadow"]


def test_the_gate_arm_in_before_leaves_removed_places_empty(gd, monkeypatch):
    hs = _hints()
    monkeypatch.setattr(gate, "STAGE", "randomised")
    monkeypatch.setattr(gate, "TAU", 0.5)
    monkeypatch.setattr(gate, "arm", lambda conv, stage: "gate")
    import vi_mcp.learning as learning
    monkeypatch.setattr(learning, "EPSILON", 0.0)
    z = _before("ssh web1.example \"nginx -t\"", "c-gate")["zugriff"]
    g3 = {h.id for h in hs if "topic:nginx" in h.hashtags}
    assert z["shown"] and set(z["shown"]) <= g3 and z["gate"]["gated_ids"] and not set(z["gate"]["gated_ids"]) & g3
    assert len(z["shown"]) == len(z["gate"]["shown_ids"]) < intuition.HINT_BUDGET + 1
    assert all(z["offer"][h] == 1.0 for h in z["shown"])


def test_vi_after_records_before_received_and_names_an_invalid_value(gd):
    v = intuition.before("Bash", {"command": "ls"}, "a", None, [], "0123456789abcdef")
    r = intuition.after("Bash", {"command": "ls"}, True, 5, None, "x", v["vorher_id"], "a", before_received="yes")
    assert g.load(r["erfahrung"]).data["before_received"] == "yes"
    r = intuition.after("Bash", {"command": "pwd"}, True, 5, None, "x", "fedcba9876543210", "a", before_received="timeout")
    assert g.load(r["erfahrung"]).data["before_received"] == "timeout"
    r = intuition.after("Bash", {"command": "pwd"}, True, 5, None, "x", None, "a", before_received="maybe")
    assert g.load(r["erfahrung"]).data["before_received"] == "invalid"
    r = intuition.after("Bash", {"command": "pwd"}, True, 5, None, "x", None, "a")
    assert "before_received" not in g.load(r["erfahrung"]).data  # an older client: missing, counted as such by the aggregate


def test_the_tool_schema_offers_before_received():
    from vi_mcp import tools
    t = next(t for t in tools.TOOLS if t["name"] == "vi_after")
    assert t["inputSchema"]["properties"]["before_received"]["enum"] == ["yes", "timeout", "error"]


# ---- the stage-S aggregate --------------------------------------------------------------------------------------------------------------

def _unit(shown, cand, used=None, received="yes", stage="shadow"):
    d = {"before": {"shown": shown, "gate": {"rule": "gate-v1", "stage": stage, "arm": "control", "tau": None, "cand": cand,
                                             "shown_ids": shown, "gated_ids": None}}}
    if received is not None:
        d["before_received"] = received
    if used is not None:
        d["declared"] = {"used": used, "unused": [h for h in shown if h not in used], "ignored": []}
    return g.new_object("experience", "Bash nginx -t", ["tool:Bash", "ok:yes"], d, instance="a")


def test_summary_counts_pairs_per_tau_only_for_received_units(gd):
    c = [{"id": "insight:a", "g1": ["host"], "lower80": 0.03, "g3": False},   # removed at τ ≥ 0.05, kept at 0.02
         {"id": "insight:b", "g1": ["program"], "lower80": 0.12, "g3": False},   # removed at τ ≥ 0.15
         {"id": "insight:c", "g1": [], "lower80": 0.01, "g3": True}]   # never removed (G3)
    _unit(["insight:a", "insight:b", "insight:c"], c, used=["insight:a", "insight:c"])
    _unit(["insight:a", "insight:b"], c[:2])                               # not declared: pairs count, no use
    _unit(["insight:a", "insight:x"], c[:1], used=[])                      # insight:x has no verdict → null pair
    _unit(["insight:a", "insight:e"], c[:1] + [{"id": "insight:e", "g1": [], "lower80": 0.0, "g3": False, "pick": "epsilon"}],
          used=["insight:e"])                                                # the ε pick: apart, never in the τ counts
    _unit(["insight:a"], c[:1], used=["insight:a"], received="timeout")    # not a unit
    _unit(["insight:a"], c[:1], used=["insight:a"], received=None)         # missing: not a unit, counted
    _unit(["insight:a"], c[:1], used=["insight:a"], stage="randomised")    # another stage: not in stage S
    s = gate.summary(1)
    assert s["units"] == 4 and s["declared_actions"] == 3 and s["other_stage"] == 1
    assert s["before_received"] == {"yes": 4, "timeout": 1, "error": 0, "missing": 1, "invalid": 0}
    assert (s["epsilon_pairs"], s["epsilon_used"]) == (1, 1)
    assert s["shown_pairs"] == 8 and s["null_pairs"] == 1 and s["null_share"] == round(1 / 8, 4)
    t02, t05, t15 = s["tau"]["0.02"], s["tau"]["0.05"], s["tau"]["0.15"]
    assert (t02["shown_pairs"], t02["would_remove"]) == (7, 0)
    assert (t05["would_remove"], t05["declared_pairs"], t05["declared_removed"], t05["used_removed"], t05["used_kept"]) == (4, 5, 3, 1, 1)
    assert (t15["would_remove"], t15["declared_removed"], t15["used_removed"]) == (6, 4, 1)
    assert s["lower80"]["q50"] == 0.03 and s["lower80"]["q10"] is not None
    assert json.loads(gate.as_json(1)) == json.loads(json.dumps(s))
    text = json.dumps(s)
    assert "insight:" not in text  # counts only, never ids


def test_vi_stats_line_names_the_stage_and_the_aggregate(gd, monkeypatch):
    assert "stage off (config gate_stage; off by default)" in gate.line(1)
    monkeypatch.setattr(gate, "STAGE", "shadow")
    assert "stage S: no unit yet" in gate.line(1)
    _unit(["insight:a"], [{"id": "insight:a", "g1": ["host"], "lower80": 0.03, "g3": False}], used=["insight:a"])
    ln = gate.line(1)
    assert "1 units (before_received yes)" in ln and "τ 0.05: removes 100.0 % of shown pairs" in ln
    assert "abstention gate (Z7i, gate-v1): stage shadow" in usage_stats.report(1)


def test_the_order_shuffle_permutes_the_gated_list(gd, monkeypatch):
    """84 (04.12): the shuffle permutes the shorter gated list (plus an ε pick), and before.order.ranked is that list."""
    hs = _hints()
    monkeypatch.setattr(gate, "STAGE", "randomised")
    monkeypatch.setattr(gate, "TAU", 0.5)
    monkeypatch.setattr(gate, "arm", lambda conv, stage: "gate")
    monkeypatch.setattr(intuition, "ORDER_SHUFFLE", 1.0)
    import vi_mcp.learning as learning
    monkeypatch.setattr(learning, "EPSILON", 0.0)
    z = _before("ssh web1.example \"nginx -t\"", "c-order")["zugriff"]
    assert len(z["shown"]) >= 2 and z["order"]["arm"] == "shuffled"
    assert z["order"]["ranked"] == z["gate"]["shown_ids"] and sorted(z["order"]["ranked"]) == sorted(z["shown"])
    assert not set(z["gate"]["gated_ids"]) & set(z["order"]["ranked"])
    assert {h.id for h in hs} >= set(z["shown"])


def test_summary_counts_g1_kinds_and_g3_per_tool_class(gd):
    """PREREG_Z7H §2.10 (b)/(c), 84: per tool class the pairs, G1 passes per matched kind and the G3 count — counts only."""
    def unit(tc, cand):
        d = {"before": {"shown": [v["id"] for v in cand], "gate": {"rule": "gate-v1", "stage": "shadow", "arm": "control", "tau": None,
                                                                   "tool_class": tc, "cand": cand, "shown_ids": [], "gated_ids": None}},
             "before_received": "yes"}
        g.new_object("experience", "x", ["tool:Bash", "ok:yes"], d, instance="a")
    unit("shell", [{"id": "insight:a", "g1": ["host", "program"], "lower80": 0.1, "g3": True},
                   {"id": "insight:b", "g1": [], "lower80": 0.1, "g3": False}])
    unit("other", [{"id": "insight:c", "g1": ["context", "skill"], "lower80": 0.1, "g3": False},
                   {"id": "insight:d", "g1": ["error"], "lower80": 0.1, "g3": True}])
    tc = gate.summary(1)["tool_class"]
    assert tc["shell"] == {"pairs": 2, "g1_any": 1, "g1": {"host": 1, "error": 0, "program": 1, "context": 0, "other": 0}, "g3": 1}
    assert tc["other"] == {"pairs": 2, "g1_any": 2, "g1": {"host": 0, "error": 1, "program": 0, "context": 1, "other": 1}, "g3": 1}
    assert tc["unknown"]["pairs"] == 0


def test_the_hold_back_coin_is_drawn_on_the_ungated_eligibility(gd, monkeypatch):
    """PREREG_Z7H §2.3: the hold-back coin stays as it is in both arms — a fully gated action of the gate arm draws it too."""
    _k("web1 has a reverse proxy", ["host:web1.example"])  # G1 only, no evidence → gated at τ 0.5
    monkeypatch.setattr(gate, "STAGE", "randomised")
    monkeypatch.setattr(gate, "TAU", 0.5)
    monkeypatch.setattr(gate, "arm", lambda conv, stage: "gate")
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    import vi_mcp.learning as learning
    monkeypatch.setattr(learning, "EPSILON", 0.0)
    draws = []
    real = random.random
    monkeypatch.setattr(random, "random", lambda: draws.append(1) or 0.99)
    z = _before("ssh web1.example uptime", "c-hold")["zugriff"]
    monkeypatch.setattr(random, "random", real)
    assert z["shown"] == [] and z["gate"]["gated_ids"] and z["gate"]["shown_ids"] == []
    assert draws and z["hold_probability"] == 0.2 and z["held_back"] == []  # the coin was drawn; nothing was there to hold
    assert z["gate"]["tool_class"] == "shell"
