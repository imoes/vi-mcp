"""Z18 Amendment 1 (PREREG_Z18_AMEND1.md): rerun the oom rows of a frozen inference output at batch size 1, in a fresh process.

The frozen z18_infer.py is imported unchanged; only its batch table is set to 1 for the run. It skips every key already in OUT,
so a prepared file that holds all rows except the oom rows makes it generate exactly the oom keys.

usage:
  z18_rerun.py prepare ORIG PREPARED            copy ORIG without its oom rows; write PREPARED.oom_keys.json (counts only on stdout)
  z18_rerun.py infer MODE BASE ADAPTER OUT ITEMS...   z18_infer.main with BATCH[MODE] = 1 (GPU host, in the container)
  z18_rerun.py finalize ORIG PREPARED FINAL     FINAL = PREPARED rows + the original oom row for every oom key the rerun did not
                                                reach (named 'not_rerun'); checks the key set equals ORIG's; counts on stdout
Only the fields key, end and oom are inspected; the text of a row is never printed.
"""
import json
import sys
from pathlib import Path


def load(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def unique_keys(rows, what):
    keys = [r["key"] for r in rows]
    if len(keys) != len(set(keys)):
        raise SystemExit(f"{what}: duplicate keys ({len(keys) - len(set(keys))})")
    return set(keys)


def prepare(orig, prepared):
    rows = load(orig)
    unique_keys(rows, "ORIG")
    keep = [r for r in rows if not r.get("oom")]
    oom = [r["key"] for r in rows if r.get("oom")]
    write(prepared, keep)
    Path(str(prepared) + ".oom_keys.json").write_text(json.dumps(oom, ensure_ascii=False), encoding="utf-8")
    report = {"orig_rows": len(rows), "kept": len(keep), "oom_removed": len(oom)}
    print(json.dumps(report))
    return report


def finalize(orig, prepared, final):
    orig_rows = load(orig)
    orig_keys = unique_keys(orig_rows, "ORIG")
    oom_rows = {r["key"]: r for r in orig_rows if r.get("oom")}
    rows = load(prepared)
    keys = unique_keys(rows, "PREPARED")
    if not keys <= orig_keys:
        raise SystemExit(f"PREPARED has {len(keys - orig_keys)} keys not in ORIG")
    reran = [r for r in rows if r["key"] in oom_rows]
    missing = orig_keys - keys
    if not missing <= set(oom_rows):
        raise SystemExit(f"{len(missing - set(oom_rows))} non-oom keys missing from PREPARED")
    not_rerun = [dict(oom_rows[k], not_rerun=True) for k in sorted(missing)]
    out = rows + not_rerun
    if {r["key"] for r in out} != orig_keys or len(out) != len(orig_rows):
        raise SystemExit("FINAL key set differs from ORIG")
    write(final, out)
    ends = {}
    for r in reran:
        cls = "oom_again" if r.get("oom") else r["end"]
        ends[cls] = ends.get(cls, 0) + 1
    report = {"rows": len(out), "oom_in_orig": len(oom_rows), "rerun_done": len(reran), "not_rerun": len(not_rerun),
              "rerun_end_classes": dict(sorted(ends.items()))}
    print(json.dumps(report))
    return report


def infer(argv):
    import z18_infer
    z18_infer.BATCH[argv[0]] = 1
    return z18_infer.main(argv)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["prepare"] and len(argv) == 3:
        prepare(argv[1], argv[2])
        return 0
    if argv[:1] == ["finalize"] and len(argv) == 4:
        finalize(argv[1], argv[2], argv[3])
        return 0
    if argv[:1] == ["infer"] and len(argv) >= 6:
        return infer(argv[1:])
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
