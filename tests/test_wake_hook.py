"""Wake, the hook side (0.87.0): with the machine's opt-in (wake.json) the hook names the wake id at initialize and reports the turn
state over /signal — against a real server on a random port. Without the opt-in it sends neither."""
import json

import pytest

from vi_mcp import memory as g
from vi_mcp import wake

from test_hook import ev, h  # noqa: F401 — fixtures: the hook against a real server
from test_http import srv  # noqa: F401

HOST = "machine-0001"


def turns():
    wake._tables()
    with g.lock:
        return {r[0]: (r[1], r[2]) for r in g.db().execute("SELECT client_session, turn, host FROM wake_session")}


@pytest.fixture()
def on(h, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(wake, "MODE", "on")
    monkeypatch.setenv("VI_MCP_STATUS_DUTY", "0")
    monkeypatch.setenv("VI_MCP_FEEDBACK_NUDGE", "0")
    f = tmp_path / "wake.json"
    f.write_text(json.dumps({"host": HOST}))
    monkeypatch.setattr(h, "WAKE_FILE", f)
    return h


def test_hook_registers_and_reports_the_turn(on):
    on.process(ev("PreToolUse", "cc-wake-0001", tool_name="Glob", tool_input={"pattern": "*"}, tool_use_id="w1"))
    assert turns() == {"cc-wake-0001": (None, HOST)}
    on.process(ev("UserPromptSubmit", "cc-wake-0001", prompt="what next?"))
    assert turns()["cc-wake-0001"][0] == "busy"
    assert on.process(ev("Stop", "cc-wake-0001")) is None
    assert turns()["cc-wake-0001"][0] == "idle"
    on.process(ev("UserPromptSubmit", "cc-wake-0001", prompt="<cross-session-message from=x>hi</cross-session-message>"))
    assert turns()["cc-wake-0001"][0] == "busy"  # a peer's message starts a turn too
    on.process(ev("SessionEnd", "cc-wake-0001", reason="exit"))
    assert turns()["cc-wake-0001"][0] == "ended"


def test_a_held_stop_stays_busy(on, tmp_path, monkeypatch):
    monkeypatch.setattr(on, "report_asked", lambda *a: None)
    monkeypatch.delenv("VI_MCP_FEEDBACK_NUDGE", raising=False)
    on.process(ev("PreToolUse", "cc-wake-0002", tool_name="Glob", tool_input={"pattern": "*"}, tool_use_id="w2"))
    on.process(ev("UserPromptSubmit", "cc-wake-0002", prompt="go"))
    on.note_action("cc-wake-0002", "beef00", "Bash", ["insight:a1"])
    r = on.process(ev("Stop", "cc-wake-0002"))
    assert r and r["decision"] == "block"
    assert turns()["cc-wake-0002"][0] == "busy"


def test_without_the_opt_in_nothing_is_sent(h, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(wake, "MODE", "on")
    monkeypatch.setattr(h, "WAKE_FILE", tmp_path / "missing.json")
    h.process(ev("PreToolUse", "cc-wake-0003", tool_name="Glob", tool_input={"pattern": "*"}, tool_use_id="w3"))
    h.process(ev("UserPromptSubmit", "cc-wake-0003", prompt="go"))
    assert turns() == {}
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"host": "x"}))  # malformed id
    monkeypatch.setattr(h, "WAKE_FILE", bad)
    assert h.wake_host() is None
