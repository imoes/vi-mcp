"""Z18 A1: a code-only normaliser for argument decomposition, applied per item to canonical ASTs of z18_fol. No model.

Two steps, in this order, on all lines of one item (premises and conclusion) together:
  fold  - an atom p(t, c) with exactly two arguments, whose second argument is a constant c that never occurs as the first argument
          of any atom nor as the argument of a one-place atom in the item, becomes the one-place atom p_c(t).
          ("embrace(addilynn, challenges)" -> "embrace_challenges(addilynn)"; "has(x, strong_motivation)" -> "has_strong_motivation(x)")
  stem  - every predicate name is split at "_" and each token longer than 3 characters that ends in "s" but not "ss" loses that
          "s" ("embraces_challenges" -> "embrace_challenge").
The same function is applied to the reader's lines and to the gold lines. The frozen z18_fol is used unchanged afterwards.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F     # noqa: E402

VERSION = "z18a-norm-1"


def _atoms(node, acc):
    op = node[0]
    if op == "atom":
        acc.append(node)
    elif op in ("all", "ex"):
        _atoms(node[2], acc)
    elif op == "not":
        _atoms(node[1], acc)
    else:
        _atoms(node[1], acc)
        _atoms(node[2], acc)
    return acc


def subjects(nodes):
    """Constants that occur as the first argument of an atom or as the argument of a one-place atom."""
    out = set()
    for n in nodes:
        for a in _atoms(n, []):
            if a[2] and a[2][0][0] == "c":
                out.add(a[2][0][1])
    return out


def stem_token(tok):
    return tok[:-1] if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss") else tok


def stem_name(name):
    return "_".join(stem_token(t) for t in name.split("_"))


def _rewrite(node, subj, stats):
    op = node[0]
    if op == "atom":
        name, args = node[1], node[2]
        if len(args) == 2 and args[1][0] == "c" and args[1][1] not in subj:
            stats["folded"] += 1
            name, args = f"{name}_{args[1][1]}", (args[0],)
        new = stem_name(name)
        stats["stemmed"] += new != name
        return ("atom", new, args)
    if op in ("all", "ex"):
        return (op, node[1], _rewrite(node[2], subj, stats))
    if op == "not":
        return ("not", _rewrite(node[1], subj, stats))
    return (op, _rewrite(node[1], subj, stats), _rewrite(node[2], subj, stats))


def normalise(nodes):
    """Canonical ASTs of one item -> (normalised ASTs, {'folded': n, 'stemmed': n, 'changed': bool})."""
    subj = subjects(nodes)
    stats = {"folded": 0, "stemmed": 0}
    out = [_rewrite(n, subj, stats) for n in nodes]
    stats["changed"] = out != list(nodes)
    return out, stats


def decide_lines(lines, norm=True):
    """Text lines (premises..., conclusion) -> ({'label', 'failure'}, stats). Parsing as the Z18 scorer (z18_fol.parse)."""
    try:
        nodes = [F.canonical(F.parse(x)) for x in lines]
    except F.Failure as e:
        return {"label": None, "failure": e.cls}, {"folded": 0, "stemmed": 0, "changed": False}
    stats = {"folded": 0, "stemmed": 0, "changed": False}
    if norm:
        nodes, stats = normalise(nodes)
    try:
        return {"label": F.decide_ast(nodes[:-1], nodes[-1]), "failure": None}, stats
    except F.Failure as e:
        return {"label": None, "failure": e.cls}, stats


# ---------------------------------------------------------------------------------------------------------------- variants V1-V3
# Z18A_DEV_PROTOCOL.md (95020daf): only these three may be tried.
SKIP = frozenset("is are be been being was were has have had do does did can could will would a an the not".split())


def head_name(name):
    toks = stem_name(name).split("_")
    for t in toks:
        if t not in SKIP:
            return t
    return toks[-1]


def _map_atoms(node, fn):
    op = node[0]
    if op == "atom":
        return fn(node)
    if op in ("all", "ex"):
        return (op, node[1], _map_atoms(node[2], fn))
    if op == "not":
        return ("not", _map_atoms(node[1], fn))
    return (op, _map_atoms(node[1], fn), _map_atoms(node[2], fn))


def v1(nodes):
    """Fold as in v1, then every predicate name -> its first stemmed non-auxiliary token."""
    subj = subjects(nodes)

    def fn(a):
        name, args = a[1], a[2]
        if len(args) == 2 and args[1][0] == "c" and args[1][1] not in subj:
            name, args = f"{name}_{args[1][1]}", (args[0],)
        return ("atom", head_name(name), args)
    return [_map_atoms(n, fn) for n in nodes]


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _consts_count(nodes):
    from collections import Counter
    c = Counter()
    for n in nodes:
        for a in _atoms(n, []):
            for k, v in a[2]:
                if k == "c":
                    c[v] += 1
    return c


def _subst(node, var, const):
    op = node[0]
    if op == "atom":
        return ("atom", node[1], tuple(("c", const) if (k == "v" and v == var) else (k, v) for k, v in node[2]))
    if op in ("all", "ex"):
        return node if node[1] == var else (op, node[1], _subst(node[2], var, const))
    if op == "not":
        return ("not", _subst(node[1], var, const))
    return (op, _subst(node[1], var, const), _subst(node[2], var, const))


def _restore(node, consts):
    """(i): ∀x (p(x) → φ) with p one-place and stem(p) within distance 2 of a stemmed item constant -> φ[x := c]."""
    if node[0] != "all" or node[2][0] != "imp":
        return node
    var, ante, body = node[1], node[2][1], node[2][2]
    if ante[0] != "atom" or ante[2] != (("v", var),):
        return node
    sp = stem_name(ante[1])
    cands = sorted((levenshtein(sp, stem_name(c)), c) for c in consts)
    cands = [x for x in cands if x[0] <= 2]
    if not cands:
        return node
    return _subst(body, var, cands[0][1])


def v2(nodes):
    """(i) fact restoration, then (ii) each constant -> the most frequent item constant within distance 2 (never a less frequent one)."""
    consts = set(_consts_count(nodes))
    nodes = [_restore(n, consts) for n in nodes]
    freq = _consts_count(nodes)
    snap = {}
    for k in freq:
        near = [c for c in freq if levenshtein(stem_name(k), stem_name(c)) <= 2]
        best = min(near, key=lambda c: (-freq[c], c))
        if best != k and freq[best] >= freq[k]:
            snap[k] = best

    def fn(a):
        return ("atom", a[1], tuple(("c", snap.get(v, v)) if k == "c" else (k, v) for k, v in a[2]))
    return [_map_atoms(n, fn) for n in nodes]


def v3(nodes):
    return v2(v1(nodes))


VARIANTS = {"V1": v1, "V2": v2, "V3": v3}
