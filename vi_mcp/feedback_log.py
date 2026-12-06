"""The feedback log — step 2 of docs/PREREG_FEEDBACK_TRAINING.md (frozen 2026-12-06) with amendment A2: the training form written when
it happens, append-only, instead of being recomputed from counters at export.

One table `feedback_event`, one row per event. Rows are appended by memory's data hook (memory.DATA_HOOK) on every write of an
experience's or a rating's data, so every writer is covered — vi_after, vi_feedback, declare_used, the hint judge, the scorer, a
conversation grade — without each writer knowing about the log:
  outcome        an experience is created: instance, conversation, tool, ok, its time, from_memory, shown, prompt_shown, error hints
  offered        with outcome, per candidate in before.offer: p_offer, q, the joint π = p_offer·(1 − q), position, shown, held, ε pick,
                 order arm, gate arm (PREREG §1.1 — the log carries the joint π, not only the ε propensity)
  error_offered  with outcome or later, per error hint: shown, q_e, π_e = 1 − q_e
  feedback, declared, judge, score, prompt_shown   a label input of an action changed: its new value (the latest counts)
  rating         a conversation grade was created: target serial, note, scorer, certainty
Nothing is updated in place. A retention cut (`DAYS`, config feedback_log_days, default 365) deletes whole days and is counted.
A failed write never breaks the action: it is counted by class (`FAILURES`, vi_stats C).

The export (`observations`, `counters`) rebuilds each action's label inputs from its events in order and computes the base rates and
the hint counters with the same functions as bandit.recompute (bandit.observation, bandit._base_rates, bandit.counters_from) and the
same conversation-grade rule (scorer.grade_details) — one definition, so the two can be compared row for row (PREREG §2.3)."""
from __future__ import annotations

import itertools
import json
import os
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from . import memory as g

SCHEMA = "fb-log-v1"
DAYS = 365
LABEL_KEYS = ("feedback", "declared", "judge", "score", "prompt_shown", "distilled")  # distilled: PREREG_FEEDBACK_DISTILLATION §2
FAILURES: Counter = Counter()
_seq = itertools.count()
_ready: dict = {"db": None}


def _table() -> None:
    if _ready["db"] is g.db():
        return
    with g.lock:
        g.db().execute("CREATE TABLE IF NOT EXISTS feedback_event (id TEXT PRIMARY KEY, ts TEXT NOT NULL, schema TEXT NOT NULL, "
                       "event TEXT NOT NULL, experience_id TEXT, instance TEXT, conversation TEXT, tool TEXT, hint_id TEXT, "
                       "payload TEXT NOT NULL)")
        g.db().execute("CREATE INDEX IF NOT EXISTS feedback_event_exp ON feedback_event (experience_id)")
        g.db().execute("CREATE INDEX IF NOT EXISTS feedback_event_ts ON feedback_event (ts)")
    _ready["db"] = g.db()


def _row(event: str, oid: str | None, payload: dict, *, instance=None, conversation=None, tool=None, hint=None) -> tuple:
    ts = g.now()
    rid = f"{ts}-{next(_seq):09d}-{os.getpid()}"  # sortable: time, then the order of writing in this process
    return (rid, ts, SCHEMA, event, oid, instance, conversation, tool, hint, json.dumps(payload, ensure_ascii=False, sort_keys=True))


def _insert(rows: list[tuple]) -> None:
    if rows:
        g.db().executemany("INSERT INTO feedback_event (id, ts, schema, event, experience_id, instance, conversation, tool, hint_id, payload) "
                           "VALUES (?,?,?,?,?,?,?,?,?,?)", rows)


def _ok(tags) -> str:
    tags = set(tags or ())
    return "yes" if ({"ok:yes", "ok:ja"} & tags) else "no" if ({"ok:no", "ok:nein"} & tags) else "unknown"


