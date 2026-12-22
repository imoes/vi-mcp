"""CT S2 scorers (PROPOSAL_CT_S2.md; used by the S2 evaluation and by the unscored pilot).

1. Derivation traces (arms D and D-iter): `check_step` validates ONE step "use <rule>: <premises> ⇒ <conclusion>" against the
   item's gold clauses and the atoms known so far (facts + earlier conclusions); a premise "not q(e)" holds iff q(e) is not a
   fact (closed world; only unary base predicates are ever negated). `check_trace` runs a whole trace:
     valid = every step valid AND a step concludes answer(a) AND the final "answer: a" line equals a AND a is the gold answer.
   The rejection reason of `check_step` is also D-iter's per-step feedback.
2. Programs (arms G, GR-*): `semantic` runs the generated program and the gold program on the item's facts and on K random fact
   sets over the same predicates and entities (differential testing), and compares the answer/1 sets. A program is semantically
   correct iff it agrees with the gold program on all K+1 fact sets and gives exactly the gold answer on the item's facts. This
   catches programs that are satisfiable but wrong (SatLM Table 4's "Incorrect" class), which execution alone cannot see.
3. `report` — GR-info's feedback, computed WITHOUT the gold program: the solver's error line; or the number of answers, the
   relations the program defines that derive nothing on the item's facts, relation names the program uses that the problem never
   mentions, and relation names the problem defines that the program never defines.
Pure functions; clingo in-process (programs are over 12 entities, arity ≤ 2: grounding is tiny), errors caught."""
import random
import re

ATOM = re.compile(r"(not\s+)?([a-z]\w*)\(([^()]*)\)")
STEP = re.compile(r"^use\s+(\w+)\s*:\s*(.*?)\s*⇒\s*(.*)$")
ANS = re.compile(r"answer\s*:\s*(e\d+)")
NAME = re.compile(r"\bs\d{2}\b")


def lits(s):
    return [(bool(n), p, tuple(a.strip() for a in args.split(","))) for n, p, args in ATOM.findall(s)]


def gold_clauses(gprog):
    out = {}
    for line in gprog.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        head, body = line.rstrip(".").split(":-")
        h = lits(head)[0]
        out.setdefault(h[1], []).append((h, lits(body)))
    return out


def _unify(pat, val, sub):
    for p, v in zip(pat, val):
        if p[0].isupper():
            if sub.setdefault(p, v) != v:
                return False
        elif p != v:
            return False
    return True


def check_step(clauses, facts, known, line):
    """-> (ok, reason, conclusion atom or None)"""
    m = STEP.match(line.strip())
    if not m:
        return False, "not a step line", None
    name, prem, concl = m.group(1), lits(m.group(2)), lits(m.group(3))
    if len(concl) != 1 or concl[0][0]:
        return False, "the conclusion is not one positive atom", None
    c = concl[0]
    if c[1] != name:
        return False, f"the conclusion is not an atom of {name}", None
    if name not in clauses:
        return False, f"no rule defines {name}", None
    for head, body in clauses[name]:
        if len(body) != len(prem) or len(head[2]) != len(c[2]):
            continue
        sub = {}
        if not _unify(head[2], c[2], sub):
            continue
        if all(b[0] == p[0] and b[1] == p[1] and len(b[2]) == len(p[2]) and _unify(b[2], p[2], sub) for b, p in zip(body, prem)):
            for neg, pr, args in prem:
                if neg and (pr, args) in facts:
                    return False, f"{pr}({','.join(args)}) is a fact, so 'not {pr}({','.join(args)})' does not hold", None
                if not neg and (pr, args) not in known:
                    return False, f"{pr}({','.join(args)}) is neither a fact nor an earlier conclusion", None
            return True, "", (c[1], c[2])
    return False, f"the premises are not an instance of a rule for {name}", None


def check_trace(item, gen):
    clauses = gold_clauses(item["G"])
    facts = {(p, a) for _n, p, a in (lits(f)[0] for f in item["facts"])}
    known, steps, first_bad, derived_answer = set(facts), 0, None, None
    for line in gen.splitlines():
        if not STEP.match(line.strip()):
            continue
        steps += 1
        ok, _why, c = check_step(clauses, facts, known, line)
        if not ok:
            first_bad = first_bad or steps
            continue
        known.add(c)
        if c[0] == "answer":
            derived_answer = c[1][0]
    a = ANS.findall(gen)
    stated = a[-1] if a else None
    valid = first_bad is None and steps > 0 and derived_answer is not None and stated == derived_answer == item["answer"]
    return {"steps": steps, "first_bad": first_bad, "stated": stated, "answer_ok": stated == item["answer"], "valid": valid}


