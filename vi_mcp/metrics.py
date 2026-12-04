"""Observation points — how to tell whether the VI is useful.

Hint lift: success rate of actions before which the memory showed something (insight, rule, learned
search), compared with actions without a hint. If it does not rise, the assumption "hints help" is wrong
(docs/ARCHITECTURE.md, "Reinforcement happens on success"). Calls answered from memory do not count
(they had no action). Below AT_LEAST cases per side the result is "too little data" — named, no limbo.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from . import memory as g, names

AT_LEAST = 10


def _with_hint(o: g.MemoryObject) -> bool:
    v = o.data.get("before") or {}
    return any(not names.id_has_kind(oid, "answer") for oid in v.get("found", []))


_GRADES: dict = {"t": 0.0, "v": {}, "db": None}


def _ok(o) -> bool:
    """The action's label (scorer.label without a hint), conversation grades cached for a minute."""
    import time
    from . import scorer
    if time.time() - _GRADES["t"] > 60 or _GRADES["db"] is not g.db():  # another database (tests, migration): read again
        _GRADES.update(t=time.time(), v=scorer.grade_details(), db=g.db())
    lab = scorer.label(o.data, "ok:yes" in o.hashtags, o.conversation, _GRADES["v"])
    return bool(lab and lab[0])


def hint_lift(hours: float = 24, tool: str | None = None, viewer: str | None = None) -> dict:
    """{'mit': {'n', 'ok'}, 'ohne': {'n', 'ok'}, 'quote_mit', 'quote_ohne', 'lift', 'urteil', 'je_tool': {...}}"""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    filt = "kind:experience (ok:yes OR ok:no)" + (f" tool:{tool}" if tool else "")
    per_tool: dict[str, dict] = {}
    total = {"mit": {"n": 0, "ok": 0}, "ohne": {"n": 0, "ok": 0}}
    for _, o, _g in g.recall(filt, limit=5000, viewer=viewer):
        if o.ts < since or (o.data.get("before") or {}).get("from_memory"):
            continue
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        page = "mit" if _with_hint(o) else "ohne"
        ok = _ok(o)  # 0.55.0: scorer.label — the same label as router and bandit
        for target in (total, per_tool.setdefault(t, {"mit": {"n": 0, "ok": 0}, "ohne": {"n": 0, "ok": 0}})):
            target[page]["n"] += 1
            target[page]["ok"] += 1 if ok else 0
    return {**total, **_rate(total), "je_tool": {t: {**d, **_rate(d)} for t, d in per_tool.items()}, "stunden": hours}


