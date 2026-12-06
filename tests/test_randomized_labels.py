"""Step 1 of docs/PREREG_FEEDBACK_TRAINING.md (FROZEN 2026-12-06): the fixtures of §1.4 on a simulator of the production mechanism —
four certain places, the ε slot replacing the last place of a full budget by a uniform pick from the rest, then the hold-back coin over
the whole list. The bootstrap here runs B = 200 (the pre-registered B = 2000 runs in the real labelling); that is the only deviation and
it is a test-time one."""
import random

import pytest

pytest.importorskip("scipy")

from vi_mcp import randomized_labels as rl  # noqa: E402

B_TEST = 200


def simulate(n, effects, candidates_of, eps=0.1, q=0.2, seed=1, budget=4):
    """n actions. candidates_of(i, rnd) -> (ranked candidate list, stratum key, base success). effects: hint -> additive effect."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        cands, key, b0 = candidates_of(i, rnd)
        places, rest = cands[:budget], cands[budget:]
        full = len(places) >= budget
        offer = {h: 1.0 for h in places}
        if rest:
            if full:
                offer[places[-1]] = round(1 - eps, 6)
            for h in rest:
                offer[h] = round(eps / len(rest), 6)
        shown = list(places)
        pick = False
        if rest and rnd.random() < eps:
            shown = (shown[:-1] if full else shown) + [rnd.choice(rest)]
            pick = True
        held = rnd.random() < q
        shown_now = [] if held else shown
        if held:
            pick = False
        p = b0 + sum(effects.get(h, 0.0) for h in shown_now)
        ok = int(rnd.random() < min(max(p, 0.0), 1.0))
        a = rl.Action(id=f"e{i}", conversation=f"c{i // 5}", stratum=("a", key), offer=offer, shown=set(shown_now), held=held, q=q,
                      eps=eps if rest else 0.0, rest_n=len(rest), epsilon_pick=pick, ok=ok)
        a.kept = [(h, h in a.shown) for h, pp in offer.items() if 0 < pp * (1 - q) < 1]
        out.append(a)
    return out


def test_realised_probability_follows_the_logged_coins():
    a = rl.Action("x", "c", ("a", "t"), {"h": 1.0}, set(), True, 0.2, 0.1, 10, False, 1)
    assert a.realised_probability() == pytest.approx(0.2)
    a.held, a.shown = False, {"h"}
    assert a.realised_probability() == pytest.approx(0.8 * 0.9)
    a.epsilon_pick = True
    assert a.realised_probability() == pytest.approx(0.8 * 0.1 / 10)
    a.rest_n, a.eps = 0, 0.0
    assert a.realised_probability() == pytest.approx(0.8)


def test_propensity_check_passes_a_true_coin_and_fails_a_lying_one():
    acts = simulate(3000, {}, lambda i, r: ([f"h{j}" for j in range(8)], "t", 0.7))
    ok = rl.propensity_check(acts)
    assert ok["evaluable"] and all(r["within_3se"] for r in ok["q"].values()) and all(r["within_3se"] for r in ok["epsilon"].values())
    for a in acts:  # the log says 0.05 but the coin was 0.2
        a.q = 0.05
    bad = rl.propensity_check(acts)
    assert not bad["q"]["0.05"]["within_3se"] and not bad["evaluable"]


def test_trap_fixture_contentless_skill_gets_no_row_and_the_real_hint_is_desirable():
    """§1.4: a content-less skill shown before Bash in both arms, success 95 % either way; a real hint raising success 70 → 85 %."""
    def cands(i, r):
        others = [f"o{j}" for j in r.sample(range(30), 10)]
        if i % 2:  # the skill in a certain place of every easy action: shown whenever the list is shown
            return ["skill"] + others, "easy", 0.95
        # the real hint "randomised by ε and by hold-back" (§1.4): in the last place, which the ε slot replaces, or further back
        return others[:3] + ["real"] + others[3:] if r.random() < 0.7 else others[:5] + ["real"] + others[5:], "hard", 0.70
    acts = simulate(12000, {"real": 0.15}, cands, seed=3)
    lab = rl.labels(acts, b=B_TEST)
    assert lab["real"]["state"] == "desirable", lab["real"]
    assert lab["skill"]["state"] in ("undecided", "too_few", "not_identified"), lab["skill"]


def test_amendment_a1_a_hint_always_shown_with_a_constant_co_count_is_not_identified():
    """Amendment A1: the first trap fixture (real and skill each in a certain place of every list of their stratum, three rotating
    co-hints) gave skill β −0.036 with a 90 % interval [−0.056, −0.021] — a minimum-norm split of an unidentified direction. With the
    estimability check both get no label."""
    def cands(i, r):
        others = [f"o{j}" for j in r.sample(range(30), 10)]
        if i % 2:
            return ["skill"] + others, "easy", 0.95
        return ["real"] + others, "hard", 0.70
    acts = simulate(12000, {"real": 0.15}, cands, seed=3)
    lab = rl.labels(acts, b=20)
    assert lab["skill"]["state"] == "not_identified" and lab["real"]["state"] == "not_identified", (lab["skill"], lab["real"])


def test_co_exposure_fixture_contentless_hint_co_shown_90_percent_gets_no_desirable_row():
    """§1.4: the content-less hint is co-shown with the real one in 90 % of actions and varies alone only through ε."""
    def cands(i, r):
        others = [f"o{j}" for j in r.sample(range(30), 10)]
        if r.random() < 0.9:
            return ["real", "ghost"] + others, "t", 0.70
        return ["real"] + others, "t", 0.70
    acts = simulate(15000, {"real": 0.15}, cands, seed=4)
    lab = rl.labels(acts, b=B_TEST)
    assert lab["ghost"]["state"] != "desirable", lab["ghost"]
    assert lab["real"]["state"] in ("desirable", "not_separable"), lab["real"]


def test_easy_action_fixture_needs_gamma():
    """§1.4 (draft 3): a content-less hint offered only on easy actions (95 % against 70 %). With γ it gets no desirable row; the same
    estimator without γ labels it desirable — otherwise the fixture would not test what it claims."""
    def cands(i, r):
        others = [f"o{j}" for j in r.sample(range(30), 10)]
        if i % 3 == 0:
            return ["easyhint"] + others, "t", 0.95
        return others, "t", 0.70
    acts = simulate(12000, {}, cands, seed=5)
    with_g = rl.labels(acts, b=B_TEST)
    without_g = rl.labels(acts, b=B_TEST, use_gamma=False)
    assert with_g["easyhint"]["state"] != "desirable", with_g["easyhint"]
    assert without_g["easyhint"]["state"] == "desirable", without_g["easyhint"]


def test_null_fixture_false_label_rate():
    """§1.4: 200 hints without effect, production exposure (ε 0.1, hold-back 0.05, four places), seed 20261205. Expected ≈ 10 % false
    labels at the 90 % interval; reported, and here bounded loosely (the datasheet states the measured rate of the full B)."""
    hints = [f"n{j}" for j in range(200)]

    def cands(i, r):
        return r.sample(hints, 14), "t", 0.8
    acts = simulate(20000, {}, cands, q=0.05, seed=rl.SEED)
    lab = rl.labels(acts, b=B_TEST)
    decided = [r for r in lab.values() if r["state"] in ("desirable", "undesirable", "undecided")]
    false = sum(1 for r in decided if r["state"] in ("desirable", "undesirable"))
    rate = false / max(len(decided), 1)
    print(f"null fixture: {false} false labels of {len(decided)} decided hints = {rate:.3f} (B = {B_TEST})")
    assert len(decided) >= 50
    assert rate <= 0.25


def test_a1_a_hint_estimable_only_through_hold_back_is_accepted():
    """A1 addition: a hint that is the only candidate of its situation (no rest, so no ε variation) is identified by the hold-back coin
    alone — the estimability rule must accept it, and its effect (+0.15) must be found."""
    def cands(i, r):
        if i % 2:
            return ["solo"], "solo", 0.70
        return [f"o{j}" for j in r.sample(range(30), 10)], "other", 0.70
    acts = simulate(12000, {"solo": 0.15}, cands, seed=6)
    lab = rl.labels(acts, b=B_TEST)
    assert lab["solo"]["state"] == "desirable" and lab["solo"]["residual"] < rl.ESTIMABLE_TOL, lab["solo"]
    sens = rl.sensitivity(lab)
    assert sens["decides"] == 1e-4 and sens["0.001"] >= sens["0.0001"] >= sens["1e-05"] and sens["checked"] >= 1
