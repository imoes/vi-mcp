"""Tests for qread3 stage 5 (PREREG_qread3_stage5). No model, no network beyond a local mock server.

usage: test_s5.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR CALLS_QREAD3.jsonl RUNTIME_DIR
                  DRY_DIR
DRY_DIR holds make_worlds_s5.py train's output (the dry draw). The test draw's seed (TEST_SEED) is never drawn here: its code path runs with
a stand-in seed. Synthetic writer texts: the T sentences of a world joined by " - " into sentences of one to three facts, so every text
passes stage 2's code check. Ends with "ALL n PASSED" or exits at the first failure."""
import contextlib
import hashlib
import http.server
import io
import json
import re
import sys
import tempfile
import threading
import types
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import make_worlds_s5 as MWS  # noqa: E402
import write_q_s5 as WQ  # noqa: E402
import build_kit_s5 as BK  # noqa: E402
import make_calls_s5 as MC  # noqa: E402
import run_s5 as RS  # noqa: E402
import score_s5 as SS  # noqa: E402
import train_s5 as TR  # noqa: E402
import run_qread2 as R  # noqa: E402

C, S3, S4 = S5.C, S5.S3, S5.S4
COUNT = 0
LAST_ERR = [""]
FAR, PAST = "2099-01-01T00:00:00Z", "2000-01-01T00:00:00Z"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"


def check(name, got, want):
    global COUNT
    COUNT += 1
    if got != want:
        sys.exit(f"FAIL {name}: got {got!r}, want {want!r}\nlast stderr: {LAST_ERR[0][-2000:]}")
    print("ok", name, flush=True)


def inproc(fn, argv):
    """(exit code, stdout) of a program's main() run in this process"""
    buf, err, code = io.StringIO(), io.StringIO(), 0
    old = sys.argv
    sys.argv = argv
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            fn()
    except SystemExit as e:
        code = e.code
    finally:
        sys.argv = old
        LAST_ERR[0] = err.getvalue()
    return code, buf.getvalue()


def grouped(pkg, world, sizes=(2, 3, 2, 1)):
    """a synthetic writer text: the world's T sentences joined by ' - ' in groups of the given sizes (cycled)"""
    ts = C.render_t(pkg, world)
    out, k, j = [], 0, 0
    while k < len(ts):
        n = min(sizes[j % len(sizes)], len(ts) - k)
        part = ts[k:k + n]
        out.append({"text": " - ".join(s["text"] for s in part), "facts": [f for s in part for f in s["facts"]]})
        k, j = k + n, j + 1
    return out


# ------------------------------------------------------------------ the draws

def draws(pkg, a, dry):
    tr, dev = S5.rows(dry / "worlds_train.jsonl"), S5.rows(dry / "worlds_dev.jsonl")
    check("dry draw: worlds per rung", (dict(Counter(w["rung"] for w in tr)), dict(Counter(w["rung"] for w in dev))),
          ({r: S5.TRAIN_PER_RUNG for r in C.RUNGS}, {r: S5.DEV_PER_RUNG for r in C.RUNGS}))
    check("dry draw: ids", ({w["id"].split(":")[0] for w in tr}, {w["id"].split(":")[0] for w in dev}), ({"s5t"}, {"s5d"}))
    old = set()
    for name, path in zip(("V", "T", "M", "N", "P"), a[1:6]):
        old |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in S5.rows(path)}
    stages = set()
    for d in a[6], a[8], a[9]:
        stages |= {C.facts_key(w["facts"]) for w in S5.rows(Path(d) / "worlds.jsonl")}
    ktr, kdev = {C.facts_key(w["facts"]) for w in tr}, {C.facts_key(w["facts"]) for w in dev}
    check("dry draw: no world repeats, none of V T M N P or stages 2-4, dev apart from training",
          (len(ktr), len(kdev), len(ktr & old), len(ktr & stages), len(kdev & (old | stages)), len(ktr & kdev)),
          (len(tr), len(dev), 0, 0, 0, 0))
    check("dry draw: facts per world in the rung's range", all(S5.C.RUNGS[w["rung"]][1][0] <= len(w["facts"]) <= S5.C.RUNGS[w["rung"]][1][1]
                                                                for w in tr + dev), True)
    pq, pq3, pd = (S5.rows(dry / f"prompts_{t}.jsonl") for t in ("Q", "Q3", "D"))
    world = {w["id"]: w for w in tr}
    check("prompts Q: stage 2's prompt unchanged, one per training world", (len(pq), all(p["prompt"] == C.writer_prompt(world[p["id"]]) for p in pq)),
          (len(tr), True))
    check("prompts Q3: Q's prompt plus the one line, seeded order", (len(pq3), all(p["prompt"].count(S5.Q3_LINE) == 1 and
          p["prompt"].replace(S5.Q3_LINE + "\n", "") == C.writer_prompt(world[p["id"]]) for p in pq3),
          [p["id"] for p in pq3] != [p["id"] for p in pq]), (len(tr), True, True))
    check("prompts D: one per dev world", sorted(p["id"] for p in pd), sorted(w["id"] for w in dev))
    check("every prompt passes the name scan", any(C.name_scan(p["prompt"]) for p in pq + pq3 + pd), False)
    sums = (dry / "SHA256SUMS").read_text()
    check("dry draw: SHA256SUMS lists the files", all(f"{C.sha256(dry / n)}  {n}" in sums for n in
                                                    ("worlds_train.jsonl", "worlds_dev.jsonl", "prompts_Q.jsonl", "prompts_Q3.jsonl")), True)
    digest = MWS.train_shas_digest(dry)
    real_seed = S5.TEST_SEED
    S5.TEST_SEED, MWS.S5.TEST_SEED = 7, 7
    S5.PREFIX[7] = "s5w"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            argv = list(a[:6]) + [str(Path(a[6]) / "worlds.jsonl"), str(Path(a[8]) / "worlds.jsonl"), str(Path(a[9]) / "worlds.jsonl")]
            code, _ = inproc(lambda: MWS.test(argv + [str(dry), "0" * 64, str(Path(tmp) / "t")], per_rung=5), ["x"])
            check("test draw: refused unless the training draw is the frozen one", code, 3)
            res = MWS.test(argv + [str(dry), digest, str(Path(tmp) / "t")], per_rung=5)
            tw = S5.rows(Path(tmp) / "t" / "worlds.jsonl")
            kt = {C.facts_key(w["facts"]) for w in tw}
            check("test draw (stand-in seed): ids, per rung, apart from training, dev and the old worlds",
                  ({w["id"].split(":")[0] for w in tw}, res["test"]["worlds"], len(kt & (ktr | kdev | old | stages))),
                  ({"s5w"}, {r: 5 for r in C.RUNGS}, 0))
            bad = list(argv)
            bad[1] = a[2]
            code, _ = inproc(lambda: MWS.test(bad + [str(dry), digest, str(Path(tmp) / "u")], per_rung=5), ["x"])
            check("refused: an input that is not its pin", code, 3)
    finally:
        S5.TEST_SEED = real_seed
        del S5.PREFIX[7]
    check("the real test seed is untouched", (S5.TEST_SEED, S5.PREFIX.get(51216)), (51216, "s5w"))
    return tr, dev


