"""The guard for background model calls (llm_guard): a fake endpoint that answers only 503 gets at most FAIL_MAX requests per step,
the loops stop with a named state, the pause doubles up to its cap, a success closes the breaker, everything is counted by class."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from vi_mcp import classify, llm_guard, reflection
from vi_mcp import memory as g


class _Fake:
    def __init__(self, status):
        self.status, self.requests = status, 0
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                fake.requests += 1
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if fake.status == 200:
                    body = json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(fake.status)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/model/v1/chat/completions"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


@pytest.fixture()
def fake(gd, monkeypatch):
    llm_guard.reset()
    f = _Fake(503)
    monkeypatch.setattr(reflection, "ask_fn", None)
    monkeypatch.setattr(classify, "_config", lambda: {"url": f.url})
    for i in range(8):
        g.new_object("insight", f"fact {i} about service {i}", ["topic:t"], {"source": "t", "content": f"content {i} " * 20}, instance="a")
    yield f
    f.close()
    llm_guard.reset()


def test_a_503_endpoint_gets_at_most_three_requests_per_step_and_the_loops_say_why(fake):
    out = classify.run_pairs(limit=8, who="test")
    assert fake.requests == llm_guard.FAIL_MAX and "model_unavailable" in out.get("stopped", "")
    assert llm_guard.is_open(fake.url)
    n = fake.requests
    again = classify.run_pairs(limit=8, who="test")  # the next run while the breaker is open: no request at all, a named state
    assert fake.requests == n and again["zustand"] == "pausiert" and "model_unavailable" in again["grund"]
    labels = classify.run(limit=8, who="test")
    assert fake.requests == n and labels["zustand"] == "pausiert"
    assert llm_guard.COUNTS[("pairs", "http_503")] == n  # counted by step and class
    assert llm_guard.RUNS and llm_guard.RUNS[-1]["breaker"] == "open"
    assert "breakers: /model/v1/chat/completions opened 1×, OPEN" in llm_guard.line()


def test_the_pause_doubles_up_to_the_cap_and_a_success_closes_the_breaker(fake, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(llm_guard.time, "monotonic", lambda: clock[0])
    boom = lambda: (_ for _ in ()).throw(OSError("connection refused"))  # noqa: E731
    pauses = []
    for _ in range(8):
        while not llm_guard.is_open("u"):
            with pytest.raises(OSError):
                llm_guard.call("u", "s", boom)
        b = llm_guard._breakers["u"]
        pauses.append(b["pause_s"])
        with pytest.raises(llm_guard.ModelUnavailable):  # open: refused without calling fn
            llm_guard.call("u", "s", lambda: pytest.fail("called while open"))
        clock[0] = b["open_until"] + 1  # the pause is over: the next call is a probe
    assert pauses == [600.0, 1200.0, 2400.0, 4800.0, 9600.0, 19200.0, 21600.0, 21600.0]  # doubled, then held at the cap
    assert llm_guard.call("u", "s", lambda: "fine") == "fine" and not llm_guard.is_open("u")
    assert llm_guard._breakers["u"]["consecutive"] == 0 and llm_guard._breakers["u"]["pause_s"] == 0.0
    assert llm_guard.COUNTS[("s", "connection")] >= 3 and llm_guard.COUNTS[("s", "skipped_open")] == 8


def test_error_classes_are_named_without_the_message():
    import urllib.error
    assert llm_guard.error_class(urllib.error.HTTPError("http://h/x?token=SECRET", 502, "bad", {}, None)) == "http_502"
    assert llm_guard.error_class(TimeoutError()) == "timeout"
    assert llm_guard.error_class(KeyError("choices")) == "bad_answer"
