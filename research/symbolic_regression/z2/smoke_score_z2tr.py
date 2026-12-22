"""Synthetic smoke test of z2/score_z2tr.py (PREREG_Z2_TR draft). No real data: 5 made-up tasks x seeds 0-9 in a fresh directory.
Run it with the interpreter that will run score_z2hy.py / score_z2tr.py (scipy). It writes both cases, runs the scorer on each with
that interpreter, checks every expected value and prints one JSON line per case plus a verdict; exit 1 on any mismatch.
Tasks (per seed identical; CENSOR 15,100):
  ta  teacher sample index 1 verified          -> TR 2;           gp2 10;     TH(B) 2      -> TR tie TH, TR < G
  tb  8 rows unverified, repair solves in 100  -> TR 108;         gp2 CENSOR; TH(B) CENSOR -> TR < TH, TR < G
  tc  8 rows, repair fails (600), binder 50    -> TR 658;         gp2 300;    TH(B) 58     -> TR > TH, not < G
  td  3 rows unverified (missing teacher)      -> TR CENSOR;      gp2 CENSOR; TH(B) CENSOR -> tie, listed missing x10
  te  8 rows, repair fails (600), binder 14600 -> 15208 -> CENSOR; gp2 5000; TH(B) 14608 -> TR > TH, not < G
Case A (control): TH medians = TR's own medians -> 0 differences, statistic None, holds False. Case B: TH as above ->
fewer 1, tie 2, more 2. Both: Z2 count 2, repair pairs 30, repair solves 10, repair evals 13,000, 10 missing.
usage: smoke_score_z2tr.py WORKDIR
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C = 15100
TASKS = ["ta", "tb", "tc", "td", "te"]
TR_EXP = {"ta": 2, "tb": 108, "tc": 658, "td": C, "te": C}


def build(d):
    for sub in ("tr", "tb", "gp2"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    with open(os.path.join(d, "tasks.py"), "w") as f:
        f.write("TASKS = {%s}\n" % ", ".join(f"{t!r}: {{}}" for t in TASKS))
    rows = []
    for s in range(10):
        for j in range(8):
            rows.append({"task": "ta", "seed": s, "sample": j, "verified": j == 1})
            for t in ("tb", "tc", "te"):
                rows.append({"task": t, "seed": s, "sample": j, "verified": False})
            if j < 3:
                rows.append({"task": "td", "seed": s, "sample": j, "verified": False})
        for t, rp in (("tb", {"solved": True, "repair_evals": 100}), ("tc", {"solved": False, "repair_evals": 600}),
                      ("te", {"solved": False, "repair_evals": 600})):
            json.dump(dict(rp, task=t, seed=s), open(os.path.join(d, "tr", f"{t}_{s}.json"), "w"))
        for t, b in (("tc", {"solved": True, "evals": 50}), ("te", {"solved": True, "evals": 14600}),
                     ("tb", {"solved": False, "evals": 15000})):
            json.dump(dict(b, task=t, seed=s), open(os.path.join(d, "tb", f"{t}_{s}.json"), "w"))
        for t, g in (("ta", 10), ("tb", None), ("tc", 300), ("td", None), ("te", 5000)):
            gj = {"solved": True, "first_solution": {"evals": g}} if g else {"solved": False, "first_solution": None}
            json.dump(gj, open(os.path.join(d, "gp2", f"{t}_{s}_U.json"), "w"))
    with open(os.path.join(d, "T.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    json.dump({"task_medians": {"TH": TR_EXP}}, open(os.path.join(d, "hy_A.json"), "w"))
    json.dump({"task_medians": {"TH": {"ta": 2, "tb": C, "tc": 58, "td": C, "te": 14608}}}, open(os.path.join(d, "hy_B.json"), "w"))


def run(d, case):
    out = subprocess.run([sys.executable, os.path.join(HERE, "score_z2tr.py"), os.path.join(d, "tasks.py"), os.path.join(d, "T.jsonl"),
                          os.path.join(d, "tr"), os.path.join(d, "tb"), os.path.join(d, "gp2"), os.path.join(d, f"hy_{case}.json")],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main(d):
    build(d)
    ok = True
    for case, exp in (("A", {"fewer": 0, "tie": 5, "more": 0}), ("B", {"fewer": 1, "tie": 2, "more": 2})):
        r = run(d, case)
        sec = r["TR_vs_TH"]
        checks = {
            "tr_medians": {t: r["task_medians"]["TR"][t] for t in TASKS} == TR_EXP,
            "z2_count": r["Z2"]["fewer_than_G"] == 2 and r["Z2"]["met"] is False,
            "repair": r["repair"] == {"pairs": 30, "solved": 10, "evals": 13000},
            "missing": len(r["missing"]) == 10 and all(m.startswith("teacher td ") for m in r["missing"]),
            "fewer_tie_more": {k: sec[k] for k in ("fewer", "tie", "more")} == exp,
            "control_no_test": (sec["statistic"] is None and sec["holds"] is False) if case == "A" else sec["statistic"] is not None,
        }
        ok &= all(checks.values())
        print(json.dumps({"case": case, "checks": checks, "TR_vs_TH": {k: sec[k] for k in ("statistic", "p_one_sided", "fewer",
                          "tie", "more", "holds")}, "Z2": r["Z2"], "repair": r["repair"], "n_missing": len(r["missing"])},
                         sort_keys=True))
    print(json.dumps({"smoke": "PASS" if ok else "FAIL", "python": sys.version.split()[0]}))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1])
