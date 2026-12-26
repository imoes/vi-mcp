import numpy as np
import pytest
from vi_mcp import classify, company_adapter as ca, memory as g, qualify, qa_pairs, vector, intuition, tools, session


@pytest.fixture
def active(gd, monkeypatch, tmp_path):
    ca.start_background()
    c = dict(indexes=["global"], model="embed", w=np.eye(2)[::-1], b=np.zeros(2))
    monkeypatch.setattr(ca, "DIM", 2)
    monkeypatch.setattr(ca, "settings", lambda: c)
    monkeypatch.setattr(ca, "SWITCH", tmp_path / "switch")
    ca.SWITCH.touch()
    vector._table()
    calls = []
    monkeypatch.setattr(qualify, "on_access", lambda objs, *a: calls.append(("qualify", objs[0].id)))
    monkeypatch.setattr(vector, "embed_texts", lambda texts, **kw: calls.append(("embed", texts[0])) or [[1, 0]])
    return calls


def make(text, complete=True, **kw):
    d = (
        {
            "class": {"answers": "how", "memory": "procedure", "version": {"prompt": classify.prompt_hash()}},
            "qa": {"version": {"schema": qa_pairs.SCHEMA_VERSION, "prompt": "agent-v1"}},
        }
        if complete
        else {}
    )
    o = g.new_object("insight", text, ["topic:uptime", "tool:Bash"], d, instance="b", index="global", **kw)
    if complete:
        o.data["qa"].update(pairs=[{"question": "When?", "answer": text}],
                            content_sha256=qa_pairs.content_sha256(classify.document_of(o)))
        g.save(o)
    return o


def test_current_and_missing(active):
    a = make("a")
    vector.save(a.id, [1, 0], "embed", a.text)
    ca._repair(a.id, "a")
    assert active == []
    b = make("b")
    ca._repair(b.id, "a")
    ca._repair(b.id, "a")
    assert active == [("embed", "b")]
    c = make("c", False)
    vector.save(c.id, [1, 0], "embed", c.text)
    ca._repair(c.id, "a")
    assert active[-1] == ("qualify", c.id)
    assert len(active) == 2


def test_skip(active):
    for kw in [dict(visibility="private"), dict(mode="quarantine"), dict(mode="withdrawn")]:
        ca._repair(make(str(kw), False, **kw).id, "a")
    assert not active


def test_slots(active):
    a, b, p = make("a"), make("b"), make("p", visibility="private")
    vector.save(a.id, [1, 0], "embed", a.text)
    vector.save(b.id, [0, 1], "embed", b.text)
    hits = [(a.id, 1), (p.id, 0.5), (b.id, 0)]
    assert ca.reorder([1, 0], hits) == hits[::-1]
    vector.save(b.id, [0, 1], "embed", "old")
    assert ca.reorder([1, 0], hits) == hits


def test_real_feedback(active):
    a = make("uptime on the build host", False)
    with session.on_behalf(session.begin("a", "t")):
        v = intuition.before("Bash", {"command": "uptime"}, "a", False)
        assert v["zugriff"]["shown"] == [a.id]
        bid = v["vorher_id"]
        tools.call_tool("vi_after", dict(tool="Bash", ok=True, before_id=bid), "a", False)
        ca._jobs.join()
        assert ("embed", a.text) in active
        active.clear()
        tools.call_tool("vi_feedback", dict(before_id=bid, used=[]), "a", False)
        ca._jobs.join()
        assert active == [("qualify", a.id)]


def test_stale_once(active):
    a = make("changed")
    vector.save(a.id, [0, 1], "embed", "previous")
    ca._repair(a.id, "a")
    ca._repair(a.id, "a")
    assert active == [("embed", a.text)]
    assert ca._counts["vector_saved"]


