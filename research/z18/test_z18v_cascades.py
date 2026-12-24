"""Tests for z18v_cascades.py (synthetic rows and logs only)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_cascades as C      # noqa: E402


def words(text):
    return len(text.split())


def row(key, k=50, oom=False):
    return {"key": key, "raw": "" if oom else "SECRET", "end": "runaway" if oom else "newline", "new_tokens": k, "oom": oom}


def oom(b, t):
    return json.dumps({"oom_batch": b, "total_len": t, "seconds": 1.0})


def progress(cum, name="v.jsonl"):
    return "\n".join(f"2026-12-18T00:00:0{i}Z progress {name} rows {8 * (i + 1)}/16 oom_batches {c} oom_rows 0"
                     for i, c in enumerate(cum))


WORK = [(i, "w " * 10) for i in range(16)]


def test_h1_h2_and_batch1():
    rows = [row(i) for i in range(16)]
    # batch 0: 8 -> 4 -> 2 fail at T 20000, all rows short alone -> H1
    # batch 1: 8 -> 4 fail, smallest failing batch 4 at T 600; one row alone reached 700 -> H2-compatible
    rows[9] = row(9, k=700)
    step = "\n".join([oom(8, 30000), oom(4, 25000), oom(2, 20000), oom(8, 900), oom(4, 600)])
    rep = C.seed_report(WORK, rows, step, progress([3, 5]), "v.jsonl", words)
    assert rep["classes"] == {"H1_batch_dependent": 1, "H2_long_finite_compatible": 1}
    a, b = rep["cascade_list"]
    assert a["T"] == 20000 and a["smallest_failing_batch"] == 2 and a["max_prompt_tokens"] == 10
    assert b["T"] == 600 and b["max_new_tokens"] == 700
    assert "SECRET" not in json.dumps(rep)


def test_with_batch1_and_undetermined():
    rows = [row(i) for i in range(16)]
    rows[3] = row(3, k=37000, oom=True)
    # batch 1: T = 100; max_k 50 + max_p 10 = 60 < 100, but 60 + 64 >= 100 -> undetermined
    step = "\n".join([oom(8, 38000), oom(4, 38000), oom(2, 38000), oom(1, 37010), oom(8, 100)])
    rep = C.seed_report(WORK, rows, step, progress([4, 5]), "v.jsonl", words)
    assert rep["classes"] == {"undetermined": 1, "with_batch1": 1}


def test_order_mismatch_stops():
    rows = [row(i) for i in reversed(range(16))]
    with pytest.raises(SystemExit):
        C.seed_report(WORK, rows, "", progress([0, 0]), "v.jsonl", words)


def test_progress_count_mismatch_stops():
    rows = [row(i) for i in range(16)]
    with pytest.raises(SystemExit):
        C.seed_report(WORK, rows, oom(8, 10), progress([0, 0]), "v.jsonl", words)


def test_batch1_line_without_oom_row_stops():
    rows = [row(i) for i in range(16)]
    with pytest.raises(SystemExit):
        C.seed_report(WORK, rows, "\n".join([oom(8, 9), oom(4, 9), oom(2, 9), oom(1, 9)]), progress([4, 4]), "v.jsonl", words)


def test_sorted_work_is_stable_by_char_length(tmp_path):
    f = tmp_path / "i.jsonl"
    items = [{"id": "a", "v_prompt": "xxx", "testable": True}, {"id": "b", "v_prompt": "x", "testable": True},
             {"id": "c", "v_prompt": "yyy", "testable": True}, {"id": "d", "v_prompt": "z", "testable": False}]
    f.write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
    assert [k for k, _ in C.sorted_work([f])] == ["b", "a", "c"]