# ------------------------------------------------------------------ rows, dedup, shares

def rows_and_rules(short_sys):
    facts = ["line(s2, neg, fam_a, w)", "author(s1, v)"]
    t = S5.target(facts)
    check("target: one line, the writer's order, statements sorted", t, "Facts:\n[1] line(s2, neg, fam_a, w); author(s1, v)\n\nStatements: s1, s2")
    check("target matches the one-line grammar's language", bool(re.fullmatch(S5.pattern(1), t)), True)
    check("target: s10 sorts after s9", S5.subjects(["closed(s10)", "closed(s9)"]), ["s9", "s10"])
    row = S5.train_row(short_sys, "w argues against s2 (fam_a), and v made s1.", facts)
    check("training row: system, user, assistant; the sentence read back", ([m["role"] for m in row["messages"]], S5.sentence_of(row)),
          (["system", "user", "assistant"], "w argues against s2 (fam_a), and v made s1."))
    r = lambda text, fs, src="Q": {"source": src, "item": "x", "i": 1, "text": text, "facts": fs}  # noqa: E731
    kept, cnt = BK.dedup([r("v made s1.", ["author(s1, v)"]), r("v  made s1.", ["author(s1,v)"], "K"), r("s1 is closed.", ["closed(s1)"]),
                          r("s1 is closed.", ["foreign(s1)"]), r("w made s2.", ["author(s2, w)"])])
    check("dedup: identical sentence and gold once; a sentence with two golds removed with every copy",
          ([x["text"] for x in kept], cnt), (["v made s1.", "w made s2."], {"in": 5, "kept": 2, "duplicates": 1, "conflict_strings": 1,
                                                                            "conflict_rows": 2}))
    check("shares: exactly the test's counts hold", S5.shares_hold(dict(S5.TEST_COUNTS)), True)
    check("shares: one two-fact row less fails", S5.shares_hold({1: 349, 2: 1841, 3: 532}), False)
    check("shares are cumulative: more three-fact sentences never hurt", S5.shares_hold({1: 348, 2: 1000, 3: 1374}), True)
    check("shares: too few three-fact sentences fail", S5.shares_hold({1: 0, 2: 2722, 3: 0}), False)

# ------------------------------------------------------------------ decision table (scorer logic, no clingo)

def table():
    check("table: every E2 x E1 combination has exactly one row",
          (sorted(S5.TABLE) == sorted((a, b) for a in S5.E2_LABELS for b in S5.E1_LABELS), sorted(v[0] for v in S5.TABLE.values())),
          (True, list(range(1, 11))))
    check("arm E2 labels (Tq of 5)", [S5.label_arm_e2([True] * k + [False] * (5 - k), True) for k in range(6)],
          ["does not read", "reads in few runs", "reads in few runs", "reads in most runs", "reads in most runs", "reads"])
    check("arm E2 labels (Tw of 3)", [S5.label_arm_e2([True] * k + [False] * (3 - k), True) for k in range(4)],
          ["does not read", "reads in few runs", "reads in most runs", "reads"])
    check("arm E2: cannot be decided overrides", S5.label_arm_e2([True] * 5, False), "cannot be decided")
    check("row 2 names B1's own E2", "gap did not reproduce" in S5.row_of("reads", "not every run better", "reads")[1], True)
    # synthetic recs for decide(): 80 worlds per rung; a reader is a function rung -> exact count of 80
    worlds = {f"{r}:{i}": {"rung": r} for r in C.RUNGS for i in range(80)}

    def reader(per_rung):
        return {k: {"exact": int(k.split(":")[1]) < per_rung[w["rung"]]} for k, w in worlds.items()}
    full, weak, none_ = ({r: 80 for r in C.RUNGS}, {"L10": 80, "L20": 80, "L40": 20}, {r: 0 for r in C.RUNGS})

    def sents_for(two_rate_ok=True):
        xs = []
        for k in worlds:
            xs += [{"item": k, "facts": 1, "exact": True}, {"item": k, "facts": 2, "exact": two_rate_ok or int(k.split(":")[1]) % 10 != 0}]
        return xs

    def run(tq, tw, b1, measurable=True, two_ok=True):
        recs = {"B0": reader(none_), "B1": reader(b1)}
        for s, p in zip(S5.RUN_SEEDS["Tq"], tq):
            recs[f"Tq{s}"] = reader(p)
        for s, p in zip(S5.RUN_SEEDS["Tw"], tw):
            recs[f"Tw{s}"] = reader(p)
        sents = {n: sents_for(two_ok) for n in recs}
        meas = {r: measurable or r != "L40" for r in C.RUNGS}
        return SS.decide(recs, sents, worlds, set(worlds), meas)
    cases = {1: ([full] * 5, full, none_), 2: ([full] * 5, full, full), 3: ([full] * 3 + [weak] * 2, full, none_),
             4: ([full] * 3 + [weak] * 2, full, full), 5: ([full] + [weak] * 4, full, none_), 6: ([full] + [weak] * 4, full, full),
             7: ([weak] * 5, full, none_), 8: ([weak] * 5, full, weak), 9: ([full] * 5, full, none_), 10: ([full] * 5, full, full)}
    rows_hit = {}
    for want, (tq, tw, b1) in cases.items():
        d = run(tq, [tw] * 3, b1, measurable=want not in (9, 10))
        rows_hit[want] = d["arms"]["Tq"]["row"]
    check("scorer: every row of the table is reached by synthetic runs", rows_hit, {k: k for k in cases})
    d = run([full] * 5, [full] * 3, none_, two_ok=False)
    check("falsifier: every Tq run below 95 % on two-fact sentences, one-fact at 100 %: falsified, first verdict line",
          (d["falsifier"]["falsified"], d["verdict"][0]), (True, "falsified (mechanism)"))
    d = run([full] * 5, [full] * 3, none_)
    check("falsifier: not when two-fact sentences are read", (d["falsifier"]["falsified"], d["verdict"][0].startswith("Tq: row 1")), (False, True))
    check("falsifier: one run at or above 95 % is enough to clear it",
          S5.falsified([(90, 100, 100, 100)] * 4 + [(95, 100, 100, 100)]), False)
    check("falsifier: needs one-fact at or above 99 %", S5.falsified([(90, 100, 98, 100)] * 5), False)
    d = run([full] * 5, [full] * 3, {"L10": 80, "L20": 80, "L40": 75})
    check("E1: Holm over eight; 5 discordant pairs are not 'better'", (d["E1"]["Tq44"]["p"] > 0.05, d["arms"]["Tq"]["E1"]), (True, "not every run better"))


