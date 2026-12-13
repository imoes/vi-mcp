"""Tests for qread3 stage 3 (PREREG_qread3_stage3). No model, no network beyond a local mock server.

usage: test_s3.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_WORLDS S2_TEXTS_T S2_TEXTS_W CALLS_QREAD3.jsonl DRY_DIR
DRY_DIR holds make_worlds_s3's output (worlds.jsonl, texts_T.jsonl, prompts.jsonl). The tests write synthetic W texts (two of T's
sentences joined), a call file, synthetic reader runs and an audit into temporary directories. Ends with "ALL n PASSED" or exits at the
first failure."""
import hashlib
import http.server
import json
import re
import subprocess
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
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread3"), str(HERE.parent / "qread2"), str(HERE.parent / "kit37")]
import s3_common as S3  # noqa: E402
import make_worlds_s2 as MW  # noqa: E402
import run_qread2 as R  # noqa: E402
import run_s3 as RS  # noqa: E402
import score_s3 as SS  # noqa: E402
import score_k37 as K37  # noqa: E402
from make_qread3 import grammar  # noqa: E402

C = S3.C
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


def static(pkg, a, dry):
    worlds = rows(dry / "worlds.jsonl")
    check("worlds: 80 per rung, ids unique, prefix s3:", (dict(Counter(w["rung"] for w in worlds)), len({w["id"] for w in worlds}),
                                                          all(w["id"].startswith("s3:") for w in worlds)),
          ({"L10": 80, "L20": 80, "L40": 80}, 240, True))
    check("worlds: fact counts in range", all(C.RUNGS[w["rung"]][1][0] <= len(w["facts"]) <= C.RUNGS[w["rung"]][1][1] for w in worlds), True)
    excl = set()
    for path in a[1:6]:
        excl |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in MW.load(path)}
    s2 = {C.facts_key(w["facts"]) for w in rows(a[6])}
    check("no world repeats V, T, M, N or P", sum(C.facts_key(w["facts"]) in excl for w in worlds), 0)
    check("no world repeats a stage 2 world", sum(C.facts_key(w["facts"]) in s2 for w in worlds), 0)
    check("the draw is seeded: drawn again, the same 240 worlds", C.dump(S3.worlds(pkg, excl | s2)[0]), C.dump(worlds))
    check("the new seed gives other worlds than stage 2's seed", C.dump(C.worlds(pkg, set())[0][:3]) != C.dump(worlds[:3]), True)
    PT = C.PT()
    tup = [[tuple([m.group(1)] + [x.strip() for x in m.group(2).split(",")]) for m in map(C.FACT.match, w["facts"])] for w in worlds[::12]]
    check("gold is the verdict of the facts", all(PT.verdict(pkg, t) == w["gold"] for t, w in zip(tup, worlds[::12])), True)
    ts = {t["id"]: t for t in rows(dry / "texts_T.jsonl")}
    check("T: every text passes its check", sum(C.check_text(w, ts[w["id"]]["sentences"]) is None for w in worlds), 240)
    check("prompts pass the name scan", sum(bool(C.name_scan(p["prompt"])) for p in rows(dry / "prompts.jsonl")), 0)
    # amendment 1: no endless draw
    real = PT.verdict

    def broken(*x, **k):
        raise ModuleNotFoundError("No module named 'clingo'")
    PT.verdict = broken
    try:
        S3.worlds(pkg, set())
        check("amendment 1: a draw where every verdict fails is refused", "no refusal", 3)
    except SystemExit as e:
        check("amendment 1: a draw where every verdict fails is refused", e.code, 3)
    finally:
        PT.verdict = real
    check("amendment 1: s2_common.PT is restored after the draw", C.PT() is PT, True)
    hide = ("import runpy, sys; sys.modules['clingo'] = None; sys.argv = sys.argv[1:]; "
            "runpy.run_path(sys.argv[0], run_name='__main__')")
    r = subprocess.run(PY + ["-c", hide, str(HERE / "make_worlds_s3.py"), *a[:7], str(dry / "never")], capture_output=True, text=True)
    check("amendment 1: make_worlds_s3 refuses without clingo (exit 2), writes nothing",
          (r.returncode, r.stderr.strip(), (dry / "never").exists()), (2, "refused: clingo cannot be imported", False))
    return worlds, ts


