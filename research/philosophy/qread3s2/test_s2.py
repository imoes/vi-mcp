"""Tests for qread3 stage 2 (PREREG_qread3_stage2). No model, no network beyond a local mock server.

usage: test_s2.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M CALLS_QREAD3.jsonl DRY_DIR
DRY_DIR holds make_worlds_s2's output (worlds.jsonl, texts_T.jsonl, prompts.jsonl). Ends with "ALL n PASSED" or exits at the first failure."""
import hashlib
import http.server
import json
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3"), str(HERE.parent / "qread2")]
import s2_common as C  # noqa: E402
import texts_s2 as X  # noqa: E402
import run_qread2 as R  # noqa: E402
import run_qread3 as Q3  # noqa: E402
import run_s2 as RS  # noqa: E402
from make_qread3 import pattern  # noqa: E402

COUNT = 0
PY = [sys.executable, "-B"]
FAR = "2099-01-01T00:00:00Z"


def check(name, got, want):
    global COUNT
    COUNT += 1
    if got != want:
        sys.exit(f"FAIL {name}: got {got!r}, want {want!r}")
    print("ok", name, flush=True)


def rows(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def tuples(facts_text):
    out = []
    for x in facts_text.splitlines():
        m = C.FACT.match(re.sub(r"\s+", " ", x.strip()))
        out.append(tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]))
    return out


def reply_of(sentences):
    return ("TEXT\n" + "".join(f"[{i}] {s['text']}\n" for i, s in enumerate(sentences, 1)) + "FACTS\n" +
            "".join(f"[{i}] {'; '.join(s['facts'])}\n" for i, s in enumerate(sentences, 1)))


def answer_of(text, drop=False):
    lines = ["; ".join(s["facts"]) for s in text["sentences"]]
    if drop:
        lines[0] = "; ".join(lines[0].split("; ")[1:]) or "unknown"
    subjects = sorted({a for s in text["sentences"] for f in s["facts"] for a in re.findall(r"\bs\d+\b", f)}, key=lambda s: (len(s), s))
    return "Facts:\n" + "".join(f"[{i}] {a}\n" for i, a in enumerate(lines, 1)) + "\nStatements: " + ", ".join(subjects)


def static(pkg, V, T, M, dry):
    PT = C.PT()
    vt = V + T
    check("gold path: verdict on the facts equals the stored gold, all 320 V/T items",
          sum(PT.verdict(pkg, tuples(x["meta"]["facts"])) == x["meta"]["gold"] for x in vt), 320)
    check("user_text rebuilds stage 1's user message for all 320 M items",
          sum(C.user_text(x["meta"]["sentences"]) == x["messages"][1]["content"] for x in M), 320)
    m_ok = sum(C.check_text({"facts": sorted(f for s in x["meta"]["sentences"] for f in s["facts"])}, x["meta"]["sentences"]) is None for x in M)
    print("info: M's Claude-written texts that pass the code check:", m_ok, "of 320", flush=True)
    check("the code check accepts at least 90 % of M's texts", m_ok >= 288, True)
    worlds = rows(dry / "worlds.jsonl")
    check("worlds: 80 per rung, ids unique", (len(worlds), len({w["id"] for w in worlds})), (240, 240))
    check("worlds: fact counts in range", all(C.RUNGS[w["rung"]][1][0] <= len(w["facts"]) <= C.RUNGS[w["rung"]][1][1] for w in worlds), True)
    check("worlds: gold is the verdict of the facts", all(PT.verdict(pkg, tuples("\n".join(w["facts"]))) == w["gold"] for w in worlds[::12]), True)
    excl = {C.facts_key(x["meta"]["facts"].splitlines()) for x in vt + M}
    check("no world repeats V, T or M", sum(C.facts_key(w["facts"]) in excl for w in worlds), 0)
    check("the generator is seeded: drawn again, the same worlds", C.dump(C.worlds(pkg, set())[0][:5]), C.dump(worlds[:5]))
    ts = {t["id"]: t for t in rows(dry / "texts_T.jsonl")}
    check("T: every text passes its check", sum(C.check_text(w, ts[w["id"]]["sentences"]) is None for w in worlds), 240)
    check("prompts pass the name scan", sum(bool(C.name_scan(p["prompt"])) for p in rows(dry / "prompts.jsonl")), 0)
    for bad in ("written by Claude", "Qwen reads", "mail x@y", "http://a", "192.0.2.7", "the vi-mcp memory", "kollektiv 1.2", "the COORDINATOR"):
        check(f"name scan hits {bad!r}", bool(C.name_scan(bad)), True)
    return worlds, ts


