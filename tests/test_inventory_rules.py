"""Z13 stage A: the inventory rule path (inventory_facts, inventory_rules, inventory_shadow) — PLAN_Z13_IN_VI §8 tests 1–7.
Example names only (example.org, 192.0.2.0/24); no network, the model is a test function."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from vi_mcp import evaluation, inventory_facts as F, inventory_shadow as S, session, tools
from vi_mcp import memory as g

clingo = pytest.importorskip("clingo")
from vi_mcp import inventory_rules as R  # noqa: E402

FIXTURE = json.loads((Path(__file__).resolve().parent / "fixtures" / "inventory_pages.json").read_text())
PAGES = FIXTURE["pages"]


def sha(lines):
    return hashlib.sha256(("\n".join(sorted(lines)) + "\n").encode()).hexdigest()


@pytest.fixture()
def kb():
    F.forget()
    return F.build(PAGES)[0]


@pytest.fixture()
def pages():
    return F.Pages(PAGES)


# ── the research's independent Python reference (vi-mcp-z13 8c1632a2 scripts/z13_2_kb.py reference()), kept as a test ─────────────
def reference(kb, item) -> dict:
    t, a = item["type"], item["args"]
    if t in ("count_guests", "count_stopped"):
        n = a["node"]
        if n not in kb.page:
            return {"state": "unknown_entity"}
        rows = {(v, gst, st) for v, gst, st in kb.guests[n]}
        return {"answer": len({v for v, _g, st in rows if t == "count_guests" or st == "stopped"})}
    if t == "count_containers":
        h = a["host"]
        if h not in kb.page:
            return {"state": "unknown_entity"}
        return {"answer": len({c for c, _i in kb.containers[h]})}
    if t in ("absent_unit", "with_image"):
        n = a["node"]
        if n not in kb.page:
            return {"state": "unknown_entity"}
        members = sorted({gst for _v, gst, _s in kb.guests[n]})
        inv = [x for x in members if x in kb.page]
        not_inv = [x for x in members if x not in kb.page]
        if t == "absent_unit":
            decided = [x for x in inv if kb.units[x]]
            ans = [x for x in decided if a["unit"] not in kb.units[x]]
            cov = {"inventoried": len(decided), "not_inventoried": len(not_inv), "units_not_listed": len(inv) - len(decided)}
        else:
            ans = [x for x in inv if any(i == a["image"] for _c, i in kb.containers[x])]
            cov = {"inventoried": len(inv), "not_inventoried": len(not_inv)}
        return {"answer": sorted(ans), "coverage": cov}
    if t == "agree":
        gst = a["guest"]
        from_page = {kb.attr[gst]["pve_host"]} if gst in kb.page and kb.attr[gst].get("pve_host") else set()
        from_tables = {n for n, rows in kb.guests.items() if any(x == gst for _v, x, _s in rows)}
        nodes = from_page | from_tables
        if not nodes:
            return {"state": "unknown_entity"}
        if len(nodes) > 1:
            return {"answer": "disagree"}
        return {"answer": "agree" if from_page and from_tables else "one_source"}
    if t == "node_os":
        hosts = sorted(s for s, cs in kb.containers.items() if any(i == a["image"] for _c, i in cs))
        if not hosts:
            return {"state": "unknown_entity"}
        nodes = {n for h in hosts for n in kb.nodes_of(h)}
        no_node = [h for h in hosts if not kb.nodes_of(h)]
        vals = sorted({kb.attr[n]["os"] for n in nodes if n in kb.page and kb.attr[n].get("os")})
        return {"answer": vals, "coverage": {"hosts": len(hosts), "hosts_without_node": len(no_node), "nodes": len(nodes),
                                             "nodes_without_os": len([n for n in nodes if n not in kb.page or not kb.attr[n].get("os")])}}
    raise ValueError(t)


def score(res, ref) -> str:
    """research z13_2_solve.score"""
    if "state" in ref:
        return "reference_state"
    if res["state"] != "answered":
        return res["state"]
    if res["answer"] != ref["answer"]:
        return "wrong"
    if ref.get("coverage") is not None and res.get("coverage") != ref["coverage"]:
        return "wrong_coverage"
    return "right"


ARG_NAMES = {"count_guests": ("node",), "count_stopped": ("node",), "count_containers": ("host",), "absent_unit": ("node", "unit"),
             "with_image": ("node", "image"), "agree": ("guest",), "node_os": ("image",)}


def item(goal):
    t, a, b = goal
    return {"type": t, "args": dict(zip(ARG_NAMES[t], (a, b)))}


ORACLE = [tuple(x["goal"]) for x in FIXTURE["research_oracle"][::2] if x["state"] == "answered" and not x["type_error"]]

# the research test's own fact fixture (tests/test_z13_2.py of vi-mcp-z13 8c1632a2), as kb_* lines
RESEARCH_KB = """kb_src("node1.example.org","p-n1","").
kb_src("node2.example.org","p-n2","").
kb_src("vm1.example.org","p-vm1","").
kb_src("vm2.example.org","p-vm2","").
kb_src("vm3.example.org","p-vm3","").
kb_src("bare.example.org","p-bare","").
kb_src("dup.a.example.org","p-dupa","").
kb_src("dup.b.example.org","p-dupb","").
kb("node1.example.org","pve_role","host").
kb("node2.example.org","pve_role","host").
kb("node1.example.org","os","Debian 12").
kb("node2.example.org","os","Debian 13").
kb("vm1.example.org","pve_host","node1").
kb("vm2.example.org","pve_host","node2").
kb("vm3.example.org","pve_host","node1").
kb_guest("node1.example.org","100","qemu","vm1.example.org","running").
kb_guest("node1.example.org","101","qemu","vm2.example.org","stopped").
kb_guest("node1.example.org","102","qemu","ghost.example.org","running").
kb_guest("node1.example.org","VMID","Typ","Name","Status").
kb_guest("node2.example.org","200","qemu","vm2.example.org","running").
kb_unit("vm1.example.org","ssh","enabled").
kb_unit("vm1.example.org","nginx","running").
kb_unit("vm2.example.org","ssh","enabled").
kb_unit("bare.example.org","ssh","enabled").
kb_container("vm1.example.org","web","nginx:1","running").
kb_container("vm2.example.org","web","nginx:1","running").
kb_container("vm2.example.org","db","pg:16","restarting").
kb_container("bare.example.org","web","nginx:1","running").
kb_container("bare.example.org","old","pg:16","Up 3 days").
kb_container("bare.example.org","Name","Image","Zustand").
""".splitlines()
RESEARCH_TEXT = {"p-n1": "# [KB] node1.example.org\n100 | qemu | vm1.example.org | running\n101 | qemu | vm2.example.org | stopped\n"
                         "102 | qemu | ghost.example.org | running",
                 "p-n2": "# [KB] node2.example.org\n200 | qemu | vm2.example.org | running",
                 "p-vm1": "# [KB] vm1.example.org\nProxmox-Host | node1\nweb | nginx:1 | running",
                 "p-vm2": "# [KB] vm2.example.org\nProxmox-Host | node2\nweb | nginx:1 | running\ndb | pg:16 | restarting",
                 "p-vm3": "# [KB] vm3.example.org\nProxmox-Host | node1",
                 "p-bare": "# [KB] bare.example.org\nweb | nginx:1 | running",
                 "p-dupa": "# [KB] dup.a.example.org", "p-dupb": "# [KB] dup.b.example.org"}
RESEARCH_ITEMS = [("count_guests", "node1", None), ("count_stopped", "node1", None), ("count_containers", "vm2", None),
                  ("absent_unit", "node1", "nginx"), ("with_image", "node1", "nginx:1"), ("agree", "vm1", None), ("agree", "vm2", None),
                  ("agree", "vm3", None), ("node_os", "nginx:1", None)]


# ── test 1: fact-builder parity with the research parser ───────────────────────────────────────────────────────────────────────────
def test_1_fact_builder_parity_byte_for_byte():
    """The port against the research pipeline's frozen output on the page fixture: kb lines and Z13 facts (count and sha256 of the
    sorted lines) and the refusal counts. The port's additional skip counts are named apart."""
    want = FIXTURE["research"]
    lines = sorted({x for o in sorted(PAGES) for x in F.parse(o, PAGES[o])[0]})
    F.forget()
    kb, skipped = F.build(PAGES)
    facts = kb.facts(list(kb.by_page))
    assert (len(lines), sha(lines)) == (want["kb_lines"], want["kb_sha256"])
    assert (len(facts), sha(facts)) == (want["facts"], want["facts_sha256"])
    assert dict(sorted(kb.refused.items())) == want["refused"]
    assert {k: v for k, v in skipped.items() if k not in F.NEW_SKIP_REASONS} == want["skipped"]
    # not in the research (it left these out without a count): a guest row of the wrong width, a key value with a separator
    assert {k: skipped[k] for k in F.NEW_SKIP_REASONS} == {"table_row_wrong_width": 1, "value_with_separator": 1}
    assert not kb.dropped


