"""0.81.1: the full-text row of an object is found by rowid (memory.object_fts_row). Before, every save ran
`DELETE FROM object_fts WHERE id = ?` over an UNINDEXED column — the whole full-text table, 0.256 s per save on a copy of production
(371,998 rows, 07.12.2026). SQLite only; PostgreSQL's object_fts is an ordinary table."""
import sqlite3

import pytest

from vi_mcp import memory as g


@pytest.fixture()
def sq(gd):
    if not isinstance(g.db(), sqlite3.Connection) or not g.fts:
        pytest.skip("SQLite with FTS5")
    return gd


def _rows(oid):
    with g.lock:
        return (g.db().execute("SELECT rowid, text FROM object_fts WHERE id = ?", (oid,)).fetchall(),
                g.db().execute("SELECT fts_rowid FROM object_fts_row WHERE id = ?", (oid,)).fetchall())


def _obj(text):
    return g.new_object("insight", text, ["topic:x"], {"source": "t"}, instance="a")


def _consistent():
    with g.lock:
        n = g.db().execute("SELECT COUNT(*), COUNT(DISTINCT id) FROM object_fts").fetchone()
        m = g.db().execute("SELECT COUNT(*) FROM object_fts_row r JOIN object_fts f ON f.rowid = r.fts_rowid AND f.id = r.id").fetchone()[0]
    assert n[0] == n[1] == m, (n, m)


def test_a_save_replaces_the_one_row_and_never_deletes_by_id(sq):
    o = _obj("alpha beta")
    other = _obj("gamma delta")
    seen = []
    g.db().set_trace_callback(seen.append)
    try:
        for i in range(3):
            o.text = f"alpha version {i}"
            g.save(o)
    finally:
        g.db().set_trace_callback(None)
    assert not [q for q in seen if "DELETE FROM object_fts WHERE id" in q]  # the slow delete never runs
    rows, mapped = _rows(o.id)
    assert len(rows) == 1 and rows[0][1].startswith("alpha version 2") and mapped == [(rows[0][0],)]
    assert [h.id for _s, h, _w in g.recall("version")] == [o.id] and not g.recall("beta")
    assert len(_rows(other.id)[0]) == 1
    _consistent()


def test_deleting_an_object_removes_its_row_and_map_entry(sq):
    o = _obj("to be removed soon")
    g.delete([o.id])
    assert _rows(o.id) == ([], []) and not g.recall("removed")
    _consistent()


def test_a_map_entry_pointing_at_another_objects_row_never_deletes_that_row(sq):
    a, b = _obj("first object words"), _obj("second object words")
    with g.lock:  # a damaged map: a's entry points at b's row
        g.db().execute("UPDATE object_fts_row SET fts_rowid = (SELECT rowid FROM object_fts WHERE id = ?) WHERE id = ?", (b.id, a.id))
        g.db().commit()
    a.text = "first object renewed"
    g.save(a)
    assert [r[1] for r in _rows(b.id)[0]] and len(_rows(a.id)[0]) == 1 and "renewed" in _rows(a.id)[0][0][1]
    assert len(_rows(b.id)[0]) == 1
    _consistent()


def test_a_release_without_the_map_wrote_rows_and_the_next_start_repairs_it(sq, tmp_path):
    o = _obj("before the downgrade")
    with g.lock:  # what 0.81.0 does on a save: delete by id, insert — the map is left behind
        g.db().execute("DELETE FROM object_fts WHERE id = ?", (o.id,))
        g.db().execute("INSERT INTO object_fts (id, text) VALUES (?, ?)", (o.id, "written by an older release"))
        g.db().execute("INSERT INTO object_fts (id, text) VALUES (?, ?)", (o.id, "a second leftover row"))
        g.db().commit()
    g.open_db(sq)  # the next start
    o = g.load(o.id)
    o.text = "after the upgrade"
    g.save(o)
    rows, mapped = _rows(o.id)
    assert len(rows) == 1 and rows[0][1].startswith("after the upgrade") and mapped == [(rows[0][0],)]
    _consistent()


def test_the_map_is_built_for_a_database_that_never_had_it(sq):
    for i in range(5):
        _obj(f"legacy object {i}")
    with g.lock:
        g.db().execute("DELETE FROM object_fts_row")
        g.db().commit()
    g.open_db(sq)
    _consistent()
    with g.lock:
        assert g.db().execute("SELECT COUNT(*) FROM object_fts_row").fetchone()[0] >= 5


def test_a_reused_rowid_after_a_downgrade_is_caught_at_the_next_start(sq):
    a, b = _obj("object that an older release deletes"), _obj("object that keeps its row")
    with g.lock:  # 0.81.0: a is deleted (its row was the newest), c stored without a map entry — count and highest rowid stay the same
        top = g.db().execute("SELECT MAX(rowid) FROM object_fts").fetchone()[0]
        rid = g.db().execute("SELECT rowid FROM object_fts WHERE id = ?", (a.id,)).fetchone()[0]
        g.db().execute("DELETE FROM object WHERE id = ?", (a.id,))
        g.db().execute("DELETE FROM object_fts WHERE id = ?", (a.id,))
        g.db().execute("INSERT INTO object (id, kind, ts, last_at, text) VALUES ('insight:c', 'insight', '2026', '2026', 'c text')")
        g.db().execute("INSERT INTO object_fts (rowid, id, text) VALUES (?, 'insight:c', 'c text')", (rid,))
        g.db().commit()
    assert g.db().execute("SELECT MAX(rowid) FROM object_fts").fetchone()[0] == top
    g.open_db(sq)
    c = g.load("insight:c")
    c.text = "c text renewed"
    g.save(c)
    assert len(_rows("insight:c")[0]) == 1 and "renewed" in _rows("insight:c")[0][0][1]
    _consistent()


@pytest.mark.parametrize("error", [sqlite3.OperationalError("database is locked"), RuntimeError("anything else")])
def test_a_failing_map_never_switches_the_full_text_off(sq, monkeypatch, error):
    """84's finding: the map check ran inside the FTS5 try, so a lock or a full disk turned the whole search to LIKE and stopped saves
    from updating the full text. Now it only costs the fast delete, and a half-done rebuild is rolled back."""
    o = _obj("text before the failing start")
    real = g._fts_map_check

    def fails(con):
        con.execute("DELETE FROM object_fts_row")  # a rebuild that stops in the middle
        raise error
    monkeypatch.setattr(g, "_fts_map_check", fails)
    g.open_db(sq)
    assert g.fts is True and g._fts_mapped is False
    o = g.load(o.id)
    o.text = "text after the failing start"
    g.save(o)
    with g.lock:
        rows = g.db().execute("SELECT text FROM object_fts WHERE id = ?", (o.id,)).fetchall()
    assert len(rows) == 1 and rows[0][0].startswith("text after") and [h.id for _s, h, _w in g.recall("failing start after")] == [o.id]
    monkeypatch.setattr(g, "_fts_map_check", real)
    g.open_db(sq)  # the next healthy start maps it again
    _consistent()
