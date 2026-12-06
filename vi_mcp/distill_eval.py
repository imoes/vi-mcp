"""The offline half of docs/PREREG_FEEDBACK_DISTILLATION.md (FROZEN 2026-12-06): labels (§3), the student arms (§4), the slate estimator
and the counter-test (§5). Code only — the model's grades come in as data.

An action for evaluation (`Act`): its candidates with features, the logged mechanism (certain places, rest, q, ε, whether the budget was
full), the realised shown set, ok, its conversation, and — in T1 — the teacher's grades and missing-candidate ids.

§3 labels   t = softmax(grade / T) over the graded shown hints (≥ 2), T = 1; missing context: RankNet pairs m ≻ h for every
            candidate_unshown m and every shown h graded 0.
§4 arms     the student is linear in the router's features, s(a, h) = w · φ(a, h), fit offline on T1 by L-BFGS with an L2 penalty of
            L2 = 1.0 (fixed here before any data; the pre-registration names the student, not this constant):
              (a) counters  pointwise logistic on (φ(a, h), ok_a) over shown pairs — the router's own label
              (b) IPS       pointwise logistic on the randomized labels (desirable 1, undesirable 0) of hints that have one
              (c) KL        Σ_a KL(t_a ‖ softmax(s_a)) over graded shown hints, plus λ · RankNet on the missing pairs, λ = 1
              (d) KL + IPS  as (c), with the teacher mass of IPS-undesirable hints removed before the softmax
§5 value    the self-normalised pseudo-inverse estimator wPI (Swaminathan et al. 1605.04812, Eq. 7) on item indicators with a leading
            constant; Γ_a is computed exactly from the logged mechanism of each action (no estimation); a target slate is supported iff
            its indicator lies in the row space of Γ_a. Named assumption: linearity (no item interactions, no position effect)."""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field

L2 = 1.0
T = 1.0
LAMBDA = 1.0
BUDGET = 4
SUPPORT_TOL = 1e-6
MIN_SUPPORTED_SHARE = 0.5
B = 2000
SEED = 20261206
ALPHA = 0.05


@dataclass
class Act:
    id: str
    conversation: str
    candidates: list            # hint ids in ranked order: the certain places first, then the rest
    places: list                # the certain places (≤ BUDGET), in order
    rest: list                  # the ε pool
    q: float
    eps: float
    full: bool
    shown: set
    ok: int
    features: dict              # hint id -> {feature: value}
    grades: dict = field(default_factory=dict)          # hint id -> 0..3 (T1, the teacher)
    missing_unshown: list = field(default_factory=list)  # candidate_unshown ids
    positions: dict = field(default_factory=dict)       # hint id -> shown position
    shuffled: bool = False


# ---- §3 labels ---------------------------------------------------------------------------------------------------------------------------

def teacher_distribution(a: Act, drop: set | None = None) -> dict:
    """softmax(g / T) over the graded shown hints (≥ 2); hints in `drop` lose their mass (arm d). Empty when not usable."""
    gs = {h: gr for h, gr in a.grades.items() if h in a.shown and not (drop and h in drop)}
    if len(gs) < 2:
        return {}
    mx = max(gs.values())
    ex = {h: math.exp((gr - mx) / T) for h, gr in gs.items()}
    z = sum(ex.values())
    return {h: e / z for h, e in ex.items()}


def missing_pairs(a: Act) -> list[tuple[str, str]]:
    zeros = [h for h, gr in a.grades.items() if gr == 0 and h in a.shown]
    return [(m, h) for m in a.missing_unshown if m in a.features for h in zeros]


# ---- §4 the student ---------------------------------------------------------------------------------------------------------------------

class Vocab:
    def __init__(self):
        self.ix: dict[str, int] = {}

    def vec(self, feats: dict, grow: bool = True):
        out = []
        for k, v in feats.items():
            if k not in self.ix:
                if not grow:
                    continue
                self.ix[k] = len(self.ix)
            out.append((self.ix[k], float(v)))
        return out


def _dot(w, sv) -> float:
    return sum(w[i] * v for i, v in sv)


