"""kit41 C7 (DRAFT): facts_exact_dedup and dup_atoms — a SECONDARY, descriptive reading measure. It decides nothing.

Rule (one rule for split and unsplit answers):
  - the atoms of every numbered Facts line whose number belongs to an ORIGINAL sentence are pooled per original sentence
    (a split item: the lines of that sentence's pieces, meta.pieces[].orig; an unsplit item: the sentence's own line);
  - inside one pool, every copy of an atom beyond the first is removed and counted in dup_atoms;
  - a copy under a DIFFERENT original sentence is never removed; atoms on lines that belong to no sentence (stray numbers) and
    atoms outside numbered lines are kept as they are;
  - facts_exact_dedup = (strict multiset of the Facts block minus the removed copies) == the world's gold multiset.
  Strict facts_exact (score_k37.atoms_of == gold_atoms) is reported unchanged next to it.
Precondition: the gold has no atom twice, neither inside one sentence nor across sentences (true for all 320 kit40 worlds). An
item that breaks it is refused (GoldDuplicate), because the rule would then be compared against a gold it cannot reach.
Literature: FActScore's code removes exact duplicates within one sentence only (shmsw25/FActScore f28272de,
factscore/atomic_facts.py:279); Aharoni & Goldberg 2018 (arXiv 1805.01035, §5 Table 7) keep "repeated" as a visible class — hence
dup_atoms is reported, not hidden."""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit37"))
import score_k37 as S  # noqa: E402

LINE = re.compile(r"^\s*\[(\d+)\]\s*(.*)$")


class GoldDuplicate(ValueError):
    pass


def norm(s):
    return re.sub(r"\s", "", s)


def owners(item):
    sents = item["meta"]["sentences"]
    if "pieces" in item["meta"]:
        return {j: p["orig"] for j, p in enumerate(item["meta"]["pieces"], 1)}
    return {i: i for i in range(1, len(sents) + 1)}


def check_gold(item):
    seen = Counter()
    for s in item["meta"]["sentences"]:
        c = Counter(norm(f) for f in s["facts"])
        if any(v > 1 for v in c.values()):
            raise GoldDuplicate(f"{item['id']}: an atom twice inside one sentence")
        seen.update(c.keys())
    if any(v > 1 for v in seen.values()):
        raise GoldDuplicate(f"{item['id']}: the same atom in two sentences")


def dedup(item, text):
    """-> (facts_exact, facts_exact_dedup, dup_atoms) for one answer text"""
    check_gold(item)
    gold = S.gold_atoms(item["meta"]["facts"])
    strict = S.atoms_of(text)
    own = owners(item)
    pools = {}
    for raw in text.split("Statements:")[0].splitlines():
        m = LINE.match(raw)
        if m and int(m.group(1)) in own:
            pools.setdefault(own[int(m.group(1))], Counter()).update(
                f"{a.group(1)}({norm(a.group(2))})" for a in S.ATOM.finditer(m.group(2)))
    copies = Counter()
    for p in pools.values():
        copies.update({a: v - 1 for a, v in p.items() if v > 1})
    return strict == gold, (strict - copies) == gold, sum(copies.values())
