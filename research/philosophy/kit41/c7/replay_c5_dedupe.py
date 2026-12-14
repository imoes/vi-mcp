"""G3 code check (not a result): dedupe_c7.dedup over the stored C5 split answers of the changed F1/F3 items.

usage: replay_c5_dedupe.py EVAL_KIT40.jsonl EVAL_C5.jsonl ANSWERS_DIR NAME [NAME ...]   -> JSON on stdout
Stated before the run (from diag_dup, f790c17e): dedup-exact run35 31, run35s43 20, s44 24, s45 31, s46 31 = 137; non-exact 18.
Another count means the code is wrong or the stated tally does not hold; either is reported, nothing is adjusted."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dedupe_c7 as D  # noqa: E402

STATED = {"run35": 31, "run35s43": 20, "s44": 24, "s45": 31, "s46": 31}


def main():
    base = {x["id"]: x for x in D.S.load(sys.argv[1])}
    c5 = [x for x in D.S.load(sys.argv[2]) if base[x["meta"]["orig_id"]]["meta"]["family"] in ("F1", "F3")]
    out = {}
    for name in sys.argv[4:]:
        ans = {r["id"]: r for r in D.S.load(f"{sys.argv[3]}/answers_c5_reader_{name}.jsonl")}
        t = Counter()
        for x in c5:
            item = dict(x, meta=dict(x["meta"], facts=base[x["meta"]["orig_id"]]["meta"]["facts"]))
            strict, dd, dup = D.dedup(item, ans[x["id"]].get("tuned", ""))
            t["items"] += 1
            t["strict_exact"] += strict
            t["dedup_exact"] += dd
            t["dup_atoms"] += dup
        out[name] = dict(t, stated_dedup_exact=STATED.get(name), matches=t["dedup_exact"] == STATED.get(name))
    out["total_dedup_exact"] = sum(v["dedup_exact"] for v in out.values())
    out["total_items"] = sum(v["items"] for k, v in out.items() if isinstance(v, dict))
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
