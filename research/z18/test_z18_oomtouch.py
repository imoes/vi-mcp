"""Tests for z18_oomtouch.py (synthetic rows only)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_oomtouch as T       # noqa: E402


def test_touch_reader_and_vocab_keys():
    items = [{"id": "a", "testable": True}, {"id": "b", "testable": True}, {"id": "c", "testable": False},
             {"id": "d", "testable": True}]
    rows = [{"key": "a#0", "end": "newline", "oom": False}, {"key": "a#1", "end": "runaway", "oom": True},
            {"key": "b", "end": "runaway", "oom": False}, {"key": "c#0", "end": "runaway", "oom": True}]
    assert T.touch(items, rows) == {"items": 3, "items_with_line": 2, "touched_by_oom": 1, "touched_by_runaway": 2,
                                    "runaway_without_oom": 1}


def test_main_counts_only(tmp_path):
    b = tmp_path / "build"
    b.mkdir()
    for bench in T.BENCHES:
        (b / f"items_inv_{bench}.jsonl").write_text(json.dumps({"id": f"{bench}1", "testable": True}) + "\n", encoding="utf-8")
    d = tmp_path / "run" / "out"
    d.mkdir(parents=True)
    f = d / "inv_X_s1.jsonl"
    f.write_text(json.dumps({"key": "proverh1#0", "raw": "SECRET", "end": "runaway", "oom": True}) + "\n", encoding="utf-8")
    o = tmp_path / "o.json"
    assert T.main([str(b), str(o), str(f)]) == 0
    text = o.read_text(encoding="utf-8")
    assert "SECRET" not in text
    res = json.loads(text)["files"]["run/inv_X_s1.jsonl"]
    assert res["proverh"]["touched_by_oom"] == 1 and res["folio"]["touched_by_oom"] == 0
