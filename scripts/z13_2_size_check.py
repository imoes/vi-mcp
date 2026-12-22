"""Z13-2 test size check (PREREG_Z13_2 §8 item 12): power of H1 and of the per-type Holm tests on the frozen test structure.

  python3 scripts/z13_2_size_check.py --dev-score DEV_SCORE.json --test-items TEST_ITEMS.jsonl [--reps 300]

Reads only each test item's type and cluster argument, never its reference. Per type, the paired outcome "S right, R_f wrong" is
drawn at the development rate times a scale (1.0, 0.5, 0.25); the development had no "R_f right, S wrong" item. Two draws:
"items" draws every item independently (no correlation within an anchor: an upper bound on power); "clusters" draws one outcome
per anchor and gives it to all of the anchor's items (perfect correlation within an anchor: a lower bound).
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from z13_2_score import CLUSTER, boot, holm, mcnemar  # noqa: E402


def simulate(struct, p_disc, scale, reps, by_cluster=False, seed=1):
    rnd = random.Random(seed)
    types = sorted({t for t, _ in struct if t != "agree"})
    h1, sig = 0, dict.fromkeys(types, 0)
    for r in range(reps):
        if by_cluster:
            draw = {c: rnd.random() for c in sorted({c for _, c in struct})}
            d = [1 if draw[c] < p_disc[t] * scale else 0 for t, c in struct]
        else:
            d = [1 if rnd.random() < p_disc[t] * scale else 0 for t, _ in struct]
        lo, _hi = boot(d, [c for _, c in struct], n=1000, seed=f"sim{r}")
        h1 += lo > 0
        ps = {t: mcnemar(sum(x for x, (tt, _) in zip(d, struct) if tt == t), 0) for t in types}
        for t, p in holm(ps).items():
            sig[t] += p < 0.05
    exp = 100 * sum(p_disc[t] * scale for t, _ in struct) / len(struct)
    return {"draw": "clusters" if by_cluster else "items", "scale": scale, "expected_points": round(exp, 1), "h1_power": round(h1 / reps, 3),
            "per_type_holm_power": {t: round(v / reps, 2) for t, v in sig.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-score", required=True)
    ap.add_argument("--test-items", required=True)
    ap.add_argument("--reps", type=int, default=300)
    a = ap.parse_args(argv)
    dev = json.load(open(a.dev_score))["per_type"]
    struct = []
    for line in open(a.test_items):
        t = json.loads(line)
        struct.append((t["type"], f'{t["type"]}:{t["args"][CLUSTER[t["type"]]]}'))
    p_disc = {k: v["first_only"] / v["n"] for k, v in dev.items()}
    out = {"items": len(struct), "clusters": len({c for _, c in struct}),
           "scenarios": [simulate(struct, p_disc, s, a.reps, bc) for bc in (False, True) for s in (1.0, 0.5, 0.25)]}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
