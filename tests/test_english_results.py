"""Tool results in English (0.87.0): every key a client receives is English. Since 0.22.0 the MCP interface is English and since
0.67.0 the stored names (names.py), but result payloads still carried German keys (seen 26.12.2026 in a vi_after result:
{"erfahrung", "hinweise", "vorher_gefunden", "verstaerkt", "bewertet"}). This test drives every vi_* tool through the server in a
fresh memory — every value of an `action` enum, with arguments made from the tool's own schema — and walks every JSON key of every
result. A key from the German word list fails it.

The word list: every German name of names.py (data keys, columns, history keys, tag kinds) plus the result keys found by this
inventory, with their umlaut-free spellings (ae, oe, ue, ss)."""
import json
import re

import pytest

from pathlib import Path

from vi_mcp import config, names, server, session, tools
from vi_mcp import memory as g

from test_http import srv  # noqa: F401 — fixture: a real server on a random port

I = "claude-code"

#: German result keys found by the inventory that names.py did not list yet
FOUND = {
    "erfahrung", "hinweise", "vorher_gefunden", "verstaerkt", "bewertet", "vorher_id", "woerter", "zugriff", "gezeigt",
    "antwort_alter_s", "antwort_ttl_s", "netze", "grabsteine", "quarantaene", "schalter", "stand", "anzahl", "beispiele",
    "dateien", "stuecke", "mit_fakten", "fakten_objekte", "aktualisiert", "archiviert", "geheimnisse_ersetzt", "fakten_neu",
    "fakten_aktualisiert", "mitglieder", "unbekannte_typen", "wiki_sperre",
}


def german_words() -> set[str]:
    words = set(names.DATA_KEYS) | set(names.HISTORY_KEYS) | set(names.TAG_KINDS) | FOUND
    for cols in names.COLUMNS.values():
        words |= set(cols)
    # words that are spelled the same in English or are not names (a key "id", "quote" as the English noun) are not German keys here
    return {w for w in words if w not in {"id", "quote", "art"} and w not in set(names.DATA_KEYS.values())}


#: tools only the network service may call (vi-p2p): they carry the signed logbook's wire form, which stays German by design
#: (names.py, "the network boundary") — not a client-facing result
WIRE_TOOLS = {"vi_net_outbox", "vi_net_inbox", "vi_net_answer_search"}
KEY = re.compile(r'"([^"\\\n]{1,60})"\s*:')


def keys_in_text(text: str) -> set[str]:
    """Every JSON key in a result text — also in a JSON part after a text line and in JSON cut at a length limit."""
    return set(KEY.findall(text or ""))


