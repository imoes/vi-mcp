"""Z13 stage C: the shipped state is the one that passed Z13-6 (RESULT_Z13_6, z13 933c152c). Pins of every copied piece of the
research runner, the run's two hashes, the logic files of vi-logic-path 3de7a36b, and the auto path end to end with a test model
(example names only, no network)."""
import ast
import hashlib
import json
import re
import time
from pathlib import Path

import pytest

from vi_mcp import inventory_auto as A, inventory_facts as F, inventory_lvc as L, inventory_shadow as S, session, tools
from vi_mcp import memory as g

clingo = pytest.importorskip("clingo")
from vi_mcp import inventory_rules as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PAGES = json.loads((ROOT / "tests" / "fixtures" / "inventory_pages.json").read_text())["pages"]

#: sha256 of each piece's source in scripts/z13_6_run.py (sha256 32d9dba3…, z13 1a12744a = 933c152c), taken with ast.get_source_segment
RUNNER_PINS = {
     "SENT": "0dea744f7c160ffad04380cb061acd705c2ca8cfcaebc132e48abfc3ca963839",
     "NONE_EN": "32d6f959fcaac7c4e4f47d84306eea2ba3f4e188e5cc4ba6dcff924560ba671e",
     "SLOTS": "2c523f112c70723d6411e7e83300f54117ae0a244b28a4788af95da76e813687",
     "ORDER": "ddb44b5736b5990d1209bbc1e259964eb8735505082439f80b901663a21c8294",
     "SYSTEM_GOAL": "571ca5397f7ce0388b5ca141fcc42604e8d0bafb1af50ba8ac6f377f75d52944",
     "SYSTEM_CHECK": "3eb1d94e672e39355a68734fb7a14a58fefac5fa5e5ac0134f244671b1aacd44",
     "CHECK_GBNF": "375dbdd6cfaabd208d8d47d161c08398be75f561c9fde4bb02986e92e73bf7be",
     "CONTRAST": "f191139303d937ec4c489122a4ebb45d3e48fa9ab94ee72f66c10e5fd93a7d91",
     "CONTRAST_SLOTS": "e7f8c5952045e650d45689e6520183f04276af48642c004e6c8f21fcb7e1ca30",
     "ORDER_C": "74031f64965d030fcd948d1c0e28ee192ccda42c07e3c288fe7a48f678da8c97",
     "_tmpl": "881c27f1f9189a5ff64a2a97cd58e9ae9a51ea2ff40ac75ac3f0f06ba5cd73ce",
     "SYSTEM_GOAL_C": "11f715c94df98876de81b7053a881b9dcf446796f0518722fccbda1df1fcad6b",
     "SYSTEM_CHECK_C": "97a03b4c9f3c391a233f0c2287f82007f848a171c10d0b22cf848411f2ab697b",
     "lit": "e6180e20a48f4a03cf1653bce875dcfacc2b9aea029dd6f60e5fba9090d2c7de",
     "pools": "2119c061f40db00f98d06f6b218cfd120a03c0573f92ef2ce48cc11c1ee5d7bd",
     "tmpl_of": "d81bc1bdb1579b63e88104f0ca33523dbd444db1baad450b3117e68c3bc3edd6",
     "slots_of": "381e397404abcf4f2a243b958563cf166a9549750c88d980c4ec7f2d8428da95",
     "allowed": "3b76550ab33856d765457c671b6f4080e3b0b9d7cb3285bdaacf65e43a62eb6e",
     "pieces": "a1d1c03e847218ede69eba1060e7da80808be6194138deaa9b91ac6ddb9908c2",
     "gbnf_goal": "230112e7f75dd2399a8eeb5e095809c2151c685b23861b2e9538c7eefcd418bf",
     "render": "7cc8ff0cf66b65c9a8624515a5c91843235078cf56c1d6ff39d49d8d2376588b",
     "parse_sentence": "62c672d959adffdb85062bee9c6428a87e8aa81a2a7be335f74cefbd02467f09",
     "gbnf_regex": "2a74b7b182177618e4a545038b3ddd3174e7eee34041c755e959f99adf01146b",
     "tokens": "eec9a200c9df545c28c11f1cd97bf00093ca85843faf3437a3dc6466103217b5",
     "split_top": "8d775eb4623e495264ad1533a93e34cefb187a48bc6cb2ff3964f03d0745fe0c",
     "goal_step": "ad95ec1671134b37ba7f68de6978ef950902786418ba1fc58ce1b2792938aff8",
     "check_step": "7e67ccd5dd1ca328ee7108e89cdc3e61e2cdd07f2cff856d3bdde7fafeb1c932",
     "atom_str": "fb96b714a12fba17b36efb81c724fb307e64f899003b7814c877a4d55fdaa84f",
     "ROUNDS": "f8fc37b6809b3fc2f331b9c0b2d0aec725212bb7b1748d2a64d3b71414c495b8"
    }

