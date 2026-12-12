"""Z1 bridge identity check by code (PLAN_Z1_bridge_dev.md): qread_score.py's gate with one change in which facts are kept.
A fact r(s, o) counts only if s binds to the title of exactly one gold paragraph and o stands in that paragraph's title or text.
Control (b) has no paragraphs and keeps today's unfiltered facts. Everything else is qread_score.gate unchanged.

Binding rules (--bind):
  own    (frozen in the plan, 97883077): z1_levers.joins(s, t) or z1_levers.alias_match(s, t); exactly one title.
  names  (post hoc, after reading OWN's losses on the spent gate; RESULT_Z1_bridge_dev.md): no similarity ratio.
         Strong: s equals the title, or its main part (without a trailing parenthesis). Weak: the name words of one are a subset of
         the other's main part, at least two words each, and the ordinals/numbers agree or one side has none ("Charles Vane" ~
         "Charles Vane, 3rd Marquess of Londonderry", but not "... 2nd ..." ~ "... 3rd ..."). Exactly one strong title, else exactly
         one weak title, else the fact is dropped.
usage: qread_own.py [--bind=own|names] gate OUT.json RT MODEL_DIR ITEMS.json READ.jsonl SPAN.jsonl|- CONTROLS_DIR|- NAME=DEV:R3R:BASE:CACHE ..."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_score as G  # noqa: E402
from qread_rows import parse  # noqa: E402

BIND = "own"


def main_part(Q, t):
    return Q.norm(re.sub(r"\s*\([^)]*\)\s*$", "", t))


def home_names(L, Q, s, paras):
    ns = Q.norm(s)
    strong = [(t, x) for t, x in paras if ns and ns in (Q.norm(t), main_part(Q, t))]
    if len(strong) == 1:
        return strong
    if strong:
        return []
    a = set(ns.split()) - L.STOPW
    weak = []
    for t, x in paras:
        m = main_part(Q, t)
        b = set(m.split()) - L.STOPW
        ma, mb = L.marks(ns), L.marks(m)
        if min(len(a), len(b)) >= 2 and (a <= b or b <= a) and (ma == mb or not ma or not mb):
            weak.append((t, x))
    return weak if len(weak) == 1 else []


def verdict(Q, s, o, paras):
    """why a fact (s, o) is kept or dropped: 'kept', 'no title binds', 'two titles bind', 'object not in its own paragraph'"""
    import z1_levers as L                      # loaded by qread_score.gate through ask_pipeline
    if BIND == "names":
        home = home_names(L, Q, s, paras)
    else:
        home = [(t, x) for t, x in paras if L.joins(s, t) or L.alias_match(s, t)]
    if len(home) != 1:
        return "no title binds" if not home else "two titles bind"
    t, x = home[0]
    return "kept" if f" {Q.norm(o)} " in f" {Q.norm(t)} {Q.norm(x + ' .')} " else "object not in its own paragraph"


def own_facts(Q, raw, paras, ground=True):
    if not ground:
        return [t for t in parse(raw) if Q.norm(t[2])]
    return [[s, r, o] for s, r, o in parse(raw) if Q.norm(o) and verdict(Q, s, o, paras) == "kept"]


if __name__ == "__main__":
    v = sys.argv[1:]
    if v[0].startswith("--bind="):
        BIND = v.pop(0).split("=", 1)[1]
        assert BIND in ("own", "names"), BIND
    G.facts = own_facts
    assert v[0] == "gate"
    G.gate(*v[1:8], v[8:])
