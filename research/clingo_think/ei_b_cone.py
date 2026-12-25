"""Hand-check helper (not frozen code): per entry, the rules in the dependency cone of answer/1 in gold and in the program,
canonicalized (variables renamed in order of appearance, body order minimized), and their set differences."""
import itertools, json, re, sys

LIT = re.compile(r"(not\s+)?([a-z]\w*)\(([^()]*)\)|(\w+)\s*(!=|=|<|>)\s*(\w+)")

def parse(prog):
    rules = []
    for line in prog.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("%"):
            continue
        assert line.endswith("."), line
        head, _, body = line[:-1].partition(":-")
        h = LIT.fullmatch(head.strip())
        lits = [m.group(0) for m in LIT.finditer(body)]
        rules.append((h.group(2), h.group(0), lits))
    return rules

def canon(head, lits):
    best = None
    for perm in itertools.permutations(lits):
        names = {}
        def ren(s):
            return re.sub(r"\b[A-Z]\w*\b", lambda m: names.setdefault(m.group(0), f"V{len(names)}"), s)
        s = ren(head) + " :- " + ", ".join(ren(l) for l in perm)
        best = s if best is None or s < best else best
    return best

def preds(lit):
    m = re.match(r"(?:not\s+)?([a-z]\w*)\(", lit)
    return [m.group(1)] if m else []

def cone(rules):
    by = {}
    for p, h, b in rules:
        by.setdefault(p, []).append((h, b))
    need, seen = ["answer"], set()
    while need:
        p = need.pop()
        if p in seen:
            continue
        seen.add(p)
        for h, b in by.get(p, []):
            for l in b:
                need += preds(l)
    return seen, {canon(h, b) for p, h, b in rules if p in seen}, {canon(h, b) for p, h, b in rules if p not in seen}

entries = json.load(open(sys.argv[1]))
for i, e in enumerate(entries):
    g, p = parse(e["gold"]), parse(e["program"])
    gs, gc, go = cone(g)
    ps, pc, po = cone(p)
    tag = "SAME-CONE" if gc == pc else "CONE-DIFFERS"
    off = "off-cone same" if go == po else f"off-cone diff (gold-only {len(go - po)}, prog-only {len(po - go)})"
    print(f"{i:2d} {e['set']:22s} s{e['seed']} {e['id']:24s} {tag:12s} {off}")
    if gc != pc:
        for r in sorted(gc - pc): print("     gold-only:", r)
        for r in sorted(pc - gc): print("     prog-only:", r)