#: the logic files of the passed run (run meta logic_files_sha256, vi-logic-path 3de7a36b) and the files on its import path
LOGIC_PINS = {
    "vi_mcp/inventory_rules.py": "6fd3a84798255041c3dc090c6f6e2e8322def232a2f802d6aede1d72177ede6b",
    "vi_mcp/inventory_facts.py": "43164da92453c2c310e3b007b32cdbaa72ed7327be3abc550997db83c8ee60d9",
    "vi_mcp/inventory_shadow.py": "d3c6b3fe6bb3982e29056e7d3bb700f78b2ee59e42f4ffb18d27e5596bc7b2c7",
    "vi_mcp/rules/inventory.lp": "5930a3f4b3368f60dda4f93280997cb88098ebac0731f54ff0c560964c69479e",
    "clingo_object/notation.py": "6f60c682a5e115c5637e1958890305dc047add592cfdb2ec4717904d8240fd9e",
}


def test_every_copied_piece_is_byte_identical_to_the_runner():
    src = (ROOT / "vi_mcp" / "inventory_lvc.py").read_text(encoding="utf-8")
    seg = {}
    for node in ast.parse(src).body:
        name = node.name if isinstance(node, ast.FunctionDef) else (
            node.targets[0].id if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) else None)
        if name:
            seg[name] = ast.get_source_segment(src, node)
    got = {n: hashlib.sha256(seg[n].encode()).hexdigest() for n in RUNNER_PINS if n in seg}
    assert got == RUNNER_PINS
    assert set(seg) == set(RUNNER_PINS)  # nothing in the module beyond the copies


def test_the_run_meta_hashes_are_reproduced_with_the_runners_json_dumps():
    assert hashlib.sha256(json.dumps([L.SENT, L.NONE_EN, L.SYSTEM_GOAL, L.SYSTEM_CHECK, L.CHECK_GBNF],
                                     ensure_ascii=False).encode()).hexdigest() == \
        "d91bd7d19a0db4b86f6929d0e91ac42e45b06b44caba93b3e9bcb07389e0f1f2"
    assert hashlib.sha256(json.dumps([L.CONTRAST, L.CONTRAST_SLOTS, L.ORDER_C, L.SYSTEM_GOAL_C, L.SYSTEM_CHECK_C],
                                     ensure_ascii=False).encode()).hexdigest() == \
        "04fa92a8f2a1d36b47a1c79cbaac985d58ffdb6fb63134f6afc9dc2754907248"


@pytest.mark.parametrize("path", sorted(LOGIC_PINS))
def test_the_logic_files_are_those_of_the_passed_run(path):
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == LOGIC_PINS[path]


def test_grammar_and_parser_agree_on_every_sentence_of_the_fixture_offer():
    kb = F.build(PAGES)[0]
    q = "How many guests does node1 list, and which of node2 lack ssh with nginx:1?"
    names = R.names_for(kb, [], q)
    units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
    rx = re.compile(L.gbnf_regex(L.gbnf_goal(names, units, images, True)))
    p = L.pools(names, units, images)
    n = 0
    import itertools
    for t in L.allowed(names, units, images, True):
        for c in itertools.product(*[p[s] for s in L.slots_of(t)]):
            goal = (t, c[0], c[1] if len(c) > 1 else None)
            s = L.render(goal)
            assert rx.fullmatch(s) and L.parse_sentence(s, names, units, images, True) == (goal, None)
            n += 1
    assert n > 10 and L.parse_sentence(L.NONE_EN, names, units, images, True) == (None, None)