def hint_lift_matched(hours: float = 24, viewer: str | None = None) -> dict:
    """0.49.0: hint lift within the same instance and tool (Mantel-Haenszel risk difference). The raw comparison mixes populations:
    measured on production (7 days to 11.11.2026) it said −20 points, while claude-code alone showed −1 (97 % vs 98 %) and the other
    instances, mostly centralstation's `analyse` with a 39 % base rate and nearly always a hint, about +9 — Simpson's paradox."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    strata: dict[tuple[str, str], dict] = {}
    warned = 0
    for _, o, _g in g.recall("kind:experience (ok:yes OR ok:no)", limit=20000, viewer=viewer):
        if o.ts < since or (o.data.get("before") or {}).get("from_memory"):
            continue
        if (o.data.get("before") or {}).get("warning"):
            # 0.62.2: a warning is another intervention, given by construction before risky actions, with its own line in vi_stats.
            # Found on production (13.11.2026): all 335 hinted `analyse` actions of a day had a warning; mixed in, they made "hints"
            # look harmful (−7.1 ± 2.9 points); without them −2.8 ± 2.5.
            warned += 1
            continue
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        d = strata.setdefault((o.instance or "?", t), {"mit": {"n": 0, "ok": 0}, "ohne": {"n": 0, "ok": 0}})
        ok = _ok(o)  # 0.55.0: scorer.label — the same label as router and bandit
        side = d["mit" if _with_hint(o) else "ohne"]
        side["n"] += 1
        side["ok"] += 1 if ok else 0
    num = den = var = 0.0
    used = {"mit": 0, "ohne": 0}
    total_with = sum(d["mit"]["n"] for d in strata.values())
    for d in strata.values():
        a, b = d["mit"], d["ohne"]
        if not a["n"] or not b["n"]:
            continue
        p1, p0 = a["ok"] / a["n"], b["ok"] / b["n"]
        w = a["n"] * b["n"] / (a["n"] + b["n"])
        num += w * (p1 - p0)
        den += w
        var += w * w * (p1 * (1 - p1) / a["n"] + p0 * (1 - p0) / b["n"])
        used["mit"] += a["n"]
        used["ohne"] += b["n"]
    lift = num / den if den else None
    # 0.62.1: the verdict needs the difference beyond 2 standard errors (and at least 5 points). Found on production (13.11.2026): 24 h
    # said "hints hurt" at −7 points over 4 strata; with a standard error it was −3.3 ± 2.6 on the same data, and 7 days −0.5 ± 0.6 —
    # noise read as a verdict. Observational: hints and warnings go to riskier actions; the randomized lines measure the effect.
    se = math.sqrt(var) / den if den else None
    if used["mit"] < AT_LEAST or used["ohne"] < AT_LEAST or lift is None:
        verdict = f"too little data in comparable strata (at least {AT_LEAST} per side)"
    elif lift > max(0.05, 2 * se):
        verdict = "higher with hints (observational — the randomized lines say whether hints cause it)"
    elif lift < -max(0.05, 2 * se):
        verdict = "lower with hints (observational: hints and warnings go to riskier actions — check the randomized lines before reweighting)"
    elif abs(lift) > 2 * se:
        # Named reason (review 14.11.2026): production showed "+3.6 ± 1.5 points … no difference beyond 2 standard errors" — the
        # difference WAS beyond 2 SE; the 5-point minimum effect held the verdict back, and the line must say so.
        verdict = "beyond 2 standard errors but below the 5-point minimum effect — no verdict"
    else:
        verdict = "no difference beyond 2 standard errors"
    return {"lift": lift, "standardfehler": se, "urteil": verdict, "ohne_warnungen": warned,
            "schichten": sum(1 for d in strata.values() if d["mit"]["n"] and d["ohne"]["n"]),
            "mit_vergleichbar": used["mit"], "mit_gesamt": total_with, "ohne_vergleichbar": used["ohne"], "stunden": hours}


def matched_line(m: dict) -> str:
    return (f"matched within instance and tool (Mantel-Haenszel): " + (f"lift {m['lift'] * 100:+.1f} ± {m['standardfehler'] * 100:.1f} points" if m["lift"] is not None else "—")
            + f" over {m['schichten']} stratum/strata, {m['mit_vergleichbar']} of {m['mit_gesamt']} actions with a hint comparable"
            + (f" ({m['ohne_warnungen']} actions with a warning left out — the warnings line)" if m.get("ohne_warnungen") else "") + f" → {m['urteil']}")


def _rate(d: dict) -> dict:
    qm = d["mit"]["ok"] / d["mit"]["n"] if d["mit"]["n"] else None
    qo = d["ohne"]["ok"] / d["ohne"]["n"] if d["ohne"]["n"] else None
    if d["mit"]["n"] < AT_LEAST or d["ohne"]["n"] < AT_LEAST:
        verdict = f"too little data (at least {AT_LEAST} per side)"
    elif qm > qo + 0.05:
        verdict = "higher with hints — raw, not a verdict (see the matched and randomized lines)"
    elif qm < qo - 0.05:
        # 0.57.1: the raw comparison mixes populations (Simpson) — it is no verdict on the hints; the matched and the randomized lines are
        verdict = "lower with hints — raw, mixes instances and tools, not a verdict (see the matched and randomized lines)"
    else:
        verdict = "no measurable difference"
    return {"quote_mit": qm, "quote_ohne": qo, "lift": (qm - qo) if qm is not None and qo is not None else None, "urteil": verdict}


def line(l: dict) -> str:
    f = lambda q: "—" if q is None else f"{q * 100:.0f} %"
    return (f"Hint lift {l['stunden']:g} h: with hint {l['mit']['ok']}/{l['mit']['n']} ok ({f(l['quote_mit'])}), "
            f"without {l['ohne']['ok']}/{l['ohne']['n']} ok ({f(l['quote_ohne'])})"
            + (f", lift {l['lift'] * 100:+.0f} points" if l["lift"] is not None else "") + f" → {l['urteil']}")


NEW_DAYS = 7


def lift_by_age(hours: float = 24 * 7, viewer: str | None = None, new_days: float = NEW_DAYS) -> dict:
    """0.29.0: cold-start observation point — is a hint weaker while it is new? Per shown hint (pair): success minus the base rate of
    the tool (bandit.base_rate: success without a hint), split by the hint's age at the time it was shown (≤ new_days = "neu").
    The base rate removes the tool mix; what it cannot remove: new hints may come with new kinds of work (named, not hidden).
    A hint that no longer exists is counted as "unbekannt", not dropped."""
    from . import bandit
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    acc = {k: {"n": 0, "ok": 0, "vorteil": 0.0} for k in ("neu", "alt", "unbekannt")}
    born: dict[str, str | None] = {}
    for _, o, _g in g.recall("kind:experience (ok:yes OR ok:no)", limit=5000, viewer=viewer):
        v = o.data.get("before") or {}
        if o.ts < since or v.get("from_memory"):
            continue
        shown = [h for h in v.get("shown", []) if h.startswith(bandit.HINT_KINDS)]
        if not shown:
            continue
        tool = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        ok = _ok(o)  # 0.55.0: scorer.label — the same label as router and bandit
        p = bandit.base_rate(tool, o.instance)  # 0.70.1: the same expected rate the bandit books with
        for h in shown:
            if h not in born:
                hint = g.load(h)
                born[h] = hint.ts if hint else None
            if born[h] is None:
                k = "unbekannt"
            else:
                k = "neu" if (datetime.fromisoformat(o.ts) - datetime.fromisoformat(born[h])).total_seconds() <= new_days * 86400 else "alt"
            acc[k]["n"] += 1
            acc[k]["ok"] += 1 if ok else 0
            acc[k]["vorteil"] += (1 if ok else 0) - p
    for d in acc.values():
        d["vorteil"] = d["vorteil"] / d["n"] if d["n"] else None
    a, b = acc["neu"], acc["alt"]
    if a["n"] < AT_LEAST or b["n"] < AT_LEAST:
        verdict = f"too little data (at least {AT_LEAST} shown hints per age group)"
    elif a["vorteil"] < b["vorteil"] - 0.05:
        verdict = "new hints weaker — cold start is a real gap"
    elif a["vorteil"] > b["vorteil"] + 0.05:
        verdict = "new hints stronger"
    else:
        verdict = "no measurable cold-start gap"
    return {**acc, "urteil": verdict, "stunden": hours, "neu_tage": new_days}


def age_line(l: dict) -> str:
    f = lambda d: "—" if d["vorteil"] is None else f"{d['vorteil'] * 100:+.0f} points"
    return (f"Hints by age {l['stunden'] / 24:g} d: new (≤ {l['neu_tage']:g} d) {l['neu']['n']} shown, advantage over the tool's base rate "
            f"{f(l['neu'])}; older {l['alt']['n']} shown, {f(l['alt'])}"
            + (f"; {l['unbekannt']['n']} of hints that no longer exist" if l["unbekannt"]["n"] else "") + f" → {l['urteil']}")


def _randomized(hours: float, viewer: str | None, infra: bool = False):
    """Actions in which the ε-exploration could have happened (a candidate further back existed), with their label. Pure apart from reading."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    for o in _outcomes(since, viewer):
        v = o.data.get("before") or {}
        if o.ts < since or v.get("from_memory") or not v.get("rest_n") or not v.get("shown") or (infra and _infra_out(o)):
            continue
        yield o, v, _ok(o)


