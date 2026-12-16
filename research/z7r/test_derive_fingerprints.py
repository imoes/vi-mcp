"""Synthetic tests for the separate Z7R-S provenance recovery."""
import gzip
import hashlib
import json
import sqlite3
from contextlib import closing

import numpy as np
import pytest

from research.z7r import derive_fingerprints as f

TEXT = "Ü  e\u0301\n"
KEYS = ["stale", "hidden", "text", "raw", "both", "Ä", "alpha"]


@pytest.fixture
def sample(tmp_path, monkeypatch):
    root, archive, dest = (tmp_path / k for k in ("original", "assets", "derived"))
    db = root / "copy/vi.db"
    db.parent.mkdir(parents=True)
    dest.mkdir(mode=0o700)
    for name in ("vectors", "texts"):
        (archive / name).mkdir(parents=True)
    matrix = np.arange(len(KEYS) * f.DIM, dtype="<f4").reshape(len(KEYS), f.DIM)
    np.save(archive / f.MATRIX, matrix, allow_pickle=False)
    (archive / f.IDS).write_bytes(("\r\n".join(KEYS) + "\r\n").encode())
    with gzip.open(archive / f.TEXTS, "wt", encoding="utf-8") as file:
        for key in KEYS:
            file.write(json.dumps(dict(id=key, text=TEXT)) + "\n")
    monkeypatch.setattr(f, "SHARD_SIZE", len(KEYS))
    monkeypatch.setattr(f, "PINS", {k: f.sha(archive / k) for k in f.PINS})
    with closing(sqlite3.connect(db)) as con:
        con.executescript("""
        CREATE TABLE object(id TEXT PRIMARY KEY, text, visibility, mode, kind);
        CREATE TABLE vector(id TEXT PRIMARY KEY, raw, text_sha, model, dim);
        CREATE TABLE unrelated(value);
        INSERT INTO unrelated VALUES (42);
        """)
        for i, key in enumerate(KEYS + ["absent"]):
            title = TEXT.strip() if key in ("text", "both") else TEXT
            data = matrix[0 if key in ("raw", "both", "absent") else i].tobytes()
            con.execute("INSERT INTO object VALUES (?, ?, ?, 'active', 'page')",
                        (key, title, "private" if key == "hidden" else "internal"))
            con.execute("INSERT INTO vector VALUES (?, ?, ?, 'embed', 1024)",
                        (key, data, "unchanged" if key == "stale" else None))
        con.commit()
    mf = root / "input-manifest.json"
    f.put(mf, dict(study="Z7R-S", db_sha=f.sha(db),
                   census=dict(excluded_first_reason=dict(text_sha_missing=6))))
    return root, archive, dest / "new.db", f.sha(mf)


def test_exact_archive_matches_only(sample):
    root, archive, output, _ = sample
    before = f.sha(root / "copy/vi.db")
    receipt = f.derive(*sample)
    report = output.parent / "fingerprints.json"
    assert receipt == f.sha(report)
    r = f.read(report)
    assert r["assets"] == f.PINS
    assert r["source_sha"] == before == f.sha(root / "copy/vi.db")
    assert r["output_sha"] == f.sha(output) and f.standalone(output)
    assert r["considered"] == 6 and r["accepted"] == 2
    assert r["excluded_first_reason"] == dict(missing_release_id=1, text_mismatch=2, vector_mismatch=1)
    assert r["excluded_any_reason"] == dict(missing_release_id=1, text_mismatch=2, vector_mismatch=2)
    assert output.stat().st_mode & 0o777 == report.stat().st_mode & 0o777 == 0o400
    with closing(sqlite3.connect(output.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        assert db.execute("SELECT value FROM unrelated").fetchone()[0] == 42
        found = dict(db.execute("SELECT id,text_sha FROM vector WHERE text_sha IS NOT NULL"))
        sha = hashlib.sha256(TEXT.encode()).hexdigest()
        assert found == {"alpha": sha, "Ä": sha, "stale": "unchanged"}
        h = hashlib.sha256()
        for key in ("alpha", "Ä"):
            raw = db.execute("SELECT raw FROM vector WHERE id=?", (key,)).fetchone()[0]
            h.update(f'["{key}","{sha}","{hashlib.sha256(raw).hexdigest()}"]\n'.encode())
        assert r["mapping_sha"] == h.hexdigest()
    with pytest.raises(ValueError, match="occupied"):
        f.derive(*sample)


@pytest.mark.parametrize("name", [f.TEXTS, f.MATRIX, f.IDS, "original", "manifest"])
def test_tampering_stops_before_publication(sample, name):
    root, archive, output, _ = sample
    paths = {"original": root / "copy/vi.db", "manifest": root / "input-manifest.json"}
    with paths.get(name, archive / name).open("ab") as file:
        file.write(b" ")
    with pytest.raises(ValueError, match="digest"):
        f.derive(*sample)
    assert not output.exists() and not (output.parent / "fingerprints.json").exists()


@pytest.mark.parametrize("duplicate", [True, False])
def test_untrusted_order(sample, duplicate):
    _, archive, output, _ = sample
    ids = archive / f.IDS
    keys = list(reversed(KEYS))
    if duplicate:
        keys[0] = keys[1]
    ids.write_text("\n".join(keys), encoding="utf-8")
    f.PINS[f.IDS] = f.sha(ids)
    with pytest.raises(ValueError, match="shard IDs|text order"):
        f.derive(*sample)
    assert not output.exists()


def test_refuses_sidecar_or_same_root(sample):
    root, archive, output, manifest = sample
    with pytest.raises(ValueError, match="separate"):
        f.derive(root, archive, root / "copy/extra.db", manifest)
    output.with_name(output.name + "-wal").touch()
    with pytest.raises(ValueError, match="occupied"):
        f.derive(*sample)