def _fit(n_feat: int, loss_grad) -> list:
    import numpy as np
    from scipy.optimize import minimize

    def f(w):
        l, gr = loss_grad(w)
        return l + 0.5 * L2 * float(w @ w), gr + L2 * w
    res = minimize(f, np.zeros(n_feat), jac=True, method="L-BFGS-B", options={"maxiter": 500})
    return res.x


def fit_pointwise(samples: list[tuple[dict, int]], vocab: Vocab):
    """Logistic regression, (features, y)."""
    import numpy as np
    rows = [(vocab.vec(f), y) for f, y in samples]
    n = len(vocab.ix)

    def lg(w):
        l, gr = 0.0, np.zeros(n)
        for sv, y in rows:
            z = _dot(w, sv)
            p = 1 / (1 + math.exp(-max(min(z, 30), -30)))
            l += -(y * math.log(p + 1e-12) + (1 - y) * math.log(1 - p + 1e-12))
            for i, v in sv:
                gr[i] += (p - y) * v
        return l, gr
    return _fit(n, lg)


def fit_listwise(acts: list[Act], vocab: Vocab, drop: set | None = None):
    """Arm c (drop=None) or d (drop = IPS-undesirable hints): KL(t ‖ softmax(s)) per action + λ · RankNet on missing pairs."""
    import numpy as np
    data = []
    for a in acts:
        t = teacher_distribution(a, drop)
        pairs = missing_pairs(a)
        if not t and not pairs:
            continue
        hs = list(t)
        data.append(({h: vocab.vec(a.features[h]) for h in set(hs) | {x for p in pairs for x in p}}, t, pairs))
    n = len(vocab.ix)

    def lg(w):
        l, gr = 0.0, np.zeros(n)
        for vecs, t, pairs in data:
            if t:
                s = {h: _dot(w, vecs[h]) for h in t}
                mx = max(s.values())
                z = sum(math.exp(v - mx) for v in s.values())
                p = {h: math.exp(s[h] - mx) / z for h in t}
                l += sum(t[h] * (math.log(t[h] + 1e-12) - math.log(p[h] + 1e-12)) for h in t)
                for h in t:
                    for i, v in vecs[h]:
                        gr[i] += (p[h] - t[h]) * v
            for m, h in pairs:
                d = _dot(w, vecs[m]) - _dot(w, vecs[h])
                sg = 1 / (1 + math.exp(max(min(d, 30), -30)))  # σ(−d)
                l += LAMBDA * math.log1p(math.exp(-max(min(d, 30), -30)))
                for i, v in vecs[m]:
                    gr[i] -= LAMBDA * sg * v
                for i, v in vecs[h]:
                    gr[i] += LAMBDA * sg * v
        return l, gr
    return _fit(n, lg)


def fit_arms(t1: list[Act], randomized: dict | None) -> dict:
    """The four arms on T1. randomized: hint -> 'desirable' | 'undesirable' (PREREG_FEEDBACK_TRAINING §1.2 labels on T1)."""
    randomized = randomized or {}
    out = {}
    v = Vocab()
    out["a"] = (fit_pointwise([(a.features[h], a.ok) for a in t1 for h in a.shown if h in a.features], v), v)
    v = Vocab()
    out["b"] = (fit_pointwise([(a.features[h], 1 if randomized[h] == "desirable" else 0)
                               for a in t1 for h in a.shown if h in randomized and h in a.features], v), v)
    v = Vocab()
    out["c"] = (fit_listwise(t1, v), v)
    v = Vocab()
    out["d"] = (fit_listwise(t1, v, drop={h for h, st in randomized.items() if st == "undesirable"}), v)
    return out


def top_slate(arm, a: Act) -> list:
    w, vocab = arm
    sc = {h: _dot(w, vocab.vec(a.features[h], grow=False)) for h in a.candidates if h in a.features}
    return sorted(sc, key=lambda h: (-sc[h], a.candidates.index(h)))[:BUDGET]


# ---- §5 the slate estimator -------------------------------------------------------------------------------------------------------------

