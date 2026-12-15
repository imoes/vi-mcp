"""qread3 stage 5, Amendment 3 addendum (code only): the control Tn in the reader steps. No model. Changes no frozen file.

Amendment 3 § 5 and § 6 fix what this program does; it adds nothing to them.
usage:
  control_s5.py choose <score_s5.py choose's ten arguments>
      score_s5's choose over the eleven runs Tq44-48, Tw44-46, Tn44-46 (the epoch per run on the dev set, "collapsed" against B1).
  control_s5.py run <run_s5.py's arguments>
      run_s5's runner, unchanged, with its W5 guard over the eleven runs: no reader of ANY arm (B0 and B1 included) reads a W5 sentence
      before CHOICE.json names an adapter for all eleven runs. Every reader call of stage 5 goes through this entry from Amendment 3 on.
  control_s5.py score <score_s5.py score's ten arguments> KIT_TN_TRAIN
      1. score_s5's score, unchanged, over the eight deciding runs (E1 with Holm over the eight, E2, the table, the mechanism falsifier),
         with the leak rule over the training rows of all three kits (Tq, Tw and Tn).
      2. the control: Tn's runs scored like every run (E1 against B1 with Holm over Tn's three, E2, the dev choice), the comparison of record
         Tq_s against Tn_s for s in 44-46 on the deciding W5 sentences with two or three facts (exact sentences, exact McNemar, two-sided,
         Holm over the three seeds), F-join and F-pattern, under both readings, on each deciding set of score_s5 (of record; and with the
         leaked worlds included if the leak rule excluded any).
      3. the verdict: score_s5's verdict lines, then "joiner: <F-join>; pattern: <F-pattern>". The joiner line never changes a row.
      If the manifest or the choice lacks a Tn run, the control is "missing" and both labels are "cannot be decided".
Exit codes: score_s5's and run_s5's; 2 usage."""
import json
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import score_s5 as SS  # noqa: E402
import run_s5 as RS  # noqa: E402
import join_s5 as J  # noqa: E402

C, S3, SC = S5.C, S5.S3, SS.SC
TN_RUNS = tuple(f"Tn{s}" for s in J.CONTROL_SEEDS)
ALL_RUNS = S5.RUNS + TN_RUNS
PAIRS = J.CONTROL_SEEDS
MIN_GROUP = 40
PATTERN_GAP = Fraction(10, 100)


class runs_with_tn:
    """S5.RUNS = the eleven runs inside the block, the frozen eight again after it"""

    def __enter__(self):
        self.old = S5.RUNS
        S5.RUNS = ALL_RUNS

    def __exit__(self, *exc):
        S5.RUNS = self.old


def multi(sents, deciding):
    return {(x["item"], x["i"]): x["exact"] for x in sents if x["item"] in deciding and x["facts"] in (2, 3)}


def f_join(pairs):
    """the F-join label from {seed: {"Tq": exact, "Tn": exact, "p_holm": p}}"""
    if not any(v["Tq"] > v["Tn"] for v in pairs.values()):
        return "falsified (joiner)"
    if all(v["Tq"] > v["Tn"] and v["p_holm"] < 0.05 for v in pairs.values()):
        return "joiner helps"
    return "not shown"


def compare(sq, sn, deciding, texts):
    """the comparison of record and both labels for one reading and one deciding set; sq/sn: {seed: sentence records}"""
    keys = sorted(multi(sq[PAIRS[0]], deciding))
    with_c = {k for k in keys if J.CONNECTIVE in texts[k[0]]["sentences"][k[1] - 1]["text"]}
    pairs, ps, gaps = {}, {}, {}
    for s in PAIRS:
        q, n = multi(sq[s], deciding), multi(sn[s], deciding)
        if sorted(q) != keys or sorted(n) != keys:
            raise ValueError("the runs do not answer the same sentences")
        qo = sum(1 for k in keys if q[k] and not n[k])
        no = sum(1 for k in keys if n[k] and not q[k])
        ps[s] = SC.mcnemar(qo, no)
        pairs[s] = {"sentences": len(keys), "Tq": sum(q[k] for k in keys), "Tn": sum(n[k] for k in keys), "Tq_only": qo, "Tn_only": no,
                    "p": ps[s]}
        part = {}
        for name, ks in (("with", with_c), ("without", set(keys) - with_c)):
            part[name] = (Fraction(sum(q[k] for k in ks) - sum(n[k] for k in ks), len(ks)) if ks else None, len(ks))
        gaps[s] = part
    holm = S3.holm(ps)
    for s in PAIRS:
        pairs[s]["p_holm"] = holm[s]
    n_with, n_without = len(with_c), len(keys) - len(with_c)
    if min(n_with, n_without) < MIN_GROUP:
        pattern = "cannot be decided"
    elif all(gaps[s]["with"][0] - gaps[s]["without"][0] >= PATTERN_GAP for s in PAIRS):
        pattern = "joiner pattern"
    else:
        pattern = "no pattern shown"
    gap_rep = {str(s): {k: {"gain": None if v[0] is None else round(float(v[0]), 4), "n": v[1]} for k, v in g.items()} for s, g in gaps.items()}
    return {"pairs": {str(s): v for s, v in pairs.items()}, "F_join": f_join(pairs), "F_pattern": pattern,
            "groups": {"with_connective": n_with, "without": n_without}, "gains": gap_rep}