def test_1_research_fact_fixture_refusals():
    """The research test's fact fixture through the port: the same refusals, the same guest order, ambiguity named."""
    kb = F.Kb(RESEARCH_KB)
    assert kb.refused["table_header_row"] == 2 and kb.refused["container_state_not_parsed"] == 1
    assert kb.refused["ambiguous_short_name"] == 1 and "dup" in kb.ambiguous and "dup" not in kb.page
    assert [gst for _v, gst, _s in kb.guests["node1"]] == ["vm1", "vm2", "ghost"]


def test_1_unreadable_fact_line_and_second_value_are_counted():
    kb = F.Kb(['kb_src("a1.example.org","p-a","").', 'kb("a1.example.org","os","x\tbad").', 'kb("a1.example.org","os","A").',
               'kb("a1.example.org","os","B").'])
    assert kb.dropped == Counter(fact_line_not_read=1, second_value_of_a_key=1)
    assert kb.attr["a1"]["os"] == "B"  # as the research: the last line in sorted order wins


# ── test 2: oracle parity with the Python reference and the research's rule outputs ────────────────────────────────────────────────
@pytest.mark.parametrize("goal", RESEARCH_ITEMS)
def test_2_research_items_equal_the_reference(goal):
    kb, pages = F.Kb(RESEARCH_KB), F.Pages(RESEARCH_TEXT)
    for cands in (list(kb.by_page), []):
        res = R.run(kb, pages, cands, goal)
        assert score(res, reference(kb, item(goal))) == "right", res
        assert cands or 1 <= res["rounds"] <= R.CAP


