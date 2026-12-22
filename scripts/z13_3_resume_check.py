"""Z13-3 run control (PREREG_Z13_3 §8): offline check of z13_3_agent's per-item window stop and resume by id across windows.
No model call: run_item and the probe are fakes. Needs the development smoke items and facts.sqlite (paths below); z13 venv.
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z13_2_llm  # noqa: E402
import z13_3_agent as A  # noqa: E402

ITEMS = os.path.expanduser("~/Dev/data/z13-3/dev/smoke_items.jsonl")
FACTS = os.path.expanduser("~/Dev/data/z13-3/facts.sqlite")
CAP = 12

# allowed() itself: half-open window [a, b)
w = z13_2_llm.parse_window("2026-12-01T19:00/2026-12-01T22:58")
at = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)  # noqa: E731
assert z13_2_llm.allowed("long", w, at("2026-12-01T22:57:59"))
assert not z13_2_llm.allowed("long", w, at("2026-12-01T22:58:00"))
assert not z13_2_llm.allowed("long", w, at("2026-12-01T18:59:59"))

calls = {"items": 0, "allowed": 0}
open_for = {"n": 0}


def fake_allowed(kind, window, now=None):
    calls["allowed"] += 1
    return calls["allowed"] <= open_for["n"]


def fake_run_item(url, arm, item, system, tool, cap):
    calls["items"] += 1
    rounds = [{"finish": "stop"}, {"finish": "stop"}]
    return rounds, 1, 0, "answer", {"answer": "x"}


z13_2_llm.allowed = fake_allowed
z13_2_llm.guard = lambda url, kind, window, log: 0.1
A.run_item = fake_run_item
A.score_reader = lambda it, d: "wrong"
os.environ["Z13_2_LLM_URL"] = "http://127.0.0.1:9/never"

items = [json.loads(x) for x in open(ITEMS)]
n = len(items)
assert n >= 4, n
d = Path(tempfile.mkdtemp())
out, bud = d / "rows.jsonl", d / "budget.json"
bud.write_text(json.dumps({"limit": 1000, "used": 0}))
args = ["run", "--arm", "sql", "--items", ITEMS, "--sqlite", FACTS, "--out", str(out), "--cap", str(CAP),
        "--budget-file", str(bud), "--window", "2026-12-01T19:00/2026-12-01T22:58"]

# window 1: open for 3 checks -> exactly 3 items, then a clean stop at the boundary
open_for["n"], calls["allowed"] = 3, 0
A.main(args)
rows1 = [json.loads(x) for x in out.read_text().splitlines()]
assert [r["id"] for r in rows1] == [i["id"] for i in items[:3]], rows1
b1 = json.loads(bud.read_text())["used"]
assert b1 == 1 + 3 * 2, b1                       # one probe (item 1) + 2 model calls per item; reservations returned

# window 2: same files, open for ever -> continues at item 4, no item twice, same order
open_for["n"], calls["allowed"] = 10 ** 6, 0
A.main(args)
rows = [json.loads(x) for x in out.read_text().splitlines()]
assert [r["id"] for r in rows] == [i["id"] for i in items], [r["id"] for r in rows]
assert len({r["id"] for r in rows}) == n
b2 = json.loads(bud.read_text())["used"]
assert b2 == b1 + 1 + (n - 3) * 2, (b1, b2)       # one new probe at the restart's first item
print(json.dumps({"items": n, "window1_rows": 3, "rows_after_resume": len(rows), "budget_after_1": b1, "budget_after_2": b2,
                  "allowed_half_open": True, "ok": True}))