def solve(program):
    """-> (status, answers or error line); status ok | error | multi"""
    import clingo  # noqa: PLC0415
    msgs = []
    try:
        # PREREG_CT_S2_AMEND2: clingo may quote a single byte of a non-ASCII character in a message, and the Python logger then
        # aborts the process. A non-ASCII program therefore runs without the logger; clingo still decides (error -> "error").
        ctl = (clingo.Control(["--warn=none", "-n", "2"], logger=lambda _c, m: msgs.append(m.strip()), message_limit=3)
               if program.isascii() else clingo.Control(["--warn=none", "-n", "2"]))
        ctl.add("base", [], program)
        ctl.ground([("base", [])])
        models = []
        ctl.solve(on_model=lambda m: models.append(sorted({str(s.arguments[0]) for s in m.symbols(atoms=True)
                                                           if s.name == "answer" and len(s.arguments) == 1})))
        if len(models) != 1:
            return ("multi" if models else "unsat"), []
        return "ok", models[0]
    except RuntimeError as e:
        return "error", ((msgs or [str(e)])[0].splitlines() or ["error"])[0][:200]


def random_facts(rnd, item):
    ents = [f"e{i}" for i in range(1, 13)]
    out = set()
    for _ in range(rnd.randint(10, 40)):
        out.add(f"p{rnd.randint(1, 6)}({rnd.choice(ents)},{rnd.choice(ents)})")
    for _ in range(rnd.randint(2, 12)):
        out.add(f"q{rnd.randint(1, 3)}({rnd.choice(ents)})")
    src = item["rules"]["src"]
    for _ in range(rnd.randint(2, 6)):  # make sure the asked source has outgoing edges
        out.add(f"p{rnd.randint(1, 6)}({src},{rnd.choice(ents)})")
    return "".join(f + ".\n" for f in sorted(out))


def semantic(item, prog, k=20, seed=0):
    st, ans = solve(prog + "\n" + item["facts_prog"])
    on_item = st == "ok" and ans == [item["answer"]]
    rnd = random.Random(f"s2-diff:{item['id']}:{seed}")
    agree = 0
    for _ in range(k):
        f = random_facts(rnd, item)
        g = solve(item["G"] + "\n" + f)
        m = solve(prog + "\n" + f)
        agree += g == m
    return {"status": st, "answers": ans, "on_item": on_item, "agree": agree, "k": k,
            "semantic": on_item and agree == k}


def defined_names(prog):
    return {m.group(1) for m in re.finditer(r"^\s*(s\d{2})\s*\(", prog, re.M)}


def report(item, prog):
    """GR-info feedback, gold-free: from the solver run on the item's facts and from name checks against the problem text"""
    st, ans = solve(prog + "\n" + item["facts_prog"])
    if st == "error":
        return f"clingo error: {ans}"
    parts = []
    if st == "ok":
        parts.append("no answer/1 atom is derived" if not ans else
                     (f"answer/1 holds for {', '.join(ans)}; the question has exactly one answer" if len(ans) > 1 else
                      f"answer/1 holds for {ans[0]}"))
    else:
        parts.append(f"the program has {'no' if st == 'unsat' else 'more than one'} answer set")
    defs = defined_names(prog)
    empty = []
    for n in sorted(defs):
        if _count(prog + "\n" + item["facts_prog"], n) == 0:
            empty.append(n)
    if empty:
        parts.append("these relations derive nothing on the facts: " + ", ".join(empty))
    in_text = set(NAME.findall(item["problem"]))
    used = set(NAME.findall(prog))
    unknown = sorted(used - in_text)
    missing = sorted(in_text - defs)
    if unknown:
        parts.append("the program uses names the problem never mentions: " + ", ".join(unknown))
    if missing:
        parts.append("the problem defines relations the program does not define: " + ", ".join(missing))
    return "; ".join(parts) + "."


def _count(program, name):
    import clingo  # noqa: PLC0415
    try:
        ctl = clingo.Control(["--warn=none"])
        ctl.add("base", [], program)
        ctl.ground([("base", [])])
        return sum(1 for a in ctl.symbolic_atoms.by_signature(name, 2))
    except RuntimeError:
        return -1
