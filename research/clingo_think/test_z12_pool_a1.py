"""CPU tests for PREREG_CT_Z12_L1_AMEND1 (z12_pool_a1.py); no teacher calls."""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import z12_pool as P
import z12_pool_a1 as A


def test_sampling_is_the_qwen4_card_non_thinking_set():
    assert A.GEN_SAMPLING_A1 == {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "presence_penalty": 1.5,
                                 "repeat_penalty": 1.0}


def test_frozen_module_is_untouched_by_import():
    assert P.GEN_SAMPLING == {"temperature": 0.7, "top_p": 0.8, "top_k": 20}
    assert P.placeholders_ok is A._frozen_placeholders_ok
    assert P.chat is A._frozen_chat


def test_script_filter():
    assert A.script_ok("An {R} link runs from the end of an {A} link back to its start.")
    assert A.script_ok("An {R} link doesn’t skip — it runs back from the end of an {A} link.")
    assert not A.script_ok("An {R} link runs back from the end of an {A} link 反向.")
    assert not A.placeholders_ok("inv", "An {R} link runs back from the end of an {A} link 反向.")
    assert A.placeholders_ok("inv", "An {R} link runs from the end of an {A} link back to its start.")


def test_relabel_names_script_drops_only(tmp_path):
    p = tmp_path / "pool.json"
    p.write_text(json.dumps({"slots": {"inv": {"dropped": {"x 反": "placeholders or syntax", "{R}(X,Y)": "placeholders or syntax",
                                                           "y": "held-out word: arrow"}}}}))
    assert A.relabel(p) == 1
    d = json.loads(p.read_text())
    assert d["slots"]["inv"]["dropped"] == {"x 反": A.SCRIPT_REASON, "{R}(X,Y)": "placeholders or syntax",
                                           "y": "held-out word: arrow"}
    assert d["amendment"] == "PREREG_CT_Z12_L1_AMEND1"


def test_main_sends_card_sampling_and_thinking_off(tmp_path, monkeypatch):
    """a local stub server stands in for the teacher: it records every request body and answers with fixed text"""
    pytest.importorskip("clingo")
    bodies = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            bodies.append(b)
            if b.get("temperature") == 0.0:
                text = "s50(X,Y) :- p1(Y,X)."
            else:
                text = ("1. An {R} link runs from the end of an {A} link back to its start.\n"
                        "2. An {R} link runs back from the end of an {A} link \u53cd\u5411.")
            out = json.dumps({"choices": [{"message": {"content": text}}], "usage": {}}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = tmp_path / "pool.json"
    monkeypatch.setattr(sys, "argv", ["z12_pool_a1.py", "--url", f"http://127.0.0.1:{srv.server_port}", "--model", "stub",
                                      "--out", str(out), "--slots", "inv", "--calls-per-slot", "1"])
    monkeypatch.setattr(P, "GEN_SAMPLING", P.GEN_SAMPLING)
    monkeypatch.setattr(P, "placeholders_ok", P.placeholders_ok)
    monkeypatch.setattr(P, "chat", P.chat)
    A.main()
    srv.shutdown()
    gen = [b for b in bodies if b.get("temperature") != 0.0]
    ver = [b for b in bodies if b.get("temperature") == 0.0]
    assert len(gen) == 1 and len(ver) == 1
    for k, v in A.GEN_SAMPLING_A1.items():
        assert gen[0][k] == v, k
    assert all(b["chat_template_kwargs"] == {"enable_thinking": False} for b in bodies)
    assert all("max_tokens" not in b and "n_predict" not in b for b in bodies)
    d = json.loads(out.read_text())
    rec = d["slots"]["inv"]
    assert [k["s"] for k in rec["kept"]] == ["An {R} link runs from the end of an {A} link back to its start."]
    assert list(rec["dropped"].values()) == [A.SCRIPT_REASON]
    assert d["gen_sampling"] == A.GEN_SAMPLING_A1


def test_retry_once_then_fail(monkeypatch):
    import urllib.error
    calls = []

    def flaky(*a, **k):
        calls.append(1)
        if len(calls) < 2:
            raise urllib.error.URLError("down")
        return "ok", {}, 0.0

    monkeypatch.setattr(A, "_frozen_chat", flaky)
    monkeypatch.setattr(A, "RETRY_WAIT", 0)
    assert A.chat("u", "m", "p", {}, 1)[0] == "ok" and len(calls) == 2

    def dead(*a, **k):
        calls.append(1)
        raise urllib.error.URLError("down")

    calls.clear()
    monkeypatch.setattr(A, "_frozen_chat", dead)
    with pytest.raises(urllib.error.URLError):
        A.chat("u", "m", "p", {}, 1)
    assert len(calls) == 2
