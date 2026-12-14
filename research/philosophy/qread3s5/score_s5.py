"""qread3 stage 5 scorer (PREREG_qread3_stage5). No model. Deterministic: the same inputs give the same bytes.

usage:
  score_s5.py choose PKG_1_2_0.py DEV_WORLDS DEV_TEXTS DEV_AUDIT CALLS_DEV_SHORT SHA CALLS_DEV_O0 SHA MANIFEST_DEV.json OUT_CHOICE.json
  score_s5.py score  PKG_1_2_0.py TEXTS_DIR CALLS_TEST_SHORT SHA CALLS_TEST_O0 SHA CHOICE.json MANIFEST_TEST.json KIT_TQ_TRAIN KIT_TW_TRAIN
MANIFEST_DEV:  {"B0": {"dir"}, "B1": {"dir"}, "runs": {"Tq44": {"1": {"dir", "adapter_sha256"}, "2": ..., "3": ...}, ...}}
MANIFEST_TEST: {"B0": dir, "B1": dir, "runs": {"Tq44": dir, ...}, "F": dir}
TEXTS_DIR: worlds.jsonl, texts_W.jsonl, audit.jsonl, failed_W.jsonl (absent only if every world has a text).

Per reader: one answer per sentence; the item's answer is its sentence lines put together (s3_common.assemble). Two readings, as in stage 4:
lenient (of record: an atom written more than once on a line is kept once, the copies counted) and strict (every copy kept). Exact item
and right verdict by stage 2's score_s2.item, unchanged.
choose: per run, the epoch with the most exact dev items (lenient); a tie takes the later epoch. "Collapsed" if the chosen adapter's
  per-sentence exact rate on the dev set is below B1's. Every run dir's start pin must name the manifest's adapter (B0, B1: none).
score: deciding items = the W5 worlds that passed the code check and the audit, minus the leak rule's worlds (a W5 sentence whose string,
  white space collapsed, equals a training sentence of either kit). Cells W.L10+L20 and W.L40: "not measurable" if more than 20 % of a
  rung's 80 worlds are excluded (failed, audit, leak), "undetermined" below MIN_N deciding items, else reads >= ceil(0.85 n), fails
  < 0.50 n, partly between. A run reads if both cells read. E2 per arm, E1 per run (exact McNemar against B1, Holm over the eight runs,
  "better" if p_holm < 0.05 and the run has more exact items), the decision table (s5_common.TABLE), the mechanism falsifier (checked in
  every case; if it holds, the verdict's first line says so). If the leak rule excluded worlds, every decision is reported again with them
  included. Every decision is made under both readings; a decision strict would reverse is named.
Refusals: 2 clingo missing or usage; 3 a call file not its sha, a pin not the manifest's; 5 a missing or incomplete input; 6 a complete
block lacks one of its calls."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import s5_common as S5  # noqa: E402
sys.path.insert(0, str(HERE.parent / "kit40"))
import score_s2 as SC  # noqa: E402
from run_qread2 import complete  # noqa: E402

C, S3, S4 = S5.C, S5.S3, S5.S4
CELLS = {"W.L10+L20": ("L10", "L20"), "W.L40": ("L40",)}
READINGS = ("lenient", "strict")
NEEDS = {"W.L10+L20": 0.981, "W.L40": 0.992}


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def need(path):
    p = Path(path)
    if not p.is_file():
        refuse(5, f"missing input: {p.name}")
    return S5.rows(p)


def calls_of(path, sha):
    if C.sha256(path) != sha:
        refuse(3, f"{Path(path).name} is not its sha")
    return need(path)


def run_answers(run_dir, blocks):
    """({call id: tuned}, start pin, void attempts) over the complete attempt of every block; refused if a block has none"""
    got, pins, voids = {}, [], 0
    for b in blocks:
        tried = sorted(Path(run_dir).glob(f"{b}.*.jsonl"))
        done = [p for p in tried if complete(p)]
        if not done:
            refuse(5, f"{Path(run_dir).name}: block {b} has no complete attempt")
        voids += len(tried) - 1
        rs = need(done[0])
        pins.append(rs[0].get("pin"))
        got |= {r["id"]: r["tuned"] for r in rs if r.get("kind") == "answer"}
    return got, pins, voids


def check_pin(pins, adapter_sha, name):
    for p in pins:
        if (p or {}).get("adapter_sha256") != adapter_sha:
            refuse(3, f"{name}: a block's pin is not the manifest's adapter")


def score_reader(pkg, worlds, texts, calls, got, block_prefix):
    """{reading: {item: record}}, {reading: [sentence records]} for the calls of the blocks starting with block_prefix"""
    by = {}
    for r in calls:
        if not r["block"].startswith(block_prefix):
            continue
        if r["id"] not in got:
            refuse(6, f"a complete block lacks call {r['id']}")
        by[(r["item"], r["members"][0])] = got[r["id"]]
    recs = {rd: {} for rd in READINGS}
    sents = {rd: [] for rd in READINGS}
    for wid, t in sorted(texts.items()):
        if (wid, 1) not in by:
            continue
        for rd in READINGS:
            lines, removed = [], 0
            for i, s in enumerate(t["sentences"], 1):
                if (wid, i) not in by:
                    refuse(6, f"no answer for {wid} sentence {i}")
                line, rm = S4.make_line([S3.lines_of(by[(wid, i)]).get(1, "")], rd == "lenient")
                lines.append(line)
                removed += rm
                got_a, want = Counter(S4.atoms(line)), Counter(dict(S3.gold_reading(s["facts"])))
                sents[rd].append({"item": wid, "i": i, "rung": t["rung"], "facts": len(s["facts"]),
                                  "exact": S3.reading(line) == S3.gold_reading(s["facts"]),
                                  "left_out": sum((want - got_a).values()), "too_many": sum((got_a - want).values()), "copies": rm})
            rec = SC.item(pkg, worlds[wid], t, {"tuned": S3.assemble(lines)})
            rec["copies_removed"] = removed
            recs[rd][wid] = rec
    return recs, sents


def rate(sents, keep):
    xs = [x for x in sents if keep(x)]
    return sum(x["exact"] for x in xs), len(xs)


# ---------------------------------------------------------------- choose

def choose(a):
    pkg = C.load_pkg(a[0])
    worlds = {w["id"]: w for w in need(a[1])}
    audit = {x["id"]: x["audit"] for x in need(a[3]) if x["writer"] == "D"}
    texts = {t["id"]: t for t in need(a[2]) if audit.get(t["id"]) == "pass"}
    short, o0 = calls_of(a[4], a[5]), calls_of(a[6], a[7])
    man = json.loads(Path(a[8]).read_text())
    blocks = [f"D.{r}" for r in C.RUNGS]

    def one(d, calls, adapter_sha, name):
        got, pins, voids = run_answers(d, blocks)
        check_pin(pins, adapter_sha, name)
        recs, sents = score_reader(pkg, worlds, texts, calls, got, "D.")
        e, n = rate(sents["lenient"], lambda x: True)
        return {"exact_items": sum(r["exact"] for r in recs["lenient"].values()), "items": len(recs["lenient"]),
                "sentences_exact": e, "sentences": n, "sentence_rate": round(e / n, 4) if n else None, "void_attempts": voids,
                "strict_exact_items": sum(r["exact"] for r in recs["strict"].values())}

    res = {"B0": one(man["B0"]["dir"], o0, None, "B0"), "B1": one(man["B1"]["dir"], o0, None, "B1"), "runs": {}}
    b1 = res["B1"]["sentence_rate"]
    for run in S5.RUNS:
        eps = man["runs"].get(run)
        if not eps or sorted(eps) != [str(e) for e in S5.EPOCHS]:
            refuse(5, f"{run}: the manifest lacks an epoch")
        per = {e: one(eps[e]["dir"], short, eps[e]["adapter_sha256"], f"{run} epoch {e}") for e in sorted(eps, key=int)}
        best = max(sorted(per, key=int), key=lambda e: (per[e]["exact_items"], int(e)))
        res["runs"][run] = {"epoch": int(best), "adapter_sha256": eps[best]["adapter_sha256"], "per_epoch": per,
                            "collapsed": per[best]["sentence_rate"] is not None and b1 is not None and per[best]["sentence_rate"] < b1}
    Path(a[9]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return res


# ---------------------------------------------------------------- score

def test_inputs(d):
    worlds = {w["id"]: w for w in need(d / "worlds.jsonl")}
    texts = {t["id"]: t for t in need(d / "texts_W.jsonl")}
    failed = [] if set(texts) == set(worlds) and not (d / "failed_W.jsonl").exists() else need(d / "failed_W.jsonl")
    if set(worlds) - set(texts) - {f["id"] for f in failed}:
        refuse(5, "a W5 world is neither written nor failed")
    audit = {x["id"]: x["audit"] for x in need(d / "audit.jsonl") if x["writer"] == "W"}
    if any(w not in audit for w in texts):
        refuse(5, "a W5 text has no audit verdict")
    for wid, t in texts.items():
        if C.check_text(worlds[wid], t["sentences"]) is not None:
            refuse(5, f"the W5 text of {wid} fails its code check")
    return worlds, texts, failed, audit


def leaked_worlds(texts, kit_paths):
    train = set()
    for p in kit_paths:
        for r in need(p):
            s = S5.sentence_of(r)
            if s is None:
                refuse(5, f"{Path(p).name}: a row is not a stage-5 training row")
            train.add(S5.norm(s))
    hits = {wid: [i for i, s in enumerate(t["sentences"], 1) if S5.norm(s["text"]) in train] for wid, t in texts.items()}
    return {w: v for w, v in hits.items() if v}, len(train)


def cell_label(e, n, measurable):
    if not measurable:
        return "not measurable"
    if n < S5.MIN_N:
        return "undetermined"
    return SC.reading(e, n)


def decide(recs, sents, worlds, deciding, measurable):
    """every decision for one reading and one deciding set; recs[reader] = {item: record}"""
    dec = sorted(deciding)
    cells, reads = {}, {}
    for rd_name, r in recs.items():
        cs = {}
        for name, rungs in CELLS.items():
            keys = [k for k in dec if worlds[k]["rung"] in rungs]
            e = sum(r[k]["exact"] for k in keys)
            cs[name] = {"exact": e, "n": len(keys), "bar": SC.bar(len(keys)),
                        "reading": cell_label(e, len(keys), all(measurable[x] for x in rungs))}
        cells[rd_name] = cs
        reads[rd_name] = all(c["reading"] == "reads" for c in cs.values())
    decidable = all(c["reading"] not in ("not measurable", "undetermined") for c in cells["B1"].values())
    ps, e1 = {}, {}
    for run in S5.RUNS:
        ro = sum(1 for k in dec if recs[run][k]["exact"] and not recs["B1"][k]["exact"])
        bo = sum(1 for k in dec if recs["B1"][k]["exact"] and not recs[run][k]["exact"])
        ps[run] = SC.mcnemar(ro, bo)
        e1[run] = {"run": sum(recs[run][k]["exact"] for k in dec), "B1": sum(recs["B1"][k]["exact"] for k in dec), "run_only": ro, "B1_only": bo,
                   "p": ps[run]}
    holm = S3.holm(ps)
    for run in S5.RUNS:
        e1[run]["p_holm"] = holm[run]
        e1[run]["better"] = holm[run] < 0.05 and e1[run]["run"] > e1[run]["B1"]
    base_e2 = {b: ("cannot be decided" if not decidable else "reads" if reads[b] else "does not read") for b in ("B0", "B1")}
    arms = {}
    for arm, seeds in S5.RUN_SEEDS.items():
        runs = [f"{arm}{s}" for s in seeds]
        e2 = S5.label_arm_e2([reads[x] for x in runs], decidable)
        e1l = S5.label_arm_e1([e1[x]["better"] for x in runs])
        n, reading, step = S5.row_of(e2, e1l, base_e2["B1"])
        arms[arm] = {"runs_reading": {x: reads[x] for x in runs}, "E2": e2, "E1": e1l, "row": n, "reading": reading, "next": step}
    tq = []
    for s in S5.RUN_SEEDS["Tq"]:
        xs = [x for x in sents[f"Tq{s}"] if x["item"] in deciding]
        te, tn = rate(xs, lambda x: x["facts"] == 2)
        oe, on = rate(xs, lambda x: x["facts"] == 1)
        tq.append((te, tn, oe, on))
    fals = S5.falsified(tq)
    tqtw = {}
    for s in S5.RUN_SEEDS["Tw"]:
        a_, b_ = f"Tq{s}", f"Tw{s}"
        qo = sum(1 for k in dec if recs[a_][k]["exact"] and not recs[b_][k]["exact"])
        wo = sum(1 for k in dec if recs[b_][k]["exact"] and not recs[a_][k]["exact"])
        tqtw[str(s)] = {"Tq_only": qo, "Tw_only": wo, "p": SC.mcnemar(qo, wo)}
    verdict = (["falsified (mechanism)"] if fals else []) + [f"Tq: row {arms['Tq']['row']}: {arms['Tq']['reading']}",
                                                            f"Tw (reported): row {arms['Tw']['row']}: {arms['Tw']['reading']}"]
    return {"cells": cells, "decidable": decidable, "E1": e1, "E2_baselines": base_e2, "arms": arms,
            "falsifier": {"Tq_two_fact_and_one_fact": [f"{a}/{b} {c}/{d}" for a, b, c, d in tq], "falsified": fals},
            "Tq_vs_Tw": tqtw, "verdict": verdict, "deciding_items": len(dec)}


def reported(recs, sents, worlds, deciding, texts, readers):
    out = {}
    for name in readers:
        xs = [x for x in sents["lenient"][name] if x["item"] in deciding]
        by = {}
        for x in xs:
            k = f"{x['rung']}.{x['facts']}"
            b = by.setdefault(k, Counter())
            b["n"] += 1
            b["exact"] += x["exact"]
            b["left_out"] += x["left_out"]
            b["too_many"] += x["too_many"]
            b["copies"] += x["copies"]
        cells = {}
        for cname, rungs in CELLS.items():
            e, n = rate(xs, lambda x: x["rung"] in rungs)
            cells[cname] = {"sentence_rate": round(e / n, 4) if n else None, "need": NEEDS[cname]}
        right = sum(recs["lenient"][name][k]["right"] for k in deciding)
        out[name] = {"by_rung_and_facts": {k: dict(sorted(v.items())) for k, v in sorted(by.items())}, "per_sentence": cells,
                     "right_verdicts": right}
    spread = {}
    for arm, seeds in S5.RUN_SEEDS.items():
        for cname, rungs in CELLS.items():
            vals = [sum(recs["lenient"][f"{arm}{s}"][k]["exact"] for k in deciding if worlds[k]["rung"] in rungs) for s in seeds]
            spread[f"{arm}.{cname}"] = {"min": min(vals), "median": statistics.median(vals), "max": max(vals)}
    return {"readers": out, "spread": spread, "splitter_classes_W5": S4.class_counts(list(texts.values()))}


def f_pass(texts, worlds, calls, got_f, sents_tq44, deciding):
    """Tq44 without the grammar: parse failures, exact sentences against the grammar pass, atoms written"""
    import re
    pat = re.compile(S5.pattern(1))
    fails, exact, atoms = 0, 0, 0
    for r in calls:
        if r["block"] != "F" or r["item"] not in deciding:
            continue
        if r["id"] not in got_f:
            refuse(6, f"block F lacks call {r['id']}")
        tuned = got_f[r["id"]]
        fails += not pat.fullmatch(tuned)
        line = S3.lines_of(tuned).get(1, "")
        atoms += len(S4.atoms(line))
        s = texts[r["item"]]["sentences"][r["members"][0] - 1]
        exact += S3.reading(S4.make_line([line], True)[0]) == S3.gold_reading(s["facts"])
    g = [x for x in sents_tq44 if x["item"] in deciding]
    return {"sentences": len(g), "parse_failures_without_grammar": fails, "exact_without_grammar": exact,
            "exact_with_grammar": sum(x["exact"] for x in g), "atoms_without_grammar": atoms,
            "atoms_with_grammar": sum(x["facts"] - x["left_out"] + x["too_many"] for x in g)}


def score(a):
    pkg = C.load_pkg(a[0])
    d = Path(a[1])
    worlds, texts, failed, audit = test_inputs(d)
    short, o0 = calls_of(a[2], a[3]), calls_of(a[4], a[5])
    choice = json.loads(Path(a[6]).read_text())["runs"]
    man = json.loads(Path(a[7]).read_text())
    blocks = [f"W.{r}" for r in C.RUNGS]
    leaked, n_train = leaked_worlds(texts, a[8:10])
    recs = {rd: {} for rd in READINGS}
    sents = {rd: {} for rd in READINGS}
    pins, voids = {}, {}
    readers = [("B0", man["B0"], o0, None), ("B1", man["B1"], o0, None)] + \
              [(run, man["runs"][run], short, choice[run]["adapter_sha256"]) for run in S5.RUNS]
    for name, rdir, calls, sha in readers:
        got, ps, voids[name] = run_answers(rdir, blocks)
        check_pin(ps, sha, name)
        pins[name] = ps[0]
        r_, s_ = score_reader(pkg, worlds, texts, calls, got, "W.")
        for rd in READINGS:
            recs[rd][name], sents[rd][name] = r_[rd], s_[rd]
    got_f, ps, voids["F"] = run_answers(man["F"], ["F"])
    check_pin(ps, choice["Tq44"]["adapter_sha256"], "F")
    passed = {w for w in texts if audit[w] == "pass"}
    out = {"leak": {"training_sentences": n_train, "worlds": len(leaked), "sentences": sum(len(v) for v in leaked.values()),
                    "worlds_by_rung": dict(sorted(Counter(worlds[w]["rung"] for w in leaked).items()))},
           "void_attempts": voids, "pins": pins, "decisions": {}}
    sets = {"of_record": passed - set(leaked)}
    if leaked:
        sets["leaked_included"] = passed
    for sname, dset in sets.items():
        excl = {r: C.PER_RUNG - sum(1 for w in dset if worlds[w]["rung"] == r) for r in C.RUNGS}
        meas = {r: excl[r] <= SC.MAX_EXCLUDED * C.PER_RUNG for r in C.RUNGS}
        res = {rd: decide(recs[rd], sents[rd], worlds, dset, meas) for rd in READINGS}
        rev = []
        for arm in S5.RUN_SEEDS:
            for key in ("E2", "E1", "row"):
                x, y = res["lenient"]["arms"][arm][key], res["strict"]["arms"][arm][key]
                if x != y:
                    rev.append({"decision": f"{arm} {key}", "lenient": x, "strict": y})
        if res["lenient"]["falsifier"]["falsified"] != res["strict"]["falsifier"]["falsified"]:
            rev.append({"decision": "falsifier", "lenient": res["lenient"]["falsifier"]["falsified"],
                        "strict": res["strict"]["falsifier"]["falsified"]})
        out["decisions"][sname] = {"excluded_of_80": excl, "measurable": meas, "readings": res, "strict_reverses": rev}
    dset = sets["of_record"]
    out["reported"] = reported(recs, sents, worlds, dset, texts, [n for n, *_ in readers])
    out["F_pass_Tq44"] = f_pass(texts, worlds, short, got_f, sents["lenient"]["Tq44"], dset)
    out["dev"] = {run: {k: choice[run][k] for k in ("epoch", "collapsed")} for run in S5.RUNS}
    out["exclusions"] = {"failed": dict(sorted(Counter(f["why"] for f in failed).items())),
                         "audit": dict(sorted(Counter(v for v in audit.values() if v != "pass").items()))}
    return out


def main():
    a = sys.argv[1:]
    if a[:1] == ["choose"] and len(a) == 11:
        res = choose(a[1:])
    elif a[:1] == ["score"] and len(a) == 11:
        res = score(a[1:])
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