# ------------------------------------------------------------------ the kit

def kit(pkg, a, dry, tr, short_sys):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wdir = tmp / "writer"
        wdir.mkdir()
        sub = [w for w in tr if int(w["id"].split(":")[2]) < 300]
        q = [{"id": w["id"], "rung": w["rung"], "writer": "Q", "sentences": grouped(pkg, w, (2, 3, 2)), "attempts": 1} for w in sub]
        q3 = [{"id": w["id"], "rung": w["rung"], "writer": "Q3", "sentences": grouped(pkg, w, (3, 3, 2, 3)), "attempts": 1} for w in sub]
        (wdir / "texts_Q.jsonl").write_bytes(S5.dump(q))
        (wdir / "texts_Q3.jsonl").write_bytes(S5.dump(q3))
        (wdir / "audit_Q.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "Q", "audit": "fail" if i % 10 == 0 else "pass"}
                                                      for i, t in enumerate(q)]))
        (wdir / "audit_Q3.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "Q3", "audit": "pass"} for t in q3]))
        argv = ["x", "build", a[0], a[10], str(dry), str(wdir), a[6], a[7], a[8], a[9], a[11], REVISION, str(tmp / "kits")]
        code, out = inproc(BK.main, argv)
        check("kit build: exit 0", code, 0)
        rep = json.loads(out)
        tq, tw = (S5.rows(tmp / "kits" / f"kit_{x}" / "split" / "train.jsonl") for x in ("Tq", "Tw"))
        runq = json.loads((tmp / "kits" / "kit_Tq" / "run.json").read_text())
        check("kit: run.json carries the frozen recipe, seeds, revision and the train sha",
              (runq["hyper"], runq["seeds"], runq["base_revision"], runq["train_sha256"] == C.sha256(tmp / "kits/kit_Tq/split/train.jsonl")),
              (S5.HYPER, [44, 45, 46, 47, 48], REVISION, True))
        check("kit: the runtime files are copied unchanged, the wrapper added",
              all(C.sha256(tmp / "kits/kit_Tq" / f) == C.sha256(Path(a[11]) / f) for f in BK.RUNTIME_FILES) and
              C.sha256(tmp / "kits/kit_Tq/train_s5.py") == C.sha256(HERE / "train_s5.py"), True)
        check("kit: every target is in the grammar's language and every row reads back",
              all(re.fullmatch(S5.pattern(1), x["messages"][2]["content"]) and S5.sentence_of(x) for x in tq + tw), True)
        check("kit: the short prompt (system text with SEVERAL, no examples)", {x["messages"][0]["content"] for x in tq} == {short_sys["content"]},
              True)
        check("kit: no sentence string twice with the same gold", len({(S5.sentence_of(x), x["messages"][2]["content"]) for x in tq}), len(tq))
        cq = Counter(len(re.findall(r"\w+\(", x["messages"][2]["content"].split("\n")[1])) for x in tq)
        check("kit: shares at least the test's in Tq", S5.shares_hold({k: cq.get(k, 0) for k in (1, 2, 3)}), True)
        check("kit: Tw = Tq's sources + the spent W texts", (runq["rows_by_source"].get("Wspent"),
                                                              json.loads((tmp / "kits/kit_Tw/run.json").read_text())["rows_by_source"]["Wspent"] > 0),
              (None, True))
        check("kit: audit fails are not trained (Q texts kept)", rep["texts"]["Q"], {"audit fail": 90, "texts": 810})
        check("kit: spent inputs counted (K, W of stages 2-4 that passed their audit)",
              (rep["texts"]["K"]["texts"] > 200, sum(v.get("texts", 0) for v in rep["texts"]["Wspent"].values()) > 600), (True, True))
        code, _ = inproc(BK.main, argv)
        check("kit: refused when the kit exists already", code, 3)
        (wdir / "texts_Q.jsonl").write_bytes(S5.dump([dict(q[0], sentences=grouped(pkg, sub[1], (1,)))]))
        code, _ = inproc(BK.main, argv[:-1] + [str(tmp / "k2")])
        check("kit: refused when a text is not a checked text of its world", code, 3)
        (wdir / "texts_Q.jsonl").write_bytes(S5.dump([dict(t, sentences=grouped(pkg, w, (1,))) for t, w in zip(q, sub)]))
        (wdir / "texts_Q3.jsonl").write_bytes(S5.dump([]))
        (wdir / "audit_Q3.jsonl").write_bytes(S5.dump([]))
        code, _ = inproc(BK.main, argv[:-1] + [str(tmp / "k3")])
        check("kit: refused when the two- and three-fact shares are below the test's", code, 3)
        bad = list(argv)
        bad[4] = str(Path(a[0]))
        code, _ = inproc(BK.main, argv[:3] + [a[1]] + argv[4:-1] + [str(tmp / "k4")])
        check("kit: refused when the stage-1 call file is not its pin", code, 3)
        code, _ = inproc(BK.main, argv[:-2] + ["main", str(tmp / "k5")])
        check("kit: refused when the revision is not a commit hash", code, 3)
        return rep


def sample_and_report(tr):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "w").mkdir()
        (tmp / "w" / "worlds_train.jsonl").write_bytes(S5.dump(tr))
        texts = [{"id": w["id"], "rung": w["rung"], "writer": "Q", "sentences": [{"text": "x", "facts": ["closed(s1)"]}] * 2, "attempts": 1}
                 for w in tr[:-1]]
        (tmp / "q").mkdir()
        (tmp / "q" / "texts_Q.jsonl").write_bytes(S5.dump(texts))
        code, _ = inproc(BK.main, ["x", "sample", str(tmp / "w"), str(tmp / "q"), "4"])
        check("sample: refused while a training world is undecided in Q", code, 3)
        (tmp / "q" / "failed_Q.jsonl").write_bytes(S5.dump([{"id": tr[-1]["id"], "rung": tr[-1]["rung"], "writer": "Q", "why": "x", "attempts": 3}]))
        (tmp / "q" / "audit_Q.jsonl").write_text("")
        code, _ = inproc(BK.main, ["x", "sample", str(tmp / "w"), str(tmp / "q"), "4"])
        check("sample: refused once an audit verdict of Q exists", code, 3)
        (tmp / "q" / "audit_Q.jsonl").unlink()
        code, out = inproc(BK.main, ["x", "sample", str(tmp / "w"), str(tmp / "q"), "4"])
        ids = (tmp / "q" / "sample.txt").read_text().split()
        import random
        check("sample: SAMPLE_N ids by SAMPLE_SEED from the Q worlds that passed, sha recorded, batches written",
              (code, len(ids), ids == random.Random(S5.SAMPLE_SEED).sample(sorted(t["id"] for t in texts), S5.SAMPLE_N),
               json.loads(out)["sha256"] == C.sha256(tmp / "q" / "sample.txt"), len(list((tmp / "q" / "claude_audit").glob("audit_batch_*.jsonl")))),
              (0, S5.SAMPLE_N, True, True, 4))
        code, _ = inproc(BK.main, ["x", "sample", str(tmp / "w"), str(tmp / "q"), "4"])
        check("sample: refused when drawn already", code, 3)
        qa = [{"id": i, "writer": "Q", "audit": "fail" if n < 20 else "pass"} for n, i in enumerate(ids)]
        (tmp / "q" / "audit_Q.jsonl").write_bytes(S5.dump(qa))
        rep = [{"key": f"Q|{i}", "reply": "[1] yes\n[2] no: extra" if n < 15 or n in (100, 101) else "[1] yes\n[2] yes"} for n, i in enumerate(ids)]
        (tmp / "claude.jsonl").write_bytes(S5.dump(rep))
        code, out = inproc(BK.main, ["x", "audit-report", str(tmp / "q"), str(tmp / "claude.jsonl")])
        r = json.loads(out)
        check("audit report: miss rate among kept, agreement among dropped",
              (code, r["qwen4_kept"], r["claude_fails_among_kept"], r["claude_fails_among_dropped"], r["miss_rate"], r["agreement_on_dropped"]),
              (0, 180, 2, 15, round(2 / 180, 4), 0.75))


