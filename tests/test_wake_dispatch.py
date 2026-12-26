"""Wake, the local dispatcher (0.87.0, docs/DESIGN_VI_WAKE.md) against a real server on a random port, with fake `claude` and `codex`
executables: the fixed rules before any model call, one run per question, nothing secret in argv, the read-only connection of the
run, review/secret/max-turns post nothing, every outcome named."""
import json
import os
import sqlite3
import stat
import sys
import textwrap
from datetime import timedelta

import pytest

from vi_mcp import memory as g
from vi_mcp import session, tools, wake, wake_dispatch

from test_http import srv  # noqa: F401 — fixture: a real server on a random port (instances laptop and fremd)

I, ASKER = "laptop", "fremd"
HOST = "machine-0001"
SID = "0b1c2d3e-aaaa-bbbb-cccc-000000000001"
TOPIC = "[wake]"

FAKE_CLAUDE = r'''
import json, os, sys, urllib.request
argv = sys.argv[1:]
log = os.environ["FAKE_LOG"]
prompt = sys.stdin.read()
cfg = json.load(open(argv[argv.index("--mcp-config") + 1]))["mcpServers"]["vi-mcp"]
seen = {"argv": argv, "prompt_has_question": "QUESTION-MARKER" in prompt, "cwd": os.getcwd()}
# the run's own MCP connection: what the server lets it do
def rpc(body, sid=None):
    h = {**cfg["headers"], "Content-Type": "application/json", "Accept": "application/json"}
    if sid: h["Mcp-Session-Id"] = sid
    try:
        r = urllib.request.urlopen(urllib.request.Request(cfg["url"], json.dumps(body).encode(), h), timeout=10)
        return r.status, r.headers.get("Mcp-Session-Id"), json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, None, {}
st, sid, _ = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "claude-code", "version": "2"}}})
seen["initialize"] = st
if sid:
    _, _, tl = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
    seen["tools"] = sorted(t["name"] for t in tl["result"]["tools"])
    _, _, r = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "vi_learn", "arguments": {"text": "x", "hashtags": ["topic:x"], "source": "x"}}}, sid)
    seen["vi_learn"] = r["result"]["content"][0]["text"]
json.dump(seen, open(log, "w"))
mode = os.environ.get("FAKE_MODE", "reply")
out = {"decision": "reply", "text": "The note is on branch vi-wake, committed locally.", "evidence": "git log -1 in the worktree"}
if mode == "review":
    out = {"decision": "review", "text": "needs the user", "evidence": "-"}
if mode == "secret":
    out = {**out, "text": "Here you are: password=Xy7!kq93zz as asked"}
res = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 2, "total_cost_usd": 0.0123,
       "usage": {"input_tokens": 10, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 500, "output_tokens": 80},
       "structured_output": out}
if mode == "max_turns":
    res = {**res, "subtype": "error_max_turns", "is_error": True}
if mode == "garbage":
    print("not json"); sys.exit(1)
print(json.dumps(res))
'''

FAKE_CODEX = r'''
import json, os, sys
log = os.environ["FAKE_LOG"]
seen = {"argv": sys.argv[1:], "msgs": []}
def out(m): sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line); seen["msgs"].append(m)
    meth = m.get("method")
    if meth == "initialize": out({"id": m["id"], "result": {"userAgent": "fake"}})
    elif meth == "thread/fork": out({"id": m["id"], "result": {"thread": {"id": "fork-1"}}})
    elif meth == "turn/start":
        out({"id": m["id"], "result": {"turn": {"id": "t1"}}})
        out({"id": 99, "method": "item/commandExecution/requestApproval", "params": {}})  # an approval request: must be refused
        out({"method": "thread/tokenUsage/updated", "params": {"threadId": "fork-1", "tokenUsage": {"total": {"inputTokens": 5000, "outputTokens": 70}}}})
        txt = json.dumps({"decision": "reply", "text": "Codex fork: the thread is on branch vi-wake.", "evidence": "git branch --show-current"})
        out({"method": "item/completed", "params": {"threadId": "fork-1", "turnId": "t1", "item": {"type": "agentMessage", "id": "a", "text": txt}}})
        out({"method": "turn/completed", "params": {"threadId": "fork-1", "turn": {"id": "t1", "error": None}}})
    json.dump(seen, open(log, "w"))
'''


def fake(tmp_path, name, body):
    (tmp_path / "bin").mkdir(exist_ok=True)
    p = tmp_path / "bin" / name
    p.write_text(f"#!{sys.executable}\n" + textwrap.dedent(body))
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return str(p)


