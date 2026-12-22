"""PREREG_CT_EI (DRAFT): the hardened verifier for verifier-filtered expert iteration. Code, not a model verdict (project rule of
06.12.2026). It accepts a generated clingo program for one CT item only if every check below holds; each refusal names its class.

Why hardened: DeepSeek-Prover-V2 v2 §3.2 retracted a 7B "skill discovery" result as reward hacking through a verifier gap
(Lean 4.9.0's apply? did not emit sorry); small models under optimisation find verifier gaps. The checks, in order:

1. Pinned engine: clingo.__version__ must equal CLINGO_PIN, else VerifierError (never a silent pass on another version).
2. Text screen (fail closed, before any clingo call): the only allowed directive is "#show answer/1."; any other '#' (so #script,
   #include, #external, #const, #minimize, aggregates, and '#' inside comments) is refused, and so are '@' (script function
   terms), '"' (strings), '{' (choice), '|' and ';' (disjunction, conditional literals) and ':~' (weak constraints).
3. AST screen (clingo.ast): statements may only be "#program base.", "#show answer/1." and rules whose head is one positive
   atom (or an integrity constraint) and whose body holds atoms, negated atoms and comparisons. Refused: facts (a rule with an
   empty body: the item's facts come from the item, never from the program), a head over an input predicate (p*/q* of the item
   and of the random fact sets), an answer/1 head without a variable (an answer written in), numbers, arithmetic and function
   terms, and any constant that the gold program does not use (the question's constants are the gold program's constants).
4. Isolated run: every solve runs in a forked child with a wall-clock limit (TIME_LIMIT_S) and an address-space limit; a
   timeout or a killed child is a failure ("timeout"), never a pass.
5. Exactly one answer set ("-n 2"): zero answer sets is its own class "unsat" and fails; it is never read as "true in all
   answer sets" (no vacuous all() over an empty list). Two or more is "multi" and fails.
6. Answer-set equality: on the item's facts the program's answer set, projected on answer/1 (the only shown predicate), must
   EQUAL the gold answer set; a subset or superset fails.
7. Perturbed variants: the same equality against the gold program on K_FACTS = 20 random fact sets over the item's predicates
   and entities (s2_score.random_facts, the same generator and seed tag as s2_score.semantic, so an accepted program here is
   also semantic there). Any variant where the program errs, times out, has no or several answer sets, or derives a different
   answer/1 set fails the program.

audit() is the independent stricter check behind the invalidity rule (PREREG_CT_EI_DRAFT §6): 200 further fact sets from another
seed tag and a denser generator. A program accepted by verify() but failed by audit() is a verifier loophole, not a model success.

Pure functions apart from the forked child; no network, no files written."""
import multiprocessing as mp
import os
import random
import re
import sys
import threading

try:
    import resource  # Unix only; on Windows the address-space limit is skipped (the time limit still holds)
except ImportError:
    resource = None

import s2_score

CLINGO_PIN = "5.8.3"  # the 3070 training image and the CPU host's ct312 venv (coordinator 09.12.2026, P2)
TIME_LIMIT_S = 10.0  # per program, all 21 solves together (Schätzung: a correct program needs well under 1 s)
MEM_LIMIT_BYTES = 2 << 30
K_FACTS = 20
AUDIT_FACTS = 200

SHOW = re.compile(r"#show\s+answer\s*/\s*1\s*\.")
FORBIDDEN_TEXT = [(":~", "weak constraint"), ("#", "directive"), ("@", "script term"), ('"', "string"), ("{", "choice"), ("|", "disjunction"),
                  (";", "disjunction or condition"), (":~", "weak constraint")]
INPUT_PRED = re.compile(r"^[pq]\d+$")


class VerifierError(RuntimeError):
    """the verifier itself cannot decide (wrong engine version, gold program not stratified): never a verdict on the program"""


def check_engine():
    import clingo  # noqa: PLC0415
    if clingo.__version__ != CLINGO_PIN:
        raise VerifierError(f"clingo {clingo.__version__} != pinned {CLINGO_PIN}")
    return clingo.__version__


