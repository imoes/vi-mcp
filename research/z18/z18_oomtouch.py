"""Z18 / Z18V, EXPLORATORY and POST HOC (outside every verdict): which testable items does an OOM row touch, per benchmark?
Counts only, no raw text. A cross-check against the coordinator's own count (z18_oomitems.py) and against the frozen scorers'
`runaway` failure class.

usage: z18_oomtouch.py B_BUILD OUT.json FILE.jsonl [FILE.jsonl ...]
  B_BUILD  Z18 B's build (items_inv_{proverh,folio}.jsonl: id, sentences, testable)
  FILE     reader outputs with keys '<id>#<i>' (inv_*, invshuf_*), or V outputs with keys '<id>' (vocab_V_*)

Per file and benchmark, over testable items only:
  items                 testable items
  items_with_line       items with at least one row in the file
  touched_by_oom        items with at least one row with oom == true
  touched_by_runaway    items with at least one row with end == runaway (what the frozen scorers count as `runaway`)
  runaway_without_oom   items with an end == runaway row that is not oom (a genuine runaway)
"""
import json
import sys
from pathlib import Path

BENCHES = ("proverh", "folio")


def load(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def item_of(key):
    return str(key).split("#", 1)[0]


def touch(items, rows):
    by_item = {}  # keys may be int (V outputs keyed by a numeric item id): compare as str
    for r in rows:
        by_item.setdefault(item_of(r["key"]), []).append(r)
    out = {"items": 0, "items_with_line": 0, "touched_by_oom": 0, "touched_by_runaway": 0, "runaway_without_oom": 0}
    for it in items:
        if not it["testable"]:
            continue
        out["items"] += 1
        rs = by_item.get(str(it["id"]), [])
        out["items_with_line"] += bool(rs)
        out["touched_by_oom"] += any(r.get("oom") for r in rs)
        out["touched_by_runaway"] += any(r.get("end") == "runaway" for r in rs)
        out["runaway_without_oom"] += any(r.get("end") == "runaway" and not r.get("oom") for r in rs)
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 3:
        raise SystemExit(__doc__)
    items = {b: load(Path(argv[0]) / f"items_inv_{b}.jsonl") for b in BENCHES}
    res = {"label": "EXPLORATORY, POST HOC: outside every verdict", "files": {}}
    for f in argv[2:]:
        p = Path(f)
        rows = load(p)
        res["files"][f"{p.parent.parent.name}/{p.name}"] = {b: touch(items[b], rows) for b in BENCHES}
    Path(argv[1]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for name, s in res["files"].items():
        print(name, json.dumps({b: [s[b]["touched_by_oom"], s[b]["touched_by_runaway"], s[b]["runaway_without_oom"]] for b in s}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