@pytest.mark.parametrize("goal", ORACLE)
def test_2_fixture_goals_equal_the_reference(kb, pages, goal):
    for cands in (list(kb.by_page), []):
        assert score(R.run(kb, pages, cands, goal), reference(kb, item(goal))) == "right"


def test_2_rule_outputs_equal_the_research_run(kb, pages):
    """Every oracle goal of the fixture, from every page and from none: state, answer, coverage, truncation, type error, fetch rounds
    and the final page list equal what the research's run() gave (frozen in the fixture)."""
    for x in FIXTURE["research_oracle"]:
        goal = tuple(x["goal"]) if x["goal"] else None
        res = R.run(kb, pages, list(kb.by_page) if x["cands"] == "all" else [], goal)
        mine = json.loads(json.dumps({k: res.get(k) for k in ("state", "answer", "coverage", "truncated", "type_error", "rounds", "pages")}))
        assert mine == {k: x[k] for k in mine}, (goal, x["cands"])


def test_2_research_named_states_and_mention(kb):
    k, pages = F.Kb(RESEARCH_KB), F.Pages(RESEARCH_TEXT)
    assert R.run(k, pages, [], ("count_guests", "nosuch", None))["state"] == "unknown_entity"
    assert R.run(k, pages, [], ("count_guests", "dup", None))["state"] == "ambiguous_entity"
    assert R.run(k, pages, [], ("node_os", "nosuch:1", None))["state"] == "unknown_entity"
    assert R.run(k, pages, [], None)["state"] == "no_goal"
    assert R.run(k, pages, [], ("node_os", "nginx:1", None), cap=1)["state"] == "fetch_cap_reached"
    assert R.run(k, pages, list(k.by_page), ("absent_unit", "vm1", "ssh"))["type_error"] == ["count_of_a_non_node"]
    assert pages.mention("vm1")[0] == ["p-n1", "p-vm1"]


