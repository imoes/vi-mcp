"""Offline pairwise extension of vi_mcp.query_adapter. Never reads or writes its gate."""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

from vi_mcp import query_adapter

Key = tuple[str, str]  # object id and exact revision
TIE_TOL = 16 * float(np.finfo(np.float32).eps)


@dataclass(frozen=True)
class Request:
    """One trusted, pre-filtered snapshot. History contains prior confirmations in this session."""
    scope: str
    encoder: str  # fingerprint including model, pooling and normalization
    step: int
    query: Sequence[float]
    visible: Mapping[str, str]  # current revision per admitted id
    vectors: Mapping[Key, Sequence[float]]
    candidates: tuple[Key, ...]  # in source matrix order, as in vector.nearest
    confirmed: tuple[tuple[int, Key], ...] = ()


@dataclass(frozen=True)
class Judgment:
    request: Request
    positive: frozenset[Key]
    negative: frozenset[Key]  # explicit judgments only
    source: str  # provenance asserted by the caller, never inferred from rank


@dataclass(frozen=True)
class Decision:
    selected: Key | None
    reason: str
    ranking: tuple[tuple[Key, float], ...]
    excluded: int


def _unit(values, dimension):
    v = np.asarray(values, dtype=np.float64)
    norm = np.linalg.norm(v)
    if v.shape != (dimension,) or not np.isfinite(norm) or norm == 0:
        raise ValueError("invalid embedding")
    return v / norm


@dataclass(frozen=True)
class Adapter:
    scope: str
    encoder: str
    dimension: int
    history: bool
    coefficients: tuple[float, ...]

    @classmethod
    def cosine(cls, scope: str, encoder: str, dimension: int, *, history=False):
        width = (dimension + 1) * (2 if history else 1)
        return cls(scope, encoder, dimension, history, (1.0,) + (0.0,) * (width - 1))

    def __post_init__(self):
        if not self.encoder or not self.scope or self.dimension <= 0:
            raise ValueError("missing model identity or dimension")
        w = np.asarray(self.coefficients, dtype=np.float64)
        if w.shape != ((self.dimension + 1) * (2 if self.history else 1),) or not np.isfinite(w).all():
            raise ValueError("invalid coefficients")
        object.__setattr__(self, "coefficients", tuple(w.tolist()))

    def _pool(self, req: Request):
        if (req.scope, req.encoder) != (self.scope, self.encoder):
            raise ValueError("incompatible scope or encoder")
        if req.step < 0 or any(t >= req.step or t < 0 for t, _ in req.confirmed):
            raise ValueError("history must precede the request")

        def admitted(key):
            return key[0] in req.visible and req.visible[key[0]] == key[1]

        def vector(key):
            if key not in req.vectors:
                raise ValueError("missing embedding for a visible revision")
            return _unit(req.vectors[key], self.dimension)

        # Both arms exclude already used revisions. Only the history arm sees their values.
        seen = dict.fromkeys(k for _, k in req.confirmed if admitted(k))
        keys = tuple(k for k in dict.fromkeys(req.candidates) if admitted(k) and k not in seen)
        q = _unit(req.query, self.dimension)
        # For evaluation, visible is the entire admitted universe (including history).
        # A caller accidentally passing only a top-k shortlist must fail closed.
        if set(req.visible.items()) - set(keys) - seen.keys():
            raise ValueError("incomplete candidate pool")
        h = np.stack([vector(k) for k in keys]) if keys else np.empty((0, self.dimension))
        contexts = [q]
        if self.history:
            contexts.append(np.mean([vector(k) for k in seen], axis=0) if seen else np.zeros(self.dimension))
        return keys, h, contexts

    def _scores(self, h, contexts):
        # Same transformed query as query_adapter.scale/transform, over every admitted row.
        blocks = np.asarray(self.coefficients, dtype=np.float32).reshape(len(contexts), -1)
        transformed = np.zeros(self.dimension, dtype=np.float32)
        for block, q in zip(blocks, contexts):
            transformed += np.asarray(q, dtype=np.float32) * (block[0] + np.float32(self.dimension) * block[1:])
        scores = np.asarray(h, dtype=np.float32) @ transformed
        if not np.isfinite(scores).all():
            raise ValueError("nonfinite score")
        return scores

    def predict(self, req: Request, *, floor: float, margin: float) -> Decision:
        """Scores are relative. Fix both thresholds on separate development data."""
        if not np.isfinite([floor, margin]).all() or margin < 0:
            raise ValueError("invalid decision thresholds")
        keys, h, contexts = self._pool(req)
        scores = self._scores(h, contexts)
        # Stable ties preserve input order for ranking metrics. Abstain on a top tie.
        ranking = tuple(sorted(zip(keys, scores.tolist()), key=lambda pair: -pair[1]))
        excluded = len(req.candidates) - len(keys)
        if not ranking:
            return Decision(None, "empty", (), excluded)
        best, top = ranking[0]
        if top < floor:
            return Decision(None, "below_floor", ranking, excluded)
        if len(ranking) > 1:
            second = ranking[1][1]
            tolerance = TIE_TOL * max(1.0, abs(top), abs(second))
            if top - second <= max(margin, tolerance):
                return Decision(None, "ambiguous", ranking, excluded)
        return Decision(best, "selected", ranking, excluded)

    def fit_pairs(self, judgments: Sequence[Judgment], *, c: float) -> Adapter:
        """Return a fresh batch fit. Each judged request contributes total weight one."""
        if not np.isfinite(c) or c <= 0:
            raise ValueError("invalid regularization")
        differences, weights = [], []
        for j in judgments:
            if not j.positive or not j.negative or j.positive & j.negative:
                raise ValueError("need disjoint, nonempty judged sets")
            if j.source not in ("synthetic", "independent_review"):
                raise ValueError("unapproved label source")
            keys, h, contexts = self._pool(j.request)
            idx = [i for i, key in enumerate(keys) if key in j.positive or key in j.negative]
            x = np.hstack([query_adapter._features(q, h[idx]) for q in contexts])
            rows = dict(zip((keys[i] for i in idx), x))
            if not (j.positive | j.negative) <= rows.keys():
                raise ValueError("judgment outside eligible revisions")
            weight = 0.5 / (len(j.positive) * len(j.negative))
            for pos in sorted(j.positive):
                for neg in sorted(j.negative):
                    differences.append(rows[pos] - rows[neg])
                    weights.append(weight)
        if not differences:
            raise ValueError("no training pairs")
        delta = np.stack(differences)
        # Reversing both order and label preserves the loss and supports two-class fitting.
        fit = LogisticRegression(fit_intercept=False, solver="liblinear", random_state=0,
                                 C=c, max_iter=10000, tol=1e-9)
        with warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            fit.fit(np.vstack((delta, -delta)), np.repeat([1, 0], len(delta)),
                    sample_weight=np.tile(weights, 2))
        return Adapter(self.scope, self.encoder, self.dimension, self.history, tuple(fit.coef_[0]))


