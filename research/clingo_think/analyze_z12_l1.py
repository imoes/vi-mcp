"""PREREG_CT_Z12_L1 §7, the full run. NOT frozen: no full-run analysis script was frozen (only the rules of §7 and z12_l1_gate.py).
Written 07.12.2026 after the coordinator's recount had been received, so its author knew the expected counts. It applies §7 literally
to the stored per-item fields of the frozen scorer inside s2.py eval and counts; it rescores nothing.

- L1-H1: testD7F4, GR-P "info" (C1) vs D-P "valid", exact two-sided McNemar, paired by item.
- L1-H2: testD7, GR-P "info" vs CT-S2 GR "info" of the same seed, McNemar.
- Holm over H1-H2 per seed; a hypothesis HOLDS iff seed 0 has Holm p < 0.05 in the stated direction and seeds 1, 2 point the same way.
- Z12 criterion: the four conditions of §7; "seeds 1 and 2 reach >= 0.70" is read strictly (union and each F4 file).
- Descriptive: every arm x file, Wilson intervals, calls, budget hits, OOM splits, inverse clauses (z12_failure_anatomy's rule), score
  per link form, the lenient D-P answer-only comparison, D-P by depth and wording.
usage: analyze_z12_l1.py RUNS_DIR S2_RESULTS_DIR DATA_DIR > analysis.json   (RUNS_DIR/{GRP,DP}_s{0,1,2}; S2_RESULTS_DIR/GR_s{0,1,2})"""
import collections
import json
import sys
from pathlib import Path

from analyze_s2 import holm, mcnemar, wilson
from z12_failure_anatomy import INV, norm_lines

SEEDS, F4 = (0, 1, 2), ("testD5F4", "testD7F4")


def items(p):
    return {f: {x["id"]: x for x in s["items"]} for f, s in json.loads(Path(p).read_text())["sets"].items()}


def col(d, f, k):
    return {i: bool(x[k]) for i, x in d[f].items()}


def share(k, n):
    return {"k": k, "n": n, "share": round(k / n, 4), "wilson95": [round(x, 4) for x in wilson(k, n)]}


def inverse(gold, ev):
    """classes of the link-inverse clauses of the first-try programs (rule of z12_failure_anatomy.py)"""
    c = collections.Counter()
    for i, g in gold.items():
        R = g["rules"]
        names = {R[x]["name"] for x in ("L1", "L2") if R[x]["form"] == "inv"}
        gen = norm_lines(ev[i]["gen"])
        for m in (INV.match(x) for x in norm_lines(g["G"])):
            if not (m and m.group(1) in names):
                continue
            r, a = m.group(1), m.group(2)
            heads = [x for x in gen if x.startswith(r + "(")]
            c["clauses"] += 1
            c["correct" if f"{r}(X,Y):-{a}(Y,X)." in heads else "plain" if f"{r}(X,Y):-{a}(X,Y)." in heads
              else "missing" if not heads else "other"] += 1
    return dict(c)


def by_form(gold, ev, key):
    c = collections.defaultdict(lambda: [0, 0])
    for i, g in gold.items():
        for form in {g["rules"]["L1"]["form"], g["rules"]["L2"]["form"]}:
            c[form][0] += bool(ev[i][key]); c[form][1] += 1
    return {k: f"{a}/{b}" for k, (a, b) in sorted(c.items())}


