"""Z13 stage A: the inventory rule path in the shadow of vi_recall — it runs beside a real search and is logged; the caller's answer
does not change (config `inventory_rules`: off | shadow, default off).

For every vi_recall that is logged (reinforce not false, so a `search_log` row exists):
1. A model-free intent check (PLAN_Z13_IN_VI §2a): the question must contain a cue of one of the seven types (CUES, a fixed word
   list) AND name a host — or, for node_os, an image — the inventory the asker may see knows (inventory_facts gazetteers). Only then
   is it a candidate. Every search checked is counted, with the reason it was not a candidate.
2. A candidate is sampled (`inventory_rules_share`, default 1.0) and capped: at most `inventory_rules_daily_max` model calls per UTC
   day and server (default 50). Beyond the cap the candidate is recorded as `skipped_cap`, never silent.
3. The server's own model (classify, else llm — philosophy.server_models) writes the goal atom (inventory_rules.translate), clingo
   answers (inventory_rules.answer); exactly one named state per candidate.
4. The record (table inventory_shadow, §2b) holds no question text: the type, the goal's arguments as page object ids (a name
   without a page, a unit or an image as a short hash), the state and its reason, coverage, the pages used, the answer with guests as
   page ids, every model round's duration and token counts, and the id of the search_log row it belongs to (search_log.sid). The
   question stays in search_log only, with its visibility and retention; the records follow the same retention.
The model call happens inside the request that asks (no background job). Nothing of it leaves the server.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from clingo_object.notation import IncompleteError

from . import inventory_facts as facts_mod
from . import inventory_rules as rules_mod
from . import memory as g
from .log_output import log

MODE = "off"        # config inventory_rules: off | shadow
DAILY_MAX = 50      # config inventory_rules_daily_max: model calls per UTC day and server
SHARE = 1.0         # config inventory_rules_share: the share of candidates that are run (while under the cap)
MODEL_TIMEOUT_S = 30.0

#: the type cues of the intent check (PLAN §2a), English and German, whole words, case-insensitive
CUES = {
    "count": r"how many|wie ?viele|count|anzahl",
    "guests": r"guests?|gäste|gast|vms?",
    "containers": r"containers?",
    "unit": r"units?|services?|dienste?|dienstes",
    "image": r"images?",
    "agree": r"agrees?|stimm(?:t|en)|übereinstimm\w*",
    "os": r"os|operating systems?|betriebssystem(?:e|s)?",
}
_CUE = re.compile(r"(?<![\w-])(?:" + "|".join(f"(?P<{k}>{v})" for k, v in CUES.items()) + r")(?![\w-])", re.I)

#: tests replace this: cfg -> ((messages, grammar) -> {"text", "s", "prompt_tokens", "completion_tokens", "finish", "grammar"})
client_fn = None
#: tests replace this: () -> {url, token, model} | None
server_model_fn = None

_cap_lock = threading.Lock()


# ── tables ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _tables() -> None:
    with g.lock:
        g.db().execute("CREATE TABLE IF NOT EXISTS inventory_shadow (ts TEXT NOT NULL, day TEXT NOT NULL, sid TEXT, state TEXT NOT NULL, "
                       "reason TEXT NOT NULL DEFAULT '', qtype TEXT, model_calls INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL)")
        g.db().execute("CREATE INDEX IF NOT EXISTS inventory_shadow_ts ON inventory_shadow (ts)")
        g.db().execute("CREATE TABLE IF NOT EXISTS inventory_shadow_count (day TEXT NOT NULL, key TEXT NOT NULL, n INTEGER NOT NULL, "
                       "PRIMARY KEY (day, key))")
        g.db().commit()


def _day() -> str:
    return g.now()[:10]


def _count(key: str, n: int = 1, day: str | None = None) -> None:
    day = day or _day()
    with g.lock:
        g.db().execute("INSERT OR IGNORE INTO inventory_shadow_count (day, key, n) VALUES (?, ?, 0)", (day, key))
        g.db().execute("UPDATE inventory_shadow_count SET n = n + ? WHERE day = ? AND key = ?", (n, day, key))
        g.db().commit()


def _counted(key: str, day: str) -> int:
    with g.lock:
        r = g.db().execute("SELECT n FROM inventory_shadow_count WHERE day = ? AND key = ?", (day, key)).fetchone()
    return int(r[0]) if r else 0


def _reserve_call() -> bool:
    """One model call of today's cap, taken before the call (the counter `model_calls` is the cap's only source)."""
    day = _day()
    with _cap_lock:
        if _counted("model_calls", day) >= DAILY_MAX:
            return False
        _count("model_calls", 1, day)
        return True


def _record(sid: str | None, state: str, reason: str, qtype: str | None, model_calls: int, data: dict) -> None:
    ts = g.now()
    with g.lock:
        g.db().execute("INSERT INTO inventory_shadow (ts, day, sid, state, reason, qtype, model_calls, data) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (ts, ts[:10], sid, state, reason or "", qtype, model_calls, json.dumps(data, ensure_ascii=False)))
        g.db().commit()
    _count(f"state:{state}", 1, ts[:10])


def cleanup(bound: str) -> int:
    """The records and counts follow the search log's retention (evaluation.cleanup_log)."""
    _tables()
    with g.lock:
        n = g.db().execute("DELETE FROM inventory_shadow WHERE ts < ?", (bound,)).rowcount
        g.db().execute("DELETE FROM inventory_shadow_count WHERE day < ?", (bound[:10],))
        g.db().commit()
    return n


