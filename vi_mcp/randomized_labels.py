"""Randomized hint labels — step 1 of docs/PREREG_FEEDBACK_TRAINING.md (FROZEN 2026-12-06, sha256 ce8e3f2c…). Code only; no model.

A hint's label comes only from the coins that decided whether it was shown (§1.1):
  - the ε slot: `before.offer` gives each candidate's probability p_offer of being shown by the ranking and the ε pick;
  - the hold-back coin: `before.hold_probability` q, drawn after the ε pick over the whole list.
One unit per (action, hint ∈ before.offer) with the joint π = p_offer · (1 − q); a unit is kept iff 0 < π < 1.

The estimator (§1.2) is a per-action linear IPS regression over all hints, with offer indicators so that only coin variation among
actions that offered a hint identifies its effect:
    ok_a = α_s(a) + Σ_h γ_h · offered_{a,h} + Σ_h β_h · shown_{a,h} + e_a
weighted by 1 / P(the list the action actually showed), stabilised by the mean (§1.2):
    held: q · not held, no ε pick: (1 − q)(1 − ε) · not held, ε pick: (1 − q) · ε / |rest| · the ε factor is 1 without a rest.
β_h is the lift. The interval is the 90 % percentile interval of a cluster bootstrap over conversations (B = 2000, seed 20261205).
A hint gets a label only if it has ≥ 5 shown and ≥ 5 not-shown kept units and ≥ 5 separating units for every heavy co-hint (co-shown
in ≥ 50 % of its shown units), counted only among actions where both are kept units, and (amendment A1) only if its β is estimable —
its unit vector lies in the row space of the design. Desirable if lo > 0, undesirable if hi < 0.

Before any label: the propensity check per logged q (the realised held share within q ± 3 binomial SE; a failing q's actions are
excluded with their count; more than 10 % excluded = not evaluable) and the same for ε (the share of actions with an ε pick against ε,
among actions with a rest).

Every exclusion is counted with its reason (nothing vanishes silently). Reports carry counts, never hint text."""
from __future__ import annotations

import json
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from . import memory as g

SCHEMA = "randomized-ips-v1"
B = 2000
SEED = 20261205
LEVEL = 0.90
MIN_UNITS = 5
MIN_SEPARATING = 5
HEAVY_SHARE = 0.5
MAX_EXCLUDED_SHARE = 0.10
#: §1.3: randomized rows are admitted to default training only after the counter-test (§1.5) adopts them. Until then the export marks
#: them "randomized_unadopted" and the kit withholds them. Changing this is a release after the counter-test, never a default.
ADOPTED = False


@dataclass
class Action:
    id: str
    conversation: str
    stratum: tuple
    offer: dict            # hint -> p_offer
    shown: set
    held: bool
    q: float
    eps: float             # ε of the action (0 without a rest)
    rest_n: int
    epsilon_pick: bool
    ok: int
    kept: list = field(default_factory=list)   # [(hint, shown)] with 0 < π < 1

    def realised_probability(self) -> float:
        """P(the list the action actually showed) under the logged coins (§1.2)."""
        if self.held:
            return self.q
        if not self.rest_n or self.eps <= 0:
            e = 1.0
        elif self.epsilon_pick:
            e = self.eps / self.rest_n
        else:
            e = 1.0 - self.eps
        return (1.0 - self.q) * e


def _epsilon_of(offer: dict, rest_n: int) -> float:
    """ε of the action from its logged offer: every candidate further back has p = ε/|rest| (intuition.propensities)."""
    if not rest_n:
        return 0.0
    small = [p for p in offer.values() if isinstance(p, (int, float)) and 0 < p < 1]
    rest_p = min(small) if small else 0.0
    return rest_p * rest_n


