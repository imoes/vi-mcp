"""0.74.0: model-provider failures in the router's labels (vi_mcp/infra_labels.py) — the Z7 review criteria R7.1–8, and the outcome
coverage of the randomized effects (missing outcomes, the read limit)."""
import pytest

from vi_mcp import infra_labels as il
from vi_mcp import learning, metrics
from vi_mcp import memory as g

QUOTA = 'LLMInvocationError: HTTP 402: {"error":{"message":"Insufficient prepaid balance"}}'
CASES = {
    "quota": QUOTA,
    "method": 'LLMInvocationError: HTTP 405: {"detail":"Method Not Allowed"}',
    "server": "LLMInvocationError: HTTP 502: Bad Gateway",
    "timeout": "LLMInvocationError: ReadTimeout: The read operation timed out",
    "connection": "LLMInvocationError: ConnectionError: [Errno 111] Connection refused",
}


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setattr(il, "MODE", "on")
    monkeypatch.setattr(il, "EXCLUDE", ())  # each test names what it leaves out (the shipped default is il.DEFAULT_EXCLUDE)
    yield


def _exp(error, ok=False, instance="a", before=None):
    return g.new_object("experience", f"analyse({{}}) → error: {error or ''}"[:200], ["tool:analyse", "ok:yes" if ok else "ok:no"],
                        {"error": error, "before": before or {"triggers": ["host:web1.example"], "shown": []}}, instance=instance)


def test_classification_by_cause_only():
    for cls, text in CASES.items():
        assert il.classify(text) == cls and il.classify(text.upper()) == cls  # case-insensitive
    assert il.classify(None) == il.classify("  ") == "no_error_text"
    assert il.classify("LLMInvocationError: HTTP 401: Unauthorized") == "auth"
    assert il.classify("LLMInvocationError: something odd") == "provider_other"
    # R7.7: a coding agent's failure that merely names a model endpoint or vendor stays a task failure
    assert il.classify("curl: (22) The requested URL returned error: 502 — POST http://host/v1/chat/completions") == "task"
    assert il.classify("ERROR: Could not install packages: openai 503 Service Unavailable") == "task"
    # R7.8: a refused request (context length, HTTP 400) is never infrastructure — hints lengthen the prompt
    assert il.classify('LLMInvocationError: HTTP 400: {"error":"maximum context length is 32768 tokens"}') == "request"
    assert il.classify("Exit code 1: timed out waiting for the deploy") == "task"  # a timeout without the provider marker


def test_r7_1_listed_classes_are_left_out_and_the_ok_tag_stays(gd, monkeypatch):
    ids = {c: _exp(t).id for c, t in CASES.items()}
    _exp(None, ok=True)
    before = {o for _f, _y, o, _w in learning.weighted_observations()}
    assert set(ids.values()) <= before  # EXCLUDE empty: classified and counted, nothing left out
    monkeypatch.setattr(il, "EXCLUDE", tuple(CASES))
    after = {o for _f, _y, o, _w in learning.weighted_observations()}
    assert not (set(ids.values()) & after)
    for oid in ids.values():
        assert "ok:no" in g.load(oid).hashtags  # the experience and its tag are unchanged (R3)


def test_r7_2_a_real_task_failure_of_the_same_instance_stays(gd, monkeypatch):
    monkeypatch.setattr(il, "EXCLUDE", tuple(CASES))
    real = _exp("no valid finding after 12 steps")
    request = _exp('LLMInvocationError: HTTP 400: {"error":"context_length_exceeded"}')
    infra = _exp(QUOTA)
    kept = {o for _f, _y, o, _w in learning.weighted_observations()}
    assert real.id in kept and request.id in kept and infra.id not in kept


def test_r7_3_counts_are_visible_per_class_and_instance(gd, monkeypatch):
    monkeypatch.setattr(il, "EXCLUDE", ("quota",))
    _exp(QUOTA, instance="a"), _exp(QUOTA, instance="b"), _exp(CASES["server"], instance="a"), _exp("plain failure")
    learning.weighted_observations()
    c = il.COUNTS
    assert c["rule"] == il.RULE_VERSION and c["excluded"] == 2 and c["observations"] == 4
    assert c["by_class"]["quota"] == {"a": 1, "b": 1} and c["by_class"]["server"] == {"a": 1} and c["by_class"]["task"] == {"a": 1}
    text = "\n".join(il.lines())
    assert "infra-v1" in text and "excluded classes: quota" in text and "2 observation(s) left out of 4" in text and "server (kept, sensitivity class): 1" in text


def test_r7_4_champion_and_challenger_see_the_same_set(gd, monkeypatch):
    monkeypatch.setattr(il, "EXCLUDE", ("quota",))
    _exp(QUOTA), _exp("plain failure"), _exp(None, ok=True)
    # every consumer (train, champion comparison on its holdout, weight writer, feature writer) reads weighted_observations
    assert [o for _f, _y, o in learning.observations()] == [o for _f, _y, o, _w in learning.weighted_observations()]


def test_r7_5_a_treatment_dependent_class_is_flagged():
    rows = []
    for i in range(60000):  # timeouts four times as often when hints are shown; quota equal in both arms
        shown = i % 2 == 0
        cls = "quota" if i % 25 in (3, 4) else "timeout" if (shown and i % 10 == 0) or (not shown and i % 40 == 1) else "task"
        rows.append((cls, {"held_back": not shown}))
    r = il.arm_check(rows)
    assert not r["classes"]["timeout"]["passed"] and "timeout" not in r["may_exclude"]
    assert r["classes"]["timeout"]["randomisations"]["held_back"]["equivalent"] is False
    assert r["classes"]["quota"]["randomisations"]["held_back"]["equivalent"] is True
    assert r["classes"]["connection"]["state"].startswith("absent") and "connection" not in r["may_exclude"]  # never seen: not passed