#: how many outcome-tagged experiences the randomized effects read at most (before 0.74.0 a literal 50000 — over 30 days more would be cut
#: silently; outcome_coverage reports the count against it)
OUTCOME_LIMIT = 50000


def _outcomes(since: str, viewer: str | None, outcome_only: bool = True):
    """The outcome-tagged experiences since `since`. 0.74.0: without a viewer straight from the database, no limit — before, the
    effects read g.recall(..., limit=50000), ranked by relevance, recency and importance: over 30 days a production copy had 59,724
    (01.12.2026), so the effects were computed on a ranked subset without saying so. With a viewer the ranked search remains, its cut
    named by outcome_coverage."""
    if viewer is not None:
        for _, o, _g in g.recall("kind:experience (ok:yes OR ok:no)" if outcome_only else "kind:experience", limit=OUTCOME_LIMIT,
                                 viewer=viewer):
            yield o
        return
    # outcome_only=False (error_hint_effect): every experience of the window — an action without an outcome tag still counts for the
    # window of the next actions (RECOVER_WINDOW)
    tag_sql = ("AND EXISTS (SELECT 1 FROM tag t WHERE t.object_id = o.id AND t.tag IN ('ok:yes', 'ok:no')) " if outcome_only else "")
    with g.reading() as con:
        ids = [r[0] for r in con.execute("SELECT o.id FROM object o WHERE o.kind = 'experience' AND o.mode = 'active' AND o.ts >= ? "
                                         + tag_sql + "ORDER BY o.ts", (since,))]
    for i in range(0, len(ids), g.VISIBLE_CHUNK):
        got = g.load_many(ids[i:i + g.VISIBLE_CHUNK])
        for oid in ids[i:i + g.VISIBLE_CHUNK]:
            if oid in got:
                yield got[oid]


def _infra_out(o) -> bool:
    """0.74.0: an action whose failure is a model-provider failure of a class left out of the router's TRAINING labels
    (infra_labels.EXCLUDE). The causal effects never drop it by default — the user's decision of 01.12.2026: the unfiltered effect
    is the primary, pre-registered intention-to-treat; the filtered one is secondary."""
    from . import infra_labels
    if not infra_labels.EXCLUDE or "ok:no" not in o.hashtags:
        return False
    return infra_labels.excluded(infra_labels.classify(o.data.get("error")))


def _with_filtered(result: dict, filtered) -> dict:
    """The filtered effect (provider failures of the training-excluded classes left out) beside the primary, unfiltered one."""
    from . import infra_labels
    if infra_labels.MODE == "on" and infra_labels.EXCLUDE:
        f = filtered()
        result["mit_infra_filter"] = f
        result["urteil"] += f" · secondary, without the provider failures left out of training ({', '.join(infra_labels.EXCLUDE)}): {f.get('urteil')}"
    return result


