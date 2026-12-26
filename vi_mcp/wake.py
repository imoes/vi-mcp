"""Wake (0.87.0, docs/DESIGN_VI_WAKE.md): a question to an idle session is answered by one model turn in a fork of that session.

Delivery of a question is pull-only (questions.deliver at the target's next vi_before). A local dispatcher on the machine where the
sessions run (`vi-mcp wake serve`, vi_mcp/wake_dispatch.py) asks this server over HTTP (POST /wake) which questions are wakeable,
claims one, starts the model turn and posts its answer. The server side here keeps:

- the registry: a hook announces the client's own session id and the machine's wake id at `initialize` (clientInfo.claude_session,
  clientInfo.wake_host); stored per hook conversation, only while the switch is on;
- the turn state per registered conversation, from the hook (/signal art=turn): busy (prompt submitted) · idle (the turn ended) ·
  ended (the session ended); a conversation without a report yet has no state (named: recipient_state_unknown);
- the grants: one per question, ever (primary key), with a nonce, a TTL and one use. The model turn's MCP connection carries the
  nonce (header X-VI-Wake) and is read-only (WAKE_TOOLS); the dispatcher posts the answer with the same nonce;
- the outcome class of every question the dispatcher saw (OUTCOMES), on the question (data.wake, a change per new class) — counted in
  vi_stats. Nothing disappears silently.

Switch `wake` (config): off (default) | on. Off: nothing is registered, /wake answers 409 with the reason, no grant is made.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from . import memory as g

MODE = "off"  # config wake: off | on (A2: off by default)
IDLE_S = 120  # a recipient counts as idle this long after its last turn ended (the same window as questions.ALIAS_IDLE_S)
GRANT_S = 900  # a grant is valid for 15 minutes
RATE_PER_HOUR = 6  # grants per machine and hour (the draft's limit; the dispatcher keeps the same limit locally)
TURN_STATES = ("busy", "idle", "ended")
HOST = re.compile(r"[A-Za-z0-9-]{8,64}")
CLIENT_SESSION = re.compile(r"[A-Za-z0-9._-]{8,80}")
#: tools a wake run's MCP connection may call — reading only (design §5, O5: no file tools, the VI only)
WAKE_TOOLS = frozenset({"vi_recall", "vi_object", "vi_questions", "vi_drilldown"})

#: every class a question the dispatcher saw can end in (design §7). Exhaustive; a new class needs a line in the design note.
SERVER_CLASSES = ("not_addressed", "recipient_not_registered", "recipient_state_unknown", "recipient_busy", "expired",
                  "answered_meanwhile", "wake_off")
DISPATCHER_CLASSES = ("needs_session", "sender_not_registered", "topic_missing", "rate_limited", "context_too_large",
                      "question_changed", "run_failed", "uncertain")
OUTCOMES = ("wakeable", "claimed", "answered", "answer_secret") + SERVER_CLASSES + DISPATCHER_CLASSES
#: classes after which the grant of a claimed question is closed (it is never used again)
FINAL = frozenset({"answered", "answer_secret", "needs_session", "context_too_large", "question_changed", "run_failed", "uncertain",
                   "answered_meanwhile", "expired"})
#: classes after which `due` no longer offers the question. Not context_too_large (decided before any claim: the session's context
#: shrinks at a compaction, the limit can be raised), nor the other pre-claim classes (sender, topic, rate) — they are checked again.
DECIDED = (FINAL - {"context_too_large"}) | {"claimed"}

counts = {"registered": 0, "turn_reports": 0, "turn_unknown_session": 0, "attach_refused": 0, "readonly_refused": 0}


class Refused(ValueError):
    """A named refusal of /wake; its text is the reason."""


def on() -> bool:
    return MODE == "on"


def _tables() -> None:
    with g.lock:
        g.db().execute("CREATE TABLE IF NOT EXISTS wake_session (conversation TEXT PRIMARY KEY, instance TEXT NOT NULL, client TEXT NOT NULL, "
                       "client_session TEXT NOT NULL, host TEXT NOT NULL, turn TEXT, turn_ts TEXT, ts TEXT NOT NULL)")
        g.db().execute("CREATE TABLE IF NOT EXISTS wake_host (host TEXT NOT NULL, instance TEXT NOT NULL, seen TEXT NOT NULL, "
                       "PRIMARY KEY (host, instance))")
        g.db().execute("CREATE TABLE IF NOT EXISTS wake_grant (question TEXT PRIMARY KEY, nonce_hash TEXT NOT NULL, instance TEXT NOT NULL, "
                       "host TEXT NOT NULL, target TEXT NOT NULL, created TEXT NOT NULL, expires TEXT NOT NULL, used TEXT, outcome TEXT, "
                       "cost TEXT, run_conversation TEXT)")
        g.db().commit()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="milliseconds")


def _hash(nonce: str) -> str:
    return hashlib.sha256(nonce.encode()).hexdigest()


# ── registry and turn state ────────────────────────────────────────────────────────────────────────────────────────────────────

def register(conversation: str, instance: str, client: str, client_session, host) -> bool:
    """At initialize of a hook conversation: remember its client session id and machine. Only with the switch on and valid ids; the
    session id is opaque (no path, no project), the host a random id from the machine's wake.json."""
    if not on() or not isinstance(client_session, str) or not isinstance(host, str):
        return False
    if not CLIENT_SESSION.fullmatch(client_session) or not HOST.fullmatch(host):
        return False
    _tables()
    with g.lock:
        g.db().execute("DELETE FROM wake_session WHERE conversation = ?", (conversation,))
        g.db().execute("INSERT INTO wake_session (conversation, instance, client, client_session, host, ts) VALUES (?, ?, ?, ?, ?, ?)",
                       (conversation, instance, client, client_session, host, g.now()))
        g.db().commit()
    counts["registered"] += 1
    return True