def measure(model: Adapter, cases: Sequence[tuple[Request, frozenset[Key]]], *,
            floor: float, margin: float) -> dict:
    """Full-pool retrieval and stop decisions. An empty gold set means verified no match."""
    if not cases:
        raise ValueError("no test cases")
    answerable = covered = answered = correct = false_stops = correct_stops = 0
    hit1 = hit4 = 0
    rr = restricted = 0.0
    baseline = Adapter.cosine(model.scope, model.encoder, model.dimension)
    for req, gold in cases:
        decision = model.predict(req, floor=floor, margin=margin)
        if decision.selected is not None:
            answered += 1
            correct += int(decision.selected in gold)
        elif gold:
            false_stops += 1
        else:
            correct_stops += 1
        if not gold:
            continue
        answerable += 1
        order = [k for k, _ in decision.ranking]
        rank = next((i for i, k in enumerate(order, 1) if k in gold), None)
        if rank:
            covered += 1
            rr += 1 / rank
            hit1 += int(rank == 1)
            hit4 += int(rank <= 4)
        # Diagnostic only. Mimic the old candidate restriction, preserving cosine tie order.
        cosine = baseline.predict(req, floor=floor, margin=margin).ranking
        scores = dict(decision.ranking)
        shortlist = [k for k, _ in cosine[:query_adapter.CANDIDATES]]
        shortlist.sort(key=scores.__getitem__, reverse=True)
        restricted += next((1 / i for i, k in enumerate(shortlist, 1) if k in gold), 0.0)

    def ratio(value, count):
        return value / count if count else None

    return {
        "queries": len(cases), "answerable": answerable, "answered": answered,
        "candidate_coverage": ratio(covered, answerable),
        "mrr_full": ratio(rr, answerable), "mrr_cosine_shortlist": ratio(restricted, answerable),
        "hit1": ratio(hit1, answerable), "hit4": ratio(hit4, answerable),
        "answer_rate": answered / len(cases), "correct_selection_rate": ratio(correct, answerable),
        "error_given_answer": ratio(answered - correct, answered),
        "stop_on_empty": ratio(correct_stops, len(cases) - answerable),
        "stop_on_answerable": ratio(false_stops, answerable),
    }