def test_embed_down_never_blocks_feedback(active, monkeypatch):
    import threading

    started, release = threading.Event(), threading.Event()

    def down(texts, timeout):
        started.set()
        assert release.wait(5)
        raise TimeoutError

    monkeypatch.setattr(vector, "embed_texts", down)
    a = make("uptime on the build host")
    before = ca._counts["embed_unavailable"]
    with session.on_behalf(session.begin("a", "t")):
        v = intuition.before("Bash", {"command": "uptime"}, "a", False)
        bid = v["vorher_id"]
        try:
            tools.call_tool("vi_after", dict(tool="Bash", ok=True, before_id=bid), "a", False)
            assert started.wait(2)
            result = tools.call_tool("vi_feedback", dict(before_id=bid, used=[a.id]), "a", False)
            assert "used 1" in result
            assert not release.is_set()
        finally:
            release.set()
            ca._jobs.join()
    assert ca._counts["embed_unavailable"] == before + 1
    assert "embed_unavailable" in ca.report()


def test_kill_switch_and_pin(tmp_path, monkeypatch):
    import io
    import json

    path = tmp_path / "config"
    weights = tmp_path / "weights.npz"
    np.savez(weights, W=np.eye(2), b=np.zeros(2))
    monkeypatch.setattr(ca, "DIM", 2)
    monkeypatch.setattr(ca, "SWITCH", path)
    monkeypatch.setattr(vector, "config", {"url": "test"})
    props = {"model_path": "/models/embed.gguf", "n_ctx": 8192, "media_marker": "<__media_a__>"}
    served = [json.dumps(props).encode()]
    monkeypatch.setattr(ca.urllib.request.OpenerDirector, "open", lambda *a, **k: io.BytesIO(served[0]))
    assert ca.settings() is None
    c = dict(
        url_sha=ca._digest(b"test"),
        props_sha=ca.props_digest(served[0]),
        model="embed",
        sha=ca._digest(weights.read_bytes()),
        file=str(weights),
        indexes=["global"],
        parity={"indexes": {"global": dict(passed=True, sample=50, minimum=1.0, failed=0)}},
    )
    path.write_text(json.dumps(c))
    assert ca.settings()["w"].shape == (2, 2)
    # A restart of the embedding service draws a new media_marker and may reorder keys: still the same encoder.
    served[0] = json.dumps(dict(reversed(list({**props, "media_marker": "<__media_b__>"}.items())))).encode()
    assert ca.settings(preflight=True)["w"].shape == (2, 2)
    # Any other change of the encoder's properties disables the adapter.
    served[0] = json.dumps({**props, "n_ctx": 4096}).encode()
    assert ca.settings(preflight=True) is None
    served[0] = b"not json"
    assert ca.settings(preflight=True) is None
    served[0] = json.dumps(props).encode()
    path.unlink()
    assert ca.settings() is None
    path.write_text(json.dumps(dict(c, sha="invalid")))
    assert ca.settings() is None


def test_props_digest_is_canonical():
    import json

    base = {"b": 1, "a": {"y": [1, 2], "x": "é"}, "media_marker": "<__media_1__>"}
    same = ca.props_digest(json.dumps(base).encode())
    assert ca.VOLATILE_PROPS == ("media_marker",)
    assert ca.props_digest(json.dumps({**base, "media_marker": "other"}, indent=2).encode()) == same
    assert ca.props_digest(json.dumps({k: v for k, v in base.items() if k != "media_marker"}).encode()) == same
    assert ca.props_digest(json.dumps({**base, "b": 2}).encode()) != same
    assert same == ca._digest(b'{"a":{"x":"\\u00e9","y":[1,2]},"b":1}')
    with pytest.raises(ValueError):
        ca.props_digest(b"[1, 2]")


