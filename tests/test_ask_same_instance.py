"""Questions between conversations of ONE instance (Unreleased): every Claude Code session of a machine uses the instance claude-code,
so vi_ask to the own instance reaches its other conversations; never the asking one, answers go back to it. A Claude Code session is
two conversations (the agent's MCP client and its hook); the hook's announcement of the agent's call pairs them (session.py)."""
import pytest

from vi_mcp import intuition, questions, session, tools
from vi_mcp import memory as g

I = "claude-code"


@pytest.fixture(autouse=True)
def _fresh_pairing():
    for d in (session._announced, session._agent_of, session._hook_of):
        d.clear()
    session._announcers.clear()
    session.pairing_counts.update({k: 0 for k in session.pairing_counts})
    yield


def call(s, name, args=None):
    with session.on_behalf(s):
        return tools.call_tool(name, args or {}, s.instance, True)


def hints(s):
    with session.on_behalf(s):
        return intuition.before("Bash", {"command": "true"}, s.instance)["hinweise"]


def asked(s):
    return [h for h in hints(s) if h.startswith("Question from")]


def answered(s):
    return [h for h in hints(s) if h.startswith("Answer from")]


def _qid(reply: str) -> str:
    return reply.split()[1]


ASK = {"to": I, "text": "Which session is changing vi_mcp/questions.py right now?", "source": "two sessions in one repository"}


def test_two_conversations_ask_deliver_answer_and_back(gd):
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    r = call(a, "vi_ask", ASK)
    qid = _qid(r)
    assert f"from conversation {a.serial}" in r and "other conversations of this instance" in r
    d = g.load(qid).data
    assert d["from_conversation"] == a.serial and d["to"] == I and d["zugestellt_gespraeche"] == []
    assert not asked(a)  # never to the asker
    got = asked(b)
    assert len(got) == 1 and f"Question from {I}#{a.serial}" in got[0] and qid in got[0]
    assert not asked(b)  # once per conversation
    with pytest.raises(tools.Rejected, match="your own question"):
        call(a, "vi_answer", {"id": qid, "text": "I answer myself here", "evidence": "nothing at all"})
    call(b, "vi_answer", {"id": qid, "text": "This one, on branch ask-same-instance", "evidence": "git worktree list"})
    assert not answered(b)  # the answer goes back to the asker only
    back = answered(a)
    assert len(back) == 1 and f"Answer from {I}#{b.serial}" in back[0] and "ask-same-instance" in back[0]
    assert not answered(a)


def test_the_hook_of_the_asker_never_gets_its_own_question(gd):
    a, a_hook = session.begin(I, "claude-code 1"), session.begin(I, "claude-code-hook 1")
    b, b_hook = session.begin(I, "claude-code 1"), session.begin(I, "claude-code-hook 1")
    call(a_hook, "vi_before", {"tool": "vi_ask", "args": ASK})  # the hook announces the agent's call …
    qid = _qid(call(a, "vi_ask", ASK))  # … and the agent's own call pairs both
    assert session.canonical(a_hook.serial) == a.serial and g.load_keyed("conversation", a.serial).data["partner"] == a_hook.serial
    assert not asked(a_hook)  # the asker's hook stands for the asker
    assert qid in asked(b_hook)[0]
    ans = {"id": qid, "text": "Session b holds the file open in its worktree", "evidence": "lsof on the file"}
    call(b_hook, "vi_before", {"tool": "vi_answer", "args": ans})
    call(b, "vi_answer", ans)
    assert g.load(qid).data["answers"][0]["conversation"] == b.serial
    assert not asked(b)  # b was shown it through its hook before the pairing: shown
    assert any("lsof" in h for h in answered(a_hook))  # the answer reaches the asker through its hook


def test_one_conversation_can_be_targeted(gd):
    a, b, c = (session.begin(I, "claude-code 1") for _ in range(3))
    qid = _qid(call(a, "vi_ask", {**ASK, "to": f"{I}#{c.serial}"}))
    assert g.load(qid).data["to_conversation"] == c.serial
    assert not asked(b) and not asked(a)
    assert len(asked(c)) == 1
    with pytest.raises(tools.Rejected, match="not to this one"):
        call(b, "vi_answer", {"id": qid, "text": "b answers although c was asked", "evidence": "none given here"})
    call(c, "vi_answer", {"id": qid, "text": "c answers as it was asked to", "evidence": "the question named c"})
    assert answered(a)
    with pytest.raises(tools.Rejected, match="own conversation"):
        call(a, "vi_ask", {**ASK, "to": f"{I}#{a.serial}"})
    with pytest.raises(tools.Rejected, match="serial number"):
        call(a, "vi_ask", {**ASK, "to": f"{I}#abc"})
    with pytest.raises(tools.Rejected, match="serial number"):
        call(a, "vi_ask", {**ASK, "to": f"alle#{c.serial}"})


