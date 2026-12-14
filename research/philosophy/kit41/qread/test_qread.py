"""kit41 qread: tests without any model call (a mock server on 127.0.0.1 stands in for Qwen4).

usage: test_qread.py EVAL_V.jsonl EVAL_T.jsonl S44_V,S44_T S45_V,S45_T S46_V,S46_T      -> one line per check, "ALL OK" at the end"""
import hashlib
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_qread as R  # noqa: E402
import score_qread as Q  # noqa: E402


def check(name, got, want):
    if got != want:
        sys.exit(f"FAIL {name}: got {got}, want {want}")
    print("ok", name)


def classes():
    g = "line(s1,neg,fam_a,x)"
    for text, want in (("line(s1, neg, fam_a, x)", "right"), ("`line(s1, neg, fam_a, x)`", "right"),
                       ("line(s1, neg, fam_a, x); line(s1, neg, fam_a, x)", "copy"), ("line(s1, pos, fam_a, x)", "polarity"),
                       ("line(s2, neg, fam_a, x)", "argument"), ("line(s1, neg, fam_a, y)", "argument"),
                       ("line(s1, pos, fam_b, x)", "polarity+argument"), ("author(s1, x)", "predicate"), ("unknown", "missing"),
                       ("", "missing"), (None, "missing"), ("line(s1, neg, fam_a, x); author(s1, x)", "invented"),
                       ("author(s1, x); closed(s1)", "other"), ("line(s1, against, fam_a, x)", "format"), ("line(s1, neg, fam_a)", "format"),
                       ("evidence(s1, x)", "format"), ("x argues against s1", "format"),
                       ("line(s1, neg, fam_a, x); foo(s1)", "format")):
        check(f"class {text!r}", Q.classify(g, text)[0], want)


def gold(x):
    lines = [f"[{i}] {z['facts'][0]}" for i, z in enumerate(x["meta"]["sentences"], 1)]
    return "Facts:\n" + "\n".join(lines) + "\n\nStatements: s1\n"


def score(tmp, argv, plain, examples):
    p = Path(tmp) / "q.jsonl"
    p.write_text("".join(json.dumps({"arm": a, "id": i, "tuned": t, "finish": f}) + "\n"
                         for a, d in (("plain", plain), ("examples", examples)) for i, (t, f) in d.items()))
    cmd = [sys.executable, "-B", str(HERE / "score_qread.py"), argv[0], argv[1], str(p), "s44=" + argv[2], "s45=" + argv[3], "s46=" + argv[4]]
    outs = [subprocess.run(cmd, capture_output=True, text=True) for _ in range(2)]
    if outs[0].returncode or outs[0].stdout != outs[1].stdout:
        sys.exit("FAIL scorer: " + outs[0].stderr)
    return json.loads(outs[0].stdout)


