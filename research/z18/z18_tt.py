"""Z18 Gate 0 G0-PQ (PREREG_Z18.md §7): an independent evaluator for the same logic, without clingo and without z18_fol.

It shares no code with z18_fol.py: its own lexer (whole atoms by one regular expression), its own parser (shunting-yard with prefix
operators), its own domain rule (written from the prereg text, not from z18_fol), and a backtracking search with three-valued
(Kleene) evaluation instead of ASP. test_z18.py checks that neither module imports the other.

Semantics, from PREREG §6 (the specification both codes implement):
- binding, strongest first: ¬ and quantifiers (prefix), ∧, ∨, ⊕, → (right-associative), ↔ (right-associative); a quantifier reaches as
  far right as possible;
- a name bound by an enclosing quantifier is a variable, every other name a constant; names are compared after lower-casing;
- domain D: the constants of premises and conclusion, plus one fresh element per premise quantifier that may need a witness (∃ under
  positive, ∀ under negative polarity, both under ↔ and ⊕) and per quantifier of the conclusion; at least one element;
- label: no model of premises with the conclusion false -> True; none with it true -> False; neither -> inconsistent; else Uncertain.
This evaluator does not implement plural merging or the too_big limits; G0-PQ problems need neither.
"""
import re

ATOM = re.compile(r"\s*([A-Za-z0-9_][A-Za-z0-9_+.'\-]*)\s*(?:\(([^()]*)\))?")
PREFIX = {"¬": 9, "∀": 0, "∃": 0}
BINARY = {"∧": (5, "left"), "∨": (4, "left"), "⊕": (3, "left"), "→": (2, "right"), "↔": (1, "right")}


class TTError(Exception):
    pass


def lex(text):
    items, i = [], 0
    while i < len(text):
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c in "()":
            items.append(c)
            i += 1
            continue
        if c in BINARY:
            items.append(("bin", c))
            i += 1
            continue
        if c == "¬":
            items.append(("pre", "¬", None))
            i += 1
            continue
        if c in "∀∃":
            m = ATOM.match(text, i + 1)
            if not m or m.group(2) is not None:
                raise TTError("quantifier without a variable")
            items.append(("pre", c, m.group(1).lower()))
            i = m.end()
            continue
        m = ATOM.match(text, i)
        if not m:
            raise TTError(f"bad character {c!r}")
        args = () if m.group(2) is None else tuple(a.strip().lower() for a in m.group(2).split(","))
        if any(not a for a in args):
            raise TTError("empty argument")
        items.append(("atom", m.group(1).lower(), args))
        i = m.end()
    return items


def to_tree(text):
    """Shunting-yard into a tree of tuples: ('P', name, args) | ('¬', t) | ('∀'/'∃', var, t) | (op, l, r)."""
    out, stack = [], []

    def reduce_top():
        top = stack.pop()
        if top[0] == "pre":
            if not out:
                raise TTError("operator without operand")
            arg = out.pop()
            out.append(("¬", arg) if top[1] == "¬" else (top[1], top[2], arg))
        else:
            if len(out) < 2:
                raise TTError("operator without operands")
            r, l_ = out.pop(), out.pop()
            out.append((top[1], l_, r))
    for item in lex(text):
        if item == "(":
            stack.append(item)
        elif item == ")":
            while stack and stack[-1] != "(":
                reduce_top()
            if not stack:
                raise TTError("unbalanced )")
            stack.pop()
        elif item[0] == "atom":
            out.append(("P", item[1], item[2]))
        elif item[0] == "pre":
            stack.append(item)
        else:
            prec, assoc = BINARY[item[1]]
            while stack and stack[-1] != "(":
                top = stack[-1]
                tprec = PREFIX[top[1]] if top[0] == "pre" else BINARY[top[1]][0]
                if tprec > prec or (tprec == prec and assoc == "left" and top[0] == "bin"):
                    reduce_top()
                else:
                    break
            stack.append(item)
    while stack:
        if stack[-1] == "(":
            raise TTError("unbalanced (")
        reduce_top()
    if len(out) != 1:
        raise TTError("not one formula")
    return out[0]


def free_constants(t, bound=frozenset()):
    k = t[0]
    if k == "P":
        found = set()
        for a in t[2]:
            if a in bound:
                continue
            if a in set("uvwxyz"):
                raise TTError(f"unbound variable {a}")
            found.add(a)
        return found
    if k in ("∀", "∃"):
        return free_constants(t[2], bound | {t[1]})
    if k == "¬":
        return free_constants(t[1], bound)
    return free_constants(t[1], bound) | free_constants(t[2], bound)