def test_a_different_instance_is_unchanged(gd):
    a = session.begin("a", "claude-code 1")
    b1, b2 = session.begin("b", "claude-code 1"), session.begin("b", "claude-code 1")
    qid = _qid(call(a, "vi_ask", {**ASK, "to": "b"}))
    assert "zugestellt_gespraeche" not in g.load(qid).data
    assert len(asked(b1)) == 1 and not asked(b2)  # once per instance, as before
    call(b2, "vi_answer", {"id": qid, "text": "answered from the other conversation of b", "evidence": "same instance b"})
    assert answered(a)


def test_an_answer_to_an_ended_conversation_is_not_lost(gd):
    a, b, a2 = (session.begin(I, "claude-code 1") for _ in range(3))
    qid = _qid(call(a, "vi_ask", ASK))
    session.finish(a.id)
    call(b, "vi_answer", {"id": qid, "text": "answer after the asker has gone", "evidence": "session a finished"})
    got = answered(a2)
    assert got and f"asking conversation {a.serial} has ended" in got[0]


def test_vi_questions_shows_both_sides_and_the_own_conversation(gd):
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    qid = _qid(call(a, "vi_ask", ASK))
    la, lb = call(a, "vi_questions"), call(b, "vi_questions")
    assert f"This conversation: {I}#{a.serial}" in la and f'vi_ask(to="{I}#{a.serial}")' in la
    assert "Questions to" in la and f"Own questions: 1" in la and qid in la.split("Own questions")[1]
    assert qid in lb.split("Own questions")[0] and "Own questions: 0" in lb  # to b, not b's own
    assert f"from {I}#{a.serial}" in call(b, "vi_questions", {"id": qid})


def test_a_question_without_a_conversation_to_the_own_instance_is_refused(gd):
    with pytest.raises(ValueError, match="needs a conversation"):
        questions.ask(I, I, "a question from no conversation at all", [], "")


def test_two_hooks_announcing_the_same_call_pair_nothing(gd):
    a, h1, h2 = session.begin(I, "claude-code 1"), session.begin(I, "claude-code-hook 1"), session.begin(I, "claude-code-hook 1")
    for h in (h1, h2):
        call(h, "vi_before", {"tool": "vi_recall", "args": {"filter": "host:web1"}})
    call(a, "vi_recall", {"filter": "host:web1"})
    assert session.pairing_of(a.serial) is None and session.pairing_counts["mehrdeutig"] == 1
    assert session.fingerprint("vi_ask", {"text": "x" * 3000}) == session.fingerprint("vi_ask", {"text": "x" * 2000})  # the hook cuts


def test_one_session_with_two_agent_conversations_is_one_recipient(gd):
    """0.82.2 (production 10.12.2026): a Claude Code session held two MCP conversations to vi-mcp; only the first was paired with
    its hook, so questions to the second were never delivered and could not be answered from it."""
    a1, a2, ah = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1"), session.begin(I, "claude-code-hook 1")
    b = session.begin(I, "claude-code 1")
    call(ah, "vi_before", {"tool": "vi_recall", "args": {"filter": "host:web1"}})
    call(a1, "vi_recall", {"filter": "host:web1"})
    call(ah, "vi_before", {"tool": "vi_recall", "args": {"filter": "host:web2"}})
    call(a2, "vi_recall", {"filter": "host:web2"})
    assert session.root(a1.serial) == session.root(a2.serial) == ah.serial and session.pairing_counts["weitere_verbindung"] == 1
    assert session.same_session(a1.serial, a2.serial) and not session.same_session(a1.serial, b.serial)
    assert g.load_keyed("conversation", ah.serial).data["partner"] == a1.serial
    assert g.load_keyed("conversation", ah.serial).data["further_agents"] == [a2.serial]
    qid = _qid(call(b, "vi_ask", {**ASK, "to": f"{I}#{a2.serial}"}))
    got = asked(ah)  # the session's hook shows a question to its second conversation
    assert len(got) == 1 and qid in got[0]
    assert not asked(ah)  # once
    ans = {"id": qid, "text": "The first conversation of that session answers it", "evidence": "same session, other MCP conversation"}
    call(a1, "vi_answer", ans)  # either conversation of the session may answer
    assert any("first conversation" in h for h in answered(b))
    with pytest.raises(tools.Rejected, match="your own question"):  # and the session never answers its own question
        q2 = _qid(call(a1, "vi_ask", ASK))
        call(a2, "vi_answer", {"id": q2, "text": "a2 answers what a1 asked", "evidence": "same session"})


