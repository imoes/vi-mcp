"""kit42 build check B2 (PREREG_kit42_reader): do kollektiv 1.2.0 and 1.3.0 give different verdicts on the same gold facts?

usage: b2_principles.py PKG_1_2_0.py PKG_1_3_0.py NAME=ITEMS.jsonl [...]   -> JSON on stdout (no timings)
Each package file defines PACKAGE (philosophy-v2). For every item, the gold facts (meta.facts, one atom per line) are evaluated
under both packages with clingo_object.philosophy.evaluate, the same code path as arm 2's verdict. Reported per item set:
  items, and the number of items whose evaluation differs in: value answers, acceptance answers, duties, anything;
  solver errors per package (an error is counted, never hidden); the ids of the differing items.
Only gold facts are read; no model answer is read."""
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from clingo_object import philosophy as ph  # noqa: E402


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem + "_b2", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.PACKAGE


def ev(pkg, facts):
    try:
        e = ph.evaluate(pkg, facts)
    except Exception as x:  # noqa: BLE001 - counted
        return None, type(x).__name__
    return {"value": e["answers"].get("value", []), "acceptance": e["answers"].get("acceptance", []),
            "duties": e["duties"], "state": e["state"]}, None


def main():
    p12, p13 = load(sys.argv[1]), load(sys.argv[2])
    out = {"packages": {"a": {"name": p12["name"], "version": p12["version"], "hash": ph.package_hash(p12)},
                        "b": {"name": p13["name"], "version": p13["version"], "hash": ph.package_hash(p13)}}, "sets": {}}
    for arg in sys.argv[3:]:
        name, path = arg.split("=", 1)
        items = [json.loads(l) for l in open(path, encoding="utf-8")]
        c, diff_ids, errs = Counter(), {"value": [], "acceptance": [], "duties": [], "any": []}, Counter()
        for x in items:
            facts = x["meta"]["facts"]
            a, ea = ev(p12, facts)
            b, eb = ev(p13, facts)
            if ea:
                errs[f"a:{ea}"] += 1
            if eb:
                errs[f"b:{eb}"] += 1
            if a is None or b is None:
                continue
            any_diff = False
            for k in ("value", "acceptance", "duties"):
                if a[k] != b[k]:
                    c[k] += 1
                    diff_ids[k].append(x["id"])
                    any_diff = True
            if any_diff:
                c["any"] += 1
                diff_ids["any"].append(x["id"])
            c[f"state:{a['state']}|{b['state']}"] += 1
        out["sets"][name] = {"items": len(items), "differ": {k: c[k] for k in ("value", "acceptance", "duties", "any")},
                             "states": {k[6:]: v for k, v in sorted(c.items()) if k.startswith("state:")},
                             "solver_errors": dict(sorted(errs.items())), "differing_ids": diff_ids}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