def outcome_coverage(hours: float = 24 * 30) -> dict:
    """0.74.0 (Codex round 3 for the Z7 paper): the randomized effects read only actions with an outcome (ok:yes/ok:no). This counts the
    actions they never see — held back or shown, without an outcome — and the outcome-tagged actions of the period against
    OUTCOME_LIMIT, so a cut is never silent."""
    import json as _json
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    with g.reading() as con:
        rows = con.execute("SELECT o.data, (SELECT COUNT(*) FROM tag t WHERE t.object_id = o.id AND t.tag IN ('ok:yes', 'ok:no')), o.instance, "
                           "(SELECT MIN(t.tag) FROM tag t WHERE t.object_id = o.id AND t.tag LIKE 'tool:%') "
                           "FROM object o WHERE o.kind = 'experience' AND o.mode = 'active' AND o.ts >= ?", (since,)).fetchall()
    out = {"held_back_without": 0, "held_back_with": 0, "shown_without": 0, "shown_with": 0, "with_outcome": 0, "limit": OUTCOME_LIMIT}
    strata: dict = {}
    for data, tagged, inst, tool in rows:
        out["with_outcome"] += bool(tagged)
        v = (_json.loads(data) if isinstance(data, str) else data or {}).get("before") or {}
        if "hold_probability" not in v or v.get("from_memory"):
            continue
        held = bool(v.get("held_back"))
        arm = "held_back" if held else "shown"
        out[f"{arm}_{'with' if tagged else 'without'}"] += 1
        c = strata.setdefault((inst or "?", tool, v.get("hold_probability")), {True: [0, 0], False: [0, 0]})[held]
        c[0] += not tagged
        c[1] += 1
    out["truncated"] = out["with_outcome"] > OUTCOME_LIMIT
    # the share without an outcome, held back − shown, Mantel-Haenszel within (instance, tool, hold probability) — the Z7 review
    # asked for it (unstratified 7.3 % vs 5.6 % on the production copy of 01.12.2026)
    num = den = var = 0.0
    for c in strata.values():
        (a1, n1), (a0, n0) = c[True], c[False]
        if not n1 or not n0:
            continue
        w = n1 * n0 / (n1 + n0)
        p1, p0 = a1 / n1, a0 / n0
        num, den = num + w * (p1 - p0), den + w
        var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    if den:
        d, se = num / den, math.sqrt(var) / den
        out["missing_difference"] = {"held_back_minus_shown": round(d, 4), "interval_95": [round(d - 1.96 * se, 4), round(d + 1.96 * se, 4)],
                                     "strata": sum(1 for c in strata.values() if c[True][1] and c[False][1])}
    return out


def coverage_line(c: dict) -> str:
    return (f"outcomes (30 d): held back {c['held_back_with']} with / {c['held_back_without']} without an outcome, shown {c['shown_with']} "
            f"with / {c['shown_without']} without — actions without one are in no randomized effect · {c['with_outcome']} actions with an "
            f"outcome; the effects read all of them (a viewer-limited call reads at most {c['limit']}"
            + (" — EXCEEDED for such a call)" if c["truncated"] else ")")
            + (f" · missing share held back − shown {c['missing_difference']['held_back_minus_shown'] * 100:+.1f} points "
               f"[{c['missing_difference']['interval_95'][0] * 100:+.1f}, {c['missing_difference']['interval_95'][1] * 100:+.1f}] "
               f"(stratified, {c['missing_difference']['strata']} strata)" if c.get("missing_difference") else ""))


def declared_shapes(hours: float = 168) -> dict:
    """0.74.0 (Z7, asked by the router work): how agents declared the hints shown before their actions (intuition.declare_used), per
    instance — none used, all used, mixed — and the used (action, hint) pairs. Without it this needed a database copy."""
    import json as _json
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    out: dict = {}
    with g.reading() as con:
        rows = con.execute("SELECT instance, data FROM object WHERE kind = 'experience' AND mode = 'active' AND ts >= ? "
                           "AND data LIKE '%\"declared\"%'", (since,)).fetchall()
    for inst, data in rows:
        dcl = (_json.loads(data) if isinstance(data, str) else data or {}).get("declared")
        if not isinstance(dcl, dict):
            continue
        used, unused = len(dcl.get("used") or []), len(dcl.get("unused") or [])
        c = out.setdefault(inst or "?", {"actions": 0, "none": 0, "all": 0, "mixed": 0, "used_pairs": 0, "ignored_ids": 0})
        c["actions"] += 1
        c["none" if not used else "all" if not unused else "mixed"] += 1
        c["used_pairs"] += used
        c["ignored_ids"] += len(dcl.get("ignored") or [])
    return out


def declared_line(d: dict) -> str:
    if not d:
        return "declared hint use (0.74.0): no action declared in the period"
    tot = {k: sum(c[k] for c in d.values()) for k in ("actions", "none", "all", "mixed", "used_pairs", "ignored_ids")}
    per = " · ".join(f"{i} {c['actions']} ({c['none']}/{c['all']}/{c['mixed']})" for i, c in sorted(d.items(), key=lambda x: -x[1]["actions"])[:6])
    return (f"declared hint use (0.74.0): {tot['actions']} actions — none used {tot['none']}, all {tot['all']}, mixed {tot['mixed']}; "
            f"{tot['used_pairs']} used pairs, {tot['ignored_ids']} ids not shown before · per instance (none/all/mixed): {per}")


ORDER_GUARD_MIN, ORDER_GUARD_LOWER = 500, -0.05  # Z7g guardrail: after ≥ 500 shuffled actions, a lower bound below −5 points stops it


