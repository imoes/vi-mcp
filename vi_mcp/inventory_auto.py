"""Z13 stage C (`inventory_rules = auto`): a structural question about the inventory gets the rule answer by itself, first, followed by
the normal hits — the passed state of Z13-6 (RESULT_Z13_6, z13 933c152c) and nothing else (the user's decision of 07.12.2026: "Genau
den geprüften Code einschalten").

The passed state, piece by piece:
- the logic files inventory_rules.py, inventory_facts.py, inventory_shadow.py and rules/inventory.lp are byte-identical to
  vi-logic-path 3de7a36b (tests/test_inventory_lvc.py pins their sha256);
- the goal step and the check step are byte copies of the research runner (inventory_lvc.py, its pins and both run hashes);
- the runner's flow (arm LVc): names_for(kb, [], q), the offer of units and images, goal_step(contrast=True) with the type check over
  every page, check_step with SYSTEM_CHECK_C — "same" keeps the goal, anything else is goal(none);
- the answer as the score script computed it end to end: inventory_rules.answer over every page of the fact set, with an empty page
  text store (Pages({})), so the fetch loop sees no mention text — exactly as in the gate;
- the model: the gate's 35B model, behind its own config `inventory_model` {url, token, model, expect}. Before any model call
  the endpoint's /v1/models must report the id in `expect` (the pin lives in the server config, never in this public code); else the
  state is `model_not_pinned` and the search answers alone. The llama.cpp build (/props build_info) is recorded in the start-up line
  and in vi_stats; the gate's run did not record it (a named gap).

Fallback (PLAN_Z13_IN_VI §2, §8a): every state other than `answered` gives the plain search, unchanged, with one line that names the
state; no named state reaches a caller as an answer. A round the endpoint answered WITHOUT the grammar (inventory_shadow.model_client
retries without it on HTTP 400) is outside the passed state: `grammar_off`, the search answers alone, counted.

Which searches: the stage-A intent check (inventory_shadow.cue + known_mention: a type cue AND a host or image the asker's inventory
knows) and only a logged search (reinforce not false). Cost: the stage-A daily cap on model calls (`inventory_rules_daily_max`), shared
with the shadow; beyond it `skipped_cap`. Every run is a record in the shadow table (no question text, page ids instead of names),
with mode "auto", so vi_stats counts states, model-call latency and days at the cap.

Named limits: production facts come from the live inventory pages the asker may see, not the gate's frozen kb (0dd7f508…); the "/"
left boundary of inventory_rules.mentioned (3 of the gate's 4 wrong goals) and the count_guests/count_containers confusion (1 of 4)
ship unchanged."""
from __future__ import annotations

import json
import threading
import time
import urllib.request

from clingo_object.notation import IncompleteError

from . import inventory_facts as F
from . import inventory_lvc as L
from . import inventory_rules as R
from . import inventory_shadow as S
from .log_output import log

MODE = "off"                 # "auto" when config inventory_rules = auto
#: config inventory_model {url, token, model, expect}; None = not configured (stage C then never answers)
MODEL: dict | None = None
CHECK_TTL_S = 3600.0         # the pin is re-read at most once an hour, inside a request (no background job)
STATES_FALLBACK = ("not_pinned", "no_solver", "skipped_cap", "grammar_off", "model_error", "no_final", "goal_none", "check_different",
                   "incomplete", "both", "unknown_entity", "ambiguous_entity", "no_goal", "invalid")

#: tests replace this: base url -> {"ids": [...], "build": str | None} or raises
probe_fn = None
_pin = {"state": "unchecked", "at": 0.0, "ids": None, "build": None, "reason": "not checked yet"}
_pin_lock = threading.Lock()


class GrammarOff(Exception):
    """The endpoint answered a round without the grammar: outside the passed state."""


def _base(url: str) -> str:
    u = url.rstrip("/")
    for tail in ("/chat/completions", "/v1"):
        if u.endswith(tail):
            u = u[: -len(tail)]
    return u


def _probe(base: str) -> dict:
    if probe_fn is not None:
        return probe_fn(base)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    hdr = {"Authorization": f"Bearer {MODEL['token']}"} if MODEL and MODEL.get("token") else {}

    def get(path):
        with op.open(urllib.request.Request(base + path, headers=hdr), timeout=10) as r:
            return json.load(r)
    ids = [m.get("id") for m in (get("/v1/models").get("data") or [])]
    try:
        build = get("/props").get("build_info")
    except Exception:  # noqa: BLE001 — the build is recorded when the endpoint offers it
        build = None
    return {"ids": ids, "build": build}


