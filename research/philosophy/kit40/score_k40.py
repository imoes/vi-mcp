"""Kit 40 scorer (PREREG_kit40): the locked evaluation (A) and the reader+solver comparison (B) on the same 320 items.

usage: score_k40.py SEED_PKG EVAL_KIT40.jsonl REPORT.json NAME=FULL_ANSWERS.jsonl,READER_ANSWERS.jsonl [...]   -> JSON on stdout
  NAME is run35, run35s43, s44, s45 or s46. REPORT.json is build_kit40's report (its training_overlap list).

Per adapter and rendering (L literal, H construction family):
  arm1  world_exact of the full answer, only for tuned_finish "stop": kit 37's rule (duties exact, no wrong or missing answer
        value) and no answer for a subject outside the gold subjects (the extra-subject rule of score_k36_v2)
  arm2  the reader answer's Facts block (text before "Statements:", kit 37's atoms_of) solved by the seed (philosophy_train.verdict),
        spoken (speak) and scored with the same rule. A reader answer that reached the budget, or an atom list the solver rejects,
        counts as wrong.
  facts_exact (descriptive): the full answer's atoms equal the world's facts as a multiset.
Costs per item: tokens = reader new_tokens / full new_tokens; latency = (reader gpu_wall_s + solver wall time on the scoring host)
/ full gpu_wall_s; memory = reader peak_mem_bytes / full peak_mem_bytes. The medians are taken over all items with both answers.
Decisions (PREREG_kit40 "Decision rules") are made only when all five adapters are given."""
import json
import re
import statistics
import sys
import time
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit37"))
sys.path.insert(0, str(HERE.parent / "kit36"))
import score_k37 as S  # noqa: E402
from clingo_object import philosophy_train as PT  # noqa: E402

ADAPTERS = ("run35", "run35s43", "s44", "s45", "s46")
FAMILIES = ("F1", "F2", "F3", "F4")
ALPHA = 0.05
LITERAL_PASS = 136           # of 160 = 85 %, the kit 37 control threshold (34/40)
TOKEN_RATIO_MAX = 0.40       # median reader/full new tokens
LATENCY_RATIO_MAX = 0.50     # median (reader GPU wall + solver wall) / full GPU wall


def mcnemar(b, c):
    """exact two-sided McNemar on discordant counts b, c"""
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n)


def holm(ps):
    """Holm-adjusted p-values, same order as given"""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def binom_cdf(k, n, p):
    return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k + 1))


def clopper_pearson(k, n, a=ALPHA):
    def solve(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - binom_cdf(k - 1, n, p) < a / 2)
    upper = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p) > a / 2)
    return [round(lower, 4), round(upper, 4)]


def facts_from(text):
    out = []
    for atom, n in S.atoms_of(text).items():
        m = re.match(r"^(\w+)\((.*)\)$", atom)
        out += [tuple([m.group(1)] + m.group(2).split(","))] * n
    return out


def exact(pkg, gold, text):
    """kit 37's world_exact AND no answer for a subject outside gold['subjects'] (score_k36_v2's repaired contract)"""
    said = PT.parse_verdict(pkg, text)
    return S.world_exact(pkg, gold, text) and not (set(said["answers"]) - set(gold["subjects"]))


def arm2(pkg, gold, ans):
    """(right, solver_error, solver_wall_s)"""
    if ans.get("tuned_finish") == "budget":
        return False, False, 0.0
    facts = list(dict.fromkeys(facts_from(ans.get("tuned", ""))))
    t0 = time.perf_counter()
    try:
        v = PT.verdict(pkg, facts)
    except Exception:  # noqa: BLE001 - a rejected atom list counts as wrong
        return False, True, time.perf_counter() - t0
    wall = time.perf_counter() - t0
    return exact(pkg, gold, PT.speak(pkg, v)), False, wall


def pair_summary(pairs):
    a_only = sum(1 for x, y in pairs if x and not y)
    b_only = sum(1 for x, y in pairs if y and not x)
    return {"n": len(pairs), "first": sum(x for x, _ in pairs), "second": sum(y for _, y in pairs),
            "first_only": a_only, "second_only": b_only, "p": mcnemar(a_only, b_only)}


def block_of(text):
    k = text.find("Statements:")
    if k < 0:
        return None
    e = text.find("\n", k)
    return text if e < 0 else text[:e]