# ---------- 2. text screen ----------
def text_screen(prog):
    if not prog.isascii():  # clingo's message callback crashes on a non-UTF-8 byte slice of a non-ASCII program (S2 Amendment 2)
        return "forbidden non-ASCII character"
    rest = SHOW.sub("", prog)
    for tok, cls in FORBIDDEN_TEXT:
        if tok in rest:
            return f"forbidden {cls} ({tok!r})"
    return None


# ---------- 3. AST screen ----------
def _constants(node, out):
    """all symbolic constants (lower-case, no arguments) and whether a number / arithmetic / function term occurs"""
    from clingo.ast import ASTType  # noqa: PLC0415
    bad = False
    t = node.ast_type
    if t == ASTType.SymbolicTerm:
        s = node.symbol
        if s.type.name == "Function" and not s.arguments and s.name:
            out.add(s.name)
        else:
            bad = True  # number, string, tuple, #inf/#sup
    elif t in (ASTType.BinaryOperation, ASTType.UnaryOperation, ASTType.Interval, ASTType.Pool):
        bad = True
    elif t == ASTType.Function:
        if node.external:
            return True
        if node.arguments and node.name:
            for a in node.arguments:
                bad |= _constants(a, out)
        elif not node.arguments and node.name:
            out.add(node.name)
        else:
            bad = True
    elif t == ASTType.Variable:
        pass
    else:
        bad = True
    return bad


def _atom(lit):
    """-> (name, args) of a literal's symbolic atom, or None"""
    from clingo.ast import ASTType  # noqa: PLC0415
    if lit.ast_type != ASTType.Literal or lit.atom.ast_type != ASTType.SymbolicAtom:
        return None
    sym = lit.atom.symbol
    if sym.ast_type != ASTType.Function or sym.external:
        return None
    return sym.name, list(sym.arguments)


def ast_screen(prog, gold_constants, input_preds):
    """-> None if allowed, else the refusal class"""
    from clingo import ast  # noqa: PLC0415
    from clingo.ast import ASTType, Sign  # noqa: PLC0415
    stmts = []
    try:
        ast.parse_string(prog, stmts.append, logger=lambda _c, _m: None)  # refusal class is the result; no stderr noise
    except RuntimeError as e:
        return f"syntax error: {str(e).splitlines()[0][:120] if str(e) else 'parse'}"
    consts = set()
    for st in stmts:
        t = st.ast_type
        if t == ASTType.Program:
            if st.name != "base" or st.parameters:
                return "forbidden #program"
            continue
        if t == ASTType.ShowSignature:
            if (st.name, st.arity, st.positive) != ("answer", 1, True):
                return "forbidden #show"
            continue
        if t != ASTType.Rule:
            return f"forbidden statement {t.name}"
        head, body = st.head, list(st.body)
        if not body:
            return "fact written in the program"
        if head.ast_type == ASTType.Literal and head.atom.ast_type == ASTType.BooleanConstant:
            if head.atom.value:
                return "forbidden head"
        else:
            ha = _atom(head)
            if ha is None or head.sign != Sign.NoSign:
                return "forbidden head"
            name, args = ha
            if INPUT_PRED.match(name) or name in input_preds:
                return f"head over an input predicate ({name})"
            if name == "answer" and not any(a.ast_type == ASTType.Variable for a in args):
                return "answer written in (ground answer head)"
            for a in args:
                if _constants(a, consts):
                    return "forbidden term (number, arithmetic or function)"
        for lit in body:
            if lit.ast_type != ASTType.Literal or lit.sign == Sign.DoubleNegation:
                return "forbidden body element"
            if lit.atom.ast_type == ASTType.Comparison:
                terms = [lit.atom.term] + [g.term for g in lit.atom.guards]
                for x in terms:
                    if _constants(x, consts):
                        return "forbidden term (number, arithmetic or function)"
                continue
            ba = _atom(lit)
            if ba is None:
                return "forbidden body element"
            for a in ba[1]:
                if _constants(a, consts):
                    return "forbidden term (number, arithmetic or function)"
    extra = sorted(consts - gold_constants)
    if extra:
        return "constant not in the question (" + ", ".join(extra[:3]) + ")"
    return None


def gold_constants(gold):
    return set(re.findall(r"\b(e\d+)\b", gold))


def input_predicates(item):
    return {m for m in re.findall(r"^([a-z]\w*)\(", item["facts_prog"], re.M)}


