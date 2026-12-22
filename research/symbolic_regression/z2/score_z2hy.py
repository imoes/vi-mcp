"""PREREG_Z2_HY analysis (frozen with the prereg). Per (task, seed s), with CENSOR 15,100 (score_portfolio.py's convention):
  T   teacher only: 1-based index of the first verified sample among K = 8 (teacher_z2.py rows); none verified -> CENSOR.
  TB  T's value if the teacher verified; else 8 + binder-G2's evals (TB run solved) or CENSOR.
  TH  T's value if the teacher verified; else 8 + binder_g3_prior's evals with the teacher prior (TH run solved) or CENSOR.
  TF  as TH with the filter variant (TF run).
  G   gp2 U: first_solution.evals if solved (score_portfolio.gval, unchanged), else CENSOR.
A missing teacher row set (fewer than 8 rows and none verified), a missing binder or gp2 result counts as CENSOR and is listed.
Task value = median over seeds 0-9.
Z2 (primary, counted): tasks with TH median < G median; met iff >= 35 of 40.
H-HY (secondary): TH < TF on task medians, scipy wilcoxon(alternative="less", zero_method="wilcox") — ordering vs filter.
Descriptive: the Z2 count for T, TB, TF; TB vs TH (wilcoxon, same call, no decision); teacher verified (task, seed) pairs.
usage: score_z2hy.py TASKS_PY TEACHER.jsonl TB_DIR TH_DIR TF_DIR GP2_DIR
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


def main(tasks_py, teacher, tb, th, tf, g2):
    spec = importlib.util.spec_from_file_location("bt", tasks_py); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    tasks = sorted(m.TASKS)
    rows = {}
    for line in open(teacher):
        r = json.loads(line); rows.setdefault((r["task"], r["seed"]), []).append(r)
    val, missing = {a: {} for a in ("T", "TB", "TH", "TF", "G")}, []
    for t in tasks:
        for s in SEEDS:
            rs = sorted(rows.get((t, s), []), key=lambda r: r["sample"])
            first = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
            if first is None and len(rs) < K:
                missing.append(f"teacher {t} {s} ({len(rs)} rows)")
            val["T"][(t, s)] = first if first is not None else CENSOR
            for arm, d in (("TB", tb), ("TH", th), ("TF", tf)):
                if first is not None:
                    val[arm][(t, s)] = first; continue
                b = load(os.path.join(d, f"{t}_{s}.json"))
                if b is None:
                    missing.append(f"{arm} {t} {s}")
                val[arm][(t, s)] = K + b["evals"] if b and b.get("solved") and K + b["evals"] < CENSOR else CENSOR
            g = load(os.path.join(g2, f"{t}_{s}_U.json"))
            if g is None:
                missing.append(f"G {t} {s}")
            val["G"][(t, s)] = gval(g)
    med = {a: {t: st.median(v[(t, s)] for s in SEEDS) for t in tasks} for a, v in val.items()}
    count = {a: sum(med[a][t] < med["G"][t] for t in tasks) for a in ("T", "TB", "TH", "TF")}

    def wx(x, y):
        d = [med[x][t] - med[y][t] for t in tasks]
        if all(v == 0 for v in d):
            return {"statistic": None, "p_one_sided": None, "fewer": 0, "more": 0, "tie": len(d)}
        w = wilcoxon([med[x][t] for t in tasks], [med[y][t] for t in tasks], alternative="less", zero_method="wilcox")
        return {"statistic": float(w.statistic), "p_one_sided": float(w.pvalue), "fewer": sum(v < 0 for v in d),
                "more": sum(v > 0 for v in d), "tie": sum(v == 0 for v in d)}

    h = wx("TH", "TF"); h["holds"] = h["p_one_sided"] is not None and h["p_one_sided"] < 0.05
    out = {"tasks": len(tasks), "seeds": len(SEEDS), "CENSOR": CENSOR,
           "Z2": {"arm": "TH", "fewer_than_G": count["TH"], "needed": 35, "met": count["TH"] >= 35},
           "H_HY_TH_lt_TF": h,
           "descriptive": {"Z2_count_by_arm": count, "TB_vs_TH": wx("TH", "TB"),
                           "teacher_verified_pairs": sum(v < CENSOR for v in val["T"].values()),
                           "solved_seeds_by_arm": {a: sum(v < CENSOR for v in val[a].values()) for a in val}},
           "missing": missing, "task_medians": med}
    print(json.dumps(out, indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:7])
