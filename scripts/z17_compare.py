"""Z17: do two runs give the same outputs? (docs/Z17_STAGE2.md §8: pass A against B, against C, against the runs of 06.12.2026)

  python -I scripts/z17_compare.py A/results.jsonl B/results.jsonl

Exact strings, only rows of both runs whose input text is the same. Prints counts per output and the ids that differ, no text.
"""
from __future__ import annotations

import json
import sys

FIELDS = {"arm": "arm_text", "judge": "verdict", "reader": "bt_raw"}  # reader: bt_text where a row has no bt_raw


def read(path: str) -> dict:
    return {(r["part"], r["id"], r["lang"]): r for r in (json.loads(x) for x in open(path, encoding="utf-8") if x.strip())}


def value(r: dict, kind: str):
    return r.get("bt_raw", r.get("bt_text")) if kind == "reader" else r.get(FIELDS[kind])


def source(r: dict, kind: str):
    """What the output was made from: the arm text for a reader of S0/S5, else the rendered text; S0/S5 itself has none (its key)."""
    return None if kind == "arm" else r.get("arm_text", r.get("text"))


def compare(a: dict, b: dict) -> dict:
    out = {}
    for k in sorted(a.keys() & b.keys()):
        for kind in FIELDS:
            x, y = value(a[k], kind), value(b[k], kind)
            if x is None and y is None:
                continue
            d = out.setdefault(f"{kind}:{k[0]}:{k[2]}", {"compared": 0, "same": 0, "other_input": 0, "missing": 0, "differ": []})
            if x is None or y is None:
                d["missing"] += 1
            elif source(a[k], kind) != source(b[k], kind):
                d["other_input"] += 1
            else:
                d["compared"] += 1
                d["same"] += x == y
                if x != y:
                    d["differ"].append(k[1])
    n, s = (sum(d[f] for d in out.values()) for f in ("compared", "same"))
    return {"only_a": len(a.keys() - b.keys()), "only_b": len(b.keys() - a.keys()), "compared": n, "same": s, "by": out}


if __name__ == "__main__":
    print(json.dumps(compare(read(sys.argv[1]), read(sys.argv[2])), indent=1))
