"""qread2: tests without any model call (a mock server on 127.0.0.1 stands in for Qwen4).

usage: test_qread2.py PKG EVAL_V EVAL_T EVAL_KIT40 CALLS.jsonl S44_V,S44_T S45_V,S45_T S46_V,S46_T      -> one line per check, "ALL OK" at the end"""
import hashlib
import http.server
import itertools
import json
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_qread2 as M  # noqa: E402
import run_qread2 as R  # noqa: E402
import score_qread2 as Q  # noqa: E402

FAR = "2099-01-01T00:00:00Z"
N = 0


def check(name, got, want):
    global N
    N += 1
    if got != want:
        sys.exit(f"FAIL {name}: got {got}, want {want}")
    print("ok", name)


def answer(x, change=None):
    f = [z["facts"][0] for z in x["meta"]["sentences"]]
    if change:
        f[0] = change(f[0])
    return "Facts:\n" + "".join(f"[{i}] {a}\n" for i, a in enumerate(f, 1)) + "\nStatements: s1"


def flip(f):
    g = re.sub(r"\b(pos|neg)\b", lambda m: "neg" if m.group(1) == "pos" else "pos", f)
    return g if g != f else "unknown"


class Mock(http.server.BaseHTTPRequestHandler):
    """one planted fault at a time, on the FAULT_AT-th call that carries a grammar"""
    fault, at, n, seen, gold, build, busy = None, 0, 0, [], {}, R.BUILD, 0

    def log_message(self, *a):
        pass

    def send(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.endswith("models"):
            return self.send({"data": [{"id": R.MODEL}]})
        if self.path.endswith("slots"):
            Mock.busy -= 1
            return self.send([{"is_processing": Mock.busy > 0}])
        self.send({"build_info": Mock.build, "total_slots": R.SLOTS})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Mock.seen.append(d)
        lp, finish = [{"logprob": -0.1}, {"logprob": -0.2}], "stop"
        if "grammar" not in d:
            text = "NOT OK" if Mock.fault == "probe" else "OK."
        else:
            Mock.n += 1
            text = Mock.gold[d["messages"][-1]["content"]]
            hit = Mock.n == Mock.at
            if hit and Mock.fault in ("http 500", "http 400"):
                return self.send({}, int(Mock.fault[5:]))
            if hit and Mock.fault == "null logprob":
                lp[1]["logprob"] = None
            if hit and Mock.fault == "no logprobs":
                lp = None
            if hit and Mock.fault == "length":
                finish = "length"
            if hit and Mock.fault == "no grammar":
                text = "I think " + text
            if hit and Mock.fault == "slow":
                import time
                time.sleep(1.5)
            if hit and Mock.fault == "build":
                Mock.build = "b99999"
        self.send({"choices": [{"message": {"content": text}, "finish_reason": finish, "logprobs": {"content": lp} if lp else None}], "usage": {}})


def runner():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    R.TIMEOUT_S, R.PAUSE_S = 1, 0
    rows = []
    for b, k in (("pilot", 2), ("E1", 30), ("E2", 4), ("P", 4)):
        for i in range(k):
            t = f"{b}{i}\n[1] a\n[2] b"
            rows.append(M.row(b, "V", f"{b}{i}", [{"role": "user", "content": t}]))
            Mock.gold[t] = "Facts:\n[1] closed(s1)\n[2] line(s1, neg, fam_a, x)\n\nStatements: s1"
    check("two sentences counted", rows[0]["sentences"], 2)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "calls.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sha = hashlib.sha256(p.read_bytes()).hexdigest()

        def run(out, mode="main", until=FAR, s=sha):
            sys.argv = ["run_qread2.py", base, str(p), s, str(Path(tmp) / out), until, mode]
            try:
                R.main()
            except SystemExit as e:
                return e.code
            return 0

        def why(out, name):
            return json.loads((Path(tmp) / out / name).read_text().splitlines()[-1]).get("why")
        check("wrong sha refused", (run("a", s="0" * 64), len(Mock.seen)), (2, 0))
        check("end time without Z refused", (run("a", until="2099-01-01T00:00"), len(Mock.seen)), (2, 0))
        check("pilot", (run("a", "pilot"), sorted(x.name for x in (Path(tmp) / "a").iterdir())), (0, ["pilot.1.jsonl"]))
        Mock.seen.clear()
        check("main", (run("a"), sorted(x.name for x in (Path(tmp) / "a").iterdir())),
              (0, ["E1.1.jsonl", "E2.1.jsonl", "P.1.jsonl", "pilot.1.jsonl"]))
        check("38 items and 7 probes asked", (sum("grammar" in d for d in Mock.seen), sum("grammar" not in d for d in Mock.seen)), (38, 7))
        check("request fields, no token cap", {k for d in Mock.seen for k in d},
              {"model", "messages", "temperature", "seed", "stream", "cache_prompt", "logprobs", "top_logprobs", "chat_template_kwargs", "grammar"})
        check("thinking off", {json.dumps(d["chat_template_kwargs"]) for d in Mock.seen}, {'{"enable_thinking": false}'})
        Mock.seen.clear()
        check("a finished run asks nothing again", (run("a"), len(Mock.seen)), (0, 0))
        for fault, text in (("http 500", "failed call: HTTPError 500"), ("http 400", "failed call: HTTPError 400"), ("slow", "failed call: TimeoutError"),
                            ("null logprob", "unhealthy reply: log probabilities missing or not numbers"),
                            ("no logprobs", "unhealthy reply: log probabilities missing or not numbers"),
                            ("length", "reply did not end by itself: length"), ("no grammar", "reply does not match its grammar")):
            Mock.fault, Mock.at, Mock.n = fault, 7, 0
            check(f"planted {fault}: void, repeated", (run(fault), why(fault, "E1.1.jsonl"), R.complete(Path(tmp) / fault / "E1.2.jsonl")), (0, text, True))
        Mock.fault, Mock.at, Mock.n = "build", 30, 0
        check("server changes in the block: void, then refused", (run("build"), str(why("build", "E1.1.jsonl"))[:21], why("build", "E1.3.jsonl") is None),
              (4, "not the pinned server", False))
        Mock.build, Mock.fault = R.BUILD, "probe"
        check("probe fails three times: stop", (run("probe"), why("probe", "E1.3.jsonl")), (4, "health probe answered wrongly"))
        check("no fourth attempt", (run("probe"), (Path(tmp) / "probe" / "E1.4.jsonl").exists()), (4, False))
        Mock.fault = None
        check("window over", (run("late", until="2020-01-01T00:00:00Z"), why("late", "E1.1.jsonl")), (5, "the window is over"))
        (Path(tmp) / "crash").mkdir()
        (Path(tmp) / "crash" / "E1.1.jsonl").write_text('{"kind": "start"}\n{"kind": "ans')
        check("a crashed attempt is not resumed", (run("crash"), R.complete(Path(tmp) / "crash" / "E1.2.jsonl")), (0, True))
        Mock.busy = 2
        run("busy")
        first = json.loads((Path(tmp) / "busy" / "E1.1.jsonl").read_text().splitlines()[1])
        check("waits for a busy server", first["waited_s"] >= 2, True)
    srv.shutdown()


def decisions():
    seen = {}
    for e, l, p in itertools.product((0, 79, 80, 135, 136, 160), (135, 136), (0, 79, 80, 160)):
        for which in range(4):
            m = [e] * 4
            lo = list(m)
            lo[which] = max(0, e - 1)
            seen[e, l, p, which] = Q.decide({"E1": {"V": lo[0], "T": lo[1], "L": l}, "E2": {"V": lo[2], "T": lo[3]}, "P": {"V": p, "T": p}})
    check("one of four counts at 135 is not readable", {seen[136, 136, 160, w] for w in range(4)}, {"partly"})
    check("all at 159 or more is readable, whatever L", {seen[160, l, p, 0] for l in (135, 136) for p in (0, 160)}, {"readable"})
    check("control below the bar", {seen[0, 135, 0, 0], seen[135, 135, 160, 2]}, {"prompt fault"})
    check("everything below half", {seen[79, 136, 79, w] for w in range(4)}, {"Qwen4 fails too"})
    check("the plain prompt at half is enough for partly", seen[0, 136, 80, 0], "partly")
    check("one main count at half is enough for partly", seen[80, 136, 0, 0], "partly")
    check("only the four readings occur", set(seen.values()), {"readable", "prompt fault", "Qwen4 fails too", "partly"})


def scorer(argv):
    pkg, v, t, k40, calls, *small = argv
    V, T = Q.S.load(v), Q.S.load(t)
    L = [x for x in Q.S.load(k40) if x["meta"]["subset"] == "L"]
    items = {x["id"]: x for x in V + T + L}
    C = list(Q.S.load(calls))
    main = [r for r in C if r["block"] != "pilot"]
    check("every gold answer fits its grammar", all(re.fullmatch(M.pattern(r["sentences"]), answer(items[r["id"]])) for r in main), True)
    check("a line of prose does not fit", bool(re.fullmatch(M.pattern(1), "Facts:\n[1] x argues against s1\n\nStatements: s1")), False)
    check("two facts on a line do not fit", bool(re.fullmatch(M.pattern(1), "Facts:\n[1] closed(s1), closed(s2)\n\nStatements: s1")), False)
    check("a missing line does not fit", bool(re.fullmatch(M.pattern(2), "Facts:\n[1] closed(s1)\n\nStatements: s1")), False)
    check("no example sentence stands in V or T",
          {z["text"] for x in V + T for z in x["meta"]["sentences"]} &
          {s for m in main[0]["messages"][1:-1] for _, s in M.M.NUM.findall(m["content"])} if main[0]["block"] == "E1" else "?", set())

    def score(bad, alter=None, n=(1, 1, 1)):
        """bad: {(block, set): how many items get a flipped first sentence}"""
        with tempfile.TemporaryDirectory() as tmp:
            left = dict(bad)
            for k, b in enumerate(("E1", "E2", "P")):
                rows = [{"kind": "start"}]
                for r in (x for x in C if x["block"] == b):
                    key = b, r["set"]
                    wrong = left.get(key, 0) > 0
                    left[key] = left.get(key, 0) - wrong
                    rows.append({"kind": "answer", "id": r["id"], "finish": "stop", "tuned": answer(items[r["id"]], flip if wrong else None)})
                rows.append({"kind": "end", "ok": True})
                if alter:
                    alter(b, rows)
                for j in range(1, n[k]):
                    (Path(tmp) / f"{b}.{j}.jsonl").write_text('{"kind": "end", "ok": false, "why": "planted"}\n')
                (Path(tmp) / f"{b}.{n[k]}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
            cmd = [sys.executable, "-B", str(HERE / "score_qread2.py"), pkg, v, t, k40, calls, tmp] + \
                  [f"{a}={f}" for a, f in zip(("s44", "s45", "s46"), small)]
            o = [subprocess.run(cmd, capture_output=True, text=True) for _ in range(2)]
            if o[0].stdout != o[1].stdout:
                sys.exit("FAIL scorer: two runs differ")
            if o[0].returncode not in (0, 3, 4):
                sys.exit("FAIL scorer: " + o[0].stderr)
            return json.loads(o[0].stdout) if o[0].returncode == 0 else (o[0].returncode, o[0].stderr.strip())
    d = score({}, n=(2, 1, 3))
    check("gold everywhere", (d["decision"]["reading"], d["decision"]["counts"]),
          ("readable", {"E1": {"L": 160, "T": 160, "V": 160}, "E2": {"T": 160, "V": 160}, "P": {"T": 160, "V": 160}}))
    check("gold: every verdict right", {d["readers"][b][s]["right_verdicts"] for b in ("E1", "E2", "P") for s in "VT"}, {160})
    check("void attempts listed", d["void_attempts"], {"E1": ["planted"], "E2": [], "P": ["planted", "planted"]})
    check("the small readers' counts (RESULTS_kit41_c8)", {n: [d["readers"][n][s]["facts_exact"] for s in "VT"] for n in ("s44", "s45", "s46")},
          {"s44": [26, 31], "s45": [25, 28], "s46": [30, 29]})
    d = score({("E1", "V"): 24, ("E1", "T"): 24, ("E2", "V"): 24, ("E2", "T"): 24})
    check("24 wrong each: 136, readable", (d["decision"]["reading"], d["decision"]["counts"]["E2"]), ("readable", {"V": 136, "T": 136}))
    d = score({("E2", "T"): 25})
    check("25 wrong in the second run's T: partly", (d["decision"]["reading"], d["E1_against_E2"]["right_only_E1"]), ("partly", 25))
    d = score({("E1", "L"): 25, ("E2", "T"): 25})
    check("control missed too: prompt fault", d["decision"]["reading"], "prompt fault")
    low = {(b, s): 81 for b in ("E1", "E2", "P") for s in "VT"}
    check("79 everywhere: Qwen4 fails too", score(low)["decision"]["reading"], "Qwen4 fails too")

    def cut(b, rows):
        if b == "E2":
            del rows[5]

    def garble(b, rows):
        if b == "P":
            rows[9]["tuned"] = "3333333"

    def unended(b, rows):
        if b == "E1":
            rows[-1] = {"kind": "end", "ok": False, "why": "planted"}
    check("a missing answer is refused", score({}, cut)[0], 4)
    check("a corrupted answer is refused", score({}, garble)[0], 4)
    check("no complete attempt is refused", score({}, unended), (4, "refused: block E1 has no complete attempt"))


if __name__ == "__main__":
    files = sys.argv[1:]
    decisions()
    runner()
    scorer(files)
    print(f"ALL OK ({N} checks)")
