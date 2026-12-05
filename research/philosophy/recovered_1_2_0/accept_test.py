"""Acceptance test of trace120 (coordinator's rule, 02.12.2026): it must reproduce ALL judge rows of kit35 stage B
(logic.train.jsonl, sha256 863f6970…) byte for byte from their meta.facts. The Facts block itself is the row's own reading of its
situation (sentence order, unknown lines) and is taken from the row; everything after it is generated. One miss = not used.

The kits were built with clingo_object of vi-mcp v0.66.0 (the src066 snapshot: kollektiv 1.2.0, its solver and its speak), so the test
runs on that tree: CLINGO_OBJECT_ROOT = a directory holding `git archive v0.66.0 clingo_object`. Rows whose system text is another
philosophy's (messung, "measured-only acceptance") are counted apart: their answers carry no trace (reading + spoken verdict).

usage: accept_test.py CLINGO_OBJECT_ROOT LOGIC_TRAIN.jsonl   -> JSON on stdout (exit 1 on any miss)"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, sys.argv[1])
sys.path.insert(1, str(HERE))
from clingo_object import philosophy as ph, philosophy_train as pt  # noqa: E402
from clingo_object import philosophy_kollektiv as pk, philosophy_messung as pm  # noqa: E402
import trace120  # noqa: E402

FACT = re.compile(r"^(\w+)\((.*)\)$")


def tuples(facts_text):
    out = []
    for line in facts_text.splitlines():
        m = FACT.match(line.strip())
        if m:
            out.append(tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]))
    return list(dict.fromkeys(out))


def reading_of(want):
    """the row's own Facts block; an empty one is "Facts:\n" (an empty sentence list), so the answer then starts "Facts:\n\n\n" """
    return "Facts:\n" if want.startswith("Facts:\n\n\n") else want.split("\n\n", 1)[0]


def main():
    assert Path(ph.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve()), ph.__file__
    pkg = pk.PACKAGE
    answer = trace120.build(ph, pt)
    by, misses = {}, []
    for line in open(sys.argv[2], encoding="utf-8"):
        r = json.loads(line)
        m = r.get("meta") or {}
        if m.get("task") != "judge":
            continue
        kind = "kollektiv" if r["messages"][0]["content"].startswith("You are a member of an AI collective") else "messung"
        d = by.setdefault(kind, {"rows": 0, "reproduced": 0})
        d["rows"] += 1
        want = r["messages"][-1]["content"]
        reading = reading_of(want)
        try:
            if kind == "kollektiv":
                got = answer(pkg, m["facts"], reading, tuples(m["facts"]))
            else:   # RECONSTRUCTED composition for the other package: reading + its spoken verdict, no trace
                got = reading + "\n\n" + pt.speak(pm.PACKAGE, pt.verdict(pm.PACKAGE, tuples(m["facts"])))
        except Exception as e:  # noqa: BLE001
            got = f"<error {type(e).__name__}: {str(e)[:200]}>"
        if got == want:
            d["reproduced"] += 1
        elif len(misses) < 5:
            k = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
            misses.append({"row_in_judge_order": d["rows"], "first_diff_at": k, "want": want[max(0, k - 80):k + 120],
                           "got": got[max(0, k - 80):k + 120]})
    out = {"clingo_object": str(Path(ph.__file__).resolve().parent), "package": [pkg.get("name"), pkg.get("version")],
           "by_system_text": by, "judge_rows": sum(d["rows"] for d in by.values()),
           "reproduced": sum(d["reproduced"] for d in by.values()), "first_misses": misses,
           "verdict": "PASS" if all(d["rows"] == d["reproduced"] for d in by.values()) and by else "FAIL"}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    sys.exit(0 if out["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
