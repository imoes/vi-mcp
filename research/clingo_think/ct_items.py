"""CT family D items: multi-step deduction over facts and rules given in the prompt (PLAN_CT.md, S0).

Built with the frozen generator of R2-small part B / Z3 (research/symbolic_regression/z3/gen_traces_synth.py, imported, not
copied), arm "ctx" (rules in the prompt under fresh names s10..s98, plus two distractor rules), with:
- a CT-own rule library (seed "ct:lib:<seed>"), never the Z3 library seed 1000, and CT-own item seeds;
- depths 1, 2, 3, 5, 7 (7 is the maximum: a chain visits d+1 distinct entities out of 8);
- two surfaces of the same item: "sym" (the generator's notation, `s12(X, Y) <= p3(X, Z) & p5(Z, Y)`) and "nl" (English sentences);
- a determinacy check per item with clingo: facts + the rules + the goal give exactly one answer, the generator's answer;
- an overlap check against the Z3 test sets (prompt text and (facts, goal) pairs); an overlapping item is dropped and counted.

usage: ct_items.py OUT.jsonl --per-depth N --seed S [--z3-tests DIR]"""
import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
import gen_traces_synth as G  # noqa: E402

DEPTHS = (1, 2, 3, 5, 7)
Z3_TESTS = ("testI", "testCF", "testD", "testCFN", "testCFU")


def to_asp(rule_line):
    """`s12(X, Y) <= p3(X, Z) & p5(Z, Y)` -> `s12(X,Y) :- p3(X,Z), p5(Z,Y).`"""
    head, body = rule_line.split(" <= ")
    return head.replace(" ", "") + " :- " + ", ".join(l.replace(" ", "") for l in body.split(" & ")) + "."


def nl_atom(a):
    m = re.match(r"(\w+)\((\w+)(?:, ?(\w+))?\)", a.strip())
    p, x, y = m.groups()
    return f"{x} is {p} of {y}" if y else f"{x} is {p}"


def nl_rule(rule_line):
    head, body = rule_line.split(" <= ")
    lits = body.split(" & ")
    vars_in_body = set(re.findall(r"\b([A-Z]\w*)\b", body)) - {"X", "Y"}
    some = f" for some {', '.join(sorted(vars_in_body))}" if vars_in_body else ""
    return f"{nl_atom(head)} if " + " and ".join(nl_atom(l) for l in lits) + some + "."


def nl_goal(goal):
    lits = goal.split(" & ")
    inner = sorted(set(re.findall(r"\b(X\d+)\b", goal)))
    some = f", for some {', '.join(inner)}" if inner else ""
    return "Find the Y such that " + " and ".join(nl_atom(l) for l in lits) + some + "."


def render(it, surface):
    facts = it["facts"]
    rules = re.search(r"\nRules:\n(.*)\nGoal: ", it["prompt"], re.S).group(1).splitlines()
    goal = re.search(r"Goal: answer\(Y\) <= (.*)\n", it["prompt"]).group(1)
    if surface == "sym":
        text = ("Facts: " + "; ".join(facts) + "\nRules:\n" + "\n".join(rules) + "\nGoal: answer(Y) <= " + goal)
    else:
        text = ("Facts:\n" + "\n".join(nl_atom(f) + "." for f in facts) + "\nRules:\n" + "\n".join(nl_rule(r) for r in rules)
                + "\nQuestion: " + nl_goal(goal))
    return text, rules, goal


def gold_program(it, rules, goal):
    prog = "".join(f + ".\n" for f in it["facts"]) + "\n".join(to_asp(r) for r in rules) + "\n"
    prog += "answer(Y) :- " + ", ".join(l.replace(" ", "") for l in goal.split(" & ")) + ".\n#show answer/1.\n"
    return prog


def determined(prog, answer):
    got = sorted({a[len("answer("):-1] for a in G.solve(prog) if a.startswith("answer(")})
    return got == [answer], got


def load_z3(dir_):
    prompts, pairs = set(), set()
    if not dir_:
        return prompts, pairs
    for t in Z3_TESTS:
        p = Path(dir_) / f"{t}.jsonl"
        if not p.exists():
            continue
        for line in open(p):
            r = json.loads(line)
            prompts.add(r["prompt"])
            g = re.search(r"Goal: (.*)", r["prompt"])
            pairs.add((tuple(r.get("facts", [])), g.group(1) if g else ""))
    return prompts, pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--per-depth", type=int, required=True); ap.add_argument("--seed", required=True)
    ap.add_argument("--z3-tests", default="")
    a = ap.parse_args()
    lib = G.library(random.Random(f"ct:lib:{a.seed}"))
    z3_prompts, z3_pairs = load_z3(a.z3_tests)
    rows, stats = [], {"overlap_dropped": 0, "undetermined_dropped": 0, "gen_fail": 0, "z3_tests_loaded": len(z3_prompts)}
    for d in DEPTHS:
        rnd = random.Random(f"ct:D:{a.seed}:{d}")
        n = 0
        while n < a.per_depth:
            it = G.item(rnd, lib, d, "ctx")
            if it is None:
                stats["gen_fail"] += 1; continue
            goal_line = re.search(r"Goal: (.*)", it["prompt"]).group(1)
            if it["prompt"] in z3_prompts or (tuple(it["facts"]), goal_line) in z3_pairs:
                stats["overlap_dropped"] += 1; continue
            _, rules, goal = render(it, "sym")
            prog = gold_program(it, rules, goal)
            ok, got = determined(prog, it["answer"])
            if not ok:
                stats["undetermined_dropped"] += 1; continue
            base = {"depth": d, "answer": it["answer"], "facts": it["facts"], "gold_program": prog, "seed": a.seed}
            for surface in ("sym", "nl"):
                text, _, _ = render(it, surface)
                rows.append({**base, "id": f"D-{a.seed}-{d}-{n}-{surface}", "pair": f"D-{a.seed}-{d}-{n}", "surface": surface,
                             "problem": text})
            n += 1
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    stats["rows"] = len(rows)
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
