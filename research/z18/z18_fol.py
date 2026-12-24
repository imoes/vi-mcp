"""Z18 (PREREG_Z18.md §6): first-order logic lines -> a label, decided by clingo. No model is involved.

One syntax, the Unicode one of FOLIO and ProverGen: ∀x ∃x ¬ ∧ ∨ ⊕ → ↔, parentheses, atoms p(a) / p(a, b) / p.
Binding, strongest first: ¬ and quantifiers, ∧, ∨, ⊕, → (right-associative), ↔. A quantifier's scope reaches as far right as possible
(to the closing parenthesis of its group or the end of the line). A name bound by an enclosing quantifier is a variable; every other
name is a constant. A free name of one of the letters u-z is the class unparsed (an unbound variable).

Pipeline per problem (premise lines, conclusion line):
  parse -> names canonical (lower snake case) -> plural merge (p and p+"s"/p+"es" of the same arity in one problem become p)
  -> domain D = constants of premises and conclusion + one fresh constant per quantifier that may need a witness
  -> ground over D -> Tseitin-style ASP for clingo: a choice rule over the ground atoms (open world, classical truth values),
     one auxiliary atom per compound subformula, each premise a constraint
  -> two solver calls: a model with the conclusion false? a model with the conclusion true?
Label: neither -> inconsistent (a failure class); no model with it false -> True; no model with it true -> False; else Uncertain.
Failure classes (all count as wrong in the scorer): unparsed, unnormalized, too_big, inconsistent, timeout (runaway is assigned by
the inference step, before this module).

This file must not import z18_tt (the independent evaluator of Gate 0 G0-PQ); test_z18.py checks both directions.
"""
import re

import clingo

MAX_FRESH = 4            # PREREG §6.2: more fresh constants than this is too_big
MAX_GROUND_NODES = 200_000   # PREREG §6.2 (revision 2): a ground formula graph larger than this is too_big
SOLVER_SECONDS = 10.0    # PREREG §6.5: per solver call; exceeding it is timeout
VARIABLE_LETTERS = set("uvwxyz")
FAILURES = ("runaway", "unparsed", "unnormalized", "too_big", "inconsistent", "timeout")
LABELS = ("True", "False", "Uncertain")


class Failure(Exception):
    """A named failure class with a reason; the class is one of FAILURES."""

    def __init__(self, cls, reason=""):
        super().__init__(f"{cls}: {reason}")
        self.cls, self.reason = cls, reason


# ---------------------------------------------------------------------------------------------------------------------- parsing
SYMBOLS = {"∀": "ALL", "∃": "EX", "¬": "NOT", "∧": "AND", "∨": "OR", "⊕": "XOR", "→": "IMP", "↔": "IFF", "(": "(", ")": ")",
           ",": ","}
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_+.'\-]*")


def tokenize(text):
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c.isspace():
            i += 1
        elif c in SYMBOLS:
            out.append((SYMBOLS[c], c))
            i += 1
        else:
            m = NAME.match(text, i)
            if not m:
                raise Failure("unparsed", f"character {c!r}")
            out.append(("NAME", m.group()))
            i = m.end()
    return out


class _Parser:
    """Recursive descent, one function per binding level."""

    def __init__(self, tokens):
        self.t, self.i = tokens, 0

    def peek(self):
        return self.t[self.i][0] if self.i < len(self.t) else "END"

    def take(self, kind):
        if self.peek() != kind:
            raise Failure("unparsed", f"expected {kind}, found {self.peek()}")
        tok = self.t[self.i]
        self.i += 1
        return tok[1]

    def formula(self):
        return self.iff()

    def iff(self):
        left = self.imp()
        if self.peek() == "IFF":
            self.take("IFF")
            return ("iff", left, self.iff())
        return left

    def imp(self):
        left = self.xor()
        if self.peek() == "IMP":
            self.take("IMP")
            return ("imp", left, self.imp())
        return left

    def _left(self, kind, op, sub):
        node = sub()
        while self.peek() == kind:
            self.take(kind)
            node = (op, node, sub())
        return node

    def xor(self):
        return self._left("XOR", "xor", self.disj)

    def disj(self):
        return self._left("OR", "or", self.conj)

    def conj(self):
        return self._left("AND", "and", self.unary)

    def unary(self):
        k = self.peek()
        if k == "NOT":
            self.take("NOT")
            return ("not", self.unary())
        if k in ("ALL", "EX"):
            self.take(k)
            var = self.take("NAME")
            return ("all" if k == "ALL" else "ex", var, self.formula())
        if k == "(":
            self.take("(")
            node = self.formula()
            self.take(")")
            return node
        if k == "NAME":
            pred, args = self.take("NAME"), []
            if self.peek() == "(":
                self.take("(")
                args.append(self.take("NAME"))
                while self.peek() == ",":
                    self.take(",")
                    args.append(self.take("NAME"))
                self.take(")")
            return ("atom", pred, tuple(args))
        raise Failure("unparsed", f"unexpected {k}")


