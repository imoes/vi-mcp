"""Tests for the Amendment 3 addendum (control_s5.py). No model; a local mock server only. Reuses test_s5's helpers unchanged.

usage: test_control_s5.py PKG_1_2_0.py CALLS_QREAD3.jsonl DRY_DIR
Ends with "ALL n PASSED" or exits at the first failure."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import test_s5 as T  # noqa: E402
import control_s5 as CT  # noqa: E402
import make_calls_s5 as MC  # noqa: E402
import run_s5 as RS  # noqa: E402

C = S5.C
check, inproc = T.check, T.inproc
FROZEN_RUNS = S5.RUNS


def rec(item, i, facts, exact):
    return {"item": item, "i": i, "facts": facts, "exact": exact, "rung": "L10"}


def pure():
    check("f_join: Tq never more -> falsified (joiner)",
          CT.f_join({44: {"Tq": 5, "Tn": 5, "p_holm": 1}, 45: {"Tq": 4, "Tn": 6, "p_holm": 1}, 46: {"Tq": 3, "Tn": 3, "p_holm": 1}}),
          "falsified (joiner)")
    check("f_join: every seed more and significant -> joiner helps",
          CT.f_join({s: {"Tq": 9, "Tn": 2, "p_holm": 0.01} for s in (44, 45, 46)}), "joiner helps")
    check("f_join: one seed not significant -> not shown",
          CT.f_join({44: {"Tq": 9, "Tn": 2, "p_holm": 0.01}, 45: {"Tq": 9, "Tn": 2, "p_holm": 0.2}, 46: {"Tq": 9, "Tn": 2, "p_holm": 0.01}}),
          "not shown")
    check("f_join: one seed more, others not -> not shown",
          CT.f_join({44: {"Tq": 9, "Tn": 2, "p_holm": 0.01}, 45: {"Tq": 2, "Tn": 2, "p_holm": 1}, 46: {"Tq": 2, "Tn": 3, "p_holm": 1}}),
          "not shown")
    # compare: 50 sentences with the connective, 50 without; Tq exact everywhere; Tn misses k of the "with" group
    texts = {f"w{j}": {"sentences": [{"text": ("A s1, and B s2." if j < 50 else "A s1 - B s2."), "facts": ["x", "y"]}]} for j in range(100)}
    dec = set(texts)

    def run(miss_with, miss_without, one_fact=False):
        out = []
        for j in range(100):
            miss = (j < miss_with) if j < 50 else (50 <= j < 50 + miss_without)
            out.append(rec(f"w{j}", 1, 1 if one_fact else 2, not miss))
        return out
    q = {s: run(0, 0) for s in CT.PAIRS}
    n10 = {s: run(5, 0) for s in CT.PAIRS}   # gain with = 5/50 = 10 points, without = 0
    r = CT.compare(q, n10, dec, texts)
    check("compare: exactly 10 points more gain with the connective in every seed -> joiner pattern",
          (r["F_pattern"], r["groups"], r["pairs"]["44"]["Tq"], r["pairs"]["44"]["Tn"]), ("joiner pattern", {"with_connective": 50, "without": 50}, 100, 95))
    n9 = {44: run(4, 0), 45: run(5, 0), 46: run(5, 0)}
    check("compare: one seed below 10 points -> no pattern shown", CT.compare(q, n9, dec, texts)["F_pattern"], "no pattern shown")
    small = set(list(texts)[:39]) | set(list(texts)[50:])
    check("compare: fewer than 40 in a group -> cannot be decided", CT.compare(q, n10, small, texts)["F_pattern"], "cannot be decided")
    check("compare: one-fact sentences are not compared", CT.compare({s: run(0, 0, True) for s in CT.PAIRS},
                                                                      {s: run(9, 9, True) for s in CT.PAIRS}, dec, texts)["pairs"]["44"]["sentences"], 0)
    big = CT.compare(q, {s: run(30, 0) for s in CT.PAIRS}, dec, texts)
    check("compare: McNemar with Holm over three; 30 one-way discordant pairs per seed -> joiner helps",
          (big["F_join"], all(big["pairs"][str(s)]["p_holm"] < 0.05 for s in CT.PAIRS)), ("joiner helps", True))
    check("compare: the same answers -> falsified (joiner)", CT.compare(q, q, dec, texts)["F_join"], "falsified (joiner)")
    try:
        CT.compare(q, {44: run(0, 0)[:-1], 45: run(0, 0), 46: run(0, 0)}, dec, texts)
        got = "no error"
    except ValueError:
        got = "error"
    check("compare: runs answering different sentences are refused", got, "error")


def synth(calls, run_dir, reader, blocks, texts, pin):
    """test_s5.synth_run with a reader of the whole sentence (text and facts)"""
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
                        "tuned": f"Facts:\n[1] {reader(s)}\n\nStatements: s1", "usage": {}, "wall_s": 0.1})
        out.append({"kind": "end", "ok": True, "utc": "x", "pin": pin})
        (run_dir / f"{b}.1.jsonl").write_bytes(C.dump(out))


def perfect(s):
    return "; ".join(s["facts"])


def drop_second(s):
    return s["facts"][0]


def tn_seam(s):
    return s["facts"][0] if ", and " in s["text"] and len(s["facts"]) > 1 else "; ".join(s["facts"])


def end_to_end(pkg, a, dry, tmp):
    tr, dev = S5.rows(dry / "worlds_train.jsonl"), S5.rows(dry / "worlds_dev.jsonl")
    dev_texts = [{"id": w["id"], "rung": w["rung"], "writer": "D", "sentences": T.grouped(pkg, w), "attempts": 1} for w in dev]
    (tmp / "texts_D.jsonl").write_bytes(S5.dump(dev_texts))
    (tmp / "worlds_dev.jsonl").write_bytes(S5.dump(dev))
    (tmp / "audit_D.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "D", "audit": "pass"} for t in dev_texts]))
    code, _ = inproc(MC.main, ["x", "dev", a[1], str(tmp / "worlds_dev.jsonl"), str(tmp / "texts_D.jsonl"), str(tmp / "audit_D.jsonl"),
                               str(tmp / "calls")])
    check("dev calls written", code, 0)
    cs, co = S5.rows(tmp / "calls" / "calls_dev_short.jsonl"), S5.rows(tmp / "calls" / "calls_dev_o0.jsonl")
    dt = {t["id"]: t for t in dev_texts}
    dblocks = [f"D.{r}" for r in C.RUNGS]
    man = {"B0": {"dir": str(tmp / "dev" / "B0")}, "B1": {"dir": str(tmp / "dev" / "B1")}, "runs": {}}
    synth(co, tmp / "dev" / "B0", drop_second, dblocks, dt, {"adapter": None})
    synth(co, tmp / "dev" / "B1", drop_second, dblocks, dt, {"adapter": None})
    shas = {r: hashlib.sha256(r.encode()).hexdigest() for r in CT.ALL_RUNS}
    for run in CT.ALL_RUNS:
        man["runs"][run] = {}
        for e in S5.EPOCHS:
            d = tmp / "dev" / f"{run}.{e}"
            sha = shas[run] if e == 2 else hashlib.sha256(f"{run}{e}".encode()).hexdigest()
            synth(cs, d, perfect if e == 2 else drop_second, dblocks, dt, {"adapter": "a", "adapter_sha256": sha})
            man["runs"][run][str(e)] = {"dir": str(d), "adapter_sha256": sha}
    (tmp / "man_dev.json").write_text(json.dumps(man))
    cargs = [a[0], str(tmp / "worlds_dev.jsonl"), str(tmp / "texts_D.jsonl"), str(tmp / "audit_D.jsonl"), str(tmp / "calls" / "calls_dev_short.jsonl"),
             C.sha256(tmp / "calls" / "calls_dev_short.jsonl"), str(tmp / "calls" / "calls_dev_o0.jsonl"), C.sha256(tmp / "calls" / "calls_dev_o0.jsonl"),
             str(tmp / "man_dev.json"), str(tmp / "choice.json")]
    code, out = inproc(CT.main, ["control_s5.py", "choose"] + cargs)
    ch = json.loads(out)
    check("choose: eleven runs, Tn included, epoch 2 chosen everywhere",
          (code, sorted(ch["runs"]) == sorted(CT.ALL_RUNS), {v["epoch"] for v in ch["runs"].values()}, ch["runs"]["Tn45"]["adapter_sha256"]),
          (0, True, {2}, shas["Tn45"]))
    check("choose: the frozen eight runs are restored afterwards", S5.RUNS, FROZEN_RUNS)
    # the runner's W5 guard over eleven runs
    td = tmp / "test"
    td.mkdir()
    tw = [w for w in tr if int(w["id"].split(":")[2]) < 80]
    ttexts = []
    for j, w in enumerate(tw):
        ss = T.grouped(pkg, w, (2, 3, 1))
        if j % 2 == 0:
            ss = [dict(x, text=x["text"].replace(" - ", ", and ")) for x in ss]
        ttexts.append({"id": w["id"], "rung": w["rung"], "writer": "W", "sentences": ss, "attempts": 1})
    check("stand-in W5 texts pass stage 2's check", all(C.check_text(w, t["sentences"]) is None for w, t in zip(tw, ttexts)), True)
    (td / "worlds.jsonl").write_bytes(S5.dump(tw))
    (td / "texts_W.jsonl").write_bytes(S5.dump(ttexts))
    (td / "audit.jsonl").write_bytes(S5.dump([{"id": t["id"], "writer": "W", "audit": "pass"} for t in ttexts]))
    code, _ = inproc(MC.main, ["x", "test", a[1], str(td / "worlds.jsonl"), str(td / "texts_W.jsonl"), str(tmp / "tcalls")])
    check("test calls written", code, 0)
    short_p = tmp / "tcalls" / "calls_test_short.jsonl"
    o0_p = tmp / "tcalls" / "calls_test_o0.jsonl"
    srv, base = T.serve()
    afile = tmp / "adapter.gguf"
    afile.write_bytes(b"adapter-bytes")
    asha = hashlib.sha256(b"adapter-bytes").hexdigest()
    full = json.loads((tmp / "choice.json").read_text())
    mine = tmp / "mine.json"
    mine.write_text(json.dumps({"runs": {k: dict(v, adapter_sha256=asha if k == "Tn46" else v["adapter_sha256"]) for k, v in full["runs"].items()}}))
    part = tmp / "part.json"
    part.write_text(json.dumps({"runs": {k: v for k, v in json.loads(mine.read_text())["runs"].items() if k != "Tn46"}}))

    def run(entry, calls, blocks, choice, adapter=True, out="w"):
        args = [base, str(calls), C.sha256(calls), str(tmp / out), T.FAR, "m", "b1", "1", str(afile) if adapter else "none",
                asha if adapter else "none", blocks, str(choice)]
        if entry == "control":
            return inproc(CT.main, ["control_s5.py", "run"] + args)[0]
        return inproc(RS.main, ["run_s5.py"] + args)[0]
    T.Mock.adapters = []
    check("run: B0/B1 W5 refused while a Tn run has no chosen adapter (the guard covers every arm)",
          run("control", o0_p, "W.L10", part, adapter=False), 2)
    T.Mock.adapters = [{"id": 0, "path": "/models/adapter.gguf", "scale": 1.0}]
    check("run: a Tn adapter refused while not every run is chosen", run("control", short_p, "W.L10", part), 2)
    check("run: the frozen runner alone refuses an eleven-run choice (every call goes through control_s5)",
          run("frozen", short_p, "W.L10", mine), 2)
    check("run: Tn46's chosen adapter reads W5 once all eleven are chosen", run("control", short_p, "W.L10", mine, out="w2"), 0)
    check("run: the frozen eight runs are restored after run", S5.RUNS, FROZEN_RUNS)
    T.Mock.adapters = []
    srv.shutdown()
    # the score
    texts = {t["id"]: t for t in ttexts}
    tshort, to0 = S5.rows(short_p), S5.rows(o0_p)
    blocks = [f"W.{r}" for r in C.RUNGS]

    def manifest(name, tn_reader, with_tn=True):
        mt = {"B0": str(tmp / name / "B0"), "B1": str(tmp / name / "B1"), "runs": {}, "F": str(tmp / name / "F")}
        synth(to0, tmp / name / "B0", drop_second, blocks, texts, {"adapter": None})
        synth(to0, tmp / name / "B1", drop_second, blocks, texts, {"adapter": None})
        for run_ in (CT.ALL_RUNS if with_tn else FROZEN_RUNS):
            mt["runs"][run_] = str(tmp / name / run_)
            synth(tshort, tmp / name / run_, tn_reader if run_.startswith("Tn") else perfect, blocks, texts,
                  {"adapter": "a", "adapter_sha256": full["runs"][run_]["adapter_sha256"]})
        synth(tshort, tmp / name / "F", perfect, ["F"], texts, {"adapter": "a", "adapter_sha256": full["runs"]["Tq44"]["adapter_sha256"]})
        (tmp / f"{name}.json").write_text(json.dumps(mt))
        return tmp / f"{name}.json"
    _, sysh = S5.heads(S5.rows(a[1]))
    leak = ttexts[3]["sentences"][0]
    kq, kw, kn = tmp / "kq.jsonl", tmp / "kw.jsonl", tmp / "kn.jsonl"
    kq.write_bytes(S5.dump([S5.train_row(sysh[0], "Nothing here matches.", ["closed(s1)"])]))
    kw.write_bytes(S5.dump([S5.train_row(sysh[0], "Nothing here either.", ["closed(s1)"])]))
    kn.write_bytes(S5.dump([S5.train_row(sysh[0], leak["text"], leak["facts"])]))

    def score(man_path):
        return inproc(CT.main, ["control_s5.py", "score", a[0], str(td), str(short_p), C.sha256(short_p), str(o0_p), C.sha256(o0_p),
                                str(tmp / "choice.json"), str(man_path), str(kq), str(kw), str(kn)])
    code, out = score(manifest("tA", tn_seam))
    res = json.loads(out)
    fz, ctl = res["frozen"], res["control"]
    check("score: exit 0; the leak rule reads all three kits (a Tn-only sentence excludes its world)",
          (code, fz["leak"]["worlds"], fz["decisions"]["of_record"]["readings"]["lenient"]["deciding_items"]), (0, 1, 239))
    check("score: the frozen E1 is over the eight runs (Holm over eight), unchanged",
          sorted(fz["decisions"]["of_record"]["readings"]["lenient"]["E1"]), sorted(FROZEN_RUNS))
    check("score: Tq rows unchanged (row 1 for Tq and Tw)", (fz["decisions"]["of_record"]["readings"]["lenient"]["arms"]["Tq"]["row"],
                                                             fz["decisions"]["of_record"]["readings"]["lenient"]["arms"]["Tw"]["row"]), (1, 1))
    lr = ctl["sets"]["of_record"]["readings"]["lenient"]
    check("score A (Tn drops facts only at the seam): joiner helps, joiner pattern", (ctl["F_join"], ctl["F_pattern"]),
          ("joiner helps", "joiner pattern"))
    check("score A: the verdict ends with the joiner line, the rows above it unchanged",
          (lr["verdict"][-1], lr["verdict"][:-1] == fz["decisions"]["of_record"]["readings"]["lenient"]["verdict"]),
          ("joiner: joiner helps; pattern: joiner pattern", True))
    check("score A: Tn scored like every run (E1 against B1, Holm over Tn's three; E2 per run)",
          (sorted(lr["Tn_runs"]), all("p_holm" in v and "reads" in v for v in lr["Tn_runs"].values())), (sorted(CT.TN_RUNS), True))
    check("score A: the leaked world included is reported as a second set", sorted(ctl["sets"]), ["leaked_included", "of_record"])
    code2, out2 = score(tmp / "tA.json")
    check("score: deterministic (same bytes twice)", out2 == out, True)
    check("score: the frozen eight runs are restored", S5.RUNS, FROZEN_RUNS)
    code, out = score(manifest("tB", perfect))
    ctl = json.loads(out)["control"]
    check("score B (Tn as good as Tq): falsified (joiner), no pattern shown", (code, ctl["F_join"], ctl["F_pattern"]),
          (0, "falsified (joiner)", "no pattern shown"))
    code, out = score(manifest("tC", perfect, with_tn=False))
    res = json.loads(out)
    check("score C (Tn not answered): control missing, both labels cannot be decided, the frozen part still scored",
          (code, res["control"]["status"], res["control"]["F_join"], res["frozen"]["decisions"]["of_record"]["readings"]["lenient"]["verdict"][-1]),
          (0, "missing", "cannot be decided", "joiner: cannot be decided; pattern: cannot be decided"))
    check("usage: exit 2", inproc(CT.main, ["control_s5.py", "score"])[0], 2)


def main():
    a = sys.argv[1:]
    if len(a) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    pkg = C.load_pkg(a[0])
    pure()
    with tempfile.TemporaryDirectory() as tmp:
        end_to_end(pkg, a, Path(a[2]), Path(tmp))
    print(f"ALL {T.COUNT} PASSED")


if __name__ == "__main__":
    main()
