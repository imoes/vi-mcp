"""Synthetic contract tests. No real search queries, embedding service or memory tables."""
from dataclasses import asdict, replace
import json

import numpy as np
import pytest

from research.z7.query_pairs import Adapter, Judgment, Request, TIE_TOL, measure


A, B, C = ("a", "1"), ("b", "1"), ("c", "1")
BASE = Adapter.cosine("pool", "encoder-1", 2)
REQ = Request("pool", "encoder-1", 3, (0.8, 0.6), dict([A, B, C]),
              {A: (1, 0), B: (0, 1), C: (-1, 0)}, (A, B, C))


def choose(model, request):
    return model.predict(request, floor=0, margin=0)


def judged(request=REQ, pos=(B,), neg=(A,)):
    return Judgment(request, frozenset(pos), frozenset(neg), "synthetic")


def test_cosine_and_scale_agree_with_query_adapter():
    req = replace(REQ, query=(4, 3))
    np.testing.assert_allclose(list(dict(choose(BASE, req).ranking).values()), [0.8, 0.6, -0.8])
    # query_adapter.scale = w_cos + dimension * w_dims
    scaled = replace(BASE, coefficients=(0.5, 0.25, 0.75))
    scores = dict(choose(scaled, req).ranking)
    assert list(scores) == [B, A, C]
    np.testing.assert_allclose(list(scores.values()), [1.2, 0.8, -0.8])


def test_fit_reverses_preference_and_accepts_unseen_ids():
    model = BASE.fit_pairs([judged(neg=(A, C))], c=1.0)
    assert choose(BASE, REQ).selected == A
    assert choose(model, REQ).selected == B
    new = ("fresh", "2")
    req = replace(REQ, candidates=(A, new), visible=dict([A, new]), vectors={A: (1, 0), new: (0, 7)})
    assert choose(model, req).selected == new
    restored = Adapter(**json.loads(json.dumps(asdict(model))))
    assert choose(restored, req) == choose(model, req)


def test_unjudged_candidates_have_no_training_weight_and_multiple_positives_share_it():
    model = BASE.fit_pairs([judged()], c=0.1)
    duplicate = replace(REQ, vectors={**REQ.vectors, C: REQ.vectors[B]})
    for pos in [(B,), (B, C)]:
        other = BASE.fit_pairs([judged(duplicate, pos)], c=0.1)
        np.testing.assert_allclose(other.coefficients, model.coefficients, atol=1e-8)


def test_history_resolves_an_otherwise_identical_query():
    # Balanced supervision: identical queries, opposite answers depending on prior evidence.
    d = ("d", "1")
    req = replace(REQ, query=(1, 1), visible=dict([A, B, C, d]), candidates=(A, B),
                  vectors={**REQ.vectors, C: (1, 0), d: (0, 1)})
    left = replace(req, visible=dict([A, B, C]), confirmed=((1, C),))
    right = replace(req, visible=dict([A, B, d]), confirmed=((2, d),))
    train = [judged(left, (A,), (B,)), judged(right)]
    without = BASE.fit_pairs(train, c=1)
    with_history = Adapter.cosine("pool", "encoder-1", 2, history=True).fit_pairs(train, c=1)
    assert choose(without, left).reason == "ambiguous"
    assert choose(with_history, left).selected == A
    assert choose(with_history, right).selected == B
    assert choose(with_history, replace(left, visible=dict([A, B]))).reason == "ambiguous"
    c2 = ("c", "2")
    updated = replace(left, visible=dict([A, B, c2]), candidates=(A, B, c2),
                      vectors={**left.vectors, c2: (-1, 0)})
    assert choose(with_history, updated).reason == "ambiguous"


def test_current_revision_and_visibility_before_scoring():
    a2 = ("a", "2")
    req = replace(REQ, visible=dict([a2, B]), candidates=(A, a2, B, B, C),
                  vectors={a2: (1, 0), B: (0, 1)}, confirmed=((2, B),))
    result = choose(BASE, req)
    assert dict(result.ranking) == {a2: pytest.approx(0.8)}
    assert result.excluded == 4
    assert choose(BASE, replace(req, visible={})).reason == "empty"
    with pytest.raises(ValueError, match="outside eligible"):
        BASE.fit_pairs([judged(req, (a2,), (A,))], c=1)


def test_stopping_and_missing_embeddings():
    assert BASE.predict(REQ, floor=0.9, margin=0).reason == "below_floor"
    assert BASE.predict(REQ, floor=0, margin=0.3).reason == "ambiguous"
    assert choose(BASE, replace(REQ, query=(1, 1))).selected is None
    with pytest.raises(ValueError, match="missing embedding"):
        choose(BASE, replace(REQ, vectors={}))


@pytest.mark.parametrize("scale", [1, 128])
@pytest.mark.parametrize("steps, selected", [(15, None), (16, None), (17, A)])
def test_float32_boundary(scale, steps, selected):
    # Unit vectors with a representable score gap on either side of the relative guard.
    b = 1.0 - steps * float(np.finfo(np.float32).eps)
    req = replace(REQ, query=(1, 0), vectors={**REQ.vectors, B: (b, np.sqrt(1-b*b))})
    model = replace(BASE, coefficients=(scale, 0, 0))
    result = choose(model, req)
    if steps == 16:
        assert result.ranking[0][1] - result.ranking[1][1] == TIE_TOL * scale
    assert result.selected == selected