def walk(value, path=""):
    """Every (path, key) of every dict inside a JSON value."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield path, k
            yield from walk(v, f"{path}.{k}")
    elif isinstance(value, list):
        for x in value:
            yield from walk(x, f"{path}[]")


def _value(name: str, prop: str, spec: dict, ctx: dict):
    if spec.get("enum"):
        return spec["enum"][0]
    t = spec.get("type")
    known = {"filter": "rsync", "text": "rsync needs --partial to resume interrupted transfers", "id": ctx.get("id", "x"),
             "tool": "Bash", "source": "test source 26.12", "to": I, "hashtags": ["tool:rsync"], "content": "rsync --partial src dst",
             "before_id": ctx.get("before_id", "x"), "evidence": "rsync --help", "reason": "test reason here", "name": "rsync",
             "query": "rsync", "prompt": "how do I resume an rsync transfer?", "title": "Rsync", "page": "rsync",
             "ok": True, "args": {"command": "rsync -a src dst"}, "used": [], "wrong": [], "helped": []}
    if prop in known:
        return known[prop]
    return {"string": "rsync", "integer": 1, "number": 1.0, "boolean": False, "array": [], "object": {}}.get(t, "rsync")


#: arguments per tool (and action) that get past the tool's own checks, so the result — not a refusal — is inspected
OVERRIDES = {
    "vi_learn": {"text": "rsync needs --partial to resume interrupted transfers", "hashtags": ["tool:rsync"], "source": "test source 26.12"},
    "vi_feedback": {"helped": ["{id}"]},
    "vi_rate": {"reason": "turn 1 went well, the hint about rsync was right"},
    "vi_set_visibility": {"filter": "tool:rsync", "visibility": "shared"},
    "vi_solved": {"problem": "rsync stops", "solution": "rsync --partial", "triggers": ["tool:rsync"], "source": "test source 26.12"},
    "vi_self_propose": {"satz": "Check before changing.", "grund": "a test reason sentence"},
    "vi_logic:objects": {"filters": ["tool:rsync"]},
    "vi_logic:answer": {"question": "which objects are about rsync?"},
    "vi_machine:answer": {"question": "what is rsync?"},
    "vi_philosophy": {"name": "kollektiv"},
    "vi_philosophy:rate": {"name": "kollektiv", "helped": True},
    "vi_net_forget": {"all": True},
    "vi_object": {"id": "{id}"},
    "vi_archive": {},
    "vi_sleep": {"now": True},  # a sleep in the test memory: its report and the model and self objects it writes
    "vi_tools_register": {"tools": ["vi_recall"]},
    "vi_learn_search": {"name": "rsync search", "story": "searched rsync resume", "source": "test source 26.12"},
}


def drive(s) -> dict[str, list]:
    """Call every tool (every action) through server.process; returns {tool[:action]: [parsed JSON results]}."""
    inst = INST
    ctx = {}
    with session.on_behalf(s):
        o = g.new_object("insight", "rsync needs --partial to resume interrupted transfers", ["tool:rsync"], {"source": "t"}, instance=I)
    ctx["id"] = o.id
    out: dict[str, list] = {}
    n = 0
    order = ["vi_before"] + [t["name"] for t in tools.TOOLS if t["name"] != "vi_before"]
    for name in order:
        schema = tools._SCHEMAS[name]
        props = schema.get("properties", {})
        actions = (props.get("action") or {}).get("enum") or [None]
        for action in actions:
            args = {p: _value(name, p, props[p], ctx) for p in schema.get("required", [])}
            if action is not None:
                args["action"] = action
            for key in (name, f"{name}:{action}"):
                for k, v in (OVERRIDES.get(key) or {}).items():
                    args[k] = json.loads(json.dumps(v).replace("{id}", ctx["id"]))
            n += 1
            r = server.process({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": args}}, s, inst)
            text = ((r or {}).get("result") or {}).get("content", [{}])[0].get("text", "")
            try:
                payload = json.loads(text)
            except (ValueError, TypeError):
                payload = None
            if name == "vi_before" and isinstance(payload, dict):
                ctx["before_id"] = payload.get("vorher_id") or payload.get("before_id") or "x"
            out.setdefault(name + (f":{action}" if action else ""), []).append(text)
    # the stored reports a client reads with vi_object: sleep, model and self (names.REPORT_KINDS)
    with g.lock:
        reports = [r[0] for r in g.db().execute("SELECT id FROM object WHERE kind IN ('sleep', 'model', 'self') LIMIT 50")]
    for oid in reports:
        n += 1
        r = server.process({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": "vi_object", "arguments": {"id": oid}}}, s, inst)
        out.setdefault("vi_object:" + oid.split(":")[0], []).append(r["result"]["content"][0]["text"])
    return out


def findings(results: dict) -> dict[str, set]:
    german = german_words()
    found = {}
    for tool, texts in results.items():
        if tool.split(":")[0] in WIRE_TOOLS:
            continue
        for text in texts:
            for k in keys_in_text(text):
                if k.lower() in german:
                    found.setdefault(tool, set()).add(k)
    return found


INST = config.Instance(I, "0" * 64, reflexes=True, release=True, human=True, importer=True)


@pytest.fixture()
def run(gd):
    _a, s = server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code", "version": "2"}}},
                               config.Instance(I, "0" * 64, reflexes=True, release=True, human=True))
    return drive(s)


def test_inventory_report(run, capsys):
    """The inventory: which tool returns which German key (printed; the guard below fails on any)."""
    f = findings(run)
    with capsys.disabled():
        print("\nINVENTORY", json.dumps({k: sorted(v) for k, v in sorted(f.items())}, ensure_ascii=False, indent=1))
        print("TOOLS DRIVEN", len(run), "JSON RESULTS", sum(1 for v in run.values() for p in v if p is not None))


def test_tool_results_carry_no_german_keys(run):
    """The guard: no client-facing result key is German. The network service's wire tools (WIRE_TOOLS) and the stored reports of
    step 4b (EXEMPT, names.py REPORT_KINDS — part B) are named exemptions; EXEMPT only shrinks."""
    f = {k: v - EXEMPT_KEYS.get(k, set()) for k, v in findings(run).items() if k not in EXEMPT}
    assert {k: v for k, v in f.items() if v} == {}, f


#: 0.87.0 (part B-display): the stored reports of sleep, model and self are shown in English (names.report_keys) — no tool is exempt
EXEMPT: set[str] = set()
#: single keys that are content, not names: an exported philosophy package is shown as it is stored, and its package_hash covers
#: these keys (names.OPAQUE_DATA "philosophie"/"philosophy") — renaming them would break the hash
EXEMPT_KEYS = {"vi_philosophy:export": {"grund"}}


def test_an_old_client_still_gets_the_german_keys_a_new_one_does_not(gd):
    """0.87.0: a hook, clingo-object or code import that announced version 1 parses the German keys; it keeps getting them next to
    the English ones until names.LEGACY_RESULT_UNTIL. A client announcing version 2 gets English only."""
    with session.on_behalf(None):
        g.new_object("insight", "rsync needs --partial to resume interrupted transfers", ["tool:rsync"], {"source": "t"}, instance=I)
    out = {}
    for version in ("1", "2"):
        _a, s = server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code-hook", "version": version}}}, INST)
        r = server.process({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "vi_before", "arguments": {
            "tool": "rsync", "args": {"src": "a"}}}}, s, INST)
        out[version] = json.loads(r["result"]["content"][0]["text"])
    assert {"hints", "before_id", "before"} <= set(out["1"]) and {"hinweise", "vorher_id", "zugriff"} <= set(out["1"])
    assert out["1"]["hinweise"] == out["1"]["hints"] and any("rsync" in h for h in out["1"]["hints"])
    assert {"hints", "before_id", "before"} <= set(out["2"]) and not {"hinweise", "vorher_id", "zugriff"} & set(out["2"])
    assert names.legacy_result_client("clingo-object 1") and not names.legacy_result_client("claude-code 2.1")
    assert names.legacy_result_client("centralstation-centralstation 1") and names.legacy_result_client("centralstation-test 1")
    assert not names.legacy_result_client("centralstation-centralstation 2") and not names.legacy_result_client("codex-mcp-client 0.180.0")
    assert names.result_get({"hinweise": [1]}, "hints") == [1] and names.result_get({"hints": [2], "hinweise": [1]}, "hints") == [2]


def test_the_hook_of_0_86_0_still_prints_its_hints_against_this_server(srv, tmp_path, monkeypatch):  # noqa: F811
    """The real hook file of the last release, from git, against a real server of this version: its hint line still appears."""
    import importlib.util
    import subprocess
    root = Path(__file__).resolve().parent.parent
    p = subprocess.run(["git", "show", f"{OLD_RELEASE}:hook/vi_hook.py"], cwd=root, capture_output=True, text=True)
    if p.returncode != 0:
        pytest.skip(f"git object {OLD_RELEASE} not available (a source tree without history)")
    old = tmp_path / "vi_hook_old.py"
    old.write_text(p.stdout)
    spec = importlib.util.spec_from_file_location("vi_hook_old", old)
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    port, tok, _ = srv
    (tmp_path / "token").write_text(tok + "\n")
    monkeypatch.setattr(hook, "URL", f"http://127.0.0.1:{port}/mcp")
    monkeypatch.setattr(hook, "TOKEN_FILE", tmp_path / "token")
    monkeypatch.setattr(hook, "STATE", tmp_path / "hook")
    g.new_object("insight", "web7 hier ohne Proxy-Variablen", ["tool:Bash", "host:web7.example"], {"source": "Test"}, reason="T")
    ev = {"hook_event_name": "PreToolUse", "session_id": "old-1", "cwd": "/tmp", "tool_name": "Bash",
          "tool_input": {"command": "ssh web7.example uptime"}, "tool_use_id": "o1"}
    outputs = hook.process(ev)
    assert "ohne Proxy-Variablen" in outputs["hookSpecificOutput"]["additionalContext"]
    assert hook.read("vorher", "o1")["vorher_id"]  # it also kept the before id it needs for vi_after


#: the last release before the English result keys
OLD_RELEASE = "v0.86.0"


def test_every_sleep_step_has_an_english_name():
    """A new sleep step with a German name would show up untranslated in vi_sleep: every step name in sleep_cycle.py is English
    already or listed in names.SLEEP_STEPS."""
    import re as _re
    src = (Path(__file__).resolve().parent.parent / "vi_mcp" / "sleep_cycle.py").read_text()
    steps = set(_re.findall(r'step\("([0-9a-z_]+)"', src))
    assert len(steps) >= 30
    german = german_words() | {w for s in names.SLEEP_STEPS for w in s.split("_")[1:]}
    untranslated = sorted(s for s in steps if s not in names.SLEEP_STEPS and any(w in german for w in s.split("_")[1:]))
    assert untranslated == [], untranslated
    assert all(names.report_keys({s: 1}) == {names.SLEEP_STEPS.get(s, s): 1} for s in steps)


def test_report_keys_leave_the_stored_report_unchanged_and_opaque_subtrees_alone():
    stored = {"8_lernen": {"gewichte": {"tool:Bash": 0.5}, "zustand": "gelernt"}, "satz": "x", "philosophie": {"grund": "y"}}
    before = json.dumps(stored, sort_keys=True)
    shown = names.report_keys(stored)
    assert json.dumps(stored, sort_keys=True) == before  # a new value; the stored report is not touched
    assert shown == {"8_learning": {"weights": {"tool:Bash": 0.5}, "state": "gelernt"}, "sentence": "x", "philosophy": {"grund": "y"}}
