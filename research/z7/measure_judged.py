"""Z7 measurement on judged searches (PREREG_Z7_QA_PAIRS): cosine (C), pairwise query model (Q), pointwise adapter (P), each over
the FULL eligible pool. Reads a read-only memory copy with plain sqlite3; writes one JSON with aggregates (no query text, no ids).

Usage: python3 -I measure_judged.py DB_PATH EXPECTED_SHA256 OUT.json [--dry-split]
  --dry-split: build the eligible set and the split, report their sizes, fit nothing and score nothing.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from vi_mcp import query_adapter  # noqa: E402  (features and the pointwise fit; never its gate or tables)
from research.z7.query_pairs import Adapter, Judgment, Request, TIE_TOL  # noqa: E402

MODEL, DIM = "embed", 1024
TRAIN_SHARE, DEV_SHARE = 0.7, 0.2
C_GRID = (0.01, 0.1, 1.0)
MIN_TEST = 60
MIN_GAIN = 0.02
BOOT, SEED = 10_000, 20261216
REV = "copy"
SCOPE, ENCODER = "prodcopy", "embed/1024/cached"


def norm(q: str) -> str:
    return " ".join(str(q or "").split())


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---- data -----------------------------------------------------------------------------------------------------------
def load(path: str):
    c = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    ok_obj = {r[0] for r in c.execute("SELECT id FROM object WHERE mode = 'active' AND visibility != 'private'")}
    ids, rows = [], []
    for oid, dim, raw in c.execute("SELECT id, dim, raw FROM vector WHERE model = ? AND dim = ? ORDER BY rowid", (MODEL, DIM)):
        if oid in ok_obj:
            ids.append(oid)
            rows.append(np.frombuffer(raw, dtype=np.float32, count=dim))
    m = np.vstack(rows).astype(np.float32)
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    pos = {oid: i for i, oid in enumerate(ids)}
    qcache = {r[0]: np.frombuffer(r[2], dtype=np.float32, count=r[1]) for r in
              c.execute("SELECT sha, dim, raw FROM query_vector WHERE model = ? AND dim = ?", (MODEL, DIM))}
    per = defaultdict(lambda: {"pos": set(), "neg": set(), "ts": None, "query": None})
    for search, ts, sts, query, oid, grade in c.execute(
            "SELECT search, ts, search_ts, query, object_id, grade FROM relevance_judgment"):
        e = per[search]
        e["ts"] = sts or ts
        e["query"] = norm(query)
        if grade is not None and grade >= 2:
            e["pos"].add(oid)
        elif grade == 0:
            e["neg"].add(oid)
    return ids, pos, m, qcache, per


def eligible(pos, qcache, per):
    why = Counter()
    out = []
    for s, e in per.items():
        if not e["pos"] or not e["neg"]:
            why["no_pos_and_neg"] += 1
            continue
        p, n = e["pos"] & pos.keys(), e["neg"] & pos.keys()
        if not p or not n:
            why["no_pool_vector_on_a_side"] += 1
            continue
        if (e["pos"] - pos.keys()):
            why["positives_outside_pool_dropped"] += 1  # counted; the search stays with its in-pool positives
        k = hashlib.sha256(f"{MODEL}\n{e['query']}".encode()).hexdigest()
        if k not in qcache:
            why["no_cached_query_vector"] += 1
            continue
        q = np.asarray(qcache[k], dtype=np.float32)
        q = q / (float(np.linalg.norm(q)) or 1.0)
        out.append({"ts": e["ts"] or "", "query": e["query"], "pos": p, "neg": n, "q": q})
    out.sort(key=lambda r: r["ts"])
    return out, dict(why)


def split(rows):
    cut = int(len(rows) * TRAIN_SHARE)
    train, test = rows[:cut], rows[cut:]
    test_q = {r["query"] for r in test}
    removed = sum(1 for r in train if r["query"] in test_q)
    train = [r for r in train if r["query"] not in test_q]
    d = int(len(train) * (1 - DEV_SHARE))
    return train[:d], train[d:], test, removed, (test[0]["ts"] if test else None)


# ---- arms -----------------------------------------------------------------------------------------------------------
def judgments(rows, m, pos):
    out = []
    for r in rows:
        keys = [(o, REV) for o in sorted(r["pos"] | r["neg"])]
        req = Request(SCOPE, ENCODER, 1, tuple(r["q"].tolist()), {o: REV for o, _ in keys},
                      {k: tuple(m[pos[k[0]]].tolist()) for k in keys}, tuple(keys))
        out.append(Judgment(req, frozenset((o, REV) for o in r["pos"]), frozenset((o, REV) for o in r["neg"]), "independent_review"))
    return out


def scale_q(model: Adapter) -> np.ndarray:
    """The query-only adapter's scale, as in query_pairs._scores (float32): q ⊙ (w0 + D·w)."""
    w = np.asarray(model.coefficients, dtype=np.float32)
    return w[0] + np.float32(model.dimension) * w[1:model.dimension + 1]


def scale_p(w: dict) -> np.ndarray:
    return np.float32(w["cos"]) + np.float32(DIM) * np.asarray(w["dims"], dtype=np.float32)


def fit_p(rows, m, pos, c):
    ex = [{"query": r["query"], "positives": set(r["pos"]), "negatives": set(r["neg"])} for r in rows]
    qv = {r["query"]: r["q"] for r in rows}
    return query_adapter._fit(ex, qv, pos, m, c)