# ── the auto path through vi_recall ──────────────────────────────────────────────────────────────────────────────────────────────
GOOD = [{"token": "x", "logprob": -0.2}, {"token": "y", "logprob": 0.0}]
NAN = [{"token": "x", "logprob": None}, {"token": "y", "logprob": None}]
SENTENCE = {  # question → the goal the test model restates it as (None = "none of these")
    "How many guests does node1 list?": ("count_guests", "node1", None),
    "How many guests does ghost list?": ("count_guests", "ghost", None),
    "Which guests of node1 have ssh?": ("has_unit", "node1", "ssh"),
    "How many guests are on vm1, roughly?": None,
}


@pytest.fixture()
def auto(gd, monkeypatch):
    F.forget()
    for oid, text in PAGES.items():
        g.new_object("insight", f"[KB] inventory page {oid}", ["label:kb-inventar", "source_kind:confluence"], {"content": text},
                     instance="a", visibility="shared", oid=oid, link=False)
    calls = []
    verdict = {"v": "same"}

    def call(messages, grammar):
        if grammar == L.CHECK_GBNF:
            calls.append(("check", messages))
            return {"text": verdict["v"], "s": 0.01, "finish": "stop", "grammar": True, "logprobs": GOOD}
        q = messages[1]["content"].rsplit("Question: ", 1)[1]
        calls.append(("goal", q, grammar))
        goal = {**SENTENCE, **{c[0]: c[2] for c in A.CANARY}}.get(q)
        return {"text": L.NONE_EN if goal is None else L.render(goal), "s": 0.01, "prompt_tokens": 100, "finish": "stop", "grammar": True,
                "logprobs": GOOD}
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    monkeypatch.setattr(A, "_canary", {"state": "ok", "at": time.monotonic(), "reason": "", "calls": 0})  # passed just now
    monkeypatch.setattr(A, "probe_fn", lambda base: {"ids": ["the-pinned-model"], "build": "b0-test"})
    monkeypatch.setattr(A, "MODE", "auto")
    monkeypatch.setattr(A, "MODEL", {"url": "http://model.example.org/v1/chat/completions", "expect": "the-pinned-model"})
    monkeypatch.setattr(S, "MODE", "off")
    monkeypatch.setattr(S, "DAILY_MAX", 50)
    A._pin.update(state="unchecked", at=0.0)
    yield calls, verdict
    F.forget()


def _recall(question, **kw):
    s = session.begin("a", "test")
    with session.on_behalf(s):
        return str(tools.call_tool("vi_recall", {"filter": question, "limit": 4, **kw}, "a", True))


def _states():
    S._tables()
    with g.lock:
        return [(r[0], json.loads(r[1]).get("mode")) for r in g.db().execute("SELECT state, data FROM inventory_shadow ORDER BY ts")]


def test_answered_gives_the_rule_answer_first_then_the_same_hits(auto, monkeypatch):
    calls, _v = auto
    formed = []
    real = tools._recall_answer
    monkeypatch.setattr(tools, "_recall_answer", lambda *a, **k: formed.append(real(*a, **k)) or formed[-1])
    out = _recall("How many guests does node1 list?")
    head, rest = out.split("\n\n", 1)
    assert head.startswith("[inventory rules (Z13 stage C") and "Answer: 4" in head and "Read as: count ALL guests" in head
    assert rest == formed[-1]  # the hits are exactly those of the plain search
    assert [c[0] for c in calls] == ["goal", "check"] and _states() == [("answered", "auto")]


@pytest.mark.parametrize("q, state", [
    ("How many guests does ghost list?", "unknown_entity"),    # a name the inventory has no page for: a named state, no answer
    ("Which guests of node1 have ssh?", "goal_none"),          # the contrast sentence maps to goal(none)
    ("How many guests are on vm1, roughly?", "goal_none"),     # none of these
])
def test_every_other_state_is_one_line_then_the_unchanged_hits(auto, monkeypatch, q, state):
    formed = []
    real = tools._recall_answer
    monkeypatch.setattr(tools, "_recall_answer", lambda *a, **k: formed.append(real(*a, **k)) or formed[-1])
    out = _recall(q)
    line, rest = out.split("\n\n", 1)
    assert line.startswith("[inventory rules: no rule answer — " + state) and rest == formed[-1]
    assert "Answer:" not in line and _states()[-1] == (state, "auto")


