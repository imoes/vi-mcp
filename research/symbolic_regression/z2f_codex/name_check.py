"""Name check of brief §8.1, by code, so no one reads the new tasks.

usage: name_check.py NEW_BLIND_TASKS_PY OLD_BLIND_TASKS_PY [OLD ...]

Collects, per set, the task names, input names, answer names and helper names (heads in REFERENCE that are not answers).
Prints only the names of the NEW set that also occur in an OLD set (already known names), their count, and the counts per kind.
Never prints a REFERENCE, a domain text or a name that does not collide.
"""
import importlib.util
import json
import re
import sys

HEAD = re.compile(r"^\s*([a-z][A-Za-z0-9_]*)\s*\(")


def names(path):
    spec = importlib.util.spec_from_file_location("bt_names", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    out = {"task": set(), "input": set(), "answer": set(), "helper": set()}
    for tname, t in m.TASKS.items():
        out["task"].add(tname)
        out["input"].update(t["inputs"])
        out["answer"].update(t["answers"])
        for line in t["REFERENCE"].splitlines():
            h = HEAD.match(line)
            if h and h.group(1) not in t["answers"]:
                out["helper"].add(h.group(1))
    return out


def main(new, *olds):
    n = names(new)
    old_all = set()
    for o in olds:
        for v in names(o).values():
            old_all |= v
    coll = {k: sorted(v & old_all) for k, v in n.items()}
    print(json.dumps({"collisions": coll, "n_collisions": sum(len(v) for v in coll.values()),
                      "counts_new": {k: len(v) for k, v in n.items()}}, sort_keys=True))
    return 1 if any(coll.values()) else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
