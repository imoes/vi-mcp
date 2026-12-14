"""Tests for qread3 stage 4 (PREREG_qread3_stage4). No model, no network beyond a local mock server.

usage: test_s4.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_WORLDS S3_WORLDS S2_TEXTS_T S2_TEXTS_W S3_TEXTS_T CALLS_QREAD3.jsonl DRY_DIR
DRY_DIR holds make_worlds_s4's output (worlds.jsonl, prompts.jsonl). Stage 3's W texts are NOT read (the prereg: the splitter runs on them
only after the freeze): the replay path is tested on synthetic stand-ins, with the stage 3 pins pointed at them inside this process.
Synthetic W: pairs of T sentences joined by ", and " (split by R2 into one fact per piece) or by " - " (not split), so every text passes the
code check. Ends with "ALL n PASSED" or exits at the first failure."""
import contextlib
import hashlib
import http.server
import io
import json
import re
import sys
import tempfile
import threading
from collections import Counter
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread3"),
                str(HERE.parent / "qread2")]
import s4_common as S4  # noqa: E402
import split_s4 as SP  # noqa: E402
import make_worlds_s2 as MW  # noqa: E402
import make_calls_s4 as MC  # noqa: E402
import run_qread2 as R  # noqa: E402
import run_s4 as RS  # noqa: E402
import score_s4 as SS  # noqa: E402
from make_qread3 import grammar  # noqa: E402

C, S3 = S4.C, S4.S3
COUNT = 0
FAR = "2099-01-01T00:00:00Z"
S3_T_PIN = "857c83aade5b7616"  # stage 3's texts_T (prefix, RECORD_qread3s3_texts)


def check(name, got, want):
    global COUNT
    COUNT += 1
    if got != want:
        sys.exit(f"FAIL {name}: got {got!r}, want {want!r}")
    print("ok", name, flush=True)