def units(calls_qread3):
    ok = True
    for n in range(3, 45):
        ws = S3.windows(n)
        ok &= len(ws) == n and all(Counter(w[p] for w in ws) == Counter(range(n)) for p in range(3))
        ok &= all(Counter(i for w in ws for i in w)[i] == 3 for i in range(n))
    check("windows: n windows; every sentence three times, once at each position (n = 3..44)", ok, True)
    try:
        S3.windows(2)
        check("windows: two sentences refused", False, True)
    except ValueError:
        check("windows: two sentences refused", True, True)
    o = S3.orders()
    check("orders: o0 is stage 2's order; o1, o2 distinct permutations", (o[0], len(set(o)), all(sorted(x) == list(range(5)) for x in o)),
          ((0, 1, 2, 3, 4), 3, True))
    check("orders: seeded", S3.orders(), o)
    old = rows(calls_qread3)
    head = next(r["messages"][:-1] for r in old if r["block"] != "pilot" and r["grammar"])
    h1 = S3.head_in_order(head, o[1])
    check("head in order: o0 keeps the head; o1 keeps system and every pair", (S3.head_in_order(head, o[0]) == head, h1[0] == head[0],
          sorted(json.dumps(h1[i:i + 2]) for i in range(1, 11, 2)) == sorted(json.dumps(head[i:i + 2]) for i in range(1, 11, 2)), h1 != head),
          (True, True, True, True))
    a, b, c = (("x", 1),), (("y", 1),), (("z", 1),)
    check("vote: all equal, two equal (any place), all differ -> fallback",
          [S3.vote(v, f) for v, f in (([a, a, a], 1), ([a, b, a], 1), ([b, a, a], 0), ([a, a, b], 2), ([a, b, c], 1), ([a, b, c], 0))],
          [0, 0, 1, 0, 1, 0])
    check("reading: whitespace and order do not matter; unknown is empty",
          (S3.reading("closed(s1); author(s2,  v)") == S3.reading("author(s2, v); closed(s1)"), S3.reading("unknown"), S3.reading("")),
          (True, (), ()))
    check("reading: a fact twice is not the fact once", S3.reading("closed(s1); closed(s1)") == S3.reading("closed(s1)"), False)
    lines = ["author(s1, v); closed(s1)", "unknown", "line(s2, pos, fam_a, w)"]
    t = S3.assemble(lines)
    check("assemble: lines in order, atoms as the scorer reads them",
          (S3.lines_of(t), K37.atoms_of(t)),
          ({1: lines[0], 2: "unknown", 3: lines[2]}, Counter({"author(s1,v)": 1, "closed(s1)": 1, "line(s2,pos,fam_a,w)": 1})))
    h = S3.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    check("holm", {k: round(v, 6) for k, v in h.items()}, {"a": 0.03, "c": 0.06, "b": 0.06})
    check("cell label: n < 40 undetermined; not measurable first; bars", [SS.cell_label(*x) for x in
          ((30, 35), (35, 35, False), (136, 160), (135, 160), (79, 160), (80, 160))],
          ["undetermined", "not measurable", "reads", "partly", "fails", "partly"])
    check("blocks: 31 in run order, R last", (len(S3.blocks()), S3.blocks()[0], S3.blocks()[-1]), (31, "A.T.L10", "R"))
    return head


def w_texts(worlds, ts):
    """synthetic W: T's sentences joined in pairs (two facts per sentence), so every W text passes the code check"""
    out = []
    for w in worlds:
        s = ts[w["id"]]["sentences"]
        joined = [{"text": s[i]["text"] + " " + s[i + 1]["text"], "facts": s[i]["facts"] + s[i + 1]["facts"]} if i + 1 < len(s) else s[i]
                  for i in range(0, len(s), 2)]
        out.append({"id": w["id"], "rung": w["rung"], "writer": "W", "sentences": joined, "attempts": 1})
    return out


