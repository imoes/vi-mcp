"""C4 mechanical checks over ALL items: per world, L and H carry the same mutation; every mut block differs from the gold block of
its rendering in exactly one atom (as a multiset), matching the stated mutation; no block has a duplicate atom."""
import json, re, sys
from collections import Counter
rows = [json.loads(l) for l in open(sys.argv[1])]
old = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[2])}
ATOM = re.compile(r"\b(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)")
def atoms(b):
    return Counter(f"{m.group(1)}({re.sub(r'\s','',m.group(2))})" for m in ATOM.finditer(b.split("Statements:")[0]))
by = {(r["meta"]["world"], r["meta"]["rendering"], r["meta"]["arm"]): r for r in rows}
bad, dup, changed_worlds = [], 0, []
for (w, rd, arm), r in by.items():
    a = atoms(r["force_prefix"])
    dup += any(v > 1 for v in a.values())
    if arm != "mut":
        continue
    g = atoms(by[(w, rd, "gold")]["force_prefix"])
    mu = r["meta"]["mutation"]
    rem, add = g - a, a - g
    exp_add = Counter([re.sub(r"\s", "", mu["after"])]) if mu["after"] else Counter()
    if rem != Counter([mu["before"]]) or add != exp_add:
        bad.append((w, rd, dict(rem), dict(add), mu))
    if r["force_prefix"].split("Statements:")[1] != by[(w, rd, "gold")]["force_prefix"].split("Statements:")[1]:
        bad.append((w, rd, "statements line differs"))
for w in {k[0] for k in by}:
    if by[(w, "L", "mut")]["meta"]["mutation"] != by[(w, "H", "mut")]["meta"]["mutation"]:
        bad.append((w, "L/H mutation differs"))
    if by[(w, "H", "mut")]["force_prefix"] != old.get(f"kit40c4:H:mut:{w}", {}).get("force_prefix"):
        changed_worlds.append(w)
print("items", len(rows), "defects", bad, "blocks with a duplicate atom", dup, "worlds whose mut block changed vs v0", sorted(changed_worlds, key=str))