def from_experience(o: g.MemoryObject, skipped: Counter) -> Action | None:
    """One action, or None with the reason counted (§1.1's exclusions). Reads the outcome tag ok:yes / ok:no only."""
    d = o.data or {}
    v = d.get("before") or {}
    offer = v.get("offer")
    if not isinstance(offer, dict) or not offer:
        skipped["no offer"] += 1
        return None
    if o.instance == "vi":
        skipped["instance vi"] += 1
        return None
    if v.get("from_memory"):
        skipped["from_memory"] += 1
        return None
    if (v.get("gate") or {}).get("arm") == "gate":
        skipped["gate arm (Z7i randomised)"] += 1
        return None
    br = d.get("before_received")
    if br is not None and br != "yes":
        skipped["before_received not yes"] += 1
        return None
    tags = set(o.hashtags)
    if "ok:yes" in tags:
        ok = 1
    elif "ok:no" in tags:
        ok = 0
        from . import metrics
        if metrics._infra_out(o):
            skipped["infrastructure failure of an excluded class"] += 1
            return None
    else:
        skipped["ok unknown"] += 1
        return None
    q = float(v.get("hold_probability") or 0.0)
    held_list = v.get("held_back") or []
    rest_n = int(v.get("rest_n") or 0)
    offer = {h: float(p) for h, p in offer.items() if isinstance(p, (int, float))}
    shown = set(v.get("shown") or [])
    a = Action(id=o.id, conversation=o.conversation or o.id, stratum=(o.instance or "?", next((t[5:] for t in tags if t.startswith("tool:")), "?")),
               offer=offer, shown=shown, held=bool(held_list), q=q, eps=_epsilon_of(offer, rest_n), rest_n=rest_n,
               epsilon_pick=bool(v.get("exploration")), ok=ok)
    for h, p in offer.items():
        pi = p * (1.0 - q)
        if 0.0 < pi < 1.0:
            a.kept.append((h, h in shown))
    if not a.kept:
        skipped["no kept unit (no coin decided any hint)"] += 1
        return None
    return a


def collect(since: str, until: str | None = None) -> tuple[list[Action], Counter]:
    """The actions of [since, until) with an offer. Read only."""
    skipped: Counter = Counter()
    with g.reading() as con:
        ids = [r[0] for r in con.execute("SELECT id FROM object WHERE kind = 'experience' AND mode = 'active' AND ts >= ?"
                                         + (" AND ts < ?" if until else "") + " AND data LIKE ? ORDER BY ts",
                                         (since, until, '%"offer"%') if until else (since, '%"offer"%'))]
    out = []
    for i in range(0, len(ids), g.VISIBLE_CHUNK):
        got = g.load_many(ids[i:i + g.VISIBLE_CHUNK])
        for oid in ids[i:i + g.VISIBLE_CHUNK]:
            if oid in got:
                a = from_experience(got[oid], skipped)
                if a is not None:
                    out.append(a)
    return out, skipped


def propensity_check(actions: list[Action]) -> dict:
    """§1.2: per logged q the realised held share among eligible actions within q ± 3 binomial SE; the same for ε among actions with a
    rest. Returns the per-value table, the excluded values and whether the window is evaluable."""
    by_q: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    by_e: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    for a in actions:
        if a.q > 0:
            c = by_q[round(a.q, 4)]
            c[0] += 1
            c[1] += a.held
        if a.rest_n and a.eps > 0 and not a.held:
            c = by_e[round(a.eps, 4)]
            c[0] += 1
            c[1] += a.epsilon_pick

    def table(m):
        rows, bad = {}, set()
        for p, (n, k) in sorted(m.items()):
            se = math.sqrt(p * (1 - p) / n) if n and 0 < p < 1 else 0.0
            okk = n > 0 and abs(k / n - p) <= 3 * se + 1e-12
            rows[str(p)] = {"actions": n, "hits": k, "share": round(k / n, 4) if n else None, "within_3se": okk}
            if not okk:
                bad.add(p)
        return rows, bad
    q_rows, q_bad = table(by_q)
    e_rows, e_bad = table(by_e)
    excluded = sum(1 for a in actions if round(a.q, 4) in q_bad or (a.rest_n and round(a.eps, 4) in e_bad))
    return {"q": q_rows, "epsilon": e_rows, "excluded_q": sorted(q_bad), "excluded_epsilon": sorted(e_bad), "excluded_actions": excluded,
            "evaluable": excluded <= MAX_EXCLUDED_SHARE * max(len(actions), 1)}


