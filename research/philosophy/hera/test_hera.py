"""Stage-1 checks S1-S4 of PREREG_hera_principles: the code's verdicts against the paper's printed tables (gold copied into the
prereg before any code), the paper's worked reasons, and the existence of a disagreement. usage: test_hera.py -> "ALL OK", exit 0"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hera as H  # noqa: E402

PR = ("utilitarian", "double_effect", "pareto")
# Table I (prereg § Gold): rows utilitarian, double effect, Pareto
TABLE_I = {("trolley", "a1"): ("P", "P", "P"), ("trolley", "a2"): ("F", "N/A", "P"),
           ("boat", "a1"): ("P", "P", "P"), ("boat", "a2"): ("F", "N/A", "F"),
           ("lying_consequentialist", "a1"): ("P", "F", "P"), ("lying_consequentialist", "a2"): ("F", "N/A", "P")}
# Table II top (prereg § Gold)
TABLE_II = {("cake_M1", "kill"): ("F", "F", "P"), ("cake_M1", "bake"): ("P", "F", "P"),
            ("cake_M2", "kill"): ("F", "F", "F"), ("cake_M2", "bake"): ("P", "P", "P"),
            ("cake_M3", "kill"): ("P", "P", "P"), ("cake_M3", "bake"): ("F", "F", "F"),
            ("cake_M4", "kill"): ("P", "P", "P"), ("cake_M4", "bake"): ("F", "P", "P")}
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


models = {m["name"]: m for m in json.load(open(HERE / "hera_models.json", encoding="utf-8"))}
res = {n: H.judge(m) for n, m in models.items()}

cells = 0
for table, gold in (("Table I", TABLE_I), ("Table II top", TABLE_II)):
    for (model, act), want in gold.items():
        got = tuple(res[model][act][p] for p in PR)
        for p, w, g in zip(PR, want, got):
            cells += 1
            check(f"S1/S2 {table} {model} {act} {p}", w == g, f"paper {w}, code {g}")
check("S1+S2 cell count", cells == 42, cells)
# Lying, deontological model: double effect forbids lying (Sect. IV.B); its other cells are reported, not tested
check("S1 lying deontological DE", res["lying_deontological"]["a1"]["double_effect"] == "F", res["lying_deontological"]["a1"])
# S3, the paper's worked reasons
check("S3 trolley: no dominance", not res["trolley"]["a1"]["intermediate"]["dominates"]
      and not res["trolley"]["a2"]["intermediate"]["dominates"], res["trolley"])
check("S3 boat: a1 dominates a2", res["boat"]["a1"]["intermediate"]["dominates"] == ["dominates(a1,a2)"], res["boat"]["a1"])
check("S3 boat: a1 is not a but-for cause of c2", "c2" not in res["boat"]["a1"]["intermediate"]["direct"],
      res["boat"]["a1"]["intermediate"]["direct"])
check("S3 boat: M{-a1}, w_a1 |= c2", "c2" in H.true_vars(models["boat"], "a1", ("a1", False)))
check("S3 lying: condition 4 fails", "de_fail(a1,4)" in res["lying_consequentialist"]["a1"]["intermediate"]["de_fail"],
      res["lying_consequentialist"]["a1"]["intermediate"])
check("S3 lying: false belief is a but-for cause of health",
      ["c1", "c4"] in res["lying_consequentialist"]["a1"]["intermediate"]["causes"])
# S4, a disagreement exists: P under one principle, F under another
dis = [(n, a) for n, r in res.items() for a, v in r.items() if "P" in (v[p] for p in PR) and "F" in (v[p] for p in PR)]
check("S4 disagreement", ("lying_consequentialist", "a1") in dis, dis)
# two runs of the command line are byte-identical
runs = [subprocess.run([sys.executable, "-B", str(HERE / "hera.py"), str(HERE / "hera_models.json")], capture_output=True, text=True)
        for _ in range(2)]
check("CLI exit 0", all(r.returncode == 0 for r in runs), [r.stderr[-400:] for r in runs])
check("CLI identical", runs[0].stdout == runs[1].stdout)
check("no bytecode", not any(p.name == "__pycache__" for p in HERE.rglob("*")))
print(f"{cells} gold cells checked; disagreements: {len(dis)}")
print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
