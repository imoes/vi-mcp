"""Only generated cases. No memory server, historical questions or datasets."""
from itertools import product

import numpy as np
import pytest

from research.z7r.direction import ALPHAS, blind_order, choose, decide, direction, hit_bounds, top4


def test_direction_and_identity():
    assert not direction([17., 17.]).any()
    assert not direction([1., 1.+1e-14]).any()
    s = np.array([3., 1., 9., -2.])
    u = direction(s)
    np.testing.assert_allclose(u, direction(10*s+91))
    assert abs(u.mean()) < 1e-14 and np.mean(u*u) == pytest.approx(1)
    q = np.array([1., 0., 0., 0.], dtype=np.float32)
    m = np.vstack((np.eye(4), q)).astype(np.float32)
    assert top4(m, q, u, 0.) == (0, 4, 1, 2)
    assert top4(m, q, np.zeros(4), .5) == top4(m, q, u, 0.)
    with pytest.raises(ValueError):
        direction([np.inf])
    with pytest.raises(ValueError):
        top4(m, q, u, 1.)


def test_controlled_switch_and_blind_pool():
    q = np.array([.8, .6], dtype=np.float32)
    m = np.array([[1, 0], [1, 0], [0, -1], [1, 0], [1, 0], [0, 1]], dtype=np.float32)
    arms = [top4(m, q, direction([0., 1.]), a) for a in ALPHAS]
    assert arms[0] == (0, 1, 3, 4) and arms[-1][0] == 5
    blind = blind_order(arms, np.random.default_rng(42))
    assert set(blind) == {0, 1, 3, 4, 5} and len(blind) == 5
    assert blind == blind_order(arms[::-1], np.random.default_rng(42))
    _, changes, unknown = hit_bounds(arms, {i: (3 if i == 5 else 0) for i in blind})
    assert unknown == 0 and choose([changes]*60, range(60)) == .25


def test_paired_bounds_exhaustive():
    arms = [(0, 1, 2, 3), (2, 3, 4, 5)]
    for grades in product((None, 1, 2), repeat=6):
        _, intervals, n = hit_bounds(arms, dict(enumerate(grades)))
        assert n == grades.count(None)
        offsets = []
        for vals in product((0, 3), repeat=n):
            replacements = iter(vals)
            g = [x if x is not None else next(replacements) for x in grades]
            c, r = (int(any(g[i] >= 2 for i in a)) for a in arms)
            offsets.append(r-c)
        assert intervals == [(min(offsets), max(offsets))]
    for bad in ({}, dict.fromkeys(range(6), True), dict.fromkeys(range(6), 4)):
        with pytest.raises(ValueError):
            hit_bounds(arms, bad)


def test_dev_stop_and_ties():
    x = [[(0, 0)]*4 for _ in range(100)]
    assert choose(x, range(100)) == 0.
    x[0] = [(1, 1)]*4
    assert choose(x, range(100)) == 0.
    x[1] = [(0, 1), (1, 1), (1, 1), (0, 0)]
    assert choose(x, range(100)) == .125
    with pytest.raises(ValueError):
        choose(x, [0]*100)


def test_cluster_decision():
    groups = list(range(100))*4
    rows = [(1, 1)]*60+[(0, 0)]*340
    assert decide(rows, groups)["decision"] == "better"
    assert decide([(-h, -l) for l, h in rows], groups)["decision"] == "worse"
    assert decide([(0, 1)]*400, groups)["decision"] == "undecided"
    assert decide([(0, 0)]*400, groups)["decision"] == "undecided"
    assert decide(rows, [0]*400)["decision"] == "insufficient"
    assert decide(rows[:-1], groups[:-1])["decision"] == "insufficient"
    paired = [(1, 1)]*100+[(-1, -1)]*100+[(0, 0)]*200
    assert decide(paired, groups)["decision"] == "equivalent"
    assert decide(paired, range(400))["decision"] == "undecided"
