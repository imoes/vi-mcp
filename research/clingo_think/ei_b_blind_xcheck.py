"""Mechanical cross-check of the hand reading of the 30 blind entries.

Per entry: cone of answer/1 from the gold program's dependency graph; cone rules compared as
normalised sets; heads outside the cone whose rule sets differ are listed. Also runs clingo on the
entry's own facts for gold and program and compares answer/1.
"""
import json
import re
import sys

import clingo

SRC = sys.argv[1]
SETS = ("2 b right, a_tot not", "2 c right, b not")


def rules(prog):
    out = []
    for line in prog.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(re.sub(r"\s+", "", line))
    return out


def head(r):
    return r.split(":-")[0].split("(")[0]


def body_preds(r):
    if ":-" not in r:
        return set()
    return set(re.findall(r"([a-z][a-z0-9_]*)\(", r.split(":-", 1)[1]))


def cone(rs):
    by = {}
    for r in rs:
        by.setdefault(head(r), []).append(r)
    todo, seen = ["answer"], set()
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        for r in by.get(p, []):
            todo.extend(body_preds(r))
    return seen, by


def solve(facts, prog):
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], facts.replace("; ", ". ") + ".\n" + prog)
    ctl.ground([("base", [])])
    ans = []
    ctl.solve(on_model=lambda m: ans.extend(str(s) for s in m.symbols(shown=True)))
    return sorted(ans)


d = json.load(open(SRC))
items = [i for i in d["items"] if i["set"] in SETS]
for n, it in enumerate(items):
    g, p = rules(it["gold"]), rules(it["program"])
    cg, gby = cone(g)
    _, pby = cone(p)
    cone_same = all(sorted(gby.get(h, [])) == sorted(pby.get(h, [])) for h in cg)
    heads = set(gby) | set(pby)
    off = sorted(h for h in heads - cg if sorted(gby.get(h, [])) != sorted(pby.get(h, [])))
    facts = it["problem"].split("Facts: ", 1)[1].split("\n", 1)[0]
    same_ans = solve(facts, it["gold"]) == solve(facts, it["program"])
    print(n, it["id"], it["seed"], "cone_same=%s" % cone_same, "own_facts_same=%s" % same_ans,
          "off_cone_diff=%s" % (",".join(off) or "-"))
