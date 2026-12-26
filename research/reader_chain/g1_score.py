"""G1 scorer (docs/PREREG_reader_chain_G1.md): stage 4's frozen scorer, reader swapped to the version 1.0 reader. CPU, no model.

usage: g1_score.py DATA_DIR RUN_DIR STAGE3_READER OUT_DIR
  RUN_DIR        the G1 run directory, written by research/philosophy/qread3s4/run_s4.py (unchanged)
  STAGE3_READER  4b for G1. 1p7b only for the validation on stage 4's spent 1.7B run, which must reproduce its stored score.

Order (the prereg's gate):
1. Pins: the package, the stage-4 call file (f1706d72...), and the stage-3 S files of STAGE3_READER. For 4b these are the run_4b files
   listed in run_4b/SHA256SUMS (5c000e06...). This replaces stage 4's three 1.7B pins, the one named deviation. For 1p7b they are
   stage 4's own pins.
2. R3 gate: the run's R3 answers (40 of stage 3's S calls sent again) must be byte-identical to the stored stage-3 answers of
   STAGE3_READER. On any mismatch the script writes OUT_DIR/G1.json with "STOPPED at R3", computes no primary count and exits 8.
3. Only then: score_s4.main (unchanged) runs, with its S3_PINS entries for the three stage-3 S files set by step 1. Its output is
   written as OUT_DIR/score_s4.json. The G1 decision is computed from it, with the sentence pairs taken from score_s4's own records:
   - primary: P against S on the deciding new-W items, exact one-sided McNemar (P better), alpha 0.05, under lenient and strict;
   - harm rule (stage 3's): on the deciding sentences, more S-right-P-wrong than S-wrong-P-right flips means "harmful";
   - "split enters 1.0" only if, under both readings, the one-sided p < 0.05 with P_only > S_only and no harm. Otherwise it stays out.
     That includes the case where the readings disagree.
   - baselines: right verdicts of S and of P against the committed constant-verdict count and the empty reading
     (results/G1_constant_baseline.json, pinned).
OUT_DIR/G1.json holds counts and hashes only.
"""
import contextlib
import hashlib
import io
import json
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PH = ROOT / "research" / "philosophy"
sys.path[:0] = [str(PH / "qread3s4"), str(PH / "qread3s3"), str(PH / "qread3s2"), str(PH / "qread2"), str(PH / "kit40")]

CALLS_SHA = "f1706d72b6643458d6785cb5709b6bb0e0cd605a2b91d2d7c1b87e4ba27bd109"
PKG_SHA = "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9"
BASELINE_FILE = HERE / "results" / "G1_constant_baseline.json"
BASELINE_SHA = "eef7d2356a0e6179913f2d8a6a52d87c838733806571d3dc1b148c826a2d2fb4"   # committed before any G1 answer exists
STAGE3_S = {  # stage 3's S answers on its W texts, per reader
    "4b": {"dir": "qread3s3/run_4b", "sums_sha": "5c000e068c977a64ab0545795805ad04871f8b194f78707f80f57f085373e3ef",
           "files": {"S.W.L10.1.jsonl": "51256ab6b3d4bad750afcb375c82fd4bb55bdd4301fa185e5aa76252dc928fff",
                     "S.W.L20.1.jsonl": "3352b7396f15d0b35e70ac8dc3380d5abcc3ea113c96b383ceb0182e078600bd",
                     "S.W.L40.1.jsonl": "41deea39428b15c21680067b82cbfea10e86d6dca8c8164de7156ad351434919"}},
    "1p7b": {"dir": "qread3s3/run_1p7b", "sums_sha": "397a910855a88b7f5cd3d66210731bf36b681a48578b19d5d3a8e418329dcce1",
             "files": None},   # stage 4's own S3_PINS
}
CODE = {PH / "qread3s4" / "score_s4.py": "36cc3111e4b1d834f35b33933751f2aa0d7a9d14286ae6ec942e7d537a93d61d",
        PH / "qread3s4" / "s4_common.py": "ed6c9d053c3d2da683c599be92840a90261fc7172b8099c5233a45d1ca0fcf2c",
        PH / "qread3s4" / "split_s4.py": "ef9fe91e3e7064d85f4bf3c3d6dc5f047aed9ff581afd817fb162d6ff3fdd1b3"}
ALPHA = 0.05
READINGS = ("lenient", "strict")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def one_sided(better, worse):
    """exact one-sided McNemar: P(X >= better) for X ~ Bin(better + worse, 1/2)"""
    n = better + worse
    return 1.0 if n == 0 else sum(comb(n, k) for k in range(better, n + 1)) / 2 ** n


