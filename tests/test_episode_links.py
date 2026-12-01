"""0.76.0: agent knowledge linked to the episode it was learned in, and a task named by tags (the event-link proposal, A + C).
Found on the production copy of 01.12.2026: 0 conversations paired — the 0.66.0 pairing waited for the hook to announce the agent's vi-mcp
calls, but the hook never announced vi_* calls."""
import json

import pytest

from vi_mcp import intuition, lexicon, session, tools
from vi_mcp import memory as g

ARGS = {"text": "the backup of web1 runs at 02:00", "hashtags": ["host:web1.example.org"], "source": "test fixture of 0.76.0"}


@pytest.fixture(autouse=True)
def _counts(monkeypatch):
    monkeypatch.setattr(session, "pairing_counts", {"gekoppelt": 0, "mehrdeutig": 0, "ohne_ansage": 0, "notiz_fehlt": 0})
    for d in (session._announced, session._agent_of, session._hook_of):
        monkeypatch.setattr(session, d is session._announced and "_announced" or d is session._agent_of and "_agent_of" or "_hook_of", {})
    monkeypatch.setattr(session, "_announcers", set())


def _call(s, name, args):
    with session.on_behalf(s):
        return tools.call_tool(name, args, s.instance, True)


def test_the_hooks_vi_context_announces_the_call_and_the_learned_object_names_its_episode(gd):
    hook, agent = session.begin("a", "claude-code-hook"), session.begin("a", "claude-code 2.1")
    _call(hook, "vi_context", {"tool": "vi_learn", "args": ARGS})
    out = _call(agent, "vi_learn", ARGS)
    oid = out.split()[1]
    assert g.load(oid).data.get("hook_conversation") == hook.serial
    assert session.pairing_of(agent.serial) == hook.serial and session.pairing_counts["gekoppelt"] == 1
    for mine, other in ((agent.serial, hook.serial), (hook.serial, agent.serial)):
        assert g.load(g.keyed_id("conversation", mine)).data.get("partner") == other  # persisted, with its reason


def test_without_an_announcement_nothing_is_guessed_and_it_is_counted(gd):
    agent = session.begin("a", "claude-code 2.1")
    oid = _call(agent, "vi_learn", ARGS).split()[1]
    assert "hook_conversation" not in g.load(oid).data and session.pairing_counts["ohne_ansage"] == 1


def test_two_hooks_announcing_the_same_call_pair_nothing(gd):
    h1, h2, agent = session.begin("a", "hook"), session.begin("a", "hook"), session.begin("a", "claude-code")
    _call(h1, "vi_context", {"tool": "vi_learn", "args": ARGS})
    _call(h2, "vi_context", {"tool": "vi_learn", "args": ARGS})
    oid = _call(agent, "vi_learn", ARGS).split()[1]
    assert "hook_conversation" not in g.load(oid).data and session.pairing_counts["mehrdeutig"] == 1


def test_the_first_prompt_names_its_task_by_known_tags_and_stores_no_prompt_token(gd):
    g.new_object("insight", "web1 runs the shop", ["host:web1.example.org", "topic:backup"], {"source": "t"}, instance="a")
    lexicon._cache.update(at=0.0, db=None, data=None)
    hook = session.begin("a", "claude-code-hook")
    secret = "zebrafoo42"  # a word the memory does not know: it must not be stored anywhere
    with session.on_behalf(hook):
        intuition.prompt_hints(f"why did the backup on web1.example.org fail for {secret} yesterday", "a", [])
    conv = g.load(g.keyed_id("conversation", hook.serial))
    assert "host:web1.example.org" in conv.data.get("task_tags", [])
    assert all(":" in t for t in conv.data["task_tags"])  # tags only, no words
    with g.lock:
        rows = g.db().execute("SELECT id, text, data FROM object").fetchall()
    assert not any(secret in (r[1] or "") or secret in (r[2] or "") for r in rows)  # no raw prompt token in the memory
    with session.on_behalf(hook):  # a later prompt does not change the task
        intuition.prompt_hints("and what about db7.example.org", "a", ["insight:x"])
    assert g.load(g.keyed_id("conversation", hook.serial)).data["task_tags"] == conv.data["task_tags"]


def test_the_stats_line_counts_the_links(gd):
    from vi_mcp import usage_stats
    hook, agent = session.begin("a", "hook"), session.begin("a", "claude-code")
    _call(hook, "vi_context", {"tool": "vi_learn", "args": ARGS})
    _call(agent, "vi_learn", ARGS)
    line = usage_stats._pairing_line(7)
    assert "1 of 1 new knowledge objects carry the hook conversation" in line and "paired 1" in line