def test_an_announcement_pairs_one_call_only(gd):
    a, c, ah = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1"), session.begin(I, "claude-code-hook 1")
    call(ah, "vi_before", {"tool": "vi_recall", "args": {"filter": "host:web1"}})
    call(a, "vi_recall", {"filter": "host:web1"})
    call(c, "vi_recall", {"filter": "host:web1"})  # another session's agent sends the same call: the announcement is used up
    assert session.root(a.serial) == ah.serial and session.root(c.serial) is None
    call(ah, "vi_before", {"tool": "vi_recall", "args": {"filter": "host:web3"}})
    call(a, "vi_recall", {"filter": "host:web3"})  # the paired agent's own call uses up its announcement too …
    call(c, "vi_recall", {"filter": "host:web3"})  # … so c cannot join the session with it
    assert session.root(c.serial) is None


def test_a_question_to_an_unpaired_conversation_is_named(gd):
    a, c = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    r = call(a, "vi_ask", {**ASK, "to": f"{I}#{c.serial}"})
    assert f"no hook is paired with conversation {c.serial}" in r
    assert f"no hook is paired with conversation {c.serial}" in call(a, "vi_questions")


def prompt(s, text="what is open for me?"):
    with session.on_behalf(s):
        return intuition.prompt_hints(text, s.instance, [])["hinweise"]


def test_a_question_comes_with_the_prompt_too_and_only_once(gd):
    """0.83.0: a session whose turn holds only vi_* calls never sent vi_before, so a question waited until a non-VI action."""
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    qid = _qid(call(a, "vi_ask", ASK))
    got = [h for h in prompt(b) if h.startswith("Question from")]
    assert len(got) == 1 and qid in got[0]
    assert not asked(b) and not [h for h in prompt(b) if h.startswith("Question from")]  # shown once, in either place
    call(b, "vi_answer", {"id": qid, "text": "b answers right after its prompt", "evidence": "prompt context"})
    assert any("right after its prompt" in h for h in prompt(a))  # the answer, too, comes with the asker's next prompt


def test_a_session_names_itself_and_is_asked_by_name_across_restarts(gd):
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    out = call(b, "vi_questions", {"alias": "coordinator"})
    assert f"{I}@coordinator now names this session" in out and f"Stable across restarts: {I}@coordinator" in out
    with pytest.raises(tools.Rejected, match="unknown alias"):
        call(a, "vi_ask", {**ASK, "to": f"{I}@nobody"})
    qid = _qid(call(a, "vi_ask", {**ASK, "to": f"{I}@coordinator"}))
    assert g.load(qid).data["to_alias"] == "coordinator"
    with pytest.raises(tools.Rejected, match="held by the open conversation"):
        call(a, "vi_questions", {"alias": "coordinator"})  # taken by an open session: refused with its holder and the way out
    with pytest.raises(tools.Rejected, match="call vi_recall once on each"):
        call(a, "vi_questions", {"alias": "coordinator"})
    session.finish(b.id)  # a restart: b's conversation ends; the question waits for the name, not for b
    b2 = session.begin(I, "claude-code 1")
    assert not asked(b2)
    assert "the question waits until a session claims that alias again" in call(a, "vi_questions")
    out = call(b2, "vi_questions", {"alias": "coordinator"})
    assert "taken over from the conversation" in out and "ended" in out
    got = asked(b2)
    assert len(got) == 1 and qid in got[0]
    c = session.begin(I, "claude-code 1")
    with pytest.raises(tools.Rejected, match="does not hold that alias"):
        call(c, "vi_answer", {"id": qid, "text": "c answers in place of the coordinator", "evidence": "none given"})
    call(b2, "vi_answer", {"id": qid, "text": "The coordinator answers after the restart", "evidence": "alias coordinator"})
    assert any("after the restart" in h for h in answered(a))
    assert "released: coordinator" in call(b2, "vi_questions", {"alias": "none"})
    with pytest.raises(tools.Rejected, match="2–31 characters"):
        call(b2, "vi_questions", {"alias": "Bad Name"})