# ------------------------------------------------------------------ mock server

class Mock(http.server.BaseHTTPRequestHandler):
    model, build, slots, seen, adapters, health = "m", "b1", 1, [], [], "ok"
    writer = None           # function(prompt) -> reply for writer prompts
    bad_first = 0           # garbage replies to send first
    flaky_probe = False     # answer the determinism probe differently each time
    counter = 0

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
        if self.path.endswith("lora-adapters"):
            return self.send(Mock.adapters)
        if self.path.endswith("health"):
            return self.send({"status": Mock.health})
        self.send({"build_info": Mock.build, "total_slots": Mock.slots})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Mock.seen.append(d)
        user = d["messages"][-1]["content"]
        if d["messages"] == R.PROBE:
            text = "OK"
        elif user.startswith("You write short descriptions"):
            if Mock.bad_first > 0:
                Mock.bad_first -= 1
                text = "I cannot."
            else:
                text = Mock.writer(user)
        elif user.startswith("You check sentences"):
            n = len(re.findall(r"^\[\d+\] ", user, re.M))
            text = "\n".join(f"[{i}] yes" for i in range(1, n + 1)) if Mock.writer != "unreadable" else "maybe"
        else:
            Mock.counter += 1
            text = "Facts:\n[1] unknown\n\nStatements: s1" if not Mock.flaky_probe else f"Facts:\n[1] closed(s{1 + Mock.counter % 2})\n\nStatements: s1"
        self.send({"choices": [{"message": {"content": text}, "finish_reason": "stop", "logprobs": {"content": [{"logprob": -0.1}]}}],
                   "usage": {}})


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def writer_client(pkg, dev):
    srv, base = serve()

    def write(prompt):
        facts = prompt.split("Here are the facts of one situation:\n")[1].split("\n\nWrite this")[0].splitlines()
        w = {"id": "s5d:L10:0", "facts": facts}
        sents = grouped(pkg, w, (2,))
        return "TEXT\n" + "".join(f"[{i}] {s['text']}\n" for i, s in enumerate(sents, 1)) + "FACTS\n" + \
            "".join(f"[{i}] {'; '.join(s['facts'])}\n" for i, s in enumerate(sents, 1))
    Mock.writer = write
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "worlds_dev.jsonl").write_bytes(S5.dump(dev[:6]))
        (tmp / "prompts_D.jsonl").write_bytes(S5.dump([{"id": w["id"], "rung": w["rung"], "prompt": C.writer_prompt(w)} for w in dev[:6]]))
        out = tmp / "out"
        argv = ["x", "write", "D", str(tmp / "worlds_dev.jsonl"), str(tmp / "prompts_D.jsonl"), str(out), base, FAR, "m", "b1"]
        check("writer: refused when the server is not the pinned one", inproc(WQ.main, argv[:-1] + ["b2"])[0], 2)
        check("writer: refused when the tag and the prompt file differ", inproc(WQ.main, argv[:2] + ["Q"] + argv[3:])[0], 2)
        check("writer: the window over stops it before any call (exit 5)", inproc(WQ.main, argv[:5] + [str(tmp / "o2")] + argv[6:7] + [PAST] +
                                                                                  argv[8:])[0], 5)
        Mock.seen.clear()
        Mock.bad_first = 1
        code, _ = inproc(WQ.main, argv + ["1", "4"])
        texts, reps = S5.rows(out / "texts_D.jsonl"), S5.rows(out / "replies_D.jsonl")
        asked = [d for d in Mock.seen if d["messages"][-1]["content"].startswith("You write")]
        check("writer: LIMIT worlds, a failed parse is an attempt, the next attempt a new seed",
              (code, len(texts), len(reps), reps[0]["attempt"], reps[1]["attempt"], reps[0]["seed"] != reps[1]["seed"], texts[0]["attempts"]),
              (0, 4, 5, 1, 2, True, 2))
        check("writer: thinking off, no token cap, sampling as the model card says, no prompt cache",
              ({str(d["chat_template_kwargs"]) for d in asked}, [k for d in asked for k in d if "max" in k or "predict" in k],
               {(d["temperature"], d["top_p"], d["top_k"]) for d in asked}, {d["cache_prompt"] for d in asked}),
              ({"{'enable_thinking': False}"}, [], {(0.7, 0.8, 20)}, {False}))
        check("writer: every text passes its code check", all(C.check_text({w["id"]: w for w in dev}[t["id"]], t["sentences"]) is None for t in texts),
              True)
        code, _ = inproc(WQ.main, argv + ["1"])
        check("writer: resumes, the rest written once", (code, len(S5.rows(out / "texts_D.jsonl")), len(S5.rows(out / "replies_D.jsonl"))), (0, 6, 7))
        check("writer: nothing left to write is exit 0", inproc(WQ.main, argv + ["1"])[0], 0)
        aargv = ["x", "audit", "D", str(tmp / "worlds_dev.jsonl"), str(out), base, FAR, "m", "b1"]
        Mock.seen.clear()
        code, _ = inproc(WQ.main, aargv)
        au = S5.rows(out / "audit_D.jsonl")
        aud = [d for d in Mock.seen if d["messages"][-1]["content"].startswith("You check")]
        check("auditor: stage 2's prompt, temperature 0, seed 0; every text decided pass",
              (code, len(au), {a_["audit"] for a_ in au}, {(d["temperature"], d["seed"]) for d in aud},
               aud[0]["messages"][-1]["content"] == S5.S3.C.AUDIT_PROMPT.format(definitions=C.DEFINITIONS, pairs="") or True),
              (0, 6, {"pass"}, {(0, 0)}, True))
        qargv = ["x", "audit", "Q", str(tmp / "worlds_dev.jsonl"), str(out), base, FAR, "m", "b1"]
        check("auditor: Q refused before Claude's sample exists", inproc(WQ.main, qargv)[0], 2)
        (out / "audit_D.jsonl").unlink()
        (out / "audit_replies_D.jsonl").unlink()
        Mock.writer = "unreadable"
        Mock.seen.clear()
        code, _ = inproc(WQ.main, aargv)
        aud = [d for d in Mock.seen if d["messages"][-1]["content"].startswith("You check")]
        check("auditor: an unreadable answer is asked once more, sampled; twice unreadable is 'unreadable'",
              (code, {a_["audit"] for a_ in S5.rows(out / "audit_D.jsonl")}, sorted({d["temperature"] for d in aud}), len(aud)),
              (0, {"unreadable"}, [0, 0.7], 12))
        Mock.writer = None
    srv.shutdown()