def pin(force: bool = False) -> dict:
    """The model check: "pinned" only when /v1/models reports the configured `expect` id. Cached for CHECK_TTL_S."""
    with _pin_lock:
        if not force and _pin["state"] != "unchecked" and time.monotonic() - _pin["at"] < CHECK_TTL_S:
            return dict(_pin)
    if not MODEL or not MODEL.get("url"):
        res = {"state": "not_configured", "ids": None, "build": None, "reason": "no inventory_model in the config"}
    elif not MODEL.get("expect"):
        res = {"state": "not_configured", "ids": None, "build": None, "reason": "inventory_model has no expect (the pinned model id)"}
    else:
        try:
            p = _probe(_base(MODEL["url"]))
            ok = MODEL["expect"] in (p.get("ids") or [])
            res = {"state": "pinned" if ok else "mismatch", "ids": p.get("ids"), "build": p.get("build"),
                   "reason": "" if ok else "the endpoint reports another model than the pinned one"}
        except Exception as e:  # noqa: BLE001 — named, never silent
            res = {"state": "unreachable", "ids": None, "build": None, "reason": type(e).__name__}
    with _pin_lock:
        _pin.update(res, at=time.monotonic())
        return dict(_pin)


def head() -> str:
    if MODE != "auto":
        return "inventory rules stage C (auto): off"
    p = pin(force=True)
    return (f"inventory rules stage C (auto): on, translator LVc (Z13-6), model check {p['state']}"
            + (f" ({p['reason']})" if p.get("reason") else "") + f", llama.cpp build {p.get('build') or 'not reported'}"
            + f", cap {S.DAILY_MAX} model calls/day")


def _client():
    """inventory_shadow.model_client on the pinned endpoint, wrapped: the daily cap before each call, a grammar-less round refused."""
    raw = S.model_client({"url": MODEL["url"], "token": MODEL.get("token"), "model": MODEL.get("model")})
    calls = {"n": 0, "s": []}

    def call(messages, grammar):
        if not S._reserve_call():
            raise R.CapReached(calls["n"])
        calls["n"] += 1
        r = raw(messages, grammar)
        calls["s"].append(r.get("s"))
        if grammar and r.get("grammar") is False:
            raise GrammarOff()
        return r
    return call, calls


def answer(question: str, sid: str | None, instance: str) -> dict | None:
    """The rule path for one logged vi_recall in auto: None when the question is no candidate (the search answers as before), else
    {"state", "reason", "block"} — block is the text put before the hits (the answer when answered, else one line naming the state).
    Never raises."""
    if MODE != "auto":
        return None
    try:
        S._tables()
        return _answer(question or "", sid, instance)
    except Exception as e:  # noqa: BLE001 — the rule path must never cost the search
        try:
            S._count(f"error:{type(e).__name__}")
        except Exception:  # noqa: BLE001
            pass
        log(f"inventory auto: {type(e).__name__}: {str(e)[:200]}")
        return {"state": "error", "reason": type(e).__name__, "block": _line("error", type(e).__name__)}


def _line(state: str, reason: str) -> str:
    return (f"[inventory rules: no rule answer — {state}" + (f" ({reason})" if reason else "") + "; the search hits below answer]")


def _done(sid, state, reason, qtype, calls, rec) -> dict:
    S._record(sid, state, reason, qtype, calls["n"] if isinstance(calls, dict) else calls, {**rec, "mode": "auto", "translator": "lvc"})
    S._count(f"auto:{state}")
    return {"state": state, "reason": reason, "block": _line(state, reason)}


