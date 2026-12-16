"""Synthetic checks of measure_judged.py (revision 2, after Codex's review question:1b4d3e1393745d74ee4b4d38): its full-pool ranking
equals Adapter._scores on the same canonical arrays (also at a float32 quasi-tie, identical rows and several positives), invalid input
stops with a named reason and no measured value, every fit refuses a convergence warning, the split keeps time blocks and never leaks
texts, late labels stay out of earlier fits, the search-log linkage and clusters are counted, and a learnable synthetic signal is
found while pure noise is not called better."""
import hashlib
import json
import sqlite3
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest
from sklearn.exceptions import ConvergenceWarning

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.z7 import measure_judged as MJ  # noqa: E402
from research.z7.query_pairs import Adapter  # noqa: E402


@pytest.fixture(autouse=True)
def _dim():
    old = MJ.DIM
    yield
    MJ.DIM = old


def _db(path, n_obj=400, n_search=220, dim=8, signal=True, seed=0, link_every=2):
    rng = np.random.default_rng(seed)
    MJ.DIM = dim
    c = sqlite3.connect(path)
    c.executescript("""CREATE TABLE object (id TEXT, ts TEXT, mode TEXT, visibility TEXT);
        CREATE TABLE vector (id TEXT, dim INT, model TEXT, ts TEXT, raw BLOB, compared TEXT, text_sha TEXT);
        CREATE TABLE query_vector (sha TEXT, model TEXT, dim INT, raw BLOB);
        CREATE TABLE relevance_judgment (search TEXT, ts TEXT, search_ts TEXT, query TEXT, search_kind TEXT, object_id TEXT,
                                         rank INT, grade INT, version TEXT, reason TEXT);
        CREATE TABLE search_log (ts TEXT, instance TEXT, conversation TEXT, query TEXT, search_kind TEXT, hits TEXT, opened TEXT,
                                 sid TEXT);""")
    H = rng.normal(size=(n_obj, dim)).astype(np.float32)
    for i in range(n_obj):
        c.execute("INSERT INTO object VALUES (?, '2026-11-01T00:00:00Z', 'active', ?)",
                  (f"o{i}", "private" if i == n_obj - 1 else "shared"))
        c.execute("INSERT INTO vector VALUES (?, ?, 'embed', '2026-11-01T00:00:00Z', ?, '', '')", (f"o{i}", dim, H[i].tobytes()))
    Hn = MJ.canon(H)
    w = np.ones(dim, dtype=np.float32)
    w[: dim // 2] = 3.0 if signal else 1.0  # informative half of the dimensions
    for s in range(n_search):
        q = rng.normal(size=dim).astype(np.float32)
        text = f"query {s}"
        c.execute("INSERT INTO query_vector VALUES (?, 'embed', ?, ?)",
                  (hashlib.sha256(f"embed\n{text}".encode()).hexdigest(), dim, q.tobytes()))
        score = Hn @ (q * w) if signal else rng.normal(size=n_obj)
        order = np.argsort(-score)
        ts = f"2026-12-{1 + s // 20:02d}T{s % 20:02d}:00:00Z"
        key = MJ.search_key(ts, "inst", text)
        if s % link_every == 0:
            c.execute("INSERT INTO search_log VALUES (?, 'inst', ?, ?, 'hybrid', '[]', NULL, 'x')", (ts, f"conv{s // 4}", text))
        c.execute("INSERT INTO relevance_judgment VALUES (?, ?, ?, ?, 'hybrid', ?, 1, 3, 'v', '')", (key, ts, ts, text, f"o{order[0]}"))
        for k in (5, 9):
            c.execute("INSERT INTO relevance_judgment VALUES (?, ?, ?, ?, 'hybrid', ?, 2, 0, 'v', '')",
                      (key, ts, ts, text, f"o{order[k]}"))
    c.commit()
    c.close()


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _row(q, pos, search="s", query="x", ts="2026-12-01T00:00:00Z"):
    return {"q": q, "pos": set(pos), "search": search, "query": query, "ts": ts, "t": MJ.parse_ts(ts)}


def test_full_pool_rank_equals_adapter_scores_on_the_same_arrays():
    rng = np.random.default_rng(1)
    dim = 6
    m = MJ.canon(rng.normal(size=(60, dim)))
    q = MJ.canon(rng.normal(size=dim))
    a = Adapter("s", "e", dim, False, tuple([0.7] + rng.normal(scale=0.05, size=dim).tolist()))
    sc_adapter = a._scores(m, [q])
    sc_mj = m @ (q * MJ.scale_q(a))
    assert np.array_equal(sc_adapter, sc_mj)  # bitwise: the equality claim is limited to the same canonical arrays
    order = list(np.argsort(-sc_adapter, kind="stable"))
    pos = {f"o{i}": i for i in range(60)}
    assert MJ.ranks([_row(q, {f"o{order[3]}"})], m, pos, MJ.scale_q(a))[0] == [4]


def test_quasi_tie_from_the_review_ranks_like_adapter_scores():
    raw = np.array([[-0.8317570686340332, -0.5551396608352661], [-0.8317571878433228, -0.5551397204399109]])
    q = MJ.canon(np.array([0.3747832477092743, -0.9271124601364136]))
    m = MJ.canon(raw)
    a = Adapter.cosine("s", "e", 2)
    sc = a._scores(m, [q])
    stable = list(np.argsort(-sc, kind="stable"))
    pos = {"a": 0, "b": 1}
    assert MJ.ranks([_row(q, {"a"})], m, pos, MJ.scale_q(a))[0] == [stable.index(0) + 1]
    assert MJ.ranks([_row(q, {"b"})], m, pos, MJ.scale_q(a))[0] == [stable.index(1) + 1]


def test_identical_rows_and_several_positives():
    m = MJ.canon(np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0], [0.6, 0.8]]))
    q = MJ.canon(np.array([1.0, 0.0]))
    pos = {f"o{i}": i for i in range(4)}
    assert MJ.ranks([_row(q, {"o1"})], m, pos, None)[0] == [2]  # identical rows: matrix order breaks the tie
    assert MJ.ranks([_row(q, {"o0"})], m, pos, None)[0] == [1]
    assert MJ.ranks([_row(q, {"o3", "o1", "o2"})], m, pos, None)[0] == [2]  # the best positive counts