def test_an_idle_holder_gives_its_alias_up(gd, monkeypatch):
    """0.83.1: a session's other, unpaired connection could not re-claim its own alias for up to 4 h. A holder idle for
    ALIAS_IDLE_S gives it up; a busy holder keeps it."""
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    call(a, "vi_questions", {"alias": "z17"})
    with pytest.raises(tools.Rejected, match="last request 0 s ago"):
        call(b, "vi_questions", {"alias": "z17"})
    monkeypatch.setattr(questions, "ALIAS_IDLE_S", 0)
    out = call(b, "vi_questions", {"alias": "z17"})
    assert f"taken over from the conversation {I}#{a.serial}: no request for 0 min" in out
    assert questions.alias_holder(I, "z17")[0] == b.serial


def test_a_question_to_an_ended_conversation_reaches_the_successor(gd):
    """0.83.2 (measured 15.12.2026): four questions to ended conversations stayed open for days — unlisted for the successor session,
    and vi_answer refused it. Once the target has ended, any conversation of the instance sees, lists and answers it."""
    a, c, succ = (session.begin(I, "claude-code 1") for _ in range(3))
    qid = _qid(call(a, "vi_ask", {**ASK, "to": f"{I}#{c.serial}"}))
    assert not asked(succ) and qid not in call(succ, "vi_questions").split("Own questions")[0]  # c is still open: only c
    with pytest.raises(tools.Rejected, match="once that conversation has ended"):
        call(succ, "vi_answer", {"id": qid, "text": "the successor answers too early", "evidence": "c still open"})
    session.finish(c.id)
    got = asked(succ)
    assert len(got) == 1 and qid in got[0] and f"ended conversation {I}#{c.serial}" in got[0]
    assert not asked(succ)  # once per conversation, as before
    assert qid in call(succ, "vi_questions").split("Own questions")[0]
    call(succ, "vi_answer", {"id": qid, "text": "the successor answers for the ended one", "evidence": "session c finished"})
    assert g.load(qid).data["state"] == "answered"
    assert answered(a)  # the answer goes back to the asker as always
    later = session.begin(I, "claude-code 1")
    assert not asked(later)  # answered: not shown to anyone else
    assert not asked(a)  # never to the asker


def test_an_answered_question_to_an_ended_conversation_stays_quiet(gd):
    a, c, other = (session.begin(I, "claude-code 1") for _ in range(3))
    qid = _qid(call(a, "vi_ask", {**ASK, "to": f"{I}#{c.serial}"}))
    call(c, "vi_answer", {"id": qid, "text": "c answers while it is open", "evidence": "the question named c"})
    session.finish(c.id)
    assert not asked(other) and qid not in call(other, "vi_questions").split("Own questions")[0]


def test_an_answered_alias_question_is_not_asked_again_after_a_takeover(gd):
    """0.87.0: a new conversation that takes over an alias is not shown the alias's answered questions as new (26.12.2026: 63 were)."""
    old = session.begin(I, "claude-code 1")
    call(old, "vi_questions", {"alias": "coordinator"})
    codex = session.begin("codex", "codex 1")
    qid = _qid(call(codex, "vi_ask", {"to": f"{I}@coordinator", "text": "Is the design note committed yet?", "source": "t"}))
    assert [x["id"] for x in questions.pending(I, old.serial) if x["kind"] == "question"] == [qid]
    call(old, "vi_answer", {"id": qid, "text": "Yes, on branch vi-wake, locally", "evidence": "git log -1"})
    session.finish(old.id, "ended")
    new = session.begin(I, "claude-code 1")
    call(new, "vi_questions", {"alias": "coordinator"})
    assert not [x for x in questions.pending(I, new.serial) if x["kind"] == "question"]


def test_an_answered_question_to_the_own_instance_is_not_asked_again(gd):
    a, b = session.begin(I, "claude-code 1"), session.begin(I, "claude-code 1")
    qid = _qid(call(a, "vi_ask", ASK))
    call(b, "vi_answer", {"id": qid, "text": "This one, on branch ask-same-instance", "evidence": "git worktree list"})
    c = session.begin(I, "claude-code 1")  # a conversation that started after the answer
    assert not asked(c)