def order_effect(hours: float = 24 * 30) -> dict:
    """Z7g harm guardrail: success of actions whose hints were shown in random order minus those shown as ranked (before.order.arm),
    Mantel-Haenszel within (instance, tool, order.probability), normal 95 % bound. Only eligible actions (≥ 2 shown hints, not held
    back) carry the arm; actions logged at probability 0 (the shuffle off) are no control — they were never randomised (the Z7 review
    of 01.12.2026: otherwise an off period with another base rate moves the guardrail, the hold-back Simpson case of 22.11.2026).
    Named limit: the bound is checked every night — a repeated look, so a false trip is more likely than 2.5 %; accepted for a harm
    guard, which errs towards stopping."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    strata: dict = {}
    for o in _outcomes(since, None):
        order = (o.data.get("before") or {}).get("order") or {}
        arm, prob = order.get("arm"), order.get("probability") or 0
        if arm not in ("shuffled", "ranked") or o.ts < since or not prob:
            continue
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        c = strata.setdefault((o.instance or "?", t, prob), {"shuffled": [0, 0], "ranked": [0, 0]})[arm]
        c[0] += _ok(o)
        c[1] += 1
    num = den = var = 0.0
    n_s = n_r = 0
    for c in strata.values():
        (a, n1), (b, n0) = c["shuffled"], c["ranked"]
        if not n1 or not n0:
            continue
        w = n1 * n0 / (n1 + n0)
        p1, p0 = a / n1, b / n0
        num, den = num + w * (p1 - p0), den + w
        var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        n_s, n_r = n_s + n1, n_r + n0
    if not den:
        return {"state": "no comparable actions", "shuffled": n_s, "ranked": n_r, "verdict": "order shuffle: no comparable actions yet"}
    d, se = num / den, math.sqrt(var) / den
    lower = d - 1.96 * se
    trip = n_s >= ORDER_GUARD_MIN and lower < ORDER_GUARD_LOWER
    return {"state": "measured", "difference": round(d, 4), "lower_95": round(lower, 4), "shuffled": n_s, "ranked": n_r, "trip": trip,
            "verdict": f"order shuffle (Z7g): shuffled − ranked {d * 100:+.1f} points, lower 95 % bound {lower * 100:+.1f} ({n_s} vs {n_r} "
                       f"actions); guardrail: stop if the bound is below {ORDER_GUARD_LOWER * 100:+.0f} after ≥ {ORDER_GUARD_MIN} shuffled"
                       + (" — TRIPPED" if trip else "")}


def exploration_effect(hours: float = 168, viewer: str | None = None, infra: bool = False) -> dict:
    """0.57.0: the one randomized experiment the VI runs — with probability ε the last hint slot goes to a random candidate from further
    back. Success of actions with exploration minus without, Mantel-Haenszel within (instance, tool, router), with its standard error.
    Negative = the ranked hint beats a random one (the ranking helps); about 0 = the ranking adds nothing over chance. Causal, because
    whether an action explores is a coin flip (Li et al. 2010, arXiv:1003.0146)."""
    strata: dict[tuple, dict] = {}
    for o, v, ok in _randomized(hours, viewer, infra):
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        c = strata.setdefault((o.instance or "?", t, v.get("router")), {True: [0, 0], False: [0, 0]})[bool(v.get("exploration"))]
        c[0] += ok
        c[1] += 1
    num = den = var = 0.0
    n_e = n_r = used = 0
    for c in strata.values():
        (a, n1), (b, n0) = c[True], c[False]
        if not n1 or not n0:
            continue
        w = n1 * n0 / (n1 + n0)
        p1, p0 = a / n1, b / n0
        num += w * (p1 - p0)
        den += w
        var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        n_e, n_r, used = n_e + n1, n_r + n0, used + 1
    if not den or n_e < 30:
        return {"zustand": "zu_wenig", "explorationen": n_e, "urteil": f"{n_e} exploration actions in comparable strata — at least 30 needed"}
    d, se = num / den, math.sqrt(var) / den
    verdict = ("the ranked hint beats a random candidate" if d < -2 * se else "a random candidate beats the ranked hint" if d > 2 * se
               else "no difference beyond 2 standard errors")
    res = {"zustand": "gemessen", "differenz": round(d, 4), "standardfehler": round(se, 4), "explorationen": n_e, "regulaer": n_r,
           "schichten": used, "urteil": f"exploration − regular {d * 100:+.1f} ± {se * 100:.1f} points ({n_e} vs {n_r} actions, {used} strata): {verdict}"}
    return res if infra else _with_filtered(res, lambda: exploration_effect(hours, viewer, infra=True))


def holdback_effect(hours: float = 24 * 30, viewer: str | None = None, infra: bool = False) -> dict:
    """0.61.0: the total effect of showing hints — over actions that had hints to show, those whose hints were held back by the coin flip
    (vorher.zurueckgehalten) against those that showed them. Success shown minus held back, Mantel-Haenszel within (instance, tool,
    hold probability), with its standard error. Positive = hints raise the success of an action. Causal, because holding back is random.
    Z7 (22.11.2026): the hold probability is part of the stratum — it is the randomisation's own parameter. Without it a change of the
    probability (0.05 → 0.2 on 16.11.2026) lets the period's base rate drift into the comparison: production copy 22.11.2026,
    (instance, tool) −3.9 ± 1.1 points, (instance, tool, hold probability) −0.1 ± 1.1 (Simpson's paradox)."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    strata: dict[tuple, dict] = {}
    for o in _outcomes(since, viewer):
        v = o.data.get("before") or {}
        if o.ts < since or v.get("from_memory") or "hold_probability" not in v or (infra and _infra_out(o)):
            continue
        held = bool(v.get("held_back"))
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        c = strata.setdefault((o.instance or "?", t, v.get("hold_probability")), {True: [0, 0], False: [0, 0]})[not held]
        c[0] += _ok(o)
        c[1] += 1
    num = den = var = 0.0
    bounds, uppers = [], []
    from statistics import NormalDist
    comparable = sum(bool(c[True][1] and c[False][1]) for c in strata.values())
    # Simultaneous Wilson bounds avoid a fictitious zero uncertainty when an arm has no failures.
    z = NormalDist().inv_cdf(1 - 0.05 / (2 * max(1, comparable)))
    def wilson(a, n, lower):
        p, z2 = a / n, z * z
        center = p + z2 / (2 * n)
        radius = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
        return (center - radius if lower else center + radius) / (1 + z2 / n)
    n_s = n_h = used = 0
    for c in strata.values():
        (a, n1), (b, n0) = c[True], c[False]
        if not n1 or not n0:
            continue
        w = n1 * n0 / (n1 + n0)
        p1, p0 = a / n1, b / n0
        bounds.append((w, wilson(a, n1, True) - wilson(b, n0, False)))
        uppers.append((w, wilson(a, n1, False) - wilson(b, n0, True)))
        num += w * (p1 - p0)
        den += w
        var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        n_s, n_h, used = n_s + n1, n_h + n0, used + 1
    if not den or n_h < 30:
        return {"zustand": "zu_wenig", "zurueckgehalten": n_h,
                "urteil": f"{n_h} actions with hints held back in comparable strata — at least 30 needed (about 5 % of the actions with hints)"}
    d, se = num / den, math.sqrt(var) / den
    lower, upper = sum(w * lo for w, lo in bounds) / den, sum(w * hi for w, hi in uppers) / den
    # One method (review 14.11.2026): the verdict follows the same simultaneous Wilson bounds the incubator uses. The normal 2-SE rule
    # disagreed with them when an arm had no failures (its normal SE is 0).
    verdict = ("hints raise the success of an action" if lower > 0 else "hints lower the success of an action" if upper < 0
               else "no difference beyond the simultaneous 95 % Wilson bounds")
    res = {"zustand": "gemessen", "differenz": round(d, 4), "standardfehler": round(se, 4), "gezeigt": n_s, "zurueckgehalten": n_h,
           "lower_95": lower, "upper_95": upper, "confidence_method": "simultaneous Wilson bounds within instance/tool strata",
           "schichten": used, "urteil": f"shown − held back {d * 100:+.1f} points, simultaneous 95 % bounds [{lower * 100:+.1f}, {upper * 100:+.1f}] "
                                         f"({n_s} vs {n_h} actions, {used} strata): {verdict}"}
    return res if infra else _with_filtered(res, lambda: holdback_effect(hours, viewer, infra=True))


def ips_lift(hours: float = 24 * 30, viewer: str | None = None, min_shown: int = 5) -> dict[str, dict]:
    """0.57.0: per hint, the effect of showing it, from the logged propensities (self-normalised inverse propensity scoring,
    Swaminathan & Joachims 2015): over the actions where it was offered with 0 < p < 1, the weighted success when shown (weight 1/p)
    minus when not shown (weight 1/(1 − p)). Only the randomized offers count — a hint that was always shown has no counterfactual."""
    acc: dict[str, list[float]] = {}
    for _o, v, ok in _randomized(hours, viewer):
        shown = set(v.get("shown") or [])
        for h, p in (v.get("offer") or {}).items():
            if not 0.0 < p < 1.0:
                continue
            a = acc.setdefault(h, [0.0, 0.0, 0.0, 0.0, 0])  # yes-weighted shown, weight shown, yes-weighted not shown, weight not, n shown
            if h in shown:
                a[0] += ok / p
                a[1] += 1 / p
                a[4] += 1
            else:
                a[2] += ok / (1 - p)
                a[3] += 1 / (1 - p)
    out = {}
    for h, (ys, ws, yn, wn, n) in acc.items():
        if n >= min_shown and ws and wn:
            out[h] = {"lift": round(ys / ws - yn / wn, 4), "gezeigt": n}
    return out


def arm_effect(since: str | None = None, viewer: str | None = None) -> dict:
    """0.58.0: the randomized test of the LLM weight layer — actions ranked with the layer (arm llm) minus without (arm basis), Mantel-
    Haenszel within (instance, tool). Which arm an action is in is a coin flip (weight_writer.AB_SHARE), so the difference is causal."""
    strata: dict[tuple, dict] = {}
    for _, o, _g in g.recall("kind:experience (ok:yes OR ok:no)", limit=50000, viewer=viewer):
        v = o.data.get("before") or {}
        a = v.get("arm")
        if a not in ("llm", "basis") or (since and o.ts < since) or v.get("from_memory"):
            continue
        t = next((x[5:] for x in o.hashtags if x.startswith("tool:")), "?")
        c = strata.setdefault((o.instance or "?", t), {"llm": [0, 0], "basis": [0, 0]})[a]
        c[0] += _ok(o)
        c[1] += 1
    num = den = var = 0.0
    n_l = n_b = 0
    for c in strata.values():
        (a1, n1), (b0, n0) = c["llm"], c["basis"]
        if not n1 or not n0:
            continue
        w = n1 * n0 / (n1 + n0)
        p1, p0 = a1 / n1, b0 / n0
        num += w * (p1 - p0)
        den += w
        var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        n_l, n_b = n_l + n1, n_b + n0
    if not den:
        return {"zustand": "zu_wenig", "llm": n_l, "basis": n_b, "urteil": "no comparable actions in both arms yet"}
    d, se = num / den, math.sqrt(var) / den
    return {"zustand": "gemessen", "differenz": round(d, 4), "standardfehler": round(se, 4), "llm": n_l, "basis": n_b,
            "urteil": f"with LLM layer − without {d * 100:+.1f} ± {se * 100:.1f} points ({n_l} vs {n_b} actions)"}


#: 0.63.0: an error is recovered when the next action with the same tool in the same conversation succeeds, within this many actions
RECOVER_WINDOW = 3


def error_hint_effect(hours: float = 24 * 30, viewer: str | None = None) -> dict:
    """0.63.0: the effect of what vi_after shows after a failed action (intuition.error_hints). Over failures that had error hints to show,
    those whose hints were held back by the coin flip (fehler_zurueckgehalten) against those that showed them; the outcome is recovery —
    the next action with the same tool in the same conversation, within RECOVER_WINDOW actions, succeeds. A failure without such a retry
    is counted as "no retry", not as either. Mantel-Haenszel within (instance, tool). Causal, because holding back is random."""
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    convs: dict[str, list] = {}
    # 84's finding C1 (04.12.2026): this read a ranked cut g.recall("kind:experience", limit=50000) — over 30 days production holds
    # more experiences than that, so the effect was computed on a relevance-ranked subset without saying so (as the other effects
    # before 4cd08499). Now every experience of the window, from the database (with a viewer: the ranked search, as _outcomes)
    for o in _outcomes(since, viewer, outcome_only=False):
        if o.ts >= since and o.conversation:
            convs.setdefault(o.conversation, []).append(o)
    # 84's C2 (04.12.2026): strata are (instance, tool, error_hold_probability), as order_effect and holdback_effect; the standard error
    # is clustered by conversation (several failures share one); next to the outcome among retries ("recovery") an unconditional one:
    # recovered_all = 1 when a same-tool action among the next RECOVER_WINDOW non-memory actions succeeds, else 0 (no retry counts 0)
    units = []  # (stratum, shown, conversation, y_retry or None, y_all, next_without_outcome)
    for conv, acts in convs.items():
        acts.sort(key=lambda x: x.ts)
        for i, o in enumerate(acts):
            if "error_hints" not in o.data or "error_hold_probability" not in o.data:
                continue
            t = next((x for x in o.hashtags if x.startswith("tool:")), "tool:?")
            later = [a for a in acts[i + 1:] if not (a.data.get("before") or {}).get("from_memory")][:RECOVER_WINDOW]  # answered from memory: no action
            nxt = next((a for a in later if t in a.hashtags and ("ok:yes" in a.hashtags or "ok:no" in a.hashtags)), None)
            unknown = bool(later) and not ("ok:yes" in later[0].hashtags or "ok:no" in later[0].hashtags)
            try:
                prob = round(float(o.data.get("error_hold_probability")), 4)
            except (TypeError, ValueError):
                prob = None
            y = None if nxt is None else int("ok:yes" in nxt.hashtags)
            units.append(((o.instance or "?", t, prob), not o.data.get("error_held_back"), conv, y, int(y == 1), unknown))
    no_retry = sum(1 for u in units if u[3] is None)

    def mh(rows):
        """Mantel-Haenszel risk difference over strata with both arms; SE independent and clustered by conversation."""
        st: dict[tuple, dict] = {}
        for key, shown, conv, y in rows:
            st.setdefault(key, {True: [], False: []})[shown].append((conv, y))
        num = den = var = 0.0
        n1t = n0t = used = 0
        contrib: dict[str, float] = {}
        for c in st.values():
            a1, a0 = c[True], c[False]
            if not a1 or not a0:
                continue
            n1, n0 = len(a1), len(a0)
            p1, p0 = sum(y for _c, y in a1) / n1, sum(y for _c, y in a0) / n0
            w = n1 * n0 / (n1 + n0)
            num, den = num + w * (p1 - p0), den + w
            var += w * w * (p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
            for cv, y in a1:  # linearised contribution of each failure, summed per conversation
                contrib[cv] = contrib.get(cv, 0.0) + w * (y - p1) / n1
            for cv, y in a0:
                contrib[cv] = contrib.get(cv, 0.0) - w * (y - p0) / n0
            n1t, n0t, used = n1t + n1, n0t + n0, used + 1
        if not den:
            return None
        k = len(contrib)
        vc = sum(v * v for v in contrib.values()) * (k / (k - 1) if k > 1 else 1.0)
        return {"d": num / den, "se": math.sqrt(var) / den, "se_cluster": math.sqrt(vc) / den, "n1": n1t, "n0": n0t, "strata": used,
                "clusters": k}

    cond = mh([(u[0], u[1], u[2], u[3]) for u in units if u[3] is not None])
    allr = mh([(u[0], u[1], u[2], u[4]) for u in units])
    arms = {}
    for name, flag in (("shown", True), ("held_back", False)):
        us = [u for u in units if u[1] is flag]
        arms[name] = {"failures": len(us), "retry_share": round(sum(1 for u in us if u[3] is not None) / len(us), 4) if us else None,
                      "next_without_outcome": sum(1 for u in us if u[5])}
    n_h = cond["n0"] if cond else 0
    shown_total = cond["n1"] if cond else sum(1 for u in units if u[1] and u[3] is not None)
    if cond is None or n_h < 30:
        return {"zustand": "zu_wenig", "zurueckgehalten": n_h, "gezeigt": shown_total, "ohne_wiederholung": no_retry, "arms": arms,
                "urteil": f"{n_h} failures with error hints held back in comparable strata — at least 30 needed ({shown_total} shown, "
                          f"{no_retry} without a retry of the same tool)"}
    d, se = cond["d"], cond["se_cluster"]
    verdict = ("error hints raise recovery" if d > 2 * se else "error hints lower recovery" if d < -2 * se
               else "no difference beyond 2 standard errors")
    un = {"differenz": round(allr["d"], 4), "standardfehler": round(allr["se_cluster"], 4), "gezeigt": allr["n1"],
          "zurueckgehalten": allr["n0"]} if allr else None
    return {"zustand": "gemessen", "differenz": round(d, 4), "standardfehler": round(se, 4),
            "standardfehler_unabhaengig": round(cond["se"], 4), "gezeigt": cond["n1"], "zurueckgehalten": n_h,
            "ohne_wiederholung": no_retry, "schichten": cond["strata"], "konversationen": cond["clusters"], "unbedingt": un, "arms": arms,
            "urteil": f"recovery shown − held back {d * 100:+.1f} ± {se * 100:.1f} points (SE clustered by {cond['clusters']} conversations; "
                      f"{cond['n1']} vs {n_h} failures, {cond['strata']} strata of instance, tool and hold probability, {no_retry} without a "
                      f"retry): {verdict}"
                      + (f" · unconditional (no retry = not recovered) {un['differenz'] * 100:+.1f} ± {un['standardfehler'] * 100:.1f}" if un else "")
                      + f" · retry share shown {arms['shown']['retry_share']} / held back {arms['held_back']['retry_share']}, next action "
                        f"without an outcome {arms['shown']['next_without_outcome']} / {arms['held_back']['next_without_outcome']}"}


def nudge_effect(hours: float = 24 * 30, viewer: str | None = None) -> dict:
    """0.68.0: the A/B test of the feedback request (intuition.nudge_arm, per conversation). Per arm: actions, conversations, shown hints,
    hints with the agent's own feedback (vi_feedback or vi_after used) and successful actions. The arms are assigned per conversation,
    so actions within one are not independent: the standard error is computed over conversations (each conversation one unit), not
    over actions. Actions before the test (no vorher.nudge) are left out."""
    import math
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    conv: dict[str, dict] = {}
    for _, o, _g in g.recall("kind:experience (ok:yes OR ok:no)", limit=50000, viewer=viewer):
        v = o.data.get("before") or {}
        arm = v.get("nudge")
        if o.ts < since or arm not in ("on", "off"):
            continue
        shown = list(v.get("shown") or [])
        fb = set(o.data.get("feedback") or {}) | set((o.data.get("declared") or {}).get("used") or [])
        c = conv.setdefault(o.conversation or o.id, {"arm": arm, "actions": 0, "ok": 0, "shown": 0, "feedback": 0})
        c["actions"] += 1
        c["ok"] += "ok:yes" in o.hashtags
        c["shown"] += len(shown)
        c["feedback"] += len(fb & set(shown))
    out: dict = {}
    for arm in ("on", "off"):
        cs = [c for c in conv.values() if c["arm"] == arm]
        rates = [(c["feedback"] / c["shown"], c["ok"] / c["actions"]) for c in cs if c["shown"]]
        n = len(rates)

        def mean_se(xs):
            if not xs:
                return None, None
            m = sum(xs) / len(xs)
            se = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs)) if len(xs) > 1 else None
            return m, se
        fr, fr_se = mean_se([r[0] for r in rates])
        sr, sr_se = mean_se([r[1] for r in rates])
        out[arm] = {"conversations": n, "actions": sum(c["actions"] for c in cs), "shown": sum(c["shown"] for c in cs),
                    "feedback": sum(c["feedback"] for c in cs), "feedback_rate": fr, "feedback_se": fr_se, "success": sr, "success_se": sr_se}
    on, off = out["on"], out["off"]
    if min(on["conversations"], off["conversations"]) < 20:
        out["verdict"] = (f"too few conversations — asked {on['conversations']}, not asked {off['conversations']} (at least 20 each); "
                          f"hints with feedback {on['feedback']}/{on['shown']} vs {off['feedback']}/{off['shown']}")
        return out

    def diff(a, b, sa, sb):
        se = math.sqrt((sa or 0) ** 2 + (sb or 0) ** 2)
        return a - b, se
    d_fb, se_fb = diff(on["feedback_rate"], off["feedback_rate"], on["feedback_se"], off["feedback_se"])
    d_ok, se_ok = diff(on["success"], off["success"], on["success_se"], off["success_se"])
    out.update(feedback_diff=d_fb, feedback_diff_se=se_fb, success_diff=d_ok, success_diff_se=se_ok)
    out["verdict"] = (f"asking − not asking: feedback {d_fb * 100:+.1f} ± {se_fb * 100:.1f} points of shown hints, success "
                      f"{d_ok * 100:+.1f} ± {se_ok * 100:.1f} points ({on['conversations']} vs {off['conversations']} conversations, "
                      "standard errors over conversations)")
    return out