def score_adapter(pkg, items, full, reader, overlap):
    res = {"missing_full": 0, "missing_reader": 0}
    per = {}
    for x in items:
        full_a, read_a = full.get(x["id"]), reader.get(x["id"])
        res["missing_full"] += full_a is None
        res["missing_reader"] += read_a is None
        full_a, read_a = full_a or {}, read_a or {}
        gold, r = x["meta"]["gold"], x["meta"]["subset"]
        a1 = full_a.get("tuned_finish") == "stop" and exact(pkg, gold, full_a.get("tuned", ""))
        a2, err, solver_s = arm2(pkg, gold, read_a) if read_a else (False, False, 0.0)
        world_atoms = S.gold_atoms(x["meta"]["facts"])
        rec = {"id": x["id"], "rendering": r, "family": x["meta"]["family"], "world": x["meta"]["world"], "arm1": a1, "arm2": a2,
               "solver_error": err, "facts_exact": S.atoms_of(full_a.get("tuned", "")) == world_atoms,
               "reader_facts_exact": S.atoms_of(read_a.get("tuned", "")) == world_atoms,
               "full_finish": full_a.get("tuned_finish"), "reader_finish": read_a.get("tuned_finish"),
               "identical_block": bool(read_a) and bool(full_a) and
               (block_of(full_a.get("tuned", "")) or "").strip() == (block_of(read_a.get("tuned", "")) or "\0").strip()}
        if full_a.get("new_tokens") and read_a.get("new_tokens") is not None and full_a.get("gpu_wall_s"):
            rec["token_ratio"] = read_a["new_tokens"] / full_a["new_tokens"]
            rec["latency_ratio"] = (read_a["gpu_wall_s"] + solver_s) / full_a["gpu_wall_s"]
            if full_a.get("peak_mem_bytes") and read_a.get("peak_mem_bytes"):
                rec["memory_ratio"] = read_a["peak_mem_bytes"] / full_a["peak_mem_bytes"]
        rec["solver_wall_s"] = solver_s
        per[x["id"]] = rec
    recs = list(per.values())
    for r in ("L", "H"):
        rr = [p for p in recs if p["rendering"] == r]
        clean = [p for p in rr if p["world"] not in overlap]
        k1, k2 = sum(p["arm1"] for p in rr), sum(p["arm2"] for p in rr)
        res[r] = {"arm1": f"{k1}/{len(rr)}", "arm1_ci95": clopper_pearson(k1, len(rr)) if rr else None,
                  "arm2": f"{k2}/{len(rr)}", "arm2_ci95": clopper_pearson(k2, len(rr)) if rr else None,
                  "arm1_without_training_overlap": f"{sum(p['arm1'] for p in clean)}/{len(clean)}",
                  "arm2_without_training_overlap": f"{sum(p['arm2'] for p in clean)}/{len(clean)}",
                  "facts_exact": f"{sum(p['facts_exact'] for p in rr)}/{len(rr)}",
                  "reader_facts_exact": f"{sum(p['reader_facts_exact'] for p in rr)}/{len(rr)}",
                  "solver_error": sum(p["solver_error"] for p in rr),
                  "full_budget": sum(p["full_finish"] == "budget" for p in rr),
                  "reader_finish": {k: sum(p["reader_finish"] == k for p in rr) for k in ("block_end", "stop", "budget", None)},
                  "identical_block": sum(p["identical_block"] for p in rr),
                  "arm2_vs_arm1": pair_summary([(p["arm1"], p["arm2"]) for p in rr])}
    ps = [res[r]["arm2_vs_arm1"]["p"] for r in ("L", "H")]
    for r, a in zip(("L", "H"), holm(ps)):
        res[r]["arm2_vs_arm1"]["p_holm"] = a
    fam = {}
    for f in FAMILIES:
        by_world = {}
        for p in recs:
            if p["rendering"] == "H" and p["family"] == f:
                by_world.setdefault(p["world"], {})["H"] = p
        for p in recs:
            if p["rendering"] == "L" and p["world"] in by_world:
                by_world[p["world"]]["L"] = p
        pairs = [(d["L"]["arm1"], d["H"]["arm1"]) for d in by_world.values() if "L" in d and "H" in d]
        fam[f] = pair_summary(pairs)
        fam[f]["arm2_H"] = sum(d["H"]["arm2"] for d in by_world.values() if "H" in d)
    for f, a in zip(FAMILIES, holm([fam[f]["p"] for f in FAMILIES])):
        fam[f]["p_holm"] = a
    res["families_L_vs_H"] = fam
    costs = {}
    for key in ("token_ratio", "latency_ratio", "memory_ratio", "solver_wall_s"):
        vals = [p[key] for p in recs if key in p]
        costs[key] = {"n": len(vals), "median": statistics.median(vals) if vals else None,
                      "p90": statistics.quantiles(vals, n=10)[8] if len(vals) >= 10 else None}
    for arm, src in (("full", full), ("reader", reader)):
        rows = [src[i] for i in per if i in src]
        for key in ("new_tokens", "gpu_wall_s", "peak_mem_bytes"):
            vals = [r[key] for r in rows if r.get(key) is not None]
            costs[f"{arm}_{key}_median"] = statistics.median(vals) if vals else None
        vals = [r["peak_mem_bytes"] for r in rows if r.get("peak_mem_bytes") is not None]
        costs[f"{arm}_peak_mem_bytes_max"] = max(vals) if vals else None
    res["costs"] = costs
    return res


