"""PREREG_CT_EI_DRAFT arm (c'): code-made EQUIVALENT variants of a gold program G, for training questions without an accepted
student program. G itself is already in arms (a) and (b); (c') adds surface diversity that G lacks (the RLVR pilot's suspected gap:
near-deterministic sampling after SFT on one canonical program per question). No language model is involved (project rule
06.12.2026: what can be code is code).
Transformations (each keeps the meaning; every variant must still pass ei_verifier.verify, checked by the caller):
- rename: per rule, a seeded bijection of its variables onto unused upper-case names;
- body: the body literals of each rule in a seeded order;
- rules: the rules in a seeded order (the #show line stays last);
- aux: for one rule with a body of >= 2 positive literals, a new predicate for the first literal:
  h(X,Y) :- a(X,Z), b(Z,Y).  ->  auxN(X,Z) :- a(X,Z).  h(X,Y) :- auxN(X,Z), b(Z,Y).
  auxN is a fresh name of the same shape as the item's relation names (s<2 digits>) that the item does not use.
variants(G, seed, n) returns up to n distinct variants, each different from G as text."""
import random
import re

VAR = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")
REL = re.compile(r"\bs(\d{2})\b")


def split_top(s, sep=","):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == sep and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse(G):
    """-> (rules as (head, [body literals]), other lines such as #show)"""
    rules, other = [], []
    for line in G.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#") or ":-" not in line:
            other.append(line)
            continue
        head, body = line.rstrip(".").split(":-", 1)
        rules.append((head.strip(), split_top(body)))
    return rules, other


def render(rules, other):
    return "".join(f"{h} :- {', '.join(b)}.\n" for h, b in rules) + "".join(o + "\n" for o in other)


S1A_VARS = ("W", "X", "Y", "Z", "X1", "X2", "X3", "X4", "X5", "X6")  # the variable tokens of the CT S1A closed vocabulary


def rename(rules, rnd, pool=None):
    out = []
    pool = list(pool or "ABCDEFGHIJKLMNOPQRSTUVW")
    for h, b in rules:
        vs = sorted(set(VAR.findall(h + " " + " ".join(b))))
        if len(vs) > len(pool):
            out.append((h, b))
            continue
        new = rnd.sample(pool, len(vs))
        m = dict(zip(vs, new))
        f = lambda s: VAR.sub(lambda x: m.get(x.group(0), x.group(0)), s)  # noqa: E731
        out.append((f(h), [f(x) for x in b]))
    return out


def shuffle_body(rules, rnd):
    return [(h, rnd.sample(b, len(b))) for h, b in rules]


def shuffle_rules(rules, rnd):
    return rnd.sample(rules, len(rules))


def aux(rules, rnd, used):
    cand = [i for i, (h, b) in enumerate(rules) if sum(not x.startswith("not ") for x in b) >= 2 and not h.startswith("answer")]
    free = [n for n in range(10, 99) if f"s{n}" not in used]  # s10..s98: the generators' name range and the S1A vocabulary
    if not cand or not free:
        return rules
    i = rnd.choice(cand)
    h, b = rules[i]
    j = next(k for k, x in enumerate(b) if not x.startswith("not "))
    lit = b[j]
    vs = sorted(set(VAR.findall(lit)), key=lit.index)
    name = f"s{rnd.choice(free)}"
    new_lit = f"{name}({','.join(vs)})" if vs else name
    out = list(rules)
    out[i] = (h, b[:j] + [new_lit] + b[j + 1:])
    out.insert(i, (new_lit, [lit]))
    return out


def variants(G, seed, n=2, used_names=None, var_pool=None):
    """var_pool: the allowed variable names (stage A: S1A_VARS, so every variant stays in the closed vocabulary)"""
    rnd = random.Random(f"ct-ei:variant:{seed}")
    rules, other = parse(G)
    used = set(f"s{m}" for m in REL.findall(G)) | set(used_names or ())
    seen, out = {G}, []
    for _ in range(20 * n):
        r = rules
        ops = rnd.sample(["rename", "body", "rules", "aux"], rnd.randint(1, 4))
        for op in ops:
            r = {"rename": lambda x: rename(x, rnd, var_pool), "body": lambda x: shuffle_body(x, rnd),
                 "rules": lambda x: shuffle_rules(x, rnd), "aux": lambda x: aux(x, rnd, used)}[op](r)
        v = render(r, other)
        if v not in seen:
            seen.add(v)
            out.append(v)
        if len(out) >= n:
            break
    return out