def turn(conversation: str, state: str) -> bool:
    """The hook reports the turn state of its session. False: not a registered conversation (counted)."""
    if state not in TURN_STATES:
        raise Refused(f"state must be one of {', '.join(TURN_STATES)}")
    _tables()
    with g.lock:
        n = g.db().execute("UPDATE wake_session SET turn = ?, turn_ts = ? WHERE conversation = ?", (state, g.now(), conversation)).rowcount
        g.db().commit()
    counts["turn_reports" if n else "turn_unknown_session"] += 1
    return bool(n)


def _registered(conversation: str | None) -> dict | None:
    """The registration that stands for this conversation: itself, or its paired hook (session.root)."""
    from . import session
    if not conversation:
        return None
    _tables()
    for c in dict.fromkeys(x for x in (conversation, session.root(conversation), session.pairing_of(conversation)) if x):
        with g.lock:
            r = g.db().execute("SELECT conversation, instance, client, client_session, host, turn, turn_ts FROM wake_session WHERE conversation = ?",
                               (c,)).fetchone()
        if r:
            return dict(zip(("conversation", "instance", "client", "client_session", "host", "turn", "turn_ts"), r))
    return None


def _target(d: dict) -> str | None:
    """The conversation a question is addressed to: #conversation, or the holder of @alias. None: the instance as a whole."""
    from . import questions
    if d.get("to_conversation"):
        return d["to_conversation"]
    if d.get("to_alias"):
        held = questions.alias_holder(d["to"], d["to_alias"])
        return held[0] if held else None
    return None


def classify(o: g.MemoryObject, now: datetime | None = None) -> tuple[str, dict | None]:
    """(class, registration) of one question — `wakeable` or a named server class (SERVER_CLASSES). Pure apart from reading."""
    from . import session
    d = o.data
    if not on():
        return "wake_off", None
    if d.get("state") == "expired":
        return "expired", None
    if d.get("state") == "answered" or d.get("answers"):
        return "answered_meanwhile", None
    target = _target(d)
    if not target:
        return "not_addressed", None
    reg = _registered(target)
    if not reg or reg["instance"] != d["to"]:
        return "recipient_not_registered", None
    if reg["turn"] == "ended" or not session.is_open(target):
        return "wakeable", {**reg, "target": target, "ended": True}
    if reg["turn"] is None:
        return "recipient_state_unknown", reg
    if reg["turn"] == "busy":
        return "recipient_busy", reg
    since = datetime.fromisoformat(reg["turn_ts"])
    if ((now or _now()) - since).total_seconds() < IDLE_S:
        return "recipient_busy", reg  # idle for less than IDLE_S: the user may be typing the next prompt
    quiet = session.idle_seconds(reg["conversation"])
    if quiet is not None and quiet < IDLE_S:
        # the hook sent a request after the turn ended — the session works again without a new prompt (e.g. a background task
        # finished); the last request of the hook's own conversation decides, not only the reported state
        return "recipient_busy", reg
    return "wakeable", {**reg, "target": target, "ended": False}


