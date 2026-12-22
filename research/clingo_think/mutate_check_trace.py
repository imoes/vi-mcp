"""Mutation test of the trace checker s2_score.check_trace / check_step (NOT frozen code; it only reads s2_score.py).

Question (external review, 29.11.2026): gold-trace acceptance alone does not show that the checker REJECTS invalid traces.
This test takes the gold traces of the A2-cal2 eval sets (calI: 300 items, depth 1-3; calT7: 300 items, depth 7; synthetic,
exchange repo ct-s2a-cal2/data) and makes four kinds of targeted invalid steps, one mutated step per trace and class:

  other_body      the premises use the body predicates of a clause of ANOTHER predicate of the same problem (same polarity and
                  arity pattern, same arguments), the conclusion stays: the error class 145/287 of the A2-cal2 first errors;
  wrong_binding   one argument of the conclusion is replaced by another entity, the premises stay;
  underived       a correct ground instance of the step's own rule whose positive premise(s) are not all facts or earlier
                  conclusions (negated premises hold), so only the "derived" condition fails;
  negated_fact    a ground instance of a rule with a negated premise 'not q(e)' where q(e) IS a fact, every positive premise
                  known, so only the closed-world condition fails.

Each mutant is checked by an independent oracle (`oracle_step`: brute-force grounding of the item's clauses over the entities
named in the step line, its own parser; it shares no code with s2_score) before it counts: a mutant the oracle accepts is not an
invalid step and is dropped as "oracle-valid" (counted). For every counted mutant the expectation is check_trace(...).valid
False, check_step rejects exactly the mutated step (first_bad == its index) and gives the reason class of the mutation.

A fifth part, `fuzz`, makes one random single-token change per trace (an entity, a predicate name, or the polarity of one
premise) without targeting, and compares check_trace with the oracle in both directions: accepted although the oracle rejects
(a checker hole; expected 0) and rejected although the oracle accepts (strictness; reported).

The oracle's notion of a valid step is the scorer's documented one (s2_score.py docstring): the premises are a ground instance of
a body of a rule for the named predicate, in the rule's body order, the conclusion its head; a positive premise is a fact or an
earlier valid conclusion; 'not q(e)' holds iff q(e) is not a fact. A trace is valid iff it has >= 1 step, every step is valid,
a step concludes answer(a), and the last 'answer: a' line states a, which is the gold answer.
Negative controls (third argument no_known / no_negation / no_body): the same run against a deliberately broken check_step
(monkeypatched, s2_score.py untouched); each must show up as accepted mutants in its class and as fuzz disagreements.
usage: mutate_check_trace.py REPO OUT.json [none|no_known|no_negation|no_body]   (REPO = a clone of the exchange repo; CPU, one process)"""
import collections
import gzip
import itertools
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_score as SC  # noqa: E402  (the code under test)

# ---------------------------------------------------------------- independent oracle (own parser, brute-force grounding)
O_ATOM = re.compile(r"\s*(not\s+)?([a-z][a-z0-9_]*)\s*\(\s*([^()]*?)\s*\)\s*")


def o_atoms(text):
    """'p(a,b), not q(c)' -> [(neg, pred, (args))]; None if the text is not a clean comma list of atoms."""
    out, rest = [], text.strip()
    while rest:
        m = O_ATOM.match(rest)
        if not m:
            return None
        out.append((bool(m.group(1)), m.group(2), tuple(x.strip() for x in m.group(3).split(","))))
        rest = rest[m.end():]
        if rest.startswith(","):
            rest = rest[1:]
        elif rest:
            return None
    return out


def o_clauses(gprog):
    out = []
    for line in gprog.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        h, b = line[:-1].split(":-") if line.endswith(".") else line.split(":-")
        out.append((o_atoms(h)[0], o_atoms(b)))
    return out


def o_ground(atom, sub):
    neg, p, args = atom
    return (neg, p, tuple(sub.get(a, a) for a in args))


def o_vars(clause):
    head, body = clause
    return sorted({a for _n, _p, args in [head] + body for a in args if a[:1].isupper()})