def test_2_goal_parse_grammar_and_gazetteer(kb):
    """research test_goal_parse_grammar_and_gazetteer and test_entity_names_restricted_to_the_question"""
    assert R.parse_goal('goal(count_guests,"node1",none)') == (("count_guests", "node1", None), None)
    assert R.parse_goal('goal(absent_unit, "node1", "nginx").') == (("absent_unit", "node1", "nginx"), None)
    assert R.parse_goal('goal(absent_unit,"node1",none).')[1] == "type_outside_vocabulary"
    assert R.parse_goal('goal(count_guests,"node1","x").')[1] == "type_outside_vocabulary"
    assert R.parse_goal("Three guests.")[1] == "parse_error" and R.parse_goal("goal(none).") == (None, None)
    assert R.mentioned("Which VMs on node1 run nginx:1?", kb.known_images()) == ["nginx:1"]
    assert R.mentioned("Welches OS nutzen die Hosts mit einem nginx:1-Container?", kb.known_images()) == ["nginx:1"]
    # a "name:tag" entry also matches with whitespace for its last colon (Z13 LVc reading, 04.12.2026); everything else unchanged
    gz = ["nginx", "nginx:alpine", "nginx:latest", "nginx:1.27-alpine", "haproxy", "haproxy:latest", "reg.example:443/app:v2",
          "user@44200"]
    assert R.mentioned("vms on node1 with nginx alpine container", gz) == ["nginx:alpine", "nginx"]
    assert R.mentioned("node1 vms mit container haproxy latest", gz) == ["haproxy:latest", "haproxy"]
    assert R.mentioned("node1 guests running nginx 1.27-alpine", gz) == ["nginx:1.27-alpine", "nginx"]
    assert R.mentioned("node1 vms mit nginx alpine-Container", gz) == ["nginx:alpine", "nginx"]
    assert R.mentioned("vms with nginx:alpine", gz) == ["nginx:alpine", "nginx"]  # the colon form as before
    assert R.mentioned("vms running reg.example:443/app v2", gz) == ["reg.example:443/app:v2"]  # only the LAST colon may be a space
    # negatives: a bare name offers what it did before; the space form needs the whole tag as a word
    assert R.mentioned("which vms on node1 run nginx", gz) == ["nginx"]
    assert R.mentioned("vms with nginx and alpine linux", gz) == ["nginx"]
    assert R.mentioned("vms with nginx alpinex", gz) == ["nginx"]
    assert R.mentioned("vms with nginx\nalpine", gz) == ["nginx"]
    assert R.mentioned("vms running reg.example 443/app v2", gz) == []
    assert R.mentioned("node1 vms mit dienst user@44200", gz) == ["user@44200"]
    gr = R.gbnf(["node1"], [], ["nginx:1"])
    assert '"with_image," ent "," img' in gr and "absent_unit" not in gr and 'img ::= "\\"nginx:1\\""' in gr
    assert R.gbnf([], [], []) == 'root ::= "goal(none)."'
    page = kb.page["node1"]
    assert "node1" in R.names_for(kb, [page], "How many guests are listed?") and len(R.names_for(kb, [page], "How many guests?")) > 1
    assert R.names_for(kb, [page], "How many guests does node1 list?") == ["node1"]
    assert R.in_question("node1", "Wie viele node1-Container?") and not R.in_question("node1", "node10 and xnode1")


# ── test 4: justification ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _elements(res):
    a = res["answer"]
    if isinstance(a, int) and not isinstance(a, bool):
        return [f"count({a})"]
    if isinstance(a, str):
        return [a]
    return list(a or [])


@pytest.mark.parametrize("goal", ORACLE)
def test_4_every_answer_element_and_coverage_count_names_its_pages(kb, pages, goal):
    res = R.answer(kb, pages, list(kb.by_page), goal)
    assert res["raw_state"] == "answered"
    used = set(res["pages"])
    why = {}
    for e, o in res["why"]:
        assert o in used and o in kb.by_page  # a page at hand, stated by the fact set
        why.setdefault(str(e), set()).add(o)
    for e in _elements(res):
        assert why.get(e), (goal, e, res["why"])
    if goal[0] in ("count_guests", "count_stopped", "count_containers"):  # the counted rows, each with its page
        assert sum(1 for e in why if e.startswith("item(")) == res["answer"]
    for kind, n in res["coverage"].items():
        counted = {x for k, x, o in res["cov_why"] if k == kind}
        assert len(counted) == n, (goal, kind)
        assert all(o in used for k, _x, o in res["cov_why"] if k == kind)


def test_4_agree_both_names_each_node_with_its_page(kb, pages):
    res = R.answer(kb, pages, list(kb.by_page), ("agree", "vm2", None))
    assert res["state"] == "both"
    assert set(res["claims"]) == {("node1", kb.page["node1"]), ("node2", kb.page["node2"]), ("node2", kb.page["vm2"])}


# ── test 5: named states, end to end through vi_recall ────────────────────────────────────────────────────────────────────────────
GOALS = {  # question → the goal atom the test model writes for it
    "How many guests does node1 list?": 'goal(count_guests,"node1",none).',
    "How many guests does ghost list?": 'goal(count_guests,"ghost",none).',
    "How many containers run on dup?": 'goal(count_containers,"dup",none).',
    "Do the pages agree on the node of vm2?": 'goal(agree,"vm2",none).',
    "Do the pages agree on the node of vm1?": 'goal(agree,"vm1",none).',
    "Which OS do the nodes behind pg:16 run?": 'goal(node_os,"pg:16",none).',
    "Which OS do the nodes behind nginx:1 run?": 'goal(node_os,"nginx:1",none).',
    "How many guests are on vm1, roughly?": "goal(none).",
    "Which guests of node1 lack ssh?": 'goal(absent_unit,"vm1","ssh").',
}