def identification(actions: list[Action]) -> tuple[dict, dict]:
    """Per hint: (shown, not-shown) kept units; and the hints that fail the separability rule, with the co-hint that blocks them."""
    units: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    co: dict[str, Counter] = defaultdict(Counter)
    sep: dict[str, Counter] = defaultdict(Counter)
    for a in actions:
        for h, s in a.kept:
            units[h][0 if s else 1] += 1
        for h, s in a.kept:
            for g_, t in a.kept:
                if g_ == h:
                    continue
                if s and t:
                    co[h][g_] += 1
                if s != t:
                    sep[h][g_] += 1
    blocked = {}
    for h, (n_s, _n_n) in units.items():
        heavy = [g_ for g_, c in co[h].items() if n_s and c >= HEAVY_SHARE * n_s]
        bad = [g_ for g_ in heavy if sep[h][g_] < MIN_SEPARATING]
        if bad:
            blocked[h] = sorted(bad)[0]
    return dict(units), blocked


def _design(actions: list[Action], hints: list[str], use_gamma: bool = True):
    """Sparse design: stratum dummies (one dropped), γ (offered) and β (shown) columns per hint; weights 1/P(realised list)."""
    import numpy as np
    from scipy import sparse
    strata = sorted({a.stratum for a in actions})
    s_ix = {s: i for i, s in enumerate(strata)}
    h_ix = {h: i for i, h in enumerate(hints)}
    ns, nh = len(strata), len(hints)
    rows, cols, vals = [], [], []
    for r, a in enumerate(actions):
        rows.append(r); cols.append(s_ix[a.stratum]); vals.append(1.0)
        for h in a.offer:
            j = h_ix.get(h)
            if j is not None:
                if use_gamma:
                    rows.append(r); cols.append(ns + j); vals.append(1.0)
                if h in a.shown:
                    rows.append(r); cols.append(ns + nh + j); vals.append(1.0)
    X = sparse.csr_matrix((vals, (rows, cols)), shape=(len(actions), ns + 2 * nh))
    w = np.array([1.0 / a.realised_probability() for a in actions])
    w = w / w.mean()
    y = np.array([float(a.ok) for a in actions])
    return X, y, w, ns, nh


def _fit(X, y, w, ns, nh):
    import numpy as np
    from scipy.sparse import diags
    from scipy.sparse.linalg import lsqr
    sw = np.sqrt(w)
    sol = lsqr(diags(sw) @ X, sw * y, atol=1e-10, btol=1e-10, iter_lim=20000)[0]
    return sol[ns + nh:]


ESTIMABLE_TOL = 1e-4
#: A1 addition (coordinator, 2026-12-06): the count of estimable hints at these thresholds is reported, computed with the same code;
#: only ESTIMABLE_TOL decides
SENSITIVITY_TOLS = (1e-3, 1e-4, 1e-5)


def estimable(X, col: int) -> tuple[bool, float]:
    """Amendment A1 (2026-12-06): β of a column is estimable iff its unit vector lies in the row space of the design, i.e. X^T z = e_col
    has an exact solution. Checked by lsqr; the relative residual must be below ESTIMABLE_TOL. A hint always shown with a constant
    number of rotating co-hints fails it: only the list effect is identified, and the minimum-norm split is an artefact."""
    import numpy as np
    from scipy.sparse.linalg import lsqr
    e = np.zeros(X.shape[1])
    e[col] = 1.0
    z = lsqr(X.T.tocsr(), e, atol=1e-12, btol=1e-12, iter_lim=50000)[0]
    res = float(np.linalg.norm(X.T @ z - e))
    return res < ESTIMABLE_TOL, res