def test_nan_score_stops_and_never_ranks_first():
    m = np.array([[np.nan, 0.0], [1.0, 0.0]], dtype=np.float32)
    q = np.array([1.0, 0.0], dtype=np.float32)
    with pytest.raises(MJ.StopRun, match="nonfinite score"):
        MJ.ranks([_row(q, {"a"})], m, {"a": 0, "b": 1}, None)


def test_vector_problems_are_named():
    MJ.DIM = 2
    ok = np.array([1.0, 0.0], dtype=np.float32).tobytes()
    assert MJ.vector_problem(ok, 2) is None
    assert MJ.vector_problem(ok, 3) == "wrong_dimension"
    assert MJ.vector_problem(ok[:4], 2) == "wrong_byte_length"
    assert MJ.vector_problem(np.array([np.nan, 1.0], dtype=np.float32).tobytes(), 2) == "nonfinite_value"
    assert MJ.vector_problem(np.zeros(2, dtype=np.float32).tobytes(), 2) == "nonpositive_or_nonfinite_norm"


def test_split_keeps_time_blocks_and_removes_shared_texts():
    rows = []
    for i in range(100):
        ts = f"2026-12-01T{(i if i not in (69, 70, 71) else 69) // 60:02d}:{(i if i not in (69, 70, 71) else 69) % 60:02d}:00Z"
        rows.append(_row(None, set(), search=f"s{i:03d}", query=f"q{i % 50}", ts=ts))
    rows[56]["query"] = rows[55]["query"] = "same"
    rows.sort(key=lambda r: (r["t"], r["search"]))
    sp = MJ.split(rows)
    assert sp["test"][0]["search"] == "s069"  # the identical-time block 69-71 stays on the TEST side
    assert not ({r["query"] for r in sp["train"]} & {r["query"] for r in sp["test"]})
    assert not ({r["query"] for r in sp["inner_fit"]} & {r["query"] for r in sp["dev"]})
    assert all(sp["dev"][0]["t"] > r["t"] for r in sp["inner"])


