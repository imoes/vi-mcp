"""PREREG_FEEDBACK_DISTILLATION §3–§5 and §7's fixtures (FROZEN 2026-12-06): the estimator fixture (wPI covers V of a known top-4 policy
in ≥ 90 % of 200 seeded replications under the production mechanism; list-level SNIPS beside it as the negative case), a KL fit recovers
a synthetic teacher's order, a position-biased teacher is detected, and the counter-test runs end to end."""
import math
import random

import pytest

pytest.importorskip("scipy")

from vi_mcp import distill_eval as de  # noqa: E402


def _world(n, rnd, phi, base=0.5, q=0.2, eps=0.1, n_rest=15, conv_size=5, prefix=""):
    """n actions with the same candidates: 4 certain places, n_rest in the ε pool; success = base + Σ φ(shown), additive."""
    cands = [f"h{i}" for i in range(4 + n_rest)]
    places, rest = cands[:4], cands[4:]
    acts = []
    for i in range(n):
        held = rnd.random() < q
        if held:
            shown = set()
        elif rnd.random() < eps:
            shown = set(places[:-1] + [rnd.choice(rest)])
        else:
            shown = set(places)
        p = base + sum(phi.get(h, 0.0) for h in shown)
        acts.append(de.Act(id=f"{prefix}{i}", conversation=f"{prefix}c{i // conv_size}", candidates=cands, places=places, rest=rest,
                           q=q, eps=eps, full=True, shown=shown, ok=int(rnd.random() < p),
                           features={h: {f"hint:{h}": 1.0, f"q:{int(phi.get(h, 0) > 0)}": 1.0} for h in cands}))
    return acts


@pytest.mark.xfail(strict=True, reason=(
    "FINDING 2026-12-06 (before data): under the production mechanism the logged slates — empty, the four places, the places with the "
    "last one swapped for one rest item — are linearly independent, so wPI reduces exactly to list-level IPS (equal mean and SD over "
    "30 seeds: 0.747 ± 0.137, true V 0.770; E[w] = 1.000, E[r·w] = 0.770). Only ~14 of 1,500 actions match a supported target; the "
    "bootstrap covers in 167/200 (< 180). Per the frozen §5 the only remedy is more randomised exploration — a user decision and a "
    "new pre-registration. strict: the suite fails if this ever passes unexpectedly."))
def test_estimator_fixture_wpi_covers_and_list_snips_does_not_compete():
    phi = {"h0": 0.05, "h1": 0.05, "h2": 0.02, "h3": 0.0, "h7": 0.15}
    target = ["h0", "h1", "h2", "h7"]              # the places with the last one replaced by the best rest item: supported
    true_v = 0.5 + sum(phi[h] for h in target)
    cover, err_w, err_l = 0, [], []
    for seed in range(200):
        rnd = random.Random(seed)
        acts = _world(1500, rnd, phi)
        w = [(a.ok, de.pi_weight(a, target)) for a in acts]
        assert all(x is not None for _o, x in w)
        v = sum(o * x for o, x in w) / sum(x for _o, x in w)
        by = {}
        for a, (o, x) in zip(acts, w):
            by.setdefault(a.conversation, []).append((o, x))
        convs = sorted(by)
        boots = []
        for _ in range(200):
            pick = [y for c in (rnd.choice(convs) for _ in convs) for y in by[c]]
            boots.append(sum(o * x for o, x in pick) / sum(x for _o, x in pick))
        boots.sort()
        cover += boots[5] <= true_v <= boots[194]
        err_w.append((v - true_v) ** 2)
        ls = de.list_snips(acts, lambda a: target)["value"]
        err_l.append((ls - true_v) ** 2 if not math.isnan(ls) else 1.0)
    print(f"estimator fixture: wPI coverage {cover}/200, RMSE wPI {math.sqrt(sum(err_w) / 200):.4f}, "
          f"list-level SNIPS {math.sqrt(sum(err_l) / 200):.4f}")
    assert cover >= 180
    assert sum(err_w) < sum(err_l)


