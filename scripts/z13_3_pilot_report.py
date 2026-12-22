"""Z13-3 development pilot report (PREREG_Z13_3 draft §4a): rounds per type, invalid rows, format errors, how rows ended, right
per type, and the round cap by the rule fixed before the pilot. Counts only; standard library.

  python3 z13_3_pilot_report.py SQL_ROWS PAGE_ROWS > pilot_report.json

Cap rule: R = the nearest-rank 95th percentile of "rounds used" (tool calls + format errors) over both arms' rows that ended with
an answer, plus 2, at most 20.
"""
import json
import math
import sys
from collections import Counter, defaultdict

CAP_MAX, MARGIN, Q = 20, 2, 0.95


def jl(p):
    return [json.loads(x) for x in open(p)]


def nearest_rank(xs, q):
    xs = sorted(xs)
    return xs[max(0, math.ceil(q * len(xs)) - 1)] if xs else None


def arm_report(rows):
    by_type = defaultdict(list)
    for r in rows:
        by_type[r["type"]].append(r)
    used = lambda r: r.get("tool_calls", 0) + r.get("format_errors", 0)  # noqa: E731
    out = {"rows": len(rows), "invalid": sum(1 for r in rows if not r.get("valid")),
           "ended": dict(sorted(Counter(r.get("ended") or "error" for r in rows).items())),
           "format_errors": sum(r.get("format_errors", 0) for r in rows),
           "rows_with_format_errors": sum(1 for r in rows if r.get("format_errors")),
           "tool_errors": sum(1 for r in rows for x in r.get("rounds") or [] if x.get("tool_error")),
           "model_calls": sum(r.get("model_calls", 0) for r in rows),
           "finish_length": sum(1 for r in rows for x in r.get("rounds") or [] if x.get("finish") == "length"),
           "max_prompt_tokens": max((x.get("prompt_tokens") or 0 for r in rows for x in r.get("rounds") or []), default=0),
           "seconds": round(sum(r.get("seconds", 0) for r in rows), 1),
           "score": dict(sorted(Counter(r.get("score") or "invalid" for r in rows).items())),
           "per_type": {}}
    for t, rr in sorted(by_type.items()):
        u = sorted(used(r) for r in rr if r.get("valid"))
        out["per_type"][t] = {"n": len(rr), "right": sum(1 for r in rr if r.get("score") == "right"),
                              "invalid": sum(1 for r in rr if not r.get("valid")),
                              "rounds_used": dict(sorted(Counter(u).items())),
                              "rounds_median": u[len(u) // 2] if u else None, "rounds_max": u[-1] if u else None}
    return out


def main(sql_path, page_path):
    arms = {"A_sql": jl(sql_path), "A_page": jl(page_path)}
    rep = {a: arm_report(rr) for a, rr in arms.items()}
    answered = [r.get("tool_calls", 0) + r.get("format_errors", 0) for rr in arms.values() for r in rr
                if r.get("valid") and r.get("ended") == "answer"]
    p95 = nearest_rank(answered, Q)
    rep["cap_rule"] = {"answered_rows": len(answered), "p95_rounds_used": p95,
                       "R": None if p95 is None else min(CAP_MAX, p95 + MARGIN), "rule": "nearest-rank p95 + 2, at most 20"}
    print(json.dumps(rep, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:3])