def labels(actions: list[Action], b: int = B, seed: int = SEED, use_gamma: bool = True, with_draws: bool = False) -> dict:
    """The randomized label of every hint (states: desirable, undesirable, undecided, too_few, not_separable), with lift, the 90 %
    interval and the exposures. b and seed are the pre-registered B and seed unless a test passes smaller ones (named in its report).
    use_gamma=False exists only for the easy-action fixture (§1.4), which must show that the estimator without γ fails."""
    import numpy as np
    units, blocked = identification(actions)
    hints = sorted({h for a in actions for h in a.offer})
    X, y, w, ns, nh = _design(actions, hints, use_gamma)
    beta = _fit(X, y, w, ns, nh)
    convs = sorted({a.conversation for a in actions})
    by_conv: dict[str, list[int]] = defaultdict(list)
    for i, a in enumerate(actions):
        by_conv[a.conversation].append(i)
    rnd = random.Random(seed)
    draws = []
    for _ in range(b):
        pick = [i for c in (rnd.choice(convs) for _ in convs) for i in by_conv[c]]
        Xb, yb, wb = X[pick], y[pick], w[pick]
        draws.append(_fit(Xb, yb, wb / wb.mean(), ns, nh))
    D = np.array(draws) if draws else np.zeros((0, nh))
    lo_q, hi_q = (1 - LEVEL) / 2, 1 - (1 - LEVEL) / 2
    out = {}
    for j, h in enumerate(hints):
        n_s, n_n = units.get(h, [0, 0])
        rec = {"lift": round(float(beta[j]), 6), "exposures": {"shown": n_s, "not_shown": n_n}}
        if n_s < MIN_UNITS or n_n < MIN_UNITS:
            rec["state"] = "too_few"
        elif h in blocked:
            rec["state"] = "not_separable"
            rec["from"] = blocked[h]
        elif not (est := estimable(X, ns + nh + j))[0]:
            rec["state"] = "not_identified"  # amendment A1: only the list effect is identified, not this hint's share of it
            rec["residual"] = est[1]
        else:
            rec["residual"] = est[1]
            lo, hi = (float(np.quantile(D[:, j], lo_q)), float(np.quantile(D[:, j], hi_q))) if len(D) else (float("nan"),) * 2
            rec["interval_90"] = [round(lo, 6), round(hi, 6)]
            rec["state"] = "desirable" if lo > 0 else "undesirable" if hi < 0 else "undecided"
        out[h] = rec
    if with_draws:
        return {"labels": out, "hints": hints, "draws": D, "beta": beta}
    return out


def sensitivity(labs: dict) -> dict:
    """A1 addition: how many of the hints that reached the estimability check would be estimable at each threshold (descriptive; only
    ESTIMABLE_TOL decides the label)."""
    res = [r["residual"] for r in labs.values() if "residual" in r]
    return {"checked": len(res), "decides": ESTIMABLE_TOL, **{f"{t:g}": sum(1 for x in res if x < t) for t in SENSITIVITY_TOLS}}


def run(since: str, until: str | None = None, b: int = B, seed: int = SEED) -> dict:
    """The whole step: collect, the propensity check, then labels unless the window is not evaluable. Counts and labels per hint id."""
    actions, skipped = collect(since, until)
    check = propensity_check(actions)
    res = {"schema": SCHEMA, "since": since, "until": until, "actions": len(actions), "skipped": dict(skipped), "propensity": check,
           "b": b, "seed": seed}
    if not check["evaluable"]:
        res["state"] = "not_evaluable"
        return res
    bad_q, bad_e = set(check["excluded_q"]), set(check["excluded_epsilon"])
    kept = [a for a in actions if round(a.q, 4) not in bad_q and not (a.rest_n and round(a.eps, 4) in bad_e)]
    res["labels"] = labels(kept, b, seed)
    res["states"] = dict(Counter(r["state"] for r in res["labels"].values()))
    res["estimable_sensitivity"] = sensitivity(res["labels"])
    res["state"] = "ok"
    return res


def as_json(res: dict) -> str:
    return json.dumps(res, ensure_ascii=False, sort_keys=True)


# ---- the counter-test (§1.5, fixed before data) ----------------------------------------------------------------------------------------

GOOD, BAD, MIN_RATINGS = 0.6, 0.4, 5  # the observational rule of dataset.py, recomputed on T1 only
MIN_HINTS, MIN_PER_SIGN = 20, 10