def o_parse_step(line):
    line = line.strip()
    if not line.startswith("use ") or "⇒" not in line or ":" not in line:
        return None
    name, rest = line[4:].split(":", 1)
    prem, concl = rest.split("⇒", 1)
    return name.strip(), o_atoms(prem), o_atoms(concl)


def oracle_step(clauses, facts, known, line):
    """-> (valid, conclusion) by brute-force grounding over the entities named in the line."""
    ps = o_parse_step(line)
    if ps is None:
        return False, None
    name, prem, concl = ps
    if prem is None or concl is None or len(concl) != 1 or concl[0][0] or concl[0][1] != name:
        return False, None
    ents = sorted({a for _n, _p, args in prem + concl for a in args})
    for cl in clauses:
        head, body = cl
        if head[1] != name or len(body) != len(prem):
            continue
        vs = o_vars(cl)
        for vals in itertools.product(ents, repeat=len(vs)):
            sub = dict(zip(vs, vals))
            if o_ground(head, sub) != concl[0] or [o_ground(b, sub) for b in body] != prem:
                continue
            if all(((p, a) not in facts) if n else ((p, a) in known) for n, p, a in prem):
                return True, (concl[0][1], concl[0][2])
    return False, None


def oracle_trace(item, gen):
    clauses = o_clauses(item["G"])
    facts = {(p, a) for _n, p, a in (o_atoms(f)[0] for f in item["facts"])}
    known, n, bad, ans = set(facts), 0, False, None
    for line in gen.splitlines():
        if not line.strip().startswith("use "):
            continue
        n += 1
        ok, c = oracle_step(clauses, facts, known, line)
        if not ok:
            bad = True
            continue
        known.add(c)
        if c[0] == "answer":
            ans = c[1][0]
    stated = re.findall(r"answer\s*:\s*(e\d+)", gen)
    stated = stated[-1] if stated else None
    return (not bad) and n > 0 and ans is not None and stated == ans == item["answer"]


# ---------------------------------------------------------------- helpers
def fmt(atom):
    neg, p, args = atom
    return ("not " if neg else "") + f"{p}({','.join(args)})"


def step_line(name, prem, concl):
    return f"use {name}: {', '.join(fmt(a) for a in prem)} ⇒ {fmt(concl)}"


def entities(item):
    return sorted({a for f in item["facts"] for a in o_atoms(f)[0][2]} | {f"e{i}" for i in range(1, 13)}, key=lambda e: int(e[1:]))


def gold_steps(item):
    lines = item["D"].splitlines()
    idx = [i for i, ln in enumerate(lines) if ln.strip().startswith("use ")]
    return lines, idx


def known_before(item, clauses, facts, lines, idx, k):
    known = set(facts)
    for i in idx[:k]:
        ok, c = oracle_step(clauses, facts, known, lines[i])
        assert ok, f"gold step invalid for the oracle: {item['id']} {lines[i]}"
        known.add(c)
    return known


def shape(atoms):
    return [(n, len(a)) for n, _p, a in atoms]


# ---------------------------------------------------------------- the four targeted mutations: -> list of (step k, new line)
def m_other_body(item, clauses, facts, lines, idx):
    out = []
    for k, i in enumerate(idx):
        name, prem, concl = o_parse_step(lines[i])
        own = [[b[1] for b in body] for head, body in clauses if head[1] == name]  # body predicate lists of the step's own rule
        for head, body in clauses:
            if head[1] == name or shape(body) != shape(prem) or [b[1] for b in body] in own:
                continue
            newp = [(p[0], b[1], p[2]) for p, b in zip(prem, body)]
            out.append((k, step_line(name, newp, concl[0])))
    return out


def m_wrong_binding(item, clauses, facts, lines, idx, rnd):
    out, ents = [], entities(item)
    for k, i in enumerate(idx):
        name, prem, concl = o_parse_step(lines[i])
        c = concl[0]
        j = rnd.randrange(len(c[2]))
        e = rnd.choice([x for x in ents if x != c[2][j]])
        out.append((k, step_line(name, prem, (False, c[1], c[2][:j] + (e,) + c[2][j + 1:]))))
    return out


def instances(clauses, ents, pred_filter):
    for cl in clauses:
        head, body = cl
        if not pred_filter(cl):
            continue
        vs = o_vars(cl)
        for vals in itertools.product(ents, repeat=len(vs)):
            sub = dict(zip(vs, vals))
            yield cl, o_ground(head, sub), [o_ground(b, sub) for b in body]