def rows(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def inproc(fn, argv):
    """(exit code, stdout) of a program's main() run in this process"""
    buf, code = io.StringIO(), 0
    old = sys.argv
    sys.argv = argv
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            fn()
    except SystemExit as e:
        code = e.code
    finally:
        sys.argv = old
    return code, buf.getvalue()


CASES = [  # (rule or guard, sentence, pieces, rules fired)
    ("R1", "The evidence about s1 is complete; w made s1.", ["The evidence about s1 is complete.", "w made s1."], ["R1"]),
    ("R2", "w made s1, and the evidence about s1 is complete.", ["w made s1.", "The evidence about s1 is complete."], ["R2"]),
    ("R2 while", "v supplied evidence for s2 from fam_d, while x supplied evidence against it from fam_d.",
     ["v supplied evidence for s2 from fam_d.", "x supplied evidence against s2 from fam_d."], ["R2", "R6"]),
    ("R2 list + R5", "s4 comes from another network, was made by w, and has yet to be reviewed.",
     ["s4 comes from another network.", "s4 was made by w.", "s4 has yet to be reviewed."], ["R2", "R5"]),
    ("R3 + R5 + R6", "y made s3 and supplied evidence against it from fam_c.",
     ["y made s3.", "y supplied evidence against s3 from fam_c."], ["R3", "R5", "R6"]),
    ("R4", "w made s3, which is still unreviewed.", ["w made s3.", "s3 is still unreviewed."], ["R4"]),
    ("R6 its", "The web source url_a speaks for s1, and its evidence is complete.",
     ["The web source url_a speaks for s1.", "s1's evidence is complete."], ["R2", "R6"]),
    ("R5 head repetition", "x supplies evidence for s2 from fam_a, and evidence against s2 from fam_b.",
     ["x supplies evidence for s2 from fam_a.", "x supplies evidence against s2 from fam_b."], ["R2", "R5"]),
    ("G1", "w made s1, and s2 too.", ["w made s1, and s2 too."], []),
    ("G1 own words (a participle is not a clause)",
     "Statement s1 was made by instance y, and the passage in url_a that supports the claim about s1 was found and checked.",
     ["Statement s1 was made by instance y.", "The passage in url_a that supports the claim about s1 was found and checked."], ["R2"]),
    ("R3 two own words", "s3 originated in another network and remains unreviewed.",
     ["s3 originated in another network.", "s3 remains unreviewed."], ["R3", "R5"]),
    ("G2", "The web source url_b and the rag source doc_a both speak for s2.",
     ["The web source url_b and the rag source doc_a both speak for s2."], []),
    ("G3", "v provides evidence for s2 from fam_a and for s3 from fam_c.", ["v provides evidence for s2 from fam_a and for s3 from fam_c."], []),
    ("G4", "Another member of the collective offers knowledge about s2 and asks about it.",
     ["Another member of the collective offers knowledge about s2 and asks about it."], []),
    ("G5", "s2 was checked against doc_b, and the passage stating it was found there.",
     ["s2 was checked against doc_b, and the passage stating it was found there."], []),
    ("G5 with a source", "The web source url_a speaks against s3, and the passage stating s3 was found when s3 was checked against url_a.",
     ["The web source url_a speaks against s3.", "The passage stating s3 was found when s3 was checked against url_a."], ["R2"]),
    ("noun phrases stay", "w and z each provide evidence for s2 from fam_b.", ["w and z each provide evidence for s2 from fam_b."], []),
    ("identifier not capitalised", "url_b, a web source, speaks against s2, and the evidence about s2 is complete.",
     ["url_b, a web source, speaks against s2.", "The evidence about s2 is complete."], ["R2"]),
]


def words(s):
    return {re.sub(r"('s)?[.,;:]*$", "", w.lower()) for w in s.split()}


def splitter(a):
    for name, text, pieces, fired in CASES:
        check(f"splitter {name}", SP.split_traced(text), (pieces, fired))
    check("splitter: an unsplit sentence comes back unchanged, with its period", SP.split("x made s1."), ["x made s1."])
    for label, path in (("stage 2 T", a[8]), ("stage 3 T", a[10])):
        ts = [s["text"] for t in rows(path) for s in t["sentences"]]
        check(f"splitter: identity on {label} ({len(ts)} sentences)", sum(SP.split(x) != [x] for x in ts), 0)
    check("stage 3's T is its pinned file", hashlib.sha256(Path(a[10]).read_bytes()).hexdigest()[:16], S3_T_PIN)
    w2 = rows(a[9])
    acc = S4.class_counts(w2)
    full = {r: (acc[f"{r}.2"].get("fully split", 0), acc[f"{r}.3"].get("fully split", 0)) for r in S4.RUNGS}
    check("splitter: the prereg's dev numbers on stage 2's W (fully split, 2 and 3 facts)", full,
          {"L10": (254, 6), "L20": (493, 52), "L40": (797, 223)})
    check("splitter: dev, one-fact sentences split, facts lost", (sum(acc[f"{r}.1"]["pieces"] - acc[f"{r}.1"]["sentences"] for r in S4.RUNGS),
                                                               sum(v.get("lost", 0) for v in acc.values())), (0, 1))
    bad = 0
    for t in w2:
        for s in t["sentences"]:
            for p in SP.split(s["text"]):
                bad += not words(p) <= words(s["text"])
    check("splitter: no piece holds a word that is not in its sentence (dev set)", bad, 0)


def static(pkg, a, dry):
    worlds = rows(dry / "worlds.jsonl")
    check("worlds: 80 per rung, ids unique, prefix s4:", (dict(Counter(w["rung"] for w in worlds)), len({w["id"] for w in worlds}),
                                                          all(w["id"].startswith("s4:") for w in worlds)),
          ({"L10": 80, "L20": 80, "L40": 80}, 240, True))
    excl = set()
    for path in a[1:6]:
        excl |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in MW.load(path)}
    s2 = {C.facts_key(w["facts"]) for w in rows(a[6])}
    s3 = {C.facts_key(w["facts"]) for w in rows(a[7])}
    check("no world repeats V, T, M, N, P, a stage 2 or a stage 3 world",
          (sum(C.facts_key(w["facts"]) in excl for w in worlds), sum(C.facts_key(w["facts"]) in s2 for w in worlds),
           sum(C.facts_key(w["facts"]) in s3 for w in worlds)), (0, 0, 0))
    check("the draw is seeded: drawn again, the same 240 worlds", C.dump(S4.worlds(pkg, excl | s2 | s3)[0]), C.dump(worlds))
    check("gold never repeats a fact within a world", all(len(set(w["facts"])) == len(w["facts"]) for w in worlds), True)
    check("prompts pass the name scan", sum(bool(C.name_scan(p["prompt"])) for p in rows(dry / "prompts.jsonl")), 0)
    ts = {w["id"]: C.render_t(pkg, w) for w in worlds}
    check("the splitter leaves the new draw's T unchanged", sum(SP.split(s["text"]) != [s["text"]] for t in ts.values() for s in t), 0)
    return worlds, ts