def units(worlds, ts):
    w = worlds[0]
    good = ts[w["id"]]["sentences"]
    rep = reply_of(good)
    s, why = C.parse_writer(rep)
    check("parse: a well-formed reply", (why, C.check_text(w, s)), (None, None))
    check("parse: missing FACTS part", C.parse_writer(rep.split("FACTS")[0])[1], "format: no TEXT/FACTS parts")
    check("parse: a fact outside the vocabulary", C.parse_writer(rep.replace(good[0]["facts"][0], "said(s1)", 1))[1],
          "format: a fact is not in the vocabulary")
    check("parse: numbering", C.parse_writer(rep.replace("[2] ", "[7] ", 1))[1], "format: numbering")
    two = [{"text": good[0]["text"] + " " + good[1]["text"], "facts": good[0]["facts"] + good[1]["facts"]}] + good[2:]
    check("check: two facts in one sentence pass", C.check_text(w, two), None)
    check("check: a fact left out", C.check_text(w, good[1:]), "facts: not every fact exactly once")
    check("check: four facts in one sentence", C.check_text(w, [{"text": " ".join(x["text"] for x in good[:4]),
                                                                  "facts": [f for x in good[:4] for f in x["facts"]]}] + good[4:]),
          "facts: not one to three per sentence")
    s0 = good[0]
    name = re.findall(r"\b(s\d+|fam_\w+|(?:url|doc)_\w+)\b", s0["text"])[0]
    check("check: a name of the facts missing", C.check_text(w, [{"text": s0["text"].replace(name, "it"), "facts": s0["facts"]}] + good[1:]),
          "names: a name of the facts is missing")
    check("check: a name outside the facts", C.check_text(w, [{"text": s0["text"] + " Also s99.", "facts": s0["facts"]}] + good[1:]),
          "names: a name outside the facts")
    check("check: pos written", C.check_text(w, [{"text": s0["text"] + " (pos)", "facts": s0["facts"]}] + good[1:]), "names: pos or neg written")
    src = next((i, x) for i, x in enumerate(good) if x["facts"][0].startswith("source("))
    kind = re.search(r"\b(web|rag)\)$", src[1]["facts"][0]).group(1)
    check("check: a kind not said", C.check_text(w, good[:src[0]] + [{"text": src[1]["text"].replace(kind, "online"), "facts": src[1]["facts"]}] +
                                                  good[src[0] + 1:]), "names: a kind is not said")


