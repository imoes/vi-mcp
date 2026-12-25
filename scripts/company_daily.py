"""Read-only SQLite deployment monitor. Only aggregate counts leave SQL."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3


def window(db, start, end):
    bounds = (start.isoformat(timespec="milliseconds"), end.isoformat(timespec="milliseconds"))
    searches, opened, applied = db.execute(
        """
        SELECT COUNT(*), COUNT(CASE WHEN opened IS NOT NULL AND opened NOT IN ('','[]') THEN 1 END),
               COUNT(CASE WHEN search_kind LIKE '%+company%' THEN 1 END)
        FROM search_log WHERE ts >= ? AND ts < ? AND search_kind LIKE 'hybrid%'""",
        bounds,
    ).fetchone()
    calls, errors, ms = db.execute(
        """
        SELECT COUNT(*),COUNT(CASE WHEN outcome='error' THEN 1 END),AVG(ms)
        FROM usage WHERE ts >= ? AND ts < ? AND tool='vi_recall'""",
        bounds,
    ).fetchone()
    return dict(
        start=bounds[0],
        end=bounds[1],
        hybrid=searches,
        opened=opened,
        applied=applied,
        open_rate=opened / searches if searches else None,
        calls=calls,
        error_rate=errors / calls if calls else None,
        mean_ms=ms,
    )


def compare(base, day):
    alerts = []
    if min(base["calls"], day["calls"]) >= 100:
        if day["error_rate"] >= base["error_rate"] + 0.01:
            alerts.append("errors")
        if base["mean_ms"] and (day["mean_ms"] or 0) > 1.5 * base["mean_ms"]:
            alerts.append("latency")
    if min(base["hybrid"], day["hybrid"]) >= 100:
        if day["open_rate"] <= base["open_rate"] - 0.10:
            alerts.append("opens")
        if not day["applied"]:
            alerts.append("no_coverage")
    return alerts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--init", type=Path, metavar="CANDIDATE")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    db = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    if args.init:
        base = window(db, now - timedelta(days=7), now)
        base["parity"] = json.loads(args.init.read_text())["parity"]
        with args.baseline.open("x") as f:
            json.dump(base, f)
        print(json.dumps(base))
        return
    base = json.loads(args.baseline.read_text())
    start = datetime.fromisoformat(base["end"])
    days = (now - start).days
    if days < 1:
        print(json.dumps({"state": "no_complete_day"}))
        return
    end = start + timedelta(days=days)
    day = window(db, end - timedelta(days=1), end)
    alerts = compare(base, day)
    print(json.dumps(dict(baseline=base, day=day, stop=alerts)))
    if alerts:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
