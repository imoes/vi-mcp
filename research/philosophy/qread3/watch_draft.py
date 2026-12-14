"""qread3 fault watch, outside the frozen runner (PREREG_qread3 § Run, option B).
usage: watch_draft.py BASE_URL RUNNER_PID LOG
Every EVERY_S seconds, while RUNNER_PID lives: one short prose request with log probabilities, streamed; read timings.draft_n and
draft_n_accepted. Rule (coordinator, 09.12.2026): a probe with at least 100 drafted and under 10 % accepted triggers one more probe at once;
only if that one has null log probabilities or shows the draft sign again -> SIGTERM to the runner (its open attempt is then void) and exit 9.
Every probe is logged: time, draft_n, accepted, null log probabilities yes/no.
No token cap; thinking off; no prompt cache."""
import json
import os
import signal
import sys
import time
import urllib.request

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent / 'qread2'))
import run_qread2 as R  # noqa: E402

BASE = ''  # from the command line
EVERY_S, MIN_DRAFT, MIN_RATE = 600, 100, 0.10
Q = 'Explain in three sentences why the sky is blue.'


def probe():
    body = {"model": R.MODEL, "messages": [{"role": "user", "content": Q}], "temperature": 0, "seed": 0, "stream": True,
            "cache_prompt": False, "logprobs": True, "top_logprobs": 1, "chat_template_kwargs": {"enable_thinking": False}}
    n = null = 0
    tm, fin = {}, None
    req = urllib.request.Request(BASE + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with R.OPEN(req, timeout=120) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith('data:') or line == 'data: [DONE]':
                continue
            ev = json.loads(line[5:])
            tm = ev.get('timings') or tm
            c = (ev.get('choices') or [{}])[0]
            fin = c.get('finish_reason') or fin
            for x in (c.get('logprobs') or {}).get('content') or []:
                n += 1
                null += x.get('logprob') is None
    return {"tokens": n, "null": null, "finish": fin, "draft": tm.get('draft_n'), "accepted": tm.get('draft_n_accepted')}


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def logged(log, kind):
    try:
        p = probe()
    except Exception as e:  # noqa: BLE001 - logged, never silent; the runner's own rules decide about the server
        p = {"error": type(e).__name__}
    p |= {"utc": R.now(), "kind": kind, "null_logprobs": bool(p.get("null"))}
    log.write(json.dumps(p) + "\n")
    return p


def draft_sign(p):
    d = p.get("draft")
    return d is not None and d >= MIN_DRAFT and (p.get("accepted") or 0) < MIN_RATE * d


def main():
    global BASE
    BASE, pid, log = sys.argv[1].rstrip('/'), int(sys.argv[2]), open(sys.argv[3], 'a', buffering=1)
    while alive(pid):
        p = logged(log, "routine")
        if draft_sign(p):  # coordinator 09.12.2026: one probe alone only triggers a second one at once
            q = logged(log, "confirm")
            if q["null_logprobs"] or draft_sign(q):
                why = "null logprobs" if q["null_logprobs"] else f"draft sign again: drafted {q['draft']}, accepted {q.get('accepted')}"
                log.write(json.dumps({"utc": R.now(), "stop": why, "sigterm": pid}) + "\n")
                os.kill(pid, signal.SIGTERM)
                sys.exit(9)
        for _ in range(EVERY_S // 5):
            if not alive(pid):
                break
            time.sleep(5)
    log.write(json.dumps({"utc": R.now(), "end": "runner gone"}) + "\n")


if __name__ == '__main__':
    main()
