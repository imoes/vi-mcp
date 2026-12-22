"""Z17 server health: a model whose logits are all NaN must stop the run, also where a grammar keeps its output well-formed.
A local mock server stands in for llama.cpp; no model is called."""
import http.server
import json
import os
import subprocess
import sys
import threading
import time

import pytest

pytest.importorskip("clingo")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import z17_roundtrip as R  # noqa: E402
import z17_stage0 as Z  # noqa: E402

TIMINGS = {"predicted_n": 10, "draft_n": 8, "draft_n_accepted": 5}
LEX = os.path.join(ROOT, "research", "z17", "lex_dev.json")


class Mock:
    """mode: ok | nan | wrong | nologprobs. break_after = scored (grammar) requests after which an ok server turns nan."""

    def __init__(self, mode="ok", break_after=None, arm_text=None):
        self.mode, self.break_after, self.arm_text, self.scored, self.probes = mode, break_after, arm_text, 0, 0
        self.marker, self.restart_after = "m1", None
        mock = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                d = ([{"is_processing": False, "speculative": True, "params": {"speculative.types": "none,draft-mtp"}}] if self.path == "/slots"
                     else {"model_path": "mock", "media_marker": mock.marker,
                           "default_generation_settings": {"params": {"speculative.types": "none"}}})
                self.reply(json.dumps(d).encode(), "application/json")

            def reply(self, data, ctype):
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert "max_tokens" not in b and "n_predict" not in b
                if b.get("grammar"):
                    mock.scored += 1
                    if mock.scored == mock.restart_after:
                        mock.marker = "m2"
                    if mock.break_after is not None and mock.scored > mock.break_after:
                        mock.mode = "nan"
                    text = "ja" if '"ja"' in b["grammar"] else "yes" if '"yes"' in b["grammar"] else "holds(x(a)).\n"
                    toks = [(text, -0.1)]
                elif not b.get("logprobs"):
                    toks = [(mock.arm_text or "A text.", -0.1)]
                else:
                    mock.probes += 1
                    assert b["cache_prompt"] is False
                    toks = {"ok": [("OK", -0.1), (".", -0.2)], "nan": [("3", None)], "wrong": [("No", -0.1)],
                            "nologprobs": [("OK", -0.1)]}[mock.mode]
                if not b.get("stream"):
                    m = {"choices": [{"message": {"content": toks[0][0]}, "finish_reason": "stop"}], "timings": TIMINGS}
                    return self.reply(json.dumps(m).encode(), "application/json")
                out = ""
                for t, lp in toks:
                    ch = {"delta": {"content": t}}
                    if b.get("logprobs") and mock.mode != "nologprobs":
                        ch["logprobs"] = {"content": [{"token": t, "logprob": lp}]}
                    out += "data: " + json.dumps({"choices": [ch]}) + "\n\n"
                out += "data: " + json.dumps({"choices": [], "timings": TIMINGS}) + "\n\n"
                self.reply((out + "data: [DONE]\n\n").encode(), "text/event-stream")

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_port}"


@pytest.mark.parametrize("mode,want", [("ok", "ok"), ("nan", "null_logprob"), ("wrong", "wrong_answer"), ("nologprobs", "no_logprobs")])
def test_probe_names_the_state(mode, want):
    assert R.health(Mock(mode).url) == want


def test_no_answer_is_not_healthy_and_the_window_holds():
    m = Mock()
    m.srv.shutdown()
    m.srv.server_close()
    assert R.health(m.url).startswith("probe_error")
    with pytest.raises(R.StopWindow):
        R.health(m.url, stop_at=time.time() - 1)


@pytest.fixture
def items(tmp_path):
    lex = json.load(open(LEX, encoding="utf-8"))
    its = Z.generate(lex, "z17/test-health", 3, Z.NAMES["dev"])
    p = tmp_path / "items.jsonl"
    p.write_text("".join(json.dumps(i) + "\n" for i in its), encoding="utf-8")
    return p