@pytest.fixture()
def store(gd, monkeypatch):
    """The fixture pages as label:kb-inventar objects (shared), a test model, and the shadow switched on."""
    F.forget()
    for oid, text in PAGES.items():
        g.new_object("insight", f"[KB] inventory page {oid}", ["label:kb-inventar", "source_kind:confluence"], {"content": text},
                     instance="a", visibility="shared", oid=oid, link=False)
    calls = []

    def call(messages, grammar):
        q = messages[1]["content"].rsplit("Question: ", 1)[1]
        calls.append({"question": q, "grammar": grammar, "messages": messages})
        return {"text": GOALS.get(q, "goal(none)."), "s": 0.01, "prompt_tokens": 100, "completion_tokens": 9, "finish": "stop",
                "grammar": True}
    monkeypatch.setattr(S, "client_fn", lambda cfg: call)
    monkeypatch.setattr(S, "server_model_fn", lambda: {"url": "http://model.example.org/v1", "model": "test"})
    monkeypatch.setattr(S, "MODE", "shadow")
    monkeypatch.setattr(S, "DAILY_MAX", 50)
    monkeypatch.setattr(S, "SHARE", 1.0)
    yield calls
    F.forget()


def _recall(question, instance="a", **kw):
    s = session.begin(instance, "test")
    with session.on_behalf(s):
        return str(tools.call_tool("vi_recall", {"filter": question, "limit": 4, **kw}, instance, True))


def _records():
    S._tables()
    with g.lock:
        rows = g.db().execute("SELECT sid, state, reason, qtype, model_calls, data FROM inventory_shadow ORDER BY ts").fetchall()
    return [{"sid": r[0], "state": r[1], "reason": r[2], "qtype": r[3], "model_calls": int(r[4]), "data": json.loads(r[5])} for r in rows]


def test_5_named_states_reach_the_record_as_what_they_are(store, monkeypatch):
    expect = {
        "How many guests does node1 list?": ("answered", ""),
        "How many guests does ghost list?": ("unknown_entity", ""),
        "How many containers run on dup?": ("ambiguous_entity", ""),
        "Do the pages agree on the node of vm2?": ("both", "the guest's own page and a node table name different nodes"),
        "Which OS do the nodes behind pg:16 run?": ("both", "a host running the image is placed on two nodes"),
        "How many guests are on vm1, roughly?": ("no_goal", "goal(none)"),
        "Which guests of node1 lack ssh?": ("no_goal", "count_of_a_non_node"),  # three rounds, the type error stays
    }
    for q in expect:
        _recall(q)
    got = {r["sid"]: r for r in _records()}
    with g.lock:
        logged = dict(g.db().execute("SELECT sid, query FROM search_log").fetchall())
    by_q = {logged[sid]: r for sid, r in got.items()}
    for q, (state, reason) in expect.items():
        assert (by_q[q]["state"], by_q[q]["reason"]) == (state, reason), q
    assert by_q["How many guests does node1 list?"]["data"]["answer"] == 4
    assert by_q["Which guests of node1 lack ssh?"]["model_calls"] == R.ROUNDS
    assert all(r["data"]["answer"] is None for q, r in by_q.items() if expect[q][0] in ("unknown_entity", "ambiguous_entity", "no_goal"))


def test_5_fetch_cap_truncation_and_enumeration_are_incomplete(store, monkeypatch):
    monkeypatch.setattr(R, "CAP", 0)  # node_os needs fetch rounds: the cap stops it
    _recall("Which OS do the nodes behind nginx:1 run?")
    monkeypatch.setattr(R, "CAP", 3)
    monkeypatch.setattr(F.Pages, "MENTION_MAX", 1)  # vm1 is named on two pages: the mention search is cut
    _recall("Do the pages agree on the node of vm1?")
    monkeypatch.setattr(F.Pages, "MENTION_MAX", 50)
    monkeypatch.setattr(R, "_rules_text", R.rules() + "\n{ z13_test_a; z13_test_b; z13_test_c }.\n")  # 8 answer sets, limit 2
    _recall("How many guests does node1 list?")
    states = [(r["state"], r["reason"]) for r in _records()]
    assert states == [("incomplete", "fetch_cap_reached"), ("incomplete", "truncated"), ("incomplete", "enumeration (type check)")]
    assert all(r["data"].get("answer") in (None, ["Debian 12", "Debian 13"], "agree") for r in _records())
    # enumeration in the answer itself (not the type check): the answer path names it too
    kb, pages = F.build(PAGES)[0], F.Pages(PAGES)
    res = R.answer(kb, pages, list(kb.by_page), ("count_guests", "node1", None))
    assert (res["state"], res["reason"], res["answer"]) == ("incomplete", "enumeration", None)