def m_underived(item, clauses, facts, lines, idx, rnd):
    out, ents = [], entities(item)
    for k, i in enumerate(idx):
        name = o_parse_step(lines[i])[0]
        known = known_before(item, clauses, facts, lines, idx, k)
        cands = [(h, b) for _cl, h, b in instances(clauses, ents, lambda cl: cl[0][1] == name)
                 if all((p, a) not in facts for n, p, a in b if n) and any((p, a) not in known for n, p, a in b if not n)]
        if cands:
            h, b = rnd.choice(cands)
            out.append((k, step_line(name, b, h)))
    return out


def m_negated_fact(item, clauses, facts, lines, idx, rnd):
    out, ents = [], entities(item)
    for k, _i in enumerate(idx):
        known = known_before(item, clauses, facts, lines, idx, k)
        cands = [(cl[0][1], h, b) for cl, h, b in instances(clauses, ents, lambda cl: any(x[0] for x in cl[1]))
                 if all((p, a) in known for n, p, a in b if not n) and any((p, a) in facts for n, p, a in b if n)]
        if cands:
            name, h, b = rnd.choice(cands)
            out.append((k, step_line(name, b, h)))
    return out


EXPECT = {"other_body": "the premises are not an instance", "wrong_binding": "the premises are not an instance",
          "underived": "is neither a fact nor an earlier conclusion", "negated_fact": "is a fact, so"}


def fuzz(item, lines, idx, rnd):
    """one random single-token change in one random step: entity, predicate name, or polarity of one premise."""
    k = rnd.randrange(len(idx))
    name, prem, concl = o_parse_step(lines[idx[k]])
    atoms = prem + concl
    preds = sorted({a[1] for a in o_atoms(", ".join(item["facts"]))} | {c[0][1] for c in o_clauses(item["G"])})
    kind = rnd.choice(["entity", "predicate", "polarity"])
    j = rnd.randrange(len(atoms) if kind != "polarity" else len(prem))
    n, p, a = atoms[j]
    if kind == "entity":
        t = rnd.randrange(len(a))
        a = a[:t] + (rnd.choice([e for e in entities(item) if e != a[t]]),) + a[t + 1:]
    elif kind == "predicate":
        p = rnd.choice([q for q in preds if q != p])
    else:
        n = not n
    atoms = atoms[:j] + [(n, p, a)] + atoms[j + 1:]
    new_name = atoms[-1][1] if (kind == "predicate" and j == len(atoms) - 1) else name  # keep 'use X' consistent with X(...)
    return kind, k, step_line(new_name, atoms[:-1], atoms[-1])


# ---------------------------------------------------------------- negative controls: would this test notice a broken checker?
class _All:
    def __contains__(self, _x):
        return True

    def add(self, _x):
        pass


_ORIG = SC.check_step


def _no_known(clauses, facts, known, line):  # positive premises never checked against facts + earlier conclusions
    return _ORIG(clauses, facts, _All(), line)


def _no_negation(clauses, facts, known, line):  # 'not q(e)' always holds
    return _ORIG(clauses, set(), known, line)


def _no_body(clauses, facts, known, line):  # any premises are accepted as an instance of the named rule
    ok, why, c = _ORIG(clauses, facts, known, line)
    if not ok and why.startswith("the premises are not an instance"):
        concl = SC.lits(SC.STEP.match(line.strip()).group(3))[0]
        return True, "", (concl[1], concl[2])
    return ok, why, c


CONTROLS = {"none": _ORIG, "no_known": _no_known, "no_negation": _no_negation, "no_body": _no_body}


