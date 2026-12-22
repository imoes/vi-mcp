"""Z17 Amendment 3: which reader prompt and which judge threshold, chosen on d001-d050 by rule, before the gate.

  python -I scripts/z17_select.py reader v2=DIR/results.jsonl v3=... v3e=...     most closed-exact G and T texts over both languages
  python -I scripts/z17_select.py judge RESULTS.jsonl                            per language: the threshold with most planted errors found
                                                                                 among those that flag at most one G text
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z17_gate as Q  # noqa: E402

TUNING = {f"d{i:03d}" for i in range(1, 51)}
ORDER = ("v2", "v3", "v3e")  # a tie goes to the earlier, simpler one
MAX_G_FLAGS = 1


def read(path: str) -> list[dict]:
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    foreign = {r["id"] for r in rows} - TUNING
    if foreign:
        raise SystemExit(f"{len(foreign)} items outside d001-d050: a gate item must not be used to choose")
    return rows


def reader(runs: dict) -> dict:
    """version -> rows."""
    out, sizes = {}, set()
    for v in ORDER:
        if v in runs:
            rs = [r for r in runs[v] if r["part"] in ("g", "t")]
            sizes.add(frozenset((r["part"], r["id"], r["lang"]) for r in rs))
            out[v] = {f"{p}_{l}": sum(Q.closed_exact(r) for r in rs if (r["part"], r["lang"]) == (p, l)) for p in "gt" for l in Q.LANGS}
            out[v]["sum"] = sum(out[v].values())
    if len(sizes) != 1 or not all(sizes):
        raise SystemExit("the versions were not run on the same texts")
    return {"counts": out, "chosen": max(out, key=lambda v: (out[v]["sum"], -ORDER.index(v)))}


def judge(rows: list[dict]) -> dict:
    out = {}
    for lang in Q.LANGS:
        top = {p: [max(r["scores"]) for r in rows if (r["part"], r["lang"]) == (p, lang) and r.get("scores")] for p in ("jg", "jn")}
        if not top["jg"] or not top["jn"]:
            raise SystemExit(f"no scores for {lang}")
        xs = sorted({x for v in top.values() for x in v})
        best, curve = None, {}
        for tau in [xs[0] - 1] + [(a + b) / 2 for a, b in zip(xs, xs[1:])] + [xs[-1] + 1]:
            g, n = (sum(x > tau for x in top[p]) for p in ("jg", "jn"))
            if g not in curve or (n, tau) > (curve[g]["n_found"], curve[g]["tau"]):
                curve[g] = {"g_flagged": g, "tau": round(tau, 5), "n_found": n}
            if g <= MAX_G_FLAGS and (best is None or (n, tau) > (best["n_found"], best["tau"])):
                best = {"tau": round(tau, 5), "n_found": n, "n": len(top["jn"]), "g_flagged": g, "g": len(top["jg"])}
        # the neighbours, reported and never chosen: the best threshold for each number of flagged G texts up to 5
        out[lang] = {**best, "neighbours": [curve[g] for g in sorted(curve) if g <= 5]}
    return out


if __name__ == "__main__":
    if sys.argv[1] == "reader":
        print(json.dumps(reader({k: read(p) for k, p in (x.split("=", 1) for x in sys.argv[2:])}), indent=1))
    else:
        print(json.dumps(judge(read(sys.argv[2])), indent=1))
