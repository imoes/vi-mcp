"""Offline checks with fabricated sources and stubbed replies only."""
import json

import numpy as np
import pytest

from research.z7r import teacher as t
from research.z7r.direction import hit_bounds


def source(i):
    return t.Source("private-key-" + str(i), "revision", "Item " + str(i),
                    f"Example {i} has a specific answer in this passage. " + "filler " * 10)


def test_disjoint_assignment():
    rows = [source(i) for i in range(1900)]
    rows.append(t.Source("duplicate", "v", "Other title", rows[0].body))
    rows.append(t.Source("same-view", "v", rows[1].title, rows[1].body))
    phases = t.split_sources(rows)
    assert phases == t.split_sources(reversed(rows))
    assert tuple(map(len, phases.values())) == t.MAX_SOURCES
    items = sum(phases.values(), [])
    assert len({s.key for s in items}) == len({s.body for s in items}) == len(items)
    with pytest.raises(ValueError):
        t.split_sources(rows + [rows[0]])
    with pytest.raises(ValueError):
        t.split_sources(rows[:100])


def test_generation_and_duplicate_filter():
    seen = set()
    obj = source(5)
    assert "private-key" not in str(t.generate_messages(obj))
    result = {"query": "What is the fifth result?", "evidence": "specific answer"}
    assert t.accept_query(obj, result, seen) == result["query"]
    for bad in [dict(result, query="WHAT  is the fifth result?"),
                dict(result, evidence="invented text"), dict(result, query="has a specific answer"),
                dict(result, query="Does it say specific answer elsewhere?"), {"query": 0}]:
        with pytest.raises(ValueError):
            t.accept_query(obj, bad, seen)


def test_agreement_and_abstention():
    order = (1, 2, 0, 3, 5)
    first = {"grades": [0, 0, 2, 1, 2]}
    reverse = {"grades": [3, 1, 3, 2, 0]}
    assert t.training_pair(0, order, first, reverse) == ({0, 5}, {1})
    for grades in ([3, 1, 0, 2, 0], [3, 1, 3, 2, 1], [True, 1, 3, 2, 0], [3]):
        with pytest.raises(ValueError):
            t.training_pair(0, order, first, {"grades": grades})


def test_stub_teacher_through_fit_and_blind_join():
    rows = [source(i) for i in range(8)]
    m = np.eye(8, dtype=np.float32)
    rng = np.random.default_rng(4)
    q = np.array([.6, .8, 0, 0, 0, 0, 0, 0], dtype=np.float32)
    order = t.train_candidates(m, q, 0, rng)
    assert {0, 1, 2} <= set(order)
    grades = [3 if i == 0 else 0 for i in order]
    pos, neg = t.training_pair(0, order, {"grades": grades}, {"grades": grades[::-1]})
    u = t.fit_direction(rows, m, [(q, pos, neg)], "simulated")
    assert u[0] > u[1] and np.mean(u*u) == pytest.approx(1)
    with pytest.raises(ValueError):
        t.fit_direction(rows, m, [(q, pos, {8})], "simulated")
    for alpha in (None, 0., .9):
        with pytest.raises(ValueError):
            t.blind_task("test", "query", q, rows, m, u, rng, locked_alpha=alpha)
    for phase, alpha, k in [("dev", None, 5), ("test", .5, 2)]:
        messages, (arms, keys) = t.blind_task(phase, "query", q, rows, m, u, rng, locked_alpha=alpha)
        payload = json.loads(messages[1]["content"])
        assert set(payload) == {"query", "passages"}
        assert "private-key" not in str(messages)
        assert len(arms) == k and len(payload["passages"]) == len(set(keys)) == len(keys)
        assert payload["passages"] == [rows[i].passage for i in keys]
        _, bounds, unknown = hit_bounds(arms, dict.fromkeys(keys, None))
        assert len(bounds) == k-1 and unknown == len(keys)
