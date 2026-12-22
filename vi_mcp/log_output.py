"""Server log output — one line per event on stderr (systemd → journal).

0.84.1: the stop closes stderr to background threads before the interpreter shuts down. A daemon thread that still printed while
the interpreter finalized held the lock of stderr's buffer, and CPython aborted the process ("Fatal Python error:
_enter_buffered_busy: could not acquire lock for <stderr> at interpreter shutdown, possibly due to daemon threads", SIGABRT and a
core dump). Seen on 9 service stops from 10.11. to 17.12.2026; the line before it was usually "Training on demand: … failed: memory
not opened" — the on-demand thread kept running after the database was closed. `close_for_threads` takes the same lock as `log`, so
no background thread is inside a write once it returns; what they want to write after that is counted (`held_back`), not printed.
"""
import sys
import threading
from datetime import datetime, timezone

_write = threading.RLock()  # reentrant: a signal handler in the main thread may log while the main thread is inside a write
_closed = [False]
#: lines background threads wanted to write after the stop closed stderr to them — counted, never printed
held_back: dict = {"lines": 0, "threads": set()}


def log(msg: str) -> None:
    line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} vi-mcp: {msg}"
    with _write:
        if _closed[0] and threading.current_thread() is not threading.main_thread():
            held_back["lines"] += 1
            held_back["threads"].add(threading.current_thread().name)
            return
        print(line, file=sys.stderr, flush=True)


def close_for_threads() -> None:
    """From now on only the main thread writes. Returns when no other thread is inside a write."""
    with _write:
        _closed[0] = True


def open_for_threads() -> None:
    """At start (server.build): background threads write again; the count starts at zero."""
    with _write:
        _closed[0] = False
        held_back["lines"] = 0
        held_back["threads"] = set()