def calls(a, dry, tmp, worlds, head):
    wt = w_texts(worlds, {t["id"]: t for t in rows(dry / "texts_T.jsonl")})
    wmap = {w["id"]: w for w in worlds}
    check("synthetic W texts pass the code check", sum(C.check_text(wmap[t["id"]], t["sentences"]) is None for t in wt), 240)
    (tmp / "texts_W.jsonl").write_bytes(C.dump(wt))
    out = tmp / "calls"
    cmd = PY + [str(HERE / "make_calls_s3.py"), a[9], a[7], a[8], str(dry / "worlds.jsonl"), str(dry / "texts_T.jsonl"), str(tmp / "texts_W.jsonl"),
                str(out)]
    r1 = subprocess.run(cmd, capture_output=True, text=True)
    check("make_calls: exit 0", (r1.returncode, r1.stderr), (0, ""))
    first = (out / "calls_s3.jsonl").read_bytes()
    r2 = subprocess.run(cmd, capture_output=True, text=True)
    check("make_calls: deterministic", (r2.returncode, (out / "calls_s3.jsonl").read_bytes() == first), (0, True))
    bad = subprocess.run(PY + [str(HERE / "make_calls_s3.py"), a[9], a[8], a[8], *cmd[6:]], capture_output=True, text=True)
    check("make_calls: refuses a stage 2 file that is not its pin", bad.returncode, 3)
    cs = rows(out / "calls_s3.jsonl")
    ts = {("T", t["id"]): t for t in rows(dry / "texts_T.jsonl")} | {("W", t["id"]): t for t in wt}
    sent = {wr: sum(len(t["sentences"]) for (w, _), t in ts.items() if w == wr) for wr in ("T", "W")}
    per = Counter(r["block"].split(".")[0] if r["block"] not in ("pilot", "R") else r["block"] for r in cs)
    check("calls per arm: A 480, S = V = C1 = C2 = sentences, R 40, pilot 4 + 10 + 10",
          dict(per), {"pilot": 24, "A": 480, "S": sent["T"] + sent["W"], "V": sent["T"] + sent["W"], "C1": sent["T"] + sent["W"],
                      "C2": sent["T"] + sent["W"], "R": 40})
    check("call ids unique (R repeats A's)", len({r["id"] for r in cs if r["block"] not in ("pilot", "R")}),
          sum(1 for r in cs if r["block"] not in ("pilot", "R")))
    heads = [S3.head_in_order(head, o) for o in S3.orders()]
    ok = Counter()
    for r in cs:
        if r["block"] == "pilot":
            continue
        t = ts[(r["writer"], r["item"])]
        want_head = heads[r.get("order", 0) if r["arm"] == "C" else 0]
        k = {"A": len(t["sentences"]), "S": 1, "C": 1, "V": 3}[r["arm"]]
        ok["head"] += r["messages"][:-1] == want_head
        ok["user"] += r["messages"][-1]["content"] == C.user_text([t["sentences"][i - 1] for i in r["members"]])
        ok["lines"] += r["sentences"] == k == len(r["members"])
        ok["grammar"] += r["grammar"] == grammar(k)
        ok["block"] += r["block"] == "R" or r["block"] == f"{'C' + str(r['order']) if r['arm'] == 'C' else r['arm']}.{r['writer']}.{r['set']}"
    n = sum(1 for r in cs if r["block"] != "pilot")
    check("every call: its head (o0, or o1/o2 for C), its sentences, its line count, grammar and block", dict(ok),
          {"head": n, "user": n, "lines": n, "grammar": n, "block": n})
    v = [r for r in cs if r["block"] != "pilot" and r["arm"] == "V"]
    cover = Counter((r["writer"], r["item"], i, p) for r in v for p, i in enumerate(r["members"]))
    check("V: every sentence once at each of the three positions",
          (len(cover), max(cover.values())), (3 * (sent["T"] + sent["W"]), 1))
    check("pilot: stage 1's four, then 10 S and 10 V calls on spent texts", [r.get("arm", "stage1") for r in cs if r["block"] == "pilot"],
          ["stage1"] * 4 + ["S"] * 10 + ["V"] * 10)
    return out / "calls_s3.jsonl", ts, wt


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


