"""PREREG_FEEDBACK_DISTILLATION §1–§2 (FROZEN 2026-12-06): the teacher's grading through vi_feedback, checked by code at feedback time,
stored on the action and appended to the feedback log."""
import json
import random

import pytest

from vi_mcp import distill, feedback_log, intuition, session, tools
from vi_mcp import memory as g


@pytest.fixture()
def act(gd, monkeypatch):
    feedback_log._ready["db"] = None
    feedback_log.enable()
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.0)
    import vi_mcp.learning as learning
    monkeypatch.setattr(learning, "EPSILON", 0.0)
    hints = [g.new_object("insight", f"nginx note {i} for web1", ["host:web1.example", "topic:nginx"], {"source": "t"}, instance="b")
             for i in range(8)]
    s = session.begin("a", "conv-d")
    with session.on_behalf(s):
        v = intuition.before("Bash", {"command": 'ssh web1.example "nginx -t"'}, "a", False, [], "0123456789abcdef")
        r = intuition.after("Bash", {"command": 'ssh web1.example "nginx -t"'}, True, 5, None, "x", v["vorher_id"], "a")
    yield v, r, hints
    feedback_log.disable()


def test_grades_only_for_shown_hints_and_valid_values(act):
    v, r, hints = act
    shown = v["zugriff"]["shown"]
    unshown = next(h.id for h in hints if h.id not in shown)
    res = distill.grade("a", v["vorher_id"], {shown[0]: 3, shown[1]: 0, unshown: 2, shown[2]: 7}, [], [])
    assert res["state"] == "stored" and res["graded"] == 2
    assert res["rejected"] == {"not shown": 1, "grade not 0..3": 1}
    d = g.load(r["erfahrung"]).data["distilled"]
    assert d["grades"] == {shown[0]: 3, shown[1]: 0} and d["positions"] == {shown[0]: 0, shown[1]: 1} and d["schema"] == distill.SCHEMA


def test_reasons_are_parsed_by_the_notation_and_checked_against_the_vocabulary(act):
    v, _r, hints = act
    shown = v["zugriff"]["shown"]
    unshown = next(h.id for h in hints if h.id not in shown)
    res = distill.grade("a", v["vorher_id"], {shown[0]: 2}, ["topic:nginx"], [
        f'useful("{shown[0]}", host_match)', f'not_useful("{shown[1]}", outdated)', "missing(0)",
        f'useful("{shown[0]}", because_i_say_so)', f'useful("{unshown}", fact)', "missing(3)", "useful(H, fact) <= q(H)", "this is ( not clingo"])
    d = g.load(_r["erfahrung"]).data["distilled"]
    assert d["reasons"] == [f'useful("{shown[0]}",host_match).', f'not_useful("{shown[1]}",outdated).', "missing(0)."]
    assert res["rejected"] == {"reason outside the vocabulary": 1, "not shown": 1, "missing(Q) without that entry": 1,
                               "reason not a vocabulary fact": 1, "reason does not parse": 1}


def test_missing_entries_are_resolved_and_classed(act):
    v, r, hints = act
    z = v["zugriff"]
    unshown_candidate = next(h for h in z["offer"] if h not in z["shown"])
    elsewhere = g.new_object("insight", "postgres vacuum on db1", ["host:db1.example", "topic:postgres"], {"source": "t"}, instance="b")
    res = distill.grade("a", v["vorher_id"], {}, [unshown_candidate, elsewhere.id, "insight:doesnotexist", "topic:postgres host:db1.example"], [])
    miss = g.load(r["erfahrung"]).data["distilled"]["missing"]
    classes = [[x["class"] for x in m["ids"]] for m in miss]
    assert classes[0] == ["candidate_unshown"] and classes[1] == ["not_candidate"] and classes[2] == ["unknown_id"]
    assert classes[3] and classes[3][0] == "not_candidate" and res["state"] == "stored"


def test_the_first_grading_wins_and_later_ones_are_counted(act):
    v, r, _h = act
    shown = v["zugriff"]["shown"]
    assert distill.grade("a", v["vorher_id"], {shown[0]: 3}, [], [])["state"] == "stored"
    assert distill.grade("a", v["vorher_id"], {shown[0]: 0}, [], [])["state"] == "already_graded"
    d = g.load(r["erfahrung"]).data["distilled"]
    assert d["grades"] == {shown[0]: 3} and d["later_gradings"] == 1


def test_the_grading_reaches_the_feedback_log_and_the_tool(act):
    v, r, _h = act
    shown = v["zugriff"]["shown"]
    out = tools.call_tool("vi_feedback", {"before_id": v["vorher_id"], "grades": {shown[0]: 2, shown[1]: 0},
                                          "reasons": [f'useful("{shown[0]}", procedure)']}, "a", True)
    assert "stored" in out and "2 grade(s)" in out
    with g.reading() as con:
        rows = con.execute("SELECT payload FROM feedback_event WHERE event = 'distilled' AND experience_id = ?", (r["erfahrung"],)).fetchall()
    assert len(rows) == 1 and json.loads(rows[0][0])["value"]["grades"] == {shown[0]: 2, shown[1]: 0}
    with pytest.raises(tools.Rejected):
        tools.call_tool("vi_feedback", {"grades": {shown[0]: 2}}, "a", True)  # without before_id
