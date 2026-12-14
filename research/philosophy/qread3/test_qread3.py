"""qread3 stage 1: tests without any model call (a mock server on 127.0.0.1 stands in for Qwen4).

usage: test_qread3.py PKG EVAL_V EVAL_T EVAL_M I5_P CALLS.jsonl QREAD2_E1.jsonl I5_P_ANSWERS_RUN35.jsonl READER_M.jsonl   -> "ALL OK" at the end"""
import hashlib
import http.server
import json
import random
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_qread3 as M  # noqa: E402
import run_qread3 as N  # noqa: E402
import score_qread3 as Z  # noqa: E402

R = N.R
FAR = "2099-01-01T00:00:00Z"
COUNT = 0


def check(name, got, want):
    global COUNT
    COUNT += 1
    if got != want:
        sys.exit(f"FAIL {name}: got {got}, want {want}")
    print("ok", name, flush=True)


def gold_lines(x):
    if "fact_lines" in x["meta"]:
        return x["meta"]["fact_lines"]
    return ["; ".join(z["facts"]) for z in x["meta"]["sentences"]]


def answer(x, drop=False):
    f = list(gold_lines(x))
    if drop:
        i = next(i for i, a in enumerate(f) if a != "unknown")
        f[i] = "; ".join(f[i].split("; ")[1:]) or "unknown"
    return "Facts:\n" + "".join(f"[{i}] {a}\n" for i, a in enumerate(f, 1)) + "\nStatements: s1"