def tn_runs(recs, worlds, deciding, measurable):
    """Tn scored like every run: E1 against B1 (Holm over Tn's three), E2 per run (both cells read)"""
    dec = sorted(deciding)
    ps, out = {}, {}
    for run in TN_RUNS:
        ro = sum(1 for k in dec if recs[run][k]["exact"] and not recs["B1"][k]["exact"])
        bo = sum(1 for k in dec if recs["B1"][k]["exact"] and not recs[run][k]["exact"])
        ps[run] = SC.mcnemar(ro, bo)
        cells = {}
        for name, rungs in SS.CELLS.items():
            keys = [k for k in dec if worlds[k]["rung"] in rungs]
            e = sum(recs[run][k]["exact"] for k in keys)
            cells[name] = {"exact": e, "n": len(keys), "reading": SS.cell_label(e, len(keys), all(measurable[x] for x in rungs))}
        out[run] = {"exact": sum(recs[run][k]["exact"] for k in dec), "B1": sum(recs["B1"][k]["exact"] for k in dec), "run_only": ro,
                    "B1_only": bo, "p": ps[run], "cells": cells, "reads": all(c["reading"] == "reads" for c in cells.values())}
    holm = S3.holm(ps)
    for run in TN_RUNS:
        out[run]["p_holm"] = holm[run]
        out[run]["better"] = holm[run] < 0.05 and out[run]["exact"] > out[run]["B1"]
    return out


def control(a, frozen):
    pkg = C.load_pkg(a[0])
    worlds, texts, failed, audit = SS.test_inputs(Path(a[1]))
    short, o0 = SS.calls_of(a[2], a[3]), SS.calls_of(a[4], a[5])
    choice = json.loads(Path(a[6]).read_text())["runs"]
    man = json.loads(Path(a[7]).read_text())
    if any(r not in man["runs"] or r not in choice for r in TN_RUNS):
        return {"status": "missing", "F_join": "cannot be decided", "F_pattern": "cannot be decided"}
    blocks = [f"W.{r}" for r in C.RUNGS]
    recs = {rd: {} for rd in SS.READINGS}
    sents = {rd: {} for rd in SS.READINGS}
    readers = [("B1", man["B1"], o0, None)] + [(f"Tq{s}", man["runs"][f"Tq{s}"], short, choice[f"Tq{s}"]["adapter_sha256"]) for s in PAIRS] + \
              [(r, man["runs"][r], short, choice[r]["adapter_sha256"]) for r in TN_RUNS]
    for name, rdir, calls, sha in readers:
        got, ps, _ = SS.run_answers(rdir, blocks)
        SS.check_pin(ps, sha, name)
        r_, s_ = SS.score_reader(pkg, worlds, texts, calls, got, "W.")
        for rd in SS.READINGS:
            recs[rd][name], sents[rd][name] = r_[rd], s_[rd]
    leaked, _ = ORIGINAL_LEAK(texts, [a[8], a[9], a[10]])
    passed = {w for w in texts if audit[w] == "pass"}
    sets = {"of_record": passed - set(leaked)}
    if leaked:
        sets["leaked_included"] = passed
    out = {"status": "answered", "dev": {r: {k: choice[r][k] for k in ("epoch", "collapsed")} for r in TN_RUNS}, "sets": {}}
    for sname, dset in sets.items():
        excl = {r: C.PER_RUNG - sum(1 for w in dset if worlds[w]["rung"] == r) for r in C.RUNGS}
        meas = {r: excl[r] <= SC.MAX_EXCLUDED * C.PER_RUNG for r in C.RUNGS}
        res = {}
        for rd in SS.READINGS:
            cmp_ = compare({s: sents[rd][f"Tq{s}"] for s in PAIRS}, {s: sents[rd][f"Tn{s}"] for s in PAIRS}, dset, texts)
            fr = frozen["decisions"][sname]["readings"][rd]
            res[rd] = {"comparison": cmp_, "Tn_runs": tn_runs(recs[rd], worlds, dset, meas),
                       "verdict": fr["verdict"] + [f"joiner: {cmp_['F_join']}; pattern: {cmp_['F_pattern']}"]}
        rev = [{"decision": k, "lenient": res["lenient"]["comparison"][k], "strict": res["strict"]["comparison"][k]}
               for k in ("F_join", "F_pattern") if res["lenient"]["comparison"][k] != res["strict"]["comparison"][k]]
        out["sets"][sname] = {"readings": res, "strict_reverses": rev}
    rec = out["sets"]["of_record"]["readings"]["lenient"]["comparison"]
    out["F_join"], out["F_pattern"] = rec["F_join"], rec["F_pattern"]
    return out


ORIGINAL_LEAK = SS.leaked_worlds


def score(a):
    tn_kit = a[10]
    SS.leaked_worlds = lambda texts, paths: ORIGINAL_LEAK(texts, list(paths) + [tn_kit])
    try:
        frozen = SS.score(a[:10])
    finally:
        SS.leaked_worlds = ORIGINAL_LEAK
    ctl = control(a, frozen)
    if ctl["status"] == "missing":
        for sname, d in frozen["decisions"].items():
            for rd in SS.READINGS:
                d["readings"][rd]["verdict"] = d["readings"][rd]["verdict"] + ["joiner: cannot be decided; pattern: cannot be decided"]
    return {"frozen": frozen, "control": ctl, "leak_kits": 3}


def main():
    a = sys.argv[1:]
    if a[:1] == ["choose"] and len(a) == 11:
        with runs_with_tn():
            res = SS.choose(a[1:])
    elif a[:1] == ["score"] and len(a) == 12:
        res = score(a[1:])
    elif a[:1] == ["run"] and len(a) in (12, 13):
        sys.argv = ["run_s5.py"] + a[1:]
        with runs_with_tn():
            RS.main()
        return
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