def observational_labels(actions: list[Action]) -> dict:
    """O: today's counter rule on T1 only — per shown hint the advantage over the T1 base rate of its (instance, tool) stratum, Beta mean
    (1 + yes)/(2 + yes + no), desirable ≥ 0.6, undesirable ≤ 0.4, at least 5 ratings (bandit.book_entry's booking, recomputed)."""
    rate: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for a in actions:
        rate[a.stratum][0] += a.ok
        rate[a.stratum][1] += 1
    cnt: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for a in actions:
        k, n = rate[a.stratum]
        p = (k + 1) / (n + 2)
        for h in a.shown:
            if a.ok:
                cnt[h][0] += 1 - p
            else:
                cnt[h][1] += p
    out = {}
    for h, (y, n_) in cnt.items():
        if y + n_ >= MIN_RATINGS:
            w = (1 + y) / (2 + y + n_)
            if w >= GOOD:
                out[h] = "desirable"
            elif w <= BAD:
                out[h] = "undesirable"
    return out


def counter_test(t1: list[Action], t2: list[Action], changed: set | None = None, b: int = B, seed: int = SEED) -> dict:
    """§1.5: Δ_S = mean T2 lift of the S-desirable hints − mean T2 lift of the S-undesirable hints, for S = O and R, with a 95 % cluster
    bootstrap over T2 conversations and the paired Δ_R − Δ_O from the same resamples. The T2 target is β_h of the §1.2 regression on T2
    for hints with ≥ 5 shown and ≥ 5 not-shown kept T2 units that are estimable (A1); hints whose content changed between T1 and T2 are
    excluded (counted). Bar: lower95(Δ_R) > 0 and lower95(Δ_R − Δ_O) > 0. Not evaluable: < 20 R-labelled hints with a T2 estimate or
    < 10 per sign."""
    import numpy as np
    changed = set(changed or ())
    r1 = labels(t1, b=b, seed=seed)
    rlab = {h: r["state"] for h, r in r1.items() if r["state"] in ("desirable", "undesirable")}
    olab = observational_labels(t1)
    t2res = labels(t2, b=b, seed=seed + 1, with_draws=True)
    target = {h for h, r in t2res["labels"].items() if r["state"] in ("desirable", "undesirable", "undecided") and h not in changed}
    excluded_changed = sum(1 for h in t2res["labels"] if h in changed)
    col = {h: i for i, h in enumerate(t2res["hints"])}
    beta, D = t2res["beta"], t2res["draws"]
    nh = len(t2res["hints"])
    # beta and the draws hold only the β block (the last nh entries of the solution)

    def delta(vec, lab):
        des = [vec[col[h]] for h, st in lab.items() if st == "desirable" and h in target]
        und = [vec[col[h]] for h, st in lab.items() if st == "undesirable" and h in target]
        return (float(np.mean(des)) - float(np.mean(und))) if des and und else float("nan"), len(des), len(und)

    dR, nRd, nRu = delta(beta, rlab)
    dO, nOd, nOu = delta(beta, olab)
    bootR = np.array([delta(D[i], rlab)[0] for i in range(len(D))])
    bootO = np.array([delta(D[i], olab)[0] for i in range(len(D))])
    res = {"schema": SCHEMA + "/counter-test", "b": b, "seed": seed, "t1_actions": len(t1), "t2_actions": len(t2),
           "excluded_content_changed": excluded_changed, "target_hints": len(target), "nh": nh,
           "R": {"desirable": nRd, "undesirable": nRu, "delta": dR}, "O": {"desirable": nOd, "undesirable": nOu, "delta": dO}}
    if nRd + nRu < MIN_HINTS or nRd < MIN_PER_SIGN or nRu < MIN_PER_SIGN:
        res["state"] = "not_evaluable"
        return res

    def ci(x):
        x = x[~np.isnan(x)]
        return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))] if len(x) else [float("nan")] * 2
    res["R"]["interval_95"] = ci(bootR)
    res["O"]["interval_95"] = ci(bootO)
    paired = bootR - bootO
    res["R_minus_O"] = {"delta": dR - dO, "interval_95": ci(paired)}
    res["adopt"] = bool(res["R"]["interval_95"][0] > 0 and res["R_minus_O"]["interval_95"][0] > 0)
    res["state"] = "ok"
    return res