def test_5_cap_sample_model_and_failure_states_are_counted(store, monkeypatch):
    monkeypatch.setattr(S, "DAILY_MAX", 1)
    _recall("How many guests does node1 list?")  # one call: under the cap
    _recall("How many guests does node1 list?")  # the cap is reached: skipped_cap, no call
    monkeypatch.setattr(S, "SHARE", 0.0)
    _recall("How many guests does node1 list?")
    monkeypatch.setattr(S, "SHARE", 1.0)
    monkeypatch.setattr(S, "DAILY_MAX", 50)
    monkeypatch.setattr(S, "server_model_fn", lambda: None)
    _recall("How many guests does node1 list?")
    monkeypatch.setattr(S, "server_model_fn", lambda: {"url": "http://model.example.org/v1"})

    def broken(messages, grammar):
        raise OSError("connection refused")
    monkeypatch.setattr(S, "client_fn", lambda cfg: broken)
    _recall("How many guests does node1 list?")
    _recall("What is the weather like?")  # no type cue
    _recall("How many guests does node77 list?")  # a cue, but no name the inventory knows
    assert [r["state"] for r in _records()] == ["answered", "skipped_cap", "skipped_sample", "no_model", "model_error"]
    c = S.stats()["counts"]
    assert c["checked"] == 7 and c["candidate"] == 5 and c["model_calls"] == 2  # the broken call was reserved before it failed
    assert c["not_candidate:no_type_cue"] == 1 and c["not_candidate:no_known_name"] == 1
    assert c["skipped_cap"] == 1 and c["skipped_sample"] == 1 and c["model_error:OSError"] == 1
    line = S.line()
    assert "7 searches checked, 5 candidates" in line and "skipped_cap 1" in line and "answered 1" in line
    assert "inventory rules (Z13 stage A)" in tools.call_tool("vi_stats", {}, "a", True)


def test_5_record_holds_no_question_text_and_no_names(store):
    q = "How many guests does node1 list?"
    _recall(q)
    _recall("Do the pages agree on the node of vm2?")
    with g.lock:
        raw = " ".join(r[0] for r in g.db().execute("SELECT data FROM inventory_shadow").fetchall())
        logged = g.db().execute("SELECT sid FROM search_log WHERE query = ?", (q,)).fetchone()[0]
    for name in ("node1", "node2", "example.org", q):  # (the fixture's page ids carry short names; real ones are hashes)
        assert name not in raw
    rec = _records()[0]
    assert rec["sid"] == logged and rec["data"]["args"] == [{"page": "insight:doc-n1"}, None]
    assert set(rec["data"]["why_pages"]) == {"insight:doc-n1"} and rec["data"]["rounds"][0]["prompt_tokens"] == 100


def test_5_the_model_gets_the_grammar_and_the_question_names(store):
    _recall("How many guests does node1 list?")
    call = store[-1]
    assert 'ent ::= "\\"node1\\""' in call["grammar"]
    assert call["messages"][0]["content"] == R.SYSTEM and "Names: node1" in call["messages"][1]["content"]


