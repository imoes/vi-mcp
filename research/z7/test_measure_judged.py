"""Synthetic checks of measure_judged.py: its full-pool ranking equals Adapter.predict, the split never leaks query texts,
the sha guard stops, and a learnable synthetic signal is found while pure noise is not called better."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.z7 import measure_judged as MJ  # noqa: E402
from research.z7.query_pairs import Adapter, Request  # noqa: E402


def _db(path, n_obj=400, n_search=220, dim=8, signal=True, seed=0):
    rng = np.random.default_rng(seed)
    MJ.DIM = dim
    c = sqlite3.connect(path)
    c.executescript("""CREATE TABLE object (id TEXT, mode TEXT, visibility TEXT);
        CREATE TABLE vector (id TEXT, dim INT, model TEXT, ts TEXT, raw BLOB, compared TEXT, text_sha TEXT);
        CREATE TABLE query_vector (sha TEXT, model TEXT, dim INT, raw BLOB);
        CREATE TABLE relevance_judgment (search TEXT, ts TEXT, search_ts TEXT, query TEXT, search_kind TEXT, object_id TEXT,
                                         rank INT, grade INT, version TEXT, reason TEXT);""")
    H = rng.normal(size=(n_obj, dim)).astype(np.float32)
    H /= np.linalg.norm(H, axis=1, keepdims=True)
    for i in range(n_obj):
        c.execute("INSERT INTO object VALUES (?, 'active', ?)", (f"o{i}", "private" if i == n_obj - 1 else "shared"))
        c.execute("INSERT INTO vector VALUES (?, ?, 'embed', '', ?, '', '')", (f"o{i}", dim, H[i].tobytes()))
    w = np.ones(dim, dtype=np.float32)
    w[: dim // 2] = 3.0 if signal else 1.0  # informative half of the dimensions
    for s in range(n_search):
        q = rng.normal(size=dim).astype(np.float32)
        text = f"query {s}"
        c.execute("INSERT INTO query_vector VALUES (?, 'embed', ?, ?)",
                  (hashlib.sha256(f"embed\n{text}".encode()).hexdigest(), dim, q.tobytes()))
        score = H @ (q * w) if signal else rng.normal(size=n_obj)
        order = np.argsort(-score)
        ts = f"2026-12-{1 + s // 20:02d}T{s % 20:02d}:00"
        c.execute("INSERT INTO relevance_judgment VALUES (?, ?, ?, ?, 'hybrid', ?, 1, 3, 'v', '')",
                  (f"s{s}", ts, ts, text, f"o{order[0]}"))
        for k in (5, 9):
            c.execute("INSERT INTO relevance_judgment VALUES (?, ?, ?, ?, 'hybrid', ?, 2, 0, 'v', '')",
                      (f"s{s}", ts, ts, text, f"o{order[k]}"))
    c.commit()
    c.close()


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_full_pool_rank_matches_adapter_predict(tmp_path):
    rng = np.random.default_rng(1)
    dim = 6
    m = rng.normal(size=(60, dim)).astype(np.float32)
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    q = rng.normal(size=dim).astype(np.float32)
    q /= np.linalg.norm(q)
    coef = tuple([0.7] + rng.normal(scale=0.05, size=dim).tolist())
    a = Adapter("s", "e", dim, False, coef)
    keys = tuple((f"o{i}", "r") for i in range(60))
    req = Request("s", "e", 1, tuple(q.tolist()), {k: "r" for k, _ in keys}, {k: tuple(m[i].tolist()) for i, k in enumerate(keys)}, keys)
    order_pred = [int(k[0][1:]) for k, _ in a.predict(req, floor=-1e9, margin=0).ranking]
    sc = m @ (q * MJ.scale_q(a))
    order_mj = list(np.argsort(-sc, kind="stable"))
    assert order_pred == order_mj
    pos = {f"o{i}": i for i in range(60)}
    row = {"q": q, "pos": {f"o{order_mj[3]}"}}
    assert MJ.ranks([row], m, pos, MJ.scale_q(a))[0] == [4]


def test_split_removes_shared_texts_and_is_chronological():
    rows = [{"ts": f"t{i:03d}", "query": f"q{i % 50}"} for i in range(100)]
    tr, dev, test, removed, cut = MJ.split(rows)
    assert cut == "t070" and len(test) == 30
    assert not ({r["query"] for r in tr + dev} & {r["query"] for r in test})
    assert removed == sum(1 for r in rows[:70] if r["query"] in {x["query"] for x in test})
    assert all(a["ts"] <= b["ts"] for a, b in zip(tr + dev, (tr + dev)[1:]))


def test_sha_guard_stops(tmp_path):
    db = tmp_path / "v.db"
    _db(str(db))
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), "0" * 64, str(out)]) == 2
    assert json.loads(out.read_text())["stop"] == "copy sha256 differs"


def test_dry_split_counts_and_private_excluded(tmp_path):
    db = tmp_path / "v.db"
    _db(str(db))
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), _sha(db), str(out), "--dry-split"]) == 0
    r = json.loads(out.read_text())
    assert r["pool"] == 399 and r["eligible"] + sum(r["excluded"].values()) - r["excluded"].get("positives_outside_pool_dropped", 0) == 220
    assert "mrr_full" not in r


def test_signal_found_and_noise_not_called_better(tmp_path, monkeypatch):
    monkeypatch.setattr(MJ, "MIN_TEST", 30)
    monkeypatch.setattr(MJ, "BOOT", 2000)
    for signal, expect in ((True, "Q better"), (False, None)):
        db = tmp_path / f"v{signal}.db"
        _db(str(db), signal=signal)
        out = tmp_path / f"o{signal}.json"
        assert MJ.main(["x", str(db), _sha(db), str(out)]) == 0
        r = json.loads(out.read_text())
        d = r["primary_Q_minus_C"]["decision"]
        if expect:
            assert d == expect, r["primary_Q_minus_C"]
        else:
            assert d != "Q better", r["primary_Q_minus_C"]
