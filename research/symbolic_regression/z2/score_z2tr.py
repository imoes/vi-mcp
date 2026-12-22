"""DRAFT for PREREG_Z2_TR (docs/PREREG_Z2_TR_draft.md) — NOT frozen. Per (task, seed s), CENSOR 15,100:
  T   as score_z2hy.py: index of the first verified teacher sample among K = 8; a pair with fewer than 8 rows and none verified is
      missing (CENSOR, listed);
  TR  T's value if the teacher verified; else 8 + repair_evals if the repair (repair_tr.py, cap R) verified; else
      8 + repair_evals + binder-G2's evals (the TB run of PREREG_Z2_HY, binder_g2.py unchanged and deterministic, so it is reused,
      not rerun) if that run solved and the sum is below CENSOR; else CENSOR. A missing repair or binder file is CENSOR, listed.
  G   gp2 U, score_portfolio.gval (unchanged).
Task value = median over seeds 0-9.
Primary: Z2 count of TR (TR median < G median); met iff >= 35 of 40.
Secondary: TR against TH (TH task medians read from score_z2hy.py's output JSON): scipy wilcoxon(TR, TH, alternative="less",
zero_method="wilcox"), alpha 0.05; plus the count of tasks fewer / tie / more.
Descriptive: repair pairs, repair solves, repair evaluations, the tasks whose TR median differs from TH's.
usage: score_z2tr.py TASKS_PY TEACHER.jsonl TR_DIR TB_DIR GP2_DIR Z2HY_RESULT.json
"""
import importlib.util
import json
import os
import statistics as st
import sys

from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "binder_g"))
from score_portfolio import CENSOR, gval  # noqa: E402

K, SEEDS = 8, range(10)


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def main(tasks_py, teacher, trd, tbd, g2, hy):
    spec = importlib.util.spec_from_file_location("bt", tasks_py); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    tasks = sorted(m.TASKS)
    rows = {}
    for line in open(teacher):
        r = json.loads(line); rows.setdefault((r["task"], r["seed"]), []).append(r)
    val, missing, rep = {"TR": {}, "G": {}}, [], {"pairs": 0, "solved": 0, "evals": 0}
    for t in tasks:
        for s in SEEDS:
            rs = sorted(rows.get((t, s), []), key=lambda r: r["sample"])
            first = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
            g = load(os.path.join(g2, f"{t}_{s}_U.json"))
            if g is None:
                missing.append(f"G {t} {s}")
            val["G"][(t, s)] = gval(g)
            if first is not None:
                val["TR"][(t, s)] = first; continue
            if len(rs) < K:
                missing.append(f"teacher {t} {s} ({len(rs)} rows)"); val["TR"][(t, s)] = CENSOR; continue
            rp = load(os.path.join(trd, f"{t}_{s}.json"))
            if rp is None:
                missing.append(f"TR {t} {s}"); val["TR"][(t, s)] = CENSOR; continue
            rep["pairs"] += 1; rep["evals"] += rp["repair_evals"]
            if rp["solved"]:
                rep["solved"] += 1; val["TR"][(t, s)] = K + rp["repair_evals"]; continue
            b = load(os.path.join(tbd, f"{t}_{s}.json"))
            if b is None:
                missing.append(f"TB {t} {s}")
            v = K + rp["repair_evals"] + b["evals"] if b and b.get("solved") else CENSOR
            val["TR"][(t, s)] = v if v < CENSOR else CENSOR
    med = {a: {t: st.median(v[(t, s)] for s in SEEDS) for t in tasks} for a, v in val.items()}
    th = json.load(open(hy))["task_medians"]["TH"]
    d = [med["TR"][t] - th[t] for t in tasks]
    if all(x == 0 for x in d):
        sec = {"statistic": None, "p_one_sided": None}
    else:
        w = wilcoxon([med["TR"][t] for t in tasks], [th[t] for t in tasks], alternative="less", zero_method="wilcox")
        sec = {"statistic": float(w.statistic), "p_one_sided": float(w.pvalue)}
    sec.update({"fewer": sum(x < 0 for x in d), "tie": sum(x == 0 for x in d), "more": sum(x > 0 for x in d),
                "holds": sec["p_one_sided"] is not None and sec["p_one_sided"] < 0.05,
                "tasks_differing": {t: [med["TR"][t], th[t]] for t in tasks if med["TR"][t] != th[t]}})
    n = sum(med["TR"][t] < med["G"][t] for t in tasks)
    print(json.dumps({"tasks": len(tasks), "CENSOR": CENSOR, "Z2": {"arm": "TR", "fewer_than_G": n, "needed": 35, "met": n >= 35},
                      "TR_vs_TH": sec, "repair": rep, "missing": missing, "task_medians": med}, indent=1, sort_keys=True,
                     default=str))


if __name__ == "__main__":
    main(*sys.argv[1:7])
