"""Deployment-only SQLite check. Does not install a switch or change the store."""

import argparse
import json
from pathlib import Path
import sqlite3

import numpy as np

from vi_mcp import company_adapter as adapter, config, vector

SAMPLE = 50
SEED = 25418


def measure(db, c, size=SAMPLE):
    summary, bad = {}, {}
    for idx in c["indexes"]:
        rows = db.execute(
            """SELECT o.id FROM object o JOIN vector v ON v.id=o.id
            JOIN vi_index i ON i.name=o.idx
            WHERE i.explicit=0 AND o.idx=? AND o.mode='active'
            AND o.visibility IN ('internal','shared') AND o.kind IN ('insight','rule','page')
            AND v.model=? AND v.dim=? AND v.text_sha IS NOT NULL AND length(o.text)>0
            AND lower(coalesce(json_extract(o.data,'$.source'),'')) NOT LIKE '%stackexchange%'
            AND lower(coalesce(json_extract(o.data,'$.source'),'')) NOT LIKE '%stackoverflow%'
            AND NOT EXISTS (SELECT 1 FROM tag WHERE object_id=o.id
                AND tag IN ('knowledge_kind:code','code:funktion','code:modul','code:konstante'))""",
            (idx, c["model"], adapter.DIM),
        ).fetchall()
        ids = sorted((r[0] for r in rows), key=lambda oid: adapter._digest(f"{SEED}/{idx}/{oid}".encode()))
        scores = []
        failures = 0
        for oid in ids[:size]:
            row = db.execute(
                """SELECT o.text,v.raw,v.text_sha FROM object o JOIN vector v ON o.id=v.id
                              WHERE o.id=? AND o.idx=? AND o.mode='active' AND o.visibility IN ('internal','shared')""",
                (oid, idx),
            ).fetchone()
            if not row:
                raise RuntimeError("sample changed")
            text, raw, sha = row
            v = np.asarray(vector.embed_texts([text], timeout=vector.QUERY_TIMEOUT_S)[0], dtype=np.float64)
            if v.shape != (adapter.DIM,) or not np.isfinite(v).all() or not np.linalg.norm(v):
                raise ValueError("invalid response")
            cosine = -1.0
            if len(raw) == 4 * adapter.DIM:
                old = vector._unpack(raw, adapter.DIM).astype(np.float64)
                if np.isfinite(old).all() and np.linalg.norm(old):
                    cosine = float((old / np.linalg.norm(old)) @ (v / np.linalg.norm(v)))
            scores.append(cosine)
            if cosine < 0.999 or sha != vector.text_sha(text):
                failures += 1
                bad[adapter._digest(oid.encode())] = adapter._digest(raw)
        summary[idx] = dict(
            eligible=len(ids),
            sample=len(scores),
            minimum=min(scores, default=None),
            failed=failures,
            passed=len(scores) == size and failures == 0,
        )
    return dict(seed=SEED, indexes=summary), bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("database", "server_config", "pins", "candidate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.candidate.resolve() == adapter.SWITCH.resolve():
        parser.error("use a staging file")
    vector.config = config.normalize(json.loads(args.server_config.read_text()))[0]["embed"]
    adapter.SWITCH = args.pins
    c = adapter.settings(preflight=True)
    if not c:
        parser.error("pins rejected")
    db = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    report, bad = measure(db, c)
    db.close()
    if not adapter.settings(preflight=True):
        parser.error("encoder changed")
    del c["w"], c["b"]
    with args.candidate.open("x") as f:
        json.dump(dict(c, parity=report, rejected=bad), f)
    print(json.dumps(report))
    if not all(s["passed"] for s in report["indexes"].values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