def lower_first(s):
    return s[:1].lower() + s[1:]


def w_texts(worlds, ts, writer_tag=""):
    """synthetic W and the facts of every piece: {(item, i, j): facts}"""
    out, piece_facts = [], {}
    for w in worlds:
        s = ts[w["id"]]
        sent = []
        for k in range(0, len(s), 2):
            if k + 1 >= len(s):
                sent.append(s[k])
                continue
            a, b = s[k], s[k + 1]
            if (k // 2) % 2 == 1 and " and " in a["text"]:
                sent += [a, b]  # a ' - ' join after "found and checked" would be split by R3 (the join is not a clause boundary)
                continue
            if (k // 2) % 2 == 0:
                text = a["text"].rstrip(".") + ", and " + lower_first(b["text"])
            else:
                text = a["text"].rstrip(".") + " - " + lower_first(b["text"])
            sent.append({"text": text, "facts": a["facts"] + b["facts"], "_parts": [a["facts"], b["facts"]]})
        clean = []
        for i, x in enumerate(sent, 1):
            pieces = SP.split(x["text"])
            if len(pieces) == 2 and "_parts" in x:
                piece_facts[(w["id"], i, 1)], piece_facts[(w["id"], i, 2)] = x["_parts"]
            clean.append({"text": x["text"], "facts": x["facts"]})
        out.append({"id": w["id"], "rung": w["rung"], "writer": "W", "sentences": clean, "attempts": 1})
    return out, piece_facts


def synth(calls_path, texts, piece_facts, run_dir, reader, blocks=None, s3_ids=False):
    """a run directory with one complete attempt per block; reader(call, gold_facts_of_the_unit, sentence_facts) -> the line"""
    run_dir.mkdir(parents=True, exist_ok=True)
    by = {}
    for r in rows(calls_path):
        if r["block"] != "pilot" and (blocks is None or r["block"] in blocks):
            by.setdefault(r["block"], []).append(r)
    for b, rs in by.items():
        out = [{"kind": "start", "utc": "x", "pin": {}}]
        for r in rs:
            t = texts[(r["writer"], r["item"])]
            i = r["members"][0]
            sfacts = t["sentences"][i - 1]["facts"]
            unit = piece_facts.get((r["item"], i, r["piece"])) if r["arm"] == "P" else sfacts
            line = reader(r, unit, sfacts, t["sentences"][i - 1]["text"])
            out.append({"kind": "answer", "set": r["set"], "id": r["id"], "utc": "x", "waited_s": 0.0, "finish": "stop",
                        "tuned": f"Facts:\n[1] {line}\n\nStatements: s1", "usage": {"prompt_tokens": 10, "completion_tokens": 2}, "wall_s": 0.4})
        out.append({"kind": "end", "ok": True, "utc": "x", "pin": {}})
        (run_dir / f"{b}.1.jsonl").write_bytes(C.dump(out))


def perfect(r, unit, sfacts, text):
    return "; ".join(unit if unit is not None else ["closed(s9)"])


def dropper(r, unit, sfacts, text):
    """S writes only the first fact of a ', and ' sentence (perfect elsewhere); P is perfect"""
    if r["arm"] == "S" and ", and " in text:
        return sfacts[0]
    return perfect(r, unit, sfacts, text)


def repeater(r, unit, sfacts, text):
    """S drops like dropper; every piece of P writes the whole sentence's facts (copies across pieces)"""
    if r["arm"] == "S":
        return dropper(r, unit, sfacts, text)
    return "; ".join(sfacts)


def blank(r, unit, sfacts, text):
    """S perfect; every piece of P says unknown"""
    if r["arm"] == "S":
        return "; ".join(sfacts)
    return "unknown"


class Mock(http.server.BaseHTTPRequestHandler):
    model, build, slots, seen, fault = "small-test", "b1", 1, [], None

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
            n = len(re.findall(r"^\[\d+\] ", d["messages"][-1]["content"], re.M))
            text = "Facts:\n" + "".join(f"[{i}] unknown\n" for i in range(1, n + 1)) + "\nStatements: s1"
            if Mock.fault and d["messages"][-1]["content"] in Mock.fault:
                return self.send({"error": {"message": "boom"}}, 500)
        self.send({"choices": [{"message": {"content": text}, "finish_reason": "stop", "logprobs": {"content": [{"logprob": -0.1}]}}],
                   "usage": {}})


def runner(calls_path, head):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    cs = rows(calls_path)
    sha = hashlib.sha256(calls_path.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def run(out, mode="main", blocks="S.W.L10,P.W.L10"):
            return inproc(RS.main, ["x", base, str(calls_path), sha, str(tmp / out), FAR, mode, "small-test", "b1", "1", blocks])[0]
        check("runner: unknown block refused", run("z", blocks="S.W.L10,X"), 2)
        check("runner: blocks out of run order refused", run("z", blocks="P.W.L10,S.W.L10"), 2)
        check("runner: pilot", (run("a", "pilot"), sorted(p.name for p in (tmp / "a").iterdir())), (0, ["pilot.1.jsonl"]))
        Mock.seen.clear()
        check("runner: main, two blocks", (run("a"), sorted(p.name for p in (tmp / "a").iterdir())),
              (0, ["P.W.L10.1.jsonl", "S.W.L10.1.jsonl", "pilot.1.jsonl"]))
        asked = [d for d in Mock.seen if d["messages"] != R.PROBE]
        want = [r for r in cs if r["block"] in ("S.W.L10", "P.W.L10")]
        check("runner: every call asked once, with its grammar, no cap, thinking off, temperature 0, no prompt cache",
              (len(asked), all("grammar" in d for d in asked), [k for d in Mock.seen for k in d if "max" in k or "predict" in k],
               {str(d["chat_template_kwargs"]) for d in Mock.seen}, {d["temperature"] for d in Mock.seen}, {d["cache_prompt"] for d in Mock.seen}),
              (len(want), True, [], {"{'enable_thinking': False}"}, {0}, {False}))
        check("runner: every call carries the o0 head", all(d["messages"][:-1] == head for d in asked), True)
        Mock.fault = {next(r["messages"][-1]["content"] for r in cs if r["block"] == "P.W.L10")}
        check("runner: a failed call voids its block, the block before stays complete",
              (run("c"), R.complete(tmp / "c/S.W.L10.1.jsonl"), R.complete(tmp / "c/P.W.L10.1.jsonl")), (3, True, False))
        Mock.fault = None
        check("runner: started again, the void block from its first call", (run("c"), R.complete(tmp / "c/P.W.L10.2.jsonl")), (0, True))
        check("runner: R and R3 are not needed", (RS.Q3.NEEDED,), (("S.W.L10", "P.W.L10"),))
    srv.shutdown()


def main():
    a = sys.argv[1:]
    if len(a) != 13:
        sys.exit(__doc__)
    pkg = C.load_pkg(a[0])
    dry = Path(a[12])
    splitter(a)
    worlds, ts = static(pkg, a, dry)
    old = rows(a[11])
    head = S3.head_in_order(json.loads({json.dumps(r["messages"][:-1], sort_keys=True) for r in old
                                        if r["block"] != "pilot" and r["grammar"]}.pop()), S3.orders()[0])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wt, pf = w_texts(worlds, ts)
        d = tmp / "texts"
        d.mkdir()
        (d / "worlds.jsonl").write_bytes((dry / "worlds.jsonl").read_bytes())
        (d / "texts_W.jsonl").write_bytes(C.dump(wt))
        fail = sorted(t["id"] for t in wt if t["rung"] == "L10")[:3]
        (d / "audit.jsonl").write_bytes(C.dump([{"id": t["id"], "writer": "W", "audit": "fail" if t["id"] in fail else "pass"} for t in wt]))
        # synthetic stand-ins for stage 3: the same worlds and texts, an S call file and a stage-3 S run
        d3 = tmp / "texts3"
        d3.mkdir()
        for n in ("worlds.jsonl", "texts_W.jsonl"):
            (d3 / n).write_bytes((d / n).read_bytes())
        (d3 / "audit.jsonl").write_bytes(C.dump([{"id": t["id"], "writer": "W", "audit": "pass"} for t in wt]))
        s3calls = [MC.s_call(head, f"S.W.{t['rung']}", t, "W", i) for t in wt for i in range(1, len(t["sentences"]) + 1)]
        (tmp / "calls_s3.jsonl").write_bytes(C.dump(s3calls))
        pins = {"worlds": C.sha256(d3 / "worlds.jsonl"), "texts_W": C.sha256(d3 / "texts_W.jsonl"), "audit": C.sha256(d3 / "audit.jsonl"),
                "calls": C.sha256(tmp / "calls_s3.jsonl")}
        real_pins = dict(S4.S3_PINS)
        S4.S3_PINS.update(pins)
        out = tmp / "calls"
        argv = ["x", a[11], a[9], str(d3 / "texts_W.jsonl"), str(tmp / "calls_s3.jsonl"), str(dry / "worlds.jsonl"), str(d / "texts_W.jsonl"), str(out)]
        code, o1 = inproc(MC.main, argv)
        check("make_calls: exit 0", code, 0)
        summ = json.loads(o1)
        calls_path = out / "calls_s4.jsonl"
        code2, o2 = inproc(MC.main, argv[:-1] + [str(tmp / "calls2")])
        check("make_calls: deterministic", (code2, C.sha256(tmp / "calls2" / "calls_s4.jsonl")), (0, summ["sha256"]))
        cs = rows(calls_path)
        n_sent = sum(len(t["sentences"]) for t in wt)
        n_split = sum(len(SP.split(s["text"])) for t in wt for s in t["sentences"] if len(SP.split(s["text"])) > 1)
        per = Counter(r["block"].split(".")[0] + ("" if r["block"].count(".") < 2 else "." + r["block"].split(".")[1]) for r in cs)
        check("make_calls: S one per sentence, P one per piece of split sentences (new and stage 3), R and R3 40 each, pilot 14",
              (per["S.W"], per["P.W"], per["P.W3"], per["R"], per["R3"], per["pilot"]), (n_sent, n_split, n_split, 40, 40, 14))
        check("make_calls: the ', and ' pairs split into two pieces, the ' - ' pairs not",
              (sum(1 for (_, _, j) in pf if j == 1), sum(1 for t in wt for s in t["sentences"] if " - " in s["text"] and len(SP.split(s["text"])) > 1)),
              (sum(1 for t in wt for s in t["sentences"] if ", and " in s["text"]), 0))
        main_rows = [r for r in cs if r["block"] not in ("pilot",)]
        check("make_calls: one-line grammars, the o0 head, unique ids outside the repeats",
              (all(r["grammar"] == grammar(1) and r["messages"][:-1] == head for r in main_rows),
               len({r["id"] for r in main_rows if r["block"] not in ("R", "R3")}) == sum(1 for r in main_rows if r["block"] not in ("R", "R3"))),
              (True, True))
        check("make_calls: a P call's user message is the piece as [1]", all(
            r["messages"][-1]["content"] == C.user_text([{"text": SP.split(wt_by[r["item"]]["sentences"][r["members"][0] - 1]["text"])[r["piece"] - 1]}])
            for wt_by in [{t["id"]: t for t in wt}] for r in cs if r["block"].startswith("P.W.")), True)
        check("make_calls: R3 rows are stage 3's S calls unchanged (but the block)",
              all({k: v for k, v in r.items() if k != "block"} in [{k: v for k, v in x.items() if k != "block"} for x in s3calls]
                  for r in cs if r["block"] == "R3"), True)
        runner(calls_path, head)
        texts = {("W", t["id"]): t for t in wt} | {("W3", t["id"]): t for t in wt} | {("W2", t["id"]): t for t in rows(a[9])}
        sha = C.sha256(calls_path)
        run3 = tmp / "run3"
        synth(tmp / "calls_s3.jsonl", {("W", t["id"]): t for t in wt}, pf, run3, dropper)
        for r_ in S4.RUNGS:
            S4.S3_PINS[f"S.W.{r_}.1.jsonl"] = C.sha256(run3 / f"S.W.{r_}.1.jsonl")
        runs = {}
        for name, fn in (("perfect", perfect), ("dropper", dropper), ("repeater", repeater), ("blank", blank)):
            runs[name] = tmp / f"run_{name}"
            synth(calls_path, texts, pf, runs[name], fn)
            # R and R3 copies of the S answers (byte-identical repeats)
        for name in runs:
            for b in ("R", "R3"):
                src = runs[name] / f"{b}.1.jsonl"
                rs = rows(src)
                ref = {}
                for p in list(runs[name].glob("S.W.*.1.jsonl")) + ([run3 / f"S.W.{r_}.1.jsonl" for r_ in S4.RUNGS] if b == "R3" else []):
                    for x in rows(p):
                        if x.get("kind") == "answer":
                            ref[x["id"]] = x["tuned"]
                if b == "R3":
                    ref = {}
                    for r_ in S4.RUNGS:
                        for x in rows(run3 / f"S.W.{r_}.1.jsonl"):
                            if x.get("kind") == "answer":
                                ref[x["id"]] = x["tuned"]
                src.write_bytes(C.dump([dict(x, tuned=ref[x["id"]]) if x.get("kind") == "answer" else x for x in rs]))

        def score(run, texts_dir=d, sha_=sha, calls_=calls_path):
            return inproc(SS.main, ["x", a[0], str(texts_dir), str(calls_), sha_, str(run), str(d3), str(run3)])

        code, out_p = score(runs["perfect"])
        check("scorer: exit 0", code, 0)
        check("scorer: deterministic", score(runs["perfect"])[1], out_p)
        res = json.loads(out_p)
        dl = res["new_W"]["decisions"]["lenient"]
        check("perfect reader: S and P read, E1 no difference, the gap did not reproduce, user's decision",
              (dl["E2"], dl["E1"]["result"], dl["reading"]), ({"S": "reads", "P": "reads"}, "no difference shown",
                                                              ["the gap did not reproduce on the new draw; this draw cannot say whether splitting is needed",
                                                               "the user's decision"]))
        check("perfect reader: W.L10+L20 has 157 deciding items; 3 excluded scored apart; repeats identical",
              (dl["cells"]["P"]["W.L10+L20"]["n"], res["new_W"]["excluded_W_worlds"]["lenient.P"]["n"], res["repeat_R"], res["repeat_R3_vs_stage3"]),
              (157, 3, {"n": 40, "identical": 40}, {"n": 40, "identical": 40}))
        check("perfect reader: no strict reversal, no copies", (res["new_W"]["strict_reverses"], res["new_W"]["lenient_only"]["P"]["copies_removed"]),
              ([], 0))
        code, out_d = score(runs["dropper"])
        rd = json.loads(out_d)
        dd = rd["new_W"]["decisions"]["lenient"]
        check("dropper: P helps and reads, S does not read, falsifier 2 not triggered, reading 'facts per call'",
              (dd["E1"]["result"], dd["E2"], dd["falsifier_2"]["hypothesis"], dd["reading"][0]),
              ("helps", {"S": "does not read", "P": "reads"}, "not falsified", "the 1.7B gap on W was the number of facts per call"))
        bc = rd["new_W"]["by_class"]
        check("dropper: on unsplit sentences P equals S (the ' - ' pairs), on fully split ones P is right and S wrong",
              ({k: v["exact"] for k, v in bc["lenient.P"].items() if k.endswith("not split")} ==
               {k: v["exact"] for k, v in bc["lenient.S"].items() if k.endswith("not split")},
               sum(v["exact"] for k, v in bc["lenient.S"].items() if k.endswith("fully split")),
               all(v["exact"] == v["n"] for k, v in bc["lenient.P"].items() if k.endswith("fully split"))), (True, 0, True))
        check("dropper: rules fired, R2 only", {k: v.split("/")[1] != "0" for k, v in rd["new_W"]["by_rule"]["P"].items()},
              {"R1": False, "R2": True, "R3": False, "R4": False, "R5": False, "R6": False})
        rp = rd["replay_stage3_W"]["decisions"]["lenient"]
        check("dropper: the replay (stage 3's S = dropper) decides nothing and shows P above S",
              (rd["replay_stage3_W"]["decides"], rp["E1"]["result"]), ("nothing", "helps"))
        code, out_r = score(runs["repeater"])
        rr = json.loads(out_r)
        check("repeater: lenient reads, strict does not; the verdict's first line says strict would reverse",
              (rr["new_W"]["decisions"]["lenient"]["E2"]["P"], rr["new_W"]["decisions"]["strict"]["E2"]["P"], rr["verdict"][0].startswith("STRICT WOULD REVERSE")),
              ("reads", "does not read", True))
        lo = rr["new_W"]["lenient_only"]["P"]
        check("repeater: items exact only under lenient counted, copies counted",
              (lo["items_exact_only_lenient"] > 0, lo["copies_removed"] > 0, rr["new_W"]["lenient_only"]["S"]["copies_removed"]), (True, True, 0))
        code, out_b = score(runs["blank"])
        rb = json.loads(out_b)["new_W"]["decisions"]["lenient"]
        check("blank: P hurts; since S reads, P cannot read either way -> named reading",
              (rb["E1"]["result"], rb["E2"]["P"], rb["reading"][0], rb["falsifier_2"]["hypothesis"]),
              ("hurts", "does not read", "falsified, and harmful: splitting makes 1.7B worse on W",
               "false (P not above S on fully split sentences)"))
        # the decision table: every combination has a named reading
        combos = {(e1, e2p, e2s): SS.named_reading(e1, e2p, e2s) for e1 in ("helps", "no difference shown", "hurts")
                  for e2p in ("reads", "does not read", "undetermined", "not measurable") for e2s in ("reads", "does not read", "undetermined")}
        check("decision table: all 36 combinations named, none empty", (len(combos), all(r[0] and r[1] for r in combos.values())), (36, True))
        # refusals
        e = tmp / "no_audit"
        e.mkdir()
        for p in d.iterdir():
            if p.name != "audit.jsonl":
                (e / p.name).write_bytes(p.read_bytes())
        check("scorer refuses a missing audit.jsonl", score(runs["perfect"], texts_dir=e)[0], 5)
        check("scorer refuses a call file that is not its pin", score(runs["perfect"], sha_="0" * 64)[0], 3)
        S4.S3_PINS["S.W.L10.1.jsonl"] = "0" * 64
        check("scorer refuses stage 3's S answers that are not their pin", score(runs["perfect"])[0], 3)
        S4.S3_PINS["S.W.L10.1.jsonl"] = C.sha256(run3 / "S.W.L10.1.jsonl")
        broken = tmp / "run_broken"
        broken.mkdir()
        for p in runs["perfect"].iterdir():
            (broken / p.name).write_bytes(p.read_bytes())
        lines = (broken / "P.W.L20.1.jsonl").read_text().splitlines()
        (broken / "P.W.L20.1.jsonl").write_text("\n".join(lines[:1] + lines[2:]) + "\n")
        check("scorer refuses a complete block that lacks a call", score(broken)[0], 6)
        (broken / "P.W.L20.1.jsonl").unlink()
        code, out_x = score(broken)
        check("scorer: P without a complete block is not measured, S scored, no verdict",
              (code, json.loads(out_x)["measured"], "verdict" in json.loads(out_x)), (0, {"S": True, "P": False}, False))
        forged = [dict(r, pieces=r["pieces"] + 1) if r["block"] == "P.W.L10" and r["piece"] == 1 and r["members"][0] == 1 else r for r in cs]
        fp = tmp / "forged.jsonl"
        fp.write_bytes(C.dump(forged))
        check("scorer refuses a call file whose pieces are not the splitter's (exit 7)", score(runs["perfect"], sha_=C.sha256(fp), calls_=fp)[0], 7)
        dropped = [r for r in cs if not (r["block"] == "P.W.L40" and r["piece"] == 2 and r is next(x for x in cs if x["block"] == "P.W.L40" and x["piece"] == 2))]
        fp2 = tmp / "dropped.jsonl"
        fp2.write_bytes(C.dump(dropped))
        check("scorer refuses a split sentence without one of its piece calls (exit 7)", score(runs["perfect"], sha_=C.sha256(fp2), calls_=fp2)[0], 7)
        real_line = SS.line_of
        SS.line_of = lambda x, arm, i, n, lenient: ("closed(s9)", 0) if arm == "P" else real_line(x, arm, i, n, lenient)
        check("scorer refuses P differing from S on an unsplit sentence (exit 7)", score(runs["perfect"])[0], 7)
        SS.line_of = real_line
        S4.S3_PINS.clear()
        S4.S3_PINS.update(real_pins)
    print(f"ALL {COUNT} PASSED")


if __name__ == "__main__":
    main()
