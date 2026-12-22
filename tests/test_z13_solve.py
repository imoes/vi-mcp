"""scripts/z13_rules.lp + z13_solve.py + z13_goal.py (PREREG_Z13 §4) on synthetic facts. Example names only; no network."""
import importlib.util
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


zs = _load("z13_solve")
zg = _load("z13_goal")

KB = """kb_src("vm1.example.org","p-vm1","").
kb_src("node1.example.org","p-n1","").
kb_src("node2.example.org","p-n2","").
kb_src("vm2.example.org","p-vm2","").
kb("vm1.example.org","pve_host","node1").
kb("vm1.example.org","os","Alpine 3").
kb("node1.example.org","pve_role","host").
kb("node2.example.org","pve_role","host").
kb("node1.example.org","os","Debian 12").
kb("node2.example.org","os","Debian 12").
kb("node2.example.org","os","Debian 13").
kb("vm1.example.org","it_site","IT North").
kb_ip("node1.example.org","192.0.2.10").
kb_ip("node1.example.org","192.0.2.11").
kb_guest("node1.example.org","100","qemu","vm1","running").
kb_guest("node2.example.org","101","qemu","vm2","running").
kb_guest("node1.example.org","102","qemu","vm2","stopped").
"""


@pytest.fixture()
def kb(tmp_path):
    p = tmp_path / "kb.lp"
    p.write_text(KB)
    return zs.Kb(p)


def test_answered_with_justification(kb):
    r = zs.solve(kb.facts(["p-vm1", "p-n1"]), ("os", "host_of", "vm1"))
    assert r["state"] == "answered" and r["answer"] == ["Debian 12"]
    assert ["Debian 12", "p-vm1", "p-n1"] in r["why"] and ["Debian 12", "p-n1", "p-n1"] in r["why"]  # two link sources


def test_ip_set_and_self_goal(kb):
    assert zs.solve(kb.facts(["p-n1"]), ("ip", "host_of", "vm1"))["answer"] == ["192.0.2.10", "192.0.2.11"]
    r = zs.solve(kb.facts(["p-vm1"]), ("os", "self", "vm1"))
    assert r["state"] == "answered" and r["answer"] == ["Alpine 3"] and r["why"] == [["Alpine 3", "none", "p-vm1"]]


def test_named_states(kb):
    assert zs.solve(kb.facts(["p-vm1"]), ("os", "host_of", "vm1"))["missing"] == ['host_of("vm1")']
    assert zs.solve(kb.facts(["p-vm1"]), ("os", "host_of", "vm1"))["state"] == "unknown_host"
    r = zs.solve(kb.facts(["p-n1"]), ("gateway", "host_of", "vm1"))
    assert r["state"] == "unknown_attr" and r["missing"] == ['attr("node1.example.org","gateway")']
    assert zs.solve(kb.facts(["p-n1", "p-n2"]), ("os", "host_of", "vm2"))["state"] == "contradiction"   # two nodes
    r = zs.solve(kb.facts(["p-n2"]), ("os", "host_of", "vm2"))
    assert r["state"] == "contradiction" and r["answer"] == []                                         # two values
    assert zs.solve(kb.facts(["p-vm1"]), None)["state"] == "no_goal"
    assert zs.solve(kb.facts(["p-vm1"]), ("os", "self", "zz9"))["state"] == "unknown_entity"


def test_type_errors(kb):
    assert zs.solve(kb.facts(["p-n1"]), ("os", "host_of", "node1"))["type_error"] == ["host_of_a_node"]
    assert zs.solve(kb.facts(["p-n1"]), ("os", "self", "zz9"))["type_error"] == ["entity_without_facts"]
    assert zs.solve(kb.facts(["p-vm1"]), ("os", "host_of", "vm1"))["type_error"] == []    # unknown is not an error


def test_goal_outside_vocabulary_is_refused(kb):
    with pytest.raises(ValueError):
        zs.solve(kb.facts(["p-n1"]), ("colour", "self", "vm1"))


