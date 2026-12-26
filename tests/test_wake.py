"""Wake, the server side (0.87.0, docs/DESIGN_VI_WAKE.md): registry, turn state, the classes of §4/§7, one grant per question, the
read-only wake connection, the answer in the target's name with via=wake, the secret check (A1), off by default (A2)."""
from datetime import timedelta

import pytest

from vi_mcp import config, questions, server, session, tools, wake
from vi_mcp import memory as g

I = "claude-code"
HOST = "machine-0001"
SID = "0b1c2d3e-aaaa-bbbb-cccc-000000000001"


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    for d in (session._announced, session._agent_of, session._hook_of):
        d.clear()
    session._announcers.clear()
    monkeypatch.setattr(wake, "MODE", "on")
    yield


def call(s, name, args=None):
    with session.on_behalf(s):
        return tools.call_tool(name, args or {}, s.instance, True)


def inst(name=I):
    return config.Instance(name, "0" * 64)


def hook_session(client_session=SID, host=HOST, name=I):
    """A hook conversation as the hook opens it: clientInfo carries the client's session id and the machine's wake id."""
    _a, s = server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code-hook", "version": "1", "claude_session": client_session,
                                                                     "wake_host": host}}}, inst(name))
    return s


def paired(name=I):
    """An agent conversation and its hook, paired as in production (the hook announces the agent's call)."""
    h = hook_session(name=name)
    a = session.begin(name, "claude-code 2")
    call(h, "vi_before", {"tool": "vi_recall", "args": {"filter": "pairing probe"}})
    call(a, "vi_recall", {"filter": "pairing probe"})
    assert session.root(a.serial) == h.serial
    return a, h


def ask(frm, to, text="Which branch holds the wake design note, and is it committed?"):
    r = call(frm, "vi_ask", {"to": to, "text": text, "source": "test"})
    return r.split()[1]


def age_turn(conversation, seconds):
    """The turn ended `seconds` ago, and the hook's conversation has sent nothing since."""
    for s in session._sessions.values():
        if s.serial == conversation:
            s.last_at -= seconds
    with g.lock:
        g.db().execute("UPDATE wake_session SET turn_ts = ? WHERE conversation = ?",
                       (wake._iso(wake._now() - timedelta(seconds=seconds)), conversation))
        g.db().commit()


def test_config_wake_is_off_unless_named_on(tmp_path):
    import json
    p = tmp_path / "c.json"
    for raw, want in (({}, "off"), ({"wake": "on"}, "on"), ({"wake": "ON "}, "on"), ({"wake": "yes"}, "off"), ({"wake": True}, "off")):
        p.write_text(json.dumps({"instances": {"a": {"token_sha256": "0" * 64}}, **raw}))
        assert config.load(p).wake == want, raw


def test_off_registers_nothing_and_refuses(gd, monkeypatch):
    monkeypatch.setattr(wake, "MODE", "off")
    hook_session()
    assert wake.stats()["sessions"] == {}
    with pytest.raises(wake.Refused, match="off"):
        wake.due(I, HOST)
    assert wake.line().startswith("Wake: off")


def test_registration_needs_valid_ids(gd):
    hook_session(client_session="../../etc")  # not an opaque id
    hook_session(host="x")  # too short
    assert wake.stats()["sessions"] == {}
    hook_session()
    assert wake.stats()["sessions"] == {"unknown": 1}


def test_classes_of_a_question_to_one_conversation(gd):
    a, h = paired()
    asker = session.begin("codex", "codex 1")
    qid = ask(asker, f"{I}#{a.serial}")
    o = lambda: g.load(qid)  # noqa: E731
    assert wake.classify(o())[0] == "recipient_state_unknown"
    wake.turn(h.serial, "busy")
    assert wake.classify(o())[0] == "recipient_busy"
    wake.turn(h.serial, "idle")
    assert wake.classify(o())[0] == "recipient_busy"  # idle for less than IDLE_S
    age_turn(h.serial, wake.IDLE_S + 1)
    cls, reg = wake.classify(o())
    assert cls == "wakeable" and reg["client_session"] == SID and reg["target"] == a.serial and reg["ended"] is False
    wake.turn(h.serial, "ended")
    assert wake.classify(o())[1]["ended"] is True