# ── the model ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def server_model() -> dict | None:
    """The server's own configured model: classify, else llm (as the philosophy prose) — never an external service."""
    if server_model_fn is not None:
        return server_model_fn()
    from . import philosophy
    return philosophy.server_models()[0]


def model_client(cfg: dict):
    """(messages, grammar) -> reply: temperature 0, thinking off, NO token cap (project rule), a GBNF grammar per request; an
    endpoint that answers HTTP 400 to the grammar gets the request once more without it (the round records grammar false)."""
    if client_fn is not None:
        return client_fn(cfg)
    import urllib.error
    import urllib.request
    from clingo_object import philosophy_explain as pe
    from clingo_object.agent import chat_post
    url = cfg["url"] if cfg["url"].rstrip("/").endswith("/chat/completions") else cfg["url"].rstrip("/") + "/chat/completions"
    header = {"Authorization": f"Bearer {cfg['token']}"} if cfg.get("token") else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(messages: list[dict], grammar: str | None) -> dict:
        body = {"messages": messages, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False},
                **({"model": cfg["model"]} if cfg.get("model") else {})}
        t = time.perf_counter()
        used = bool(grammar)
        try:
            r = chat_post(url, {**body, "grammar": grammar} if grammar else body, header, MODEL_TIMEOUT_S, opener)
        except urllib.error.HTTPError as e:
            if e.code != 400 or not grammar:
                raise
            r, used = chat_post(url, body, header, MODEL_TIMEOUT_S, opener), False
        u = r.get("usage") or {}
        c = (r.get("choices") or [{}])[0]
        return {"text": pe.clean((c.get("message") or {}).get("content") or ""), "s": round(time.perf_counter() - t, 3),
                "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
                "finish": c.get("finish_reason"), "grammar": used}
    return call


# ── the intent check ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
def cue(question: str) -> str | None:
    """The first type cue in the question, or None. Pure."""
    m = _CUE.search(question or "")
    return m.lastgroup if m else None


def known_mention(kb: facts_mod.Kb, question: str) -> bool:
    """The question names a host the inventory knows (a short name of the gazetteer) or an image (node_os names no host)."""
    known = kb.known_names()
    if any(w in known for w in rules_mod.HOSTLIKE.findall((question or "").lower())):
        return True
    return bool(rules_mod.mentioned(question or "", kb.known_images()))


# ── privacy of the record: no names, page ids ──────────────────────────────────────────────────────────────────────────────────────
def _hash(kind: str, value: str) -> dict:
    return {kind: "sha256:" + hashlib.sha256(str(value).encode()).hexdigest()[:16]}


def _arg(kb: facts_mod.Kb, kind: str, value):
    if value is None:
        return None
    if kind == "name":
        return {"page": kb.page[value]} if value in kb.page else _hash("name", value)
    return _hash(kind, value)


