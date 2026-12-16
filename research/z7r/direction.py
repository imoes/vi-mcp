"""Z7R draft. Pure scoring and inference only. No database, file, model service or product state."""
from __future__ import annotations

import numpy as np

ALPHAS = (0., .0625, .125, .25, .5)
K = 4
EPS = .02
SEED = 20261217
N_BOOT = 10_000
MIN_DEV = 60
MIN_TEST = 400


def direction(scale):
    """The input is the effective a + D*b scale, not the D+1 regression coefficients."""
    s = np.asarray(scale, dtype=np.float64)
    if s.ndim != 1 or not s.size or not np.isfinite(s).all():
        raise ValueError("invalid scale")
    r = s - s.mean()
    rms = np.sqrt(np.mean(r * r))
    if not np.isfinite(rms):
        raise ValueError("nonfinite spread")
    if rms <= 1e-12 * max(1., np.abs(s).max()):
        return np.zeros_like(s)
    return r / rms


def top4(matrix, q, u, alpha):
    """Receive a validated, admitted, canonical float32 pool in source order."""
    if (alpha not in ALPHAS or matrix.ndim != 2 or len(matrix) < K or
            matrix.dtype != np.float32 or q.dtype != np.float32 or
            u.shape != q.shape or q.shape != (matrix.shape[1],) or not np.isfinite(u).all()):
        raise ValueError("invalid arm or canonical input")
    transformed = q if alpha == 0 else q * (1. + alpha * u).astype(np.float32)
    scores = matrix @ transformed
    if not np.isfinite(scores).all():
        raise ValueError("nonfinite scores")
    return tuple(np.argsort(-scores, kind="stable")[:K].tolist())


def _union(arms):
    if not arms or any(len(row) != K or len(set(row)) != K for row in arms):
        raise ValueError("expected four distinct keys per arm")
    return set().union(*arms)


def blind_order(arms, rng):
    """Private side only. Return a permutation of the deduplicated keys to render as text."""
    keys = sorted(_union(arms))
    return tuple(keys[i] for i in rng.permutation(len(keys)))


def hit_bounds(arms, grades):
    """Per-arm Hit@4 under lower/upper completions, plus sharp paired bounds vs the first arm."""
    union = _union(arms)
    if set(grades) != union or any(g is not None and (type(g) is not int or not 0 <= g <= 3)
                                   for g in grades.values()):
        raise ValueError("require exactly one grade or explicit None per key")
    pos = {k for k in union if grades[k] is not None and grades[k] >= 2}
    unknown = {k for k in union if grades[k] is None}
    sets = list(map(set, arms))
    hits = [(int(bool(s & pos)), int(bool(s & (pos | unknown)))) for s in sets]
    ref = sets[0]
    # Monotone Boolean OR. To maximize a contrast, turn on only unknowns exclusive
    # to the challenger. Shared unknowns can also bring a negative contrast to zero.
    def maximum(a, b):
        if not b & pos and a & (pos | (unknown - b)):
            return 1
        if b & pos and not a & (pos | unknown):
            return -1
        return 0
    bounds = [(-maximum(ref, s), maximum(s, ref)) for s in sets[1:]]
    return hits, bounds, len(unknown)


def _check(x, groups, arms):
    x = np.asarray(x, dtype=float)
    if (x.shape != (len(groups), arms, 2) or not len(x) or
            not np.isin(x, [-1., 0., 1.]).all() or np.any(x[:, :, 0] > x[:, :, 1])):
        raise ValueError("invalid paired bounds")
    return x


def choose(bounds, groups):
    """Only DEV, one row per search, contrasts in increasing nonzero alpha order."""
    x = _check(bounds, groups, len(ALPHAS) - 1)
    if len(x) < MIN_DEV or len(set(groups)) < 20:
        raise ValueError("insufficient DEV")
    gains = x[:, :, 0].mean(axis=0)
    i = int(np.argmax(gains))
    return ALPHAS[i + 1] if gains[i] >= EPS else 0.


def decide(bounds, groups):
    """TEST only. One [low, high] pair per search. Whole-cluster sampling, search-weighted mean."""
    x = _check([[b] for b in bounds], groups, 1)[:, 0]
    index = {k: i for i, k in enumerate(dict.fromkeys(groups))}
    if len(x) < MIN_TEST or len(index) < 100:
        return {"decision": "insufficient"}
    sums = np.zeros((len(index), 2))
    sizes = np.zeros(len(index))
    for k, b in zip(groups, x):
        sums[index[k]] += b
        sizes[index[k]] += 1
    rng = np.random.default_rng(SEED)
    parts = []
    for start in range(0, N_BOOT, 100):
        draws = rng.integers(len(index), size=(min(100, N_BOOT - start), len(index)))
        parts.append(sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)[:, None])
    means = np.concatenate(parts)
    lo = float(np.percentile(means[:, 0], 2.5))
    hi = float(np.percentile(means[:, 1], 97.5))
    low, high = map(float, x.mean(axis=0))
    informative = len({k for k, (l, h) in zip(groups, x) if l == h and l != 0})
    decision = "undecided"
    if informative >= 10:
        if low >= EPS and lo > 0:
            decision = "better"
        elif high <= -EPS and hi < 0:
            decision = "worse"
        elif -EPS < lo and hi < EPS:
            decision = "equivalent"
    return dict(decision=decision, mean_bounds=[low, high], interval=[lo, hi],
                discordant_clusters=informative)