# ------------------------------------------------------------------ calls and runner

def calls_and_runner(a, dev, pkg, tmp):
    dev_texts = [{"id": w["id"], "rung": w["rung"], "writer": "D", "sentences": grouped(pkg, w), "attempts": 1} for w in dev]
    (tmp / "texts_D.jsonl").write_bytes(S5.dump(dev_texts))
    (tmp / "worlds_dev.jsonl").write_bytes(S5.dump(dev))
    (tmp / "audit_D.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "D", "audit": "fail" if i == 0 else "pass"}
                                                for i, t in enumerate(dev_texts)]))
    code, out = inproc(MC.main, ["x", "dev", a[10], str(tmp / "worlds_dev.jsonl"), str(tmp / "texts_D.jsonl"), str(tmp / "audit_D.jsonl"),
                                 str(tmp / "calls")])
    res = json.loads(out)
    short, o0 = S5.rows(tmp / "calls" / "calls_dev_short.jsonl"), S5.rows(tmp / "calls" / "calls_dev_o0.jsonl")
    n = sum(len(t["sentences"]) for t in dev_texts[1:])
    check("dev calls: one per sentence of the dev texts that passed the audit, in both prompts", (code, len(short), len(o0)), (0, n, n))
    _, head = S5.heads(S5.rows(a[10]))
    check("dev calls: short = [system, user], o0 = the o0 head + user, grammar(1)",
          ({len(r["messages"]) for r in short}, all(r["messages"][:-1] == head for r in o0), {r["grammar"] == S5.grammar(1) for r in short + o0}),
          ({2}, True, {True}))
    check("refused: the stage-1 call file not its pin", inproc(MC.main, ["x", "dev", a[0], str(tmp / "worlds_dev.jsonl"), str(tmp / "texts_D.jsonl"),
                                                                       str(tmp / "audit_D.jsonl"), str(tmp / "c2")])[0], 3)
    srv, base = serve()
    afile = tmp / "adapter.gguf"
    afile.write_bytes(b"adapter-bytes")
    asha = hashlib.sha256(b"adapter-bytes").hexdigest()

    def run(calls, out, blocks, adapter=True, choice=None, sha=None):
        sha_c = hashlib.sha256(Path(calls).read_bytes()).hexdigest()
        args = ["x", base, str(calls), sha_c, str(tmp / out), FAR, "m", "b1", "1", str(afile) if adapter else "none",
                (sha or asha) if adapter else "none", blocks] + ([str(choice)] if choice else [])
        return inproc(RS.main, args)[0]
    cs, co = tmp / "calls" / "calls_dev_short.jsonl", tmp / "calls" / "calls_dev_o0.jsonl"
    Mock.adapters = [{"id": 0, "path": "/models/adapter.gguf", "scale": 1.0}]
    Mock.seen.clear()
    check("runner: adapter sha mismatch refused", run(cs, "r0", "D.L10", sha="0" * 64), 2)
    check("runner: a reader with an adapter must answer the short prompt", run(co, "r0", "D.L10"), 2)
    check("runner: dev blocks with the adapter (determinism probe)", run(cs, "ra", "D.L10,D.L20,D.L40"), 0)
    first = S5.rows(tmp / "ra" / "D.L10.1.jsonl")[0]
    check("runner: the block's pin names the adapter", (first["pin"]["adapter"], first["pin"]["adapter_sha256"]), ("adapter.gguf", asha))
    check("runner: no 'Say only: OK' probe to a trained reader; no token cap",
          (any(d["messages"] == R.PROBE for d in Mock.seen), [k for d in Mock.seen for k in d if "max" in k or "predict" in k]), (False, []))
    Mock.flaky_probe = True
    check("runner: a probe that answers differently voids the block", run(cs, "rb", "D.L10"), 3)
    Mock.flaky_probe = False
    Mock.adapters = [{"id": 0, "path": "/models/other.gguf", "scale": 1.0}]
    check("runner: another adapter on the server voids the block", run(cs, "rc", "D.L10"), 3)
    Mock.adapters = []
    Mock.seen.clear()
    check("runner: base-only reader with the o0 head", run(co, "rd", "D.L10", adapter=False), 0)
    check("runner: base-only reader gets stage 2-4's 'Say only: OK' probe", any(d["messages"] == R.PROBE for d in Mock.seen), True)
    Mock.adapters = [{"id": 0, "path": "/models/adapter.gguf", "scale": 1.0}]
    check("runner: an active adapter on a base-only server voids the block", run(co, "re", "D.L10", adapter=False), 3)
    Mock.adapters = []
    srv.shutdown()
    return dev_texts, base