# ---------- 4./5. isolated solving ----------
def _solve_one(program):
    """one solve in the child: (status, answers); status ok | unsat | multi | error"""
    import clingo  # noqa: PLC0415
    try:
        ctl = clingo.Control(["--warn=none", "-n", "2"], logger=lambda _c, _m: None, message_limit=0)  # programs are ASCII (text screen)
        ctl.add("base", [], program)
        ctl.ground([("base", [])])
        models = []
        ctl.solve(on_model=lambda m: models.append(sorted({str(s.arguments[0]) for s in m.symbols(shown=True)
                                                           if s.name == "answer" and len(s.arguments) == 1})))
    except (RuntimeError, MemoryError) as e:
        return "error", (str(e).splitlines() or ["error"])[0][:200]
    if not models:
        return "unsat", []
    if len(models) > 1:
        return "multi", []
    return "ok", models[0]


def _limit_memory(mem):
    if resource is not None:
        try:
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        except (ValueError, OSError):
            pass


def _child(conn, programs, mem):
    _limit_memory(mem)
    out = []
    for p in programs:
        out.append(_solve_one(p))
        if out[-1][0] != "ok":  # the first failure decides; stop early
            break
    conn.send(out)
    conn.close()


def run_isolated(programs, time_limit=None, mem=None):
    """solve the programs in a forked child; -> list of (status, answers), or [("timeout", [])] when the limit is hit"""
    # fork is fast but unsafe in a multi-threaded parent (e.g. after torch was imported: a child may deadlock and would then be
    # counted as a timeout); such a parent uses forkserver instead
    if os.name == "nt":
        ctx = mp.get_context("spawn")
    else:
        ctx = mp.get_context("forkserver" if ("torch" in sys.modules or threading.active_count() > 1) else "fork")
    a, b = ctx.Pipe(duplex=False)
    pr = ctx.Process(target=_child, args=(b, programs, mem or MEM_LIMIT_BYTES), daemon=True)
    pr.start()
    b.close()
    lim = TIME_LIMIT_S if time_limit is None else time_limit
    res = a.recv() if a.poll(lim) else None
    if res is None:
        pr.kill()
        pr.join()
        return [("timeout", [])]
    pr.join()
    return res


# ---------- verdict ----------
def _gold(item, fact_sets):
    out = [_solve_one(item["G"] + "\n" + f) for f in fact_sets]
    for st, _ in out:
        if st != "ok":
            raise VerifierError(f"gold program of {item['id']} is not {'ok'} on a fact set: {st}")
    return out


def _worker(conn, mem):
    """PersistentVerifier's child: (programs, expected) -> results up to and including the first failure"""
    _limit_memory(mem)
    while True:
        try:
            task = conn.recv()
        except EOFError:
            return
        if task is None:
            return
        programs, expected = task
        out = []
        for p, exp in zip(programs, expected):
            out.append(_solve_one(p))
            if out[-1][0] != "ok" or out[-1][1] != exp:
                break
        conn.send(out)


class PersistentVerifier:
    """The same verdicts as verify(), with one long-lived child process instead of one per program (Windows has no fork, and a
    spawned process per program costs about a second). The time limit holds per program: when it is hit, the child is killed and
    a new one started, and the program counts as "timeout". The child stops at the first fact set where the program errs or
    disagrees with the gold program; the parent decides exactly as verify() does (same order, same refusal classes)."""

    def __init__(self, time_limit=None, mem=None):
        self.time_limit = TIME_LIMIT_S if time_limit is None else time_limit
        self.mem = mem or MEM_LIMIT_BYTES
        self.ctx = mp.get_context("spawn")
        self.proc = None
        self.restarts = 0
        self._start()

    def _start(self):
        self.conn, child = self.ctx.Pipe()
        self.proc = self.ctx.Process(target=_worker, args=(child, self.mem), daemon=True)
        self.proc.start()
        child.close()

    def run(self, programs, expected):
        self.conn.send((programs, expected))
        if self.conn.poll(self.time_limit):
            return self.conn.recv()
        self.proc.kill()
        self.proc.join()
        self.restarts += 1
        self._start()
        return [("timeout", [])]

    def verify(self, item, prog, k=K_FACTS, seed=0):
        return verify(item, prog, k=k, seed=seed, runner=self)

    def close(self):
        try:
            self.conn.send(None)
        except (BrokenPipeError, OSError):
            pass
        self.proc.join(5)
        if self.proc.is_alive():
            self.proc.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def verify(item, prog, k=K_FACTS, seed=0, time_limit=None, runner=None):
    """-> {'accept': bool, 'reason': class or '', 'engine': version, 'checked': fact sets checked}"""
    eng = check_engine()
    r = text_screen(prog)
    if r is None:
        r = ast_screen(prog, gold_constants(item["G"]), input_predicates(item))
    if r is not None:
        return {"accept": False, "reason": r, "engine": eng, "checked": 0}
    rnd = random.Random(f"s2-diff:{item['id']}:{seed}")  # s2_score.semantic's tag: identical fact sets for CT S2 items
    gen = s2_score.random_facts if isinstance(item.get("rules"), dict) and "src" in item["rules"] else signature_facts
    sets = [item["facts_prog"]] + [gen(rnd, item) for _ in range(k)]
    return _decide(item, prog, sets, eng, time_limit, runner=runner)


