"""CT S2 (Qwen part) analysis, written 29.11.2026 AFTER the seed-0 runs ended and after their raw count lines (runs/queue.log)
had been seen. NOT frozen code. It implements PREREG_CT_S2.md (sha fb91be81…) "Hypotheses" and "Descriptive" literally; every
rule below cites the prereg line. The scores themselves come from the frozen scorer inside s2.py eval (the per-item fields
"valid" / "none" / "info" / "perm" / "answer_ok" / "report"); this script only counts and tests.

- H1 (primary): testD7, G "none" vs D "valid" — exact two-sided McNemar, paired by item.
- H2: testD7, Diter "valid" vs D "valid" — McNemar.
- H3: testD5 ∪ testD7, items whose GR FIRST try is flagged (s2.flagged: anything but exactly one answer without remarks; the regex
  is read from s2.py and checked to be the frozen one) — GR "info" vs GR "perm", McNemar; unflagged wrong first tries counted.
- Holm over H1–H3 (the prereg says "Holm over H1–H4"; H4 is "not Holm-adjusted; equivalence logic", so the Holm family has the
  three tests H1–H3 — this reading is stated in the output).
- H4: G "none" share testT7 minus testI, Newcombe hybrid-score 95 % interval (Newcombe 1998, method 10); holds in seed 0 if the
  lower bound > -0.05.
- A hypothesis HOLDS only if Holm p < 0.05 in seed 0 AND the same direction in seeds 1 and 2: with seed 0 only, every verdict is
  "seed 0 only; replication pending".
- Undertraining guard: seed-0 testI primary share < 0.5 → "not learned in one epoch".
- Descriptive: every arm × file × condition; answer-only raw and chance-corrected (sum over items of (hit - 1/n)/(1 - 1/n));
  budget hits; template shift (testD7 vs testT7); distribution shift (testA5 vs testD5); D first invalid step; Diter rejections and
  failure classes; GR report classes; primary score by link rule form (L1/L2 forms of the item); training seconds; oom_splits.
usage: analyze_s2.py RUNS_DIR DATA_DIR [SEEDS=0]   (RUNS_DIR/<arm>_s<seed>/eval.json + train_done.json; DATA_DIR = the S2 data)"""
import ast
import collections
import json
import math
import re
import sys
from pathlib import Path

from scipy.stats import binomtest, norm

HERE = Path(__file__).resolve().parent
ARMS = ("D", "Diter", "G", "GR")
FILES = ("testI", "testD5", "testD7", "testT7", "testA5")
PRIMARY = {"D": "valid", "Diter": "valid", "G": "none", "GR": "none"}


def frozen_flag_regex():
    src = (HERE / "s2.py").read_text()
    m = re.search(r'def flagged\(report\):\n\s+""".*?"""\n\s+return not re\.fullmatch\(r"(.+?)", report\)', src, re.S)
    return m.group(1)


FLAG_RE = frozen_flag_regex()
assert FLAG_RE == r"answer/1 holds for e\d+\.", FLAG_RE


def flagged(report):
    return not re.fullmatch(FLAG_RE, report)


