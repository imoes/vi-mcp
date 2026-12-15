"""Tests for qread3 stage 5, Amendment 3 (join_s5.py, the mechanical joiner). No model, no network.

usage: test_join_s5.py PKG_1_2_0.py S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR CALLS_QREAD3.jsonl RUNTIME_DIR TRAIN_DIR WRITER_DIR
The unit tests use hand-made worlds. The end-to-end test runs `join_s5.py build` on the real written texts (TRAIN_DIR, WRITER_DIR) in a
scratch copy whose Qwen4 audit is a stand-in that passes every text (no audit verdict is read or written in WRITER_DIR itself).
Ends with "ALL n PASSED" or exits at the first failure."""
import contextlib
import io
import json
import random
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import build_kit_s5 as BK  # noqa: E402
import join_s5 as J  # noqa: E402

C = S5.C
N = 0


def check(name, got, want):
    global N
    if got != want:
        print(f"FAIL {name}: got {got!r}, want {want!r}")
        sys.exit(1)
    N += 1
    print(f"ok {name}")


def s(text, *facts):
    return {"text": text, "facts": list(facts)}


ONE = {"closed": "The evidence about {s} is complete.", "peer": "Another member knows about {s}.", "foreign": "Statement {s} came from outside."}


def world_unit(wid, sizes, source="Q", start=1):
    """a world and its text: sentence k states sizes[k] facts, every fact closed/peer_offers/foreign of its own statement s<n>"""
    sents, facts, n = [], [], start
    for size in sizes:
        fs, parts = [], []
        for _ in range(size):
            kind = ("closed", "peer_offers", "foreign")[n % 3]
            fs.append(f"{kind}({'s' + str(n)})")
            parts.append({"closed": f"the evidence about s{n} is complete", "peer_offers": f"another member knows about s{n}",
                          "foreign": f"statement s{n} came from outside"}[kind])
            n += 1
        text = parts[0][0].upper() + parts[0][1:] + "".join((", and " if k == len(parts) - 1 else ", ") + p for k, p in enumerate(parts[1:], 1)) + "."
        sents.append(s(text, *fs))
        facts += fs
    return {"source": source, "id": wid, "world": {"id": wid, "facts": facts}, "sentences": sents}


def unit_tests():
    check("join: period dropped, plain first word lower-cased",
          J.join_text("Instance w made statement s1.", "The evidence about s1 is complete."),
          "Instance w made statement s1, and the evidence about s1 is complete.")
    check("join: a name first stays", J.join_text("A b.", "s2 is closed."), "A b, and s2 is closed.")
    check("join: an all-capital first word stays", J.join_text("A b.", "URL doc_a speaks."), "A b, and URL doc_a speaks.")
    check("join: a one-letter first word stays", J.join_text("A b.", "X said it."), "A b, and X said it.")
    check("join: a hyphenated first word stays", J.join_text("A b.", "Self-made s1."), "A b, and Self-made s1.")
    check("join: no final period refused", J.join_text("A b", "C d."), None)
    check("join: two final periods refused", J.join_text("A b..", "C d."), None)
    sents = [s("A s1.", "closed(s1)"), s("B s2.", "closed(s2)", "closed(s3)"), s("C s4.", "closed(s4)")]
    new = J.join_at(sents, 0, 1)
    check("join_at: position, facts in writer order, mark", (len(new), new[0]["facts"], new[0].get("joined"), new[1]["text"]),
          (2, ["closed(s1)", "closed(s2)", "closed(s3)"], True, "C s4."))
    check("join_at: the input is not changed", len(sents), 3)
    # candidates: nearest partner, tie -> the later one
    c = [s("a.", "f(1)"), s("b.", "f(2)", "f(3)"), s("c.", "f(4)"), s("d.", "f(5)", "f(6)")]
    check("candidates 12: nearest, tie to the later", list(J.candidates(c, "12")), [(0, 1), (2, 3)])
    c2 = [s("a.", "f(1)"), s("b.", "f(2)"), s("c.", "f(3)")]
    check("candidates 11: nearest other one-fact sentence, tie to the later", list(J.candidates(c2, "11")), [(0, 1), (1, 2), (1, 2)])
    c3 = [dict(s("a.", "f(1)", "f(2)", "f(3)"), joined=True), s("b.", "f(4)"), s("c.", "f(5)", "f(6)")]
    c3[0]["facts"] = ["f(1)", "f(2)"]
    check("candidates: a joined sentence is never a partner", list(J.candidates(c3, "12")), [(1, 2)])
    check("candidates: no partner, no candidate", list(J.candidates([s("a.", "f(1)")], "11")), [])
    # try_join on a real check
    u = world_unit("w1", (1, 2, 1, 1))
    ref = Counter()
    rec = J.try_join(u, "12", ref)
    check("try_join 12: record", (rec["kind"], rec["at"], rec["with"]), ("12", 1, 2))
    check("try_join 12: the text still passes stage 2's check", C.check_text(u["world"], u["sentences"]), None)
    check("try_join 12: three facts now", [len(x["facts"]) for x in u["sentences"]], [3, 1, 1])
    rec = J.try_join(u, "12", ref)
    check("try_join 12: no partner left", rec, None)
    rec = J.try_join(u, "11", ref)
    check("try_join 11", ([len(x["facts"]) for x in u["sentences"]], C.check_text(u["world"], u["sentences"])), ([3, 2], None))
    v = world_unit("w2", (1, 2))
    v["sentences"][0]["text"] = v["sentences"][0]["text"][:-1] + "!"
    ref = Counter()
    check("try_join: no final period, refused and counted", (J.try_join(v, "12", ref), dict(ref)), (None, {"no final period": 1}))
    bad = world_unit("w3", (1, 2))
    bad["world"] = dict(bad["world"], facts=bad["world"]["facts"] + ["closed(s9)"])
    ref = Counter()
    check("try_join: a join the check refuses is counted with its reason",
          (J.try_join(bad, "12", ref), dict(ref)), (None, {"facts: not every fact exactly once": 1}))