def record(o: g.MemoryObject, outcome: str, detail: str = "", who: str = "vi") -> bool:
    """Put the outcome class on the question; a change is written only when the class or its detail changes (a re-check of a busy
    recipient every minute must not write every minute). Returns True when it changed."""
    if outcome not in OUTCOMES:
        raise Refused(f"unknown outcome {outcome!r} — one of {', '.join(OUTCOMES)}")
    w = dict(o.data.get("wake") or {})
    if w.get("outcome") == outcome and w.get("detail", "") == detail:
        return False
    w.update({"outcome": outcome, "detail": detail, "ts": g.now()})
    o.data["wake"] = w
    o.change(who, f"wake: {outcome}" + (f" ({detail})" if detail else ""), "wake dispatcher (docs/DESIGN_VI_WAKE.md §7)")
    g.save(o)
    return True


# ── the dispatcher's calls (POST /wake) ────────────────────────────────────────────────────────────────────────────────────────

def _question(qid: str, instance: str) -> g.MemoryObject:
    o = g.load(qid or "")
    if not o or o.kind != "question" or o.data.get("to") != instance or o.mode in ("quarantine", "refuted", "withdrawn"):
        raise Refused(f"{qid} is not a question to {instance}")
    return o


def _seen(host: str, instance: str) -> None:
    _tables()
    with g.lock:
        g.db().execute("DELETE FROM wake_host WHERE host = ? AND instance = ?", (host, instance))
        g.db().execute("INSERT INTO wake_host (host, instance, seen) VALUES (?, ?, ?)", (host, instance, g.now()))
        g.db().commit()


def _check_host(host) -> str:
    if not on():
        raise Refused("wake is off on this server (config wake = \"off\")")
    if not isinstance(host, str) or not HOST.fullmatch(host):
        raise Refused("host: the machine's wake id (8–64 letters, digits, '-') from wake.json")
    return host


def due(instance: str, host) -> dict:
    """Open questions to `instance` and their class. Wakeable ones on this host come whole (the dispatcher re-checks sender, topic and
    the fixed rule locally); the classes of the others are recorded on the question and counted in `skipped`."""
    from . import questions
    host = _check_host(host)
    _seen(host, instance)
    with g.lock:
        ids = [r[0] for r in g.db().execute(
            "SELECT id FROM object WHERE kind = 'question' AND json_extract(data, '$.state') IN ('open', 'delivered') "
            "AND mode NOT IN ('quarantine', 'refuted', 'withdrawn') AND json_extract(data, '$.to') = ? ORDER BY ts LIMIT 200", (instance,))]
    items, skipped = [], {}
    for oid in ids:
        o = g.load(oid)
        if o is None:
            continue
        if (o.data.get("wake") or {}).get("outcome") in DECIDED:
            continue  # already decided (at most one wake per question, ever)
        cls, reg = classify(o)
        if cls == "wakeable" and reg["host"] != host:
            skipped["other_host"] = skipped.get("other_host", 0) + 1  # another machine's dispatcher decides it
            continue
        if cls != "wakeable":
            record(o, cls)
            skipped[cls] = skipped.get(cls, 0) + 1
            continue
        d = o.data  # wakeable is not recorded: it is not an outcome, the claim or a dispatcher class follows
        items.append({"id": o.id, "from": d["from"], "from_conversation": d.get("from_conversation"),
                      "from_aliases": questions.aliases_of(d["from"], d.get("from_conversation")) if d.get("from_conversation") else [],
                      "to": d["to"], "to_conversation": d.get("to_conversation"), "to_alias": d.get("to_alias"),
                      "text": str(d.get("content") or o.text), "ts": o.ts, "client": reg["client"],
                      "client_session": reg["client_session"], "ended": reg["ended"]})
    return {"items": items, "skipped": skipped}


