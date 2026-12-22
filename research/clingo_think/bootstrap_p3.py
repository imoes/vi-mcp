"""Deduction-level effect sizes with a percentile bootstrap, for review P3 (exploratory, not registered).

Written 29.11.2026 after the outcomes existed. It records, as a committed script, the calculation first run inline on 29.11.2026
(session transcript) whose numbers the paper cites in §2.11 (S0) and the disputation cites in its statistics answer (S1B).
The method is unchanged from that inline run:
- unit: the deduction (every deduction appears in two surfaces, sym and nl);
- per deduction, d = (surfaces the first arm solved) - (surfaces the second arm solved), in -2..2;
- estimate: the mean of d over deductions;
- interval: percentile bootstrap, 10,000 resamples of the deductions with replacement, Python random.Random(1),
  bounds at the sorted indices int(0.025 n) and int(0.975 n) - 1.
S0: C1 - Pcot over the 50 deductions (RESULTS/paired/s0_items.csv, columns deduction, C1, Pcot).
S1B: G - D (columns G_solved, D_solved) per seed and test set (RESULTS/paired/s1b_items.csv).
usage: bootstrap_p3.py PAIRED_DIR > out.json"""
import collections
import csv
import json
import random
import sys

N_BOOT, SEED = 10000, 1


def boot(diffs, n=N_BOOT, seed=SEED):
    rnd = random.Random(seed)
    m = len(diffs)
    bs = sorted(sum(rnd.choice(diffs) for _ in range(m)) / m for _ in range(n))
    return bs[int(.025 * n)], bs[int(.975 * n) - 1]


def summary(diffs):
    lo, hi = boot(diffs)
    return {"deductions": len(diffs), "mean": round(sum(diffs) / len(diffs), 3), "boot95": [round(lo, 3), round(hi, 3)]}


def main():
    a = sys.argv[1]
    out = {"method": {"unit": "deduction", "resamples": N_BOOT, "rng": "random.Random(1)",
                      "bounds": "sorted[int(.025n)], sorted[int(.975n)-1]", "status": "exploratory, not registered"}}
    d = collections.defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(f"{a}/s0_items.csv", encoding="utf-8")):
        d[r["deduction"]][0] += int(r["C1"]); d[r["deduction"]][1] += int(r["Pcot"])
    out["s0_C1_minus_Pcot"] = summary([x - y for x, y in d.values()])
    rows = list(csv.DictReader(open(f"{a}/s1b_items.csv", encoding="utf-8")))
    out["s1b_G_minus_D"] = {}
    for seed in "012":
        for st in ("testD7", "testD5"):
            d = collections.defaultdict(lambda: [0, 0])
            for r in rows:
                if r["seed"] == seed and r["set"] == st:
                    d[r["deduction"]][0] += int(r["G_solved"]); d[r["deduction"]][1] += int(r["D_solved"])
            out["s1b_G_minus_D"][f"seed{seed}/{st}"] = summary([x - y for x, y in d.values()])
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