def floor_tests():
    bad = 0
    for c1 in range(0, 60, 3):
        for c2 in range(0, 300, 7):
            for c3 in range(0, 90, 5):
                c = {1: c1, 2: c2, 3: c3}
                t, m = J.floors(c)
                if (t and m) != S5.shares_hold(c):
                    bad += 1
    check("floors agree with shares_hold on a grid", bad, 0)
    check("floors on an empty pool", J.floors({1: 0, 2: 0, 3: 0}), (False, False))
    check("floors: the test's own composition holds", J.floors(dict(S5.TEST_COUNTS)), (True, True))
    check("floors: one three-fact sentence fewer misses", J.floors({1: 348, 2: 1843, 3: 531}), (False, True))


def replay(units, log):
    us = J.copy_units(units)
    by = {(u["source"], u["id"]): u for u in us}
    for r in log:
        u = by[(r["source"], r["item"])]
        u["sentences"] = J.join_at(u["sentences"], r["at"] - 1, r["with"] - 1)
    return us


def synth_units(n, seed, source="Q"):
    rnd = random.Random(seed)
    return [world_unit(f"{source}{k}", tuple(rnd.choice((1, 1, 2, 2, 2, 3)) for _ in range(rnd.randint(4, 9))), source) for k in range(n)]


def until_tests():
    units = synth_units(80, 1)
    before = J.counts(units)
    check("synthetic pool misses the floors before joining", J.floors(before) != (True, True), True)
    work = J.copy_units(units)
    c, log, ref = J.join_until([], work, "Tq")
    check("join_until: the floors hold at the end", J.floors(c), (True, True))
    check("join_until: the counts are those of the joined units", c, J.counts(work))
    check("join_until: replaying the log gives the same texts", [u["sentences"] for u in replay(units, log)], [u["sentences"] for u in work])
    check("join_until: minimal (one join fewer misses a floor)", J.floors(J.counts(replay(units, log[:-1]))) != (True, True), True)
    ok = True
    for k, r in enumerate(log):
        cur = J.counts(replay(units, log[:k]))
        three, _ = J.floors(cur)
        if not three and r["kind"] != "12":
            ok = False
        if three and r["kind"] == "12":
            us = replay(units, log[:k])
            if any(True for u in us for _ in J.candidates(u["sentences"], "11")):
                ok = False
    check("join_until: 12 while the three-fact floor is missed, then 11 (12 only where no 11 is left)", ok, True)
    check("join_until: every joined text passes stage 2's check", all(C.check_text(u["world"], u["sentences"]) is None for u in work), True)
    check("join_until: a joined sentence has two or three facts", all(len(x["facts"]) in (2, 3) for u in work for x in u["sentences"] if x.get("joined")), True)
    check("join_until: joined sentences carry the connective", all(J.CONNECTIVE in x["text"] for u in work for x in u["sentences"] if x.get("joined")), True)
    work2 = J.copy_units(units)
    _, log2, _ = J.join_until([], work2, "Tq")
    check("join_until: deterministic", log2, log)
    old = J.JOIN_SEED
    J.JOIN_SEED = old + 1
    try:
        _, log3, _ = J.join_until([], J.copy_units(units), "Tq")
    finally:
        J.JOIN_SEED = old
    check("join_until: the seed fixes the order", log3 != log, True)
    lone = [world_unit(f"L{k}", (1, 3, 3)) for k in range(5)]
    try:
        J.join_until([], lone, "Tq")
        got = "no exception"
    except J.Unreachable as e:
        got = json.loads(str(e))["joins"]
    check("join_until: no join left while a floor is missed -> Unreachable", got, 0)
    held = [world_unit(f"H{k}", (2, 3, 2, 3, 2)) for k in range(5)]
    c, log, _ = J.join_until([], J.copy_units(held), "Tq")
    check("join_until: floors already held -> no join", len(log), 0)