def logged_slates(a: Act) -> list[tuple[frozenset, float]]:
    """The logging policy's slates and probabilities, exactly: empty (q), the places ((1−q)(1−ε), or (1−q) without a rest), and each ε
    variant ((1−q)·ε/|R|: r replaces the last place of a full budget, else r is added)."""
    out = []
    if a.q > 0:
        out.append((frozenset(), a.q))
    base = list(a.places)
    if not a.rest or a.eps <= 0:
        out.append((frozenset(base), 1 - a.q))
        return out
    out.append((frozenset(base), (1 - a.q) * (1 - a.eps)))
    for r in a.rest:
        sl = (base[:-1] if a.full else base) + [r]
        out.append((frozenset(sl), (1 - a.q) * a.eps / len(a.rest)))
    return out


def _vec(items, idx, m):
    import numpy as np
    x = np.zeros(m + 1)
    x[0] = 1.0
    for h in items:
        if h in idx:
            x[idx[h] + 1] = 1.0
    return x


_GAMMA: dict = {}


def _gamma(a: Act):
    """Γ_a and its pseudo-inverse, cached by the logged mechanism (identical mechanisms share one Γ)."""
    import numpy as np
    key = (tuple(a.candidates), tuple(a.places), tuple(a.rest), round(a.q, 6), round(a.eps, 6), a.full)
    if key not in _GAMMA:
        idx = {h: i for i, h in enumerate(a.candidates)}
        m = len(a.candidates)
        G = np.zeros((m + 1, m + 1))
        for sl, p in logged_slates(a):
            x = _vec(sl, idx, m)
            G += p * np.outer(x, x)
        if len(_GAMMA) > 100000:
            _GAMMA.clear()
        _GAMMA[key] = (G, np.linalg.pinv(G, rcond=1e-10), idx, m)
    return _GAMMA[key]


def pi_weight(a: Act, target: list) -> float | None:
    """q_π^T Γ^† 1_s for the logged slate, or None when the target is not supported (not in Γ's row space)."""
    import numpy as np
    G, Gp, idx, m = _gamma(a)
    qv = _vec(target, idx, m)
    if np.linalg.norm(G @ Gp @ qv - qv) > SUPPORT_TOL:
        return None
    return float(qv @ Gp @ _vec(a.shown, idx, m))


def wpi(acts: list[Act], policy) -> dict:
    """V̂ = Σ r w / Σ w over supported actions (Eq. 7); the supported share is reported."""
    num = den = 0.0
    sup = 0
    for a in acts:
        w = pi_weight(a, policy(a))
        if w is None:
            continue
        sup += 1
        num += a.ok * w
        den += w
    return {"value": num / den if den else float("nan"), "supported": sup, "share": sup / len(acts) if acts else 0.0}


def list_snips(acts: list[Act], policy) -> dict:
    """List-level SNIPS (the estimator §5 does NOT use): weight 1{logged slate = target}/μ(target). Shown only as the negative case."""
    num = den = 0.0
    hit = 0
    for a in acts:
        tgt = frozenset(policy(a))
        mu = sum(p for sl, p in logged_slates(a) if sl == tgt)
        if mu > 0 and frozenset(a.shown) == tgt:
            hit += 1
            num += a.ok / mu
            den += 1 / mu
    return {"value": num / den if den else float("nan"), "matched": hit}


def _cluster_boot(acts: list[Act], stat, b: int, seed: int) -> list:
    by = defaultdict(list)
    for a in acts:
        by[a.conversation].append(a)
    convs = sorted(by)
    rnd = random.Random(seed)
    return [stat([x for c in (rnd.choice(convs) for _ in convs) for x in by[c]]) for _ in range(b)]


def _q(xs, p):
    xs = sorted(x for x in xs if not math.isnan(x))
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * p
    lo = math.floor(k)
    return xs[lo] + (k - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo])


def teacher_validity(t1: list[Act], randomized: dict, b: int = B, seed: int = SEED) -> dict:
    """Mean grade of randomized-desirable hints − of undesirable ones over T1 gradings, 95 % cluster-bootstrap interval."""
    def stat(acts):
        d = [gr for a in acts for h, gr in a.grades.items() if randomized.get(h) == "desirable"]
        u = [gr for a in acts for h, gr in a.grades.items() if randomized.get(h) == "undesirable"]
        return (sum(d) / len(d) - sum(u) / len(u)) if d and u else float("nan")
    boots = _cluster_boot(t1, stat, b, seed)
    return {"delta": stat(t1), "interval_95": [_q(boots, 0.025), _q(boots, 0.975)]}


