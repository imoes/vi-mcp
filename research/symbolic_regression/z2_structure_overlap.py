"""Structure overlap of blind task sets: which REFERENCE programs are equal up to renaming (strand 72, 2027-01-02, post hoc).

Two references are equal when a bijection of predicates (keeping arity and role: answer, helper = derived but not an answer, input),
a bijection of constants, and per rule a renaming of variables make their rule multisets identical. Rule order and the order of body
literals do not matter; the argument order of the symmetric comparisons != and == does not matter.

The parser is strict: a literal it does not understand stops the run (nothing is skipped silently).

usage: z2_structure_overlap.py NEW_TASKS_PY OLD_TASKS_PY [OLD_TASKS_PY ...] [--controls]
  prints: parse counts, distinct structures inside NEW, and every NEW task equal to a task of an OLD file (name = name, file index)
Load only task files you trust: they are imported as Python.
"""
import importlib.util
import itertools
import re
import sys

ATOM = re.compile(r"^([a-z][a-z0-9_]*)\((.*)\)$")
CMP = re.compile(r"^\(\s*([A-Za-z0-9_]+)\s*(!=|==|<|>|<=|>=)\s*([A-Za-z0-9_]+)\s*\)$")
SYMMETRIC = {"!=", "=="}


def load(path):
    spec = importlib.util.spec_from_file_location("tasks_" + str(abs(hash(path))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TASKS


def term(t):
    t = t.strip()
    if not re.fullmatch(r"[A-Za-z0-9_]+", t):
        raise ValueError(f"term {t!r}")
    return ("v", t) if t[0].isupper() else ("c", t)


def literal(s):
    s = s.strip()
    neg = s.startswith("~")
    if neg:
        s = s[1:].strip()
    m = CMP.match(s)
    if m:
        if neg:
            raise ValueError(f"negated comparison {s!r}")
        return ("cmp", m.group(2), (term(m.group(1)), term(m.group(3))))
    m = ATOM.match(s)
    if not m:
        raise ValueError(f"literal {s!r}")
    args = tuple(term(a) for a in m.group(2).split(",")) if m.group(2).strip() else ()
    return ("neg" if neg else "pos", m.group(1), args)


def parse(ref):
    rules = []
    for line in ref.strip().splitlines():
        if not line.strip():
            continue
        head, sep, body = line.partition("<=")
        if not sep:
            raise ValueError(f"rule {line!r}")
        h = literal(head)
        if h[0] != "pos":
            raise ValueError(f"head {head!r}")
        rules.append((h, tuple(literal(b) for b in body.split("&"))))
    return rules


def roles(task, rules):
    heads = {r[0][1] for r in rules}
    answers = set(task["answers"])
    preds = {}
    for h, body in rules:
        for lit in (h,) + body:
            if lit[0] == "cmp":
                continue
            role = "answer" if lit[1] in answers else ("helper" if lit[1] in heads else "input")
            preds[lit[1]] = (role, len(lit[2]))
    consts = sorted({a[1] for h, body in rules for lit in (h,) + body
                     for a in (lit[2] if lit[0] != "cmp" else lit[2]) if a[0] == "c"})
    return preds, consts


def canon_rule(rule, pmap, cmap):
    """canonical string of one rule under predicate/constant maps, minimal over literal orders and symmetric argument orders"""
    head, body = rule
    best = None
    variants = []
    for lit in body:
        if lit[0] == "cmp" and lit[1] in SYMMETRIC:
            variants.append([lit, ("cmp", lit[1], lit[2][::-1])])
        else:
            variants.append([lit])
    for choice in itertools.product(*variants):
        for perm in itertools.permutations(choice):
            names = {}

            def t(a):
                if a[0] == "c":
                    return "c" + str(cmap[a[1]])
                if a[1] not in names:
                    names[a[1]] = "V" + str(len(names))
                return names[a[1]]

            def lit_s(lit):
                if lit[0] == "cmp":
                    return f"({t(lit[2][0])}{lit[1]}{t(lit[2][1])})"
                return ("~" if lit[0] == "neg" else "") + pmap[lit[1]] + "(" + ",".join(t(a) for a in lit[2]) + ")"

            s = lit_s(head) + ":-" + "&".join(lit_s(x) for x in perm)
            if best is None or s < best:
                best = s
    return best


def shape(rules, preds):
    """renaming-invariant signature: each rule with predicates replaced by role/arity, sorted"""
    pmap = {p: f"{r[0]}{r[1]}" for p, r in preds.items()}
    cmap = {c: 0 for h, body in rules for lit in (h,) + body for a in (lit[2] if lit[0] != "cmp" else lit[2]) if a[0] == "c"
            for c in [a[1]]}
    return tuple(sorted(canon_rule(r, pmap, cmap) for r in rules))


def equal(a, b):
    (ra, pa, ca), (rb, pb, cb) = a, b
    if len(ra) != len(rb) or len(ca) != len(cb):
        return False
    groups = {}
    for p, r in pa.items():
        groups.setdefault(r, [[], []])[0].append(p)
    for p, r in pb.items():
        groups.setdefault(r, [[], []])[1].append(p)
    if any(len(x) != len(y) for x, y in groups.values()):
        return False
    keys = sorted(groups)
    target = sorted(canon_rule(r, {p: p for p in pb}, {c: i for i, c in enumerate(cb)}) for r in rb)
    per_group = [[dict(zip(groups[k][0], perm)) for perm in itertools.permutations(groups[k][1])] for k in keys]
    for cperm in itertools.permutations(range(len(cb))):
        cmap = {c: cperm[i] for i, c in enumerate(ca)}
        for maps in itertools.product(*per_group):
            pmap = {}
            for m in maps:
                pmap.update(m)
            if sorted(canon_rule(r, pmap, cmap) for r in ra) == target:
                return True
    return False


def prepare(tasks):
    out = {}
    for name, task in tasks.items():
        rules = parse(task["REFERENCE"])
        preds, consts = roles(task, rules)
        out[name] = (rules, preds, consts)
    return out


def main(new_path, old_paths):
    new = prepare(load(new_path))
    olds = [prepare(load(p)) for p in old_paths]
    print("parsed", len(new), "new;", ", ".join(str(len(o)) for o in olds), "old")
    sig = {n: shape(v[0], v[1]) for n, v in new.items()}
    classes = []
    for n in sorted(new):
        for cl in classes:
            if sig[cl[0]] == sig[n] and equal(new[cl[0]], new[n]):
                cl.append(n)
                break
        else:
            classes.append([n])
    print("distinct structures inside new:", len(classes), "of", len(new))
    for cl in classes:
        if len(cl) > 1:
            print("  equal inside new:", " = ".join(cl))
    hits = 0
    for n in sorted(new):
        matches = []
        for i, old in enumerate(olds):
            for m in sorted(old):
                if shape(old[m][0], old[m][1]) == sig[n] and equal(new[n], old[m]):
                    matches.append(f"{m} (old {i + 1})")
        if matches:
            hits += 1
            print(f"  {n} = " + ", ".join(matches))
    print("new tasks equal to an old one:", hits, "of", len(new))


def controls(new_path, old_paths):
    """self-match of every old task; renamed + reordered copies of new tasks must match; dropped-literal copies must not"""
    for p in old_paths:
        o = prepare(load(p))
        print("control self-match", sum(equal(o[n], o[n]) for n in o), "of", len(o))
    tasks = load(new_path)
    base = prepare(tasks)
    matched = wrong = tried = 0
    for n, task in tasks.items():
        lines = task["REFERENCE"].strip().splitlines()
        ren = [re.sub(r"\b([A-Z])\b", r"\g<1>9", re.sub(r"\b([a-z][a-z0-9]*_)", r"q\1", ln)) for ln in lines]
        ren = [h + "<= " + " & ".join(reversed(b.split("&"))) for h, b in (ln.split("<=", 1) for ln in ren)]
        t2 = dict(task, REFERENCE="\n".join(ren), answers={"q" + a: v for a, v in task["answers"].items()})
        matched += equal(base[n], prepare({n: t2})[n])
        for i, ln in enumerate(lines):
            h, b = ln.split("<=", 1)
            lits = b.split("&")
            if len(lits) >= 2:
                cut = list(lines)
                cut[i] = h + "<=" + "&".join(lits[:-1])
                tried += 1
                wrong += equal(base[n], prepare({n: dict(task, REFERENCE="\n".join(cut))})[n])
                break
    print("control renamed+reordered copies matched", matched, "of", len(tasks))
    print("control dropped-literal copies wrongly matched", wrong, "of", tried)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--controls"]
    if len(args) < 2:
        sys.exit(__doc__)
    main(args[0], args[1:])
    if "--controls" in sys.argv[1:]:
        controls(args[0], args[1:])
