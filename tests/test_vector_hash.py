"""0.76.0: a changed text is re-embedded. Before, vector.catch_up only computed MISSING vectors, so every text change (a keyed vi_learn,
credential masking, a re-import, a merge) kept the first vector for good — meaning search matched an object's first version
(production copy 01.12.2026: 2,670 of 109,637 vectors by the change log)."""
import hashlib
import re

import pytest

from vi_mcp import secret_sweep, tools, vector
from vi_mcp import memory as g

DIM = 32
CALLS: list[str] = []


def _embed(texts):
    CALLS.extend(texts)
    out = []
    for t in texts:
        v = [0.0] * DIM
        for w in re.findall(r"[a-z0-9]+", t.lower()):
            v[int(hashlib.sha256(w.encode()).hexdigest()[:8], 16) % DIM] += 1.0
        out.append(v)
    return out


@pytest.fixture(autouse=True)
def _fake(gd, monkeypatch):
    monkeypatch.setattr(vector, "embed_fn", _embed)
    monkeypatch.setattr(vector, "config", {"model": "fake"})
    monkeypatch.setattr(vector, "_cursor", {"after": ""})
    CALLS.clear()
    yield


def _sha(oid):
    with g.lock:
        return g.db().execute("SELECT text_sha FROM vector WHERE id = ?", (oid,)).fetchone()[0]


def test_a_keyed_vi_learn_update_is_re_embedded(gd):
    a = {"text": "the nightly backup of web1 runs at 02:00", "hashtags": ["topic:backup"], "source": "test of 0.76.0", "key": "status:backup"}
    oid = tools.call_tool("vi_learn", a, "a", True).split()[1]
    vector.catch_up(max_s=60)
    assert a["text"] in CALLS and _sha(oid) == vector.text_sha(a["text"])
    CALLS.clear()
    tools.call_tool("vi_learn", {**a, "text": "the nightly backup of web1 moved to 03:30"}, "a", True)
    r = vector.catch_up(max_s=60)
    assert CALLS == ["the nightly backup of web1 moved to 03:30"] and r["erneuert"] == 1
    assert _sha(oid) == vector.text_sha("the nightly backup of web1 moved to 03:30")


def test_credential_masking_is_re_embedded(gd):
    from vi_mcp import doc_triggers
    tag = sorted(doc_triggers.DOC_TAGS)[0]
    o = g.new_object("insight", "service login for db7", [tag], {}, instance="a")
    with g.lock:  # an object stored before the masking (new_object masks already): the raw credential in its text
        g.db().execute("UPDATE object SET text = ? WHERE id = ?", ("service login: user admin password=Hunter2secret9 on db7", o.id))
        g.db().commit()
    vector.catch_up(max_s=60)
    assert any("Hunter2secret9" in c for c in CALLS)
    CALLS.clear()
    assert secret_sweep.check(g.load(o.id)) >= 1
    vector.catch_up(max_s=60)
    assert len(CALLS) == 1 and "Hunter2secret9" not in CALLS[0] and _sha(o.id) == vector.text_sha(g.load(o.id).text)


def test_an_unchanged_text_is_not_re_embedded(gd):
    for i in range(5):
        g.new_object("insight", f"fact number {i} about the gateway", ["topic:x"], {}, instance="a")
    vector.catch_up(max_s=60)
    CALLS.clear()
    r = vector.catch_up(max_s=60)
    assert CALLS == [] and r["erneuert"] == 0 and r["geprueft"]["checked"] == 5


def test_vectors_without_a_hash_are_backfilled_by_the_change_log(gd):
    same = g.new_object("insight", "unchanged fact about the proxy", ["topic:x"], {}, instance="a")
    moved = g.new_object("insight", "old text about the mail relay", ["topic:x"], {}, instance="a")
    for o in (same, moved):
        vector.save(o.id, [1.0] * DIM, "fake")  # as before 0.76.0: no hash
    o = g.load(moved.id)
    o.text = "new text about the mail relay"
    o.change("vi", "repeated (2×), earlier text in the history", "vi_learn with the same key")
    g.save(o)
    CALLS.clear()
    r = vector.catch_up(max_s=60)
    assert CALLS == ["new text about the mail relay"]  # only the one the change log says changed
    assert r["geprueft"]["backfill_hashed"] == 1 and r["geprueft"]["backfill_changed"] == 1
    assert _sha(same.id) == vector.text_sha("unchanged fact about the proxy")


@pytest.mark.parametrize("entry", ["catch_up", "stale"])
def test_a_vector_table_of_0_75_gets_the_hash_column_on_every_path(entry):
    """0.76.0: the guard's arm V called vector.stale() directly on a production copy and failed with "no such column: v.text_sha" —
    the column was added by _table(), which catch_up and save call but stale did not. A vector table in the 0.75.0 schema (no text_sha),
    with a vector made by 0.75.0, must work through catch_up and through stale."""
    o = g.new_object("insight", "the backup of web1 runs at 02:00", ["host:web1.example.org"], {"source": "t"}, instance="a")
    with g.lock:
        g.db().execute("DROP TABLE IF EXISTS vector")
        g.db().execute("CREATE TABLE vector (id TEXT PRIMARY KEY, dim INTEGER NOT NULL, model TEXT NOT NULL, ts TEXT NOT NULL, "
                       "raw BLOB NOT NULL, compared INTEGER NOT NULL DEFAULT 0)")  # the 0.75.0 schema
        g.db().execute("INSERT INTO vector (id, dim, model, ts, raw) VALUES (?, ?, 'fake', ?, ?)",
                       (o.id, DIM, g.now(), vector._pack(_embed([o.text])[0])))
        g.db().commit()
    vector._invalidate()
    CALLS.clear()
    if entry == "catch_up":
        r = vector.catch_up(max_s=60)
        assert r["zustand"] == "fertig" and r["geprueft"]["backfill_hashed"] == 1
    else:
        changed, c = vector.stale()
        assert changed == [] and c["backfill_hashed"] == 1
    assert _sha(o.id) == vector.text_sha(o.text) and CALLS == []  # hashed, not re-embedded: the text did not change