def texts(worlds, ts, tmp):
    w = worlds[:3]
    wf = tmp / "w.jsonl"
    wf.write_bytes(C.dump(w))
    bad = "TEXT\n[1] nothing\nFACTS\n[1] closed(s1)\n"
    r1 = tmp / "r1.jsonl"
    r1.write_bytes(C.dump([{"id": w[0]["id"], "reply": reply_of(ts[w[0]["id"]]["sentences"])},
                           {"id": w[1]["id"], "reply": bad}, {"id": w[2]["id"], "reply": bad}]))
    r2 = tmp / "r2.jsonl"
    r2.write_bytes(C.dump([{"id": w[1]["id"], "reply": reply_of(ts[w[1]["id"]]["sentences"])}, {"id": w[2]["id"], "reply": bad},
                           {"id": w[2]["id"], "reply": bad}, {"id": w[2]["id"], "reply": reply_of(ts[w[2]["id"]]["sentences"])}]))
    out = tmp / "k"
    res = X.k_check(wf, out, [r1])
    check("k-check: one passes, two need another attempt", (res["passed"], res["retry"], res["failed"]), (1, 2, 0))
    res = X.k_check(wf, out, [r1, r2])
    check("k-check: second attempt passes; three failures exclude, a fourth reply is ignored",
          (res["passed"], res["failed"], res["retry"], res["extra_replies_ignored"]), (2, 1, 0, 1))
    check("k-check: the passing text records its attempt", [t["attempts"] for t in rows(out / "texts_K.jsonl")], [1, 2])
    check("audit reading", [X.read_audit(a, 2) for a in ("[1] yes\n[2] yes", "[1] yes\n[2] no: line(s1, pos, fam_a, x) missing",
                                                          "[1] yes", "[1] yes\n[1] no\n[2] yes", "[1] Yes.\n[2] YES")],
          ["pass", "fail", None, None, "pass"])
    X.audit_batches(wf, out, 2, [out / "texts_K.jsonl"])
    keys = [r["key"] for b in sorted(out.glob("audit_batch_*.jsonl")) for r in rows(b)]
    check("audit batches: one prompt per text, keyed by writer", sorted(keys), sorted(f"K|{x['id']}" for x in w[:2]))
    a1 = tmp / "a1.jsonl"
    n0 = len(ts[w[0]["id"]]["sentences"])
    a1.write_bytes(C.dump([{"key": f"K|{w[0]['id']}", "reply": "".join(f"[{i}] yes\n" for i in range(1, n0 + 1))},
                           {"key": f"K|{w[1]['id']}", "reply": "I cannot tell."}]))
    res = X.audit_read(out, [a1])
    check("audit-read: one pass, one asked again", (res["counts"], res["retry"]), ({"K:pass": 1}, 1))
    res = X.audit_read(out, [a1, a1])
    check("audit-read: unreadable twice is excluded", res["counts"], {"K:pass": 1, "K:unreadable": 1})


class Mock(http.server.BaseHTTPRequestHandler):
    model, build, slots, seen, answers, fault = "small-test", "b1", 1, [], {}, None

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
            return self.send({"data": [{"id": Mock.model}]})
        if self.path.endswith("slots"):
            return self.send([{"is_processing": False} for _ in range(Mock.slots)])
        self.send({"build_info": Mock.build, "total_slots": Mock.slots})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Mock.seen.append(d)
        text = "OK"
        if d["messages"] != R.PROBE:
            text = Mock.answers.get(d["messages"][-1]["content"], "Facts:\n[1] unknown\n\nStatements: s1")
            if Mock.fault and d["messages"][-1]["content"] in Mock.fault:
                return self.send({"error": {"message": "boom"}}, 500)
        self.send({"choices": [{"message": {"content": text}, "finish_reason": "stop", "logprobs": {"content": [{"logprob": -0.1}]}}],
                   "usage": {}})