def goal_args(kb: facts_mod.Kb, goal) -> list:
    if goal is None:
        return []
    t, a, b = goal
    first = "image" if t == "node_os" else "name"
    second = "unit" if t == "absent_unit" else "image" if t == "with_image" else None
    return [_arg(kb, first, a), _arg(kb, second, b) if second else None]


def _answer(kb: facts_mod.Kb, goal, value):
    """Guests as page ids (a guest without a page as a hash); counts, labels and OS values as they are."""
    if goal and goal[0] in ("absent_unit", "with_image") and isinstance(value, list):
        return [_arg(kb, "name", v) for v in value]
    return value


# ── the shadow run ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def observe(question: str, hit_ids: list[str], sid: str | None, instance: str) -> dict | None:
    """Run the rule path beside one logged vi_recall. Never raises and never changes the caller's answer; returns the record (tests)."""
    if MODE != "shadow":
        return None
    try:
        _tables()
        return _observe(question or "", list(hit_ids or []), sid, instance)
    except Exception as e:  # noqa: BLE001 — the shadow must never cost the search; the failure is counted with its class
        try:
            _count(f"error:{type(e).__name__}")
        except Exception:  # noqa: BLE001
            pass
        log(f"inventory shadow: {type(e).__name__}: {str(e)[:200]}")
        return None


def _observe(question: str, hit_ids: list[str], sid: str | None, instance: str) -> dict | None:
    t0 = time.perf_counter()
    _count("checked")
    c = cue(question)
    if c is None:
        _count("not_candidate:no_type_cue")
        return None
    kb, pages, skipped = facts_mod.for_viewer(instance)
    if not known_mention(kb, question):
        _count("not_candidate:no_known_name")
        return None
    _count("candidate")
    cands = [o for o in hit_ids if o in kb.by_page]
    base = {"cue": c, "candidates": len(cands),
            "facts": {"pages": len(kb.by_page), "facts": sum(len(f) for f in kb.by_page.values()),
                      "skipped": dict(sorted(skipped.items())), "refused": dict(sorted(kb.refused.items())),
                      "dropped": dict(sorted(kb.dropped.items()))}}
    if random.random() >= SHARE:
        _count("skipped_sample")
        _record(sid, "skipped_sample", f"share {SHARE:g}", None, 0, base)
        return {"state": "skipped_sample", **base}
    from . import logic
    if not logic.available():  # no model call is spent when clingo cannot answer
        _count("no_solver")
        _record(sid, "no_solver", f"clingo not available: {logic.unavailable_reason()}"[:200], None, 0, base)
        return {"state": "no_solver", **base}
    cfg = server_model()
    if cfg is None:
        _count("no_model")
        _record(sid, "no_model", "no language model configured (classify or llm)", None, 0, base)
        return {"state": "no_model", **base}
    calls = {"n": 0}

    def allow() -> bool:
        if not _reserve_call():
            return False
        calls["n"] += 1
        return True
    try:
        rounds, sizes = rules_mod.translate(kb, pages, cands, question, model_client(cfg), allow)
    except rules_mod.CapReached as e:
        _count("skipped_cap")
        rec = {**base, "rounds_done": int(e.args[0]) if e.args else 0}
        reason = f"daily cap {DAILY_MAX} model calls" + (f" reached after {rec['rounds_done']} round(s)" if rec["rounds_done"] else "")
        _record(sid, "skipped_cap", reason, None, calls["n"], rec)
        return {"state": "skipped_cap", **rec}
    except IncompleteError as e:  # the type check's clingo call did not finish: what the goal means is not known
        rec = {**base, "detail": str(e)[:200]}
        _record(sid, "incomplete", "enumeration (type check)", None, calls["n"], rec)
        return {"state": "incomplete", **rec}
    except Exception as e:  # noqa: BLE001 — the endpoint failed: named, with its class
        _count(f"model_error:{type(e).__name__}")
        _record(sid, "model_error", type(e).__name__, None, calls["n"], base)
        return {"state": "model_error", **base}
    last = rounds[-1]
    goal = tuple(last["goal"]) if last["goal"] else None
    meta = {**base, "sizes": sizes, "rounds": [{k: r.get(k) for k in ("s", "prompt_tokens", "finish", "error", "grammar")} for r in rounds]}
    if last["error"]:
        res = {"state": "no_goal", "reason": last["error"], "pages": cands, "answer": None}
    elif goal is None:
        res = {"state": "no_goal", "reason": "goal(none)", "pages": cands, "answer": None}
    else:
        res = rules_mod.answer(kb, pages, cands, goal)
    rec = {**meta, "type": goal[0] if goal else None, "args": goal_args(kb, goal), "state": res["state"],
           "reason": res.get("reason") or "", "coverage": res.get("coverage") or {}, "answer": _answer(kb, goal, res.get("answer")),
           "pages": list(res.get("pages") or []), "why_pages": sorted({o for _e, o in res.get("why") or []}),
           "fetch_rounds": res.get("rounds", 0), "solve": res.get("stats"), "ms": round((time.perf_counter() - t0) * 1000)}
    _record(sid, res["state"], rec["reason"], rec["type"], calls["n"], rec)
    return rec


