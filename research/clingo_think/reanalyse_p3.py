"""EXPLORATORY re-analysis for the disputation of the external review P3 (docs/DISPUTATION_P3.md); not pre-registered, no new run.

The review's must-fix 6: the CT tests count items, but every deduction appears in two surfaces (sym, nl), so item-level McNemar
tests treat paired surfaces as independent. This script repeats the CT S0 and S1B primary comparisons at the deduction level and
adds what the review asks to report next to them: final-answer and validity outcomes for both arms, output length, budget hits.

Deduction level: per deduction, score = number of its two surfaces solved (0, 1, 2) per arm; d = score(first) - score(second);
exact two-sided sign test over deductions with d != 0 (binomial, p = 0.5), as the cluster-level counterpart of the item McNemar.
Validity: D = trace valid by check_d_traces.check (every step a rule instance with known premises, gold goal chain, gold answer);
G = the generated program equals the gold program G line by line after whitespace normalisation (a strict proxy: an exact gold
program is semantically correct; a non-identical program may still be correct, so this undercounts G).
usage: reanalyse_p3.py S0_ITEMS S0_SHARD... -- S1B_DATA_DIR S1B_EVAL_DIR OUT.json"""
import collections
import json
import sys
from pathlib import Path

from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_d_traces as CD  # noqa: E402


def sign_test(pairs):
    """pairs: list of (a, b) scores per deduction -> counts and exact two-sided p."""
    pos = sum(1 for a, b in pairs if a > b)
    neg = sum(1 for a, b in pairs if a < b)
    p = binomtest(pos, pos + neg, 0.5).pvalue if pos + neg else 1.0
    return {"deductions": len(pairs), "first_more": pos, "second_more": neg, "ties": len(pairs) - pos - neg, "p_two_sided": p}


def item_mcnemar(a, b):
    f = sum(1 for k in a if a[k] and not b[k])
    s = sum(1 for k in a if b[k] and not a[k])
    return {"first_only": f, "second_only": s, "p_two_sided": binomtest(f, f + s, 0.5).pvalue if f + s else 1.0}


def norm_prog(p):
    return [" ".join(ln.split()) for ln in p.strip().splitlines() if ln.strip() and not ln.strip().startswith("%")]


def s0(items_path, shards):
    recs = [json.loads(ln) for f in shards for ln in open(f)]
    by = {(r["arm"], r["id"]): r for r in recs}
    pair = {r["id"]: r["pair"] for r in recs}
    ids = sorted({r["id"] for r in recs})
    out = {"records": len(recs), "items": len(ids), "deductions": len(set(pair.values()))}
    for first, second in (("C1", "Pcot"), ("C1", "P")):  # C0 is C1's first call, not a record of its own
        a = {i: by[(first, i)]["correct"] for i in ids}
        b = {i: by[(second, i)]["correct"] for i in ids}
        score = collections.defaultdict(lambda: [0, 0])
        for i in ids:
            score[pair[i]][0] += a[i]
            score[pair[i]][1] += b[i]
        out[f"{first}_vs_{second}"] = {"item_level": item_mcnemar(a, b), "deduction_level": sign_test(list(score.values()))}
    out["per_arm"] = {}
    for arm in sorted({r["arm"] for r in recs}):
        rs = [r for r in recs if r["arm"] == arm]
        out["per_arm"][arm] = {"n": len(rs), "correct": sum(r["correct"] for r in rs), "budget_hits": sum(r["budget_hit"] for r in rs),
                               "mean_tokens": round(sum(r["tokens"] for r in rs) / len(rs), 1)}
    return out


def s1b(data_dir, eval_dir):
    gold = {}
    for t in ("testI", "testD5", "testD7"):
        for ln in (Path(data_dir) / f"{t}.jsonl").read_text(encoding="utf-8").splitlines():
            it = json.loads(ln)
            gold[it["id"]] = it
    out = {}
    for seed in (0, 1, 2):
        ev = {arm: json.load(open(Path(eval_dir) / f"{arm}_s{seed}.eval.json")) for arm in ("D", "G", "GR")}
        so = out[f"seed{seed}"] = {"budget_tokens": {arm: ev[arm]["budget"] for arm in ev}}
        for t in ("testI", "testD5", "testD7"):
            rows = {arm: {x["id"]: x for x in ev[arm]["sets"][t]["items"]} for arm in ev}
            ids = sorted(rows["D"])
            dsolved = {i: bool(rows["D"][i].get("none")) for i in ids}
            gsolved = {i: bool(rows["G"][i].get("none")) for i in ids}
            dvalid = {i: CD.check(gold[i], rows["D"][i]["gen"])["valid"] for i in ids}
            gexact = {i: norm_prog(rows["G"][i]["gen"]) == norm_prog(gold[i]["G"]) for i in ids}
            ded = lambda i: i.rsplit("-", 1)[0]  # noqa: E731  ("testD7-0-sym" -> "testD7-0")

            def by_ded(a, b):
                sc = collections.defaultdict(lambda: [0, 0])
                for i in ids:
                    sc[ded(i)][0] += a[i]
                    sc[ded(i)][1] += b[i]
                return list(sc.values())
            st = so[t] = {
                "n_items": len(ids), "n_deductions": len({ded(i) for i in ids}),
                "D": {"solved": sum(dsolved.values()), "trace_valid": sum(dvalid.values()),
                      "solved_and_valid": sum(dsolved[i] and dvalid[i] for i in ids),
                      "budget_hits": sum(bool(rows["D"][i]["budget_hit"]) for i in ids),
                      "mean_gen_chars": round(sum(len(rows["D"][i]["gen"]) for i in ids) / len(ids), 1)},
                "G": {"solved": sum(gsolved.values()), "program_equals_gold": sum(gexact.values()),
                      "solved_and_equals_gold": sum(gsolved[i] and gexact[i] for i in ids),
                      "budget_hits": sum(bool(rows["G"][i]["budget_hit"]) for i in ids),
                      "mean_gen_chars": round(sum(len(rows["G"][i]["gen"]) for i in ids) / len(ids), 1)},
                "gold_target_chars_mean": {"D": round(sum(len(gold[i]["D"]) for i in ids) / len(ids), 1),
                                           "G": round(sum(len(gold[i]["G"]) for i in ids) / len(ids), 1)},
                "G_vs_D_solved": {"item_level": item_mcnemar(gsolved, dsolved), "deduction_level": sign_test(by_ded(gsolved, dsolved))},
                "G_exact_vs_D_valid": {"item_level": item_mcnemar(gexact, dvalid), "deduction_level": sign_test(by_ded(gexact, dvalid))},
            }
            st["surface_split_solved"] = {arm: {s: sum(1 for i in ids if i.endswith(s) and solv[i]) for s in ("sym", "nl")}
                                          for arm, solv in (("D", dsolved), ("G", gsolved))}
    return out


def main():
    k = sys.argv.index("--")
    s0_items, s0_shards = sys.argv[1], sys.argv[2:k]
    data_dir, eval_dir, outp = sys.argv[k + 1:k + 4]
    res = {"s0": s0(s0_items, s0_shards), "s1b": s1b(data_dir, eval_dir)}
    Path(outp).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