def runner(calls_path, texts_by_writer):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    calls = rows(calls_path)
    for r in calls:
        if r["block"] != "pilot":
            t = texts_by_writer[r["block"]][r["id"]]
            Mock.answers[r["messages"][-1]["content"]] = answer_of(t)
        else:
            Mock.answers[r["messages"][-1]["content"]] = "Facts:\n" + "".join(f"[{i}] unknown\n" for i in range(1, r["sentences"] + 1)) + "\nStatements: s1"
    sha = hashlib.sha256(calls_path.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def run(out, mode="main", model="small-test", blocks="W,T"):
            sys.argv = ["x", base, str(calls_path), sha, str(tmp / out), FAR, mode, model, "b1", "1", blocks]
            try:
                RS.main()
            except SystemExit as e:
                return e.code
            return 0
        check("runner: K without W refused", run("z", blocks="K"), 2)
        check("runner: pilot", (run("a", "pilot"), sorted(p.name for p in (tmp / "a").iterdir())), (0, ["pilot.1.jsonl"]))
        Mock.seen.clear()
        check("runner: main W,T on a one-slot server", (run("a"), sorted(p.name for p in (tmp / "a").iterdir())),
              (0, ["T.1.jsonl", "W.1.jsonl", "pilot.1.jsonl"]))
        asked = [d for d in Mock.seen if d["messages"] != R.PROBE]
        check("runner: every W and T call asked once, with its grammar, no cap, thinking off",
              (len(asked), all("grammar" in d for d in asked), [k for d in Mock.seen for k in d if "max" in k or "predict" in k],
               {str(d["chat_template_kwargs"]) for d in Mock.seen}),
              (sum(1 for r in calls if r["block"] in ("W", "T")), True, [], {"{'enable_thinking': False}"}))
        check("runner: another model is not the pinned server", (run("b", model="other"), json.loads((tmp / "b/W.1.jsonl").read_text().splitlines()[-1])["why"][:22]),
              (3, "not the pinned server:"))
        Mock.fault = {next(r["messages"][-1]["content"] for r in calls if r["block"] == "T")}
        check("runner: a failed T call voids T, W stays complete", (run("c"), R.complete(tmp / "c/W.1.jsonl"), R.complete(tmp / "c/T.1.jsonl")),
              (3, True, False))
        Mock.fault = None
        check("runner: started again, T from its first call", (run("c"), R.complete(tmp / "c/T.2.jsonl")), (0, True))
        runs = tmp / "keep"
        (tmp / "a").rename(runs)
        out = Path(tempfile.mkdtemp(dir=calls_path.parent))
        for p in runs.iterdir():
            (out / p.name).write_bytes(p.read_bytes())
    srv.shutdown()
    return out


def scorer(pkg_path, dry, worlds, ts, tmp, calls_path):
    """W and K are T's texts under another writer tag (the scorer only needs texts that pass their check)."""
    d = tmp / "texts"
    d.mkdir()
    for name in ("worlds.jsonl", "texts_T.jsonl"):
        (d / name).write_bytes((dry / name).read_bytes())
    for b in ("W", "K"):
        (d / f"texts_{b}.jsonl").write_bytes(C.dump([dict(t, writer=b) for t in ts.values()]))
        (d / f"failed_{b}.jsonl").write_bytes(b"")
    excluded = {w["id"] for w in worlds if w["rung"] == "L10"}
    excluded = set(sorted(excluded)[:5])
    (d / "audit.jsonl").write_bytes(C.dump([{"id": w, "writer": b, "audit": "fail" if (b == "W" and w in excluded) else "pass"}
                                           for b in ("W", "K") for w in ts]))

    def runfile(path, block, wrong=()):
        rs = [{"kind": "start"}] + [{"kind": "answer", "id": i, "tuned": answer_of(t, drop=i in wrong)} for i, t in ts.items()] + [{"kind": "end", "ok": True}]
        path.write_bytes(C.dump(rs))

    def score(q4, small=()):
        out = subprocess.run(PY + [str(HERE / "score_s2.py"), pkg_path, str(d), str(q4), *small], capture_output=True, text=True)
        if out.returncode:
            sys.exit("FAIL scorer: " + out.stderr[-2000:])
        return json.loads(out.stdout)
    ids40 = [w["id"] for w in worlds if w["rung"] == "L40"]
    ids_low = [w["id"] for w in worlds if w["rung"] != "L40"]
    q = tmp / "q"
    q.mkdir()
    runfile(q / "W.1.jsonl", "W")
    runfile(q / "T.1.jsonl", "T")
    runfile(q / "K.1.jsonl", "K")
    s = score(q)
    check("scorer: all exact -> reads, length not shown, D3 undetermined",
          (s["decision"]["D1"], s["decision"]["D2"], s["decision"]["D3"]),
          ("reads text of another family", "length not shown to hurt", "undetermined (fewer than 10 discordant pairs)"))
    check("scorer: audit exclusions leave W n = 155 on L10+L20, scored apart", (s["D1_counts"]["W_L10_L20"], s["qwen4"]["W"]["L10"]["excluded_worlds"]["n"]),
          ("155/155", 5))
    check("scorer: right verdicts with all facts exact", s["qwen4"]["T"]["L20"]["deciding"]["right_verdicts"], 80)
    runfile(q / "W.1.jsonl", "W", wrong=set(ids40[:30]))
    s = score(q)
    check("scorer: W wrong on 30 of L40 -> length hurts; D3: K higher", (s["decision"]["D2"], s["decision"]["D3"], s["D2"]["W"]["L40"]),
          ("length hurts", "the writer's family matters (K higher)", "50/80"))
    check("scorer: a dropped fact counts as left out", s["qwen4"]["W"]["L40"]["deciding"]["facts_left_out"], 30)
    runfile(q / "W.1.jsonl", "W", wrong=set(ids_low[:60]))
    s = score(q)
    check("scorer: W wrong on 60 (5 of them audit-excluded) -> 100 of 155, partly", (s["decision"]["D1"], s["D1_counts"]["W_L10_L20"]), ("partly", "100/155"))
    runfile(q / "T.1.jsonl", "T", wrong=set(ids_low[:30]))
    s = score(q)
    check("scorer: T 130 of 160 -> no reading", s["decision"]["D1"], "no reading (control T below its bar)")
    (q / "T.1.jsonl").write_bytes(C.dump([{"kind": "start"}]))
    out = subprocess.run(PY + [str(HERE / "score_s2.py"), pkg_path, str(d), str(q)], capture_output=True, text=True)
    check("scorer: T without a complete attempt is refused", out.returncode, 4)
    runfile(q / "T.1.jsonl", "T")
    sm = tmp / "small"
    sm.mkdir()
    runfile(sm / "W.1.jsonl", "W", wrong=set(ids_low[:100]))
    runfile(sm / "T.1.jsonl", "T", wrong=set(ids_low[:100]))
    s = score(q, [f"tiny={sm}"])
    check("scorer: D4 small reader 60 of 160 on T -> small fails", (s["decision"]["D4"], s["D4"]["tiny"]["T_L10_L20"]), ({"tiny": "small fails"}, "60/160"))
    runf = runner_dir = None  # noqa: F841
    return s


def calls(dry, calls_qread3, tmp, ts):
    d = tmp / "calls"
    texts = {}
    for b in ("W", "K"):
        p = tmp / f"texts_{b}.jsonl"
        p.write_bytes(C.dump([dict(t, writer=b) for t in list(ts.values())[:20]]))
        texts[b] = {t["id"]: dict(t, writer=b) for t in list(ts.values())[:20]}
    texts["T"] = ts
    out = subprocess.run(PY + [str(HERE / "make_calls_s2.py"), calls_qread3, str(dry / "worlds.jsonl"), str(dry / "texts_T.jsonl"),
                               str(tmp / "texts_W.jsonl"), str(tmp / "texts_K.jsonl"), str(d)], capture_output=True, text=True)
    if out.returncode:
        sys.exit("FAIL make_calls: " + out.stderr[-2000:])
    q4, sm = rows(d / "calls_qwen4.jsonl"), rows(d / "calls_small.jsonl")
    old = rows(calls_qread3)
    head = next(r["messages"][:-1] for r in old if r["block"] == "M")
    check("calls: blocks and sizes", ([r["block"] for r in q4].count("W"), [r["block"] for r in q4].count("T"), [r["block"] for r in q4].count("K"),
                                      [r["block"] for r in q4].count("pilot"), len(sm)), (20, 240, 20, 4, 4 + 20 + 240))
    check("calls: block order W, T, K after the pilot", [b for i, b in enumerate(r["block"] for r in q4) if i == 0 or q4[i - 1]["block"] != b],
          ["pilot", "W", "T", "K"])
    check("calls: the head is stage 1's, unchanged", all(r["messages"][:-1] == head for r in q4 if r["block"] != "pilot"), True)
    check("calls: the pilot is stage 1's", [r for r in q4 if r["block"] == "pilot"], [r for r in old if r["block"] == "pilot"])
    check("calls: the gold answer of every call fits its grammar's pattern",
          all(re.fullmatch(pattern(r["sentences"]), answer_of(texts[r["block"]][r["id"]])) for r in q4 if r["block"] != "pilot"), True)
    return d / "calls_small.jsonl", texts


def main():
    pkg_path, V, T, M, calls_qread3, dry = sys.argv[1], *(rows(p) for p in sys.argv[2:5]), sys.argv[5], Path(sys.argv[6])
    pkg = C.load_pkg(pkg_path)
    worlds, ts = static(pkg, V, T, M, dry)
    units(worlds, ts)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        texts(worlds, ts, tmp)
        small_calls, texts_by = calls(dry, calls_qread3, tmp, ts)
        runner(small_calls, texts_by)
        scorer(pkg_path, dry, worlds, ts, tmp, small_calls)
    print(f"ALL {COUNT} PASSED")


if __name__ == "__main__":
    main()