def test_check_different_falls_back(auto):
    _calls, verdict = auto
    verdict["v"] = "different"
    out = _recall("How many guests does node1 list?")
    assert out.startswith("[inventory rules: no rule answer — check_different") and _states() == [("check_different", "auto")]


@pytest.mark.parametrize("probe, state", [
    (lambda base: {"ids": ["another-model"], "build": None}, "mismatch"),
    (lambda base: (_ for _ in ()).throw(OSError("down")), "unreachable"),
])
def test_without_the_pinned_model_no_model_call_and_the_search_answers(auto, monkeypatch, probe, state):
    calls, _v = auto
    monkeypatch.setattr(A, "probe_fn", probe)
    out = _recall("How many guests does node1 list?")
    assert out.startswith(f"[inventory rules: no rule answer — not_pinned (model check {state}")
    assert calls == [] and _states() == [("not_pinned", "auto")]
    monkeypatch.setattr(A, "MODEL", {"url": "http://model.example.org/v1"})  # no expect: never pinned
    A._pin.update(state="unchecked", at=0.0)
    assert A.pin()["state"] == "not_configured"


def test_a_round_without_the_grammar_is_outside_the_passed_state(auto, monkeypatch):
    monkeypatch.setattr(S, "client_fn", lambda cfg: lambda m, gr: {"text": "x", "s": 0.01, "finish": "stop", "grammar": False})
    out = _recall("How many guests does node1 list?")
    assert out.startswith("[inventory rules: no rule answer — grammar_off") and _states() == [("grammar_off", "auto")]


def test_the_daily_cap_and_a_failing_endpoint_fall_back(auto, monkeypatch):
    monkeypatch.setattr(S, "DAILY_MAX", 0)
    assert _recall("How many guests does node1 list?").startswith("[inventory rules: no rule answer — skipped_cap")
    monkeypatch.setattr(S, "DAILY_MAX", 50)

    def broken(m, gr):
        raise TimeoutError("slow")
    monkeypatch.setattr(S, "client_fn", lambda cfg: broken)
    assert _recall("How many guests does node1 list?").startswith("[inventory rules: no rule answer — model_error (TimeoutError)")


def test_no_candidate_and_measurements_are_unchanged(auto, monkeypatch):
    calls, _v = auto
    formed = []
    real = tools._recall_answer
    monkeypatch.setattr(tools, "_recall_answer", lambda *a, **k: formed.append(real(*a, **k)) or formed[-1])
    assert _recall("nginx reload after a certificate change") == formed[-1]   # no type cue
    assert _recall("How many guests does node1 list?", reinforce=False) == formed[-1]   # a measurement: never the rule path
    assert calls == []


def test_the_record_holds_no_question_text(auto):
    q = "How many guests does node1 list?"
    _recall(q)
    with g.lock:
        raw = " ".join(r[0] for r in g.db().execute("SELECT data FROM inventory_shadow"))
    assert raw and q not in raw and "How many" not in raw


def test_config_reads_auto_and_the_model(tmp_path):
    from vi_mcp import config
    c = tmp_path / "c.json"
    for raw, want in (({}, ("off", None)), ({"inventory_rules": "AUTO"}, ("auto", None)), ({"inventory_rules": "on"}, ("off", None)),
                      ({"inventory_rules": "auto", "inventory_model": {"url": "u", "expect": "m"}},
                       ("auto", {"url": "u", "token": "", "model": "", "expect": "m"})),
                      ({"inventory_model": "x"}, ("off", None))):
        c.write_text(json.dumps(raw))
        k = config.load(c)
        assert (k.inventory_rules, k.inventory_model) == want


def test_vi_stats_and_start_up_line_name_the_pin_and_the_build(auto):
    _recall("How many guests does node1 list?")
    assert "model check pinned" in A.head() and "llama.cpp build b0-test" in A.head()
    from vi_mcp import usage_stats
    assert "inventory rules stage C (auto): on · model check pinned, llama.cpp build b0-test" in usage_stats.report(1)
    assert "auto states: answered 1" in A.line()


# ── the per-answer model check (after the pinned model's intermittent NaN fault) ────────────────────────────────────────────────

Q = "How many guests does node1 list?"


