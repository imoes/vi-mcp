"""scripts/z13_2_kb.py + z13_2_rules.lp + z13_2_solve.py (PREREG_Z13_2 §3–4) on synthetic facts. Example names only; no network."""
import importlib.util
from collections import Counter
import sys
from pathlib import Path

import pytest

clingo = pytest.importorskip("clingo")
SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


zk = _load("z13_2_kb")
zs = _load("z13_2_solve")

KB = """kb_src("node1.example.org","p-n1","").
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
"""
TEXT = {"p-n1": "# [KB] node1.example.org\n100 | qemu | vm1.example.org | running\n101 | qemu | vm2.example.org | stopped\n"
                "102 | qemu | ghost.example.org | running",
        "p-n2": "# [KB] node2.example.org\n200 | qemu | vm2.example.org | running",
        "p-vm1": "# [KB] vm1.example.org\nProxmox-Host | node1\nweb | nginx:1 | running",
        "p-vm2": "# [KB] vm2.example.org\nProxmox-Host | node2\nweb | nginx:1 | running\ndb | pg:16 | restarting",
        "p-vm3": "# [KB] vm3.example.org\nProxmox-Host | node1",
        "p-bare": "# [KB] bare.example.org\nweb | nginx:1 | running",
        "p-dupa": "# [KB] dup.a.example.org", "p-dupb": "# [KB] dup.b.example.org"}


@pytest.fixture()
def kb(tmp_path):
    p = tmp_path / "kb.lp"
    p.write_text(KB)
    return zk.Kb2(p)


@pytest.fixture()
def pages():
    return zs.Pages(TEXT)


ITEMS = [
    ("count_guests", {"node": "node1"}, ("count_guests", "node1", None)),
    ("count_stopped", {"node": "node1"}, ("count_stopped", "node1", None)),
    ("count_containers", {"host": "vm2"}, ("count_containers", "vm2", None)),
    ("absent_unit", {"node": "node1", "unit": "nginx"}, ("absent_unit", "node1", "nginx")),
    ("with_image", {"node": "node1", "image": "nginx:1"}, ("with_image", "node1", "nginx:1")),
    ("agree", {"guest": "vm1"}, ("agree", "vm1", None)),
    ("agree", {"guest": "vm2"}, ("agree", "vm2", None)),
    ("agree", {"guest": "vm3"}, ("agree", "vm3", None)),
    ("node_os", {"image": "nginx:1"}, ("node_os", "nginx:1", None)),
]


def test_parser_defects_are_refused_and_counted(kb):
    assert kb.refused["table_header_row"] == 2 and kb.refused["container_state_not_parsed"] == 1
    assert kb.refused["ambiguous_short_name"] == 1 and "dup" in kb.ambiguous and "dup" not in kb.page
    assert [g for _v, g, _s in kb.guests["node1"]] == ["vm1", "vm2", "ghost"]


def test_reference_values(kb):
    ref = lambda t, a: zk.reference(kb, {"type": t, "args": a})  # noqa: E731
    assert ref("count_guests", {"node": "node1"}) == {"answer": 3}
    assert ref("count_stopped", {"node": "node1"}) == {"answer": 1}
    assert ref("count_containers", {"host": "vm2"}) == {"answer": 2}
    r = ref("absent_unit", {"node": "node1", "unit": "nginx"})
    assert r == {"answer": ["vm2"], "coverage": {"inventoried": 2, "not_inventoried": 1, "units_not_listed": 0}}
    assert ref("with_image", {"node": "node1", "image": "nginx:1"})["answer"] == ["vm1", "vm2"]
    assert ref("agree", {"guest": "vm1"}) == {"answer": "agree"}
    assert ref("agree", {"guest": "vm2"}) == {"answer": "disagree"}      # own page node2, tables node1 and node2
    assert ref("agree", {"guest": "vm3"}) == {"answer": "one_source"}
    r = ref("node_os", {"image": "nginx:1"})
    assert r["answer"] == ["Debian 12", "Debian 13"] and r["coverage"]["hosts_without_node"] == 1


@pytest.mark.parametrize("typ,args,goal", ITEMS)
def test_rules_with_all_pages_equal_the_reference(kb, pages, typ, args, goal):
    item = {"type": typ, "args": args}
    res = zs.run(kb, pages, list(kb.by_page), goal)
    assert zs.score(item, res, zk.reference(kb, item)) == "right", res


@pytest.mark.parametrize("typ,args,goal", ITEMS)
def test_fetch_from_nothing_reaches_the_reference(kb, pages, typ, args, goal):
    item = {"type": typ, "args": args}
    res = zs.run(kb, pages, [], goal)
    assert zs.score(item, res, zk.reference(kb, item)) == "right", res
    assert 1 <= res["rounds"] <= zs.CAP


