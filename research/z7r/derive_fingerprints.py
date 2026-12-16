"""Z7R-S amendment 2. Recover only archive-proven fingerprints in a fresh backup."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

from .offline import DIM, check, parse, put, read, require, sha, snapshot

TEXTS = "texts/texts_all.jsonl.gz"
IDS = "vectors/ids_000.txt"
MATRIX = "vectors/vectors_000.npy"
PINS = {
    TEXTS: "e09fc01b74aa7b2d0c81e6d16b67d32181011402d47fe6209e7ce0d50cb65a8c",
    IDS: "8d69ef8f557fdb8934cfdf132506d96db555af04d843e9006e119dac3b0d49a4",
    MATRIX: "e067f5e83072bade37d8625e21963ea24d3ffd3acadda1ed102110940d912cef",
}
SHARD_SIZE = 100_000
REASONS = ("missing_release_id", "text_mismatch", "vector_mismatch")
SCOPE = """
SELECT o.id, o.text, v.raw
  FROM object o JOIN vector v ON v.id=o.id
 WHERE v.text_sha IS NULL AND v.model='embed' AND v.dim=1024
   AND o.mode='active' AND o.visibility IN ('shared','internal')
   AND o.kind IN ('insight','rule','skill','page')
 ORDER BY o.id COLLATE BINARY
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_archive(archive):
    for name, expected in PINS.items():
        check(archive / name, expected)


def evidence(archive):
    check_archive(archive)
    keys = (archive / IDS).read_text(encoding="utf-8").splitlines()
    require(len(keys) == len(set(keys)) == SHARD_SIZE and
            all(k and k.strip() == k for k in keys), "invalid shard IDs")
    matrix = np.load(archive / MATRIX, mmap_mode="r", allow_pickle=False)
    require(matrix.shape == (SHARD_SIZE, DIM) and matrix.dtype == np.dtype("<f4")
            and matrix.flags.c_contiguous, "invalid shard format")
    proof = {}
    with gzip.open(archive / TEXTS, "rb") as stream:
        for i, key in enumerate(keys):
            row = parse(stream.readline().decode("utf-8"))
            require(row["id"] == key and isinstance(row["text"], str) and row["text"],
                    "incorrect text order or missing input")
            proof[key] = digest(row["text"].encode("utf-8")), digest(matrix[i].tobytes())
    return proof


def matches(db, proof):
    accepted = []
    first = Counter(dict.fromkeys(REASONS, 0))
    every = first.copy()
    mapping = hashlib.sha256()
    previous = None
    for key, text, raw in db.execute(SCOPE):
        require(isinstance(key, str) and key and key != previous, "missing or duplicate source key")
        previous = key
        if key not in proof:
            failed = ["missing_release_id"]
        else:
            text_sha, raw_sha = proof[key]
            failed = []
            if not isinstance(text, str) or digest(text.encode("utf-8")) != text_sha:
                failed.append("text_mismatch")
            if type(raw) is not bytes or len(raw) != DIM * 4 or digest(raw) != raw_sha:
                failed.append("vector_mismatch")
        if failed:
            first[failed[0]] += 1
            every.update(failed)
            continue
        accepted.append((text_sha, key))
        line = json.dumps([key, text_sha, raw_sha], ensure_ascii=False, separators=(",", ":"))
        mapping.update((line + "\n").encode("utf-8"))
    return accepted, dict(considered=len(accepted) + sum(first.values()), accepted=len(accepted),
                          excluded_first_reason=first, excluded_any_reason=every,
                          mapping_sha=mapping.hexdigest())


def standalone(path):
    return not any(os.path.lexists(str(path) + suffix) for suffix in ("-wal", "-shm", "-journal"))


def write_backup(source, path, accepted):
    path.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(path)) as dest:
        dest.execute("PRAGMA trusted_schema=OFF")
        source.backup(dest)
        require(dest.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete",
                "cannot enforce delete journal")
        require(not dest.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' "
                                 "AND lower(tbl_name)='vector'").fetchone(), "unexpected vector trigger")
        with dest:
            changed = dest.executemany("UPDATE vector SET text_sha=? WHERE id=? AND text_sha IS NULL",
                                       accepted)
            require(changed.rowcount == len(accepted) == dest.total_changes, "unexpected update count")
    require(standalone(path), "unexpected backup sidecar")
    path.chmod(0o400)


def derive(root, archive, output, manifest_sha):
    report = output.parent / "fingerprints.json"
    require(output.is_absolute() and output.resolve() == output and output.parent.is_dir()
            and output.parent.stat().st_mode & 0o077 == 0 and not output.is_relative_to(root.resolve())
            and not output.is_relative_to(archive.resolve()), "need separate private destination")
    require(output != report and not os.path.lexists(output) and not os.path.lexists(report)
            and standalone(output), "occupied destination")
    mf = root / "input-manifest.json"
    check(mf, manifest_sha)
    m = read(mf)
    require(m["study"] == "Z7R-S", "unexpected study")
    proof = evidence(archive)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "copy.db"
        with snapshot(root, m["db_sha"]) as source:
            accepted, counts = matches(source, proof)
            require(counts["considered"] == m["census"]["excluded_first_reason"]["text_sha_missing"],
                    "census discrepancy")
            write_backup(source, staged, accepted)
        check_archive(archive)
        check(mf, manifest_sha)
        result = dict(**counts, manifest_sha=manifest_sha, source_sha=m["db_sha"], assets=PINS,
                      output_sha=sha(staged), script_sha=sha(Path(__file__)))
        require(standalone(output), "unexpected destination sidecar")
        os.link(staged, output)
        put(report, result)
        report.chmod(0o400)
    return sha(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_root", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("new_db", type=Path)
    parser.add_argument("--manifest-sha", required=True)
    args = parser.parse_args()
    print("fingerprints.json", derive(args.original_root, args.archive, args.new_db, args.manifest_sha))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Exception as exc:
        sys.exit("fingerprint derivation stopped: " + type(exc).__name__)