def drive(items, out, bt, aux, parts="g,jg"):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "z17_run.py"), "--lex", LEX, "--items", str(items), "--out", str(out),
                        "--parts", parts, "--bt", bt.url, "--aux", aux.url, "--server-note", "n-max 2"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    read = lambda n: [json.loads(l) for l in (out / n).read_text().splitlines()] if (out / n).exists() else []
    return read("results.jsonl"), read("quarantine.jsonl"), json.loads((out / "meta_end.json").read_text())


def keys(rows):
    return [(r["part"], r["id"], r["lang"]) for r in rows]


def test_a_healthy_run_keeps_every_row(items, tmp_path):
    bt, aux = Mock(), Mock()
    res, quar, meta = drive(items, tmp_path / "o", bt, aux)
    assert len(res) == 12 and not quar and meta["stopped"] is None and meta["probes"] == {"ok": 8}


def test_a_broken_server_before_the_run_gets_no_scored_request(items, tmp_path):
    bt, aux = Mock(), Mock("nan")
    res, quar, meta = drive(items, tmp_path / "o", bt, aux)
    assert not res and not quar and bt.scored == aux.scored == 0 and meta["stopped"] == "unhealthy aux: null_logprob"


def test_a_server_that_breaks_under_a_grammar_is_caught_and_the_item_is_run_again(items, tmp_path):
    res, quar, meta = drive(items, tmp_path / "o", Mock(break_after=2), Mock())  # breaks in item 2; its replies stay well-formed
    first, second, third = [json.loads(l)["id"] for l in items.read_text().splitlines()]
    assert {r["id"] for r in res} == {first} and {r["id"] for r in quar} == {second}
    assert meta["stopped"] == "unhealthy bt: null_logprob" and meta["quarantined"] == 4 and not any(r.get("corrupt") for r in quar)
    res2, quar2, meta2 = drive(items, tmp_path / "o", Mock(), Mock())
    full, _, _ = drive(items, tmp_path / "full", Mock(), Mock())
    assert keys(res2) == keys(full) and quar2 == quar and meta2["stopped"] is None


def test_a_repeated_character_reply_stops_the_run(items, tmp_path):
    res, quar, meta = drive(items, tmp_path / "o", Mock(), Mock(arm_text="3" * 40), parts="s0")
    assert not res and len(quar) == 1 and meta["stopped"].startswith("corrupt reply in s0")


def lines(out, name):
    return [json.loads(l) for l in (out / name).read_text().splitlines()]


def test_the_server_setting_is_recorded(items, tmp_path):
    res, _, meta = drive(items, tmp_path / "o", Mock(), Mock(), parts="g,s0,jg")
    assert meta["server_note"] == "n-max 2" and meta["props_aux"]["slots_speculative"] == ["none,draft-mtp"]
    for r in res:
        assert r.get("bt_draft", [10, 8, 5]) == [10, 8, 5] and all(d == [10, 8, 5] for d in r.get("judge_draft", []))
    assert all(r["arm_draft"] == [10, 8, 5] for r in res if r["part"] == "s0")
    drive(items, tmp_path / "o", Mock(), Mock(), parts="g,s0,jg")  # a resume: nothing left to do, but its servers are on record
    assert [(x["event"], x["rows"]) for x in lines(tmp_path / "o", "servers.jsonl")] == [("start", 0), ("end", 18), ("start", 18), ("end", 18)]


def test_a_real_run_needs_the_note(items, tmp_path):
    bt = Mock()
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "z17_run.py"), "--lex", LEX, "--items", str(items), "--out",
                        str(tmp_path / "o"), "--bt", bt.url, "--aux", Mock().url], capture_output=True, text=True, timeout=120)
    assert r.returncode != 0 and "--server-note" in r.stderr and bt.scored == bt.probes == 0


def test_a_server_recreated_in_an_item_stops_the_run(items, tmp_path):
    bt = Mock()
    bt.restart_after = 3  # in item 2; the new server is healthy
    res, quar, meta = drive(items, tmp_path / "o", bt, Mock())
    first, second, _ = [json.loads(l)["id"] for l in items.read_text().splitlines()]
    assert {r["id"] for r in res} == {first} and {r["id"] for r in quar} == {second} and meta["stopped"] == "unhealthy bt: server_changed"
