"""0.84.1: the service stop no longer aborts the process (SIGABRT, core dump).

Seen on 9 stops of the production service from 10.11. to 17.12.2026: "Fatal Python error: _enter_buffered_busy: could not acquire
lock for <stderr> at interpreter shutdown, possibly due to daemon threads", usually right after "Training on demand: … failed: memory
not opened". The stop closed the database while the on-demand thread still ran, and a daemon thread writing to stderr while the
interpreter finalized aborted it. Now the stop waits for the loops (bounded), and stderr is closed to background threads before exit.
"""
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

from vi_mcp import bandit, log_output, main_loop, on_demand, server
from vi_mcp import memory as g

ROOT = Path(__file__).resolve().parent.parent


def test_closed_log_counts_background_lines_and_keeps_the_main_thread(capfd):
    log_output.open_for_threads()
    log_output.close_for_threads()
    try:
        th = threading.Thread(target=lambda: [log_output.log("from the thread") for _ in range(3)], name="t-late")
        th.start()
        th.join()
        log_output.log("from the main thread")
        err = capfd.readouterr().err
        assert "from the thread" not in err and "from the main thread" in err
        assert log_output.held_back == {"lines": 3, "threads": {"t-late"}}  # held back, never silently: counted with the thread
    finally:
        log_output.open_for_threads()
    assert log_output.held_back == {"lines": 0, "threads": set()}
    th = threading.Thread(target=lambda: log_output.log("open again"))
    th.start()
    th.join()
    assert "open again" in capfd.readouterr().err


def test_exit_with_writing_daemon_threads_does_not_abort():
    """The production failure in small: daemon threads write to stderr while the interpreter exits. Measured 22.12.2026 with the same
    child, 100 runs each: without close_for_threads exit code 134 and the same Fatal Python error in 29 of 100 runs on Python 3.12.3
    and 93 of 100 on 3.14.4; with it, 0 of 100 on both. Ten runs here: a regression shows with high probability, not with certainty."""
    child = textwrap.dedent("""
        import sys, threading, time
        sys.path.insert(0, sys.argv[1])
        from vi_mcp import log_output
        def spam():
            while True:
                log_output.log("x" * 200)
        for i in range(4):
            threading.Thread(target=spam, name=f"spam-{i}", daemon=True).start()
        time.sleep(0.05)
        log_output.close_for_threads()
        log_output.log(f"main: held back so far {log_output.held_back['lines'] >= 0}")
    """)
    for _ in range(10):
        r = subprocess.run([sys.executable, "-I", "-c", child, str(ROOT)], capture_output=True, timeout=60)
        assert r.returncode == 0, r.stderr[-400:]
        assert b"Fatal Python error" not in r.stderr
        assert b"main: held back so far True" in r.stderr


def test_a_run_skips_the_steps_not_begun_when_the_service_stops(gd):
    stop = threading.Event()
    stop.set()
    r = on_demand.run("Test", stop=stop)
    assert r["schritte"] and all(s == {"zustand": "uebersprungen", "grund": "the service is stopping", "ms": 0}
                                 for s in r["schritte"].values())


def test_finish_waits_for_the_running_training_before_closing_the_database(gd, monkeypatch, capfd):
    monkeypatch.setattr(on_demand, "INTERVAL_S", 0)
    began, seen = threading.Event(), []

    def slow_recompute():
        began.set()
        time.sleep(0.5)
        seen.append(g.db().execute("select count(*) from object").fetchone()[0])  # the database must still be open here
        return {"zustand": "ok"}
    monkeypatch.setattr(bandit, "recompute", slow_recompute)
    th = on_demand.launch()
    try:
        on_demand.nudge("Test")
        assert began.wait(10)
        server.finish([])
        assert not th.is_alive() and len(seen) == 1
        err = capfd.readouterr().err
        assert "stopped; 0 open conversation(s) saved as unterbrochen" in err
        assert "not ended" not in err and "memory not opened" not in err
        assert on_demand.progress["schritte"]["nutzung"]["zustand"] == "uebersprungen"  # the step after the running one: skipped, named
    finally:
        on_demand.stop_background()
        th.join(timeout=10)
        log_output.open_for_threads()


def test_finish_names_a_thread_that_did_not_end_and_holds_back_its_lines(gd, monkeypatch, capfd):
    monkeypatch.setattr(on_demand, "INTERVAL_S", 0)
    monkeypatch.setattr(server, "JOIN_S", 0.2)
    began, free = threading.Event(), threading.Event()

    def stuck():
        began.set()
        free.wait(10)
        raise RuntimeError("memory not opened (open_db() missing)")  # what the thread met after the database was closed
    monkeypatch.setattr(bandit, "recompute", stuck)
    th = on_demand.launch()
    try:
        on_demand.nudge("Test")
        assert began.wait(10)
        server.finish([])
        err = capfd.readouterr().err
        assert "not ended after 0.2 s: on-demand training" in err
        assert "background threads still running: " in err and "vi-bedarf" in err and "held back from now on" in err
        free.set()
        th.join(timeout=10)
        assert not th.is_alive()
        assert "memory not opened" not in capfd.readouterr().err
        assert log_output.held_back["lines"] >= 1 and "vi-bedarf" in log_output.held_back["threads"]
    finally:
        free.set()
        on_demand.stop_background()
        th.join(timeout=10)
        log_output.open_for_threads()


def test_join_without_a_thread_is_true():
    monkey = main_loop._thread[0]
    try:
        main_loop._thread[0] = None
        assert main_loop.join(time.monotonic()) is True
    finally:
        main_loop._thread[0] = monkey