def spread(vals):
    return {"values": vals, "mean": statistics.mean(vals), "min": min(vals), "max": max(vals),
            "sd": statistics.stdev(vals) if len(vals) > 1 else None}


def decide(res):
    if not all(a in res for a in ADAPTERS):
        return {"decision": "incomplete: all five adapters are needed"}
    num = lambda s: int(s.split("/")[0])  # noqa: E731
    d = {}
    passes = [num(res[a]["L"]["arm1"]) >= LITERAL_PASS for a in ADAPTERS]
    d["A1_literal"] = ("holds" if all(passes) else "fails" if sum(passes) <= 2 else "seed-dependent") + \
        f" ({sum(passes)} of 5 adapters >= {LITERAL_PASS}/160)"
    d["A2_families"] = {}
    for f in FAMILIES:
        eff = [res[a]["families_L_vs_H"][f]["first_only"] > res[a]["families_L_vs_H"][f]["second_only"]
               and res[a]["families_L_vs_H"][f]["p_holm"] < ALPHA for a in ADAPTERS]
        d["A2_families"][f] = ("structure effect" if sum(eff) >= 4 else "no structure effect detected" if sum(eff) <= 1
                               else "seed-dependent") + f" ({sum(eff)} of 5)"
    d["B1_accuracy"] = {}
    for r in ("L", "H"):
        m = [res[a][r]["arm2_vs_arm1"] for a in ADAPTERS]
        better = sum(x["second_only"] > x["first_only"] and x["p_holm"] < ALPHA for x in m)
        worse = sum(x["first_only"] > x["second_only"] and x["p_holm"] < ALPHA for x in m)
        d["B1_accuracy"][r] = ("reader+solver more accurate" if better >= 4 else "model more accurate" if worse >= 4
                               else "not decided") + f" (better in {better}, worse in {worse} of 5)"
    cheap = [res[a]["costs"]["token_ratio"]["median"] is not None and res[a]["costs"]["latency_ratio"]["median"] is not None
             and res[a]["costs"]["token_ratio"]["median"] <= TOKEN_RATIO_MAX
             and res[a]["costs"]["latency_ratio"]["median"] <= LATENCY_RATIO_MAX for a in ADAPTERS]
    d["B2_cost"] = ("reader+solver cheaper" if all(cheap) else "not cheaper" if not any(cheap) else "seed-dependent") + \
        f" ({sum(cheap)} of 5 adapters: median token ratio <= {TOKEN_RATIO_MAX} and median latency ratio <= {LATENCY_RATIO_MAX})"
    d["seed_spread"] = {f"{r}_{arm}": spread([num(res[a][r][arm]) for a in ADAPTERS]) for r in ("L", "H") for arm in ("arm1", "arm2")}
    return d


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    overlap = set(json.load(open(sys.argv[3]))["training_overlap"])
    res = {}
    for a in sys.argv[4:]:
        name, files = a.split("=", 1)
        f_path, r_path = files.split(",")
        res[name] = score_adapter(pkg, items, {r["id"]: r for r in S.load(f_path)}, {r["id"]: r for r in S.load(r_path)}, overlap)
    print(json.dumps({"runs": res, "decision": decide(res), "training_overlap_worlds": len(overlap)}, indent=1))


if __name__ == "__main__":
    main()
