"""Feedback as distillation — docs/PREREG_FEEDBACK_DISTILLATION.md (FROZEN 2026-12-06, sha256 5266301d…). The acting model grades;
everything else is code (the user's project rule, 2026-12-06).

§1 The teacher's answer, through vi_feedback(before_id, grades, missing, reasons):
  grades   {hint_id: 0|1|2|3} for hints SHOWN before that action (0 not useful, 1 related, 2 useful, 3 decisive; UMBRELA's scale)
  missing  up to 5 object ids or vi_recall filters for knowledge the agent needed and did not see
  reasons  clingo facts from a closed vocabulary, parsed by the server's own notation (clingo_object.notation.translate):
           useful(H, R)     R ∈ USEFUL        not_useful(H, R)   R ∈ NOT_USEFUL        missing(Q)   Q = index into `missing`
Code checks at feedback time (fixed rules, the model is never asked): a grade or reason for a hint that was not shown before that action
is rejected and counted ("not shown"); a malformed or unknown reason is rejected and counted by class; a missing filter is resolved by
vi_recall(reinforce=false) and each id is classed candidate_unshown (in before.offer, not shown — a ranking error) / not_candidate
(exists, never a candidate — a trigger gap) / unknown_id; an action graded twice keeps the first grading, later ones are counted.

§2 Stored as data.distilled on the experience — the feedback log's data hook appends it as the event `distilled` (training form at
feedback time, with the shown positions, the offer, q and the order arm already in the log's `offered` rows)."""
from __future__ import annotations

import re
from collections import Counter

from . import memory as g

SCHEMA = "distilled-v1"
GRADES = (0, 1, 2, 3)
USEFUL = ("host_match", "program_match", "error_match", "procedure", "fact", "decision")
NOT_USEFUL = ("wrong_host", "wrong_program", "outdated", "generic", "duplicate", "misleading")
MAX_MISSING = 5
MAX_REASONS = 40
_FACT = re.compile(r'^(useful|not_useful)\("([^"]{1,200})",([a-z_]+)\)\.$|^missing\((\d+)\)\.$')
_ID = re.compile(r"^[a-z_]+:[0-9a-zA-Z_-]{3,80}$")


def _reasons(raw: list, shown: set, n_missing: int, rejected: Counter) -> list[str]:
    """The accepted reason facts (ASP text), each checked by the notation parser and the closed vocabulary."""
    from clingo_object import notation
    out = []
    for r in (raw or [])[:MAX_REASONS]:
        if not isinstance(r, str) or not r.strip():
            rejected["reason not a string"] += 1
            continue
        try:
            _p, stmts = notation.translate(r.strip())
        except Exception:  # noqa: BLE001 — the notation's own error; counted by class
            rejected["reason does not parse"] += 1
            continue
        for st in stmts:
            m = _FACT.match(st.get("asp") or "") if st.get("art") == "fact" else None
            if not m:
                rejected["reason not a vocabulary fact"] += 1
                continue
            if m.group(4) is not None:
                if not 0 <= int(m.group(4)) < n_missing:
                    rejected["missing(Q) without that entry"] += 1
                    continue
            else:
                pred, hid, why = m.group(1), m.group(2), m.group(3)
                if why not in (USEFUL if pred == "useful" else NOT_USEFUL):
                    rejected["reason outside the vocabulary"] += 1
                    continue
                if hid not in shown:
                    rejected["not shown"] += 1
                    continue
            out.append(st["asp"])
    return out


def _missing(raw: list, o: g.MemoryObject, instance: str, rejected: Counter) -> list[dict]:
    """Each entry resolved to ids with their class (candidate_unshown / not_candidate / unknown_id)."""
    v = o.data.get("before") or {}
    offer, shown = set((v.get("offer") or {}).keys()) | set(v.get("candidates") or []), set(v.get("shown") or [])
    out = []
    for entry in (raw or [])[:MAX_MISSING]:
        if not isinstance(entry, str) or not entry.strip() or len(entry) > 300:
            rejected["missing entry not a string"] += 1
            continue
        e = entry.strip()
        if _ID.match(e):
            ids = [e]
        else:
            try:  # memory.recall reads only (reinforcement is the tool layer's, never done here)
                ids = [x.id for _s, x, _w in g.recall(e, limit=3, viewer=instance)]
            except Exception:  # noqa: BLE001
                rejected["missing filter does not search"] += 1
                ids = []
        found = g.load_many(ids)
        res = []
        for rank, i in enumerate(ids):
            if i not in found:
                cls = "unknown_id"
            elif i in offer and i not in shown:
                cls = "candidate_unshown"
            elif i in shown:
                cls = "was_shown"
            else:
                cls = "not_candidate"
            res.append({"id": i, "class": cls, "rank": rank})
        out.append({"entry": e, "ids": res})
    return out


def grade(instance: str, before_id: str, grades: dict | None, missing: list | None, reasons: list | None,
          client: str | None = None) -> dict:
    """Validate and store one teacher grading of the action `before_id`. Returns what was accepted and what was rejected (by class)."""
    from . import intuition
    o = intuition.experience_for_before(instance, before_id)
    if o is None:
        return {"state": "no_action"}
    if o.data.get("distilled"):
        g.update_data(o.id, lambda d: d["distilled"].__setitem__("later_gradings", d["distilled"].get("later_gradings", 0) + 1))
        with g.lock:
            g.db().commit()
        return {"state": "already_graded"}  # the first grading wins; a later one is counted, never merged
    v = o.data.get("before") or {}
    shown_list = [h for h in (v.get("shown") or [])]
    shown = set(shown_list)
    rejected: Counter = Counter()
    ok_grades = {}
    for h, val in (grades or {}).items():
        if h not in shown:
            rejected["not shown"] += 1
        elif isinstance(val, bool) or not isinstance(val, int) or val not in GRADES:
            rejected["grade not 0..3"] += 1
        else:
            ok_grades[h] = val
    miss = _missing(missing or [], o, instance, rejected)
    rs = _reasons(reasons or [], shown, len(miss), rejected)
    rec = {"schema": SCHEMA, "grades": ok_grades, "positions": {h: shown_list.index(h) for h in ok_grades}, "missing": miss,
           "reasons": rs, "rejected": dict(rejected), "client": client, "ts": g.now(),
           "order": (v.get("order") or {}).get("arm"), "permutation": (v.get("order") or {}).get("permutation")}
    g.update_data(o.id, lambda d: d.__setitem__("distilled", rec))
    with g.lock:
        g.db().commit()
    return {"state": "stored", "graded": len(ok_grades), "missing": sum(len(m["ids"]) for m in miss), "reasons": len(rs),
            "rejected": dict(rejected)}