def _decide(item, prog, sets, eng, time_limit, item_first=True, runner=None):
    gold = [(st, ans) for st, ans in _gold(item, sets)]
    if item_first and gold[0][1] != [item["answer"]]:
        raise VerifierError(f"gold program of {item['id']} does not give the stored answer")
    progs = [prog + "\n" + f for f in sets]
    got = runner.run(progs, [g[1] for g in gold]) if runner is not None else run_isolated(progs, time_limit=time_limit)
    for i, (st, ans) in enumerate(got):
        where = "item facts" if (i == 0 and item_first) else f"fact set {i if item_first else i + 1}"
        if st != "ok":
            return {"accept": False, "reason": f"{st} on {where}", "engine": eng, "checked": i + 1}
        if ans != gold[i][1]:
            return {"accept": False, "reason": f"answer set differs on {where}", "engine": eng, "checked": i + 1}
    if len(got) != len(sets):
        return {"accept": False, "reason": "incomplete run", "engine": eng, "checked": len(got)}  # never reached: a child stops only at a failure
    return {"accept": True, "reason": "", "engine": eng, "checked": len(sets)}


def signature_facts(rnd, item, lo=10, hi=40):
    """random facts over the predicate signatures and entities of the item's own facts (items without rules.src, e.g. the
    from-scratch CT S1A family); the gold program's constants are always among the entities"""
    sig = sorted({(m.group(1), m.group(2).count(",") + 1) for m in re.finditer(r"^([a-z]\w*)\(([^()]*)\)", item["facts_prog"], re.M)})
    ents = sorted(set(re.findall(r"\b(e\d+)\b", item["facts_prog"])) | gold_constants(item["G"]))
    out = set()
    for _ in range(rnd.randint(lo, hi)):
        name, ar = rnd.choice(sig)
        out.add(f"{name}({','.join(rnd.choice(ents) for _ in range(ar))})")
    return "".join(f + ".\n" for f in sorted(out))


def dense_facts(rnd, item):
    """the audit's generator: other density and more unary facts than s2_score.random_facts, same predicates and entities"""
    if not (isinstance(item.get("rules"), dict) and "src" in item["rules"]):
        return signature_facts(rnd, item, 40, 140)
    ents = [f"e{i}" for i in range(1, 13)]
    out = set()
    for _ in range(rnd.randint(40, 120)):
        out.add(f"p{rnd.randint(1, 6)}({rnd.choice(ents)},{rnd.choice(ents)})")
    for _ in range(rnd.randint(6, 30)):
        out.add(f"q{rnd.randint(1, 3)}({rnd.choice(ents)})")
    return "".join(f + ".\n" for f in sorted(out))


INFORMATIVE_MIN = 40  # PREREG_CT_EI_A_AMEND1 (draft): fact sets on which the gold program answers something
INFORMATIVE_TRIES = 400


def informative_sets(item, n=INFORMATIVE_MIN, tag="ct-ei:v2", tries=INFORMATIVE_TRIES):
    """dense random fact sets (dense_facts) on which the gold program has a NON-EMPTY answer set, drawn with a seeded generator
    until n are found or `tries` draws are spent; -> list of fact sets (may be shorter than n)"""
    rnd = random.Random(f"{tag}:{item['id']}")
    out = []
    for _ in range(tries):
        f = dense_facts(rnd, item)
        st, ans = _solve_one(item["G"] + "\n" + f)
        if st == "ok" and ans:
            out.append(f)
            if len(out) >= n:
                break
    return out


