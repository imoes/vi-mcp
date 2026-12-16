"""Z7R-S private files and immutable SQLite projection. No server or migration."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

import numpy as np

from vi_mcp.anonymize import without_secrets
from . import teacher as t

DIM = 1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse(raw):
    def unique(items):
        obj = dict(items)
        require(len(obj) == len(items), "duplicate JSON key")
        return obj

    def invalid(_):
        raise ValueError("invalid JSON number")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(path, expected):
    require(not path.is_symlink() and path.is_file() and sha(path) == expected, "file digest mismatch")


def read(path):
    return parse(path.read_bytes())


def rows(path):
    with path.open("rb") as f:
        for line in f:
            yield parse(line)


def publish(path, writer):
    """Atomic no-clobber publication in an already private directory."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent) as f:
        writer(f)
        f.flush()
        os.fsync(f.fileno())
        os.link(f.name, path)


def put(path, obj):
    publish(path, lambda f: f.write((canonical(obj) + "\n").encode()))


def lines(path, values):
    def write(f):
        for v in values:
            f.write((canonical(v) + "\n").encode())
    publish(path, write)


def array(path, data):
    publish(path, lambda f: np.save(f, data, allow_pickle=False))


def unit(values):
    require(len(values) == DIM, "wrong vector dimension")
    v = np.asarray(values, dtype=np.float64)
    norm = np.linalg.norm(v)
    require(v.shape == (DIM,) and np.isfinite(norm) and norm > 0, "invalid embedding")
    return (v / norm).astype(np.float32)


@contextmanager
def snapshot(root, db_sha):
    path = root / "copy" / "vi.db"
    require(path.resolve() == path and path.is_file(), "not the staged copy")
    require(not any(Path(str(path)+suffix).exists() for suffix in ("-wal", "-journal")), "copy has sidecar")
    check(path, db_sha)
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            yield db
    finally:
        check(path, db_sha)


# Coordinator has excluded study material, evaluations and question sets in the
# clearance list. SQLite returns only title and content from authorized rows.
_SQL = """
SELECT o.id, o.text, json_extract(o.data,'$.content'), v.rowid, v.raw, v.text_sha
  FROM object o JOIN vector v ON v.id=o.id
 WHERE o.id=? AND o.mode='active' AND o.visibility IN ('shared','internal')
   AND o.kind IN ('insight','rule','skill','page') AND v.model='embed' AND v.dim=1024
"""


def project(db, clear):
    require(clear and all(k and k.strip() == k for k in clear), "empty clearance or ID")
    require(len(clear) == len(set(clear)), "duplicate clearance")
    counts = Counter(cleared=len(clear))
    chosen, bodies, passages = [], set(), set()
    for key in sorted(clear, key=lambda k: t.digest("z7rs-v1|" + k)):
        result = db.execute(_SQL, (key,)).fetchmany(2)
        require(len(result) <= 1, "duplicate source or vector")
        if not result:
            counts["outside_scope_or_no_vector"] += 1
            continue
        oid, title, content, rowid, raw, text_sha = result[0]
        if content is None:
            content = ""
        require(isinstance(content, str) and isinstance(title, str), "non-text content")
        require(text_sha == t.digest(title), "missing or stale text fingerprint")
        require(type(raw) is bytes and len(raw) == 4 * DIM, "wrong vector length")
        vector = unit(np.frombuffer(raw, np.float32))
        masked_title, body = without_secrets(title), without_secrets(content)
        counts["masked"] += int(title != masked_title or content != body)
        revision = t.digest(canonical([t.clean(title), t.clean(content)]))
        src = t.Source(oid, revision, masked_title[:300], body[:600])
        if len(src.passage) < 80:
            counts["short"] += 1
            continue
        bh = t.digest(t.clean(body or masked_title).casefold())
        ph = t.digest(src.passage.casefold())
        if bh in bodies or ph in passages:
            counts["duplicate"] += 1
            counts["duplicate_body"] += int(bh in bodies)
            counts["duplicate_passage"] += int(ph in passages)
            counts["duplicate_title_only"] += int(not body)
            continue
        bodies.add(bh)
        passages.add(ph)
        chosen.append((rowid, src, bh, ph, vector))
    counts["unique"] = len(chosen)
    return chosen, dict(counts)


def prepare(root, manifest):
    clear_path = root / "cleared.txt"
    check(clear_path, manifest["clear_sha"])
    clear = clear_path.read_text(encoding="utf-8").splitlines()
    with snapshot(root, manifest["db_sha"]) as db:
        chosen, counts = project(db, clear)
    check(clear_path, manifest["clear_sha"])
    total = sum(t.MAX_SOURCES)
    counts["background"] = max(0, len(chosen)-total)
    put(root / "design.json", counts)
    require(len(chosen) >= total, "insufficient unique sources")
    # Same hash order and first-representative policy as split_sources. Keep
    # only masked excerpts on disk. Full bodies and unmasked titles never leave here.
    a, b, _ = t.MAX_SOURCES
    def sources():
        for i, (row, source, body, passage, _) in enumerate(chosen):
            phase = "train" if i < a else "dev" if i < a+b else "test" if i < total else "background"
            yield dict(source=asdict(source), phase=phase, row=row, body_hash=body, passage_hash=passage)
    lines(root / "sources.jsonl", sources())
    array(root / "pool.npy", np.stack([r[-1] for r in chosen]))
    return counts


def pool(root, phase, assigned_only=False):
    require(phase in t.PHASES, "bad phase")
    entries = [(r["row"], i, t.Source(**r["source"])) for i, r in enumerate(rows(root / "sources.jsonl"))
               if r["phase"] == phase or
               (not assigned_only and phase != "train" and r["phase"] == "background")]
    if assigned_only:
        return [r[2] for r in entries]
    if phase != "train":
        entries.sort(key=lambda r: r[0])
    matrix = np.load(root / "pool.npy", mmap_mode="r", allow_pickle=False)
    return [r[2] for r in entries], matrix[[r[1] for r in entries]]