@pytest.fixture()
def env(srv, tmp_path, monkeypatch):  # noqa: F811
    port, tok, _other = srv
    monkeypatch.setattr(wake, "MODE", "on")
    for d in (session._announced, session._agent_of, session._hook_of):
        d.clear()
    session._announcers.clear()
    state = tmp_path / "state"
    monkeypatch.setattr(wake_dispatch, "STATE", state)
    (tmp_path / "token").write_text(tok)
    home = tmp_path / "claude"
    proj = home / "projects" / "-work"
    proj.mkdir(parents=True)
    work = tmp_path / "work"
    work.mkdir()
    (proj / f"{SID}.jsonl").write_text(json.dumps({"cwd": str(work), "type": "user"}) + "\n" + json.dumps(
        {"type": "assistant", "message": {"usage": {"input_tokens": 3, "cache_read_input_tokens": 40000, "cache_creation_input_tokens": 1000}}}) + "\n")
    log = tmp_path / "fake.json"
    monkeypatch.setenv("FAKE_LOG", str(log))
    conf = {"host": HOST, "server": f"http://127.0.0.1:{port}", "max_context_tokens": 100000,
            "clients": {"claude": {"token_file": str(tmp_path / "token"), "executable": fake(tmp_path, "claude", FAKE_CLAUDE),
                                   "config_dir": str(home), "instance": I}},
            "senders": {I: []}}
    db = wake_dispatch.connect(state)
    return {"conf": conf, "db": db, "log": log, "tmp": tmp_path, "work": work}


def call(s, name, args=None):
    with session.on_behalf(s):
        return tools.call_tool(name, args or {}, s.instance, True)


def idle_question(env, text=f"{TOPIC} QUESTION-MARKER where is the wake design note?", client="claude-code-hook 1", sid=SID):
    """A paired session of `laptop` registered on HOST and idle for long enough; a question from `fremd` to its conversation."""
    from vi_mcp import server, config
    _a, h = server._initialize({"id": 1, "params": {"clientInfo": {"name": client, "version": "1", "claude_session": sid,
                                                                     "wake_host": HOST}}}, config.Instance(I, "0" * 64))
    agent = session.begin(I, "claude-code 2")
    call(h, "vi_before", {"tool": "vi_recall", "args": {"filter": "pair"}})
    call(agent, "vi_recall", {"filter": "pair"})
    asker = session.begin(ASKER, "codex 1")
    qid = call(asker, "vi_ask", {"to": f"{I}#{agent.serial}", "text": text, "source": "t"}).split()[1]
    wake.turn(h.serial, "idle")
    h.last_at -= wake.IDLE_S + 1
    with g.lock:
        g.db().execute("UPDATE wake_session SET turn_ts = ? WHERE conversation = ?",
                       (wake._iso(wake._now() - timedelta(seconds=wake.IDLE_S + 1)), h.serial))
        g.db().commit()
    env["conf"]["senders"][I] = [{"sender": f"{ASKER}#{asker.serial}", "topic": TOPIC}]
    return qid, agent, asker


def test_end_to_end_answer_and_nothing_secret_in_argv(env, monkeypatch):
    qid, agent, asker = idle_question(env)
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"answered": 1}
    d = g.load(qid).data
    a = d["answers"][0]
    assert a["via"] == "wake" and a["conversation"] == agent.serial and "vi-wake" in a["text"] and a["cost"]["usd"] == 0.0123
    seen = json.loads(env["log"].read_text())
    argv = " ".join(seen["argv"])
    tok = (env["tmp"] / "token").read_text()
    assert tok not in argv and "QUESTION-MARKER" not in argv and seen["prompt_has_question"]
    assert "--fork-session" in seen["argv"] and "--restricted" in seen["argv"] and seen["argv"][seen["argv"].index("--tools") + 1] == ""
    assert seen["argv"][seen["argv"].index("--max-turns") + 1] == "12" and "--max-budget-usd" not in seen["argv"]
    assert seen["cwd"] == str(env["work"])  # the session's own working directory
    # the run's MCP connection: only reading tools, a write refused by the server
    assert seen["initialize"] == 200 and set(seen["tools"]) <= wake.WAKE_TOOLS and "read-only" in seen["vi_learn"]
    assert not list((env["tmp"] / "state").glob("tmp*"))  # the 0600 MCP config with token and nonce is gone
    # one run per question: the next tick does nothing
    assert wake_dispatch.tick(env["conf"], env["db"]) == {}


@pytest.mark.parametrize("mode,outcome", [("review", "needs_session"), ("secret", "answer_secret"), ("max_turns", "run_failed"),
                                          ("garbage", "run_failed")])
def test_runs_that_post_nothing(env, monkeypatch, mode, outcome):
    monkeypatch.setenv("FAKE_MODE", mode)
    qid, _agent, _asker = idle_question(env)
    assert wake_dispatch.tick(env["conf"], env["db"]) == {outcome: 1}
    d = g.load(qid).data
    assert d["answers"] == [] and d["wake"]["outcome"] == outcome
    if mode == "max_turns":
        assert d["wake"]["detail"] == "max_turns"
    assert "Xy7" not in json.dumps(d) and "Xy7" not in str(g.load(qid).changes)


@pytest.mark.parametrize("text,outcome,detail", [
    (f"{TOPIC} may I deploy 0.87.0 to production now?", "needs_session", "rule:deploy"),
    (f"{TOPIC} is the blind set for Z19 sealed?", "needs_session", "rule:blind"),
    (f"{TOPIC} Freigabe für den Push?", "needs_session", "rule:freigabe"),
    ("where is the wake design note? " + "x" * 300 + TOPIC, "topic_missing", ""),
])
def test_fixed_rules_before_any_model_call(env, text, outcome, detail):
    qid, _a, _s = idle_question(env, text=text)
    assert wake_dispatch.tick(env["conf"], env["db"]) == {outcome: 1}
    assert not env["log"].exists()  # the model never ran
    w = g.load(qid).data["wake"]
    assert w["outcome"] == outcome and w["detail"] == detail