# ── vi_stats ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def stats(days: float = 7) -> dict:
    _tables()
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    with g.lock:
        counts = {k: int(n) for k, n in g.db().execute(
            "SELECT key, COALESCE(SUM(n), 0) FROM inventory_shadow_count WHERE day >= ? GROUP BY key", (since[:10],))}
        per_day = [int(n) for (n,) in g.db().execute(
            "SELECT n FROM inventory_shadow_count WHERE day >= ? AND key = 'model_calls'", (since[:10],))]
        rows = g.db().execute("SELECT state, data FROM inventory_shadow WHERE ts >= ? ORDER BY ts", (since,)).fetchall()
    secs = [r["s"] for _s, d in rows for r in (json.loads(d).get("rounds") or []) if r.get("s") is not None]
    states: dict[str, int] = {}
    for s, _d in rows:
        states[s] = states.get(s, 0) + 1
    newest = json.loads(rows[-1][1]).get("facts") if rows else None
    return {"days": days, "counts": counts, "states": states, "days_at_cap": sum(1 for n in per_day if n >= DAILY_MAX),
            "model_s_p50": _pct(secs, 0.5), "model_s_p95": _pct(secs, 0.95), "facts": newest}


def line(days: float = 7) -> str:
    """One line for vi_stats: the switch, candidates, model calls, the cap, the states and the latest fact set's refusals."""
    head = f"    inventory rules (Z13 stage A): {MODE}"
    if MODE == "off":
        head += " (config inventory_rules = off: the shadow does not run)"
    else:
        head += f", cap {DAILY_MAX} model calls/day, share {SHARE:g}"
    try:
        s = stats(days)
    except Exception as e:  # noqa: BLE001
        return head + f" · statistics unavailable ({type(e).__name__})"
    c = s["counts"]
    if not c:
        return head + f" · nothing recorded in {days:g} days"
    nc = ", ".join(f"{k.split(':', 1)[1]} {n}" for k, n in sorted(c.items()) if k.startswith("not_candidate:")) or "—"
    errs = ", ".join(f"{k} {n}" for k, n in sorted(c.items()) if k.startswith(("error:", "model_error:")))
    st = " · ".join(f"{k} {n}" for k, n in sorted(s["states"].items())) or "—"
    p = (f" · model call p50 {s['model_s_p50']:.2f} s, p95 {s['model_s_p95']:.2f} s" if s["model_s_p50"] is not None else "")
    f = s["facts"]
    fx = (f" · newest fact set: {f['pages']} pages, {f['facts']} facts, refused "
          + (", ".join(f"{k} {n}" for k, n in {**f['refused'], **f['skipped'], **f['dropped']}.items() if n) or "none")) if f else ""
    return (head + f" · last {days:g} days: {c.get('checked', 0)} searches checked, {c.get('candidate', 0)} candidates "
            f"(not candidates: {nc}), {c.get('model_calls', 0)} model calls ({s['days_at_cap']} day(s) at the cap), "
            f"skipped_cap {c.get('skipped_cap', 0)}, skipped_sample {c.get('skipped_sample', 0)} · states: {st}{p}{fx}"
            + (f" · errors: {errs}" if errs else ""))