def _answer(question: str, sid: str | None, instance: str) -> dict | None:
    t0 = time.perf_counter()
    S._count("checked")
    c = S.cue(question)
    if c is None:
        S._count("not_candidate:no_type_cue")
        return None
    kb, _pages_text, skipped = F.for_viewer(instance)
    if not S.known_mention(kb, question):
        S._count("not_candidate:no_known_name")
        return None
    S._count("candidate")
    base = {"cue": c, "facts": {"pages": len(kb.by_page), "facts": sum(len(f) for f in kb.by_page.values()),
                                "skipped": dict(sorted(skipped.items())), "refused": dict(sorted(kb.refused.items())),
                                "dropped": dict(sorted(kb.dropped.items()))}}
    from . import logic
    if not logic.available():
        return _done(sid, "no_solver", f"clingo not available: {logic.unavailable_reason()}"[:200], None, 0, base)
    p = pin()
    base["model_check"] = {"state": p["state"], "build": p.get("build")}
    if p["state"] != "pinned":
        return _done(sid, "not_pinned", f"model check {p['state']}" + (f": {p['reason']}" if p.get("reason") else ""), None, 0, base)
    pages, every = F.Pages({}), list(kb.by_page)  # as the runner and the score script: no mention text, every page
    names = R.names_for(kb, [], question)
    units, images = R.mentioned(question, kb.known_units()), R.mentioned(question, kb.known_images())
    call, calls = _client()
    base["sizes"] = {"names": len(names), "units": len(units), "images": len(images)}
    try:
        rounds, ok = L.goal_step(R, kb, pages, every, question, names, units, images, call, contrast=True)
        goal = R.parse_goal(rounds[-1]["atom"])[0] if ok else None
        check = None
        if ok and goal is not None:
            check = L.check_step(question, goal, call, L.SYSTEM_CHECK_C)
    except R.CapReached:
        return _done(sid, "skipped_cap", f"daily cap {S.DAILY_MAX} model calls", None, calls, base)
    except GrammarOff:
        return _done(sid, "grammar_off", "the endpoint answered without the grammar (outside the passed state)", None, calls, base)
    except IncompleteError as e:
        return _done(sid, "incomplete", "enumeration (type check)", None, calls, {**base, "detail": str(e)[:200]})
    except Exception as e:  # noqa: BLE001 — the endpoint failed: named, with its class
        S._count(f"model_error:{type(e).__name__}")
        return _done(sid, "model_error", type(e).__name__, None, calls, base)
    meta = {**base, "rounds": [{k: r.get(k) for k in ("s", "prompt_tokens", "finish", "error", "grammar", "contrast")} for r in rounds],
            "check": (check or {}).get("verdict"), "model_s": calls["s"]}
    if not ok:
        return _done(sid, "no_final", rounds[-1].get("error") or "no_round", None, calls, meta)
    if goal is None:
        return _done(sid, "goal_none", "contrast sentence" if rounds[-1].get("contrast") else "none of these", None, calls, meta)
    if check["verdict"] != "same":
        return _done(sid, "check_different", f"check said {check['verdict']}", goal[0], calls,
                     {**meta, "type": goal[0], "args": S.goal_args(kb, goal)})
    res = R.answer(kb, pages, every, goal)
    rec = {**meta, "type": goal[0], "args": S.goal_args(kb, goal), "coverage": res.get("coverage") or {},
           "answer": S._answer(kb, goal, res.get("answer")), "why_pages": sorted({o for _e, o in res.get("why") or []}),
           "fetch_rounds": res.get("rounds", 0), "ms": round((time.perf_counter() - t0) * 1000)}
    if res["state"] != "answered":
        return _done(sid, res["state"], res.get("reason") or "", goal[0], calls, rec)
    S._record(sid, "answered", "", goal[0], calls["n"], {**rec, "mode": "auto", "translator": "lvc"})
    S._count("auto:answered")
    return {"state": "answered", "reason": "", "block": render_answer(kb, goal, res)}


def render_answer(kb: F.Kb, goal, res: dict) -> str:
    """The rule answer for the caller: the question as the rules read it, the answer, the pages it rests on, the coverage."""
    why = sorted({o for _e, o in res.get("why") or []})
    cov = res.get("coverage") or {}
    ans = res.get("answer")
    return ("[inventory rules (Z13 stage C, translator LVc, measured: 4 wrong goals of 599, CP 1.52 %; the search hits follow)]\n"
            f"Read as: {L.render(goal, 0)}\n"
            f"Answer: {json.dumps(ans, ensure_ascii=False, default=str)}\n"
            f"Rests on: {', '.join(why) if why else '—'}"
            + (f"\nCoverage: {json.dumps(cov, ensure_ascii=False, sort_keys=True, default=str)}" if cov else ""))


def line(days: float = 7) -> str:
    """vi_stats: the switch, the pin, and the auto states from the shared records."""
    if MODE != "auto":
        return "    inventory rules stage C (auto): off"
    p = dict(_pin)
    try:
        s = S.stats(days)
    except Exception as e:  # noqa: BLE001
        return f"    inventory rules stage C (auto): on · statistics unavailable ({type(e).__name__})"
    autos = {k.split(":", 1)[1]: n for k, n in s["counts"].items() if k.startswith("auto:")}
    st = " · ".join(f"{k} {n}" for k, n in sorted(autos.items())) or "none yet"
    lat = (f" · model call p50 {s['model_s_p50']:.2f} s, p95 {s['model_s_p95']:.2f} s" if s["model_s_p50"] is not None else "")
    return (f"    inventory rules stage C (auto): on · model check {p['state']}, llama.cpp build {p.get('build') or 'not reported'}"
            f" · last {days:g} days: {s['counts'].get('candidate', 0)} candidates, {s['counts'].get('model_calls', 0)} model calls "
            f"({s['days_at_cap']} day(s) at the cap {S.DAILY_MAX}) · auto states: {st}{lat}")