def count_witnesses(t, positive, negative):
    k = t[0]
    if k == "P":
        return 0
    if k == "¬":
        return count_witnesses(t[1], negative, positive)
    if k in ("∀", "∃"):
        own = 1 if (k == "∃" and positive) or (k == "∀" and negative) else 0
        return own + count_witnesses(t[2], positive, negative)
    if k == "→":
        return count_witnesses(t[1], negative, positive) + count_witnesses(t[2], positive, negative)
    if k in ("∧", "∨"):
        return count_witnesses(t[1], positive, negative) + count_witnesses(t[2], positive, negative)
    either = positive or negative
    return count_witnesses(t[1], either, either) + count_witnesses(t[2], either, either)


def count_quantifiers(t):
    k = t[0]
    if k == "P":
        return 0
    if k in ("∀", "∃"):
        return 1 + count_quantifiers(t[2])
    if k == "¬":
        return count_quantifiers(t[1])
    return count_quantifiers(t[1]) + count_quantifiers(t[2])


def kleene(t, env, val, dom):
    """Three-valued value of t under the partial assignment val (dict ground atom -> bool): True, False or None (open)."""
    k = t[0]
    if k == "P":
        return val.get((t[1], tuple(env.get(a, a) for a in t[2])))
    if k == "¬":
        v = kleene(t[1], env, val, dom)
        return None if v is None else not v
    if k in ("∀", "∃"):
        want = k == "∃"   # an ∃ is decided by one True, an ∀ by one False
        open_ = False
        for d in dom:
            v = kleene(t[2], {**env, t[1]: d}, val, dom)
            if v is want:
                return want
            open_ |= v is None
        return None if open_ else not want
    a = kleene(t[1], env, val, dom)
    if k == "∧":
        if a is False:
            return False
        b = kleene(t[2], env, val, dom)
        return False if b is False else (True if a and b else None)
    if k == "∨":
        if a is True:
            return True
        b = kleene(t[2], env, val, dom)
        return True if b is True else (False if a is False and b is False else None)
    if k == "→":
        if a is False:
            return True
        b = kleene(t[2], env, val, dom)
        return True if b is True else (False if a is True and b is False else None)
    b = kleene(t[2], env, val, dom)
    if a is None or b is None:
        return None
    return (a != b) if k == "⊕" else (a == b)


def ground_atoms(t, env, dom, acc):
    k = t[0]
    if k == "P":
        acc.setdefault((t[1], tuple(env.get(a, a) for a in t[2])), None)
    elif k in ("∀", "∃"):
        for d in dom:
            ground_atoms(t[2], {**env, t[1]: d}, dom, acc)
    elif k == "¬":
        ground_atoms(t[1], env, dom, acc)
    else:
        ground_atoms(t[1], env, dom, acc)
        ground_atoms(t[2], env, dom, acc)
    return acc


def has_model(constraints, dom, atoms):
    """Backtracking over the atoms in order; a branch dies when a constraint is already False, succeeds when all are True."""
    val = {}

    def search(i):
        values = [kleene(c, {}, val, dom) for c in constraints]
        if any(v is False for v in values):
            return False
        if all(v is True for v in values):
            return True
        if i == len(atoms):
            return False   # cannot happen: with every atom set each value is True or False
        for choice in (True, False):
            val[atoms[i]] = choice
            if search(i + 1):
                return True
        del val[atoms[i]]
        return False
    return search(0)


def label(premise_lines, conclusion_line):
    """-> 'True' | 'False' | 'Uncertain' | 'inconsistent'; raises TTError on a line it cannot read."""
    prem = [to_tree(x) for x in premise_lines]
    concl = to_tree(conclusion_line)
    consts = set()
    for t in prem + [concl]:
        consts |= free_constants(t)
    fresh = sum(count_witnesses(t, True, False) for t in prem) + count_quantifiers(concl)
    if not consts and not fresh:
        fresh = 1
    dom = sorted(consts) + [f"@{i}" for i in range(fresh)]
    atoms = {}
    for t in prem + [concl]:
        ground_atoms(t, {}, dom, atoms)
    order = list(atoms)
    with_false = has_model(prem + [("¬", concl)], dom, order)
    with_true = has_model(prem + [concl], dom, order)
    if not with_false and not with_true:
        return "inconsistent"
    if not with_false:
        return "True"
    if not with_true:
        return "False"
    return "Uncertain"
