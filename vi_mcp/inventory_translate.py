"""The VI logic path's translator: one inventory question → one goal atom in Z13-2's grammar (inventory_rules.ATOM), or a named
refusal. Pluggable, chosen by config `logic_translator`; never a fallback from one translator to another.

- `parser` (default): the template parser, ported from parser M of PREREG_Z3F_Z13 (research z3f_z13.py m_patterns / parser_m). It
  matches a question against the Z13-2 item templates (rules/inventory_templates.json, the frozen file of PREREG_Z13_2 §3.4, sha256
  18bf5d1a…) as a whole; each slot must be a name the offer lists. Exactly one parse → its atom; none or several → goal(none).
  Measured: 490/490 exact, 0 wrong on the frozen Z13-2 test items (RESULT_Z3F_Z13, verdict CANNOT REPLACE for the small model,
  reading M2). Its named limit: only template phrasings parse; anything else is `no_template_match`.
- `large`: the Z13 stage A goal step (inventory_rules.translate: the server's model under a per-question grammar). Unmeasured on
  production phrasing — every reply that used it says so.
- `small`: the Z3-F 0.6B model. CANNOT REPLACE (wrong_goal 1.31 % > 1 %); no endpoint is configured for it in this package, so
  choosing it is refused by name (`translator_unavailable`).

Every translator's output is checked against inventory_rules.parse_goal (the output contract), whichever produced it."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from . import inventory_rules as rules

TEMPLATES = Path(__file__).with_name("rules") / "inventory_templates.json"
TRANSLATORS = ("parser", "large", "small")
DEFAULT = "parser"
#: the slots of each type, in the atom's argument order (research z3f_z13.py SLOTS)
SLOTS = {"count_guests": ("node",), "count_stopped": ("node",), "count_containers": ("host",), "agree": ("guest",),
         "absent_unit": ("node", "unit"), "with_image": ("node", "image"), "node_os": ("image",)}
UNMEASURED = "translator large: unmeasured on production phrasing"


def q(x) -> str:
    return json.dumps(x, ensure_ascii=False)  # inventory_rules.gbnf quotes entities with json.dumps(x, ensure_ascii=False)


def atom_str(goal) -> str:
    """The canonical atom text (research z3f_z13.atom_str): goal(none). or goal(T,"A",none|"B")."""
    if goal is None:
        return "goal(none)."
    t, a, b = goal
    return f"goal({t},{q(a)},{'none' if b is None else q(b)})."


@lru_cache(maxsize=1)
def patterns() -> tuple:
    """(type, language, form index, compiled regex) for every template, in the file's order per type (research m_patterns)."""
    templates = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    pats = []
    for t in rules.TYPES:
        for lang, forms in templates[t].items():
            for k, s in enumerate(forms):
                rx = re.escape(s.strip())
                for slot in SLOTS[t]:
                    rx = rx.replace(re.escape("{" + slot + "}"), f"(?P<{slot}>.+?)")
                pats.append((t, lang, k, re.compile(rx, re.I)))
    return tuple(pats)


def offer(kb, cands, question: str) -> tuple[list[str], list[str], list[str]]:
    """What a goal may name: the question's names and the candidates' (inventory_rules.names_for), the units and images the question
    mentions — the same lists the grammar of the large model gets (inventory_rules.translate)."""
    return (rules.names_for(kb, cands, question), rules.mentioned(question, kb.known_units()),
            rules.mentioned(question, kb.known_images()))


def parse_template(question: str, names, units, images) -> tuple[tuple | None, str]:
    """(goal or None, reason). Reason: "" for one parse; no_template_match when no template matches with listed slot values;
    ambiguous_template when the matches give more than one goal (research parser_m returns goal(none) for both)."""
    pool = {"node": names, "host": names, "guest": names, "unit": units, "image": images}
    found = set()
    for t, _lang, _k, rx in patterns():
        m = rx.fullmatch((question or "").strip())
        if not m:
            continue
        vals = {s: m.group(s) for s in SLOTS[t]}
        if not all(v in pool[s] for s, v in vals.items()):
            continue
        sl = SLOTS[t]
        found.add((t, vals[sl[0]], vals[sl[1]] if len(sl) > 1 else None))
    if len(found) == 1:
        return found.pop(), ""
    return None, "ambiguous_template" if found else "no_template_match"


def translate(name: str, question: str, kb, pages, cands, call=None, allow=lambda: True) -> dict:
    """One named result: {"translator", "goal", "atom", "state", "reason", "rounds"}. state is "goal" (a goal atom), "no_goal" (goal(none)
    with its reason) or "translator_unavailable"; the atom is always checked by inventory_rules.parse_goal."""
    out = {"translator": name, "goal": None, "atom": None, "state": "no_goal", "reason": "", "rounds": []}
    if name not in TRANSLATORS:
        return {**out, "state": "translator_unavailable", "reason": f"unknown translator {name!r} (known: {', '.join(TRANSLATORS)})"}
    if name == "small":
        return {**out, "state": "translator_unavailable",
                "reason": "no endpoint for the small translator in this package (RESULT_Z3F_Z13: CANNOT REPLACE)"}
    if name == "parser":
        goal, reason = parse_template(question, *offer(kb, cands, question))
    else:
        if call is None:
            return {**out, "state": "translator_unavailable", "reason": "no model configured for the large translator"}
        rounds, _sizes = rules.translate(kb, pages, cands, question, call, allow)
        out["rounds"] = rounds
        last = rounds[-1] if rounds else {}
        goal = last.get("goal") if not last.get("error") else None
        reason = (last.get("error") or "") if goal is None else ""
        if goal is None and not reason:
            reason = "model_wrote_none"
    atom = atom_str(goal)
    checked, err = rules.parse_goal(atom)  # the output contract, whichever translator wrote it
    if err or checked != goal:
        return {**out, "atom": atom, "state": "no_goal", "reason": f"contract:{err or 'mismatch'}"}
    if goal is None:
        return {**out, "atom": atom, "state": "no_goal", "reason": reason or "no_template_match"}
    return {**out, "goal": goal, "atom": atom, "state": "goal", "reason": ""}
