"""A guard for the memory's own background calls to its language model (classify._ask_schema: labels, training pairs, feature writer,
search questions, hint judge, hint prior, relevance). Before, a failed call returned at once and the loop started the next object:
against an endpoint that answers 503/502 at once that was a fast request stream, and nothing reached the log (the 27B outage of
04.12.2026, 08:20–08:40Z: a client on the model host sent 312 failing requests; the vi-mcp journal had no line — that it was vi-mcp is a
hypothesis). The user's decision (04.12.2026): failures counted per class, one log line per step and run, shown in vi_stats F; a stop
after FAIL_MAX consecutive failures (state model_unavailable); a pause that doubles with a cap.

The breaker is per endpoint (one model down stops every background step that uses it). Closed: calls go through. Open: calls raise
ModelUnavailable without a request, until the pause ends. Then one call is let through as a probe: success closes the breaker and resets
the pause; failure opens it again with the pause doubled (at most PAUSE_CAP_S). Counts are per step (the caller's name) and class."""
from __future__ import annotations

import threading
import time
import urllib.error
from collections import Counter, deque
from datetime import datetime, timezone

from .log_output import log

FAIL_MAX = 3
PAUSE_BASE_S = 600.0
PAUSE_CAP_S = 6 * 3600.0
_lock = threading.Lock()
#: endpoint → {"consecutive", "open_until" (monotonic), "pause_s", "opened" (count), "last_class"}
_breakers: dict[str, dict] = {}
#: (step, class) → count since the process start; class "ok" for successful calls, "skipped_open" for calls refused while open
COUNTS: Counter = Counter()
#: the finished runs of the loops that use begin()/end(): step, start, end, requests by class, the breaker state at the end
RUNS: deque = deque(maxlen=500)


class ModelUnavailable(RuntimeError):
    """The endpoint's breaker is open: no request was sent."""


def error_class(e: BaseException) -> str:
    """A short, named class of a failed model call (never its message: it may carry a URL or a token)."""
    if isinstance(e, urllib.error.HTTPError):
        return f"http_{e.code}"
    if isinstance(e, TimeoutError) or "timed out" in str(getattr(e, "reason", e)).lower():
        return "timeout"
    if isinstance(e, (urllib.error.URLError, ConnectionError, OSError)):
        return "connection"
    if isinstance(e, (ValueError, KeyError, IndexError, TypeError)):
        return "bad_answer"
    return type(e).__name__


def _endpoint_label(url: str) -> str:
    """The endpoint as it is logged: the path only (no host, no query) — enough to tell /qwen27b from /qwen35b."""
    from urllib.parse import urlsplit
    p = urlsplit(url or "").path or "/"
    return p


def is_open(url: str) -> bool:
    with _lock:
        b = _breakers.get(url)
        return bool(b and b["consecutive"] >= FAIL_MAX and time.monotonic() < b["open_until"])


def call(url: str, step: str, fn):
    """fn() under the endpoint's breaker. Raises ModelUnavailable (no request) while open; re-raises fn's own exception."""
    now = time.monotonic()
    with _lock:
        b = _breakers.setdefault(url, {"consecutive": 0, "open_until": 0.0, "pause_s": 0.0, "opened": 0, "last_class": None})
        if b["consecutive"] >= FAIL_MAX and now < b["open_until"]:
            COUNTS[(step, "skipped_open")] += 1
            raise ModelUnavailable(f"model_unavailable: {_endpoint_label(url)} paused {int(b['open_until'] - now)} s more after "
                                   f"{b['consecutive']} consecutive failures ({b['last_class']})")
    try:
        result = fn()
    except Exception as e:  # noqa: BLE001 — counted by class, then re-raised unchanged
        cls = error_class(e)
        with _lock:
            COUNTS[(step, cls)] += 1
            b["consecutive"] += 1
            b["last_class"] = cls
            if b["consecutive"] >= FAIL_MAX:
                b["pause_s"] = PAUSE_BASE_S if b["pause_s"] <= 0 else min(PAUSE_CAP_S, b["pause_s"] * 2)
                b["open_until"] = time.monotonic() + b["pause_s"]
                b["opened"] += 1
                until = datetime.fromtimestamp(time.time() + b["pause_s"], timezone.utc).strftime("%H:%M:%SZ")
                log(f"LLM guard: {_endpoint_label(url)} unavailable after {b['consecutive']} consecutive failures (last {cls}, step {step}) "
                    f"— background calls paused {int(b['pause_s'])} s, until {until}")
        raise
    with _lock:
        COUNTS[(step, "ok")] += 1
        if b["consecutive"] >= FAIL_MAX:
            log(f"LLM guard: {_endpoint_label(url)} answers again (step {step}) — breaker closed")
        b["consecutive"], b["pause_s"], b["open_until"] = 0, 0.0, 0.0
    return result


def begin(step: str) -> dict:
    """The counts at the start of a loop's run (end() logs the difference)."""
    with _lock:
        return {"step": step, "t0": datetime.now(timezone.utc).isoformat(timespec="seconds"), "counts": Counter(COUNTS)}


def end(token: dict, url: str | None = None) -> dict:
    """One log line for the run: requests by class during it and whether the breaker is open now. Returns the record."""
    with _lock:  # every step's calls during the run (a pairs run also makes "support" calls), labelled step/class
        delta = {f"{s}/{cls}": COUNTS[(s, cls)] - token["counts"][(s, cls)] for (s, cls) in list(COUNTS)}
    delta = {k: v for k, v in delta.items() if v}
    rec = {"step": token["step"], "t0": token["t0"], "t1": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "calls": delta, "breaker": "open" if url and is_open(url) else "closed"}
    RUNS.append(rec)
    ok = sum(v for k, v in delta.items() if k.endswith("/ok"))
    refused = sum(v for k, v in delta.items() if k.endswith("/skipped_open"))
    failures = {k: v for k, v in delta.items() if not k.endswith(("/ok", "/skipped_open"))}
    if delta:
        log(f"LLM guard {token['step']}: {ok} ok, failures " + (", ".join(f"{k} {v}" for k, v in sorted(failures.items())) or "none")
            + (f", refused while open {refused}" if refused else "") + f", breaker {rec['breaker']}")
    return rec


def line() -> str:
    """vi_stats F: since the process start — calls by step and class, how often a breaker opened, and which are open now."""
    with _lock:
        if not COUNTS and not _breakers:
            return "  LLM guard (background model calls): no call since the start\n"
        by_step: dict[str, Counter] = {}
        for (s, cls), n in COUNTS.items():
            by_step.setdefault(s, Counter())[cls] += n
        parts = [f"{s}: " + ", ".join(f"{c} {n}" for c, n in sorted(cn.items())) for s, cn in sorted(by_step.items())]
        now = time.monotonic()
        br = [f"{_endpoint_label(u)} opened {b['opened']}×" + (f", OPEN {int(b['open_until'] - now)} s more" if
              b["consecutive"] >= FAIL_MAX and now < b["open_until"] else ", closed") for u, b in sorted(_breakers.items())]
    return "  LLM guard (background model calls, since the start): " + " · ".join(parts) + " · breakers: " + "; ".join(br) + "\n"


def reset() -> None:
    """Tests."""
    with _lock:
        _breakers.clear()
        COUNTS.clear()
        RUNS.clear()
