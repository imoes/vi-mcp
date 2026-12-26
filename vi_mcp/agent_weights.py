"""Learn a diagonal correction after the pinned company projection, never during a request."""
import json

import numpy as np

from . import agent_qualify, company_adapter as ca, dataset, evaluation, memory as g, query_adapter as qa

SLOT = 2  # independent of the native query adapter (slot 1)


def _pin(c):
    return [c["sha"], c["props_sha"], c["url_sha"], sorted(c["passed"])]


def current(c):
    """Only apply weights measured for this exact base, encoder and set of admitted indexes."""
    try:
        row = qa._row(SLOT)
        if row and row[0] == "on" and tuple(row[2:4]) == (c["model"], ca.DIM):
            w = json.loads(row[4])
            if w["pin"] == _pin(c):
                s = np.asarray(w["scale"], dtype=float)
                if s.shape == (ca.DIM,) and np.isfinite(s).all() and np.linalg.norm(s):
                    return s
    except Exception as exc:
        ca.count("agent_weights_unavailable")
        ca.log(f"Using pinned weights ({type(exc).__name__})")
    return None


def _corpus(c):
    targets, excluded, groups = dataset._eval_hold_out()
    groups.update(evaluation.group_of(o) for o in g.load_many(list(targets)).values())
    ids, vectors, held, train, test = [], [], set(), {}, {}
    with g.lock:
        admitted = c["passed"].intersection(r[0] for r in g.db().execute("SELECT name FROM vi_index WHERE explicit=0"))
    if not admitted:
        return ids, None, held, [], []
    with g.lock:
        rows = g.db().execute(
            "SELECT id FROM object WHERE mode = 'active' AND visibility != 'private' "
            "AND kind IN ('insight','rule','page') AND idx IN (" + ",".join("?" for _ in admitted) + ") ORDER BY id",
            tuple(sorted(admitted))).fetchall()
    for i in range(0, len(rows), 128):
        batch = [r[0] for r in rows[i:i + 128]]
        objects = g.load_many(batch)
        with g.lock:
            stored = {r[0]: r[1:] for r in g.db().execute(
                "SELECT id,model,dim,text_sha,raw FROM vector WHERE id IN (" + ",".join("?" for _ in batch) + ")", batch)}
        for oid in batch:
            o = objects.get(oid)
            if not ca._eligible(o, c, admitted=admitted):
                continue
            v = ca._checked_vector(o, c, stored.get(oid))
            if v is None:
                continue
            group = evaluation.group_of(o)
            if oid in targets or group in groups:
                continue
            ids.append(oid)
            vectors.append(v / np.linalg.norm(v))
            if qa._held_out(group):
                held.add(oid)
            data = o.data.get("qa") or {}
            if ((data.get("version") or {}).get("prompt") != agent_qualify.AGENT_PROMPT
                    or not agent_qualify._eligible(o) or any(agent_qualify.needs(o).values())):
                continue
            probe = (data.get("probe") or {}).get("question")
            if probe:
                excluded.add(dataset._norm(probe))
            if oid in held:
                if probe and group not in test:
                    test[group] = {"query": probe, "positives": {oid}}
                continue
            for pair in data["pairs"]:
                q = pair["question"]
                train.setdefault(q, {"query": q, "positives": set(), "negatives": set()})["positives"].add(oid)
    queries = [train[q] for q in sorted(train, key=lambda t: ca._digest(t.encode())) if dataset._norm(q) not in excluded]
    distinct = {dataset._norm(e["query"]): e for e in test.values()}
    return ids, np.asarray(vectors, dtype=np.float32), held, queries[:qa.MAX_TRAIN_QUERIES], list(distinct.values())


def _scores(test, raw, projected, pos, m, scales):
    """Fixed top-20 cosine shortlist, including misses. Only the ordering changes."""
    scores = []
    for e in test:
        q = e["query"]
        cand = np.argsort(-(m @ raw[q]), kind="stable")[:20]
        target = pos[next(iter(e["positives"]))]
        def rr(s):
            order = cand[np.argsort(-(m[cand] @ (projected[q] * s)), kind="stable")]
            return next((1 / rank for rank, ix in enumerate(order, 1) if ix == target), 0.)
        scores.append([rr(s) for s in scales])
    return np.asarray(scores).T


def run():
    c = ca.settings()
    if not c:
        return {"state": "skipped", "reason": "base unavailable"}
    if qa.scale(ca.DIM) is not None:
        return {"state": "skipped", "reason": "native adapter takes precedence in vector.nearest"}
    ids, m, held, train, test = _corpus(c)
    info = {"train": len(train), "test": len(test), "documents": len(ids)}
    if len(train) < qa.MIN_TRAIN_QUERIES or len(test) < qa.MIN_TEST_QUERIES:
        return {**info, "state": "skipped", "reason": "too few agent questions or independent probes"}
    texts = list(dict.fromkeys(e["query"] for e in train + test))
    encoder = ca._digest(json.dumps([c["model"], c["props_sha"], c["url_sha"]]).encode())
    raw = qa.query_vectors(texts, encoder)
    if any(t not in raw or raw[t].shape != (ca.DIM,) or not np.linalg.norm(raw[t]) for t in texts):
        return {**info, "state": "skipped", "reason": "incomplete query embeddings"}
    qa.prune_vectors(texts, encoder)
    z = np.stack([raw[t] for t in texts]) @ c["w"] + c["b"]
    norms = np.linalg.norm(z, axis=1)
    if not np.isfinite(z).all() or not np.all(norms > 0):
        return {**info, "state": "skipped", "reason": "invalid projection"}
    projected = dict(zip(texts, (z / norms[:, None]).astype(np.float32)))
    pos = {oid: i for i, oid in enumerate(ids)}
    fit_ids = [oid for oid in ids if oid not in held]
    fit_pos = {oid: i for i, oid in enumerate(fit_ids)}
    w = qa._fit(train, projected, fit_pos, m[[pos[k] for k in fit_ids]], c=0.01)
    if w is None:
        return {**info, "state": "skipped", "reason": "no contrastive examples"}
    scale = w["cos"] + ca.DIM * np.asarray(w["dims"])
    prior = current(c)
    base, live, new = _scores(test, raw, projected, pos, m, [1., 1. if prior is None else prior, scale])
    info.update(base_mrr=float(base.mean()), live_mrr=float(live.mean()), candidate_mrr=float(new.mean()))
    info.update(better=int((new > live).sum()), worse=int((new < live).sum()),
                shortlist_hits=int((base > 0).sum()))
    for ref in (base, live):
        delta = new - ref
        if not delta.mean() > 2 * delta.std(ddof=1) / np.sqrt(len(delta)):
            return {**info, "state": "retained", "reason": "gain <= two paired standard errors"}
    if not np.isfinite(scale).all() or not np.linalg.norm(scale):
        return {**info, "state": "retained", "reason": "invalid weights"}
    qa._set("on", c["model"], ca.DIM, {"pin": _pin(c), "scale": scale.tolist()}, info, slot=SLOT)
    return {**info, "state": "accepted"}