def test_the_arm_check_stratifies_by_the_randomisation_parameter():
    """Simpson: the share is equal within each hold probability, but the outage fell into the period with the higher probability —
    unstratified the arms differ, stratified they do not."""
    rows = []
    for p, n, quota in ((0.05, 40000, 0.0), (0.2, 40000, 0.3)):
        for i in range(n):
            held = (i % 100) < p * 100
            rows.append(("quota" if (i % 1000) < quota * 1000 else "task", {"held_back": held, "hold_probability": p}, ("a", "t")))
    r = il.arm_check(rows)["classes"]["quota"]["randomisations"]["held_back"]
    lo, hi = r["unstratified"]["interval"]
    assert lo > 0.01  # the pooled comparison sees a difference that is the period, not the treatment
    assert r["stratified"]["strata"] == 2 and abs(r["stratified"]["difference"]) < 0.005


def test_r7_6_off_trains_exactly_as_before(gd, monkeypatch):
    for t in CASES.values():
        _exp(t)
    _exp("plain failure"), _exp(None, ok=True)
    monkeypatch.setattr(il, "MODE", "off")
    monkeypatch.setattr(il, "EXCLUDE", tuple(CASES))  # even with classes named: off leaves nothing out
    off = learning.weighted_observations()
    monkeypatch.setattr(il, "MODE", "on")
    monkeypatch.setattr(il, "EXCLUDE", ())
    on_empty = learning.weighted_observations()
    assert off == on_empty and len(off) == 7


def test_outcome_coverage_counts_what_the_effects_never_see(gd):
    for held in (True, False):
        for ok in (True, False, None):
            o = g.new_object("experience", "x", ["tool:t"] + ([] if ok is None else ["ok:yes" if ok else "ok:no"]),
                             {"before": {"hold_probability": 0.2, "held_back": held, "shown": []}}, instance="a")
            assert o
    c = metrics.outcome_coverage()
    assert (c["held_back_with"], c["held_back_without"], c["shown_with"], c["shown_without"]) == (2, 1, 2, 1)
    assert c["with_outcome"] == 4 and c["limit"] == metrics.OUTCOME_LIMIT and not c["truncated"]
    assert "held back 2 with / 1 without an outcome" in metrics.coverage_line(c) and "EXCEEDED" not in metrics.coverage_line(c)
    assert "EXCEEDED" in metrics.coverage_line({**c, "with_outcome": 60000, "truncated": True})


def test_the_effects_report_the_unfiltered_value_beside_the_filtered_one(gd, monkeypatch):
    for i in range(400):
        _exp(QUOTA if i % 4 == 0 else ("x" if i % 3 else None), ok=i % 3 == 0 and i % 4,
             before={"hold_probability": 0.2, "held_back": i % 5 == 0, "shown": []})
    plain = metrics.holdback_effect()
    assert "mit_infra_filter" not in plain  # nothing excluded: one value
    monkeypatch.setattr(il, "EXCLUDE", ("quota",))
    both = metrics.holdback_effect()
    # the user's decision 01.12.2026: unfiltered is the primary (intention to treat), the filtered value secondary
    assert both["gezeigt"] + both["zurueckgehalten"] == plain["gezeigt"] + plain["zurueckgehalten"]
    assert "secondary, without the provider failures left out of training (quota)" in both["urteil"]
    assert both["mit_infra_filter"]["gezeigt"] + both["mit_infra_filter"]["zurueckgehalten"] < both["gezeigt"] + both["zurueckgehalten"]


def test_the_effects_read_every_outcome_not_a_ranked_cut(gd, monkeypatch):
    """Before 0.74.0 the effects read g.recall(..., limit=50000), ranked: a production copy had 59,724 outcome-tagged actions in 30 days
    (01.12.2026). Now the window is read whole; the limit holds only for a viewer-limited call, and the coverage line says so."""
    for i in range(400):
        _exp(None if i % 3 else "x", ok=bool(i % 3), before={"hold_probability": 0.2, "held_back": i % 5 == 0, "shown": []})
    monkeypatch.setattr(metrics, "OUTCOME_LIMIT", 50)
    r = metrics.holdback_effect()
    assert r["gezeigt"] + r["zurueckgehalten"] == 400
    c = metrics.outcome_coverage()
    assert c["truncated"] and "EXCEEDED for such a call" in metrics.coverage_line(c)


def test_declared_shapes_per_instance(gd):
    from vi_mcp import intuition
    for inst, used in (("a", []), ("a", ["h1", "h2"]), ("b", ["h1"]), ("b", ["zz"])):
        o = g.new_object("experience", "x", ["tool:t", "ok:yes"], {"before": {"shown": ["h1", "h2"]}}, instance=inst)
        intuition.declare_used(o, used, True, label=False)
    d = metrics.declared_shapes()
    assert d["a"] == {"actions": 2, "none": 1, "all": 1, "mixed": 0, "used_pairs": 2, "ignored_ids": 0}
    assert d["b"] == {"actions": 2, "none": 1, "all": 0, "mixed": 1, "used_pairs": 1, "ignored_ids": 1}
    assert "4 actions — none used 2, all 1, mixed 1; 3 used pairs" in metrics.declared_line(d)