def main():
    if len(sys.argv) != 5 or sys.argv[3] not in STAGE3_S:
        refuse(2, __doc__)
    data, run, reader, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    out_dir.mkdir(parents=True, exist_ok=True)
    for p, want in CODE.items():
        if sha(p) != want:
            refuse(3, f"{p.name} is not its pin")
    if sha(data / "kit42/b2in/kollektiv120.py") != PKG_SHA or sha(data / "qread3s4/calls/calls_s4.jsonl") != CALLS_SHA:
        refuse(3, "the package or the stage-4 call file is not its pin")
    s3 = STAGE3_S[reader]
    run3 = data / s3["dir"]
    if sha(run3 / "SHA256SUMS") != s3["sums_sha"]:
        refuse(3, f"{s3['dir']}/SHA256SUMS is not its pin")
    import s4_common as S4
    import score_s4 as SS
    files = s3["files"] or {k: v for k, v in S4.S3_PINS.items() if k.startswith("S.W.")}
    for name, want in files.items():
        if sha(run3 / name) != want:
            refuse(3, f"{s3['dir']}/{name} is not its pin")
    if sha(BASELINE_FILE) != BASELINE_SHA:
        refuse(3, "results/G1_constant_baseline.json is not its pin")
    base = json.loads(BASELINE_FILE.read_text())

    # 2. the R3 gate, before any primary count
    rep3, _ = SS.answers(run, "R3")
    s3_tuned = {}
    for name in files:
        for a in SS.need(run3 / name):
            if a.get("kind") == "answer":
                s3_tuned[a["id"]] = a["tuned"]
    r3 = {"n": 0 if rep3 is None else len(rep3),
          "identical": 0 if rep3 is None else sum(1 for cid, a in rep3.items() if s3_tuned.get(cid) == a["tuned"])}
    r3["passed"] = r3["n"] == 40 and r3["identical"] == 40
    result = {"stage3_reader": reader, "R3_gate": r3, "pins": {"calls": CALLS_SHA, "package": PKG_SHA, "stage3_S": files}}
    if not r3["passed"]:
        result["G1"] = "STOPPED at R3: no primary count computed"
        (out_dir / "G1.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
        print(json.dumps({"G1": result["G1"], "R3": r3}))
        return 8

    # 3. the frozen scorer, with the stage-3 S pins of this reader
    for name, want in files.items():
        S4.S3_PINS[name] = want
    captured = {}
    real_decisions = SS.decisions

    def decisions(recs, sents, worlds, deciding, excl, arms):
        if set(arms) == {"S", "P"} and "new" not in captured:
            captured["new"] = sents          # the first call with both arms is the new W (score_s4.main's order)
        return real_decisions(recs, sents, worlds, deciding, excl, arms)

    SS.decisions = decisions
    argv, buf = sys.argv, io.StringIO()
    try:
        sys.argv = ["score_s4.py", str(data / "kit42/b2in/kollektiv120.py"), str(data / "qread3s4/texts"),
                    str(data / "qread3s4/calls/calls_s4.jsonl"), CALLS_SHA, str(run), str(data / "qread3s3/texts"), str(run3)]
        with contextlib.redirect_stdout(buf):
            SS.main()
    finally:
        sys.argv, SS.decisions = argv, real_decisions
    raw = buf.getvalue().encode("utf-8")
    (out_dir / "score_s4.json").write_bytes(raw)
    score = json.loads(raw)
    result["score_s4_sha256"] = hashlib.sha256(raw).hexdigest()

    dec = {}
    for rd in READINGS:
        e1 = score["new_W"]["decisions"][rd]["E1"]
        po, so = e1["P_only"], e1["S_only"]
        pairs = {}
        for x in captured["new"][rd]["S"]:
            if x["deciding"]:
                pairs[(x["item"], x["i"])] = [x["exact"], None]
        for x in captured["new"][rd]["P"]:
            if x["deciding"]:
                pairs[(x["item"], x["i"])][1] = x["exact"]
        w2r = sum(1 for s, p in pairs.values() if p and not s)
        r2w = sum(1 for s, p in pairs.values() if s and not p)
        p1 = one_sided(po, so)
        right = {a: sum(score["new_W"]["by_rung"][f"{rd}.{a}.{r}"]["right_verdicts"] for r in ("L10", "L20", "L40")) for a in ("S", "P")}
        dec[rd] = {"n_items": e1["n"], "P_exact": e1["P"], "S_exact": e1["S"], "P_only": po, "S_only": so, "p_one_sided": p1,
                   "significant": p1 < ALPHA and po > so, "sentences_deciding": len(pairs), "wrong_to_right_vs_S": w2r,
                   "right_to_wrong_vs_S": r2w, "harmful": r2w > w2r, "right_verdicts": right}
    enters = all(dec[rd]["significant"] and not dec[rd]["harmful"] for rd in READINGS)
    result["decision"] = dec
    result["split_enters_1_0"] = enters
    result["readings_agree"] = len({(dec[rd]["significant"], dec[rd]["harmful"]) for rd in READINGS}) == 1
    if base:
        result["baselines"] = {"constant_verdict_right": base["best_constant_right"], "empty_reading_right": base["empty_reading_right"],
                               "baseline_file_sha256": sha(BASELINE_FILE),
                               "S_beats_both": all(dec[rd]["right_verdicts"]["S"] > max(base["best_constant_right"], base["empty_reading_right"])
                                                   for rd in READINGS),
                               "P_beats_both": all(dec[rd]["right_verdicts"]["P"] > max(base["best_constant_right"], base["empty_reading_right"])
                                                   for rd in READINGS)}
    result["repeat_R3_in_score_s4"] = score.get("repeat_R3_vs_stage3")
    result["G1"] = "split enters 1.0" if enters else "split stays out of 1.0"
    (out_dir / "G1.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"G1": result["G1"], "R3": r3, "score_s4_sha256": result["score_s4_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
