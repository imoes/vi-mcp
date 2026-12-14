"""kit40 C4, post hoc (descriptive, after the recount): follow / stay / other on the mut items by mutation kind and rendering.

usage: diag_stay_kind.py SEED_PKG EVAL_C4.jsonl NAME=C4_ANSWERS.jsonl [...]   -> JSON on stdout
Uses score_c4.judge unchanged. The kind is meta.mutation.kind (e.g. flip:line). Decides nothing."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_c4 as C  # noqa: E402

S = C.S


def main():
    pkg, items = C.S.K36.load_pkg(sys.argv[1]), list(S.load(sys.argv[2]))
    out, pooled = {}, {}
    for arg in sys.argv[3:]:
        name, path = arg.split("=", 1)
        ans = {r["id"]: r for r in S.load(path)}
        per = {}
        for x in items:
            m = x["meta"]
            if m["arm"] != "mut":
                continue
            j = C.judge(pkg, x, ans.get(x["id"], {}))
            key = f"{m['rendering']}|{m['mutation']['kind']}"
            per.setdefault(key, Counter())[j] += 1
            pooled.setdefault(key, Counter())[j] += 1
        out[name] = {k: dict(sorted(v.items())) for k, v in sorted(per.items())}
    out["pooled"] = {k: dict(sorted(v.items())) for k, v in sorted(pooled.items())}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