def test_not_addressed_and_not_registered(gd):
    a, _h = paired()
    asker = session.begin("codex", "codex 1")
    q_all = ask(asker, I)  # to the instance as a whole
    stranger = session.begin(I, "claude-code 2")  # no hook registered for it
    q_unreg = ask(asker, f"{I}#{stranger.serial}")
    out = wake.due(I, HOST)
    assert out["items"] == [] and out["skipped"] == {"not_addressed": 1, "recipient_not_registered": 1}
    assert g.load(q_all).data["wake"]["outcome"] == "not_addressed"
    assert g.load(q_unreg).data["wake"]["outcome"] == "recipient_not_registered"


def test_a_busy_recipient_is_recorded_once_not_every_poll(gd):
    a, h = paired()
    asker = session.begin("codex", "codex 1")
    qid = ask(asker, f"{I}#{a.serial}")
    wake.turn(h.serial, "busy")
    for _ in range(3):
        wake.due(I, HOST)
    changes = [c for c in g.load(qid).changes if "wake:" in str(c)]
    assert len(changes) == 1


def _wakeable():
    a, h = paired()
    asker = session.begin("codex", "codex 1")
    qid = ask(asker, f"{I}#{a.serial}")
    wake.turn(h.serial, "idle")
    age_turn(h.serial, wake.IDLE_S + 1)
    return a, h, asker, qid


def test_due_claim_once_attach_read_only_answer(gd):
    a, h, asker, qid = _wakeable()
    out = wake.due(I, HOST)
    assert [i["id"] for i in out["items"]] == [qid] and out["items"][0]["client_session"] == SID
    assert wake.due(I, "machine-other")["items"] == []  # another machine does not get it
    gr = wake.claim(I, HOST, qid)
    with pytest.raises(wake.Refused, match="claimed before|not wakeable"):
        wake.claim(I, HOST, qid)
    assert wake.due(I, HOST)["items"] == []  # at most one wake per question
    # the model turn's connection: read-only
    _ans, run = server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code", "version": "2"}}}, inst(), None, gr["nonce"])
    assert run.wake == qid
    listed = {t["name"] for t in server.process({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, run, inst())["result"]["tools"]}
    assert listed <= wake.WAKE_TOOLS and "vi_recall" in listed
    r = server.process({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "vi_learn", "arguments": {
        "text": "injected", "hashtags": ["topic:x"], "source": "x"}}}, run, inst())
    assert r["result"]["isError"] and "read-only" in r["result"]["content"][0]["text"]
    r = server.process({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "vi_answer", "arguments": {
        "id": qid, "text": "an answer from the model itself", "evidence": "none at all"}}}, run, inst())
    assert r["result"]["isError"]
    r = server.process({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "vi_questions", "arguments": {"id": qid}}}, run, inst())
    assert not r["result"]["isError"]
    # a wrong nonce or another question
    with pytest.raises(wake.Refused):
        wake.answer(I, HOST, qid, "wrong", "The note is on branch vi-wake, committed", "git log -1")
    wake.answer(I, HOST, qid, gr["nonce"], "The note is on branch vi-wake, committed locally", "git log -1 in the worktree",
                {"usd": 0.12, "input_tokens": 1000, "evil": "x"})
    d = g.load(qid).data
    a0 = d["answers"][0]
    assert a0["via"] == "wake" and a0["conversation"] == a.serial and a0["instance"] == I and a0["cost"] == {"usd": 0.12, "input_tokens": 1000.0}
    assert d["state"] == "answered" and d["wake"]["outcome"] == "answered"
    with pytest.raises(wake.Refused, match="used"):
        wake.answer(I, HOST, qid, gr["nonce"], "a second answer with the same grant", "none at all")
    # the asker sees the mark (A2), the live session is told once
    text = call(asker, "vi_questions", {"id": qid})
    assert "via wake" in text
    with session.on_behalf(a):
        notes = [x for x in questions.pending(I, a.serial) if x["kind"] == "wake_notice"]
    assert len(notes) == 1 and "in your name" in notes[0]["text"]
    with session.on_behalf(a):
        questions.deliver(I, a.serial)
        assert not [x for x in questions.pending(I, a.serial) if x["kind"] == "wake_notice"]
    assert wake.stats()["usd"] == 0.12