def _resolve(node, bound):
    """Mark atom arguments as ('v', name) or ('c', name); an unbound u-z letter is unparsed."""
    op = node[0]
    if op == "atom":
        args = []
        for a in node[2]:
            if a in bound:
                args.append(("v", a))
            elif a in VARIABLE_LETTERS:
                raise Failure("unparsed", f"unbound variable {a}")
            else:
                args.append(("c", a))
        return ("atom", node[1], tuple(args))
    if op in ("all", "ex"):
        return (op, node[1], _resolve(node[2], bound | {node[1]}))
    if op == "not":
        return ("not", _resolve(node[1], bound))
    return (op, _resolve(node[1], bound), _resolve(node[2], bound))


def parse(text):
    """One line -> AST. Raises Failure('unparsed')."""
    if not isinstance(text, str) or not text.strip():
        raise Failure("unparsed", "empty line")
    p = _Parser(tokenize(text))
    node = p.formula()
    if p.peek() != "END":
        raise Failure("unparsed", f"trailing {p.peek()}")
    return _resolve(node, frozenset())


# ---------------------------------------------------------------------------------------------------------------------- names
def canon(name):
    """Canonical name: '+' spelled 'plus', CamelCase split, lower case, every other character an underscore; leading digit gets 'n_'."""
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name.replace("+", "_plus_"))
    s = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    if not s:
        s = "n_"
    if s[0].isdigit():
        s = "n_" + s
    return s


def _map(node, fp=lambda p: p, fc=lambda c: c):
    op = node[0]
    if op == "atom":
        return ("atom", fp(node[1]), tuple((k, fc(v)) if k == "c" else (k, v) for k, v in node[2]))
    if op in ("all", "ex"):
        return (op, node[1], _map(node[2], fp, fc))
    if op == "not":
        return ("not", _map(node[1], fp, fc))
    return (op, _map(node[1], fp, fc), _map(node[2], fp, fc))


def canonical(node):
    return _map(node, canon, canon)


def predicates(node, acc=None):
    acc = set() if acc is None else acc
    op = node[0]
    if op == "atom":
        acc.add((node[1], len(node[2])))
    elif op in ("all", "ex"):
        predicates(node[2], acc)
    elif op == "not":
        predicates(node[1], acc)
    else:
        predicates(node[1], acc)
        predicates(node[2], acc)
    return acc


def plural_merge(nodes):
    """In one problem: if p and p+'s' (or p+'es') occur with the same arity, p+'s'/p+'es' becomes p. Returns (nodes, merges)."""
    preds = set()
    for n in nodes:
        predicates(n, preds)
    rename = {}
    for name, arity in preds:
        for suffix in ("es", "s"):
            if name.endswith(suffix) and (name[: -len(suffix)], arity) in preds and name[: -len(suffix)]:
                rename[name] = name[: -len(suffix)]
                break
    if not rename:
        return nodes, {}
    return [_map(n, lambda p: rename.get(p, p)) for n in nodes], rename


# ---------------------------------------------------------------------------------------------------------------------- printing
_PREC = {"iff": 1, "imp": 2, "xor": 3, "or": 4, "and": 5}
_SYM = {"iff": "↔", "imp": "→", "xor": "⊕", "or": "∨", "and": "∧"}


def to_text(node):
    """AST -> canonical text in the one syntax (minimal parentheses; a quantified operand is always parenthesized)."""
    op = node[0]
    if op == "atom":
        return node[1] + ("(" + ", ".join(v for _, v in node[2]) + ")" if node[2] else "")
    if op in ("all", "ex"):
        q, body = ("∀" if op == "all" else "∃") + node[1], node[2]
        if body[0] in ("all", "ex"):
            return q + " " + to_text(body)
        return q + " (" + to_text(body) + ")"
    if op == "not":
        inner = node[1]
        s = to_text(inner)
        return "¬" + (s if inner[0] in ("atom", "not") else "(" + s + ")")
    a, b, p = node[1], node[2], _PREC[op]

    def side(child, right):
        s = to_text(child)
        c = child[0]
        if c in ("all", "ex"):
            return "(" + s + ")"
        if c in _PREC:
            cp = _PREC[c]
            if cp < p or (cp == p and (op == "iff" or (op == "imp") != right)):
                return "(" + s + ")"
        return s
    return side(a, False) + " " + _SYM[op] + " " + side(b, True)