def test_named_states(kb, pages):
    assert zs.run(kb, pages, [], ("count_guests", "nosuch", None))["state"] == "unknown_entity"
    assert zs.run(kb, pages, [], ("count_guests", "dup", None))["state"] == "ambiguous_entity"
    assert zs.run(kb, pages, [], ("node_os", "nosuch:1", None))["state"] == "unknown_entity"
    assert zs.run(kb, pages, [], None)["state"] == "no_goal"
    assert zs.run(kb, pages, [], ("node_os", "nginx:1", None), cap=1)["state"] == "fetch_cap_reached"
    assert zs.run(kb, pages, list(kb.by_page), ("absent_unit", "vm1", "ssh"))["type_error"] == ["count_of_a_non_node"]


def test_mention_is_a_whole_word_and_capped(pages, monkeypatch):
    assert pages.mention("vm1")[0] == ["p-n1", "p-vm1"]           # not vm10-like prefixes, not the title of other pages
    monkeypatch.setattr(zs, "MENTION_MAX", 1)
    assert pages.mention("nginx:1") == (["p-bare"], True)


def test_items_split_by_anchor_and_reference_attached(kb):
    import json as _json
    zi = _load("z13_2_items")
    templates = _json.loads((SCRIPTS / "z13_2_templates.json").read_text())
    for typ, langs in templates.items():
        if typ.startswith("_"):
            continue
        assert set(langs) == {"en", "de"} and all(len(f) == 3 for f in langs.values())
    items, account = zi.build(kb, templates)
    dev_nodes = {i["args"]["node"] for i in items["dev"] if "node" in i["args"]}
    test_nodes = {i["args"]["node"] for i in items["test"] if "node" in i["args"]}
    assert not dev_nodes & test_nodes                                   # disjoint by anchor
    assert all("reference" in i and "{" not in i["question"] for s in items.values() for i in s)
    per_anchor = Counter((i["type"], i["anchor"]) for i in items["test"])
    assert set(per_anchor.values()) <= {2}                              # two items per test anchor (one per language)


def test_agree_items_never_anchor_on_a_node(tmp_path):
    """Development change 7: a Proxmox node's page names itself as "Proxmox-Host"; it is not a VM, so no agree item asks about it,
    and the ids of the other items stay where they were (the left-out item's id stays unused; on the real store the regenerated
    sets were byte-identical apart from the left-out items, PREREG_Z13_2 §8)."""
    import json as _json
    zi = _load("z13_2_items")
    templates = _json.loads((SCRIPTS / "z13_2_templates.json").read_text())
    p = tmp_path / "kb.lp"
    p.write_text(KB + 'kb("node1.example.org","pve_host","node1").\nkb("node2.example.org","pve_host","node2").\n')
    items, account = zi.build(zk.Kb2(p), templates)
    agree = [i for s in items.values() for i in s if i["type"] == "agree"]
    assert agree and not {i["args"]["guest"] for i in agree} & {"node1", "node2"}
    assert sum(v for k, v in account.items() if k.endswith("excluded_node_anchor")) > 0
    for side, its in items.items():
        ids = sorted(int(i["id"].rsplit("-", 1)[1]) for i in its)
        gaps = set(range(ids[-1] + 1)) - set(ids)                      # each gap is one left-out item, counted in the account
        assert len(gaps) <= account.get(f"agree/{side}/excluded_node_anchor", 0) and len(set(ids)) == len(ids)


def test_goal_parse_grammar_and_gazetteer(kb):
    zg = _load("z13_2_goal")
    assert zg.parse('goal(count_guests,"node1",none)') == (("count_guests", "node1", None), None)
    assert zg.parse('goal(absent_unit, "node1", "nginx").') == (("absent_unit", "node1", "nginx"), None)
    assert zg.parse('goal(absent_unit,"node1",none).')[1] == "type_outside_vocabulary"
    assert zg.parse('goal(count_guests,"node1","x").')[1] == "type_outside_vocabulary"
    assert zg.parse("Three guests.")[1] == "parse_error" and zg.parse("goal(none).") == (None, None)
    assert zg.mentioned("Which VMs on node1 run nginx:1?", kb.known_images()) == ["nginx:1"]
    assert zg.mentioned("Which VMs on node1 lack ssh?", kb.known_units()) == ["ssh"]
    assert zg.mentioned("Welches OS nutzen die Hosts mit einem nginx:1-Container?", kb.known_images()) == ["nginx:1"]
    g = zg.gbnf(["node1"], [], ["nginx:1"])
    assert '"with_image," ent "," img' in g and "absent_unit" not in g and 'img ::= "\\"nginx:1\\""' in g
    assert zg.gbnf([], [], []) == 'root ::= "goal(none)."'


def test_entity_names_restricted_to_the_question(kb):
    """Development change 8: when the question names a listed name, the grammar offers only the names it names."""
    zg = _load("z13_2_goal")
    page = next(p for p, s in kb.short_of.items() if s == "node1")
    full = zg.names_for(kb, [page], "How many guests are listed?")
    assert "node1" in full and len(full) > 1                       # no name in the question: the whole list stays
    assert zg.names_for(kb, [page], "How many guests does node1 list?") == ["node1"]
    unres = zg.names_for(kb, [page], "How many guests does node1 list?", restrict=False)   # arm S_unres: as before change 8
    assert "node1" in unres and len(unres) > 1
    assert zg.in_question("node1", "Wie viele node1-Container?") and not zg.in_question("node1", "node10 and xnode1")


