"""Z1 bridge identity check with names of the same entity: an ORACLE BOUND, development only (RESULT_Z1_bridge_dev.md section 5).
Rule OWN of qread_own.py (frozen in PLAN_Z1_bridge_dev.md), plus 2Wiki's Wikidata aliases of each gold paragraph's entity:
  binding:   s binds to title t if joins/alias_match (as OWN) or norm(s) is an alias of t's entity;
  grounding: o stands in its own paragraph, or o binds to another gold title t2 and one of t2's names (title or alias) stands there.
The map title -> entity id comes from 2Wiki's entity_ids, which is answer-side metadata: no system may use it. It only shows how
much of OWN's cost real aliases could win back; a usable table would come from Wikidata by title, not from entity_ids.
Stage 0 of DRAFT_PREREG_Z1_bridge.md uses the same rule with a NON-oracle table: --table WIKIDATA.jsonl (wikidata_aliases.py, by title;
a title's names are its Wikidata English label and aliases).
usage: qread_own_alias.py DEV_IDS.json ID_ALIASES.json  then the arguments of qread_score.py (gate OUT.json RT ...)
       qread_own_alias.py --table WIKIDATA.jsonl          then the same arguments"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_score as G  # noqa: E402
from qread_rows import parse  # noqa: E402

NAMES = {}


def load(dev_p, alias_p, ids):
    al = {}
    for line in open(alias_p):
        d = json.loads(line)
        al[d["Q_id"]] = d["aliases"]
    for x in json.load(open(dev_p)):
        if x["_id"] not in ids:
            continue
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
        for t, q in zip(sup, [q for q in x["entity_ids"].split("_") if q]):
            NAMES.setdefault(t, set()).update(al.get(q, []))


def load_table(table_p):
    for line in open(table_p):
        r = json.loads(line)
        NAMES.setdefault(r["title"], set()).update(r["aliases"] + ([r["label"]] if r["label"] else []))


def verdict(Q, s, o, paras):
    """why a fact (s, o) is kept or dropped: 'kept', 'no title binds', 'two titles bind', 'object not in its own paragraph'"""
    import z1_levers as L
    names = {t: {Q.norm(t), Q.norm(re.sub(r"\s*\([^)]*\)\s*$", "", t))} | {Q.norm(a) for a in NAMES.get(t, ())} - {""} for t, _ in paras}

    def binds(v, t):
        return L.joins(v, t) or L.alias_match(v, t) or Q.norm(v) in names[t]

    home = [(t, x) for t, x in paras if binds(s, t)]
    if len(home) != 1:
        return "no title binds" if not home else "two titles bind"
    t, x = home[0]
    text = f" {Q.norm(t)} {Q.norm(x + ' .')} "
    if f" {Q.norm(o)} " in text:
        return "kept"
    other = [t2 for t2, _ in paras if t2 != t and binds(o, t2)]
    ok = len(other) == 1 and any(f" {n} " in text for n in names[other[0]] if len(n.split()) >= 2)
    return "kept" if ok else "object not in its own paragraph"


def alias_facts(Q, raw, paras, ground=True):
    if not ground:
        return [t for t in parse(raw) if Q.norm(t[2])]
    return [[s, r, o] for s, r, o in parse(raw) if Q.norm(o) and verdict(Q, s, o, paras) == "kept"]


if __name__ == "__main__":
    dev_p, alias_p, *v = sys.argv[1:]
    assert v[0] == "gate"
    if dev_p == "--table":
        load_table(alias_p)
    else:
        load(dev_p, alias_p, {i["id"] for i in json.load(open(v[4]))})
    G.facts = alias_facts
    G.gate(*v[1:8], v[8:])