def _outcome_rows(oid: str, d: dict, o) -> list[tuple]:
    v = d.get("before") or {}
    tool = next((t[5:] for t in o.hashtags if t.startswith("tool:")), None)
    meta = {"instance": o.instance, "conversation": o.conversation, "tool": tool}
    rows = [_row("outcome", oid, {"ok": _ok(o.hashtags), "experience_ts": o.ts, "from_memory": bool(v.get("from_memory")),
                                  "shown": list(v.get("shown") or []), "prompt_shown": list(d.get("prompt_shown") or []),
                                  "error_hints": list(d.get("error_hints") or [])}, **meta)]
    offer = v.get("offer") or {}
    if isinstance(offer, dict) and offer:
        q = float(v.get("hold_probability") or 0.0)
        shown = list(v.get("shown") or [])
        held = list(v.get("held_back") or [])
        order = v.get("order") or {}
        gate = v.get("gate") or {}
        for pos, (h, p) in enumerate(offer.items()):
            if not isinstance(p, (int, float)):
                continue
            rows.append(_row("offered", oid, {"p_offer": p, "q": q, "pi": p * (1 - q), "position": pos, "shown": h in shown,
                                              "held": h in held, "epsilon_pick": h == v.get("exploration_id"),
                                              "order_arm": order.get("arm"), "gate_arm": gate.get("arm"), "gate_stage": gate.get("stage")},
                             hint=h, **meta))
    rows += _error_rows(oid, d, meta)
    return rows


def _error_rows(oid: str, d: dict, meta: dict) -> list[tuple]:
    if not d.get("error_hints"):
        return []
    qe = float(d.get("error_hold_probability") or 0.0)
    held = bool(d.get("error_held_back"))
    return [_row("error_offered", oid, {"shown": not held, "q_e": qe, "pi_e": 1 - qe}, hint=h, **meta) for h in d["error_hints"]]


def data_changed(oid: str, kind: str, old: dict | None, new: dict, o=None) -> None:
    """memory.DATA_HOOK: append the events of one write. Inside the memory lock, before its commit."""
    try:
        _table()
        rows: list[tuple] = []
        if kind == "rating":
            if old is None:
                rows.append(_row("rating", oid, {"target": new.get("target"), "note": new.get("note"), "scorer": new.get("scorer"),
                                                 "certainty": new.get("certainty")}))
        elif old is None:
            if o is None:
                FAILURES["experience created without its object"] += 1
                return
            rows = _outcome_rows(oid, new, o)
            rows += [_row(k, oid, {"value": new[k]}) for k in LABEL_KEYS if k in new and k != "prompt_shown"]
        else:
            rows = [_row(k, oid, {"value": new.get(k)}) for k in LABEL_KEYS if new.get(k) != old.get(k)]
            if new.get("error_hints") and new.get("error_hints") != old.get("error_hints"):
                rows += _error_rows(oid, new, {})
        _insert(rows)
    except Exception as e:  # noqa: BLE001 — counted, never raised into the write
        FAILURES[type(e).__name__] += 1


def enable() -> None:
    g.DATA_HOOK = data_changed


def disable() -> None:
    g.DATA_HOOK = None


# ---- the export from the log --------------------------------------------------------------------------------------------------------

def _events(since: str | None = None) -> list[tuple]:
    _table()
    with g.reading() as con:
        return con.execute("SELECT id, ts, event, experience_id, instance, conversation, tool, hint_id, payload FROM feedback_event"
                           + (" WHERE ts >= ?" if since else "") + " ORDER BY id", (since,) if since else ()).fetchall()


def actions(since: str | None = None) -> tuple[dict, list]:
    """Per experience id its rebuilt label inputs {data, ok, serial, instance, tool, ts}, and the rating rows in time order."""
    acts: dict[str, dict] = {}
    ratings = []
    for _id, ts, ev, oid, inst, conv, tool, _h, payload in _events(since):
        p = json.loads(payload)
        if ev == "rating":
            ratings.append((p.get("target"), p.get("note"), p.get("scorer"), p.get("certainty")))
        elif ev == "outcome":
            acts[oid] = {"data": {"before": {"shown": p["shown"], "from_memory": p["from_memory"]}, "prompt_shown": p["prompt_shown"],
                                  "error_hints": p["error_hints"]},
                         "ok": p["ok"], "serial": conv, "instance": inst, "tool": tool, "ts": p.get("experience_ts") or ts}
        elif ev in LABEL_KEYS and oid in acts:
            acts[oid]["data"][ev] = p.get("value")
    return acts, ratings