def test_wpi_equals_list_ips_when_the_logged_slates_are_independent():
    """The mechanism behind the finding above, asserted directly: identical estimates on every seed."""
    phi = {"h0": 0.05, "h1": 0.05, "h2": 0.02, "h7": 0.15}
    target = ["h0", "h1", "h2", "h7"]
    for seed in range(10):
        acts = _world(1500, random.Random(seed), phi)
        assert de.wpi(acts, lambda a: target)["value"] == pytest.approx(de.list_snips(acts, lambda a: target)["value"], abs=1e-9)


def test_an_unsupported_target_is_named():
    rnd = random.Random(1)
    acts = _world(50, rnd, {})
    assert de.pi_weight(acts[0], ["h0", "h4", "h5", "h6"]) is None  # two places swapped: outside the row space of Γ
    assert de.wpi(acts, lambda a: ["h0", "h4", "h5", "h6"])["share"] == 0.0


def _teacher_world(n, rnd, quality, pos_bonus=0.0):
    hints = [f"k{i}" for i in range(12)]
    acts = []
    for i in range(n):
        cands = rnd.sample(hints, 8)
        shown = cands[:4]
        shuffled = rnd.random() < 0.3
        order = rnd.sample(shown, 4) if shuffled else list(shown)
        grades = {}
        for pos, h in enumerate(order):
            g_ = quality[h] + (pos_bonus if pos == 0 else 0.0) + rnd.gauss(0, 0.3)
            grades[h] = max(0, min(3, int(round(g_))))
        acts.append(de.Act(id=str(i), conversation=f"c{i // 4}", candidates=cands, places=cands[:4], rest=cands[4:], q=0.2, eps=0.1,
                           full=True, shown=set(shown), ok=1, features={h: {f"hint:{h}": 1.0} for h in cands},
                           grades=grades, positions={h: p for p, h in enumerate(order)}, shuffled=shuffled))
    return acts


def test_a_kl_fit_recovers_the_teachers_order():
    rnd = random.Random(3)
    quality = {f"k{i}": i % 4 for i in range(12)}
    acts = _teacher_world(600, rnd, quality)
    w, vocab = de.fit_listwise(acts, de.Vocab()), None
    v = de.Vocab()
    w = de.fit_listwise(acts, v)
    score = {h: w[v.ix[f"hint:{h}"]] for h in quality}
    pairs = [(a, b) for a in quality for b in quality if quality[a] > quality[b]]
    agree = sum(1 for a, b in pairs if score[a] > score[b]) / len(pairs)
    assert agree >= 0.95, agree


def test_a_position_biased_teacher_is_detected_and_an_unbiased_one_rarely_is():
    """The check is a 95 % interval: an unbiased teacher is flagged in about 5 % of worlds (one seed flagged it at slope 0.039 [0.007,
    0.072]); over 20 seeded worlds at most 3 may be flagged, while a biased teacher is flagged in every one of 5."""
    quality = {f"k{i}": 1 + (i % 2) for i in range(12)}
    for seed in range(5):
        biased = de.position_bias(_teacher_world(800, random.Random(100 + seed), quality, pos_bonus=1.0), b=200)
        assert biased["biased"] and biased["slope"] < 0, biased
    flagged = sum(de.position_bias(_teacher_world(800, random.Random(200 + seed), quality), b=200)["biased"] for seed in range(20))
    print(f"unbiased teacher flagged in {flagged}/20 worlds")
    assert flagged <= 3


def test_the_counter_test_runs_end_to_end():
    phi = {"h0": 0.05, "h1": 0.05, "h2": 0.02, "h7": 0.15}
    rnd = random.Random(8)
    t1 = _world(1500, rnd, phi, prefix="a")
    for a in t1:  # a teacher that grades the shown hints by their true effect
        a.grades = {h: (3 if phi.get(h, 0) >= 0.1 else 2 if phi.get(h, 0) > 0 else 0) for h in a.shown}
        a.positions = {h: i for i, h in enumerate(sorted(a.shown))}
    t2 = _world(1500, random.Random(9), phi, prefix="b")
    res = de.counter_test(t1, t2, {"h7": "desirable", "h3": "undesirable"}, b=50)
    assert res["state"] in ("ok", "not_evaluable")
    assert {"validity", "position_bias", "point"} <= set(res)
    if res["state"] == "ok":
        assert {"P1", "P2", "S1", "S2", "adopt_distilled"} <= set(res)
