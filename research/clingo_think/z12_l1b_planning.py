"""Planning for lever 1b (post hoc, A2 data only; no model call). Two questions:
distance: is a wording misread more often when it is far from its slot's training wordings, or nearer to another slot's? (Spearman over the
  80 wordings, 100,000 permutations; similarity = cosine of TF-IDF word vectors, placeholders replaced by one token each)
power: what a test with W wordings per slot and U uses per wording could show in the five slots that enter. A wording's failure rates in
  the two arms are those of two different GR-P seeds on one A2 wording (so retraining noise is in), each wording is then fixed in
  GR-P+ with probability f; sign-flip over wordings. Holds iff in seed 0 p < 0.05 (two-sided) and a third of the failures are removed, and
  two more seeds point the same way.
usage: z12_l1b_planning.py WORDINGS_JSON POOL_JSON KEPT_JSON"""
import collections
import json
import math
import re
import sys

import numpy as np

import z12_pool as P

ENTER = ("plain", "join", "inv", "neg", "target")


def toks(s):
    return re.findall(r"[a-z0-9]+", re.sub(r"\{(\w+)\}", r" ph\1 ", s).lower())


def ranks(x):
    from scipy.stats import rankdata
    r = rankdata(x); return (r - r.mean()) / r.std()


def spearman(x, y, rng, n=100000):
    a, b = ranks(x), ranks(y)
    r = float((a * b).mean())
    hit = 0
    for _ in range(n // 1000):
        perm = np.argsort(rng.random((1000, len(b))), axis=1)
        hit += int((np.abs((a * b[perm]).mean(1)) >= abs(r) - 1e-12).sum())
    return round(r, 3), (hit + 1) / (n + 1)


def distance(rate, pool, kept, rng):
    train = {s: [P.family(s, i) for i in range(3)] + [k["s"] for k in pool["slots"][s]["kept"]] for s in P.SLOTS}
    docs = [(s, t) for s in P.SLOTS for t in train[s]]
    df = collections.Counter(w for _, t in docs for w in set(toks(t)))
    idf = lambda w: math.log((1 + len(docs)) / (1 + df[w])) + 1  # noqa: E731

    def vec(t):
        c = collections.Counter(toks(t)); v = {w: n * idf(w) for w, n in c.items()}
        z = math.sqrt(sum(x * x for x in v.values())); return {w: x / z for w, x in v.items()}

    def cos(a, b):
        return sum(x * b.get(w, 0) for w, x in a.items())
    tv = [(s, vec(t)) for s, t in docs]
    rows = []
    for s in P.SLOTS:
        for i, t in enumerate(kept[s]):
            v = vec(t)
            own = max(cos(v, u) for q, u in tv if q == s)
            o, q = max((cos(v, u), q) for q, u in tv if q != s and q != "question")
            rows.append((f"{s}:{i}", s, own, own - o, q, rate[f"{s}:{i}"]))
    y = [r[5] for r in rows]
    inside = lambda k: [r[k] - np.mean([x[k] for x in rows if x[1] == r[1]]) for r in rows]  # noqa: E731
    return {"rho(failure, similarity to own slot)": spearman([r[2] for r in rows], y, rng),
            "rho(failure, own minus nearest other slot)": spearman([r[3] for r in rows], y, rng),
            "the same within slots (slot means removed), similarity": spearman(inside(2), inside(5), rng),
            "the same within slots, margin": spearman(inside(3), inside(5), rng),
            "nearest training wording is of another slot": {
                "misread >= 10 %": f"{sum(r[3] < 0 for r in rows if r[5] >= .1)}/{sum(r[5] >= .1 for r in rows)}",
                "the others": f"{sum(r[3] < 0 for r in rows if r[5] < .1)}/{sum(r[5] < .1 for r in rows)}"},
            "worst ten": [[r[0], round(r[2], 2), round(r[3], 2), r[4], r[5]] for r in sorted(rows, key=lambda r: -r[5])[:10]]}


def flip_p(d, rng, n=2000):
    d = d[d != 0]
    if len(d) == 0:
        return 1.0
    s = rng.choice([-1, 1], size=(n, len(d)))
    return (1 + int((np.abs((s * d).sum(1)) >= abs(d.sum()) - 1e-12).sum())) / (n + 1)


def power(rates, rng, W, U, f, sims=400):
    """share of simulated experiments in which lever 1b's claim holds, and in which seed 0 alone passes (stage 1)"""
    table = np.concatenate([rates[s] for s in ENTER])  # 10 wordings per slot x 3 seeds
    full = stage1 = 0
    for _ in range(sims):
        w = np.concatenate([10 * k + rng.choice(10, W) for k in range(len(ENTER))])
        fixed = rng.random(len(w)) < f
        arms = []
        for _ in range(3):
            c, t = rng.permutation(3)[:2]  # the two arms differ as two GR-P seeds do
            arms.append((rng.binomial(U, table[w, c]) / U, rng.binomial(U, np.where(fixed, 0, table[w, t])) / U))
        d = [c - t for c, t in arms]
        s1 = flip_p(d[0], rng) < 0.05 and d[0].sum() >= arms[0][0].sum() / 3  # p < 0.05 and a third of the failures removed
        stage1 += s1
        full += s1 and all(x.sum() > 0 for x in d[1:])
    return f"holds {full / sims:.2f}, stage 1 passes {stage1 / sims:.2f}"


def seed_counts(per):
    return {w: [tuple(map(int, x.split("/"))) for x in v["wrong/uses per seed"]] for w, v in per.items()}


def share(sc):
    out = {}
    for k in (3, 2, 1, 0):
        ws = [w for w, v in sc.items() if sum(a / n >= 0.10 for a, n in v) == k]
        out[f"{k} seeds: {len(ws)} wordings"] = f"{sum(a for w in ws for a, _ in sc[w])}/{sum(a for v in sc.values() for a, _ in v)}"
    out["3 seeds, names"] = sorted(w for w, v in sc.items() if all(a / n >= 0.10 for a, n in v))
    return out


def main():
    rng = np.random.default_rng(20261207)
    per = json.load(open(sys.argv[1], encoding="utf-8"))["per wording"]
    pool = json.load(open(sys.argv[2], encoding="utf-8"))
    kept = {s: v["kept"] for s, v in json.load(open(sys.argv[3], encoding="utf-8"))["slots"].items()}
    rate = {w: v["pooled"] for w, v in per.items()}
    seed = {w: [a / n for a, n in v] for w, v in seed_counts(per).items()}
    rates = {s: np.array([seed[f"{s}:{i}"] for i in range(10)]) for s in ENTER}
    out = {"distance": distance(rate, pool, kept, rng),
           "mean failure per use in the five slots, per seed": [round(float(np.concatenate([rates[s][:, k] for s in ENTER]).mean()), 3) for k in range(3)],
           "wordings misread >= 10 % in three seeds, their share of all wrong uses": share(seed_counts(per)),
           "power (W wordings per slot, U uses, f fixed)": {f"W={W} U={U} f={f:.2f}": power(rates, rng, W, U, f)
                                                          for W in (10, 20) for U in (10, 30) for f in (0, 1 / 3, 0.5, 0.75)}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
