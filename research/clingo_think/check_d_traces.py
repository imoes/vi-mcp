"""EXPLORATORY (not preregistered, no test): is a D answer reached through a VALID derivation trace?
For every D item of part B, parse the trace lines "use sNN: A, B ⇒ sNN(x, y)" and the final "answer: eN", and check against the
item's gold rules and goal chain (field G of the test file) and its facts:
  step_ok   — the rule exists, the premises are its body under one substitution, the conclusion is its head, and every premise is
              a fact or the conclusion of an earlier step;
  chain_ok  — the derived atoms contain an instance of the gold goal chain (answer(Y) :- s_a(e,X1), s_b(X1,X2), ...) whose last
              variable equals the stated answer;
  valid     — every step ok, chain ok, and the stated answer equals the gold answer.
usage: check_d_traces.py DATA_DIR EVAL_JSON...   (prints counts per run and test file; solved = s1b's criterion)"""
import json
import re
import sys
from pathlib import Path

ATOM = re.compile(r"([a-z]\w*)\(([^()]*)\)")
STEP = re.compile(r"^use\s+(\w+)\s*:\s*(.*?)\s*⇒\s*(.*)$")
ANS = re.compile(r"answer\s*:\s*(e\d+)")


def atoms(s):
    return [(n, tuple(a.strip() for a in args.split(","))) for n, args in ATOM.findall(s)]


def parse_gold(gprog):
    rules, goal = {}, None
    for line in gprog.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        head, body = line.rstrip(".").split(":-")
        h = atoms(head)[0]
        if h[0] == "answer":
            goal = atoms(body)
        else:
            rules.setdefault(h[0], []).append((h, atoms(body)))
    return rules, goal


def unify(pat, val, sub):
    for p, v in zip(pat, val):
        if p[0].isupper():
            if sub.setdefault(p, v) != v:
                return False
        elif p != v:
            return False
    return True


def step_ok(rules, name, prem, concl, known):
    for head, body in rules.get(name, []):
        if len(body) != len(prem) or concl[0] != name or len(concl[1]) != len(head[1]):
            continue
        sub = {}
        if not unify(head[1], concl[1], sub):
            continue
        if all(b[0] == p[0] and len(b[1]) == len(p[1]) and unify(b[1], p[1], sub) for b, p in zip(body, prem)):
            return all(p in known for p in prem)
    return False


def chain_ok(goal, derived, answer):
    def go(i, sub):
        if i == len(goal):
            return sub.get("Y") == answer
        name, args = goal[i]
        for d in derived:
            if d[0] == name and len(d[1]) == len(args):
                s2 = dict(sub)
                if unify(args, d[1], s2) and go(i + 1, s2):
                    return True
        return False
    return go(0, {})


def check(item, gen):
    rules, goal = parse_gold(item["G"])
    known = {a for a in (atoms(f)[0] for f in item["facts"])}
    derived, all_ok = [], True
    for line in gen.splitlines():
        m = STEP.match(line.strip())
        if not m:
            continue
        prem, concl = atoms(m.group(2)), atoms(m.group(3))
        ok = bool(concl) and step_ok(rules, m.group(1), prem, concl[0], known)
        all_ok &= ok
        if concl:
            known.add(concl[0]); derived.append(concl[0])
    a = ANS.findall(gen)
    stated = a[-1] if a else None
    c = stated is not None and chain_ok(goal, derived, stated)
    return {"steps": len(derived), "steps_ok": all_ok and bool(derived), "chain_ok": c,
            "valid": all_ok and bool(derived) and c and stated == item["answer"]}


def main():
    data = Path(sys.argv[1])
    gold = {}
    for t in ("testI", "testD5", "testD7"):
        for line in (data / f"{t}.jsonl").read_text(encoding="utf-8").splitlines():
            it = json.loads(line); gold[it["id"]] = it
    for f in sys.argv[2:]:
        r = json.load(open(f))
        for t, v in r["sets"].items():
            n = len(v["items"]); solved = valid = solved_valid = solved_invalid = 0
            for x in v["items"]:
                c = check(gold[x["id"]], x["gen"])
                solved += bool(x.get("none")); valid += c["valid"]
                solved_valid += bool(x.get("none")) and c["valid"]; solved_invalid += bool(x.get("none")) and not c["valid"]
            print(f"{Path(f).name:18s} {t:7s} n {n}  solved {solved}  trace-valid {valid}  solved&valid {solved_valid}  "
                  f"solved but invalid trace {solved_invalid}")


if __name__ == "__main__":
    main()
