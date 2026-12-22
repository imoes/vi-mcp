"""Depth of a strict review (runbook §2 step 5, review 2), counted by code; prints integers only, never a name or a finding.

usage (in the image, --network none): review_depth.py BLIND_TASKS_PY REVIEW_MD
"""
import importlib.util
import json
import re
import sys

CHECKS = ("inert", "class_label", "name_leak", "duplicate", "gates")
LINE = re.compile(r"^CHECK\s+(\S+)\s+(\S+)\s+(OK|PROBLEM)\s*$")


def main(tasks_py, review_md):
    spec = importlib.util.spec_from_file_location("bt_depth", tasks_py)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tasks = set(m.TASKS)
    seen, ids, names, n_lines, n_problem = set(), set(), set(), 0, 0
    for line in open(review_md, encoding="utf-8", errors="replace"):
        g = LINE.match(line.strip())
        if not g:
            continue
        n_lines += 1
        t, c, v = g.groups()
        ids.add(t)
        names.add(c)
        seen.add((t, c))
        n_problem += v == "PROBLEM"
    full = sum(1 for t in tasks for c in CHECKS if (t, c) in seen)
    print(json.dumps({"tasks_in_set": len(tasks), "distinct_task_ids_in_check_lines": len(ids),
                      "task_ids_not_in_set": len(ids - tasks), "distinct_check_names": len(names),
                      "check_names_not_expected": len(names - set(CHECKS)), "check_lines": n_lines,
                      "expected_lines": len(tasks) * len(CHECKS), "pairs_covered": full, "problem_lines": n_problem},
                     sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:])