def _model(replies):
    """A model whose reply to call k is given by replies(k, kind, question): a dict merged over the healthy right reply."""
    n = {"k": 0}

    def call(messages, grammar):
        k, n["k"] = n["k"], n["k"] + 1
        kind = "check" if grammar == L.CHECK_GBNF else "goal"
        q = messages[1]["content"].split("\nSentence", 1)[0].rsplit("Question: ", 1)[1]
        goal = {**SENTENCE, **{c[0]: c[2] for c in A.CANARY}}.get(q)
        right = "same" if kind == "check" else L.NONE_EN if goal is None else L.render(goal)
        r = replies(k, kind, q)
        if isinstance(r, Exception):
            raise r
        return {"text": right, "s": 0.01, "finish": "stop", "grammar": True, "logprobs": GOOD, **r}
    return call, n


@pytest.mark.parametrize("lp, ok", [(GOOD, True), (NAN, False), (None, False), ([], False), ([{"logprob": float("nan")}], False),
                                    ([{"logprob": float("-inf")}], False), ([{"logprob": -1.0}, {"logprob": None}], False)])
def test_a_reply_is_healthy_only_if_every_token_has_a_number(lp, ok):
    assert A.healthy({"logprobs": lp}) is ok


@pytest.mark.parametrize("bad_call", ["goal", "check"])
def test_a_well_formed_reply_of_a_faulty_model_is_never_an_answer(auto, monkeypatch, bad_call):
    """The point of the check: under the grammar the text is well formed and even right; only the numbers show the fault."""
    call, _n = _model(lambda k, kind, q: {"logprobs": NAN} if kind == bad_call else {})
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    out = _recall(Q)
    assert out.startswith("[inventory rules: no rule answer — model_unhealthy") and "Answer:" not in out.split("\n\n")[0]
    assert _states()[-1] == ("model_unhealthy", "auto") and A._canary["state"] == "unchecked"


def test_an_alternating_model_answers_only_where_every_call_was_healthy(auto, monkeypatch):
    """03.12., 07.12. and 08.12.2026: good and bad replies alternated for minutes — a check now and then cannot see that."""
    monkeypatch.setattr(A, "CANARY_TTL_S", 1e9)
    faulty = {"on": False}
    call, _n = _model(lambda k, kind, q: {"logprobs": NAN} if faulty["on"] else {})
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    got = []
    for i in range(6):
        faulty["on"] = i % 2 == 1
        got.append(_recall(Q).split("\n")[0])
    assert [g.startswith("[inventory rules (Z13 stage C") for g in got] == [True, False, True, False, True, False]
    assert all("model_unhealthy" in g for g in got[1::2])


def test_the_canary_stops_a_model_that_reads_wrongly_before_it_sees_the_question(auto, monkeypatch):
    A._canary.update(state="unchecked")
    wrong = {"on": True}
    seen = []

    def replies(k, kind, q):
        seen.append(q)
        return {"text": L.render(("count_containers", "alpha7", None))} if wrong["on"] and kind == "goal" else {}  # well formed, healthy, wrong
    call, _n = _model(replies)
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    out = _recall(Q)
    assert "model_unhealthy (canary: a fixed question was read wrongly)" in out.split("\n")[0] and Q not in seen
    wrong["on"] = False
    assert _recall(Q).startswith("[inventory rules (Z13 stage C")  # it recovered: the canary passes, the question is answered


@pytest.mark.parametrize("reply, reason", [({"grammar": False, "text": "3333333333"}, "GrammarOff"), ({"logprobs": NAN}, "NaN logits"),
                                           (OSError("down"), "OSError"), ({"text": "different"}, "")])
def test_the_canary_names_what_is_wrong(auto, monkeypatch, reply, reason):
    if reason == "":
        call, _n = _model(lambda k, kind, q: reply if kind == "check" else {})
        reason = "the check rejected a right reading"
    else:
        call, _n = _model(lambda k, kind, q: reply)
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    assert A.canary(force=True)["state"] == "unhealthy" and reason in A._canary["reason"]