def test_5_model_request_has_no_token_cap_and_falls_back_without_grammar(monkeypatch):
    import urllib.error
    from clingo_object import agent
    sent = []

    def post(url, body, headers=None, timeout=300, opener=None):
        sent.append(body)
        if "grammar" in body:
            raise urllib.error.HTTPError(url, 400, "grammar not supported", {}, None)
        return {"choices": [{"message": {"content": 'goal(count_guests,"node1",none).'}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 8}}
    monkeypatch.setattr(agent, "chat_post", post)
    monkeypatch.setattr(S, "client_fn", None)
    r = S.model_client({"url": "http://model.example.org/v1", "model": "m"})([{"role": "user", "content": "x"}], 'root ::= "a"')
    assert r["text"] == 'goal(count_guests,"node1",none).' and r["grammar"] is False and r["prompt_tokens"] == 50
    assert sent[0]["grammar"] == 'root ::= "a"' and "grammar" not in sent[1]
    for body in sent:
        assert body["temperature"] == 0 and body["chat_template_kwargs"] == {"enable_thinking": False}
        assert not {"max_tokens", "n_predict", "max_completion_tokens"} & set(body)


def test_intent_check_cues():
    assert S.cue("Wie viele Gäste hat node1?") == "count"
    assert S.cue("Which containers run on vm1") == "containers"
    assert S.cue("Welches Betriebssystem läuft auf dem Knoten?") == "os"
    assert S.cue("hosts with nginx:1 image") == "image"
    assert S.cue("Stimmt die Seite von vm2?") == "agree"
    assert S.cue("the weather in the hostname list") is None and S.cue("costume of vm1") is None


# ── test 3: visibility ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_3_a_page_private_to_another_instance_yields_no_fact_and_changes_no_answer(store):
    hidden = "# [KB] node9.example.org\n## node9 > Serverinformationen\nProxmox-Rolle | host\n## node9 > Proxmox Gäste\n" \
             "VMID | Typ | Name | Status\n900 | qemu | vm1.example.org | running\n"
    g.new_object("insight", "[KB] inventory page node9", ["label:kb-inventar"], {"content": hidden}, instance="b",
                 visibility="private", oid="insight:doc-n9", link=False)
    kb_a = F.for_viewer("a")[0]
    kb_b = F.for_viewer("b")[0]
    assert "insight:doc-n9" not in kb_a.by_page and "node9" not in kb_a.known_names()
    assert sha(kb_a.facts(list(kb_a.by_page))) == FIXTURE["research"]["facts_sha256"]  # exactly the shared pages' facts
    assert "insight:doc-n9" in kb_b.by_page  # the owner sees it ...
    pa, pb = F.for_viewer("a")[1], F.for_viewer("b")[1]
    goal = ("agree", "vm1", None)
    assert R.answer(kb_a, pa, [], goal)["answer"] == "agree"
    assert R.answer(kb_b, pb, [], goal)["state"] == "both"  # ... and for its owner it changes the answer, so it would matter
    _recall("Do the pages agree on the node of vm1?", instance="a")
    _recall("How many guests does node9 list?", instance="a")  # the hidden node's name is no known name for a
    recs = _records()
    assert [r["state"] for r in recs] == ["answered"] and "insight:doc-n9" not in json.dumps(recs)
    assert S.stats()["counts"]["not_candidate:no_known_name"] == 1


def test_3_archived_and_quarantined_pages_yield_no_fact(store):
    o = g.load("insight:doc-vm4")
    o.mode = "archived"
    g.save(o)
    q = g.load("insight:doc-bare")
    q.mode = "quarantine"
    g.save(q)
    kb = F.for_viewer("a")[0]
    assert "insight:doc-vm4" not in kb.by_page and "insight:doc-bare" not in kb.by_page


def test_3_facts_are_cached_per_content_hash(store, monkeypatch):
    seen = []
    real = F.parse
    monkeypatch.setattr(F, "parse", lambda oid, text: seen.append(oid) or real(oid, text))
    F.forget()
    F.for_viewer("a")
    n = len(seen)
    F.for_viewer("a")
    assert len(seen) == n == len(PAGES)  # the second build parses nothing again
    o = g.load("insight:doc-vm4")
    o.data["content"] = o.data["content"] + "IPv4-Adressen | 192.0.2.44\n"
    g.save(o)
    kb = F.for_viewer("a")[0]
    assert seen[n:] == ["insight:doc-vm4"] and "192.0.2.44" in kb.ips["vm4"]


# ── test 6: off = unchanged, and the shadow changes no answer ─────────────────────────────────────────────────────────────────────
def test_6_off_never_enters_the_rule_path(store, monkeypatch):
    monkeypatch.setattr(S, "MODE", "off")

    def trap(*a, **k):
        raise AssertionError("the rule path ran although inventory_rules = off")
    for mod, name in ((S, "observe"), (F, "for_viewer"), (R, "translate"), (R, "solve")):
        monkeypatch.setattr(mod, name, trap)
    _recall("How many guests does node1 list?")
    assert store == []
    with g.lock:
        assert g.db().execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'inventory_shadow'").fetchone() is None


def test_6_shadow_returns_exactly_the_answer_the_search_formed(store, monkeypatch):
    formed = []
    real = tools._recall_answer

    def capture(*a, **k):
        formed.append(real(*a, **k))
        return formed[-1]
    monkeypatch.setattr(tools, "_recall_answer", capture)
    for q in GOALS:
        out = _recall(q)
        assert out == formed[-1]  # the returned text is the one formed before the shadow ran, byte for byte
        assert not re.search(r"inventory|shadow|goal\(|answered", out.split("\n")[0])
    assert len(_records()) == len(GOALS) and store  # and the shadow did run each time


def test_6_off_and_shadow_give_the_same_text_on_identical_memories(tmp_path, monkeypatch):
    """Two fresh memories with the same pages, the same search: once off, once shadow — the same bytes (apart from the object
    timestamps, which differ by the milliseconds between the two memories)."""
    monkeypatch.setattr(S, "client_fn", lambda cfg: lambda m, gr: {"text": 'goal(count_guests,"node1",none).', "s": 0.0})
    monkeypatch.setattr(S, "server_model_fn", lambda: {"url": "http://model.example.org/v1"})
    outs = {}
    for mode in ("off", "shadow"):
        g.open_db(tmp_path / f"{mode}.db")
        session.end_all("interrupted")
        F.forget()
        monkeypatch.setattr(S, "MODE", mode)
        for oid, text in sorted(PAGES.items()):
            g.new_object("insight", f"[KB] inventory page {oid}", ["label:kb-inventar"], {"content": text}, instance="a",
                         visibility="shared", oid=oid, link=False)
        outs[mode] = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d", "TS", _recall("How many guests does node1 list?"))
        session.end_all("interrupted")
        g.close_db()
    assert outs["off"] == outs["shadow"]


# ── retention ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_records_follow_the_search_log_retention(store):
    _recall("How many guests does node1 list?")
    with g.lock:
        g.db().execute("UPDATE inventory_shadow SET ts = '2000-01-01T00:00:00.000+00:00'")
        g.db().execute("UPDATE search_log SET ts = '2000-01-01T00:00:00.000+00:00'")
        g.db().commit()
    evaluation.cleanup_log()
    assert _records() == []


def test_every_package_ships_the_rules_file():
    """vi_mcp/rules/inventory.lp is package data: every build that copies vi_mcp/*.py also copies it (macOS installs the whole tree)."""
    root = Path(__file__).resolve().parent.parent
    assert R.RULES.is_file() and R.RULES.relative_to(root / "vi_mcp").as_posix() == "rules/inventory.lp"
    for build in ("deploy/debian/build.sh", "deploy/rpm/build.sh", "deploy/arch/PKGBUILD.in", "deploy/windows/build.sh"):
        text = (root / build).read_text()
        assert "vi_mcp/*.py" in text and "vi_mcp/rules/*.lp" in text, build
    assert 'Name="rules"' in (root / "deploy/windows/build.sh").read_text()  # its own MSI directory below vi_mcp


def test_type_check_rejects_entities_the_inventory_does_not_know(kb, pages):
    """Z13-6 O5 (05.12.2026): an unknown machine, unit or image is a type error of the goal step; known ones are unchanged, run()'s
    output is unchanged (the research parity test above), and an ambiguous short name stays the named state ambiguous_entity."""
    every = list(kb.by_page)
    # unknown host / unit / image
    assert R.type_check(kb, pages, every, ("count_guests", "v3", None)) == ["unknown_name"]
    assert R.type_check(kb, pages, every, ("with_image", "v3", "nginx:1")) == ["unknown_name"]
    assert R.type_check(kb, pages, every, ("absent_unit", "node1", "nosuchunit")) == ["unknown_unit"]
    assert R.type_check(kb, pages, every, ("with_image", "node1", "nginx:2")) == ["unknown_image"]
    assert R.type_check(kb, pages, every, ("node_os", "nosuch:1", None)) == ["unknown_image"]
    assert R.type_check(kb, pages, every, ("absent_unit", "v3", "nosuchunit")) == ["unknown_name", "unknown_unit"]
    # known ones: exactly the solver's verdict as before
    for goal in (("count_guests", "node1", None), ("count_stopped", "node1", None), ("with_image", "node1", "nginx:1"),
                 ("absent_unit", "node1", "ssh"), ("node_os", "nginx:1", None), ("agree", "vm1", None),
                 ("absent_unit", "vm1", "ssh"), ("count_guests", "dup", None)):
        assert R.type_check(kb, pages, every, goal) == sorted(R.run(kb, pages, every, goal, cap=0).get("type_error") or []), goal
    assert R.type_check(kb, pages, every, ("absent_unit", "vm1", "ssh")) == ["count_of_a_non_node"]
    assert R.type_check(kb, pages, every, None) == []
    # run() itself does not report the entity check; the named state of an unknown entity stays
    assert R.run(kb, pages, [], ("count_guests", "v3", None))["type_error"] == []
    assert R.run(kb, pages, [], ("count_guests", "v3", None))["state"] == "unknown_entity"
    assert "inventory knows no machine" in R.feedback("unknown_name")
