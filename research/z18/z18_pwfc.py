"""Z18 (PREREG_Z18.md §7, revision 2): directional forward chaining, the label function of ProofWriter's gold labels.

SECONDARY and for T-PW only (the coordinator's ruling): it is never applied to ProntoQA, ProverQA or FOLIO, and it decides nothing.
It reads the reader's FOL lines with z18_fol's parser and accepts only ProofWriter's shapes:
  a ground literal                      p(a) | ¬p(a) | r(a, b) | ¬r(a, b)
  a rule                                [∀x] (L1 ∧ ... ∧ Lk → L)  with literals over constants and the one variable
Rules fire forward only (no contraposition) until nothing new is derived. Label of the statement literal S: S derived -> True; its
complement derived -> False; else Uncertain. Any other shape is the named class 'unsupported' (counted wrong).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F  # noqa: E402


class Unsupported(Exception):
    pass


def _literal(node):
    neg = node[0] == "not"
    atom = node[1] if neg else node
    if atom[0] != "atom":
        raise Unsupported("not a literal")
    return (F.canon(atom[1]), tuple((k, F.canon(v)) if k == "c" else (k, v) for k, v in atom[2]), neg)


def _conjuncts(node):
    if node[0] == "and":
        return _conjuncts(node[1]) + _conjuncts(node[2])
    return [_literal(node)]


def read(node):
    """-> ('fact', literal) or ('rule', variable or None, [body literals], head literal)."""
    var = None
    if node[0] == "all":
        var, node = node[1], node[2]
    if node[0] == "imp":
        return ("rule", var, _conjuncts(node[1]), _literal(node[2]))
    if var is not None:
        raise Unsupported("quantified non-rule")
    lit = _literal(node)
    if any(k == "v" for k, _ in lit[1]):
        raise Unsupported("variable in a fact")
    return ("fact", lit)


def _ground(lit, value):
    return (lit[0], tuple(value if k == "v" else v for k, v in lit[1]), lit[2])


def label(premise_lines, statement_line):
    """-> {'label': 'True'|'False'|'Uncertain', 'failure': None} or {'label': None, 'failure': 'unparsed'|'unsupported'}."""
    try:
        facts, rules, entities = set(), [], set()
        for line in premise_lines:
            item = read(F.parse(line))
            if item[0] == "fact":
                lit = _ground(item[1], None)
                facts.add(lit)
                entities.update(lit[1])
            else:
                rules.append(item)
                for lit in item[2] + [item[3]]:
                    entities.update(v for k, v in lit[1] if k == "c")
        stmt = read(F.parse(statement_line))
        if stmt[0] != "fact":
            raise Unsupported("statement is not a literal")
        goal = _ground(stmt[1], None)
        changed = True
        while changed:
            changed = False
            for _, var, body, head in rules:
                for e in (sorted(entities) if var is not None else [None]):
                    if all(_ground(b, e) in facts for b in body):
                        h = _ground(head, e)
                        if h not in facts:
                            facts.add(h)
                            changed = True
        if goal in facts:
            return {"label": "True", "failure": None}
        if (goal[0], goal[1], not goal[2]) in facts:
            return {"label": "False", "failure": None}
        return {"label": "Uncertain", "failure": None}
    except F.Failure as e:
        return {"label": None, "failure": e.cls}
    except Unsupported:
        return {"label": None, "failure": "unsupported"}