def test_daily_only_aggregates():
    import sqlite3
    from datetime import datetime, timedelta, timezone
    from scripts.company_daily import window, compare

    d = sqlite3.connect(":memory:")
    d.executescript("""CREATE TABLE search_log(ts,opened,search_kind);
                       CREATE TABLE usage(ts,tool,outcome,ms);""")
    now = datetime.now(timezone.utc)
    stamp = now.isoformat(timespec="milliseconds")
    d.execute("INSERT INTO search_log VALUES (?, '[]', 'tags')", (stamp,))
    d.execute("INSERT INTO search_log VALUES (?, '[1]', 'hybrid+company')", (stamp,))
    d.execute("INSERT INTO usage VALUES (?, 'vi_recall','ok',10)", (stamp,))
    row = window(d, now, now + timedelta(days=1))
    assert row["applied"] == row["hybrid"] == row["opened"] == 1
    assert not compare(row, row)
    assert compare(dict(row, calls=100), dict(row, calls=100, mean_ms=20)) == ["latency"]


def test_real_nearest(active, monkeypatch):
    a, b = make("first"), make("second")
    vector.save(a.id, [1, 0], "embed", a.text)
    vector.save(b.id, [0, 1], "embed", b.text)
    hits, _ = vector.nearest("query", set, limit=2)
    assert isinstance(hits, ca.Ranked)
    assert hits == [(b.id, 0), (a.id, 1)]


def test_change_during_embed(active, monkeypatch):
    a = make("old")

    def update(*args, **kwargs):
        g.db().execute("UPDATE object SET text=? WHERE id=?", ("new", a.id))
        g.db().commit()
        return [[1, 0]]

    monkeypatch.setattr(vector, "embed_texts", update)
    ca._repair(a.id, "a")
    assert vector.load(a.id) is None


def test_parity_excludes_index_and_repairs_failed_sample(active):
    from scripts.company_parity import measure

    c = ca.settings()
    a, b = make("one"), make("two")
    vector.save(a.id, [0, 1], "embed", a.text)
    vector.save(b.id, [1, 0], "embed", b.text)
    import sqlite3

    if not isinstance(g.db(), sqlite3.Connection):
        pytest.skip("deployment script for SQLite")
    report, bad = measure(g.db(), c, size=2)
    assert report["indexes"]["global"]["failed"] == 1
    assert not report["indexes"]["global"]["passed"]
    c.update(passed=set(), rejected=bad)
    hits = [(a.id, 1), (b.id, 0)]
    assert ca.reorder([1, 0], hits) is hits
    active.clear()
    ca._repair(a.id, "a")
    ca._repair(a.id, "a")
    ca._repair(b.id, "a")
    assert active == [("embed", "one")]
    assert measure(g.db(), c, size=2)[0]["indexes"]["global"]["passed"]


@pytest.mark.parametrize("late", [False, True])
def test_finish_during_embedding(active, monkeypatch, late):
    import threading
    import time
    from vi_mcp import server, log_output

    started, release = threading.Event(), threading.Event()
    a, b = make("first"), make("queued")
    stopped = ca._counts["stopped_at_shutdown"]
    failed = ca._counts["maintenance_failed"]
    writes = []

    def embed(texts, **kw):
        started.set()
        assert ca._stop.wait(5)
        if late:
            assert release.wait(5)
        return [[1, 0]]

    monkeypatch.setattr(vector, "embed_texts", embed)
    monkeypatch.setattr(vector, "save", lambda *a: writes.append("save"))
    monkeypatch.setattr(server, "JOIN_S", 0.1 if late else 2)
    try:
        ca.feedback("a", [a.id, b.id])
        assert started.wait(2)
        server.finish([])
        assert ca._worker.is_alive() == late
        ca.feedback("a", [a.id])
        release.set()
        assert ca.join(time.monotonic() + 2)
        assert not writes and not ca._pending
        assert ca._counts["stopped_at_shutdown"] == stopped + 2
        assert ca._counts["maintenance_failed"] == failed
    finally:
        release.set()
        ca.stop_background()
        ca.join(time.monotonic() + 2)
        ca.start_background()
        log_output.open_for_threads()
