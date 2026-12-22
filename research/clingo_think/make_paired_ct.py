"""Item-level paired result tables for the examiner artifact (CT S0, S1A, S1B, A2-cal2): one CSV row per unit with every arm's outcome.
Pure re-tabulation of the stored per-item records; no scoring rule is changed (D validity = check_d_traces.check, as published).
usage: make_paired_ct.py ARTIFACT_DIR   (reads ARTIFACT_DIR/{DATA,RESULTS}/..., writes ARTIFACT_DIR/RESULTS/paired/*.csv)"""
import csv
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_d_traces as CD  # noqa: E402
import s2_score as SC  # noqa: E402

A = Path(sys.argv[1])
OUT = A / "RESULTS" / "paired"
OUT.mkdir(parents=True, exist_ok=True)


def jl(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        return [json.loads(ln) for ln in f]


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


# S0: unit = item (100), cluster = deduction ("pair"); arms Pcot, P, C1, C1sim (C0 = C1's first call: calls[0])
recs = jl(A / "RESULTS/s0/s0a_shard0.jsonl") + jl(A / "RESULTS/s0/s0a_shard1.jsonl")
by = {(r["arm"], r["id"]): r for r in recs}
ids = sorted({r["id"] for r in recs})
rows = []
for i in ids:
    r0 = by[("C1", i)]
    rows.append([i, r0["pair"], r0["depth"], r0["surface"]] +
                [int(by[(a, i)]["correct"]) for a in ("Pcot", "P", "C1", "C1sim")] +
                [int(by[(a, i)]["budget_hit"]) for a in ("Pcot", "P", "C1", "C1sim")])
write("s0_items.csv", ["id", "deduction", "depth", "surface", "Pcot", "P", "C1", "C1sim",
                       "budget_Pcot", "budget_P", "budget_C1", "budget_C1sim"], rows)


def eval_sets(p):
    e = json.load(open(p)) if not str(p).endswith(".gz") else json.load(gzip.open(p))
    return e["sets"]


# S1A: unit = item per test set and seed; arms D, G, GR (none/rep/perm); 10 seeds
rows = []
for seed in range(10):
    ev = {arm: eval_sets(A / f"RESULTS/s1a/{arm}_s{seed}/{arm}_s{seed}.eval.json.gz") for arm in ("D", "G", "GR")}
    for t in sorted(ev["D"]):
        g = {arm: {x["id"]: x for x in ev[arm][t]["items"]} for arm in ev}
        for i in sorted(g["D"]):
            rows.append([seed, t, i, i.rsplit("-", 1)[0], g["D"][i].get("surface", ""),
                         int(bool(g["D"][i].get("none"))), int(bool(g["G"][i].get("none"))),
                         int(bool(g["GR"][i].get("none"))), int(bool(g["GR"][i].get("rep"))), int(bool(g["GR"][i].get("perm")))])
write("s1a_items.csv", ["seed", "set", "id", "deduction", "surface", "D", "G", "GR_none", "GR_rep", "GR_perm"], rows)

# S1B: unit = item per test set and seed; D solved + D trace valid, G solved + G equal to gold, GR none/rep/perm
gold = {it["id"]: it for t in ("testI", "testD5", "testD7") for it in jl(A / f"DATA/s1b/{t}.jsonl")}


def norm(p):
    return [" ".join(ln.split()) for ln in p.strip().splitlines() if ln.strip() and not ln.strip().startswith("%")]


rows = []
for seed in range(3):
    ev = {arm: eval_sets(A / f"RESULTS/s1b/{arm}_s{seed}.eval.json") for arm in ("D", "G", "GR")}
    for t in ("testI", "testD5", "testD7"):
        g = {arm: {x["id"]: x for x in ev[arm][t]["items"]} for arm in ev}
        for i in sorted(g["D"]):
            d, gg, gr = g["D"][i], g["G"][i], g["GR"][i]
            rows.append([seed, t, i, i.rsplit("-", 1)[0], d["surface"], d["depth"],
                         int(bool(d.get("none"))), int(CD.check(gold[i], d["gen"])["valid"]), int(bool(d["budget_hit"])),
                         int(bool(gg.get("none"))), int(norm(gg["gen"]) == norm(gold[i]["G"])), int(bool(gg["budget_hit"])),
                         int(bool(gr.get("none"))), int(bool(gr.get("rep"))), int(bool(gr.get("perm")))])
write("s1b_items.csv", ["seed", "set", "id", "deduction", "surface", "depth", "D_solved", "D_trace_valid", "D_budget_hit",
                        "G_solved", "G_equals_gold", "G_budget_hit", "GR_none", "GR_rep", "GR_perm"], rows)

# A2-cal2: unit = item of calI / calT7; one arm (D), seed 90; valid, answer_ok, first bad step
ev = json.load(gzip.open(A / "RESULTS/a2cal2/D_k20_s90/D_k20_s90.eval.json.gz"))
rows = []
for s in ("calI", "calT7"):
    items = {it["id"]: it for it in jl(A / f"DATA/a2cal2/{s}.jsonl.gz")}
    for r in ev["sets"][s]["items"]:
        c = SC.check_trace(items[r["id"]], r["gen"])
        rows.append([s, r["id"], items[r["id"]]["depth"], int(c["valid"]), int(c["answer_ok"]), c["steps"], c["first_bad"] or ""])
write("a2cal2_items.csv", ["set", "id", "depth", "valid", "answer_ok", "steps", "first_bad_step"], rows)
