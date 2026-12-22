"""Z17: classify the failures of a gate run into named classes (G, C1, M2 by row; N by error type and miss reason).

  python -I scripts/z17_failures.py RESULTS.jsonl [--examples 2]

Mechanical rules, applied in this order to a failed reader row (first match wins):
  plain_negation_as_not   an atom with classical negation (-p) is missing and the reader wrote because_not for it instead
  self_loop               an extra edge has its own claim as its reason (because(X,X) or because_not(X,X))
  direction_swap          a missing edge because(H,R) appears reversed as an extra because(R,H): claim and reason swapped
  entity_slip             a missing atom and an extra atom differ only in one entity name (the reader wrote another entity)
  class_line              only holds(<class>(x)) facts are missing or extra
  dropped_reason          only because(...) facts are missing, nothing extra
  other                   everything else
A judge row of part jn counts as a miss when its verdict is "grammatical" under the chosen threshold; a miss is
  below_threshold         when the judge's own text said no on some sentence (the score stayed below tau),
  judged_yes              when it said yes on every sentence.
Reads only the given results; writes nothing.
"""
from __future__ import annotations

import argparse
import collections
import json
import re

NEG = re.compile(r"[(,]-")
_A = r"-?[a-z_]+\([a-z]+(?:,[a-z]+)?\)"
EDGE = re.compile(rf"^(because|because_not)\(({_A}),({_A})\)\.$")
SELF = re.compile(rf"^because(?:_not)?\(({_A}),\1\)\.$")
ATOM_ARGS = re.compile(r"^(\w+)\((.*)\)\.$")


def split_args(fact: str) -> list[str]:
    return re.findall(r"-?[a-z_]+|[(),]", fact)


def entity_slip(missing: list[str], extra: list[str]) -> bool:
    """Every missing fact has an extra fact of the same token shape that differs in exactly one entity token."""
    if not missing or not extra:
        return False
    ex = [split_args(e) for e in extra]
    for m in missing:
        tm = split_args(m)
        if not any(len(t) == len(tm) and sum(a != b for a, b in zip(t, tm)) == 1 for t in ex):
            return False
    return True


def classify(r: dict) -> str:
    miss, extra = r.get("missing") or [], r.get("extra") or []
    if any(NEG.search(m) for m in miss) and any(e.startswith("because_not(") for e in extra):
        return "plain_negation_as_not"
    if any(SELF.match(e) for e in extra):
        return "self_loop"
    edges = lambda fs: {(m.group(2), m.group(3)) for m in map(EDGE.match, fs) if m}
    if edges(miss) & {(b, a) for a, b in edges(extra)}:
        return "direction_swap"
    if entity_slip(miss, extra):
        return "entity_slip"
    cls = lambda f: f.startswith("holds(") and f.count("(") == 2 and "," not in f  # holds(p(x)): unary
    if (miss or extra) and all(cls(f) for f in miss + extra) and (r.get("bad_lines") or []) == []:
        return "class_line"
    if miss and not extra and all(m.startswith("because(") for m in miss):
        return "dropped_reason"
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--examples", type=int, default=2)
    a = ap.parse_args()
    rows = [json.loads(x) for x in open(a.results, encoding="utf-8") if x.strip()]
    out = {}
    for part in ("g", "c1", "m2"):
        for lang in ("de", "en"):
            rs = [r for r in rows if r["part"] == part and r["lang"] == lang]
            ok = (lambda r: r.get("recovered")) if part == "m2" else (lambda r: r.get("exact"))
            fails = [r for r in rs if not ok(r)]
            by = collections.defaultdict(list)
            for r in fails:
                by[classify(r)].append(r)
            out[f"{part}_{lang}"] = {"rows": len(rs), "failed": len(fails),
                                     "classes": {k: {"n": len(v), "examples": [{"id": r["id"], "missing": r["missing"], "extra": r["extra"],
                                                                                 "bt_raw": r.get("bt_raw")} for r in v[:a.examples]]}
                                                 for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))}}
    for lang in ("de", "en"):
        jn = [r for r in rows if r["part"] == "jn" and r["lang"] == lang]
        types = collections.Counter(r["error_type"] for r in jn)
        found = collections.Counter(r["error_type"] for r in jn if not r["grammatical"])
        misses = [r for r in jn if r["grammatical"]]
        reason = lambda r: "below_threshold" if any(str(v).lower().startswith(("nein", "no")) for v in r["verdict"]) else "judged_yes"
        by = collections.defaultdict(list)
        for r in misses:
            by[(r["error_type"], reason(r))].append(r)
        jg = [r for r in rows if r["part"] == "jg" and r["lang"] == lang]
        out[f"n_{lang}"] = {"rows": len(jn), "found": sum(found.values()), "by_type": {k: [found[k], types[k]] for k in sorted(types)},
                            "g_flagged": sum(1 for r in jg if not r["grammatical"]), "g_rows": len(jg),
                            "misses": {f"{k[0]}/{k[1]}": {"n": len(v), "examples": [{"id": r["id"], "text": r["text"], "verdict": r["verdict"],
                                                                                         "scores": r["scores"]} for r in v[:a.examples]]}
                                       for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))}}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
