"""Overlap of two or more task files (blind_tasks.py format: TASKS[name] = {"domain", "inputs", "answers", "constants",
"REFERENCE"}), printed as counts only — no task content. For PLAN_Z2_L3_GATE.md §2a: the development tasks used before the freeze
must not overlap the gate sets.

Compared per pair of files:
  names       identical task names
  reference   identical REFERENCE programs after whitespace normalisation
  reference_r identical REFERENCE programs after renaming predicates and constants to their order of first occurrence (catches a
              renamed copy of the same program)
  definition  identical whole task definitions (the TASKS entry, JSON-serialised with sorted keys)

usage: w2n_set_overlap.py LABEL=PATH LABEL=PATH [...]"""
import hashlib
import importlib.util
import itertools
import json
import re
import sys


def load(path, label):
    spec = importlib.util.spec_from_file_location(f"tasks_{label}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TASKS


def norm(ref):
    return " ".join(str(ref).split())


def norm_renamed(ref):
    """identifiers in order of first occurrence -> id0, id1, …; variables (upper case first) are kept as written"""
    seen = {}
    def sub(m):
        w = m.group(0)
        if w[0].isupper() or w in ("not",):
            return w
        seen.setdefault(w, f"id{len(seen)}")
        return seen[w]
    return re.sub(r"[A-Za-z_][A-Za-z0-9_]*", sub, norm(ref))


def h(x):
    return hashlib.sha256(x.encode()).hexdigest()


def main():
    sets = {}
    for arg in sys.argv[1:]:
        label, path = arg.split("=", 1)
        T = load(path, label)
        sets[label] = {
            "n": len(T),
            "names": set(T),
            "reference": {h(norm(t.get("REFERENCE", ""))) for t in T.values()},
            "reference_r": {h(norm_renamed(t.get("REFERENCE", ""))) for t in T.values()},
            "definition": {h(json.dumps(t, sort_keys=True, default=str)) for t in T.values()},
        }
    out = {"sizes": {k: v["n"] for k, v in sets.items()}, "pairs": {}}
    for a, b in itertools.combinations(sets, 2):
        out["pairs"][f"{a}~{b}"] = {k: len(sets[a][k] & sets[b][k]) for k in ("names", "reference", "reference_r", "definition")}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