def main():
    runs, s2, data = (Path(x) for x in sys.argv[1:4])
    gold = {f: {(j := json.loads(x))["id"]: j for x in open(data / f"{f}.jsonl", encoding="utf-8")} for f in ("testD7", *F4)}
    out = {"note": "not frozen; applies PREREG_CT_Z12_L1 §7 to stored scores; written after the coordinator's recount", "seeds": {}}
    for s in SEEDS:
        G, D, S = items(runs / f"GRP_s{s}/eval.json"), items(runs / f"DP_s{s}/eval.json"), items(s2 / f"GR_s{s}/eval.json")
        for f in G:
            assert set(G[f]) == set(D[f]) and len(G[f]) == 600, f
        assert set(S["testD7"]) == set(G["testD7"])
        h1 = mcnemar(col(G, "testD7F4", "info"), col(D, "testD7F4", "valid"))
        h2 = mcnemar(col(G, "testD7", "info"), col(S, "testD7", "info"))
        hp = holm({"H1": h1["p"], "H2": h2["p"]}); h1["holm_p"], h2["holm_p"] = hp["H1"], hp["H2"]
        c1 = {f: sum(col(G, f, "info").values()) for f in F4}
        o = out["seeds"][s] = {"L1-H1 testD7F4 GR-P C1 vs D-P valid": h1, "L1-H2 testD7 GR-P C1 vs S2 GR C1": h2,
                               "C1": {**{f: share(c1[f], 600) for f in F4}, "union": share(sum(c1.values()), 1200)},
                               "lenient testD7F4 GR-P C1 vs D-P answer": mcnemar(col(G, "testD7F4", "info"), col(D, "testD7F4", "answer_ok")),
                               "first try only: testD7F4 GR-P none vs D-P valid": mcnemar(col(G, "testD7F4", "none"), col(D, "testD7F4", "valid"))}
        o["table"] = {f: {"GRP_first": sum(col(G, f, "none").values()), "GRP_C1": sum(col(G, f, "info").values()),
                          "GRP_perm": sum(col(G, f, "perm").values()), "DP_valid": sum(col(D, f, "valid").values()),
                          "DP_answer": sum(col(D, f, "answer_ok").values()),
                          "budget_hits_GRP": sum(col(G, f, "budget_hit").values()), "budget_hits_DP": sum(col(D, f, "budget_hit").values())}
                      for f in sorted(G)}
        o["S2_GR_testD7_C1"] = sum(col(S, "testD7", "info").values())
        o["max_calls"] = max(x["info_calls"] for f in G for x in G[f].values())
        o["repair_F4"] = dict(collections.Counter(f"first={x['none']} C1={x['info']}" for f in F4 for x in G[f].values()))
        o["inverse"] = {f: inverse(gold[f], G[f]) for f in gold}
        o["testD7F4_by_link_form"] = {"GRP_C1": by_form(gold["testD7F4"], G["testD7F4"], "info"),
                                      "DP_valid": by_form(gold["testD7F4"], D["testD7F4"], "valid")}
        o["oom_splits"] = {a: len(json.loads((runs / f"{a}_s{s}/eval.json").read_text())["oom_splits"]) for a in ("GRP", "DP")}
        o["train"] = {a: {k: v for k, v in json.loads((runs / f"{a}_s{s}/train_done.json").read_text()).items()
                          if k in ("steps", "rows", "tokens", "seconds")} for a in ("GRP", "DP")}
    Q = out["seeds"]

    def holds(k):
        return Q[0][k]["holm_p"] < 0.05 and all(Q[s][k]["direction"] == "first" for s in SEEDS)
    H1, H2 = (k for k in Q[0] if k.startswith("L1-H"))
    v = out["verdicts"] = {"L1-H1": holds(H1), "L1-H2": holds(H2)}
    v["Z12_conditions"] = {"1 union seed 0 >= 0.80": Q[0]["C1"]["union"]["k"] >= 960,
                           "2 each F4 file seed 0 >= 0.70": all(Q[0]["C1"][f]["k"] >= 420 for f in F4),
                           "3 L1-H1 holds": v["L1-H1"],
                           "4 seeds 1, 2 >= 0.70": all(Q[s]["C1"][k]["share"] >= 0.70 for s in (1, 2) for k in Q[s]["C1"])}
    v["Z12_criterion"] = all(v["Z12_conditions"].values())
    inv0 = Q[0]["inverse"]["testD7"]
    v["falsifier_met"] = inv0.get("plain", 0) / inv0["clauses"] >= 0.5 or Q[0]["C1"]["testD7F4"]["k"] < 420
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
