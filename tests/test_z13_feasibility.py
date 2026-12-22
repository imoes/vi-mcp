"""scripts/z13_feasibility.py (PREREG_Z13 §8) on synthetic facts. Example names only."""
import importlib.util
import json
from pathlib import Path

from vi_mcp import anchor

SPEC = importlib.util.spec_from_file_location("z13_feasibility", Path(__file__).parents[1] / "scripts" / "z13_feasibility.py")
zf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(zf)

KB = """kb_src("vm1.example.org","p-vm1","").
kb_src("node1.example.org","p-n1","").
kb_src("node2.example.org","p-n2","").
kb_src("vm2.example.org","p-vm2","").
kb("vm1.example.org","pve_host","node1").
kb("node1.example.org","pve_role","host").
kb("node2.example.org","pve_role","host").
kb("node1.example.org","os","Debian 12").
kb_ip("node1.example.org","192.0.2.10").
kb_guest("node1.example.org","100","qemu","vm1","running").
kb_guest("node2.example.org","101","qemu","vm2","running").
kb_guest("node1.example.org","102","qemu","vm2","stopped").
"""


def test_place_equals_the_release_function():
    ranked = ["a", "b", "c", "d"]
    plan = [{"word": "x", "anchor": "c", "hops": ["e", "f"]}, {"word": "y", "anchor": "a", "hops": ["b"]}]
    for p in (plan, [], plan[:1]):
        assert zf.place(ranked, p) == anchor.place(ranked, p, hops=1, at=1)


def test_states(tmp_path):
    kbp = tmp_path / "kb.lp"
    kbp.write_text(KB)
    kb = zf.load_kb(kbp)
    q = {"vm": "vm1.example.org", "node": "node1.example.org", "relation": "os"}
    assert zf.classify(q, ["p-vm1", "p-n1"], kb) == "right"            # guest page + node page
    assert zf.classify(q, ["p-n1"], kb) == "right"                     # node guest table alone links the VM
    assert zf.classify(q, ["p-vm1"], kb) == "unknown_host"             # node page missing: no node
    assert zf.classify(dict(q, relation="gateway"), ["p-n1"], kb) == "unknown_attr"
    assert zf.classify(dict(q, relation="ip"), ["p-n1"], kb) == "right"
    q2 = {"vm": "vm2.example.org", "node": "node2.example.org", "relation": "os"}
    assert zf.classify(q2, ["p-n1", "p-n2"], kb) == "contradiction"    # two node tables list vm2
    assert zf.classify(q2, ["p-n1"], kb) == "wrong"                    # one source, the other node: answered wrong


def test_main_writes_counts_only(tmp_path):
    (tmp_path / "kb.lp").write_text(KB)
    (tmp_path / "q.jsonl").write_text(json.dumps({"id": "q1", "vm": "vm1.example.org", "node": "node1.example.org",
                                                  "relation": "os", "gold": ["p-vm1", "p-n1"]}) + "\n")
    (tmp_path / "s.jsonl").write_text(json.dumps({"id": "q1", "valid": True, "ranked": ["x", "p-vm1", "y"],
                                                  "plan": [{"word": "vm1", "anchor": "p-vm1", "hops": ["p-n1"]}]}) + "\n")
    zf.main(["--questions", str(tmp_path / "q.jsonl"), "--searches", str(tmp_path / "s.jsonl"), "--kb", str(tmp_path / "kb.lp"),
             "--out", str(tmp_path / "o.json")])
    r = json.loads((tmp_path / "o.json").read_text())
    assert r["cuts"]["k4"] == {"both_gold_in_cut": 1, "n": 1, "right": 1}
    assert "example" not in json.dumps(r["cuts"])