# ---------------------------------------------------------------------------------------------------------------------- normalizers
_PW_ATOM = re.compile(r'\("([^"]*)" "([^"]*)" "([^"]*)" "([+\-~])"\)')
_PW_VAR = ("someone", "something")


def pw_formula(rep):
    """A ProofWriter 'representation' (fact, rule or question) -> canonical text. '-' and '~' are both classical negation."""
    atoms = _PW_ATOM.findall(rep)
    if not atoms:
        raise Failure("unnormalized", "no ProofWriter atom")
    has_var = False

    def lit(s, v, o, pol):
        nonlocal has_var
        subj = "x" if s in _PW_VAR else canon(s)
        has_var |= s in _PW_VAR
        if v == "is":
            text = f"{canon(o)}({subj})"
        else:
            obj = "x" if o in _PW_VAR else canon(o)
            has_var |= o in _PW_VAR
            text = f"{canon(v)}({subj}, {obj})"
        return text if pol == "+" else "¬" + text
    if "->" not in rep:
        if len(atoms) != 1:
            raise Failure("unnormalized", "fact with several atoms")
        return lit(*atoms[0])
    lits = [lit(*a) for a in atoms]
    body = " ∧ ".join(lits[:-1]) + " → " + lits[-1]
    return f"∀x ({body})" if has_var else body


def folio_formula(text):
    """A FOLIO gold FOL string -> canonical text, or Failure('unnormalized')."""
    try:
        return to_text(canonical(parse(text.strip())))
    except Failure as e:
        raise Failure("unnormalized", e.reason) from None


# ---------------------------------------------------------------------------------------------------------------------- grounding
def constants(node, acc=None):
    acc = set() if acc is None else acc
    op = node[0]
    if op == "atom":
        acc.update(v for k, v in node[2] if k == "c")
    elif op in ("all", "ex"):
        constants(node[2], acc)
    elif op == "not":
        constants(node[1], acc)
    else:
        constants(node[1], acc)
        constants(node[2], acc)
    return acc


def witnesses(node, pos=True, neg=False):
    """Quantifiers that may need a witness: ∃ under positive, ∀ under negative polarity (↔ and ⊕ give both)."""
    op = node[0]
    if op == "atom":
        return 0
    if op == "not":
        return witnesses(node[1], neg, pos)
    if op in ("all", "ex"):
        need = (op == "ex" and pos) or (op == "all" and neg)
        return int(need) + witnesses(node[2], pos, neg)
    if op in ("and", "or"):
        return witnesses(node[1], pos, neg) + witnesses(node[2], pos, neg)
    if op == "imp":
        return witnesses(node[1], neg, pos) + witnesses(node[2], pos, neg)
    both = pos or neg
    return witnesses(node[1], both, both) + witnesses(node[2], both, both)


def quantifiers(node):
    op = node[0]
    if op == "atom":
        return 0
    if op in ("all", "ex"):
        return 1 + quantifiers(node[2])
    if op == "not":
        return quantifiers(node[1])
    return quantifiers(node[1]) + quantifiers(node[2])


def domain(premises, conclusion, extra=0):
    """D = constants + fresh: witness quantifiers of the premises + every quantifier of the conclusion (it is tested both ways)."""
    consts = set()
    for n in premises + [conclusion]:
        constants(n, consts)
    fresh = sum(witnesses(n) for n in premises) + quantifiers(conclusion)
    if fresh > MAX_FRESH:
        raise Failure("too_big", f"{fresh} fresh constants")
    if not consts and fresh == 0:
        fresh = 1
    return sorted(consts) + [f"#w{i}" for i in range(1, fresh + extra + 1)]


class Ground:
    """Hash-consed propositional graph. Node kinds: ('a', atom), ('not', n), ('and', ns), ('or', ns), ('xor', a, b), ('iff', a, b)."""

    def __init__(self):
        self.nodes, self.index, self.atoms = [], {}, {}

    def make(self, key):
        if key not in self.index:
            if len(self.nodes) >= MAX_GROUND_NODES:
                raise Failure("too_big", "ground graph")
            self.index[key] = len(self.nodes)
            self.nodes.append(key)
        return self.index[key]

    def atom(self, pred, args):
        a = (pred, args)
        if a not in self.atoms:
            self.atoms[a] = len(self.atoms) + 1
        return self.make(("a", self.atoms[a]))

    def build(self, node, env, dom):
        op = node[0]
        if op == "atom":
            return self.atom(node[1], tuple(env[v] if k == "v" else v for k, v in node[2]))
        if op == "not":
            return self.make(("not", self.build(node[1], env, dom)))
        if op in ("all", "ex"):
            kids = tuple(self.build(node[2], {**env, node[1]: d}, dom) for d in dom)
            return self.make(("and" if op == "all" else "or", kids))
        a, b = self.build(node[1], env, dom), self.build(node[2], env, dom)
        if op == "and":
            return self.make(("and", (a, b)))
        if op == "or":
            return self.make(("or", (a, b)))
        if op == "imp":
            return self.make(("or", (self.make(("not", a)), b)))
        return self.make((op, a, b))


