"""scripts/z13_4_arm.py (Z13-4 arm runner): the pinned knowledge base is enforced, the output lines have the fields strand 40's
score script reads, and the type check can run over every page while the offer has no candidates (inventory_rules.translate check)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("clingo")
from vi_mcp import inventory_facts as F  # noqa: E402
from vi_mcp import inventory_rules as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PAGES = json.loads((ROOT / "tests" / "fixtures" / "inventory_pages.json").read_text())["pages"]


def _kb_file(tmp_path):
    lines = set()
    for oid, text in PAGES.items():
        lines.update(F.parse(oid, text)[0])
    p = tmp_path / "kb.lp"
    p.write_text("\n".join(sorted(lines)) + "\n")
    return p


def _run(tmp_path, *extra):
    q = tmp_path / "q.jsonl"
    q.write_text(json.dumps({"id": "t1", "lang": "en", "q": "How many guests does the Proxmox node node1 list?"}) + "\n"
                 + json.dumps({"id": "t2", "lang": "en", "q": "free words about node1"}) + "\n")
    out = tmp_path / "out.jsonl"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "z13_4_arm.py"), "--kb", str(_kb_file(tmp_path)), "--questions", str(q),
                        "--out", str(out), "--translator", "parser", *extra], capture_output=True, text=True)
    return r, out


def test_a_knowledge_base_other_than_the_pinned_one_is_refused(tmp_path):
    r, out = _run(tmp_path)
    assert r.returncode != 0 and "not the pinned" in (r.stderr + r.stdout) and not out.exists()


def test_the_parser_arm_writes_the_agreed_fields_and_counts_only_on_stdout(tmp_path):
    r, out = _run(tmp_path, "--smoke")
    assert r.returncode == 0 and json.loads(r.stdout) == {"items": 2, "final_atom": 1, "final_none": 1, "final_null": 0}
    assert "node1" not in r.stdout  # no question text on stdout
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert rows[0]["kind"] == "meta" and rows[-1]["kind"] == "meta" and rows[0]["smoke"] is True
    assert set(rows[0]["files_sha256"]) == {"vi_mcp/inventory_rules.py", "vi_mcp/inventory_translate.py", "vi_mcp/inventory_facts.py",
                                            "vi_mcp/rules/inventory.lp"}
    items = rows[1:-1]
    assert [x["final"] for x in items] == ['goal(count_guests,"node1",none).', "goal(none)."]
    assert all({"id", "translator", "final", "rounds", "t0", "t1", "sizes"} <= set(x) for x in items)


def test_the_type_check_can_run_over_every_page_while_no_candidate_is_offered():
    kb = F.build(PAGES)[0]
    q = "count the containers of vm1"
    reply = {"text": 'goal(count_containers,"vm1",none).', "s": 0.01}
    rounds, _ = R.translate(kb, F.Pages({}), [], q, lambda m, g: reply, check=list(kb.by_page))
    assert rounds[-1]["error"] is None and rounds[-1]["goal"] == ("count_containers", "vm1", None)
