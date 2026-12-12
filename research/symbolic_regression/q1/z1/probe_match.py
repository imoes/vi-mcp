"""Z1 ask probe: the matching rule (PREREG_Z1_ask.md §3), in one place for building and scoring."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stated_recall import norm  # noqa: E402

STOP = {"of", "the", "and", "a", "an", "de", "von", "van", "der", "la", "y", "da", "di", "du", "le", "in", "at", "to"}


def match(value, gold):
    """eval_step0.has's object rule, the rule that put the fact into the missed set: the tokens of one contain the tokens of the other. Two guards,
    because has() lets an empty or function-word value match anything and a copied sentence match any object inside it."""
    v, g = set(norm(value)), set(norm(gold))
    if not v or not g or not (v <= g or g <= v) or len(v) > len(g) + 6:
        return False
    return bool(min(v, g, key=len) - STOP)


def entity(title):
    """the subject as R3r's training wrote it (build_r3r.entity)"""
    return re.sub(r"\s*\(.*?\)\s*$", "", title).strip()
