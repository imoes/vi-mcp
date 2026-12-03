"""The VI logic path through vi_machine: ask.inventory QUESTION → goal atom → facts of the pages the asker may see → clingo → one named
state, a value only when answered, the derivation with it (PLAN_VI_LOGIC_PATH). Off by default; the page set is pinned by digest."""
import json
from pathlib import Path

import pytest

pytest.importorskip("clingo")
from vi_mcp import inventory_facts as F  # noqa: E402
from vi_mcp import inventory_logic as L  # noqa: E402
from vi_mcp import inventory_shadow as S  # noqa: E402
from vi_mcp import machine, machine_runtime  # noqa: E402
from vi_mcp import memory as g  # noqa: E402

PAGES = json.loads((Path(__file__).resolve().parent / "fixtures" / "inventory_pages.json").read_text())["pages"]
Q = "How many guests does the Proxmox node node1 list?"  # a Z13-2 template form (count_guests)


@pytest.fixture()
def world(gd, monkeypatch):
    F.forget()
    for oid, text in PAGES.items():
        g.new_object("insight", f"[KB] inventory page {oid}", ["label:kb-inventar", "source_kind:confluence"], {"content": text},
                     instance="a", visibility="shared", oid=oid, link=False)
    monkeypatch.setattr(L, "MODE", "on")
    monkeypatch.setattr(L, "TRANSLATOR", "parser")
    monkeypatch.setattr(L, "COUNTS", {})
    machine.call("a", {"action": "create", "name": "inv"})
    yield
    F.forget()


def ask(q, **payload):
    return machine.call("a", {"action": "execute", "name": "inv", "instruction": f"ask.inventory {q}", **({"payload": payload} if payload else {})})


def test_off_by_default_answers_nothing_and_says_why(world, monkeypatch):
    monkeypatch.setattr(L, "MODE", "off")
    r = ask(Q)
    assert r["state"] == "off" and r["value"] is None and "logic_path" in r["reason"] and r["receipt"]


def test_a_template_question_is_answered_with_its_derivation_and_the_pin(world):
    r = ask(Q)
    assert r["state"] == "answered" and r["value"] is not None and r["goal"] == 'goal(count_guests,"node1",none).'
    assert r["why"] or r["cov_why"]  # every answer names the pages it rests on
    assert all(isinstance(x[-1], str) and x[-1] in PAGES for x in r["why"] + r["cov_why"])
    assert r["pin"]["pages"] == len(PAGES) and r["caveat"].startswith("stage: unvalidated")
    # the pin is part of the machine state, so of its hash
    o = machine._load("a", "inv")
    assert o.data["state"]["inventory_pin"] == r["pin"] and r["state_hash"] == machine.state_hash(o.data["state"])
    again = ask(Q)
    assert again["value"] == r["value"] and again["facts_sha256"] == r["facts_sha256"]  # same pinned world, same answer


def test_named_states_are_never_answers(world):
    for q, want in (("How many guests does the Proxmox node ghost list?", "unknown_entity"),
                    ("How many Docker containers run on dup?", "ambiguous_entity"),
                    ("how many vms does node1 have right now?", "no_goal")):
        r = ask(q)
        assert r["state"] == want and r["value"] is None, (q, r["state"], r.get("reason"))
    assert ask("how many vms does node1 have right now?")["reason"] == "no_template_match"
    assert any(k.startswith("no_goal:no_template_match") for k in L.COUNTS[sorted(L.COUNTS)[-1]])  # the observation point


def test_a_changed_page_is_named_until_the_pin_is_refreshed(world):
    first = ask(Q)
    oid = next(iter(PAGES))
    o = g.load(oid)
    o.data["content"] = o.data["content"] + "\n"
    g.save(o)
    F.forget()
    r = ask(Q)
    assert r["state"] == "incomplete" and r["reason"].startswith("world_changed") and r["value"] is None
    r = ask(Q, refresh=True)
    assert r["state"] == "answered" and r["pin"]["digest"] != first["pin"]["digest"]


def test_a_page_the_asker_may_not_see_is_not_in_the_world(world):
    g.new_object("insight", "[KB] private page", ["label:kb-inventar"], {"content": "x"}, instance="b", visibility="private",
                 oid="insight:privatepage", link=False)
    F.forget()
    assert ask(Q, refresh=True)["pin"]["pages"] == len(PAGES)


def test_translators_small_refused_and_large_named_unmeasured(world, monkeypatch):
    monkeypatch.setattr(L, "TRANSLATOR", "small")
    r = ask(Q)
    assert r["state"] == "translator_unavailable" and r["value"] is None
    monkeypatch.setattr(L, "TRANSLATOR", "large")
    monkeypatch.setattr(S, "server_model_fn", lambda: {"url": "http://model.example.org/v1", "model": "test"})
    monkeypatch.setattr(S, "client_fn", lambda cfg: lambda msgs, grammar: {"text": 'goal(count_guests,"node1",none).', "s": 0.01})
    r = ask("count please the guests of node1")  # free phrasing: the large model writes the goal
    assert r["state"] == "answered" and "unmeasured on production phrasing" in r["caveat"] and len(r["rounds"]) == 1


def test_a_world_with_a_pin_round_trips_and_a_bad_pin_is_refused():
    w = {"objects": {}, "rules": {}, "inventory_pin": {"digest": "ab" * 32, "pages": 3}}
    assert machine_runtime.validate_world(w, 10)["inventory_pin"]["pages"] == 3
    with pytest.raises(ValueError, match="inventory pin"):
        machine_runtime.validate_world({**w, "inventory_pin": {"digest": 1, "pages": 3}}, 10)
