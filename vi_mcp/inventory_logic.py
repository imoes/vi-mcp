"""The VI logic path (PLAN_VI_LOGIC_PATH, coordinator's OK 03.12.2026): a question → one goal atom (inventory_translate) → facts from the
inventory pages the asker may see (inventory_facts) → clingo (rules/inventory.lp) → exactly one named state, a value only when
`answered`, and the derivation that justifies it. Reached through vi_machine `execute` with the instruction `ask.inventory QUESTION`;
config `logic_path` (default off) switches it, `logic_translator` names the translator (default parser).

The world: inventory pages hold their tables in `content`, which a machine world does not copy (logic.object_data keeps text only,
and a world is capped at memory.DATA_MAX). So the machine PINS the page set instead — one digest over every visible
(page id, content sha256) pair, stored in the machine state. A later question checks the live set against the pin; when it differs
the answer is `incomplete` with reason `world_changed` (nothing silent), and `payload.refresh = true` pins the current set, like a
repeated `import`. So an answer is reproducible from the machine's state hash and the pinned page contents.

Out of this path (PLAN §e): free language through a model by default, learned relevance, writes, a fallback between translators."""
from __future__ import annotations

import hashlib
from collections import Counter
from datetime import datetime, timezone

from . import inventory_facts as facts_mod
from . import inventory_rules as rules
from . import inventory_translate as translate_mod
from . import memory as g

MODE = "off"
TRANSLATOR = translate_mod.DEFAULT
CAVEAT = "stage: unvalidated on production phrasing (PLAN_Z13_IN_VI §8a not passed)"
#: per UTC day and state/reason: the observation point for the parser's named limit (no_template_match), shown in vi_stats E
COUNTS: dict[str, Counter] = {}


def _count(key: str) -> None:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    COUNTS.setdefault(day, Counter())[key] += 1
    for d in sorted(COUNTS)[:-14]:
        COUNTS.pop(d, None)


def line(days: int = 1) -> str:
    """One line for the start log and vi_stats E: the switch, the translator and the states of the last days (since the start)."""
    keep = sorted(COUNTS)[-max(1, int(days or 1)):]  # vi_stats passes days as a number (may be a float)
    total = Counter()
    for d in keep:
        total.update(COUNTS[d])
    seen = " · ".join(f"{k} {n}" for k, n in sorted(total.items())) or "nothing asked since the start"
    return f"  logic path (vi_machine ask.inventory): {MODE}, translator {TRANSLATOR} · {seen}\n"


def pin(texts: dict) -> dict:
    """The digest of the visible page set: sha256 over sorted 'id<TAB>content sha256' lines, and the page count."""
    lines = "\n".join(f"{o}\t{hashlib.sha256(texts[o].encode()).hexdigest()}" for o in sorted(texts))
    return {"digest": hashlib.sha256(lines.encode()).hexdigest(), "pages": len(texts)}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def ask(owner: str, question: str, pinned: dict | None, refresh: bool = False, call=None) -> tuple[dict, dict | None]:
    """(result, new pin or None). Never raises for a question it cannot answer: every outcome is one named state with its reason."""
    base = {"question": question, "translator": TRANSLATOR, "caveat": CAVEAT, "evidence": "inferred",
            "rules_sha256": _sha(rules.rules())}
    if MODE != "on":
        _count("off")
        return {**base, "state": "off", "value": None, "reason": "config logic_path is off (default until the Z13 gate passes)"}, None
    texts = facts_mod.visible_texts(owner)
    now = pin(texts)
    new_pin = None
    if pinned is None or refresh:
        new_pin = now
    elif pinned.get("digest") != now["digest"]:
        _count("incomplete:world_changed")
        return {**base, "state": "incomplete", "value": None, "pin": pinned,
                "reason": f"world_changed: the visible inventory pages differ from the pinned set ({pinned.get('pages')} pinned, "
                          f"{now['pages']} now); ask with payload.refresh = true to pin the current set"}, None
    kb, pages, skipped = facts_mod.for_viewer(owner)
    facts_sha = _sha("\n".join(sorted(kb.facts(list(kb.by_page)))) + "\n")
    tr = translate_mod.translate(TRANSLATOR, question, kb, pages, [], call=call)
    res = {**base, "pin": new_pin or pinned, "facts_sha256": facts_sha, "goal": tr["atom"], "translator_state": tr["state"],
           "refused_rows": dict(skipped)}
    if TRANSLATOR == "large":
        res["caveat"] = CAVEAT + "; " + translate_mod.UNMEASURED
        res["rounds"] = tr["rounds"]
    if tr["state"] != "goal":
        state = "translator_unavailable" if tr["state"] == "translator_unavailable" else "no_goal"
        _count(f"{state}:{tr['reason']}")
        return {**res, "state": state, "value": None, "reason": tr["reason"]}, new_pin
    out = rules.answer(kb, pages, [], tr["goal"])
    state, reason = out["state"], out.get("reason") or ""
    _count(state if not reason else f"{state}:{reason}")
    res.update(state=state, reason=reason, value=out.get("answer") if state == "answered" else None,
               why=[list(x) for x in out.get("why") or []], cov_why=[list(x) for x in out.get("cov_why") or []],
               coverage=out.get("coverage") or {}, pages=list(out.get("pages") or []))
    if state == "answered" and not res["why"] and not res["cov_why"]:
        # an answer without its derivation is not returned (PLAN §c): named, never silent
        _count("invalid:no_derivation")
        res.update(state="invalid", value=None, reason="no_derivation")
    return res, new_pin