def test_rank_ties_follow_source_matrix_order_but_never_select_a_winner():
    # The first row in the source matrix has the lower cosine and the later id.
    req = replace(REQ, candidates=(B, A, C))
    model = replace(BASE, coefficients=(0, 0, 0))
    result = choose(model, req)
    assert result.reason == "ambiguous"
    assert [k for k, _ in result.ranking] == [B, A, C]
    assert choose(BASE, req).selected == A
    assert measure(model, [(req, {B})], floor=0, margin=0)["mrr_full"] == 1


@pytest.mark.parametrize("changes", [
    {"encoder": "new"}, {"scope": "other"}, {"confirmed": ((3, A),)},
    {"confirmed": ((4, A),)}, {"query": (np.nan, 0)}, {"query": (0, 0)}, {"query": (1,)},
])
def test_bad_context_cannot_score_or_fit(changes):
    req = replace(REQ, **changes)
    with pytest.raises(ValueError):
        choose(BASE, req)
    with pytest.raises(ValueError):
        BASE.fit_pairs([judged(req)], c=1)


@pytest.mark.parametrize("training", [[], [judged(pos=())], [judged(neg=())], [judged(neg=(B,))]])
def test_no_implicit_or_contradictory_labels(training):
    with pytest.raises(ValueError):
        BASE.fit_pairs(training, c=1)


def test_pair_preference_does_not_guarantee_top_one():
    # The unjudged third item can win even though the supervised pair is correct.
    fit = BASE.fit_pairs([judged()], c=1)
    result = choose(fit, REQ)
    scores = dict(result.ranking)
    assert scores[B] > scores[A]
    assert result.selected == C
    assert measure(fit, [(REQ, {B})], floor=0, margin=0)["error_given_answer"] == 1


def test_reject_shortlist_and_unreviewed_training_source():
    with pytest.raises(ValueError, match="incomplete"):
        choose(BASE, replace(REQ, candidates=(A, B)))
    with pytest.raises(ValueError, match="label source"):
        BASE.fit_pairs([replace(judged(), source="clicked")], c=1)


def test_full_order_catches_both_gain_and_harm_beyond_cosine_top_50():
    keys = tuple((f"k{i}", "1") for i in range(50)) + (B,)
    req = replace(REQ, visible=dict(keys), candidates=keys,
                  vectors={k: (1, 0) if k != B else (0, 1) for k in keys})
    scaled = replace(BASE, coefficients=(0, 0, 1))
    # B jumps from position 51 to 1. The old gate cannot see either change.
    win = measure(scaled, [(req, {B})], floor=0, margin=0)
    assert win["mrr_full"] == 1 and win["mrr_cosine_shortlist"] == 0
    harm = measure(scaled, [(req, {keys[0]})], floor=0, margin=0)
    assert harm["mrr_full"] == 0.5 and harm["mrr_cosine_shortlist"] == 1


def test_full_order_matches_both_search_functions_with_adapter_on(monkeypatch):
    from vi_mcp import query_adapter, vector

    keys = tuple((f"k{i}", "1") for i in range(50)) + (B,)
    rows = {k: (1, 0) if k != B else (0, 1) for k in keys}
    req = replace(REQ, visible=dict(keys), candidates=keys, vectors=rows)
    model = replace(BASE, coefficients=(0, 0, 1))
    ids = [key[0] for key in keys]
    matrix = np.asarray(list(rows.values()), dtype=np.float32)
    monkeypatch.setattr(vector, "matrix", lambda: (ids, dict(zip(ids, range(len(ids)))), matrix))
    monkeypatch.setattr(vector, "embed_texts", lambda *a, **kw: [req.query])
    monkeypatch.setattr(query_adapter, "_row", lambda: (
        "on", "", req.encoder, 2, json.dumps({"cos": 0, "dims": [0, 1]}), None))
    monkeypatch.setitem(query_adapter._cache, "model", (req.encoder, 2))
    nearest, _ = vector.nearest("synthetic", set, limit=len(ids))
    similar = vector.similar("synthetic", ids, limit=len(ids))
    expected = [k[0] for k, _ in choose(model, req).ranking]
    assert expected[0] == B[0]
    assert expected == [k for k, _ in nearest] == [k for k, _ in similar]


def test_coverage_stop_and_multiple_targets_are_separate():
    empty = replace(REQ, visible={})
    tie = replace(REQ, query=(1, 1))
    report = measure(BASE, [(REQ, {A, B}), (empty, {B}), (empty, set()), (tie, {A})],
                     floor=0, margin=0)
    assert report["candidate_coverage"] == pytest.approx(2/3)
    assert report["answer_rate"] == 0.25
    assert report["error_given_answer"] == 0
    assert report["stop_on_empty"] == 1
    assert report["stop_on_answerable"] == pytest.approx(2/3)
    assert report["correct_selection_rate"] == pytest.approx(1/3)
    none = measure(BASE, [(empty, set())], floor=0, margin=0)
    assert none["error_given_answer"] is None and none["mrr_full"] is None


def test_linear_scoring_matches_original_features_on_two_context_blocks():
    from vi_mcp.query_adapter import _features

    rng = np.random.default_rng(42)
    model = Adapter("pool", "encoder-1", 8, True, tuple(rng.normal(size=18)))
    contexts = rng.normal(size=(2, 8))
    objects = rng.normal(size=(257, 8))
    x = np.hstack([_features(q, objects) for q in contexts])
    np.testing.assert_allclose(model._scores(objects, contexts), x @ model.coefficients,
                               rtol=2e-6, atol=2e-5)
