"""Tests for z18inv_kbound.oom_items (synthetic rows only)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_kbound as K      # noqa: E402


def test_oom_items_needs_all_lines_and_one_oom():
    items = [{"id": "a", "testable": True, "sentences": ["s"]},
             {"id": "b", "testable": True, "sentences": ["s"]},
             {"id": "c", "testable": False, "sentences": ["s"]},
             {"id": "d", "testable": True, "sentences": ["s"]}]
    rows = {"a#0": {"oom": False}, "a#1": {"oom": True},
            "b#0": {"oom": False}, "b#1": {"oom": False},
            "c#0": {"oom": True}, "c#1": {"oom": True},
            "d#0": {"oom": True}}
    assert K.oom_items(items, rows) == {"a"}
