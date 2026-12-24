"""Tests for z18v_oomorder.py (synthetic rows only)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_oomorder as O      # noqa: E402


def r(oom, end="newline", n=5):
    return {"key": "k", "raw": "" if oom else "SECRET", "end": "runaway" if oom else end, "new_tokens": 0 if oom else n, "oom": oom}


def test_pure_cascade():
    s = O.order_stats([r(False, n=3), r(False, n=7), r(True), r(True), r(True)])
    assert s == {"rows": 5, "oom": 3, "runaway_not_oom": 0, "first_oom_index": 2, "non_oom_after_first_oom": 0, "oom_runs": 1,
                 "new_tokens_before_first_oom": 7, "max_new_tokens_non_oom": 7}


def test_spread_out_and_genuine_runaway():
    s = O.order_stats([r(True), r(False), r(True), r(False, end="runaway", n=900)])
    assert s["first_oom_index"] == 0 and s["new_tokens_before_first_oom"] is None
    assert s["non_oom_after_first_oom"] == 2 and s["oom_runs"] == 2 and s["runaway_not_oom"] == 1
    assert s["max_new_tokens_non_oom"] == 900


def test_no_oom():
    s = O.order_stats([r(False), r(False)])
    assert s["first_oom_index"] is None and s["non_oom_after_first_oom"] is None and s["oom_runs"] == 0


def test_main_writes_counts_only(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    f = d / "x.jsonl"
    f.write_text("".join(json.dumps(x) + "\n" for x in [r(False), r(True)]), encoding="utf-8")
    o = tmp_path / "o.json"
    assert O.main([str(o), str(f)]) == 0
    assert "SECRET" not in o.read_text(encoding="utf-8")
    assert json.loads(o.read_text(encoding="utf-8"))["files"]["out/x.jsonl"]["oom"] == 1