def asp_program(g, premise_roots, conclusion_root):
    """The ASP text: choice over atoms, one rule set per compound node, a constraint per premise, the conclusion by external q."""
    def lit(n):
        k = g.nodes[n]
        return f"a({k[1]})" if k[0] == "a" else f"t({n})"
    lines = [f"{{ a(1..{len(g.atoms)}) }}." if g.atoms else ""]
    for n, k in enumerate(g.nodes):
        kind = k[0]
        if kind == "a":
            continue
        if kind == "not":
            lines.append(f"t({n}) :- not {lit(k[1])}.")
        elif kind == "and":
            lines.append(f"t({n}) :- " + ", ".join(lit(c) for c in k[1]) + ".")
        elif kind == "or":
            lines.extend(f"t({n}) :- {lit(c)}." for c in k[1])
        elif kind == "xor":
            a, b = lit(k[1]), lit(k[2])
            lines += [f"t({n}) :- {a}, not {b}.", f"t({n}) :- not {a}, {b}."]
        elif kind == "iff":
            a, b = lit(k[1]), lit(k[2])
            lines += [f"t({n}) :- {a}, {b}.", f"t({n}) :- not {a}, not {b}."]
    lines += [f":- not {lit(r)}." for r in premise_roots]
    c = lit(conclusion_root)
    lines += ["#external q.", f":- q, {c}.", f":- not q, not {c}."]
    lines.append("#show.")
    return "\n".join(x for x in lines if x)


def _solve(ctl, value):
    ctl.assign_external(clingo.Function("q"), value)
    with ctl.solve(async_=True) as h:
        if not h.wait(SOLVER_SECONDS):
            h.cancel()
            raise Failure("timeout", "solver call")
        return h.get().satisfiable


def decide_ast(premises, conclusion, extra=0):
    """Parsed premises + conclusion -> 'True' | 'False' | 'Uncertain', or Failure."""
    nodes, _ = plural_merge([canonical(n) for n in premises] + [canonical(conclusion)])
    prem, concl = nodes[:-1], nodes[-1]
    dom = domain(prem, concl, extra)
    g = Ground()
    roots = [g.build(n, {}, dom) for n in prem]
    croot = g.build(concl, {}, dom)
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], asp_program(g, roots, croot))
    ctl.ground([("base", [])])
    can_false = _solve(ctl, True)    # q true: the conclusion must be false
    can_true = _solve(ctl, False)    # q false: the conclusion must be true
    if not can_false and not can_true:
        raise Failure("inconsistent", "premises have no model")
    if not can_false:
        return "True"
    if not can_true:
        return "False"
    return "Uncertain"


def decide(premise_lines, conclusion_line, extra=0):
    """Text lines -> {'label': ..., 'failure': None} or {'label': None, 'failure': class, 'reason': ...}."""
    try:
        prem = [parse(x) for x in premise_lines]
        concl = parse(conclusion_line)
        return {"label": decide_ast(prem, concl, extra), "failure": None}
    except Failure as e:
        return {"label": None, "failure": e.cls, "reason": e.reason}


def consistent(premise_lines):
    """Gate 0 G0-FO (revision 2): do the premises parse, ground and have a model? -> {'ok': bool, 'failure': class or None}."""
    try:
        prem = [parse(x) for x in premise_lines]
        nodes, _ = plural_merge([canonical(n) for n in prem])
        top = ("atom", "z18_true", ())
        dom = domain(nodes, top)
        g = Ground()
        roots = [g.build(n, {}, dom) for n in nodes]
        croot = g.build(top, {}, dom)
        ctl = clingo.Control(["--warn=none"])
        ctl.add("base", [], asp_program(g, roots, croot))
        ctl.ground([("base", [])])
        if not (_solve(ctl, True) or _solve(ctl, False)):
            raise Failure("inconsistent", "premises have no model")
        return {"ok": True, "failure": None}
    except Failure as e:
        return {"ok": False, "failure": e.cls, "reason": e.reason}
