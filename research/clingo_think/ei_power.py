"""PREREG_CT_EI_DRAFT §5: exact power of the paired McNemar test and the minimum detectable difference (MDE) behind the falsifier X.
Model: N items per seed, S seeds; per item the two arms disagree with probability psi (discordance rate); a disagreeing item
favours arm (b) with probability q = (1 + d/psi)/2, so d = (n_b - n_a)/N in expectation. The pooled exact test is the sign test
on all discordant pairs of all seeds: under H0 each stratum's n_b | m_s is Bin(m_s, 1/2), so the sum is Bin(sum m_s, 1/2).
This is the exact form of the stratified test (it replaces the draft's CMH wording). Power is computed exactly by summing over
the binomial number of discordant pairs. Two-sided, alpha = 0.025 (Holm's first step over two hypotheses; the second is tested at
0.05 only if the first holds).
usage: ei_power.py -> JSON table on stdout"""
import json
import math


def _logpmf(k, n, p):
    if p <= 0:
        return 0.0 if k == 0 else -math.inf
    if p >= 1:
        return 0.0 if k == n else -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(p) + (n - k) * math.log1p(-p)


def crit(m, alpha):
    """smallest c with P(Bin(m,1/2) >= c) <= alpha/2 (two-sided exact sign test); m+1 if none"""
    tail, c = 0.0, m + 1
    for k in range(m, -1, -1):
        tail += math.exp(_logpmf(k, m, 0.5))
        if tail > alpha / 2:
            break
        c = k
    return c


def power(n_total, psi, d, alpha=0.025):
    """P(reject in favour of b) for n_total paired items, discordance psi, true difference d"""
    q = (1 + d / psi) / 2
    if not 0 <= q <= 1:
        return float("nan")
    lo, hi = max(0, int(n_total * psi - 8 * math.sqrt(n_total * psi) - 10)), min(n_total, int(n_total * psi + 8 * math.sqrt(n_total * psi) + 10))
    pw = 0.0
    for m in range(lo, hi + 1):
        pm = math.exp(_logpmf(m, n_total, psi))
        if pm < 1e-12:
            continue
        c = crit(m, alpha)
        if c > m:
            continue
        pw += pm * sum(math.exp(_logpmf(k, m, q)) for k in range(c, m + 1))
    return pw


def mde(n_total, psi, alpha=0.025, target=0.8):
    """smallest d (in steps of 0.001) with power >= target; None if even d = psi (all discordant favour b) is not enough"""
    for i in range(1, int(psi * 1000) + 1):
        d = i / 1000
        if power(n_total, psi, d, alpha) >= target:
            return d
    return None


def main():
    rows = []
    for stage, seeds in (("A (from-scratch)", 10), ("B (Qwen3-0.6B)", 3), ("B (Qwen3-0.6B)", 5)):
        for n in (300, 600, 1000):
            for psi in (0.05, 0.10, 0.20):
                rows.append({"stage": stage, "seeds": seeds, "items per seed": n, "discordance psi": psi,
                             "MDE pooled (points)": None if (x := mde(n * seeds, psi)) is None else round(100 * x, 1),
                             "MDE one seed (points)": None if (y := mde(n, psi)) is None else round(100 * y, 1)})
    print(json.dumps({"alpha": 0.025, "power": 0.8, "two_sided": True, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