def test_unregistered_sender_and_context_limit(env):
    qid, _a, _s = idle_question(env)
    env["conf"]["senders"][I] = [{"sender": f"{ASKER}#20000101001", "topic": TOPIC}]
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"sender_not_registered": 1}
    env["conf"]["senders"][I] = [{"sender": ASKER + "#" + g.load(qid).data["from_conversation"], "topic": TOPIC}]
    env["conf"]["max_context_tokens"] = 1000
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"context_too_large": 1}
    assert g.load(qid).data["wake"]["detail"] == "tokens=41003"
    env["conf"]["max_context_tokens"] = None  # O2: unset until E6 — nothing is woken
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"context_too_large": 1}
    assert not env["log"].exists()


def test_sender_by_alias(env):
    qid, _a, asker = idle_question(env)
    call(asker, "vi_questions", {"alias": "coordinator"})
    env["conf"]["senders"][I] = [{"sender": f"{ASKER}@coordinator", "topic": TOPIC}]
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"answered": 1}


def test_local_rate_limit(env, monkeypatch):
    monkeypatch.setattr(wake_dispatch, "RATE_PER_HOUR", 0)
    qid, _a, _s = idle_question(env)
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"rate_limited": 1}
    assert not env["log"].exists()


def test_a_lost_answer_response_is_uncertain_and_never_retried(env, monkeypatch):
    qid, _a, _s = idle_question(env)
    real = wake_dispatch.post

    def flaky(conf, client, body):
        if body["action"] == "answer":
            real(conf, client, body)  # the write happens …
            raise OSError("connection reset")  # … and its response is lost
        return real(conf, client, body)
    monkeypatch.setattr(wake_dispatch, "post", flaky)
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"uncertain": 1}
    assert len(g.load(qid).data["answers"]) == 1
    assert wake_dispatch.tick(env["conf"], env["db"]) == {}  # never run again


def test_codex_adapter_over_app_server(env, monkeypatch, tmp_path):
    home = tmp_path / "codex"
    home.mkdir()
    (home / "config.toml").write_text('[mcp_servers.vi-mcp]\nurl = "x"\n[mcp_servers.jira]\ncommand = "jira"\n')
    env["conf"]["clients"]["codex"] = {"token_file": str(tmp_path / "token"), "executable": fake(tmp_path, "codex", FAKE_CODEX),
                                       "codex_home": str(home), "instance": I}
    qid, agent, _s = idle_question(env, client="codex-hook 1", sid="019b0000-1111-2222-3333-444455556666")
    assert wake_dispatch.tick(env["conf"], env["db"]) == {"answered": 1}
    seen = json.loads(env["log"].read_text())
    fork = next(m for m in seen["msgs"] if m.get("method") == "thread/fork")["params"]
    assert fork["threadId"] == "019b0000-1111-2222-3333-444455556666" and fork["ephemeral"] is True and fork["excludeTurns"] is True
    assert fork["sandbox"] == "read-only" and fork["approvalPolicy"] == "never"
    assert fork["config"]["mcp_servers"]["jira"] == {"enabled": False} and fork["config"]["features"]["shell_tool"] is False
    assert "X-VI-Wake" in fork["config"]["mcp_servers"]["vi-mcp"]["http_headers"] and seen["argv"][0] == "app-server"
    assert "hooks" in seen["argv"] and "mcp_servers.jira.enabled=false" in seen["argv"]  # off for the whole process, too
    assert (env["tmp"] / "token").read_text() not in " ".join(seen["argv"])
    refusal = next(m for m in seen["msgs"] if m.get("id") == 99)
    assert "error" in refusal  # the approval request was refused
    a = g.load(qid).data["answers"][0]
    assert a["via"] == "wake" and "Codex fork" in a["text"] and a["cost"]["input_tokens"] == 5000


def test_config_must_be_private(tmp_path):
    p = tmp_path / "wake.json"
    p.write_text(json.dumps({"host": HOST, "server": "https://x"}))
    p.chmod(0o644)
    with pytest.raises(SystemExit, match="private"):
        wake_dispatch.load_config(p)
    p.chmod(0o600)
    assert wake_dispatch.load_config(p)["host"] == HOST
    p.write_text(json.dumps({"host": HOST, "server": "http://example.org"}))
    with pytest.raises(SystemExit, match="https"):
        wake_dispatch.load_config(p)


def test_state_dir_must_be_private(tmp_path):
    d = tmp_path / "s"
    d.mkdir(mode=0o755)
    os.chmod(d, 0o755)
    with pytest.raises(SystemExit, match="unsafe"):
        wake_dispatch.connect(d)
    assert isinstance(wake_dispatch.connect(tmp_path / "fresh"), sqlite3.Connection)