# ---------------------------------------------------------------- run
def main():
    repo, outp = Path(sys.argv[1]), Path(sys.argv[2])
    control = sys.argv[3] if len(sys.argv) > 3 else "none"
    SC.check_step = CONTROLS[control]  # check_trace calls the module global; "none" = the real checker
    res = {"source": "exchange repo ct-s2a-cal2/data/{calI,calT7}.jsonl.gz (synthetic)", "checker": "s2_score.check_trace/check_step",
           "control": control, "sets": {}}
    for s in ("calI", "calT7"):
        items = [json.loads(ln) for ln in gzip.open(repo / "ct-s2a-cal2" / "data" / f"{s}.jsonl.gz", "rt", encoding="utf-8")]
        st = {"items": len(items), "gold_valid_checker": 0, "gold_valid_oracle": 0, "classes": {}, "fuzz": collections.Counter()}
        cls = {c: collections.Counter() for c in EXPECT}
        examples = collections.defaultdict(list)
        for it in items:
            clauses = o_clauses(it["G"])
            facts = {(p, a) for _n, p, a in (o_atoms(f)[0] for f in it["facts"])}
            lines, idx = gold_steps(it)
            st["gold_valid_checker"] += SC.check_trace(it, it["D"])["valid"]
            st["gold_valid_oracle"] += oracle_trace(it, it["D"])
            sc_clauses = SC.gold_clauses(it["G"])
            for c in EXPECT:
                rnd = random.Random(f"mut:{s}:{it['id']}:{c}")
                cands = {"other_body": lambda: m_other_body(it, clauses, facts, lines, idx),
                         "wrong_binding": lambda: m_wrong_binding(it, clauses, facts, lines, idx, rnd),
                         "underived": lambda: m_underived(it, clauses, facts, lines, idx, rnd),
                         "negated_fact": lambda: m_negated_fact(it, clauses, facts, lines, idx, rnd)}[c]()
                if not cands:
                    cls[c]["not_applicable"] += 1
                    continue
                k, new = rnd.choice(cands)
                known = known_before(it, clauses, facts, lines, idx, k)
                if oracle_step(clauses, facts, known, new)[0]:
                    cls[c]["oracle_valid_dropped"] += 1
                    continue
                cls[c]["mutants"] += 1
                gen_lines = list(lines)
                gen_lines[idx[k]] = new
                gen = "\n".join(gen_lines)
                r = SC.check_trace(it, gen)
                ok_s, why, _c = SC.check_step(sc_clauses, facts, set(known), new)
                cls[c]["trace_rejected"] += not r["valid"]
                cls[c]["first_bad_is_mutated_step"] += r["first_bad"] == k + 1
                cls[c]["step_rejected"] += not ok_s
                cls[c]["trace_accepted"] += bool(r["valid"])
                cls[c]["reason_as_expected"] += (not ok_s) and EXPECT[c] in why
                if r["valid"] or ok_s or EXPECT[c] not in why:
                    examples[c].append({"id": it["id"], "step": k + 1, "line": new, "reason": why, "trace_valid": r["valid"]})
                elif len(examples[c + "_ok"]) < 2:
                    examples[c + "_ok"].append({"id": it["id"], "step": k + 1, "gold": lines[idx[k]], "mutant": new, "reason": why})
            rnd = random.Random(f"fuzz:{s}:{it['id']}")
            kind, k, new = fuzz(it, lines, idx, rnd)
            gen_lines = list(lines)
            gen_lines[idx[k]] = new
            gen = "\n".join(gen_lines)
            chk, orc = SC.check_trace(it, gen)["valid"], oracle_trace(it, gen)
            st["fuzz"][f"{kind}:checker_{'accepts' if chk else 'rejects'}:oracle_{'accepts' if orc else 'rejects'}"] += 1
            if chk != orc:
                examples["fuzz_disagree"].append({"id": it["id"], "kind": kind, "step": k + 1, "line": new, "checker": chk, "oracle": orc})
        st["classes"] = {c: dict(v) for c, v in cls.items()}
        st["fuzz"] = dict(sorted(st["fuzz"].items()))
        st["examples"] = {k: v[:5] for k, v in examples.items()}
        st["n_failures"] = {k: len(v) for k, v in examples.items() if not k.endswith("_ok")}
        res["sets"][s] = st
    outp.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for s, st in res["sets"].items():
        print(s, "gold valid checker/oracle", st["gold_valid_checker"], st["gold_valid_oracle"], "of", st["items"])
        for c, v in st["classes"].items():
            print(" ", c, v)
        print("  fuzz", st["fuzz"])
        print("  failures", st["n_failures"])


if __name__ == "__main__":
    main()
