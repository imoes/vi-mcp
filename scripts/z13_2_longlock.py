"""Z13-2 test, operational only: run a frozen Z13-2 script with a server-wide lock around long prompts.

  Z13_2_LONG_LOCK=/path/to/lockfile python3 scripts/z13_2_longlock.py scripts/z13_2_reader.py ARGS...

The model server allows at most one long prompt at a time across all its users (coordinator rule, 28.11.2026). A prompt is long
when its messages hold more than LONG_CHARS characters (the threshold the other user of the server applies to its prompt). For such
a call this launcher takes an exclusive, blocking flock on the shared lock file and releases it right after the response.
Shorter prompts and the guard's probes take no lock.

It changes no frozen file (PREREG_Z13_2.sha256): it replaces `z13_2_llm.chat` in the running process by a wrapper, then runs the
given script as __main__. The latency each row records is measured inside the original `chat`, so the wait for the lock is not
part of it; the wait is logged to stderr per locked call.
"""
import fcntl
import os
import runpy
import sys
import time
from pathlib import Path

LONG_CHARS = 48_000


def prompt_chars(messages) -> int:
    return sum(len(m.get("content") or "") for m in messages)


def wrap(chat, lock_path, log=lambda m: print(m, file=sys.stderr, flush=True)):
    def locked_chat(url, messages, grammar=None, timeout=300):
        n = prompt_chars(messages)
        if n <= LONG_CHARS:
            return chat(url, messages, grammar, timeout)
        with open(lock_path, "a") as f:
            t0 = time.time()
            fcntl.flock(f, fcntl.LOCK_EX)
            log(f"long prompt {n} chars: lock held after {time.time() - t0:.1f} s")
            try:
                return chat(url, messages, grammar, timeout)
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)
    return locked_chat


def main():
    lock = os.environ["Z13_2_LONG_LOCK"]
    script = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(script.parent))
    import z13_2_llm
    z13_2_llm.chat = wrap(z13_2_llm.chat, lock)
    sys.argv = [str(script)] + sys.argv[2:]
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
