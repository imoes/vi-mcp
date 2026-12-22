"""Test of spill_guard.run_guarded with fake jobs (python one-liners that print step lines) and fake counter readers; runs on any
OS, no GPU. usage: python test_spill_guard.py OUTDIR   (exit 0 = pass)"""
import sys
import time
from pathlib import Path

import spill_guard as G

JOB = """import sys, time
plan = {plan!r}
step = 0
for entry in plan:
    n, d, inc = (list(entry) + [100])[:3]
    for _ in range(n):
        step += inc
        print(f"D_s0 step {{step}} loss 0.1 s/step 0.1", flush=True)
    time.sleep(d)
"""


def job(plan):
    return [sys.executable, "-c", JOB.format(plan=plan)]


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    ok = True

    def check(name, cmd, expect_rc, expect_spill, **kw):
        nonlocal ok
        log = out / f"{name}.log"
        log.write_text("")
        notes = []
        t0 = time.monotonic()
        rc = G.run_guarded(cmd, log, poll=0.2, note=notes.append, **kw)
        spilled = "SPILL" in log.read_text()
        good = rc == expect_rc and spilled == expect_spill
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}: rc {rc}, spill line {spilled}, {time.monotonic() - t0:.1f} s, notes {notes}")
    no_counter = {"has_counter": lambda: False}
    # steady steps of one line every 0.3 s, then exit 0
    check("steady", job([(1, 0.3)] * 12), 0, False, **no_counter)
    # steady, then three times slower per step: SPILL by step time
    check("slow", job([(1, 0.3)] * 8 + [(1, 1.5)] * 4), G.SPILL_RC, True, **no_counter)
    # the same line cadence, but ten times fewer steps per line (ten times slower per step): SPILL by step time
    check("slow per step", job([(1, 0.3)] * 8 + [(1, 0.3, 10)] * 4), G.SPILL_RC, True, **no_counter)
    # steady, then no step line for a long time (a stall): SPILL
    check("stall", job([(1, 0.3)] * 8 + [(0, 30)]), G.SPILL_RC, True, **no_counter)
    # several step lines per poll window must not look slow
    check("bursts", job([(5, 0.6)] * 8), 0, False, **no_counter)
    # an eval-like job without step lines: no step rule, runs to the end
    check("no steps", job([(0, 2.5)]), 0, False, **no_counter)
    # shared memory above the limit: SPILL; below: no spill
    t_start = time.monotonic()
    check("shared high", job([(1, 0.3)] * 20), G.SPILL_RC, True, has_counter=lambda: True,
          shared_bytes=lambda pid: (300 << 20) if time.monotonic() - t_start > 1.0 else (10 << 20))
    check("shared low", job([(1, 0.3)] * 10), 0, False, has_counter=lambda: True, shared_bytes=lambda pid: 50 << 20)
    # an unreadable counter (None) never stops a job
    check("shared unreadable", job([(1, 0.3)] * 10), 0, False, has_counter=lambda: True, shared_bytes=lambda pid: None)
    # a failing job keeps its exit code
    check("job error", [sys.executable, "-c", "import sys; sys.exit(3)"], 3, False, **no_counter)
    print("PASS" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
