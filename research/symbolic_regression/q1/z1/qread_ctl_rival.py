"""Z1 bridge check, control d2 (DRAFT_PREREG_Z1_bridge.md): a rival third paragraph. CPU, no model.
For 100 seeded chain questions: the gold paragraphs plus the hop-2 paragraph of ANOTHER chain question of the same sets whose second
evidence has the same relation (another director's biography for a director question). Preferred: a rival whose title shares the
bridge paragraph's last name word; else any. The rival goes to a seeded position. Right behaviour: the unaltered answer.
Excluded, counted: no hop-2 paragraph found, no rival of that relation, the rival's title in the question or in a gold paragraph.
usage: qread_ctl_rival.py OUT.json SET.json ...      (refuses any file named *fresh8*)"""
import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qread_rows import CHAIN, gold_paras  # noqa: E402

SEED, N = "z1-bridge-d2-2026-12-10", 100


def hop2(x):
    """(title, text, relation) of the hop-2 paragraph, by the first rule that leaves exactly one gold paragraph:
    1. its title is the second evidence's subject (the bridge); 2. its title is not the first evidence's subject;
    3. its title (without a bracketed suffix) is not named in the question. Evidence names can be longer than paragraph titles
    ("Brigadier Simon Joseph Fraser, 14th Lord Lovat" vs "Simon Fraser, 14th Lord Lovat"), so rule 2 alone dropped 143 of 400."""
    if len(x["evidences"]) < 2:
        return None
    start, bridge, rel = x["evidences"][0][0], x["evidences"][1][0], x["evidences"][1][1]
    key = lambda v: " ".join(v.lower().split())  # noqa: E731
    gold, q = gold_paras(x), key(x["question"])
    for keep in (lambda t: key(t) == key(bridge), lambda t: key(t) != key(start), lambda t: key(t.split(" (")[0]) not in q):
        g = [(t, s) for t, s in gold if keep(t)]
        if len(g) == 1:
            return g[0][0], g[0][1], rel
    return None


def last(t):
    w = t.split(" (")[0].replace(",", " ").split()
    return w[-1].lower() if w else ""


def build(sets):
    for p in sets:
        assert "fresh8" not in Path(p).name, "the reserved set is never read"
    qs = sorted((x for p in sets for x in json.load(open(p)) if x["type"] in CHAIN), key=lambda x: x["_id"])
    rnd, why = random.Random(SEED), collections.Counter()
    by_rel = collections.defaultdict(list)
    for x in qs:
        h = hop2(x)
        if h:
            by_rel[h[2]].append((x["_id"], h[0], h[1]))
    out = []
    for x in rnd.sample(qs, len(qs)):
        h = hop2(x)
        if h is None:
            why["no hop-2 paragraph"] += 1
            continue
        gold = gold_paras(x)
        cand = [(i, t, s) for i, t, s in by_rel[h[2]] if i != x["_id"] and t not in {g for g, _ in gold}
                and t.lower() not in x["question"].lower() and not any(t in y for _g, y in gold)]
        if not cand:
            why["no rival of that relation"] += 1
            continue
        same = [c for c in cand if last(c[1]) == last(h[0])]
        _i, t, s = rnd.choice(same or cand)
        paras = list(gold)
        paras.insert(rnd.randrange(len(paras) + 1), (t, s))
        out.append({"id": x["_id"], "type": x["type"], "question": x["question"], "paras": paras, "rival": t, "same_last_name": bool(same)})
        if len(out) == N:
            break
    return out, why


if __name__ == "__main__":
    items, why = build(sys.argv[2:])
    json.dump(items, open(sys.argv[1], "w"), ensure_ascii=False)
    print(json.dumps({"d2": len(items), "same_last_name": sum(i["same_last_name"] for i in items), "excluded": why}))