def observations(since: str | None = None, active: set | None = None):
    """The rated actions from the log, in the shape of bandit._observations_of (via bandit.observation). active: if given, only these
    experience ids (the counters read active experiences only — an archived or deleted one is a named difference)."""
    from . import bandit, scorer
    acts, ratings = actions(since)
    grades = scorer.grade_details(ratings)
    out = []
    for oid, a in acts.items():
        if active is not None and oid not in active:
            continue
        ok = True if a["ok"] == "yes" else False if a["ok"] == "no" else None
        ob = bandit.observation(a["data"], ok, a["serial"], a["instance"], a["tool"], grades)
        if ob is not None:
            out.append((a["ts"], ob))
    return out


def counters(active: set | None = None) -> dict[str, dict]:
    """The hint counters from the log, with the same arithmetic as bandit.recompute (base rates over the last BASE_DAYS)."""
    from . import bandit
    obs = observations(active=active)
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - bandit.BASE_DAYS * 86400))
    rates = bandit._base_rates([ob for ts, ob in obs if str(ts) >= since])
    return {h: bandit.useful_value(z) for h, z in bandit.counters_from([ob for _ts, ob in obs], rates).items()}


def equivalence(since: str) -> dict:
    """§2.3 on a production copy: the counters from the log against the counters bandit.recompute's arithmetic gives on the SAME
    actions — the active experiences created since `since` (the log's start). Any difference there fails; the production counters
    over all history differ by the named class pre_log_history and are reported descriptively."""
    from . import bandit
    with g.reading() as con:
        active = {r[0] for r in con.execute("SELECT id FROM object WHERE kind = 'experience' AND mode = 'active' AND ts >= ?", (since,))}
    log_c = counters(active=active)
    obs = [ob for ob in bandit._observations_of(since)]
    cut = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - bandit.BASE_DAYS * 86400))
    exp_c = {h: bandit.useful_value(z) for h, z in
             bandit.counters_from(obs, bandit._base_rates(list(bandit._observations_of(max(since, cut))))).items()}
    diff = sorted(h for h in set(log_c) | set(exp_c) if log_c.get(h) != exp_c.get(h))
    with g.reading() as con:
        prod = {r[0] for r in con.execute("SELECT id FROM object WHERE data LIKE ?", ('%"useful"%',))}
    return {"since": since, "compared_hints": len(set(log_c) | set(exp_c)), "equal": len(set(log_c) | set(exp_c)) - len(diff),
            "different": len(diff), "pass": not diff, "pre_log_history_hints": len(prod - set(log_c)),
            "example_differences": diff[:20]}


# ---- retention and the vi_stats line ------------------------------------------------------------------------------------------------

def cleanup(days: int | None = None) -> int:
    """Delete whole days older than DAYS; the count is returned and kept for vi_stats (nothing vanishes silently)."""
    _table()
    bound = (datetime.now(timezone.utc) - timedelta(days=days or DAYS)).strftime("%Y-%m-%dT00:00:00")
    with g.lock:
        n = g.db().execute("DELETE FROM feedback_event WHERE ts < ?", (bound,)).rowcount
        g.db().commit()
    _deleted["n"] += n
    return n


_deleted = {"n": 0}


def line(days: float = 7) -> str:
    _table()
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    with g.reading() as con:
        rows = con.execute("SELECT event, COUNT(*) FROM feedback_event WHERE ts >= ? GROUP BY event", (since,)).fetchall()
    c = dict(rows)
    fails = {k: v for k, v in FAILURES.items() if v}
    return (f"feedback log ({SCHEMA}, step 2): {sum(c.values())} events in {days:g} d — "
            + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + (f" · write failures {fails}" if fails else " · no write failure")
            + f" · retention {DAYS} d, deleted since start {_deleted['n']}")