def runner(calls_path, heads):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    cs = rows(calls_path)
    sha = hashlib.sha256(calls_path.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def run(out, mode="main", model="small-test", blocks="A.T.L10,C1.T.L10"):
            sys.argv = ["x", base, str(calls_path), sha, str(tmp / out), FAR, mode, model, "b1", "1", blocks]
            try:
                RS.main()
            except SystemExit as e:
                return e.code
            return 0
        check("runner: unknown block refused", run("z", blocks="A.T.L10,X"), 2)
        check("runner: blocks out of run order refused", run("z", blocks="C1.T.L10,A.T.L10"), 2)
        check("runner: pilot", (run("a", "pilot"), sorted(p.name for p in (tmp / "a").iterdir())), (0, ["pilot.1.jsonl"]))
        Mock.seen.clear()
        check("runner: main, two blocks", (run("a"), sorted(p.name for p in (tmp / "a").iterdir())),
              (0, ["A.T.L10.1.jsonl", "C1.T.L10.1.jsonl", "pilot.1.jsonl"]))
        asked = [d for d in Mock.seen if d["messages"] != R.PROBE]
        want = [r for r in cs if r["block"] in ("A.T.L10", "C1.T.L10")]
        check("runner: every call asked once, with its grammar, no cap, thinking off, temperature 0, no prompt cache",
              (len(asked), all("grammar" in d for d in asked), [k for d in Mock.seen for k in d if "max" in k or "predict" in k],
               {str(d["chat_template_kwargs"]) for d in Mock.seen}, {d["temperature"] for d in Mock.seen}, {d["cache_prompt"] for d in Mock.seen}),
              (len(want), True, [], {"{'enable_thinking': False}"}, {0}, {False}))
        check("runner: C1 calls carry order o1's head", sum(d["messages"][:-1] == heads[1] for d in asked),
              sum(1 for r in cs if r["block"] == "C1.T.L10"))
        Mock.fault = {next(r["messages"][-1]["content"] for r in cs if r["block"] == "C1.T.L10")}
        check("runner: a failed call voids its block, the block before stays complete",
              (run("c"), R.complete(tmp / "c/A.T.L10.1.jsonl"), R.complete(tmp / "c/C1.T.L10.1.jsonl")), (3, True, False))
        Mock.fault = None
        check("runner: started again, the void block from its first call", (run("c"), R.complete(tmp / "c/C1.T.L10.2.jsonl")), (0, True))
    srv.shutdown()


def synth(calls_path, ts, run_dir, reader):
    """a run directory with one complete attempt per block; reader(call, line_number, gold_line) -> the line written"""
    run_dir.mkdir(parents=True)
    by = {}
    for r in rows(calls_path):
        if r["block"] != "pilot":
            by.setdefault(r["block"], []).append(r)
    for b, rs in by.items():
        out = [{"kind": "start", "utc": "x", "pin": {}}]
        for r in rs:
            t = ts[(r["writer"], r["item"])]
            lines = [reader(r, k, "; ".join(t["sentences"][i - 1]["facts"])) for k, i in enumerate(r["members"], 1)]
            out.append({"kind": "answer", "set": r["set"], "id": r["id"], "utc": "x", "waited_s": 0.0, "finish": "stop",
                        "tuned": "Facts:\n" + "".join(f"[{k}] {x}\n" for k, x in enumerate(lines, 1)) + "\nStatements: s1",
                        "usage": {"prompt_tokens": 10, "completion_tokens": 2}, "wall_s": 0.5})
        out.append({"kind": "end", "ok": True, "utc": "x", "pin": {}})
        (run_dir / f"{b}.1.jsonl").write_bytes(C.dump(out))


def perfect(r, k, gold):
    return gold


def noisy(r, k, gold):
    """A perfect. V: position 1 always wrong (the vote still has two). S: the first sentence of every item wrong, C's o1 and o2 right
    there (the vote rescues it). C: sentence 2 the same wrong line in o0, o1 and o2 (unanimous wrong)."""
    first = r["members"][0] if r["arm"] in ("S", "C") else None
    if r["arm"] == "V":
        return "unknown" if k == 1 else gold
    if r["arm"] == "S" and first == 1:
        return "unknown"
    if r["arm"] in ("S", "C") and first == 2:
        return "closed(s9)"
    return gold


def scorer(pkg_path, dry, tmp, calls_path, ts, wt):
    d = tmp / "texts"
    d.mkdir()
    for name in ("worlds.jsonl", "texts_T.jsonl"):
        (d / name).write_bytes((dry / name).read_bytes())
    (d / "texts_W.jsonl").write_bytes(C.dump(wt))
    fail = sorted(t["id"] for t in wt if t["rung"] == "L10")[:5]
    (d / "audit.jsonl").write_bytes(C.dump([{"id": t["id"], "writer": "W", "audit": "fail" if t["id"] in fail else "pass"} for t in wt]))
    sha = C.sha256(calls_path)
    synth(calls_path, ts, tmp / "run_perfect", perfect)
    synth(calls_path, ts, tmp / "run_noisy", noisy)

    def score(*readers, texts=d, sha_=sha):
        r = subprocess.run(PY + [str(HERE / "score_s3.py"), pkg_path, str(texts), str(calls_path), sha_, *readers], capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    code, out1, err = score(f"good={tmp / 'run_perfect'}", f"noisy={tmp / 'run_noisy'}")
    check("scorer: exit 0", (code, err), (0, ""))
    check("scorer: deterministic", score(f"good={tmp / 'run_perfect'}", f"noisy={tmp / 'run_noisy'}")[1] == out1, True)
    res = json.loads(out1)
    g, nz = res["readers"]["good"], res["readers"]["noisy"]
    check("perfect reader: every arm reads, W.L10+L20 has 155 deciding items",
          ({a: x["E2"] for a, x in g["arms"].items()}, g["arms"]["S"]["cells"]["W.L10+L20"]["n"], g["arms"]["V"]["cells"]["T.L40"]["exact"]),
          ({"A": "reads", "S": "reads", "V": "reads", "C": "reads"}, 155, 80))
    check("perfect reader: E1 no difference, E3 undetermined, repeat identical, the excluded W worlds scored apart",
          (set(res["decision"]["good"]["E1"].values()), set(res["decision"]["good"]["E3"].values()), g["repeat"],
           g["arms"]["A"]["excluded_W_worlds"]["n"]),
          ({"no difference shown"}, {"undetermined (fewer than 10 discordant pairs)"}, {"n": 40, "identical": 40}, 5))
    m = g["masking"]["C"]["pooled"]
    check("perfect reader: masking all agree, coverage full, no flips", (m["all_agree"] == m["sentences"] == m["coverage"], m["right_to_wrong_vs_S"],
                                                                      m["harmful"]), (True, 0, False))
    check("noisy reader: A and V read (the vote outvotes position 1), S and C do not",
          {a: x["E2"] for a, x in nz["arms"].items()}, {"A": "reads", "S": "does not read", "V": "reads", "C": "does not read"})
    mv = nz["masking"]["V"]["pooled"]
    check("noisy reader: V members alone: position 1 never right, positions 2 and 3 always",
          (mv["member_0_right"], mv["member_1_right"] == mv["member_2_right"] == mv["sentences"], mv["exactly_two_agree"] == mv["sentences"],
           mv["member_0_items_exact"]), (0, True, True, 0))
    mc = nz["masking"]["C"]["pooled"]
    n_items = mc["items"]
    check("noisy reader: C rescues S's first sentences (wrong to right), sentence 2 unanimous wrong, not harmful",
          (mc["wrong_to_right_vs_S"], mc["unanimous_wrong"], mc["right_to_wrong_vs_S"], mc["harmful"]), (n_items, n_items, 0, False))
    check("noisy reader: E1 S and C hurt against A, V no difference; E3 the window above C",
          (res["decision"]["noisy"]["E1"], res["decision"]["noisy"]["E3"]["the window (V vs C)"]),
          ({"S": "hurts", "V": "no difference shown", "C": "hurts"}, "V above C"))
    check("noisy reader: S's cells as many exact items as items without both errors (0)", nz["arms"]["S"]["cells"]["T.L40"]["exact"], 0)
    # refusals
    for missing in ("audit.jsonl", "worlds.jsonl"):
        e = tmp / f"no_{missing}"
        e.mkdir()
        for p in d.iterdir():
            if p.name != missing:
                (e / p.name).write_bytes(p.read_bytes())
        check(f"scorer refuses a missing {missing}", score(f"good={tmp / 'run_perfect'}", texts=e)[0], 5)
    e = tmp / "lost_w"
    e.mkdir()
    for p in d.iterdir():
        (e / p.name).write_bytes(p.read_bytes())
    (e / "texts_W.jsonl").write_bytes(C.dump(wt[1:]))
    check("scorer refuses W worlds neither written nor failed (no failed_W.jsonl)", score(f"good={tmp / 'run_perfect'}", texts=e)[0], 5)
    (e / "failed_W.jsonl").write_bytes(C.dump([{"id": wt[0]["id"], "rung": wt[0]["rung"], "writer": "W", "why": "format: numbering", "attempts": 3}]))
    code, out2, _ = score(f"good={tmp / 'run_perfect'}", texts=e)
    check("scorer: a failed W world is excluded and counted", (code, json.loads(out2)["exclusions_W"]["reasons"]),
          (0, {"audit fail": 5, "format: numbering": 1}))
    check("scorer refuses a call file that is not its pin", score(f"good={tmp / 'run_perfect'}", sha_="0" * 64)[0], 3)
    check("scorer refuses a missing run directory", score(f"good={tmp / 'nothing'}")[0], 5)
    broken = tmp / "run_broken"
    broken.mkdir()
    for p in (tmp / "run_perfect").iterdir():
        (broken / p.name).write_bytes(p.read_bytes())
    lines = (broken / "S.T.L10.1.jsonl").read_text().splitlines()
    (broken / "S.T.L10.1.jsonl").write_text("\n".join(lines[:1] + lines[2:]) + "\n")
    check("scorer refuses a complete block that lacks a call", score(f"good={broken}")[0], 6)
    (broken / "S.T.L10.1.jsonl").unlink()
    code, out3, _ = score(f"good={broken}")
    r3 = json.loads(out3)["readers"]["good"]
    check("scorer: a block without a complete attempt leaves S and C not measured, A and V scored",
          (code, r3["measured"], sorted(r3["arms"])), (0, {"A": True, "S": False, "V": True, "C": False}, ["A", "V"]))
    # a forged vote: right while no member is right
    real = SS.chosen
    t0 = sorted(t for (w, t) in ts if w == "T")[0]
    SS.chosen = lambda x, arm, i: "; ".join(ts[("T", t0)]["sentences"][i - 1]["facts"])
    tab = {("T", t0): {"V": {i: ["unknown"] * 3 for i in range(1, len(ts[("T", t0)]["sentences"]) + 1)},
                       "S": {i: "unknown" for i in range(1, len(ts[("T", t0)]["sentences"]) + 1)}}}
    worlds = {w["id"]: w for w in rows(dry / "worlds.jsonl")}
    try:
        SS.masking("V", worlds, {"T": {t0: ts[("T", t0)]}, "W": {}}, {"T": {t0}, "W": set()}, tab)
        check("scorer refuses a voted sentence that is right while no member is", "no refusal", 7)
    except SystemExit as ex:
        check("scorer refuses a voted sentence that is right while no member is", ex.code, 7)
    SS.chosen = real


def main():
    a = sys.argv[1:]
    if len(a) != 11:
        sys.exit(__doc__)
    pkg = C.load_pkg(a[0])
    dry = Path(a[10])
    worlds, _ = static(pkg, a, dry)
    head = units(a[9])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        calls_path, ts, wt = calls(a, dry, tmp, worlds, head)
        runner(calls_path, [S3.head_in_order(head, o) for o in S3.orders()])
        scorer(a[0], dry, tmp, calls_path, ts, wt)
    print(f"ALL {COUNT} PASSED")


if __name__ == "__main__":
    main()