def claim(instance: str, host, qid: str) -> dict:
    """One grant for one question, ever. Returns the nonce (only here; the server keeps its hash)."""
    host = _check_host(host)
    o = _question(qid, instance)
    cls, reg = classify(o)
    if cls != "wakeable":
        record(o, cls)
        raise Refused(f"{qid} is not wakeable: {cls}")
    if reg["host"] != host:
        raise Refused(f"{qid} belongs to another machine's dispatcher")
    _tables()
    now = _now()
    with g.lock:
        recent = g.db().execute("SELECT count(*) FROM wake_grant WHERE host = ? AND created > ?",
                                (host, _iso(now - timedelta(hours=1)))).fetchone()[0]
    if recent >= RATE_PER_HOUR:
        record(o, "rate_limited")
        raise Refused(f"rate limit: {RATE_PER_HOUR} wakes per machine and hour")
    nonce = secrets.token_urlsafe(32)
    try:
        with g.lock:
            g.db().execute("INSERT INTO wake_grant (question, nonce_hash, instance, host, target, created, expires) VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (o.id, _hash(nonce), instance, host, reg["target"], _iso(now), _iso(now + timedelta(seconds=GRANT_S))))
            g.db().commit()
    except Exception as e:  # noqa: BLE001 — the primary key: a second claim of the same question
        with g.lock:
            g.db().rollback()
        raise Refused(f"{qid} was claimed before — at most one wake per question") from e
    record(o, "claimed", host)
    return {"nonce": nonce, "expires_s": GRANT_S, "target": reg["target"], "ended": reg["ended"]}


def _grant(qid: str, nonce, instance: str, host: str | None = None) -> dict:
    _tables()
    with g.lock:
        r = g.db().execute("SELECT question, nonce_hash, instance, host, target, expires, used FROM wake_grant WHERE question = ?",
                           (qid,)).fetchone()
    if not r or not isinstance(nonce, str) or not secrets.compare_digest(r[1], _hash(nonce)) or r[2] != instance \
            or (host is not None and r[3] != host):
        raise Refused("no valid grant for this question")
    if r[6]:
        raise Refused(f"the grant for {qid} was used ({r[6][:16]})")
    if datetime.fromisoformat(r[5]) < _now():
        raise Refused(f"the grant for {qid} expired")
    return {"question": r[0], "target": r[4]}


def _close(qid: str, outcome: str, cost=None) -> None:
    with g.lock:
        g.db().execute("UPDATE wake_grant SET used = ?, outcome = ?, cost = ? WHERE question = ? AND used IS NULL",
                       (g.now(), outcome, json.dumps(cost) if cost is not None else None, qid))
        g.db().commit()


def _cost(cost) -> dict | None:
    """The client's own cost report, numbers only (total_cost_usd, input/output tokens); anything else is dropped."""
    if not isinstance(cost, dict):
        return None
    out = {k: float(v) for k, v in cost.items() if k in ("usd", "input_tokens", "output_tokens", "cache_read_tokens", "turns")
           and isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0}
    return out or None


def has_secret(text: str) -> bool:
    """A1: the answer and its evidence go through the server's credential checks (anonymize.without_secrets and strip_credentials, the
    checks behind secret_sweep). Pure."""
    from . import anonymize
    return anonymize.without_secrets(text) != text or anonymize.strip_credentials(text)[1] > 0


def answer(instance: str, host, qid: str, nonce, text, evidence, cost=None) -> dict:
    """The one write of a wake: the answer of the fork, as the target conversation's answer, marked via=wake."""
    from . import questions
    host = _check_host(host)
    gr = _grant(qid, nonce, instance, host)
    o = _question(qid, instance)
    c = _cost(cost)
    if o.data.get("state") not in ("open", "delivered") or o.data.get("answers"):
        cls = "expired" if o.data.get("state") == "expired" else "answered_meanwhile"
        _close(qid, cls, c)
        record(o, cls)
        raise Refused(f"{qid} is no longer open: {cls}")
    text, evidence = str(text or ""), str(evidence or "")
    if has_secret(text) or has_secret(evidence):
        _close(qid, "answer_secret", c)
        record(o, "answer_secret")
        raise Refused("answer_secret: the answer or its evidence holds a credential — nothing was posted")  # the class, never the value
    try:
        o = questions.add_answer(o, instance, text, evidence, gr["target"], via="wake", extra={"wake_host": host, **({"cost": c} if c else {})})
    except ValueError as e:
        raise Refused(str(e)) from e
    _close(qid, "answered", c)
    o = g.load(qid)
    o.data["wake_notice"] = {"target": gr["target"], "shown": False}
    record(o, "answered", host)
    return {"answered": qid, "target": gr["target"]}


def report(instance: str, host, qid: str, outcome, detail="", cost=None) -> dict:
    """A class the dispatcher decided (DISPATCHER_CLASSES). A claimed question's grant is closed by a final class."""
    host = _check_host(host)
    if outcome not in DISPATCHER_CLASSES:
        raise Refused(f"outcome must be one of {', '.join(DISPATCHER_CLASSES)}")
    detail = re.sub(r"[^A-Za-z0-9_:.,= -]", "", str(detail or ""))[:80]  # a class detail, never free text from a model
    o = _question(qid, instance)
    if outcome in FINAL:
        _tables()
        with g.lock:
            r = g.db().execute("SELECT host, used FROM wake_grant WHERE question = ?", (qid,)).fetchone()
        if r and r[0] == host and not r[1]:
            _close(qid, outcome, _cost(cost))
    record(o, outcome, detail)
    return {"recorded": outcome}


def handle(instance: str, body: dict) -> dict:
    """POST /wake: {action: due|claim|answer|report, host, …}."""
    action = body.get("action")
    if action == "due":
        return due(instance, body.get("host"))
    if action == "claim":
        return claim(instance, body.get("host"), str(body.get("id") or ""))
    if action == "answer":
        return answer(instance, body.get("host"), str(body.get("id") or ""), body.get("nonce"), body.get("text"), body.get("evidence"),
                      body.get("cost"))
    if action == "report":
        return report(instance, body.get("host"), str(body.get("id") or ""), body.get("outcome"), body.get("detail", ""), body.get("cost"))
    raise Refused("action must be due, claim, answer or report")


# ── the model turn's MCP connection ────────────────────────────────────────────────────────────────────────────────────────────

def attach(nonce: str, instance: str) -> str:
    """initialize with header X-VI-Wake: the connection belongs to the wake of one question and is read-only. Returns the question id."""
    if not on():
        counts["attach_refused"] += 1
        raise Refused("wake is off on this server")
    _tables()
    with g.lock:
        r = g.db().execute("SELECT question FROM wake_grant WHERE nonce_hash = ? AND instance = ? AND used IS NULL AND expires > ?",
                           (_hash(nonce or ""), instance, _iso(_now()))).fetchone()
    if not r:
        counts["attach_refused"] += 1
        raise Refused("X-VI-Wake: no valid grant")
    return r[0]


def allowed(name: str, args: dict) -> str | None:
    """None if a wake run may call this tool; else the reason. vi_questions may read, not claim an alias."""
    if name not in WAKE_TOOLS:
        counts["readonly_refused"] += 1
        return f"wake run: read-only — {name} is not one of {', '.join(sorted(WAKE_TOOLS))}"
    if name == "vi_questions" and (args or {}).get("alias"):
        counts["readonly_refused"] += 1
        return "wake run: read-only — no alias"
    return None


# ── vi_stats ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def stats() -> dict:
    _tables()
    with g.lock:
        sessions = g.db().execute("SELECT turn FROM wake_session").fetchall()
        hosts = g.db().execute("SELECT host, instance, seen FROM wake_host ORDER BY seen DESC").fetchall()
        grants = g.db().execute("SELECT outcome, cost FROM wake_grant").fetchall()
        rows = [r[0] for r in g.db().execute("SELECT data FROM object WHERE kind = 'question' AND data LIKE ?", ('%"wake"%',))]
    turns = {}
    for (t,) in sessions:
        turns[t or "unknown"] = turns.get(t or "unknown", 0) + 1
    outcomes = {}
    for raw in rows:
        w = (json.loads(raw) if isinstance(raw, str) else raw or {}).get("wake") or {}
        if w.get("outcome"):
            outcomes[w["outcome"]] = outcomes.get(w["outcome"], 0) + 1
    usd = sum((json.loads(c) or {}).get("usd", 0.0) for _o, c in grants if c)
    return {"mode": MODE, "sessions": turns, "dispatchers": [{"instance": i, "seen": s} for _h, i, s in hosts],
            "grants": len(grants), "grant_outcomes": {o: sum(1 for x, _c in grants if x == o) for o in {x for x, _c in grants if x}},
            "outcomes": outcomes, "usd": round(usd, 4), "counts": dict(counts)}


def line() -> str:
    """One line for vi_stats and the start-up log (A2: the effective state is visible)."""
    if not on():
        return "Wake: off (config wake = \"off\", the default; docs/DESIGN_VI_WAKE.md)"
    s = stats()
    seen = s["dispatchers"][0]["seen"][:16] if s["dispatchers"] else "never"
    return (f"Wake: on — dispatchers {len(s['dispatchers'])} (last {seen}), registered sessions "
            + (", ".join(f"{k} {v}" for k, v in sorted(s["sessions"].items())) or "0")
            + f"; grants {s['grants']}" + (f" ({', '.join(f'{k} {v}' for k, v in sorted(s['grant_outcomes'].items()))})" if s["grant_outcomes"] else "")
            + f", cost ${s['usd']}; outcomes " + (", ".join(f"{k} {v}" for k, v in sorted(s["outcomes"].items())) or "none"))