def mcnemar(a, b):
    f = sum(1 for k in a if a[k] and not b[k]); s = sum(1 for k in a if b[k] and not a[k])
    return {"first_only": f, "second_only": s, "p": binomtest(f, f + s, 0.5).pvalue if f + s else 1.0,
            "direction": "first" if f > s else "second" if s > f else "tie"}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def newcombe_diff(k1, n1, k2, n2):
    """95 % interval for p1 - p2 (independent), Newcombe 1998 method 10 (hybrid score)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1); l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def holm(ps):
    order = sorted(ps, key=lambda k: ps[k]); m = len(ps); out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k])); out[k] = run
    return out


def load(runs, arm, seed):
    p = Path(runs) / f"{arm}_s{seed}" / "eval.json"
    return json.loads(p.read_text()) if p.exists() else None


def main():
    runs, data = sys.argv[1], Path(sys.argv[2])
    seeds = [int(s) for s in (sys.argv[3] if len(sys.argv) > 3 else "0").split(",")]
    items = {f: {json.loads(ln)["id"]: json.loads(ln) for ln in open(data / f"{f}.jsonl", encoding="utf-8")} for f in FILES}
    res = {"note": "analysis written after the seed-0 count lines were seen; not frozen; implements PREREG_CT_S2.md literally",
           "holm_family": "H1-H3 (H4 is not Holm-adjusted per the prereg)", "seeds": {}}
    for seed in seeds:
        ev = {arm: load(runs, arm, seed) for arm in ARMS}
        missing = [a for a, v in ev.items() if v is None]
        if [a for a in ("D", "G", "GR") if a in missing]:
            res["seeds"][seed] = {"missing": missing}; continue
        arms = [a for a in ARMS if a not in missing]  # PREREG_CT_S2_AMEND1: D-iter is not run for seeds 1 and 2
        by = {arm: {f: {x["id"]: x for x in ev[arm]["sets"][f]["items"]} for f in FILES} for arm in arms}
        out = res["seeds"][seed] = {}
        if missing:
            out["missing_arms"] = missing
        # descriptive table
        desc = {}
        for arm in arms:
            conds = [PRIMARY[arm]] + (["info", "perm"] if arm == "GR" else ["info"] if arm == "G" else [])
            for f in FILES:
                rows = list(by[arm][f].values()); n = len(rows)
                cc = sum((x["answer_ok"] - 1 / x["n_cand"]) / (1 - 1 / x["n_cand"]) for x in rows if x["n_cand"] > 1)
                desc[f"{arm}/{f}"] = {"n": n, **{c: sum(bool(x.get(c)) for x in rows) for c in conds},
                                      "answer_ok": sum(x["answer_ok"] for x in rows), "answer_ok_chance_corrected": round(cc, 2),
                                      "budget_hits": sum(bool(x.get("budget_hit")) for x in rows)}
        out["descriptive"] = desc
        # tests
        D7 = "testD7"
        h1 = mcnemar({k: bool(v["none"]) for k, v in by["G"][D7].items()}, {k: bool(v["valid"]) for k, v in by["D"][D7].items()})
        h2 = mcnemar({k: bool(v["valid"]) for k, v in by["Diter"][D7].items()}, {k: bool(v["valid"]) for k, v in by["D"][D7].items()}) \
            if "Diter" in by else {"p": 1.0, "not_tested": "PREREG_CT_S2_AMEND1"}
        fl, unfl_wrong = {}, 0
        for f in ("testD5", "testD7"):
            for k, v in by["GR"][f].items():
                if flagged(v["report"]):
                    fl[f"{f}/{k}"] = v
                elif not v["none"]:
                    unfl_wrong += 1
        h3 = mcnemar({k: bool(v["info"]) for k, v in fl.items()}, {k: bool(v["perm"]) for k, v in fl.items()})
        h3.update({"flagged_items": len(fl), "unflagged_wrong_first_tries": unfl_wrong})
        hp = holm({"H1": h1["p"], "H2": h2["p"], "H3": h3["p"]})
        for name, h in (("H1", h1), ("H2", h2), ("H3", h3)):
            h["holm_p"] = hp[name]
        kT = sum(bool(v["none"]) for v in by["G"]["testT7"].values()); nT = len(by["G"]["testT7"])
        kI = sum(bool(v["none"]) for v in by["G"]["testI"].values()); nI = len(by["G"]["testI"])
        d, lo, hi = newcombe_diff(kT, nT, kI, nI)
        h4 = {"T7": f"{kT}/{nT}", "I": f"{kI}/{nI}", "diff": round(d, 4), "newcombe95": [round(lo, 4), round(hi, 4)],
              "seed0_condition_lower_gt_-0.05": lo > -0.05}
        out["tests"] = {"H1 testD7 G none > D valid": h1, "H2 testD7 Diter valid > D valid": h2,
                        "H3 D5+D7 flagged: GR info > GR perm": h3, "H4 G none: T7 >= I - 0.05": h4}
        out["guard_testI_primary_share"] = {arm: round(desc[f"{arm}/testI"][PRIMARY[arm]] / desc[f"{arm}/testI"]["n"], 4)
                                           for arm in arms}
        out["guard_not_learned"] = [a for a, s in out["guard_testI_primary_share"].items() if s < 0.5]
        # further descriptives
        out["D_first_bad_step"] = dict(sorted(collections.Counter(
            v.get("first_bad") for v in by["D"][D7].values() if not v["valid"]).items(), key=lambda kv: (kv[0] is None, kv[0] or 0)))
        if "Diter" in by:
            out["Diter_fail_classes_testD7"] = dict(collections.Counter(v.get("fail") for v in by["Diter"][D7].values() if not v["valid"]))
            out["Diter_rejections_testD7"] = dict(sorted(collections.Counter(v.get("rejections") for v in by["Diter"][D7].values()).items()))
        rep = collections.Counter()
        for f in ("testD5", "testD7"):
            for v in by["GR"][f].values():
                rep[re.sub(r"e\d+", "eN", re.sub(r"\b\d+\b", "N", v["report"]))[:60]] += 1
        out["GR_first_try_report_classes_D5D7"] = dict(rep.most_common(12))
        forms = collections.defaultdict(lambda: collections.Counter())
        for arm in arms:
            for k, v in by[arm][D7].items():
                r = ast.literal_eval(items[D7][k]["rules"]) if isinstance(items[D7][k]["rules"], str) else items[D7][k]["rules"]
                key = f"{r['L1']['form']}+{r['L2']['form']}"
                forms[arm][(key, "n")] += 1; forms[arm][(key, "ok")] += bool(v[PRIMARY[arm]])
        out["testD7_primary_by_link_forms"] = {arm: {k: f"{c[(k, 'ok')]}/{c[(k, 'n')]}" for k in sorted({kk for kk, _ in c})}
                                              for arm, c in forms.items()}
        out["train"] = {}
        for arm in arms:
            td = json.loads((Path(runs) / f"{arm}_s{seed}" / "train_done.json").read_text())
            out["train"][arm] = {k: td.get(k) for k in ("steps", "seconds", "tokens", "rows")} | {"oom_splits": ev[arm].get("oom_splits")}
    res["verdicts"] = ("seed 0 only: no hypothesis can HOLD before seeds 1 and 2 (PREREG_CT_S2.md: same direction in seeds 1 and 2)"
                       if seeds == [0] else "see tests per seed")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