def test_the_canary_runs_again_after_a_failure_and_after_its_time_and_never_uses_the_cap(auto, monkeypatch):
    import urllib.error
    A._canary.update(state="unchecked")
    fail = {"on": False}
    call, n = _model(lambda k, kind, q: urllib.error.HTTPError("u", 500, "grammar stack", {}, None) if fail["on"] else {})
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    monkeypatch.setattr(S, "DAILY_MAX", 4)
    per_canary = len(A.CANARY) + sum(1 for c in A.CANARY if c[2] is not None)
    assert _recall(Q).startswith("[inventory rules (Z13 stage C") and n["k"] == per_canary + 2
    assert _recall(Q).startswith("[inventory rules (Z13 stage C") and n["k"] == per_canary + 4  # within its time: no new canary
    fail["on"] = True
    assert _recall(Q).startswith("[inventory rules: no rule answer — skipped_cap")  # four scored calls: the cap — the canary's do not count
    monkeypatch.setattr(S, "DAILY_MAX", 50)
    assert "model_error (HTTPError 500)" in _recall(Q) and A._canary["state"] == "unchecked"
    assert "model_unhealthy (canary: HTTPError)" in _recall(Q)
    fail["on"] = False
    k = n["k"]
    assert _recall(Q).startswith("[inventory rules (Z13 stage C") and n["k"] == k + per_canary + 2
    A._canary["at"] = -1e9  # its time is over
    k = n["k"]
    _recall(Q)
    assert n["k"] == k + per_canary + 2


def test_the_request_equals_the_passed_one_plus_the_token_probabilities(monkeypatch):
    import urllib.error
    from clingo_object import agent
    sent = []

    def post(url, body, header, timeout, opener=None):
        sent.append((url, body))
        return {"choices": [{"message": {"content": "same"}, "finish_reason": "stop", "logprobs": {"content": GOOD}}], "usage": {}}
    monkeypatch.setattr(agent, "chat_post", post)
    monkeypatch.setattr(S, "client_fn", None)
    cfg = {"url": "http://model.example.org/v1", "token": "", "model": "m"}
    msgs = [{"role": "user", "content": "q"}]
    S.model_client(cfg)(msgs, L.CHECK_GBNF)
    r = A._post(cfg, msgs, L.CHECK_GBNF)
    (u1, b1), (u2, b2) = sent
    assert u1 == u2 and {k: v for k, v in b2.items() if k not in ("logprobs", "top_logprobs")} == b1
    assert b2["logprobs"] is True and "max_tokens" not in b2 and "n_predict" not in b2 and A.healthy(r) and r["text"] == "same"

    def refuses(url, body, header, timeout, opener=None):
        sent.append((url, body))
        raise urllib.error.HTTPError(url, 400, "no grammar", {}, None)
    monkeypatch.setattr(agent, "chat_post", refuses)
    n = len(sent)
    with pytest.raises(A.GrammarOff):
        A._post(cfg, msgs, L.CHECK_GBNF)
    assert len(sent) == n + 1  # never a second try without the grammar


def test_vi_stats_names_the_canary_and_not_a_shadow_that_does_not_run(auto):
    from vi_mcp import usage_stats
    _recall(Q)
    rep = usage_stats.report(1)
    assert "canary ok" in A.line() and "speculative" in A.head()
    assert "inventory rules (Z13 stage A)" not in rep and "inventory rules stage C (auto): on" in rep


def test_the_answer_claims_the_gate_only_on_the_gate_model(monkeypatch):
    """0.82.1: an answer shows the Z13-6 figure only when the pinned model is the gate's; any other model is named as unmeasured."""
    monkeypatch.setattr(A, "MODEL", {"url": "u", "expect": "/models/" + A.GATE_MODEL})
    assert A.gate_note() == f"model {A.GATE_MODEL}, measured: 4 wrong goals of 599, CP 1.52 %"
    monkeypatch.setattr(A, "MODEL", {"url": "u", "expect": "other-model-7b"})
    note = A.gate_note()
    assert note.startswith("model other-model-7b: unmeasured on this model") and "measured: 4" not in note
    monkeypatch.setattr(A, "MODEL", None)
    assert A.gate_note().startswith("model not configured: unmeasured")


def test_the_answer_header_carries_the_gate_note(auto):
    out = _recall("How many guests does node1 list?")
    head = out.split("\n\n", 1)[0]
    assert head.startswith("[inventory rules (Z13 stage C, translator LVc, model the-pinned-model: unmeasured on this model")
