"""Z18 stage 1, EXPLORATORY and POST HOC (outside every verdict): where in each inference file do the OOM rows sit? Counts only, no
raw text. Question: are the `oom` rows an OOM cascade (once the first OOM occurs, every later row fails too) or spread out?

usage: z18v_oomorder.py OUT.json FILE.jsonl [FILE.jsonl ...]
  FILE  an inference output of z18inv_infer / z18v_infer: rows {key, raw, end, new_tokens, oom}, in the order they were written
        (the infer code sorts its work list by prompt length and writes batch by batch).

Per file:
  rows, oom, runaway_not_oom          counts
  first_oom_index                     0-based row index of the first oom row (None if none)
  non_oom_after_first_oom             rows after the first oom row that are not oom (0 = a pure cascade)
  oom_runs                            number of maximal blocks of consecutive oom rows
  new_tokens_before_first_oom         new_tokens of the row just before the first oom row
  max_new_tokens_non_oom              the largest new_tokens of any non-oom row
"""
import json
import sys
from pathlib import Path


def order_stats(rows):
    oom = [bool(r.get("oom")) for r in rows]
    first = next((i for i, x in enumerate(oom) if x), None)
    runs = sum(1 for i, x in enumerate(oom) if x and (i == 0 or not oom[i - 1]))
    non_oom_tokens = [r.get("new_tokens", 0) for r, x in zip(rows, oom) if not x]
    return {"rows": len(rows), "oom": sum(oom),
            "runaway_not_oom": sum(1 for r, x in zip(rows, oom) if r.get("end") == "runaway" and not x),
            "first_oom_index": first,
            "non_oom_after_first_oom": None if first is None else sum(1 for x in oom[first + 1:] if not x),
            "oom_runs": runs,
            "new_tokens_before_first_oom": rows[first - 1].get("new_tokens") if first else None,
            "max_new_tokens_non_oom": max(non_oom_tokens) if non_oom_tokens else None}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        raise SystemExit(__doc__)
    res = {"label": "EXPLORATORY, POST HOC: outside every verdict", "files": {}}
    for f in argv[1:]:
        p = Path(f)
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        res["files"][f"{p.parent.name}/{p.name}"] = order_stats(rows)
    Path(argv[0]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for name, s in res["files"].items():
        print(name, json.dumps(s, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