def ranks(rows, m, pos, s):
    """1-based rank of the best positive in the full pool (stable: ties keep matrix order), plus the top-50-cosine view."""
    full, short, top = [], [], []
    for r in rows:
        q = r["q"] if s is None else r["q"] * s
        sc = m @ q
        cos = m @ r["q"]
        prow = np.array(sorted(pos[o] for o in r["pos"]))
        best = prow[np.argmax(sc[prow])]
        b = sc[best]
        rank = int((sc > b).sum() + (sc[:best] == b).sum() + 1)
        full.append(rank)
        cand = np.argsort(-cos, kind="stable")[:query_adapter.CANDIDATES]
        order = cand[np.argsort(-sc[cand], kind="stable")]
        hit = [i for i, x in enumerate(order) if int(x) in set(prow.tolist())]
        short.append(hit[0] + 1 if hit else None)
        srt = np.sort(sc)[::-1]
        top.append((float(srt[0]), float(srt[1])))
    return full, short, top


def rr(rs):
    return np.array([0.0 if r is None else 1.0 / r for r in rs])


def boot(diff, seed=SEED, n=BOOT):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n, len(diff)))
    means = diff[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def choose_c(train, dev, m, pos, fit):
    best = None
    base = rr(ranks(dev, m, pos, None)[0]).mean()
    table = {}
    for c in C_GRID:
        s = fit(train, c)
        v = rr(ranks(dev, m, pos, s)[0]).mean() if s is not None else float("nan")
        table[str(c)] = round(float(v), 5)
        if s is not None and (best is None or v > best[1]):
            best = (c, v)
    return (best[0] if best else None), table, round(float(base), 5)


def main(argv):
    db, want, out = argv[1], argv[2], Path(argv[3])
    dry = "--dry-split" in argv
    got = sha256(db)
    if got != want:
        out.write_text(json.dumps({"stop": "copy sha256 differs", "got": got}, indent=1) + "\n")
        return 2
    ids, pos, m, qcache, per = load(db)
    rows, why = eligible(pos, qcache, per)
    tr, dev, test, removed, cutoff = split(rows)
    res = {"copy_sha256": got, "pool": len(ids), "eligible": len(rows), "excluded": why, "train": len(tr), "dev": len(dev),
           "test": len(test), "train_removed_same_text_as_test": removed, "cutoff_ts": cutoff,
           "arm_H": "not testable: no judged search links to a session"}
    if dry:
        out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        return 0
    if len(test) < MIN_TEST:
        res["stop"] = f"not measurable: {len(test)} test searches < {MIN_TEST}"
        out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
        return 0
    base = Adapter.cosine(SCOPE, ENCODER, DIM)
    fq = lambda rws, c: scale_q(base.fit_pairs(judgments(rws, m, pos), c=c))
    fp = lambda rws, c: (lambda w: None if w is None else scale_p(w))(fit_p(rws, m, pos, c))
    cq, tq, dev_c = choose_c(tr, dev, m, pos, fq)
    cp, tp, _ = choose_c(tr, dev, m, pos, fp)
    full_train = tr + dev
    sq, sp = fq(full_train, cq), fp(full_train, cp)
    # abstention thresholds from DEV (reported only): floor = 10th percentile of Q's top score on DEV
    dev_top = ranks(dev, m, pos, fq(tr, cq))[2]
    floor = float(np.percentile([t[0] for t in dev_top], 10))
    arms = {"C": None, "Q": sq, "P": sp}
    R = {a: ranks(test, m, pos, s) for a, s in arms.items()}
    rrs = {a: rr(R[a][0]) for a in arms}
    dq, dp = rrs["Q"] - rrs["C"], rrs["P"] - rrs["C"]
    lo, hi = boot(dq)
    mean = float(dq.mean())
    decision = "Q better" if (lo > 0 and mean >= MIN_GAIN) else ("Q worse" if hi < 0 else "no evidence")
    stops = [t[0] < floor or (t[0] - t[1]) <= TIE_TOL * max(1.0, abs(t[0]), abs(t[1])) for t in R["Q"][2]]
    hard = [i for i in range(len(test)) if min(R[a][0][i] for a in arms) > 4]
    res.update({
        "c_Q": cq, "c_P": cp, "dev_mrr_Q_by_c": tq, "dev_mrr_P_by_c": tp, "dev_mrr_C": dev_c,
        "mrr_full": {a: round(float(rrs[a].mean()), 5) for a in arms},
        "mrr_cosine_top50": {a: round(float(rr(R[a][1]).mean()), 5) for a in arms},
        "hit1": {a: round(float(np.mean([r == 1 for r in R[a][0]])), 5) for a in arms},
        "hit4": {a: round(float(np.mean([r <= 4 for r in R[a][0]])), 5) for a in arms},
        "primary_Q_minus_C": {"mean": round(mean, 5), "ci95": [round(lo, 5), round(hi, 5)], "decision": decision},
        "P_minus_C": {"mean": round(float(dp.mean()), 5), "ci95": [round(x, 5) for x in boot(dp)]},
        "harm_count_Q_below_C": int(sum(R["Q"][0][i] > R["C"][0][i] for i in range(len(test)))),
        "gain_count_Q_above_C": int(sum(R["Q"][0][i] < R["C"][0][i] for i in range(len(test)))),
        "abstention_Q": {"floor_dev_p10": floor, "stop_rate_all": round(float(np.mean(stops)), 5),
                         "stop_rate_hard": (round(float(np.mean([stops[i] for i in hard])), 5) if hard else None),
                         "hard_n": len(hard)},
    })
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