def test_late_labels_stay_out_of_earlier_fits():
    r = {"pos_l": {"a": "2026-12-01T00:00:00Z", "b": "2026-12-09T00:00:00Z"}, "neg_l": {"c": "2026-12-09T00:00:00Z"}}
    kept, late, dropped = MJ.before([r], "2026-12-08T00:00:00Z")
    assert (kept, late, dropped) == ([], 2, 1)
    r["neg_l"]["d"] = "2026-12-02T00:00:00Z"
    kept, late, dropped = MJ.before([r], "2026-12-08T00:00:00Z")
    assert kept[0]["pos"] == {"a"} and kept[0]["neg"] == {"d"} and (late, dropped) == (2, 0)


def test_linkage_and_clusters():
    logmap = {"k1": ["c1"], "k2": ["c1"], "k3": ["c2", "c3"], "k5": [None]}
    rows = [{"search": s} for s in ("k1", "k2", "k3", "k4", "k5")]
    counts, conv = MJ.linkage(rows, logmap)
    assert counts == {"unique": 3, "unique_with_conversation": 2, "ambiguous": 1, "missing": 1}
    trs = [{"search": "k1", "query": "a"}, {"search": "k2", "query": "b"}, {"search": "k4", "query": "b"}, {"search": "k5", "query": "c"}]
    g = MJ.clusters(trs, conv)
    assert g[0] == g[1] == g[2] and g[3] != g[0]


def test_cluster_bootstrap_resamples_whole_groups():
    diff = np.array([0.9] * 4 + [0.0] * 91)
    lo, hi = MJ.boot_cluster(diff, [0] * 4 + list(range(1, 92)), n=4000)
    assert lo == 0.0 and hi > 0.0  # four copies of one event form one cluster: it is often absent from a resample


def test_choose_c_takes_the_smallest_c_on_a_tie():
    m = MJ.canon(np.eye(3))
    dev = [_row(MJ.canon(np.array([1.0, 0.1, 0.0])), {"o0"})]
    c, table = MJ.choose_c([], dev, m, {f"o{i}": i for i in range(3)}, lambda rows, c: np.ones(3, dtype=np.float32))
    assert c == MJ.C_GRID[0] and len(set(table.values())) == 1


def test_sha_guard_stops(tmp_path):
    db = tmp_path / "v.db"
    _db(str(db))
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), "0" * 64, str(out)]) == 2
    assert json.loads(out.read_text())["stop"] == "copy sha256 differs"


def test_dry_split_counts_linkage_and_private_excluded(tmp_path):
    db = tmp_path / "v.db"
    _db(str(db))
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), _sha(db), str(out), "--dry-split"]) == 0
    r = json.loads(out.read_text())
    assert r["pool"] == 399 and r["eligible"] + sum(r["excluded"].values()) - r["excluded"].get("positives_outside_pool_dropped", 0) == 220
    assert r["linkage_all_judged"] == {"unique": 110, "unique_with_conversation": 110, "missing": 110}
    assert r["design_test"]["test_clusters"] <= r["test"]
    assert "mrr_full" not in r and "c_Q" not in r


@pytest.mark.parametrize("mode", ["warn", "none"])
def test_p_fit_convergence_warning_or_missing_stops_without_values(tmp_path, monkeypatch, mode):
    monkeypatch.setattr(MJ, "MIN_TEST", 30)

    def bad_fit(ex, qv, pos, m, c):
        if mode == "warn":
            warnings.warn("injected", ConvergenceWarning)
        return None if mode == "none" else {"cos": 1.0, "dims": [0.0] * MJ.DIM}
    monkeypatch.setattr(MJ.query_adapter, "_fit", bad_fit)
    db = tmp_path / "v.db"
    _db(str(db))
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), _sha(db), str(out)]) == 0
    r = json.loads(out.read_text())
    assert r["stop"].startswith("P fit did not converge" if mode == "warn" else "P fit missing")
    assert not {"mrr_full", "c_Q", "c_P", "primary_Q_minus_C", "dev_mrr_Q_by_c"} & r.keys()


