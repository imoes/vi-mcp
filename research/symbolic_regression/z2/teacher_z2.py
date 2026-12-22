"""PREREG_Z2_HY arm T: the teacher (T1's model on the same production endpoint) writes up to K programs per (task, seed).

Per (task, seed s): the prompt is T1's arm-N prompt (t1/teacher.prompt, imported unchanged) on gp2.Task(task, s), i.e. on the same
training worlds every engine gets for that seed; thinking off ("plain", T1's mode). Samples j = 0..K-1 are drawn one after the other
with sampling seed 100000*s + 1000*j + 7 (temperature 0.7, top_k 40 as T1; no max_tokens, house rule) and checked with
t1/teacher.check (gp2's "solved": training, verify domain, stress worlds). The first verified sample ends the (task, seed); its
1-based index is arm T's evaluation count. A failed request is recorded and counts as an unverified sample.
Operating rules (coordinator, 2026-12-01):
  - night windows only: a request starts only between 23:00Z and 05:30Z (--window), never outside; started before the window,
    the process waits for it; once it has sent a request and the window closes, it exits (each night is started separately);
  - at start the model list (GET <base>/v1/models) is logged as the night's model identity;
  - exactly 1 request in flight;
  - before every request GET <base>/slots must show no slot processing; otherwise wait 30 s and ask again (an error of /slots
    counts as "not free": fail-closed);
  - plumbing gate: after the first 10 requests of the run, at least 9 must have returned a response with a parseable program;
    otherwise the run stops (exit 3) and is reported. It is checked once and never relaxed.
Every response row is appended to OUT.jsonl at once; a rerun skips (task, seed, sample) rows already there and (task, seed) pairs
already verified.
usage: teacher_z2.py TASKS_PY OUT.jsonl --url CHAT_URL [--k 8] [--seeds 0-9] [--window 23:00-05:30]   (URL from the local notes)
"""
import argparse
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SR, "t1"))
import teacher as T1  # noqa: E402  (T1's prompt, extract, call and check, unchanged)

gp, B = T1.gp, T1.B


def in_window(spec, now=None):
    a, b = spec.split("-")
    t = time.gmtime(now if now is not None else time.time())
    m = t.tm_hour * 60 + t.tm_min
    lo = int(a[:2]) * 60 + int(a[3:]); hi = int(b[:2]) * 60 + int(b[3:])
    return (lo <= m or m < hi) if lo > hi else (lo <= m < hi)


def slots_free(chat_url):
    base = chat_url.split("/v1/")[0]
    try:
        with urllib.request.urlopen(base + "/slots", timeout=30) as r:
            slots = json.load(r)
        busy = [s.get("id") for s in slots if s.get("is_processing")]
        return (not busy), ("busy " + ",".join(map(str, busy)) if busy else "free")
    except Exception as e:  # noqa: BLE001 — fail-closed: an unreadable /slots is "not free"
        return False, "unreadable " + repr(e)[:120]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("out"); ap.add_argument("--url", required=True)
    ap.add_argument("--k", type=int, default=8); ap.add_argument("--seeds", default="0-9"); ap.add_argument("--window", default="23:00-05:30")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    gp.T = B.load_tasks(a.tasks_py); gp.E.TIMEOUT = 10.0
    names = sorted(gp.T.TASKS)
    done, solved = set(), set()
    if os.path.exists(a.out):
        for line in open(a.out):
            r = json.loads(line); done.add((r["task"], r["seed"], r["sample"]))
            if r.get("verified"):
                solved.add((r["task"], r["seed"]))
    log = lambda d: print(json.dumps(dict(d, time_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))), flush=True)  # noqa: E731
    first10, sent = [], False
    try:
        with urllib.request.urlopen(a.url.split("/v1/")[0] + "/v1/models", timeout=30) as r:
            log({"event": "models", "models": [m.get("id") for m in json.load(r).get("data", [])]})
    except Exception as e:  # noqa: BLE001 — logged; the identity limit of T1 applies
        log({"event": "models_unreadable", "error": repr(e)[:200]})
    with open(a.out, "a") as f:
        for s in range(lo, hi + 1):
            for n in names:
                if (n, s) in solved:
                    continue
                task = gp.Task(n, s); text = T1.prompt(task, gp.T.TASKS[n], "N")
                for j in range(a.k):
                    if (n, s, j) in done:
                        continue
                    while not in_window(a.window):
                        if sent:
                            log({"event": "window_end"}); return
                        log({"event": "outside_window"}); time.sleep(300)
                    while True:
                        ok, why = slots_free(a.url)
                        if ok:
                            break
                        log({"event": "slots_not_free", "why": why}); time.sleep(30)
                    row = {"task": n, "seed": s, "sample": j, "kind": gp.T.KINDS.get(n), "prompt_chars": len(text),
                           "sampling_seed": 100000 * s + 1000 * j + 7, "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
                    sent = True
                    try:
                        row.update(T1.call(a.url, text, False, row["sampling_seed"]))
                        row["program"] = T1.extract(row["content"])
                        row.update(T1.check(task, row["program"]))
                    except Exception as e:  # noqa: BLE001 — recorded, counts as an unverified sample
                        row.update({"error": repr(e)[:300], "verified": False, "stage": "request_failed"})
                    f.write(json.dumps(row) + "\n"); f.flush()
                    log({k: row.get(k) for k in ("task", "seed", "sample", "stage", "latency_s")})
                    if len(first10) < 10:
                        first10.append(row.get("stage") not in ("request_failed", "no_rules", "does_not_translate_or_solve"))
                        if len(first10) == 10 and sum(first10) < 9:
                            log({"event": "plumbing_gate_failed", "ok_of_10": sum(first10)}); sys.exit(3)
                    if row.get("verified"):
                        break


if __name__ == "__main__":
    main()