def arm_tests():
    srcs = {"Q": synth_units(60, 2, "Q"), "Q3": synth_units(5, 3, "Q3"), "K": synth_units(20, 4, "K"),
            "Wspent": [world_unit(f"W{k}", (1, 1, 2, 1, 2), "Wspent") for k in range(40)]}
    orig = json.dumps(srcs, sort_keys=True)
    arms, logs, rep = J.join_arms(srcs)
    check("join_arms: the sources are not changed", json.dumps(srcs, sort_keys=True), orig)
    tq_rows = [(r["source"], r["item"], r["text"]) for r in J.rows_of(arms["Tq"])]
    tw_rows = [(r["source"], r["item"], r["text"]) for r in J.rows_of(arms["Tw"]) if r["source"] != "Wspent"]
    check("join_arms: Tw's Q, Q3, K rows are Tq's", tw_rows, tq_rows)
    check("join_arms: Tn is the unjoined Q, Q3, K", [u["sentences"] for u in arms["Tn"]],
          [u["sentences"] for s in ("Q", "Q3", "K") for u in srcs[s]])
    check("join_arms: Tn has no joined row", rep["Tn"]["joined_rows"], 0)
    check("join_arms: Tq and Tw hold", (S5.shares_hold({int(k): v for k, v in rep["Tq"]["by_facts"].items()}), S5.shares_hold({int(k): v for k, v in rep["Tw"]["by_facts"].items()})), (True, True))
    check("join_arms: Tw joined inside Wspent only", {r["source"] for r in logs["Tw"]}, {"Wspent"})
    check("join_arms: Tw needed Wspent joins here", rep["Tw"]["joins_total"] > 0, True)
    check("join_arms: the report counts the logs", (rep["Tq"]["joins_total"], rep["Tw"]["joins_total"]), (len(logs["Tq"]), len(logs["Tw"])))


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        old = sys.argv
        sys.argv = ["join_s5.py"] + argv
        try:
            J.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = old
    return code, out.getvalue(), err.getvalue()


