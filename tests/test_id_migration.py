"""Part C (0.87.0): object ids with a German prefix become English — structural references rewritten, records kept, old ids resolvable,
the network identity unchanged, a backup first, a second run a no-op (names.migrate_ids, the coordinator's split of 26.12.2026)."""
import hashlib
import json
import sqlite3
import zlib

import pytest

from conftest import sqlite_only
from vi_mcp import archive, config, memory as g, names, p2p, server, session, tools

I = "claude-code"


def _raw(db):
    return sqlite3.connect(db)


def _seed_german(db):
    """A memory of 0.86 with German ids written as they are stored: objects, edges, tags, vectors, data, records, network rows."""
    c = _raw(db)
    now = "2026-12-01T10:00:00.000+00:00"
    rows = [
        ("erkenntnis:a1", "insight", "rsync needs --partial; see also regel:r1", {"source": "t"}, '[{"ts": "x", "who": "vi", "what": "linked to erkenntnis:b2", "reason": "r"}]'),
        ("erkenntnis:b2", "insight", "rsync over ssh", {"source": "t"}, "[]"),
        ("regel:r1", "rule", "rule text", {"source": "t"}, "[]"),
        ("frage:q1", "question", "Which branch?", {"from": "codex", "to": I, "state": "open", "answers": [], "delivered_to": [], "source": "s",
                                                    "refs": ["erkenntnis:a1"]}, "[]"),
        ("skill:loesung-abc123", "skill", "solution skill", {"source": "t", "related": "erkenntnis:a1"}, "[]"),
        ("erfahrung:e1", "experience", "rsync done", {"before": {"shown": ["erkenntnis:a1", "erkenntnis:b2"], "withhold_coins": ["erkenntnis:a1"],
                                                                  "withheld": [], "withhold_exempt": ["regel:r1"]},
                                                       "args": {"id": "erkenntnis:a1"}, "note": "about erkenntnis:a1 in prose",
                                                       "weights": {"erkenntnis:a1": 0.5}}, "[]"),
        ("gespraech:20261201001", "conversation", "Conversation 20261201001", {"serial": "20261201001"}, "[]"),
    ]
    for oid, kind, text, data, changes in rows:
        c.execute("INSERT INTO object (id, kind, ts, last_at, text, data, changes, instance, visibility, mode, idx) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (oid, kind, now, now, text, json.dumps(data), changes, I, "shared", "active", "global"))
        c.execute("INSERT INTO tag (object_id, tag) VALUES (?, ?)", (oid, f"kind:{kind}"))
    c.execute("INSERT INTO tag (object_id, tag) VALUES (?, ?)", ("skill:loesung-abc123", "skill:loesung-abc123"))
    c.execute("INSERT INTO edge (a, b, reason, ts) VALUES ('erkenntnis:a1', 'erfahrung:e1', 'recalled', ?)", (now,))
    c.execute("INSERT INTO edge (a, b, reason, ts) VALUES ('frage:q1', 'erkenntnis:b2', 'shared', ?)", (now,))
    c.execute("INSERT INTO edge (a, b, reason, ts) VALUES ('erkenntnis:a1', 'erkenntnis:gone', 'old', ?)", (now,))  # a dangling one
    c.execute("CREATE TABLE IF NOT EXISTS vector (id TEXT PRIMARY KEY, dim INTEGER NOT NULL, model TEXT NOT NULL, v BLOB)")
    c.execute("INSERT INTO vector (id, dim, model, v) VALUES ('erkenntnis:a1', 3, 'm', x'00')")
    c.execute("CREATE TABLE IF NOT EXISTS search_log (ts TEXT NOT NULL, instance TEXT NOT NULL, conversation TEXT, query TEXT NOT NULL, "
              "search_kind TEXT, hits TEXT NOT NULL, opened TEXT)")  # the schema of evaluation.py
    c.execute("INSERT INTO search_log (ts, instance, query, hits, opened) VALUES (?, ?, 'rsync', '[\"erkenntnis:a1\"]', '[\"erkenntnis:a1\"]')", (now, I))
    c.execute("CREATE TABLE IF NOT EXISTS p2p_content (content_sha TEXT PRIMARY KEY, oid TEXT NOT NULL)")
    c.execute("INSERT INTO p2p_content VALUES ('sha1', 'erkenntnis:a1')")
    c.execute("CREATE TABLE IF NOT EXISTS net_revocation (oid TEXT, instance TEXT, net_id TEXT, token TEXT, ts TEXT, reason TEXT)")
    c.execute("INSERT INTO net_revocation VALUES ('erkenntnis:b2', ?, 'n', 't', ?, 'r')", (I, now))
    c.execute("CREATE TABLE IF NOT EXISTS logic_rating (ts TEXT NOT NULL, program_hash TEXT NOT NULL, conclusion TEXT NOT NULL, correct INTEGER, instance TEXT)")
    c.execute("INSERT INTO logic_rating VALUES (?, 'h', 'about(\"erkenntnis:a1\", \"regel:r1\")', 1, ?)", (now, I))
    c.execute("INSERT INTO conversation_raw (serial, raw, length) VALUES ('20261201001', ?, 10)", (zlib.compress(b'{"before": "erkenntnis:a1"}'),))
    c.commit()
    c.close()


def _reopen(db):
    g.close_db()
    g.open_db(db)


@sqlite_only
def test_ids_become_english_records_stay_and_a_second_run_is_a_no_op(gd):
    db = gd
    g.db().commit()
    _seed_german(db)
    _reopen(db)
    c = _raw(db)
    ids = {r[0] for r in c.execute("SELECT id FROM object")}
    assert {"insight:a1", "insight:b2", "rule:r1", "question:q1", "skill:solution-abc123", "experience:e1",
            "conversation:20261201001"} <= ids and not any(names.is_german_id(i) for i in ids)
    assert set(c.execute("SELECT a, b FROM edge")) >= {("insight:a1", "experience:e1"), ("question:q1", "insight:b2"),
                                                       ("insight:a1", "insight:gone")}
    assert ("skill:solution-abc123", "skill:solution-abc123") in set(c.execute("SELECT object_id, tag FROM tag"))
    assert c.execute("SELECT id FROM vector").fetchall() == [("insight:a1",)]
    assert c.execute("SELECT oid FROM p2p_content").fetchall() == [("insight:a1",)]  # a local reference (net_score.py joins on it)
    assert c.execute("SELECT conclusion FROM logic_rating").fetchone()[0] == 'about("insight:a1", "rule:r1")'
    d = json.loads(c.execute("SELECT data FROM object WHERE id = 'experience:e1'").fetchone()[0])
    assert d["before"]["shown"] == ["insight:a1", "insight:b2"] and d["before"]["withhold_coins"] == ["insight:a1"]
    assert d["before"]["withhold_exempt"] == ["rule:r1"]
    assert d["args"] == {"id": "erkenntnis:a1"}  # a recorded tool argument: what was called, kept
    assert d["note"] == "about erkenntnis:a1 in prose"  # prose, kept
    assert json.loads(c.execute("SELECT data FROM object WHERE id = 'question:q1'").fetchone()[0])["refs"] == ["insight:a1"]
    # records of what was said or seen stay as they were
    assert c.execute("SELECT text FROM object WHERE id = 'insight:a1'").fetchone()[0].endswith("regel:r1")
    assert "erkenntnis:b2" in c.execute("SELECT changes FROM object WHERE id = 'insight:a1'").fetchone()[0]
    assert c.execute("SELECT hits FROM search_log").fetchone()[0] == '["erkenntnis:a1"]'
    assert zlib.decompress(c.execute("SELECT raw FROM conversation_raw").fetchone()[0]) == b'{"before": "erkenntnis:a1"}'
    assert c.execute("SELECT oid FROM net_revocation").fetchone()[0] == "erkenntnis:b2"  # the wire id
    # the alias table, the counts, the backup
    alias = dict(c.execute("SELECT old, new FROM id_alias"))
    assert alias["erkenntnis:a1"] == "insight:a1" and alias["skill:loesung-abc123"] == "skill:solution-abc123" and len(alias) == 7
    report = {cls: n for step, cls, n, _ts, _b in names.report(c) if step == names.ID_STEP}
    assert report["aliases"] == 7 and report["edge.a"] == 3 and report["object.data ids"] >= 6
    backup = c.execute("SELECT DISTINCT backup FROM name_migration WHERE step = ?", (names.ID_STEP,)).fetchone()[0]
    assert backup.endswith("pre-0.87.0-ids.db")
    b = _raw(backup)
    assert b.execute("SELECT COUNT(*) FROM object WHERE id LIKE 'erkenntnis:%'").fetchone()[0] == 2  # the state before
    c.close()
    # a second open: nothing pending, nothing written
    before = sorted(_raw(db).execute("SELECT step, class, n, ts FROM name_migration WHERE step = ?", (names.ID_STEP,)))
    _reopen(db)
    assert sorted(_raw(db).execute("SELECT step, class, n, ts FROM name_migration WHERE step = ?", (names.ID_STEP,))) == before
    assert names.migrate_ids(g.db(), db, "memory") == {}


@sqlite_only
def test_old_ids_stay_resolvable_everywhere(gd):
    db = gd
    g.db().commit()
    _seed_german(db)
    _reopen(db)
    assert g.load("erkenntnis:a1").id == "insight:a1"
    assert g.load_keyed("conversation", "20261201001").id == "conversation:20261201001"
    _a, s = server._initialize({"id": 1, "params": {"clientInfo": {"name": "claude-code", "version": "2"}}}, config.Instance(I, "0" * 64))
    with session.on_behalf(s):
        assert "insight:a1" in tools.call_tool("vi_object", {"id": "erkenntnis:a1"}, I, True)
        assert "question:q1" in tools.call_tool("vi_questions", {"id": "frage:q1"}, I, True)
        tools.call_tool("vi_answer", {"id": "frage:q1", "text": "on branch vi-wake, answered by old id", "evidence": "git log -1"}, I, True)
    assert g.load("question:q1").data["state"] == "answered"
    assert tools._canonical_ids({"used": ["erkenntnis:a1", "insight:x"], "grades": {"regel:r1": 2}, "supersedes": ["skill:loesung-1"]}) == {
        "used": ["insight:a1", "insight:x"], "grades": {"rule:r1": 2}, "supersedes": ["skill:solution-1"]}


@sqlite_only
def test_the_network_identity_does_not_change(gd):
    """An exported object keeps its netz_id and deletion token: a peer's logbook entry (netz_id, loesch_hash = sha256(token)) and a
    revocation from before still match."""
    db = gd
    g.db().commit()
    _seed_german(db)
    tok = "instance-token-for-the-test"
    nid_before, del_before = p2p._object_token(tok, "erkenntnis:a1")  # before the migration: the object's id is the German one
    loesch_hash = hashlib.sha256(del_before.encode()).hexdigest()  # what the signed logbook entry carries
    _reopen(db)
    nid_after, del_after = p2p._object_token(tok, "insight:a1")
    assert (nid_after, del_after) == (nid_before, del_before)
    assert hashlib.sha256(del_after.encode()).hexdigest() == loesch_hash
    assert p2p._object_token(tok, "insight:new-after")[0] != nid_before  # an object born English keeps its own id
    assert g.wire_id("insight:b2") == "erkenntnis:b2" and g.wire_id("insight:never") == "insight:never"


@sqlite_only
def test_the_archive_is_migrated_with_its_raw_data(gd):
    db = gd
    o = g.new_object("insight", "archived knowledge about rsync", ["tool:rsync"], {"source": "t", "related": "regel:r1"}, instance=I)
    archive.store_in_archive(o, "test")
    g.db().commit()
    a = sqlite3.connect(g.archive_path)
    raw = zlib.decompress(a.execute("SELECT raw FROM object WHERE id = ?", (o.id,)).fetchone()[0])
    old = "erkenntnis:" + o.id.split(":", 1)[1]
    a.execute("UPDATE object SET id = ? WHERE id = ?", (old, o.id))  # as an archive of 0.86 holds it
    a.commit()
    a.close()
    archive._con = None
    _reopen(db)
    archive.db()  # opening the archive migrates it
    a = sqlite3.connect(g.archive_path)
    assert a.execute("SELECT id FROM object").fetchall() == [(o.id,)]
    data = json.loads(zlib.decompress(a.execute("SELECT raw FROM object").fetchone()[0]))["data"]
    assert data["related"] == "rule:r1" and b"regel:r1" in raw
    assert dict(a.execute("SELECT old, new FROM id_alias")) == {old: o.id}
    assert archive.content(o.id)["text"] == "archived knowledge about rsync"


def test_english_id_is_pure_and_total():
    assert names.english_id("erkenntnis:abc") == "insight:abc" and names.english_id("frage:q") == "question:q"
    assert names.english_id("gespraech:20261201001") == "conversation:20261201001"
    assert names.english_id("skill:loesung-12ab") == "skill:solution-12ab" and names.english_id("skill:docker") == "skill:docker"
    assert names.english_id("insight:abc") == "insight:abc" and names.english_id("Frage: wie?") == "Frage: wie?"
    assert names.ids_in_text('a(erkenntnis:x, "regel:y") Frage: z')[0] == 'a(insight:x, "rule:y") Frage: z'
    v, n = names.ids_in_data({"shown": ["erkenntnis:a"], "args": {"id": "erkenntnis:a"}, "t": "see erkenntnis:a", "erkenntnis:k": 1})
    assert v == {"shown": ["insight:a"], "args": {"id": "erkenntnis:a"}, "t": "see erkenntnis:a", "insight:k": 1} and n == 2


@sqlite_only
def test_a_clash_keeps_both_objects_and_every_reference_and_is_never_pending_again(gd):
    """A German id whose English form already belongs to another object: both stay, the German one keeps its id and every reference
    to it (edges, data) — named (id_clash), not merged — and the next open does nothing."""
    db = gd
    g.db().commit()
    c = _raw(db)
    now = "2026-12-01T10:00:00.000+00:00"
    for oid, text in (("erkenntnis:same", "the German one"), ("insight:same", "the English one"), ("erkenntnis:solo", "alone")):
        c.execute("INSERT INTO object (id, kind, ts, last_at, text, data, instance) VALUES (?, 'insight', ?, ?, ?, ?, ?)",
                  (oid, now, now, text, json.dumps({"see": ["erkenntnis:same", "erkenntnis:solo"]}), I))
    c.execute("INSERT INTO edge (a, b, reason, ts) VALUES ('erkenntnis:same', 'erkenntnis:solo', 'r', ?)", (now,))
    c.commit()
    c.close()
    _reopen(db)
    c = _raw(db)
    assert {r[0] for r in c.execute("SELECT id FROM object")} == {"erkenntnis:same", "insight:same", "insight:solo"}
    assert c.execute("SELECT text FROM object WHERE id = 'erkenntnis:same'").fetchone()[0] == "the German one"
    assert set(c.execute("SELECT a, b FROM edge")) == {("erkenntnis:same", "insight:solo")}
    assert json.loads(c.execute("SELECT data FROM object WHERE id = 'insight:same'").fetchone()[0])["see"] == ["erkenntnis:same", "insight:solo"]
    assert c.execute("SELECT old FROM id_clash").fetchall() == [("erkenntnis:same",)]
    assert g.load("erkenntnis:same").text == "the German one"  # found by its own id, never redirected to the other object
    assert tools._canonical_ids({"id": "erkenntnis:same", "used": ["erkenntnis:solo"]}) == {"id": "erkenntnis:same", "used": ["insight:solo"]}
    c.close()
    assert names.migrate_ids(g.db(), db, "memory") == {}