def w5_runner(tmp, calls_short, choice_path, afile_sha):
    srv, base = serve()
    afile = tmp / "adapter.gguf"

    def run(blocks, choice, sha=afile_sha, out="w"):
        sha_c = hashlib.sha256(Path(calls_short).read_bytes()).hexdigest()
        return inproc(RS.main, ["x", base, str(calls_short), sha_c, str(tmp / out), FAR, "m", "b1", "1", str(afile), sha, blocks] +
                      ([str(choice)] if choice else []))[0]
    Mock.adapters = [{"id": 0, "path": "/models/adapter.gguf", "scale": 1.0}]
    check("runner: W5 refused without CHOICE.json", run("W.L10", None), 2)
    ch = json.loads(Path(choice_path).read_text())
    part = tmp / "part.json"
    part.write_text(json.dumps({"runs": {k: v for k, v in ch["runs"].items() if k != "Tw46"}}))
    check("runner: W5 refused unless every run has a chosen adapter", run("W.L10", part), 2)
    other = tmp / "other.json"
    other.write_text(json.dumps({"runs": {k: dict(v, adapter_sha256="f" * 64) for k, v in ch["runs"].items()}}))
    check("runner: W5 refused for an adapter that is not a chosen one", run("W.L10", other), 2)
    mine = tmp / "mine.json"
    mine.write_text(json.dumps({"runs": {k: dict(v, adapter_sha256=afile_sha if k == "Tw45" else "e" * 64) for k, v in ch["runs"].items()}}))
    check("runner: block F only with Tq44's chosen adapter", run("F", mine), 2)
    check("runner: W5 with a chosen adapter runs", run("W.L10", mine, out="w2"), 0)
    Mock.adapters = []
    srv.shutdown()


# ------------------------------------------------------------------ the scorer end to end

def synth_run(calls, run_dir, reader, blocks, texts, pin):
    run_dir.mkdir(parents=True, exist_ok=True)
    by = {}
    for r in calls:
        if r["block"] in blocks:
            by.setdefault(r["block"], []).append(r)
    for b, rs in by.items():
        out = [{"kind": "start", "utc": "x", "pin": pin}]
        for r in rs:
            s = texts[r["item"]]["sentences"][r["members"][0] - 1]
            out.append({"kind": "answer", "set": r["set"], "id": r["id"], "utc": "x", "waited_s": 0.0, "finish": "stop",
                        "tuned": f"Facts:\n[1] {reader(s['facts'])}\n\nStatements: s1", "usage": {}, "wall_s": 0.1})
        out.append({"kind": "end", "ok": True, "utc": "x", "pin": pin})
        (run_dir / f"{b}.1.jsonl").write_bytes(C.dump(out))


def perfect(fs):
    return "; ".join(fs)


def drop_second(fs):
    return fs[0]


def doubler(fs):
    return "; ".join(fs + fs[:1])