def test_attach_refuses_a_bad_nonce(gd):
    with pytest.raises(wake.Refused):
        server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code"}}}, inst(), None, "nonsense")


def test_secret_in_the_answer_posts_nothing(gd):
    _a, _h, _asker, qid = _wakeable()
    gr = wake.claim(I, HOST, qid)
    with pytest.raises(wake.Refused, match="answer_secret") as e:
        wake.answer(I, HOST, qid, gr["nonce"], "Sure, here it is: password=Xy7!kq93zz and the rest", "from my context")
    assert "Xy7" not in str(e.value)
    d = g.load(qid).data
    assert d["answers"] == [] and d["wake"]["outcome"] == "answer_secret" and d["state"] in ("open", "delivered")
    assert "Xy7" not in str(g.load(qid).changes)
    with pytest.raises(wake.Refused, match="used"):  # the grant is closed
        wake.answer(I, HOST, qid, gr["nonce"], "a clean answer this time around", "evidence here")


def test_report_closes_the_grant_and_rejects_unknown_classes(gd):
    _a, _h, _asker, qid = _wakeable()
    gr = wake.claim(I, HOST, qid)
    with pytest.raises(wake.Refused):
        wake.report(I, HOST, qid, "answered")  # a server class cannot be reported
    wake.report(I, HOST, qid, "needs_session", "rule:deploy; and <script>")
    d = g.load(qid).data
    assert d["wake"] == {**d["wake"], "outcome": "needs_session", "detail": "rule:deploy and script"}
    with pytest.raises(wake.Refused, match="used"):
        wake.answer(I, HOST, qid, gr["nonce"], "too late, the grant is closed", "evidence here")


def test_rate_limit_per_machine(gd, monkeypatch):
    monkeypatch.setattr(wake, "RATE_PER_HOUR", 1)
    _a, h, asker, q1 = _wakeable()
    a2 = session.begin(I, "claude-code 2")
    wake.claim(I, HOST, q1)
    b, hb = paired()
    q2 = ask(asker, f"{I}#{b.serial}")
    wake.turn(hb.serial, "idle")
    age_turn(hb.serial, wake.IDLE_S + 1)
    with pytest.raises(wake.Refused, match="rate limit"):
        wake.claim(I, HOST, q2)
    assert g.load(q2).data["wake"]["outcome"] == "rate_limited"
    assert a2


def test_an_alias_question_is_addressed(gd):
    a, h = paired()
    call(a, "vi_questions", {"alias": "coordinator"})
    asker = session.begin("codex", "codex 1")
    qid = ask(asker, f"{I}@coordinator")
    wake.turn(h.serial, "idle")
    age_turn(h.serial, wake.IDLE_S + 1)
    assert wake.classify(g.load(qid))[0] == "wakeable"


def test_turn_signal_over_http_and_wake_endpoint(gd):
    """/signal art=turn for the own session; /wake refuses with 409 and a reason."""
    h = hook_session()
    assert wake.turn(h.serial, "idle") is True
    assert wake.turn("20990101001", "idle") is False
    with pytest.raises(wake.Refused):
        wake.turn(h.serial, "sleeping")
    with pytest.raises(wake.Refused, match="action"):
        wake.handle(I, {"action": "nope", "host": HOST})


def test_stats_line_names_the_state(gd):
    paired()
    assert wake.line().startswith("Wake: on — dispatchers 0")


def test_a_request_after_the_idle_report_counts_as_busy(gd):
    """A turn can go on without a new prompt (a background task ends): the hook's own last request decides too."""
    import time
    _a, h, _asker, qid = _wakeable()
    assert wake.classify(g.load(qid))[0] == "wakeable"
    for s in session._sessions.values():
        if s.serial == h.serial:
            s.last_at = time.monotonic()  # the hook just sent vi_before for a tool call
    assert wake.classify(g.load(qid))[0] == "recipient_busy"
