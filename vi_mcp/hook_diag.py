"""Counts the hook reports about tool calls without a Post event (Z7 C0, 04.12.2026; hook/vi_hook.py diag_*): per class combination
outcome | arm | tool class | hint kind | vi_before latency | vi_before ok/failed | class — counts only, never text. Kept as long as the
usage log (usage_stats.RETENTION_DAYS). vi_stats C shows, per arm and tool class, how many calls were consumed by their Post event,
open at a Stop, consumed late, or never — and what the never-consumed ones were by their transcript class."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

from . import memory as g

SCHEMA = "hook-diag-v1"
OUTCOMES = ("consumed", "open_at_stop", "late", "never")
MAX_KEYS = 500


def _table() -> None:
    with g.lock:
        g.db().execute("CREATE TABLE IF NOT EXISTS hook_diag (ts TEXT NOT NULL, instance TEXT NOT NULL, k TEXT NOT NULL, n INTEGER NOT NULL)")
        g.db().execute("CREATE INDEX IF NOT EXISTS hook_diag_ts ON hook_diag (ts)")
        g.db().commit()


def store(instance: str, diag: dict) -> str:
    """One session's counts from the hook. Refuses anything that is not counts of known outcomes (named)."""
    if not isinstance(diag, dict) or diag.get("schema") != SCHEMA or not isinstance(diag.get("counts"), dict):
        return f"diag refused: not {SCHEMA} counts"
    rows = []
    for k, n in list(diag["counts"].items())[:MAX_KEYS]:
        if not isinstance(k, str) or len(k) > 200 or k.split("|", 1)[0] not in OUTCOMES or not isinstance(n, int) or not 0 < n < 10**6:
            continue
        rows.append((g.now(), instance, k, n))
    _table()
    with g.lock:
        g.db().executemany("INSERT INTO hook_diag (ts, instance, k, n) VALUES (?, ?, ?, ?)", rows)
        g.db().commit()
    return f"diag stored: {len(rows)} class combinations ({sum(r[3] for r in rows)} calls)"


def counts(days: float) -> Counter:
    _table()
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    with g.reading() as con:
        rows = con.execute("SELECT k, SUM(n) FROM hook_diag WHERE ts >= ? GROUP BY k", (since,)).fetchall()
    return Counter({k: int(n) for k, n in rows})


def line(days: float) -> str:
    """Per arm and tool class: consumed / open at a Stop / late / never (never by transcript class)."""
    c = counts(days)
    if not c:
        return "calls without a Post event (hook diagnostic, Z7 C0): no hook report yet (needs the hook of this release)"
    by: dict[tuple, Counter] = {}
    never_cls: dict[tuple, Counter] = {}
    for k, n in c.items():
        p = k.split("|")
        outcome, arm, tc = p[0], p[1] if len(p) > 1 else "?", p[2] if len(p) > 2 else "?"
        by.setdefault((arm, tc), Counter())[outcome] += n
        if outcome == "never":
            never_cls.setdefault((arm, tc), Counter())[p[6] if len(p) > 6 and p[6] else "?"] += n
    parts = []
    for (arm, tc), o in sorted(by.items()):
        total = o["consumed"] + o["late"] + o["never"]
        share = f"{100 * o['never'] / total:.1f} %" if total else "—"
        cls = ", ".join(f"{k} {v}" for k, v in never_cls.get((arm, tc), Counter()).most_common(4))
        parts.append(f"{arm}/{tc}: consumed {o['consumed']}, late {o['late']}, never {o['never']} ({share}"
                     + (f": {cls}" if cls else "") + f"), open at a Stop {o['open_at_stop']}")
    return "calls without a Post event (hook diagnostic, Z7 C0): " + " · ".join(parts)


def cleanup(bound: str) -> int:
    _table()
    with g.lock:
        n = g.db().execute("DELETE FROM hook_diag WHERE ts < ?", (bound,)).rowcount
        g.db().commit()
    return n


def as_json(days: float) -> str:
    """For a researcher's script: the raw class combinations and counts of the window (counts only)."""
    return json.dumps(dict(counts(days)), ensure_ascii=False, sort_keys=True)