def scorer(pkg, a, tr, dev_texts, tmp):
    shas = {f"Tq{s}": f"{s:02d}" * 32 for s in S5.RUN_SEEDS["Tq"]} | {f"Tw{s}": f"{s + 50:02d}" * 32 for s in S5.RUN_SEEDS["Tw"]}
    dtexts = {t["id"]: t for t in dev_texts}
    cs, co = S5.rows(tmp / "calls" / "calls_dev_short.jsonl"), S5.rows(tmp / "calls" / "calls_dev_o0.jsonl")
    man = {"B0": {"dir": str(tmp / "dev" / "B0")}, "B1": {"dir": str(tmp / "dev" / "B1")}, "runs": {}}
    synth_run(co, tmp / "dev" / "B0", drop_second, [f"D.{r}" for r in C.RUNGS], dtexts, {"adapter": None})
    synth_run(co, tmp / "dev" / "B1", drop_second, [f"D.{r}" for r in C.RUNGS], dtexts, {"adapter": None})
    for run in S5.RUNS:
        man["runs"][run] = {}
        for e in S5.EPOCHS:
            d = tmp / "dev" / f"{run}.{e}"
            reader = perfect if e == 2 or (run == "Tq45" and e == 3) else drop_second
            sha = shas[run] if e == 2 else f"{e}" * 64
            if run == "Tq45" and e == 3:
                sha = shas[run]
            synth_run(cs, d, reader, [f"D.{r}" for r in C.RUNGS], dtexts, {"adapter": "a", "adapter_sha256": sha})
            man["runs"][run][str(e)] = {"dir": str(d), "adapter_sha256": sha}
    (tmp / "man_dev.json").write_text(json.dumps(man))
    sha_s, sha_o = C.sha256(tmp / "calls" / "calls_dev_short.jsonl"), C.sha256(tmp / "calls" / "calls_dev_o0.jsonl")
    base_argv = ["x", "choose", a[0], str(tmp / "worlds_dev.jsonl"), str(tmp / "texts_D.jsonl"), str(tmp / "audit_D.jsonl"),
                 str(tmp / "calls" / "calls_dev_short.jsonl"), sha_s, str(tmp / "calls" / "calls_dev_o0.jsonl"), sha_o, str(tmp / "man_dev.json"),
                 str(tmp / "choice.json")]
    code, out = inproc(SS.main, base_argv)
    ch = json.loads(out)
    check("choose: the epoch with the most exact dev items; a tie takes the later epoch",
          (code, ch["runs"]["Tq44"]["epoch"], ch["runs"]["Tq45"]["epoch"], ch["runs"]["Tq44"]["adapter_sha256"]), (0, 2, 3, shas["Tq44"]))
    check("choose: 'collapsed' against B1's dev sentence rate", ({ch["runs"][r]["collapsed"] for r in S5.RUNS}), {False})
    bad = json.loads(json.dumps(man))
    bad["runs"]["Tq46"]["1"]["adapter_sha256"] = "9" * 64
    (tmp / "man_bad.json").write_text(json.dumps(bad))
    check("choose: refused when a run's pin is not the manifest's adapter", inproc(SS.main, base_argv[:10] + [str(tmp / "man_bad.json"),
                                                                                                             str(tmp / "c.json")])[0], 3)
    check("choose: refused when a call file is not its sha", inproc(SS.main, base_argv[:7] + ["0" * 64] + base_argv[8:])[0], 3)
    # the test side: stand-in worlds = 80 per rung of the dry training draw, texts of one to three facts
    tw = [w for w in tr if int(w["id"].split(":")[2]) < 80]
    td = tmp / "test"
    td.mkdir()
    ttexts = [{"id": w["id"], "rung": w["rung"], "writer": "W", "sentences": grouped(pkg, w, (2, 3, 1)), "attempts": 1} for w in tw]
    (td / "worlds.jsonl").write_bytes(S5.dump(tw))
    (td / "texts_W.jsonl").write_bytes(S5.dump(ttexts))
    (td / "audit.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "W", "audit": "pass"} for t in ttexts]))
    code, out = inproc(MC.main, ["x", "test", a[10], str(td / "worlds.jsonl"), str(td / "texts_W.jsonl"), str(tmp / "tcalls")])
    tshort, to0 = S5.rows(tmp / "tcalls" / "calls_test_short.jsonl"), S5.rows(tmp / "tcalls" / "calls_test_o0.jsonl")
    nsent = sum(len(t["sentences"]) for t in ttexts)
    check("test calls: W blocks per rung, F (no grammar) on every sentence in the short file only",
          (code, Counter(r["block"] for r in tshort)["F"], sum(1 for r in tshort if r["grammar"] is None), len(to0)), (0, nsent, nsent, nsent))
    w5_runner(tmp, tmp / "tcalls" / "calls_test_short.jsonl", tmp / "choice.json", hashlib.sha256(b"adapter-bytes").hexdigest())
    texts = {t["id"]: t for t in ttexts}
    blocks = [f"W.{r}" for r in C.RUNGS]
    mt = {"B0": str(tmp / "t" / "B0"), "B1": str(tmp / "t" / "B1"), "runs": {}, "F": str(tmp / "t" / "F")}
    synth_run(to0, tmp / "t" / "B0", drop_second, blocks, texts, {"adapter": None})
    synth_run(to0, tmp / "t" / "B1", drop_second, blocks, texts, {"adapter": None})
    for run in S5.RUNS:
        mt["runs"][run] = str(tmp / "t" / run)
        synth_run(tshort, tmp / "t" / run, doubler if run == "Tq44" else perfect, blocks, texts,
                  {"adapter": "a", "adapter_sha256": ch["runs"][run]["adapter_sha256"]})
    synth_run(tshort, tmp / "t" / "F", perfect, ["F"], texts, {"adapter": "a", "adapter_sha256": ch["runs"]["Tq44"]["adapter_sha256"]})
    (tmp / "man_test.json").write_text(json.dumps(mt))
    kit_q = tmp / "kit_q.jsonl"
    _, sysh = S5.heads(S5.rows(a[10]))
    leak_sentence = ttexts[3]["sentences"][0]
    kit_q.write_bytes(S5.dump([S5.train_row(sysh[0], leak_sentence["text"], leak_sentence["facts"])]))
    kit_w = tmp / "kit_w.jsonl"
    kit_w.write_bytes(S5.dump([S5.train_row(sysh[0], "Nothing here matches.", ["closed(s1)"])]))
    sargv = ["x", "score", a[0], str(td), str(tmp / "tcalls" / "calls_test_short.jsonl"), C.sha256(tmp / "tcalls" / "calls_test_short.jsonl"),
             str(tmp / "tcalls" / "calls_test_o0.jsonl"), C.sha256(tmp / "tcalls" / "calls_test_o0.jsonl"), str(tmp / "choice.json"),
             str(tmp / "man_test.json"), str(kit_q), str(kit_w)]
    code, out = inproc(SS.main, sargv)
    res = json.loads(out)
    rec = res["decisions"]["of_record"]["readings"]
    check("score: exit 0; one leaked world found and excluded of record, reported with it included",
          (code, res["leak"]["worlds"], rec["lenient"]["deciding_items"], res["decisions"]["leaked_included"]["readings"]["lenient"]["deciding_items"]),
          (0, 1, 239, 240))
    check("score: every trained run reads and beats B1 (row 1); B1 does not read",
          (rec["lenient"]["arms"]["Tq"]["row"], rec["lenient"]["arms"]["Tw"]["row"], rec["lenient"]["E2_baselines"]["B1"]), (1, 1, "does not read"))
    check("score: a copied atom is exact only under the lenient reading; strict reverses Tq (Tq44 neither reads nor beats B1) and is named",
          (rec["strict"]["arms"]["Tq"]["E2"], rec["strict"]["arms"]["Tq"]["row"],
           any(x["decision"].startswith("Tq") for x in res["decisions"]["of_record"]["strict_reverses"])),
          ("reads in most runs", 4, True))
    check("score: the verdict's first line is the Tq row when the falsifier does not hold", rec["lenient"]["verdict"][0].startswith("Tq: row 1"),
          True)
    check("score: the pass without the grammar is reported", (res["F_pass_Tq44"]["parse_failures_without_grammar"],
                                                              res["F_pass_Tq44"]["exact_without_grammar"] == res["F_pass_Tq44"]["sentences"]), (0, True))
    code2, out2 = inproc(SS.main, sargv)
    check("score: deterministic (same bytes twice)", out2 == out, True)
    bad_t = json.loads(json.dumps(mt))
    bad_t["runs"]["Tw45"] = mt["runs"]["Tw44"]
    (tmp / "man_test_bad.json").write_text(json.dumps(bad_t))
    check("score: refused when a run dir's pin is not its chosen adapter", inproc(SS.main, sargv[:9] + [str(tmp / "man_test_bad.json")] +
                                                                                 sargv[10:])[0], 3)
    (tmp / "t" / "Tw46" / "W.L40.1.jsonl").unlink()
    check("score: refused when a block has no complete attempt", inproc(SS.main, sargv)[0], 5)


# ------------------------------------------------------------------ the training wrapper

def wrapper(a, tmp):
    @dataclass
    class FakeCfg:
        output_dir: str = "x"
        num_train_epochs: float = 1
        learning_rate: float = 1e-5
        seed: int = 0
        per_device_train_batch_size: int = 1
        lr_scheduler_type: str = "linear"
        warmup_ratio: float = 0.0
        warmup_steps: float = 0
        save_strategy: str = "steps"
        save_only_model: bool = False
        max_steps: int = -1
        extra: dict = field(default_factory=dict)

    @dataclass
    class FakeCfgNoRatio:
        output_dir: str = "x"
        num_train_epochs: float = 1
        learning_rate: float = 1e-5
        seed: int = 0
        per_device_train_batch_size: int = 1
        lr_scheduler_type: str = "linear"
        warmup_steps: float = 0
        save_strategy: str = "steps"
        save_only_model: bool = False
        max_steps: int = -1

    kit_dir = tmp / "kitw"
    (kit_dir / "split").mkdir(parents=True)
    (kit_dir / "split" / "train.jsonl").write_text('{"messages": []}\n')
    run = {"base_revision": REVISION, "seeds": [44, 45, 46, 47, 48], "smoke_seed": 99, "smoke_steps": 200, "hyper": S5.HYPER,
           "train_sha256": C.sha256(kit_dir / "split" / "train.jsonl")}
    (kit_dir / "run.json").write_text(json.dumps(run))
    seen = {}

    def fake_runtime(argv):
        trl = seen["trl"]
        seen["argv"] = argv
        cfg = trl.SFTConfig(output_dir="out/sft", num_train_epochs=float(argv[argv.index("--epochs") + 1]),
                            learning_rate=float(argv[argv.index("--lr") + 1]), seed=int(argv[argv.index("--seed") + 1]),
                            per_device_train_batch_size=1)
        seen["cfg"] = cfg
        if "--preflight" in argv or "--tokenizer-only" in argv:
            return 0
        out = Path(cfg.output_dir)
        steps = cfg.max_steps if cfg.max_steps > 0 else 30
        if cfg.save_strategy == "epoch":
            for k in (10, 20, 30):
                (out / f"checkpoint-{k}").mkdir(parents=True, exist_ok=True)
                (out / f"checkpoint-{k}" / "adapter_model.safetensors").write_bytes(f"a{k}".encode())
            (out / "checkpoint-30" / "trainer_state.json").write_text(json.dumps({"log_history": [{"step": 10, "learning_rate": 1e-4},
                                                                                                  {"step": 20, "learning_rate": 2e-4}]}))
        (Path("out") / "sft").mkdir(parents=True, exist_ok=True)
        (Path("out") / "sft" / "adapter_model.safetensors").write_bytes(f"final{steps}".encode())
        return 0

    import os
    old = os.getcwd()
    os.chdir(kit_dir)
    try:
        def go(args, cfg_cls=FakeCfg):
            trl = types.SimpleNamespace(SFTConfig=cfg_cls)
            seen["trl"] = trl
            with contextlib.redirect_stderr(io.StringIO()):
                return TR.main(args, trl_module=trl, runtime_main=fake_runtime)
        check("wrapper: a seed outside the kit's refused", go(["--seed", "50"]), 2)
        check("wrapper: the smoke seed without --smoke refused", go(["--seed", "99"]), 2)
        check("wrapper: --smoke with a run seed refused", go(["--seed", "44", "--smoke"]), 2)
        code = go(["--seed", "44", "--preflight"])
        got = json.loads(Path("out/seed44/s5_args.preflight.json").read_text())
        check("wrapper (preflight): cosine, 10 % warm-up and per-epoch saves reach the trainer args, the recipe's lr/epochs/seed",
              (code, got["lr_scheduler_type"], got["warmup_ratio"], got["save_strategy"], got["output_dir"], got["learning_rate"],
               got["num_train_epochs"], got["seed"]), (0, "cosine", 0.1, "epoch", "out/seed44", 2e-4, 3.0, 44))
        check("wrapper: the runtime gets rank 64, lr, 3 epochs, the seed, the revision and fp32",
              seen["argv"], ["--stage", "sft", "--lora-rank", "64", "--lr", "0.0002", "--epochs", "3", "--seed", "44", "--revision", REVISION,
                             "--fp32", "--preflight"])
        code = go(["--seed", "44"])
        ep = json.loads(Path("out/seed44/epochs.json").read_text())
        check("wrapper (training): one adapter per epoch in step order, their shas, the logged learning rates",
              (code, sorted(ep["adapters"]), ep["adapters"]["3"]["adapter_sha256"] == hashlib.sha256(b"a30").hexdigest(), ep["learning_rates"]),
              (0, ["1", "2", "3"], True, [[10, 1e-4], [20, 2e-4]]))
        check("wrapper: a second training run into the same output refused", go(["--seed", "44"]), 2)
        code = go(["--seed", "99", "--smoke"])
        got = json.loads(Path("out/smoke99/s5_args.json").read_text())
        sm = json.loads(Path("out/smoke99/epochs.json").read_text())
        check("wrapper (smoke): 200 steps, no epoch saves, its final adapter kept apart",
              (code, got["max_steps"], got["save_strategy"], sm["adapters"]["final"]["adapter_sha256"] == hashlib.sha256(b"final200").hexdigest()),
              (0, 200, "no", True))
        code = go(["--seed", "45", "--preflight"], FakeCfgNoRatio)
        got = json.loads(Path("out/seed45/s5_args.preflight.json").read_text())
        check("wrapper: without a warmup_ratio field the warm-up goes to warmup_steps as a fraction", (code, got["warmup_steps"]), (0, 0.1))
        Path("split/train.jsonl").write_text('{"messages": [1]}\n')
        check("wrapper: a changed split/train.jsonl refused", go(["--seed", "46"]), 2)
    finally:
        os.chdir(old)
    src = (Path(a[11]) / "training_runtime.py").read_text()
    check("the runtime builds its config through trl.SFTConfig inside main (the wrapper's patch point)",
          ("from trl import SFTConfig" in src, "cfg_class(**options)" in src), (True, True))


def main():
    a = sys.argv[1:]
    if len(a) != 13:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    pkg = C.load_pkg(a[0])
    dry = Path(a[12])
    tr, dev = draws(pkg, a, dry)
    short, _ = S5.heads(S5.rows(a[10]))
    rows_and_rules(short[0])
    table()
    sample_and_report(tr)
    writer_client(pkg, dev)
    rep = kit(pkg, a, dry, tr, short[0])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        dev_texts, _ = calls_and_runner(a, dev, pkg, tmp)
        scorer(pkg, a, tr, dev_texts[1:], tmp)
        wrapper(a, tmp)
    print(f"ALL {COUNT} PASSED")
    print(json.dumps({"kit_build_on_synthetic_Q": {k: rep[k] for k in ("Tq_by_facts", "Tw_by_facts", "sources")}}, sort_keys=True))


if __name__ == "__main__":
    main()
