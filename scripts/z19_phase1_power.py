"""Z19 Phase 1 power (PREREG_Z19_PHASE1 §6). Reads no data.

1. The §6.1 table, on the coordinator's design-only counts pinned on 2026-12-25 (window 2026-12-11..24):
   - 254.4 eligible actions a day, held share 0.2061;
   - shown sizes 1: 275, 2: 169, 3: 98, 4: 2,285;
   - 4.84 % of the shown slots are topic:requirement hints, which are exempt from the coin.
2. The §8 harm confidence sequence, one-sided, by simulation (§6.2):
   - Howard, Ramdas, McAuliffe, Sekhon, arXiv 1810.08240: Theorem 4 (Eq. 23) with the stitched boundary of Theorem 1 (Eq. 8, with
     h(k) = (k+1)^s zeta(s), i.e. Eq. 10);
   - the IPW score of Sec. 4.2 (Eq. 25), mapped to [0, 1], so the scale is c = 1.
   - Theorem 4 is read conservatively: a one-sided statement at level 1 - 2*alpha_u, so alpha_u = alpha_g / 2.
   - A check: with eta = 2, s = 1.4, m = 1 and alpha_u = 0.025, `boundary` stays below Eq. 24, the paper's simplified upper bound.

Run: python3 scripts/z19_phase1_power.py   (numpy, scipy; about 10 minutes)
"""
import math

import numpy as np
from scipy.special import zeta

PER_DAY, HELD, OK_SHARE, P_OK = 254.4, 0.2061, 0.948, 0.50
SIZES = {1: 275, 2: 169, 3: 98, 4: 2285}
EXEMPT_SHARE = 0.0484               # topic:requirement slots (486 of 10,047), condition C1
RHO, ALPHA_G, ETA, S_POW, M = 0.25, 0.20, 2.0, 1.4, 100.0
TARGET_COIN_PAIRS = 41_100
SEED = 20261226

N_SLOTS = sum(k * v for k, v in SIZES.items())
K_MEAN = N_SLOTS / sum(SIZES.values())
PK = np.array([SIZES[k] for k in (1, 2, 3, 4)], dtype=float) / sum(SIZES.values())


def boundary(v, alpha, eta=ETA, s=S_POW, m=M, c=1.0, l0=1.0):
    """Howard et al. Eq. 8, the stitched boundary S_alpha(v or m), with h(k) = (k+1)^s zeta(s)."""
    v = np.maximum(v, m)
    ell = s * np.log(np.log(v / m) / math.log(eta) + 1.0) + math.log(zeta(s) * l0 / alpha)
    k1 = (eta ** 0.25 + eta ** -0.25) / math.sqrt(2.0)
    k2 = (math.sqrt(eta) + 1.0) / 2.0
    return np.sqrt(k1 ** 2 * v * ell + k2 ** 2 * c ** 2 * ell ** 2) + k2 * c * ell


def eq24(v):
    v = np.maximum(v, 1.0)
    ll = np.log(np.log(2.0 * v))
    return 1.7 * np.sqrt(v * (ll + 3.8)) + 3.4 * ll + 13.0


def table():
    coin_per_day = PER_DAY * (1 - HELD) * K_MEAN * (1 - EXEMPT_SHARE)
    lab_per_day = coin_per_day * OK_SHARE
    days_target = TARGET_COIN_PAIRS / coin_per_day
    print(f"mean shown {K_MEAN:.3f}; coin pairs a day {coin_per_day:.0f}; labelled {lab_per_day:.0f}; "
          f"days to {TARGET_COIN_PAIRS:,} coin pairs: {days_target:.0f} (at 380 a day: {TARGET_COIN_PAIRS / (coin_per_day * 380 / PER_DAY):.0f})")
    for rho in (0.15, 0.25):
        var_g = P_OK * (1 - P_OK) * (1 / (1 - rho) + 1 / rho)
        for days in (28, days_target, 91):
            n = lab_per_day * days
            nt = 0.4 * n
            ame = 2.80 * math.sqrt(P_OK * (1 - P_OK) / (n * rho * (1 - rho)))
            se = math.sqrt(var_g / nt)
            print(f"rho {rho:.2f} days {days:5.1f}: labelled {n:9,.0f} (test {nt:8,.0f})  pooled MDE {ame * 100:4.1f} pp  "
                  f"AUTOC +-d/2 {2.487 * se / 0.3466 * 100:4.1f} pp  top10 {2.487 * se / 0.2303 * 100:4.1f} pp  "
                  f"Qini +-d/2 {2.487 * se * math.sqrt(1 / 12) / 0.125 * 100:4.1f} pp  not shown per hint {HELD + (1 - HELD) * rho:.2f}")
    return lab_per_day, days_target


def lower_path(n, delta, rng, rho=RHO, alpha_u=ALPHA_G / 2):
    """One run of §8 rule 3: the lower end of the one-sided sequence for delta = ok(all shown) - ok(at least one withheld)."""
    k_shown = rng.choice([1, 2, 3, 4], size=n, p=PK)
    k = rng.binomial(k_shown, 1 - EXEMPT_SHARE)          # coin-set size after the requirement exemption
    k = k[k > 0]                                          # an action with an empty coin set is not a unit
    n = len(k)
    p = (1 - rho) ** k
    z = rng.random(n) < p
    y = np.where(z, rng.random(n) < P_OK + delta / 2, rng.random(n) < P_OK - delta / 2).astype(float)
    t = np.arange(1, n + 1)
    yhat = np.concatenate([[0.5], np.cumsum(y)[:-1] / t[:-1]])
    x = (z - p) / (p * (1 - p)) * (y - yhat)              # Eq. 25 with Yhat(1) = Yhat(0)
    c0 = 1 / min(min(q, 1 - q) for q in [(1 - rho) ** kk for kk in (1, 2, 3, 4)])
    xp = (x + c0) / (2 * c0)
    mean = np.cumsum(xp) / t
    pred = np.concatenate([[0.5], mean[:-1]])             # predictable
    v = np.cumsum((xp - pred) ** 2)
    return (mean - boundary(v, alpha_u) / t) * 2 * c0 - c0


def stop_rate(n, delta, runs, seed):
    rng = np.random.default_rng(seed)
    return float(np.mean([(lower_path(n, delta, rng) > 0).any() for _ in range(runs)]))


def main():
    for v in (1.0, 10.0, 100.0, 1000.0):
        assert boundary(np.array(v), 0.025, m=1.0) <= eq24(np.array(v)), v
    lab_per_day, days_target = table()
    n_target = int(lab_per_day * days_target / K_MEAN / (1 - EXEMPT_SHARE))   # labelled actions, before dropping empty coin sets
    n_28 = int(lab_per_day * 28 / K_MEAN / (1 - EXEMPT_SHARE))
    print(f"harm sequence: rho {RHO}, alpha_g {ALPHA_G} one-sided (alpha_u {ALPHA_G / 2}), eta {ETA}, s {S_POW}, m {M}; "
          f"labelled actions at the target ~{n_target:,}, after 28 days ~{n_28:,}")
    for label, n, deltas in (("target", n_target, (0.0, 0.03, 0.035, 0.04, 0.045, 0.05)),
                             ("28 days", n_28, (0.0, 0.04, 0.05, 0.06, 0.07))):
        for d in deltas:
            print(f"  {label:8s} delta {d * 100:4.1f} pp: stop by then in {stop_rate(n, d, 400, SEED):6.1%} of 400 runs", flush=True)


if __name__ == "__main__":
    main()