def end_to_end(a):
    pkg, s2, s2_audit, s3, s4, calls, runtime, train, writer = a
    rev = "c1899de289a04d12100db370d81485cdf75e47ca"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wd = tmp / "writer"
        wd.mkdir()
        for tag in ("Q", "Q3"):
            shutil.copyfile(Path(writer) / f"texts_{tag}.jsonl", wd / f"texts_{tag}.jsonl")
            ids = [t["id"] for t in S5.rows(wd / f"texts_{tag}.jsonl")]
            (wd / f"audit_{tag}.jsonl").write_bytes(S5.dump([{"id": i, "writer": tag, "audit": "pass"} for i in ids]))
        code, _, err = run_cli(["build", pkg, calls, train, str(wd), s2, s2_audit, s3, s4, runtime, rev, str(tmp / "out")])
        check("build: exit 0 on the real texts with a stand-in audit", (code, err[-300:]), (0, ""))
        rep = json.loads((tmp / "out" / "join_report.json").read_text())
        for arm in J.ARMS:
            run = json.loads((tmp / "out" / f"kit_{arm}" / "run.json").read_text())
            rows = S5.rows(tmp / "out" / f"kit_{arm}" / "split" / "train.jsonl")
            check(f"build {arm}: run.json counts the train file", (run["rows"], run["train_sha256"]),
                  (len(rows), S5.sha256_bytes((tmp / "out" / f"kit_{arm}" / "split" / "train.jsonl").read_bytes())))
            check(f"build {arm}: rows by facts as reported", {int(k): v for k, v in run["rows_by_facts"].items()}, {int(k): v for k, v in rep[arm]["by_facts"].items()})
            check(f"build {arm}: every row is a stage-5 training row", all(S5.sentence_of(r) is not None for r in rows), True)
            check(f"build {arm}: seeds", run["seeds"], list(J.CONTROL_SEEDS if arm == "Tn" else S5.RUN_SEEDS[arm]))
            check(f"build {arm}: runtime files copied unchanged", all(run["files_sha256"][f] == C.sha256(Path(runtime) / f) for f in BK.RUNTIME_FILES), True)
            check(f"build {arm}: the amendment is named", (run["prereg"], run["joiner"]["control"]), ("PREREG_qread3_stage5 + AMEND3", arm == "Tn"))
        check("build: Tq and Tw hold the floors", (S5.shares_hold({int(k): v for k, v in rep["Tq"]["by_facts"].items()}), S5.shares_hold({int(k): v for k, v in rep["Tw"]["by_facts"].items()})), (True, True))
        check("build: Tn misses them (the control)", S5.shares_hold({int(k): v for k, v in rep["Tn"]["by_facts"].items()}), False)
        jq = S5.rows(tmp / "out" / "joined_Tq.jsonl")
        tr = {w["id"]: w for w in S5.rows(Path(train) / "worlds_train.jsonl")}
        check("build: every joined Q/Q3 text passes stage 2's check against its world",
              all(C.check_text(tr[u["id"]], u["sentences"]) is None for u in jq if u["source"] in ("Q", "Q3")), True)
        code, _, err = run_cli(["build", pkg, calls, train, str(wd), s2, s2_audit, s3, s4, runtime, rev, str(tmp / "out")])
        check("build: refused when a kit exists", code, 3)
        rows = S5.rows(wd / "audit_Q.jsonl")
        (wd / "audit_Q.jsonl").write_bytes(S5.dump(rows[1:]))
        code, _, err = run_cli(["build", pkg, calls, train, str(wd), s2, s2_audit, s3, s4, runtime, rev, str(tmp / "out2")])
        check("build: refused when a Q text has no audit verdict", (code, "has no audit verdict" in err), (3, True))
        (wd / "audit_Q.jsonl").write_bytes(S5.dump([dict(r, audit="fail") for r in rows]))
        code, _, err = run_cli(["build", pkg, calls, train, str(wd), s2, s2_audit, s3, s4, runtime, rev, str(tmp / "out3")])
        check("build: an audit fail removes the text (Q all failed: Q contributes no row)",
              (code, json.loads((tmp / "out3" / "join_report.json").read_text())["units"]["Q"] if code == 0 else err[-200:]), (0, 0))
        code, _, _ = run_cli(["build", pkg, calls, train, str(wd), s2, s2_audit, s3, s4, runtime, "nothex", str(tmp / "out4")])
        check("build: a bad revision is refused", code, 3)
        code, _, _ = run_cli(["pool"])
        check("usage: exit 2", code, 2)


def main():
    a = sys.argv[1:]
    if len(a) != 9:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    C.load_pkg(a[0])
    unit_tests()
    floor_tests()
    until_tests()
    arm_tests()
    end_to_end(a)
    print(f"ALL {N} PASSED")


if __name__ == "__main__":
    main()
