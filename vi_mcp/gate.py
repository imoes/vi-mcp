"""Z7i (L2): an abstention gate on the hints before an action — gate-v1, as pre-registered in docs/PREREG_Z7H_ERROR_HINTS_AND_GATE.md
§2.2 and §2.10 (84's spec, d0789af4/f1e8271a). Off by default; switching it on is the user's decision.

A candidate h of the ungated ranking (the HINT_BUDGET places the hint list would show) passes iff (G1 ∧ G2) ∨ G3:
  G1, specificity: h shares with the action a trigger that is not the tool, the tool's skill, topic:ssh or a common word
      (intuition.GENERIC_SHELL_WORDS) — the 0.49.0 rule for shells, extended to every tool: a host, a program (topic:<command> of a
      shell command), an error: tag or a context hashtag of the client. Logged as the list of matched kinds ([] = fails).
  G2, evidence of use: lower80 ≥ τ, where lower80 is the 20th percentile of Beta(m·S + used, (1−m)·S + shown − used), S = 5,
      m = the declared use rate of h's kind (use_rate.kind_rates), used/shown = h's declared-use counters (use_rate.counter).
  G3, strong match without evidence (the cold start): h carries an error: trigger of the action, or a host: trigger AND a program
      trigger (topic:<command> of a shell command; a tool without a command has no program, so only the error: branch).
A removed place stays empty — no hint moves up. The ε slot draws from the same pool as without the gate (regular places after the budget
and the explore-only material), so its propensities stay those of 0.57.0, with the gated list as the certain places.

Stages (config gate_stage): off — nothing is computed or logged; shadow — every conversation is control, the verdict is only logged (the
hints shown are exactly those without the gate, and no random number is drawn); randomised — per conversation a stable hash
"gate|<conversation>" < gate_share puts it in the arm "gate", else "control"; an action without a conversation is not gated (arm
"no_conversation", counted). randomised needs gate_tau: without it the stage falls back to shadow, named in the log and in vi_stats.

Logged on the action (data.before.gate): {rule, stage, arm, tau, tool_class, cand: [{id, g1, lower80, g3}], shown_ids, gated_ids}
  tool_class shell (intuition.SHELL_TOOLS) | other
  cand     the ungated places plus an ε pick (marked "pick": "epsilon"), so every shown hint has its verdict; g1 = the kinds of the
           matched specific triggers (host, error, program, context, …), [] when G1 fails
  shown_ids  the places the display is built from after the gate (control/shadow: the ungated places; gate: the kept ones)
  gated_ids  the places the gate removed (gate) or would remove at tau (control); None while tau is not set (shadow without tau)

vi_after records data.before_received = yes | timeout | error (the hook: did it receive the vi_before answer?). Only "yes" actions are units.

The shadow aggregate (`summary`, vi_stats C, `as_json`): counts and quantiles only, from actions with before_received == yes and a gate
record of the asked stage; the ε pick's pairs apart (epsilon_pairs, epsilon_used), never in what follows; per τ in TAU_GRID: shown pairs, would-remove pairs, and among the pairs of declared actions (data.declared
present) how many were declared used, kept vs removed; per tool class (shell / other) the pairs, the G1 passes per matched kind
(host, error, program, context, other) and the G3 count; the quantiles QUANTILES of lower80 over shown pairs; the null share = shown pairs
without a verdict (no cand entry or no lower80). Declared-used = hint ∈ data.declared.used ∩ before.shown — data.declared is written by
vi_after(used=…) and by vi_feedback(before_id, used=…); an action without it is "not declared", and its pairs count as shown, never as
"not used"."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timedelta, timezone

from . import memory as g

RULE = "gate-v1"
STAGES = ("off", "shadow", "randomised")
#: config gate_stage — off by default; the user switches it on
STAGE = "off"
#: config gate_share — the share of conversations in the arm "gate" while randomised (1:1 = 0.5, the most)
SHARE = 0.5
#: config gate_tau — set from the stage-S aggregate by the pre-registered τ rule; None = not set (randomised then runs as shadow)
TAU: float | None = None
TAU_GRID = (0.02, 0.05, 0.10, 0.15, 0.20)
QUANTILES = (0.10, 0.25, 0.50, 0.75, 0.90)
LOWER_Q = 0.20
RECEIVED = ("yes", "timeout", "error")
#: the kinds of a G1 match counted in the aggregate; any other kind (e.g. skill) is counted as "other"
G1_KINDS = ("host", "error", "program", "context", "other")


def effective_stage() -> tuple[str, str | None]:
    """The stage that runs and, when it differs from the configured one, why."""
    if STAGE == "randomised" and TAU is None:
        return "shadow", "gate_stage randomised without gate_tau — runs as shadow until τ is set from the stage-S aggregate"
    return (STAGE if STAGE in STAGES else "off"), None


# ---- the Beta quantile, pure Python (no scipy on the server) --------------------------------------------------------------------------

def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function (modified Lentz; Numerical Recipes 3rd ed. §6.4)."""
    tiny, eps = 1e-300, 1e-15
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def beta_cdf(x: float, a: float, b: float) -> float:
    """The regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(ln_front) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln_front) * _betacf(b, a, 1.0 - x) / b


def beta_ppf(q: float, a: float, b: float) -> float:
    """The q-quantile of Beta(a, b), a, b > 0: bisection on I_x(a, b) (monotone), to 1e-12 in x."""
    if not (0.0 < q < 1.0) or a <= 0 or b <= 0:
        raise ValueError("beta_ppf needs 0 < q < 1 and a, b > 0")
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if beta_cdf(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    return (lo + hi) / 2.0


# ---- the rule ---------------------------------------------------------------------------------------------------------------------------

def lower80(o: g.MemoryObject, rates=None) -> float:
    from . import use_rate
    per_kind, overall = rates or use_rate.kind_rates()
    m = min(max(per_kind.get(use_rate.kind_of(o.id), overall), 1e-6), 1 - 1e-6)
    used, shown = use_rate.counter(o)
    used = min(max(used, 0), max(shown, 0))
    return beta_ppf(LOWER_Q, m * use_rate.PRIOR_S + used, (1.0 - m) * use_rate.PRIOR_S + shown - used)


def _programs(triggers: list[str], tool: str, context=()) -> set[str]:
    """The program triggers: topic:<command> of a shell command — never a context hashtag (the same definition in G1 and G3)."""
    from . import intuition
    if tool not in intuition.SHELL_TOOLS:
        return set()
    return {t for t in triggers if t.startswith("topic:") and t[6:] not in intuition.GENERIC_SHELL_WORDS and t != "topic:ssh"
            and t not in set(context or ())}


def _kind(t: str, programs: set[str], context: set[str]) -> str:
    """What a matched specific trigger is: host, error, program, context — else its own kind (e.g. skill for a known command's area)."""
    if t.startswith("host:"):
        return "host"
    if t.startswith("error:"):
        return "error"
    if t in programs:
        return "program"
    if t in context:
        return "context"
    return t.split(":", 1)[0]


def general(tool: str) -> set[str]:
    """What never counts as specific — for every tool (0.49.0 had it for shells only)."""
    from . import intuition
    return {f"tool:{tool}", f"skill:{tool.split('_')[0]}", "topic:ssh"} | {f"topic:{w}" for w in intuition.GENERIC_SHELL_WORDS}


def verdict(o: g.MemoryObject, triggers: list[str], tool: str, rates=None, context=()) -> dict:
    """{id, g1, lower80, g3} for one candidate (G2 needs τ, so it is not decided here). g1 names the kinds of the matched specific
    triggers (host, error, program, context, …; [] = G1 fails) — so a client whose broad context tags carry G1 is visible (84, 04.12)."""
    tags = set(o.hashtags)
    ctx = {t for t in context or () if isinstance(t, str)}
    programs = _programs(triggers, tool, ctx)
    specific = set(triggers) - general(tool)
    errors = {t for t in triggers if t.startswith("error:")}
    hosts = {t for t in triggers if t.startswith("host:")}
    g3 = bool(errors & tags) or bool((hosts & tags) and (programs & tags))
    try:
        lo = round(lower80(o, rates), 6)
    except (ValueError, ZeroDivisionError, OverflowError):
        lo = None
    return {"id": o.id, "g1": sorted({_kind(t, programs, ctx) for t in specific & tags}), "lower80": lo, "g3": g3}


def passes(v: dict, tau: float) -> bool:
    return bool((v["g1"] and v["lower80"] is not None and v["lower80"] >= tau) or v["g3"])


def arm(conversation: str | None, stage: str) -> str:
    if stage == "shadow":
        return "control"
    if not conversation:
        return "no_conversation"
    x = int(hashlib.sha256(f"gate|{conversation}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "gate" if x < SHARE else "control"


def decide(places: list, triggers: list[str], tool: str, conversation: str | None, context=()) -> tuple[list, dict | None]:
    """The places after the gate and the record for data.before.gate; (places, None) while off. Draws no random number."""
    stage, _why = effective_stage()
    if stage == "off" or not places:
        return places, None
    from . import use_rate
    rates = use_rate.kind_rates()
    cand = [verdict(o, triggers, tool, rates, context) for o in places]
    a = arm(conversation, stage)
    tau = TAU  # set in randomised (effective_stage); in shadow it may be set or None
    would_remove = [v["id"] for v in cand if not passes(v, tau)] if tau is not None else None
    kept = [o for o, v in zip(places, cand) if a != "gate" or passes(v, tau)]
    from . import intuition
    rec = {"rule": RULE, "stage": stage, "arm": a, "tau": tau, "tool_class": "shell" if tool in intuition.SHELL_TOOLS else "other",
           "cand": cand, "shown_ids": [o.id for o in kept], "gated_ids": would_remove}
    return kept, rec


def add_pick(rec: dict | None, o, triggers: list[str], tool: str, context=()) -> None:
    """The ε pick gets its verdict too (it is never gated: exploration keeps its propensities); marked "pick": "epsilon"."""
    if rec is not None and o is not None and all(v["id"] != o.id for v in rec["cand"]):
        rec["cand"].append({**verdict(o, triggers, tool, None, context), "pick": "epsilon"})


# ---- the shadow aggregate ---------------------------------------------------------------------------------------------------------------

def _quantiles(xs: list[float]) -> dict[str, float | None]:
    xs = sorted(xs)
    if not xs:
        return {f"q{int(q * 100)}": None for q in QUANTILES}
    out = {}
    for q in QUANTILES:  # linear interpolation between order statistics (type 7, the numpy default)
        h = (len(xs) - 1) * q
        lo = math.floor(h)
        out[f"q{int(q * 100)}"] = round(xs[lo] + (h - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo]), 6)
    return out


def summary(days: float = 7.0, stage: str = "shadow") -> dict:
    """Counts and quantiles only (no text, no ids). Read-only."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    with g.reading() as con:
        rows = con.execute("SELECT data FROM object WHERE kind = 'experience' AND ts >= ? AND data LIKE ?",
                           (since, '%"rule": "' + RULE + '"%')).fetchall()
    received = {k: 0 for k in RECEIVED + ("missing", "invalid")}
    other_stage = units = declared_actions = shown_pairs = null_pairs = epsilon_pairs = epsilon_used = 0
    lows: list[float] = []
    #: per tool class (PREREG_Z7H §2.10 b/c, 84): pairs with a verdict, G1 passes per matched kind, G3 count
    classes = {c: {"pairs": 0, "g1_any": 0, "g1": {k: 0 for k in G1_KINDS}, "g3": 0} for c in ("shell", "other", "unknown")}
    per = {t: {"shown_pairs": 0, "would_remove": 0, "declared_pairs": 0, "declared_removed": 0, "used_kept": 0, "used_removed": 0}
           for t in TAU_GRID}
    for (data,) in rows:
        d = json.loads(data)
        before = d.get("before") or {}
        rec = before.get("gate")
        if not isinstance(rec, dict) or rec.get("rule") != RULE:
            continue
        if rec.get("stage") != stage:
            other_stage += 1
            continue
        r = d.get("before_received")
        received[r if r in RECEIVED else ("missing" if r is None else "invalid")] += 1
        if r != "yes":
            continue
        units += 1
        shown = [h for h in before.get("shown") or [] if isinstance(h, str)]
        dec = d.get("declared")
        declared = isinstance(dec, dict) and isinstance(dec.get("used"), list)
        used = set(dec["used"]) & set(shown) if declared else set()
        declared_actions += declared
        verdicts = {v.get("id"): v for v in rec.get("cand") or [] if isinstance(v, dict)}
        for h in shown:
            v = verdicts.get(h)
            if v is not None and v.get("pick") == "epsilon":  # never gated: apart from the pairs the gate decides (84, 04.12)
                epsilon_pairs += 1
                epsilon_used += h in used
                continue
            shown_pairs += 1
            if v is None or not isinstance(v.get("lower80"), (int, float)):
                null_pairs += 1
                continue
            lows.append(float(v["lower80"]))
            tc = classes[rec.get("tool_class") if rec.get("tool_class") in ("shell", "other") else "unknown"]
            tc["pairs"] += 1
            kinds = v.get("g1") if isinstance(v.get("g1"), list) else []
            tc["g1_any"] += bool(kinds)
            for k in {k if k in G1_KINDS else "other" for k in kinds}:
                tc["g1"][k] += 1
            tc["g3"] += bool(v.get("g3"))
            for t in TAU_GRID:
                removed = not passes({"g1": bool(v.get("g1")), "lower80": float(v["lower80"]), "g3": bool(v.get("g3"))}, t)
                p = per[t]
                p["shown_pairs"] += 1
                p["would_remove"] += removed
                if declared:
                    p["declared_pairs"] += 1
                    p["declared_removed"] += removed
                    p["used_removed" if removed else "used_kept"] += h in used
    return {"rule": RULE, "stage": stage, "days": days, "units": units, "before_received": received, "other_stage": other_stage,
            "declared_actions": declared_actions, "shown_pairs": shown_pairs, "null_pairs": null_pairs,
            "epsilon_pairs": epsilon_pairs, "epsilon_used": epsilon_used,
            "null_share": round(null_pairs / shown_pairs, 4) if shown_pairs else None, "lower80": _quantiles(lows),
            "tau": {f"{t:.2f}": p for t, p in per.items()}, "tool_class": classes}


def as_json(days: float = 7.0, stage: str = "shadow") -> str:
    return json.dumps(summary(days, stage), ensure_ascii=False, sort_keys=True)


def _rate(a: int, b: int) -> str:
    return f"{100 * a / b:.1f} %" if b else "—"


def head() -> str:
    """The stage as it runs, and why it differs from the configured one (start-up log, first part of the vi_stats line)."""
    stage, why = effective_stage()
    return (f"abstention gate (Z7i, {RULE}): stage {stage}" + (f", share {SHARE:g}, τ {TAU:g}" if stage == "randomised" else "")
            + (f" — {why}" if why else "") + (" (config gate_stage; off by default)" if STAGE == "off" else ""))


def line(days: float = 7.0) -> str:
    """vi_stats C: the stage, and the stage-S aggregate per τ (counts and rates only)."""
    head_ = head()
    if STAGE not in STAGES[1:]:
        return head_
    s = summary(days, "shadow")
    if not s["units"]:
        rc = s["before_received"]
        return head_ + f" · stage S: no unit yet (before_received yes {rc['yes']}, timeout {rc['timeout']}, error {rc['error']}, " \
                      f"missing {rc['missing']})"
    parts = []
    for t, p in s["tau"].items():
        kept_pairs = p["declared_pairs"] - p["declared_removed"]
        parts.append(f"τ {t}: removes {_rate(p['would_remove'], p['shown_pairs'])} of shown pairs, used kept "
                     f"{_rate(p['used_kept'], kept_pairs)} vs removed {_rate(p['used_removed'], p['declared_removed'])}")
    q = s["lower80"]
    return (head_ + f" · stage S, {days:g} d: {s['units']} units (before_received yes), {s['declared_actions']} declared, "
            f"{s['shown_pairs']} shown pairs, null share {s['null_share'] if s['null_share'] is not None else '—'} · lower80 q10/q50/q90 "
            f"{q['q10']}/{q['q50']}/{q['q90']} · " + " · ".join(parts))