def test_reference_and_score(kb):
    assert zs.reference(kb, "node1.example.org", "ip") == ["192.0.2.10", "192.0.2.11"]
    assert zs.score({"state": "answered", "answer": ["Debian 12"]}, ["Debian 12"]) == "right"
    assert zs.score({"state": "answered", "answer": ["Debian 13"]}, ["Debian 12"]) == "wrong"
    assert zs.score({"state": "unknown_host"}, ["Debian 12"]) == "unknown_host"


def test_parse_and_grammar():
    assert zg.parse('goal(os,host_of("vm1")).') == (("os", "host_of", "vm1"), None)
    assert zg.parse('goal(gateway,"node1").') == (("gateway", "self", "node1"), None)
    assert zg.parse("goal(none).") == (None, None)
    assert zg.parse("The OS is Debian.")[1] == "parse_error"
    assert zg.parse('goal(colour,"vm1").')[1] == "relation_outside_vocabulary"
    g = zg.gbnf(["vm1", "node1"])
    assert 'ent ::= "\\"vm1\\"" | "\\"node1\\""' in g and '"host_of(" ent ")"' in g
    assert zg.question_names("Which OS runs on the node that hosts the VM vm1?") == ["vm1"]


def test_entity_list_has_question_names_first(kb):
    assert zg.entity_list(kb, ["p-n1"], "What is the gateway of the hypervisor where vm7 runs?") == ["vm7", "node1", "vm1", "vm2"]


def test_gazetteer_lists_names_without_a_digit(tmp_path):
    p = tmp_path / "kb.lp"
    p.write_text(KB + 'kb_src("charlie.example.org","p-c","").\n')
    k = zs.Kb(p)
    assert "charlie" in k.known_names()
    assert zg.entity_list(k, [], "Which IP addresses does the node hosting the VM charlie have?") == ["charlie"]
    assert zg.question_names("which node hosts the vm") == []      # ordinary words are never names


def test_verbalise_only_from_solver_atoms(kb):
    zv = _load("z13_verbal")
    r = zs.solve(kb.facts(["p-vm1", "p-n1"]), ("os", "host_of", "vm1"))
    s = zv.verbalise(r, ("os", "host_of", "vm1"), "en")
    assert "«Debian 12»" in s and "p-n1" in s and zv.check(s, r)
    assert not zv.check(s.replace("Debian 12", "Debian 13"), r)                      # a value not in the answer set fails
    u = zs.solve(kb.facts(["p-vm1"]), ("os", "host_of", "vm1"))
    assert zv.verbalise(u, ("os", "host_of", "vm1"), "de").startswith("Keine Antwort") and zv.check("Keine Antwort", u)
    assert "«" not in zv.verbalise(zs.solve(kb.facts(["p-n2"]), ("os", "host_of", "vm2")), ("os", "host_of", "vm2"), "en")


def test_empty_name_list_allows_only_goal_none():
    assert zg.gbnf([]) == 'root ::= "goal(none)."'


def test_format_noise_is_normalised_in_both_arms():
    assert zg.parse('goal(os,host_of("vm1"))') == (("os", "host_of", "vm1"), None)          # missing final period
    assert zg.parse('goal(os, host_of("vm 1")) .') == (("os", "host_of", "vm 1"), None)     # spaces outside quotes only
    assert zg.parse('The answer is goal(os,host_of("vm1")).')[1] == "parse_error"           # prose stays an error


def test_name_the_store_knows_is_not_a_type_error(kb):
    goal = ("os", "host_of", "vm2")
    assert zs.solve(kb.facts(["p-vm1"]), goal)["type_error"] == ["entity_without_facts"]
    assert zs.solve(kb.facts(["p-vm1"]) + ['known("vm2").'], goal)["type_error"] == []
    assert zs.solve(kb.facts(["p-vm1"]) + ['known("vm2").'], goal)["state"] == "unknown_host"   # candidate-relative, named
