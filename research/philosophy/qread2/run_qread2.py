"""qread2 (PREREG_qread2): asks the running Qwen4 server, one request at a time. Changes no server setting and restarts nothing.
NOT TO BE RUN before the prereg is frozen, the coordinator has checked it and given the window.

usage: run_qread2.py BASE_URL CALLS.jsonl CALLS_SHA256 OUT_DIR UNTIL_UTC pilot|main        (UNTIL_UTC e.g. 2026-12-09T06:00:00Z)

Request: the row's messages and grammar, temperature 0, seed 0, thinking off, no prompt cache, log probabilities. No token cap.
Before each call it waits, at most WAIT_S, while a slot of the server is busy (counted).
A block attempt is VOID at once if: the server is not the pinned one (checked at the start and end of the block); a health probe fails
(start, every PROBE_EVERY calls, end); a call fails or takes longer than TIMEOUT_S; a reply lacks finite log probabilities, does not end
by itself, or does not match its grammar; UNTIL_UTC is reached.
Files: OUT/<block>.<attempt>.jsonl. The last row of a complete attempt is {"kind": "end", "ok": true}; any other file is a void attempt,
also after a crash. At most ATTEMPTS attempts per block, PAUSE_S apart. Nothing is resumed inside a block, and nothing is scored here.
Exit: 0 all blocks complete; 2 refused before any call; 4 a block has no attempt left; 5 the window is over."""
import datetime as dt
import hashlib
import json
import math
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL, BUILD, SLOTS = "qwen4-35b-a3b", "b12977-1579b0254", 4
TIMEOUT_S, WAIT_S, PAUSE_S, PROBE_EVERY, ATTEMPTS = 300, 900, 600, 25, 3
OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
PROBE = [{"role": "user", "content": "Say only: OK"}]


class Void(Exception):
    pass


class Over(Void):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    with OPEN(url, timeout=30) as r:
        return json.load(r)


def pin(base):
    try:
        p = get(base + "/props")
        got = {"model": [m.get("id") for m in get(base + "/v1/models")["data"]], "build": p.get("build_info"), "slots": p.get("total_slots")}
    except Exception as e:  # noqa: BLE001 - named, never silent
        raise Void(f"server not readable: {type(e).__name__}") from e
    if got != {"model": [MODEL], "build": BUILD, "slots": SLOTS}:
        raise Void(f"not the pinned server: {got}")
    return got


def wait(base):
    """seconds waited for a free server (0 if it was free or does not say)"""
    t = time.monotonic()
    while time.monotonic() - t < WAIT_S:
        try:
            if not any(s.get("is_processing") for s in get(base + "/slots")):
                break
        except Exception:  # noqa: BLE001 - /slots not readable: no waiting
            break
        time.sleep(2)
    return round(time.monotonic() - t, 1)


def post(base, messages, grammar=None):
    body = {"model": MODEL, "messages": messages, "temperature": 0, "seed": 0, "stream": False, "cache_prompt": False, "logprobs": True,
            "top_logprobs": 1, "chat_template_kwargs": {"enable_thinking": False}} | ({"grammar": grammar} if grammar else {})
    t = time.monotonic()
    try:
        with OPEN(urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}),
                  timeout=TIMEOUT_S) as r:
            d = json.load(r)
        c = d["choices"][0]
        lp = (c.get("logprobs") or {}).get("content")
        text, finish = (c["message"].get("content") or "").strip(), c.get("finish_reason")
    except Exception as e:  # noqa: BLE001 - HTTP error, timeout, broken reply: the attempt is void
        raise Void(f"failed call: {type(e).__name__} {getattr(e, 'code', '')}".strip()) from e
    if not lp or not all(isinstance(x.get("logprob"), (int, float)) and math.isfinite(x["logprob"]) for x in lp):
        raise Void("unhealthy reply: log probabilities missing or not numbers")
    if finish != "stop":
        raise Void(f"reply did not end by itself: {finish}")
    return {"tuned": text, "finish": finish, "usage": d.get("usage"), "wall_s": round(time.monotonic() - t, 2)}


def probe(base):
    if post(base, PROBE)["tuned"].rstrip(".!").upper() != "OK":
        raise Void("health probe answered wrongly")


def attempt(base, rows, path, until, patterns):
    with path.open("x", newline="\n") as f:
        def put(d):
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
        try:
            put({"kind": "start", "utc": now(), "pin": pin(base)})
            for k, r in enumerate(rows):
                if now() >= until:
                    raise Over("the window is over")
                waited = wait(base)
                if k % PROBE_EVERY == 0:
                    probe(base)
                a = post(base, r["messages"], r["grammar"])
                if not re.fullmatch(patterns(r["sentences"]), a["tuned"]):
                    raise Void("reply does not match its grammar")
                put({"kind": "answer", "set": r["set"], "id": r["id"], "utc": now(), "waited_s": waited} | a)
            probe(base)
            put({"kind": "end", "ok": True, "utc": now(), "pin": pin(base)})
            return None
        except Void as e:
            put({"kind": "end", "ok": False, "utc": now(), "why": str(e)})
            return e


def complete(path):
    last = path.read_text().splitlines()[-1:]
    try:
        return bool(last) and json.loads(last[0]).get("ok") is True
    except ValueError:
        return False


def main():
    from make_qread2 import pattern
    base, calls, sha, out, until, mode = sys.argv[1].rstrip("/"), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5], sys.argv[6]
    data = calls.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", until) or mode not in ("pilot", "main"):
        print("refused: call file, end time or mode", file=sys.stderr)
        sys.exit(2)
    rows = [json.loads(x) for x in data.decode().splitlines()]
    out.mkdir(parents=True, exist_ok=True)
    for block in ("pilot",) if mode == "pilot" else ("E1", "E2", "P"):
        todo = [r for r in rows if r["block"] == block]
        for n in range(1, ATTEMPTS + 1):
            path = out / f"{block}.{n}.jsonl"
            if path.exists():
                if complete(path):
                    break
                continue
            why = attempt(base, todo, path, until, pattern)
            print(now(), block, "attempt", n, "complete" if why is None else f"VOID: {why}", flush=True)
            if why is None:
                break
            if isinstance(why, Over):
                sys.exit(5)
            if n < ATTEMPTS and mode == "main":
                time.sleep(PAUSE_S)
            elif mode == "pilot":
                sys.exit(4)
        else:
            sys.exit(4)
    print(now(), "done", flush=True)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
