"""Z13-2 model calls and the load guard (PREREG_Z13_2 §9; coordinator rules relayed 27.11.2026).

- One request in flight. Before every BATCH calls a production probe must answer in < PROBE_LIMIT s, else wait PAUSE s.
- Short prompts (goal translation) by day on working days (06:00-17:00 UTC) or inside an allowed window.
- Long prompts (readers) only inside an explicitly allowed window (--window), which the coordinator gives per run; never by day on
  working days.
- Temperature 0, thinking off, no token cap (a cut-off reply is handled by thinking off, never by a cap).
"""
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

PROBE = [{"role": "user", "content": "Reply with the single word: ok"}]
BATCH, PAUSE, PROBE_LIMIT = 25, 300, 60.0
DAY = (6, 17)


def chat(url, messages, grammar=None, timeout=300):
    body = {"model": "z13-2", "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}, "messages": messages}
    if grammar:
        body["grammar"] = grammar
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=timeout))
    u = r.get("usage") or {}
    return (r["choices"][0]["message"]["content"], round(time.time() - t, 2), r.get("system_fingerprint"),
            u.get("prompt_tokens"), r["choices"][0].get("finish_reason"))


def call(url, messages, grammar=None):
    last = None
    for attempt in range(3):
        try:
            return chat(url, messages, grammar)
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, json.JSONDecodeError) as e:
            last = f"{type(e).__name__}: {e}"[:200]
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(last)


def parse_window(w):
    """'YYYY-mm-ddTHH:MM/YYYY-mm-ddTHH:MM' (UTC) or None."""
    if not w:
        return None
    a, b = w.split("/")
    f = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)  # noqa: E731
    return f(a), f(b)


def allowed(kind, window, now=None) -> bool:
    now = now or datetime.now(timezone.utc)
    if window and window[0] <= now < window[1]:
        return True
    if kind == "short":
        return now.weekday() < 5 and DAY[0] <= now.hour < DAY[1]
    return False


def guard(url, kind, window, log):
    while True:
        if not allowed(kind, window):
            log(f"outside the allowed time for {kind} prompts (window {window}): stop, resume later")
            raise SystemExit(3)
        try:
            _r, s, _f, _p, _fin = chat(url, PROBE, timeout=PROBE_LIMIT)
            if s < PROBE_LIMIT:
                return s
            log(f"probe {s} s >= {PROBE_LIMIT} s: wait {PAUSE} s")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            log(f"probe failed ({type(e).__name__}): wait {PAUSE} s")
        time.sleep(PAUSE)