def position_bias(t1: list[Act], b: int = B, seed: int = SEED) -> dict:
    """In shuffled actions: the least-squares slope of grade on shown position, 95 % cluster-bootstrap interval."""
    def stat(acts):
        pts = [(a.positions[h], gr) for a in acts if a.shuffled for h, gr in a.grades.items() if h in a.positions]
        if len(pts) < 3:
            return float("nan")
        mx = sum(p for p, _ in pts) / len(pts)
        my = sum(g_ for _, g_ in pts) / len(pts)
        sxx = sum((p - mx) ** 2 for p, _ in pts)
        return sum((p - mx) * (g_ - my) for p, g_ in pts) / sxx if sxx else float("nan")
    boots = _cluster_boot(t1, stat, b, seed)
    lo, hi = _q(boots, 0.025), _q(boots, 0.975)
    return {"slope": stat(t1), "interval_95": [lo, hi], "biased": bool(lo > 0 or hi < 0)}


def centre_by_position(t1: list[Act]) -> None:
    """The position-centred grades (g minus the mean grade at that position) — used for the primary when a bias is found."""
    by = defaultdict(list)
    for a in t1:
        for h, gr in a.grades.items():
            if h in a.positions:
                by[a.positions[h]].append(gr)
    mean = {p: sum(v) / len(v) for p, v in by.items()}
    for a in t1:
        a.grades = {h: gr - mean.get(a.positions.get(h), 0.0) for h, gr in a.grades.items()}


def counter_test(t1: list[Act], t2: list[Act], randomized: dict, b: int = B, seed: int = SEED) -> dict:
    """§5: fit the arms on T1, V by wPI on T2; P1 lower95(V(d) − V(a)) > 0, P2 lower95(V(d) − V(b)) > −0.01; Holm (one-sided, α 0.05)
    over S1 V(d) − V(b) > 0 and S2 V(c) − V(a) > 0. Not evaluable when a compared arm's supported share is below 50 %."""
    validity = teacher_validity(t1, randomized, b, seed)
    bias = position_bias(t1, b, seed)
    if bias["biased"]:
        centre_by_position(t1)
    arms = fit_arms(t1, randomized)
    pol = {k: (lambda a, arm=arm: top_slate(arm, a)) for k, arm in arms.items()}
    point = {k: wpi(t2, p) for k, p in pol.items()}
    res = {"validity": validity, "position_bias": bias, "point": point, "b": b, "seed": seed}
    if any(v["share"] < MIN_SUPPORTED_SHARE for v in point.values()):
        res["state"] = "not_evaluable"
        res["reason"] = "supported share below 50 % — the only remedy is more randomised exploration (a user decision, a new prereg)"
        return res
    diffs = {"d-a": ("d", "a"), "d-b": ("d", "b"), "c-a": ("c", "a")}

    def stat(acts):
        v = {k: wpi(acts, p)["value"] for k, p in pol.items()}
        return {n: v[x] - v[y] for n, (x, y) in diffs.items()}
    boots = _cluster_boot(t2, stat, b, seed)
    ci = {n: [_q([bb[n] for bb in boots], 0.025), _q([bb[n] for bb in boots], 0.975)] for n in diffs}
    pval = {n: sum(1 for bb in boots if not (bb[n] > 0)) / len(boots) for n in ("d-b", "c-a")}
    order = sorted(pval, key=pval.get)
    holm, ok_so_far = {}, True
    for k, n in enumerate(order):
        ok_so_far = ok_so_far and pval[n] <= ALPHA / (len(order) - k)
        holm[n] = ok_so_far
    res.update(intervals_95=ci, p_one_sided=pval, P1=bool(ci["d-a"][0] > 0), P2=bool(ci["d-b"][0] > -0.01),
               S1=holm["d-b"], S2=holm["c-a"], state="ok")
    res["adopt_distilled"] = res["P1"] and res["P2"]
    return res