def test_judgment_check_refuses_overlap_and_outside_pool():
    m = MJ.canon(np.eye(3))
    q = MJ.canon(np.array([1.0, 0.0, 0.0]))
    with pytest.raises(MJ.StopRun, match="overlap"):
        MJ.judgments([{"q": q, "pos": {"o0"}, "neg": {"o0", "o1"}}], m, {"o0": 0, "o1": 1})
    with pytest.raises(MJ.StopRun, match="outside the pool"):
        MJ.judgments([{"q": q, "pos": {"o0"}, "neg": {"o9"}}], m, {"o0": 0, "o1": 1})


def test_signal_found_and_noise_not_called_better(tmp_path, monkeypatch):
    monkeypatch.setattr(MJ, "MIN_TEST", 30)
    monkeypatch.setattr(MJ, "BOOT", 2000)
    for signal, expect in ((True, "Q better"), (False, None)):
        db = tmp_path / f"v{signal}.db"
        _db(str(db), signal=signal)
        out = tmp_path / f"o{signal}.json"
        assert MJ.main(["x", str(db), _sha(db), str(out)]) == 0
        r = json.loads(out.read_text())
        assert "stop" not in r, r.get("stop")
        d = r["primary_Q_minus_C"]["decision"]
        if expect:
            assert d == expect, r["primary_Q_minus_C"]
        else:
            assert d != "Q better", r["primary_Q_minus_C"]


def test_late_dev_judgment_is_not_used_to_choose_c(tmp_path):
    """Codex's counter-example (question:d29206bfc9ba282b06caaee1): a DEV label judged after the TEST start moved c_Q to 1.0."""
    db = tmp_path / "v.db"
    _db(str(db), seed=6)
    c = sqlite3.connect(str(db))
    c.execute("UPDATE relevance_judgment SET ts = '2026-12-08T12:00:00Z' WHERE query = 'query 144'")
    c.commit()
    c.close()
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), _sha(db), str(out)]) == 0
    r = json.loads(out.read_text())
    assert "stop" not in r, r.get("stop")
    assert (r["dev"], r["dev_eval"], r["dev_searches_dropped_by_label_time"]) == (30, 29, 1)
    assert r["c_Q"] == 0.1  # with the unfiltered DEV it was 1.0


def test_judged_set_counts_only_graded_rows(tmp_path):
    MJ.DIM = 2
    per = {"s": {"labels": [("a", 3, "2026-12-01T00:00:00Z", "v"), ("b", 0, "2026-12-01T00:00:00Z", "v"),
                            ("c", None, "2026-12-01T00:00:00Z", "v"), ("d", 1, "2026-12-01T00:00:00Z", "v")],
                 "sts": {"2026-12-01T00:00:00Z"}, "query": {"x"}}}
    qc = {hashlib.sha256(b"embed\nx").hexdigest(): np.array([1.0, 0.0], dtype=np.float32)}
    rows, why = MJ.eligible({"a": 0, "b": 1, "c": 2, "d": 3}, qc, per)
    assert rows[0]["judged"] == {"a", "b", "d"}  # grade None is not judged; grade 1 is


def test_other_dimensions_are_counted_apart_from_the_pool(tmp_path):
    db = tmp_path / "v.db"
    _db(str(db))
    c = sqlite3.connect(str(db))
    c.execute("INSERT INTO vector VALUES ('o3', 4, 'embed', '', ?, '', '')", (np.ones(4, dtype=np.float32).tobytes(),))
    c.commit()
    c.close()
    out = tmp_path / "o.json"
    assert MJ.main(["x", str(db), _sha(db), str(out), "--dry-split"]) == 0
    r = json.loads(out.read_text())
    assert r["pool"] == 399 and r["other_dimension_rows"] == {"vector": 1} and r["invalid_pool_vectors"] == {}