def smoke(argv):
    V, T = Q.S.load(argv[0]), Q.S.load(argv[1])
    g = {x["id"]: (gold(x), "stop") for x in V + T}
    s44 = {r["id"]: (r["tuned"], "stop") for p in argv[2].split(",") for r in Q.S.load(p)}
    prose = {i: ("I hold s1 to be true.", "stop") for i in g}
    late = {i: ("", "timeout") for i in g}
    dup = {i: (t.replace("[1] ", "[1] " + t.split("[1] ")[1].split("\n")[0] + "; "), f) for i, (t, f) in g.items()}
    half = {i: prose[i] if k % 3 == 0 else g[i] for k, i in enumerate(g)}
    nolast = {}
    for x in V + T:  # every item misses its last sentence, whatever its wording
        n = len(x["meta"]["sentences"])
        nolast[x["id"]] = (g[x["id"]][0].replace(f"[{n}] " + x["meta"]["sentences"][-1]["facts"][0], f"[{n}] unknown"), "stop")
    for name, plain, ex, want, mislead in (("gold", g, g, "readable", False), ("gold with copies", g, dup, "readable", False),
                                           ("s44 in both arms", s44, s44, "shared", False),
                                           ("plain gold, examples s44", g, s44, "shared", True),
                                           ("a third prose, the rest gold", g, half, "format", True),
                                           ("prose only", g, prose, "format", True), ("timeouts", g, late, "no_reading", True)):
        with tempfile.TemporaryDirectory() as tmp:
            d = score(tmp, argv, plain, ex)
            check(f"smoke {name}", (d["decision"]["reading"], d["decision"]["examples_mislead"]), (want, mislead))
            if name == "gold with copies":
                check("copies: right 160, strict 0", [d["readers"]["qwen4_examples"][t][k] for t in "VT" for k in ("right", "strict_facts_exact")],
                      [160, 0, 160, 0])
            if name == "s44 in both arms":
                check("s44 as qwen4 equals s44", d["readers"]["qwen4_examples"], d["readers"]["s44"])
                check("s44 strict facts_exact (RESULTS_kit41_c8)", [d["readers"]["s44"][t]["strict_facts_exact"] for t in "VT"], [26, 31])
    with tempfile.TemporaryDirectory() as tmp:
        d = score(tmp, argv, g, nolast)
        check("smoke last sentence missing: own errors", d["decision"]["reading"], "own_errors")
        check("smoke last sentence missing: 0 right", [d["readers"]["qwen4_examples"][t]["right"] for t in "VT"], [0, 0])
        miss = sum(v.get("missing", 0) for v in d["readers"]["qwen4_examples"]["by_kind"].values())
        check("smoke last sentence missing: 320 missing", miss, 320)


class Mock(http.server.BaseHTTPRequestHandler):
    seen, build, slow = [], "b12977-x", set()

    def send(self, d):
        b = json.dumps(d).encode()
        try:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        self.send({"data": [{"id": R.MODEL}]} if self.path.endswith("models") else
                  {"build_info": Mock.build, "total_slots": 4, "default_generation_settings": {"n_ctx": 1}})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Mock.seen.append(d)
        if d["messages"][-1]["content"] in Mock.slow:
            time.sleep(1.5)
        self.send({"choices": [{"message": {"content": "Facts:\n[1] unknown"}, "finish_reason": "stop"}], "usage": {}})

    def log_message(self, *a):
        pass


def runner():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    rows = [{"arm": a, "set": s, "id": f"{s}{i}", "messages": [{"role": "user", "content": f"{a}{s}{i}"}]}
            for a in ("plain", "examples") for s in "VT" for i in range(7)]
    with tempfile.TemporaryDirectory() as tmp:
        p, out = Path(tmp) / "p.jsonl", Path(tmp) / "out"
        p.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        R.TIMEOUT_S, Mock.slow = 1, {"plainV3"}

        def run(s=sha):
            sys.argv = ["run_qread.py", base, str(p), s, str(out)]
            try:
                R.main()
            except SystemExit as e:
                return e.code
            return 0
        check("runner: wrong sha refused", run("0" * 64), "refused: the prompt file is not the pinned one")
        check("runner: no request before", len(Mock.seen), 0)
        Mock.build = "b99"
        check("runner: wrong build refused", run(), 3)
        check("runner: still no request", len(Mock.seen), 0)
        Mock.build = "b12977-x"
        check("runner: run", run(), 0)
        check("runner: 28 answers and 20 repeats", len(Mock.seen), 48)
        ans = [json.loads(x) for x in (out / "answers.jsonl").read_text().splitlines()]
        check("runner: finishes", dict(Counter(a["finish"] for a in ans)), {"stop": 27, "timeout": 1})
        check("runner: request fields", {k for d in Mock.seen for k in d},
              {"model", "messages", "temperature", "seed", "stream", "chat_template_kwargs"})
        check("runner: resume asks only the repeats", (run(), len(Mock.seen)), (0, 68))
        (out / "answers.jsonl").unlink()
        real, calls = R.server, []

        def drift(b):
            calls.append(1)
            s = real(b)
            return s if len(calls) == 1 else s | {"pin": s["pin"] | {"slots": 1}}
        R.server = drift
        check("runner: changed server is void", run(), 4)
    srv.shutdown()


if __name__ == "__main__":
    files = sys.argv[1:]
    classes()
    runner()
    smoke(files)
    print("ALL OK")