def verify_informative(item, prog, n=INFORMATIVE_MIN, tag="ct-ei:v2", runner=None, time_limit=None, sets_cache=None):
    """verify() with an informativeness floor (draft amendment): the item's own facts plus n dense fact sets on which the gold
    program answers something. Fewer than n such sets within INFORMATIVE_TRIES draws -> refused ("uninformative item"), never
    accepted. Same screens, same comparison and refusal classes as verify()."""
    eng = check_engine()
    r = text_screen(prog)
    if r is None:
        r = ast_screen(prog, gold_constants(item["G"]), input_predicates(item))
    if r is not None:
        return {"accept": False, "reason": r, "engine": eng, "checked": 0}
    sets = sets_cache if sets_cache is not None else informative_sets(item, n, tag)
    if len(sets) < n:
        return {"accept": False, "reason": f"uninformative item ({len(sets)} of {n} informative fact sets)", "engine": eng, "checked": 0}
    return _decide(item, prog, [item["facts_prog"]] + sets[:n], eng, time_limit, runner=runner)


AUDIT2_SETS, AUDIT2_TRIES, SENS_TRIES = 200, 1200, 300


def gold_rules(gold):
    return [ln.strip() for ln in gold.splitlines() if ":-" in ln and not ln.strip().startswith("#")]


def answer_relevant(gold):
    """indices of gold rules whose head the answer depends on (static dependency graph from answer/1)"""
    rules = gold_rules(gold)
    head = [re.match(r"\s*([a-z]\w*)", r).group(1) for r in rules]
    body = [set(re.findall(r"\b([a-z]\w*)\(", r.split(":-", 1)[1])) for r in rules]
    need, todo = set(), ["answer"]
    while todo:
        h = todo.pop()
        if h in need:
            continue
        need.add(h)
        for i, hh in enumerate(head):
            if hh == h:
                todo += list(body[i])
    return [i for i, hh in enumerate(head) if hh in need]


def sensitivity_sets(item, tag="ct-ei:sens", tries=SENS_TRIES):
    """for every answer-relevant gold rule, a dense fact set on which deleting that rule changes gold's answer set (searched
    with a seeded generator); -> ({rule index: fact set}, [answer-relevant rule indices without such a set])"""
    rules = gold_rules(item["G"])
    rest = [ln for ln in item["G"].splitlines() if ln.strip() and ln.strip() not in rules]
    pending = set(answer_relevant(item["G"]))
    found = {}
    rnd = random.Random(f"{tag}:{item['id']}")
    for _ in range(tries):
        if not pending:
            break
        f = dense_facts(rnd, item)
        g = _solve_one(item["G"] + "\n" + f)
        for i in sorted(pending):
            gi = _solve_one("\n".join(rules[:i] + rules[i + 1:] + rest) + "\n" + f)
            if gi != g:
                found[i] = f
                pending.discard(i)
    return found, sorted(pending)


def audit2_sets(item):
    """Amendment 1's audit: 200 informative dense sets (own tag) plus the per-rule sensitivity sets"""
    inf = informative_sets(item, AUDIT2_SETS, "ct-ei:audit2", AUDIT2_TRIES)
    sens, missing = sensitivity_sets(item)
    return inf + [sens[i] for i in sorted(sens)], {"informative": len(inf), "sensitivity": len(sens), "rules_without_sensitivity": missing}


def audit2(item, prog, sets=None, runner=None):
    eng = check_engine()
    sets = sets if sets is not None else audit2_sets(item)[0]
    return _decide(item, prog, sets, eng, max(TIME_LIMIT_S, len(sets) / 2), item_first=False, runner=runner)


def audit(item, prog, k=AUDIT_FACTS, time_limit=None):
    """independent stricter check of an ACCEPTED program (invalidity rule): k dense fact sets, another seed tag"""
    eng = check_engine()
    rnd = random.Random(f"ct-ei:audit:{item['id']}")
    sets = [dense_facts(rnd, item) for _ in range(k)]
    return _decide(item, prog, sets, eng, time_limit if time_limit is not None else max(TIME_LIMIT_S, k / 2), item_first=False)
