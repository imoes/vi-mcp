"""qread3 stage 1 (PREREG_qread3): asks the running Qwen4 server, one request at a time. Changes no server setting and restarts nothing.
NOT TO BE RUN before the prereg is frozen, the user has said yes and the coordinator has given the window.

usage: run_qread3.py BASE_URL CALLS.jsonl CALLS_SHA256 OUT_DIR UNTIL_UTC pilot|main        (UNTIL_UTC e.g. 2026-12-10T06:30:00Z)

Request, server pin, health probe and files are run_qread2's (imported). What differs:
  - a block without a grammar (F) sends none, and its replies need no fixed form;
  - before a call it waits, at most WAIT_S, while fewer than FREE slots of the server are free (qread2: until all were free);
  - A VOID BLOCK STOPS THE RUN. It is not retried by itself: after the coordinator's go, start the same command again. It skips complete
    blocks and starts the void one from its first call, at most ATTEMPTS attempts in all;
  - a block that has had ATTEMPTS void attempts is skipped, except M and C, without which there is no reading: then it ends;
  - the start of the server's error text is kept with a void attempt.
Exit: 0 every block is complete or has no attempt left; 2 refused before any call; 3 a block became void; 4 M or C has no attempt left;
5 the window is over."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread2")]
import run_qread2 as R  # noqa: E402

BLOCKS, NEEDED = ("M", "C", "R", "P", "F"), ("M", "C")  # F last: without a grammar a runaway reply is most likely there
FREE, WAIT_S, ATTEMPTS, PROBE_EVERY = 2, 900, 3, 25


def wait(base):
    t = time.monotonic()
    while time.monotonic() - t < WAIT_S:
        try:
            if sum(not s.get("is_processing") for s in R.get(base + "/slots")) >= FREE:
                break
        except Exception:  # noqa: BLE001 - /slots not readable: no waiting
            break
        time.sleep(2)
    return round(time.monotonic() - t, 1)


def detail(e):
    """the start of the server's error text, if it sent one"""
    try:
        return e.__cause__.read().decode("utf-8", "replace")[:300]
    except Exception:  # noqa: BLE001 - no text
        return None


def attempt(base, rows, path, until, pattern):
    with path.open("x", newline="\n") as f:
        def put(d):
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
        try:
            put({"kind": "start", "utc": R.now(), "pin": R.pin(base)})
            for k, r in enumerate(rows):
                waited = wait(base)
                if R.now() >= until:
                    raise R.Over("the window is over")
                if k % PROBE_EVERY == 0:
                    R.probe(base)
                a = R.post(base, r["messages"], r["grammar"])
                if r["grammar"] and not re.fullmatch(pattern(r["sentences"]), a["tuned"]):
                    raise R.Void("reply does not match its grammar")
                put({"kind": "answer", "set": r["set"], "id": r["id"], "utc": R.now(), "waited_s": waited} | a)
            R.probe(base)
            put({"kind": "end", "ok": True, "utc": R.now(), "pin": R.pin(base)})
            return None
        except R.Void as e:
            put({"kind": "end", "ok": False, "utc": R.now(), "why": str(e), "server_said": detail(e)})
            return e


def main():
    from make_qread3 import pattern
    base, calls, sha, out, until, mode = sys.argv[1].rstrip("/"), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5], sys.argv[6]
    data = calls.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", until) or mode not in ("pilot", "main"):
        print("refused: call file, end time or mode", file=sys.stderr)
        sys.exit(2)
    rows = [json.loads(x) for x in data.decode().splitlines()]
    out.mkdir(parents=True, exist_ok=True)
    for block in ("pilot",) if mode == "pilot" else BLOCKS:
        tried = sorted(out.glob(f"{block}.*.jsonl"))
        if any(R.complete(p) for p in tried):
            continue
        if len(tried) >= ATTEMPTS:
            print(R.now(), block, "no attempt left", flush=True)
            if block in NEEDED:
                sys.exit(4)
            continue
        n = len(tried) + 1
        why = attempt(base, [r for r in rows if r["block"] == block], out / f"{block}.{n}.jsonl", until, pattern)
        print(R.now(), block, "attempt", n, "complete" if why is None else f"VOID: {why}", flush=True)
        if why is not None:
            sys.exit(5 if isinstance(why, R.Over) else 3)
    print(R.now(), "done", flush=True)


if __name__ == "__main__":
    main()