class Mock(http.server.BaseHTTPRequestHandler):
    fault, at, n, seen, busy = None, 0, 0, [], 0
    GOOD, FREE = "Facts:\n[1] closed(s1); author(s1, v)\n[2] unknown\n\nStatements: s1", "I read: closed(s1)"

    def log_message(self, *a):
        pass

    def send(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.endswith("models"):
            return self.send({"data": [{"id": R.MODEL}]})
        if self.path.endswith("slots"):
            return self.send([{"is_processing": i < Mock.busy} for i in range(4)])
        self.send({"build_info": R.BUILD, "total_slots": R.SLOTS})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Mock.seen.append(d)
        lp, text = [{"logprob": -0.1}], "OK"
        if d["messages"] != R.PROBE:
            Mock.n += 1
            text = Mock.GOOD if "grammar" in d else Mock.FREE
            if Mock.fault and Mock.n >= Mock.at and d["messages"][-1]["content"].startswith(Mock.fault[1]):
                if Mock.fault[0] == "http":
                    return self.send({"error": {"message": "empty grammar stack"}}, 500)
                if Mock.fault[0] == "null":
                    lp = [{"logprob": None}]
                if Mock.fault[0] == "form":
                    text = "I read: closed(s1)"
        self.send({"choices": [{"message": {"content": text}, "finish_reason": "stop", "logprobs": {"content": lp}}], "usage": {}})


def runner():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    rows = []
    for b, k in (("pilot", 2), ("M", 30), ("C", 3), ("R", 2), ("F", 3), ("P", 3)):
        for i in range(k):
            u = f"{b}{i}\n[1] a\n[2] b"
            rows.append({"block": b, "set": "x", "id": f"{b}{i}", "sentences": 2, "messages": [{"role": "user", "content": u}],
                         "grammar": None if b == "F" else M.grammar(2)})
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        p = tmp / "calls.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sha = hashlib.sha256(p.read_bytes()).hexdigest()

        def run(out, mode="main", until=FAR, s=sha):
            sys.argv = ["x", base, str(p), s, str(tmp / out), until, mode]
            try:
                N.main()
            except SystemExit as e:
                return e.code
            return 0

        def files(out):
            return sorted(x.name[:-6] for x in (tmp / out).iterdir())

        def last(out, name):
            return json.loads((tmp / out / (name + ".jsonl")).read_text().splitlines()[-1])
        check("wrong sha refused, nothing asked", (run("a", s="0" * 64), len(Mock.seen)), (2, 0))
        check("bad end time refused", run("a", until="2099-01-01"), 2)
        check("pilot only", (run("a", "pilot"), files("a")), (0, ["pilot.1"]))
        Mock.seen.clear()
        check("main", (run("a"), files("a")), (0, ["C.1", "F.1", "M.1", "P.1", "R.1", "pilot.1"]))
        items = [d for d in Mock.seen if d["messages"] != R.PROBE]
        check("41 items and 11 probes", (len(items), len(Mock.seen) - len(items)), (41, 11))
        check("only F has no grammar", {d["messages"][0]["content"][0] for d in items if "grammar" not in d}, {"F"})
        check("no token cap, thinking off", ([k for d in Mock.seen for k in d if "max" in k or "predict" in k],
                                             {str(d["chat_template_kwargs"]) for d in Mock.seen}), ([], {"{'enable_thinking': False}"}))
        check("F's free reply is kept as it is", json.loads((tmp / "a/F.1.jsonl").read_text().splitlines()[1])["tuned"], Mock.FREE)
        Mock.seen.clear()
        check("a finished run asks nothing again", (run("a"), len(Mock.seen)), (0, 0))
        Mock.fault, Mock.at, Mock.n = ("http", "M"), 5, 0
        check("void stops at once, no retry", (run("b"), files("b")), (3, ["M.1"]))
        check("why, and the server's words", (last("b", "M.1")["why"], "empty grammar stack" in last("b", "M.1")["server_said"]), ("failed call: HTTPError 500", True))
        Mock.fault = None
        check("started again: M from its first call, then the rest", (run("b"), files("b"), sum(1 for _ in (tmp / "b/M.2.jsonl").open())),
              (0, ["C.1", "F.1", "M.1", "M.2", "P.1", "R.1"], 32))
        Mock.fault, Mock.at = ("null", "C"), 0
        check("null log probability in C, three times", [run("c") for _ in range(4)], [3, 3, 3, 4])
        check("no fourth attempt", files("c"), ["C.1", "C.2", "C.3", "M.1"])
        Mock.fault = ("null", "F")
        check("F runs last: void, it leaves the others complete", (run("d"), [R.complete(tmp / f"d/{b}.1.jsonl") for b in "MCRPF"]), (3, [True] * 4 + [False]))
        check("F void three times, then skipped", ([run("d") for _ in range(3)], files("d")), ([3, 3, 0], ["C.1", "F.1", "F.2", "F.3", "M.1", "P.1", "R.1"]))
        Mock.fault = ("form", "P")
        check("a reply outside its grammar is void", (run("e"), last("e", "P.1")["why"]), (3, "reply does not match its grammar"))
        Mock.fault = None
        check("window over", (run("f", until="2020-01-01T00:00:00Z"), last("f", "M.1")["why"]), (5, "the window is over"))
        (tmp / "g").mkdir()
        (tmp / "g" / "M.1.jsonl").write_text('{"kind": "start"}\n{"kind": "ans')
        check("a crashed attempt counts and is not resumed", (run("g"), files("g")), (0, ["C.1", "F.1", "M.1", "M.2", "P.1", "R.1"]))
        N.WAIT_S = 1
        for busy, waits in ((0, False), (2, False), (3, True), (4, True)):
            Mock.busy = busy
            check(f"{busy} of 4 slots busy: waits {waits}", N.wait(base) >= 1, waits)
    srv.shutdown()


def static(sets, calls):
    by = {b: [r for r in calls if r["block"] == b] for b in ("pilot", *N.BLOCKS)}
    check("calls", {b: len(v) for b, v in by.items()}, {"pilot": 4, "M": 320, "C": 160, "R": 40, "F": 160, "P": 600})
    item = {x["id"]: x for s in sets.values() for x in s}
    check("ids are unique over the sets", len(item), 1240)
    head = calls[0]["messages"][:-1]
    check("one prompt for every call", all(r["messages"][:-1] == head and len(head) == 11 for r in calls), True)
    check("every item's own text", all(r["messages"][-1]["content"] == item[r["id"]]["messages"][-1]["content"] for b in N.BLOCKS for r in by[b]), True)
    check("M, P complete", ({r["id"] for r in by["M"]}, {r["id"] for r in by["P"]}), ({x["id"] for x in sets["M"]}, {x["id"] for x in sets["P"]}))
    check("F and C: the same worlds", {item[r["id"]]["meta"]["world"] for r in by["F"]}, {item[r["id"]]["meta"]["world"] for r in by["C"]})
    check("no grammar only in F and the last pilot call", {(r["block"], r["id"]) for r in calls if not r["grammar"] and r["block"] != "F"}, {("pilot", "train:3")})
    shown = {s for m in head[1::2] for _, s in M.M.NUM.findall(m["content"])}
    asked = {s for x in item.values() for s in M.texts(x)}
    check("no example sentence is asked", shown & asked, set())
    check("pilot asks no test sentence", {s for r in by["pilot"] for _, s in M.M.NUM.findall(r["messages"][-1]["content"])} & asked, set())
    check("every gold answer fits the pattern", sum(bool(re.fullmatch(M.pattern(len(gold_lines(x))), answer(x))) for x in item.values()), 1240)
    good = "Facts:\n[1] closed(s1); author(s1, v)\n\nStatements: s1"
    for name, text, want in (("two facts", good, True), ("empty line", good.replace("closed(s1); author(s1, v)", ""), False),
                             ("unknown with a fact", good.replace("closed(s1)", "unknown"), False), ("comma between facts", good.replace("; ", ", "), False),
                             ("invented type", good.replace("closed", "open"), False), ("line too many", good.replace("\n\n", "\n[2] unknown\n\n"), False)):
        check(f"pattern: {name}", bool(re.fullmatch(M.pattern(1), text)), want)
    g = M.grammar(2)
    heads = [x.split(" ::= ")[0] for x in g.strip().split("\n")]
    used = set(re.findall(r"\b[a-z]+(?:-[a-z]+)?\b", re.sub(r'"[^"]*"|\[[^\]]*\]', " ", " ".join(x.split(" ::= ")[1] for x in g.strip().split("\n")))))
    check("grammar: each rule defined once and used", (len(heads), used), (len(set(heads)), set(heads) - {"root"}))


def table():
    d = Z.decide
    check("272 reads", d(272, 0)["reading"], "reads several facts per sentence")
    check("271 and a good control: partly", d(271, 136)["reading"], "partly")
    check("271 and a bad control: prompt fault", d(271, 135)["reading"], "prompt fault")
    check("160 partly", d(160, 136)["reading"], "partly")
    check("159 fails", d(159, 136)["reading"], "fails")
    check("159 and a bad control: prompt fault", d(159, 135)["reading"], "prompt fault")
    check("grammar 6:0 suspect", d(200, 150, None, 6, 0)["grammar"], "suspect")
    check("grammar 5:0 not shown", d(200, 150, None, 5, 0)["grammar"], "not shown to hurt")
    check("grammar 0:20 not shown to hurt", d(200, 150, None, 0, 20)["grammar"], "not shown to hurt")
    check("nothing about F and P", (d(300, 160)["grammar"], d(300, 160)["free_wording"]), ("not measured", "not measured"))
    check("580 reached, 579 missed", (d(300, 160, 580)["free_wording"], d(300, 160, 579)["free_wording"]), ("gate reached", "gate missed"))
    tail = [1 - Z.K.binom_cdf(k - 1, 600, 0.95) <= 0.05 for k in (580, 579)]  # exact; the printed bound is rounded
    check("the gate is I5's: lower bound 0.95", tail, [True, False])


def scorer(sets, calls):
    item = {x["id"]: x for s in sets.values() for x in s}
    inputs = sys.argv[1:6] + [sys.argv[6]]

    def run(out, pkg=None):
        a = [*inputs, str(out), sys.argv[7], sys.argv[8], f"s44={sys.argv[9]}"]
        if pkg:
            a[0] = pkg
        p = subprocess.run([sys.executable, "-B", str(HERE / "score_qread3.py"), *a], capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout) if p.returncode == 0 else p.stderr

    def write(out, wrong, skip=(), free=None, spoil=None, extra=None):
        """wrong: {block: set of ids answered with a fact left out}"""
        out.mkdir()
        for b in N.BLOCKS:
            if b in skip:
                continue
            rows = [{"kind": "start"}]
            for r in (c for c in calls if c["block"] == b):
                t = answer(item[r["id"]], r["id"] in wrong.get(b, ()))
                if b == "F" and free:
                    t = free + t
                if b == "M" and extra and r["id"] == ids["M"][0]:
                    first = t.split("\n")[1][4:]
                    t = t.replace(first, f"{first}; {extra}", 1) if extra != "copy" else t.replace(first, f"{first}; {first.split('; ')[0]}", 1)
                rows.append({"kind": "answer", "set": r["set"], "id": r["id"], "finish": "stop", "tuned": t})
            if spoil == b:
                rows[5]["tuned"] = "Facts:\n[1] nonsense"
            (out / f"{b}.1.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows + [{"kind": "end", "ok": True}]))
    ids = {b: [c["id"] for c in calls if c["block"] == b] for b in N.BLOCKS}
    rnd = random.Random(1)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        write(tmp / "gold", {})
        code, o = run(tmp / "gold")
        check("gold answers", (code, o["decision"]["reading"], o["decision"]["M"], o["decision"]["C"], o["blocks"]["P"]["right_verdicts"],
                               o["blocks"]["M"]["right_verdicts"], o["blocks"]["R"]["other_facts_than_M"], o["blocks"]["F"]["p"]),
              (0, "reads several facts per sentence", 320, 160, 600, 320, 0, 1.0))
        check("M's sentences by facts", {k: (v["sentences"], v["right"], v["facts_left_out"]) for k, v in o["blocks"]["M"]["by_facts_per_sentence"].items()},
              {"1": (2, 2, 0), "2": (541, 541, 0), "3": (694, 694, 0)})
        check("P's lines all right", {k.split(": ")[1] for k in o["blocks"]["P"]["lines"]}, {"right"})
        check("the 0.6B reader on M as scored for C7 (2 right verdicts)", o["small_readers_on_M"]["s44"]["right_verdicts"], 2)
        check("qread2 on C's items", o["blocks"]["C"]["qread2_E1_same_items"] in (159, 160), True)
        code2, o2 = run(tmp / "gold")
        check("twice the same", o2, o)
        half = set(ids["F"])
        bad = set(rnd.sample([i for i in ids["M"] if i in half], 49))
        write(tmp / "m271", {"M": bad, "R": set()})
        code, o = run(tmp / "m271")
        check("49 items wrong, all right without the grammar", (o["decision"]["reading"], o["decision"]["M"], o["decision"]["grammar"], o["blocks"]["F"]["only_without"],
                                                             o["blocks"]["F"]["only_with"], o["blocks"]["M"]["by_facts_per_sentence"]),
              ("partly", 271, "suspect", 49, 0, o["blocks"]["M"]["by_facts_per_sentence"]))
        check("49 facts left out", sum(v["facts_left_out"] for v in o["blocks"]["M"]["by_facts_per_sentence"].values()), 49)
        check("R against M", o["blocks"]["R"]["other_facts_than_M"], len(bad & set(ids["R"])))
        write(tmp / "c", {"M": set(ids["M"][:49]), "C": set(ids["C"][:25])}, skip=("F", "P", "R"))
        code, o = run(tmp / "c")
        check("control 135, blocks missing", (o["decision"]["reading"], o["decision"]["C"], o["decision"]["grammar"], o["decision"]["free_wording"], sorted(o["blocks"])),
              ("prompt fault", 135, "not measured", "not measured", ["C", "M"]))
        write(tmp / "free", {}, free="Let me read.\n")
        check("F needs no fixed form", run(tmp / "free")[1]["blocks"]["F"]["facts_exact"], 160)
        for extra in ("foreign(s9)", "copy"):
            write(tmp / extra, {}, extra=extra)
            o = run(tmp / extra)[1]
            check(f"one fact too many ({extra}): the item is wrong", (o["decision"]["M"], sum(v["facts_too_many"] for v in o["blocks"]["M"]["by_facts_per_sentence"].values())),
                  (319, 1))
        write(tmp / "noM", {}, skip=("M",))
        check("without M refused", run(tmp / "noM")[0], 4)
        write(tmp / "spoil", {}, spoil="M")
        check("a reply outside its grammar refused", run(tmp / "spoil")[0], 4)
        p = tmp / "pkg.py"
        p.write_text(Path(sys.argv[1]).read_text() + "\n")
        check("other package refused", run(tmp / "gold", str(p))[0], 3)
        (tmp / "gold" / "M.1.jsonl").rename(tmp / "gold" / "M.2.jsonl")
        (tmp / "gold" / "M.1.jsonl").write_text('{"kind": "end", "ok": false, "why": "failed call: HTTPError 500"}\n')
        check("a void attempt is listed, the next one counts", (run(tmp / "gold")[1]["void_attempts"]["M"], run(tmp / "gold")[1]["decision"]["M"]),
              (["failed call: HTTPError 500"], 320))


def main():
    sets = {k: M.M.load(p) for k, p in zip("VTMP", sys.argv[2:6])}
    calls = M.M.load(sys.argv[6])
    args = list(sys.argv)
    static(sets, calls)
    table()
    runner()
    sys.argv = args
    scorer(sets, calls)
    print("ALL OK", COUNT)


if __name__ == "__main__":
    main()