def test_reader_parse_and_score():
    zr = _load("z13_2_reader")
    item = {"type": "absent_unit", "reference": {"answer": [], "coverage": {"inventoried": 2, "not_inventoried": 1,
                                                                             "units_not_listed": 0}}}
    assert zr.score_reader(item, zr.parse('{"answer": []}')) == "wrong_bare_none"
    assert zr.score_reader(item, zr.parse('```json\n{"answer": [], "not_checkable": ["ghost.example.org"]}\n```')) == "right"
    item = {"type": "with_image", "reference": {"answer": ["vm1", "vm2"], "coverage": {}}}
    assert zr.score_reader(item, zr.parse('{"answer": ["VM2.example.org", "vm1"]}')) == "right"
    assert zr.score_reader({"type": "count_guests", "reference": {"answer": 3}}, zr.parse('{"answer": "3"}')) == "right"
    assert zr.score_reader({"type": "agree", "reference": {"answer": "agree"}}, zr.parse('{"answer": "unknown"}')) == "unknown"
    assert zr.score_reader({"type": "count_guests", "reference": {"answer": 3}}, zr.parse("three")) == "no_answer"


def test_reader_view_keeps_only_the_type_sections():
    zv = _load("z13_2_view")
    t = "# [KB] n1\n## n1 > Serverinformationen\nProxmox-Host | -\n## n1 > Dateisysteme\nbig\n## n1 > Proxmox Gäste\n1 | qemu | a | running"
    v = zv.view(t, "count_guests")
    assert "Proxmox Gäste" in v and "Serverinformationen" in v and "Dateisysteme" not in v


def test_no_template_starts_with_a_vil_act_word():
    # vi_mcp/vil.py reads a leading act word (ask, tell, do, promise, def, rate; any case) as VIL, and vi_recall then rejects
    # every act but ask: "Do the pages agree ...?" crashed the development search (27.11.2026, development change 4)
    import json as _json
    import re as _re
    acts = _re.compile(r"^\s*(ask|tell|do|promise|def|rate)(?:\.[a-z]+)?(?=\s|$)", _re.I)
    t = _json.loads((SCRIPTS / "z13_2_templates.json").read_text())
    assert not [f for k, v in t.items() if not k.startswith("_") for fs in v.values() for f in fs if acts.match(f)]


def test_scorer_outcomes_pairing_and_holm():
    zc = _load("z13_2_score")
    assert zc.outcome({"valid": True, "score": "wrong_coverage"}, False) == "wrong"
    assert zc.outcome({"valid": True, "score": "wrong_bare_none"}, True) == "wrong"
    assert zc.outcome({"valid": True, "score": "unknown"}, True) == "abstain"
    assert zc.outcome({"valid": True, "score": "fetch_cap_reached"}, False) == "abstain"
    assert zc.outcome({"valid": False}, False) == "invalid" and zc.outcome(None, True) == "invalid"
    items = {f"i{k}": {"type": "count_guests", "args": {"node": f"n{k % 4}"}, "reference": {"answer": 1}} for k in range(8)}
    s = {i: {"valid": True, "score": "right"} for i in items}
    r = {i: {"valid": True, "score": "right" if k < 4 else "wrong"} for k, i in enumerate(items)}
    p = zc.paired(items, s, r, False, True)
    assert p["n"] == 8 and p["first_only"] == 4 and p["second_only"] == 0 and p["diff_points"] == 50.0 and p["clusters"] == 4
    assert zc.holm({"a": 0.01, "b": 0.04}) == {"a": 0.02, "b": 0.04}
    it = {"type": "count_guests", "goal": ["count_guests", "n1", None]}
    assert zc.goal_cause(it, {"goal": ["count_guests", "n1", None]}) == "goal_right"
    assert zc.goal_cause(it, {"goal": ["count_guests", "n2", None]}) == "wrong_entity"
    assert zc.goal_cause(it, {"goal": ["count_stopped", "n1", None]}) == "wrong_type"
    assert zc.goal_cause(it, {"goal": None}) == "goal_none"
    rows = {"a": {"valid": True, "score": "wrong", "goal": ["count_guests", "n2", None]}, "b": {"valid": False}}
    assert zc.by_cause({"a": it, "b": it}, rows, ["a", "b"]) == {"invalid/-": 1, "wrong/wrong_entity": 1}
    # rows of ids that are no longer items (development change 7) are named, never scored; items without a row are counted
    rs = zc.row_sets({"a": it, "b": it}, {"S": {"a": {}, "b": {}, "old": {}}, "S_small": {"a": {}}, "R_k": {}})
    assert rs == {"S": {"rows": 3, "outside_items": ["old"], "items_without_row": 0},
                  "S_small": {"rows": 1, "outside_items": [], "items_without_row": 1}}
