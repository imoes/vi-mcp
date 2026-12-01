"""0.74.0: failures of the agent's model provider are not a failure of the action — classified, counted, and kept out of the router's
labels only for classes that passed the arm check. The user (29.11.2026, answering "Sollen solche Infrastruktur-Ausfälle aus den
Trainingsdaten des Routers herausgenommen werden?"): "Ja, herausnehmen (Empfohlen)"; the option text named "Fehlercodes wie 402, 405,
5xx, Zeitüberschreitung" as examples, provider failures stay counted and visible. The rule was reviewed before any code and before any
count against the Z7 criteria R1–R7 (REVIEW_INFRA_EXCLUSION, round of 01.12.2026):

- By cause, never by time window, project, instance or client (R1): the stored error text (data.error, the whole of it, case-insensitive)
  carries the model client's exception class (PROVIDER_MARKERS) and one of the provider CLASSES. Endpoint paths or vendor names are no
  marker: they occur in task failures (an agent working on a model server, a failing `pip install`).
- A refused request (HTTP 400, context length) is never infrastructure: hints lengthen the prompt, so it may depend on the treatment —
  counted as "request". 401/403 are counted as "auth" and stay in (a wrong token can be the setup's fault). An ok:no without an error
  text stays in, counted as "no_error_text".
- A class is EXCLUDED only after the arm check (R2, arm_check): for every randomisation (hints shown vs held back, ε-exploration vs
  ranked, use-rate arm, weight-layer arm) the simultaneous 95 % interval of the difference of its share must lie within ±1 percentage
  point (equivalence, fixed before any count). Until then EXCLUDE is empty: the rule classifies and counts and changes no label.
- Nothing silent (R3): the experience, its ok: tag and data stay as they are; each class is counted per instance with the rule version
  (COUNTS), shown by vi_model and vi_stats.
"""
from __future__ import annotations

import math
import re
from statistics import NormalDist

RULE_VERSION = "infra-v1"
#: the model client's own exception class, and the quota refusal of one provider (both name the provider, never the task)
PROVIDER_MARKERS = ("llminvocationerror", "insufficient prepaid", "insufficient_quota")
CLASSES = {  # provider classes, in the order they are tested
    "quota": re.compile(r"(?<!\d)402(?!\d)|insufficient prepaid|insufficient_quota"),
    "method": re.compile(r"(?<!\d)405(?!\d)|method not allowed"),
    "server": re.compile(r"(?<!\d)50[0234](?!\d)|bad gateway|service unavailable|gateway timeout|internal server error"),
    "timeout": re.compile(r"timed out|timeouterror|readtimeout|etimedout|read timeout"),
    "connection": re.compile(r"connection refused|econnrefused|name or service not known|temporary failure in name resolution|"
                             r"connection reset"),
}
REQUEST = re.compile(r"(?<!\d)400(?!\d)|context length|maximum context|too many tokens|context_length_exceeded")
AUTH = re.compile(r"(?<!\d)40[13](?!\d)|unauthorized|forbidden")
#: classes never excluded, whatever the arm check says
KEPT = ("task", "no_error_text", "request", "auth", "provider_other")

#: switch (config router_infra_exclusion): "off" = training exactly as before; "on" = classify, count, exclude the classes in EXCLUDE
MODE = "off"
#: classes left out of the router's TRAINING labels (config router_infra_classes). The user's decision of 01.12.2026 ("Wie empfohlen",
#: the Z7 recommendation REVIEW_INFRA_EXCLUSION b1ffeb98): quota (402) and method (405). This departs from the pre-set rule (±1 point
#: equivalence for every randomisation), named as POST HOC: that margin was infeasible at this n (production copy 01.12.2026: no class
#: within ±1 point, e.g. quota held back [−2.3, +2.9] points, stratified) — the reviewer's own admission. The causal effects are not
#: filtered by it (metrics: unfiltered primary, filtered secondary).
DEFAULT_EXCLUDE = ("quota", "method")
EXCLUDE: tuple[str, ...] = DEFAULT_EXCLUDE
#: provider classes kept in training and reported as a sensitivity analysis (decision of 01.12.2026)
SENSITIVITY = ("server",)
EQUIVALENCE = 0.01  # ±1 percentage point
#: the last counts of a training pass: {"rule", "mode", "exclude", "by_class": {class: {instance: n}}, "excluded": n, "observations": n}
COUNTS: dict = {}


def classify(error: str | None) -> str:
    """The class of one failed action's error text. Pure."""
    text = (error or "").lower()
    if not text.strip():
        return "no_error_text"
    if REQUEST.search(text):
        return "request"
    if not any(m in text for m in PROVIDER_MARKERS):
        return "task"
    if AUTH.search(text) and not CLASSES["quota"].search(text):
        return "auth"
    for name, rx in CLASSES.items():
        if rx.search(text):
            return name
    return "provider_other"


def excluded(cls: str) -> bool:
    return MODE == "on" and cls in EXCLUDE and cls not in KEPT


def begin() -> dict:
    """A fresh count for one training pass."""
    COUNTS.clear()
    COUNTS.update({"rule": RULE_VERSION, "mode": MODE, "exclude": list(EXCLUDE), "by_class": {}, "excluded": 0, "observations": 0})
    return COUNTS


def note(cls: str, instance: str | None, dropped: bool) -> None:
    per = COUNTS.setdefault("by_class", {}).setdefault(cls, {})
    per[instance or "?"] = per.get(instance or "?", 0) + 1
    COUNTS["excluded"] = COUNTS.get("excluded", 0) + dropped


def lines(c: dict | None = None) -> list[str]:
    """The counts for vi_model / vi_stats — per class with its instances; nothing left out."""
    c = c if c is not None else COUNTS
    if not c:
        return []
    head = (f"infrastructure failures ({c.get('rule')}, {c.get('mode')}; excluded classes: {', '.join(c.get('exclude') or []) or 'none'}): "
            f"{c.get('excluded', 0)} observation(s) left out of {c.get('observations', 0)} failed actions classified")
    out = [head]
    for cls, per in sorted((c.get("by_class") or {}).items(), key=lambda x: -sum(x[1].values())):
        tag = " (left out)" if cls in (c.get("exclude") or []) else " (kept, sensitivity class)" if cls in SENSITIVITY else ""
        out.append(f"    {cls}{tag}: {sum(per.values())} — " + ", ".join(f"{i} {n}" for i, n in sorted(per.items(), key=lambda x: -x[1])[:6]))
    return out


ARMS = {  # randomisation → (arm field in before, treatment value or None for two named arms, the randomisation's own parameter field)
    "held_back": ("held_back", True, "hold_probability"),
    "exploration": ("exploration", True, "router"),
    "use_rate_arm": ("use_rate_arm", None, None),
    "layer_arm": ("arm", None, None),
}


def arm_check(rows: list[tuple], equivalence: float = EQUIVALENCE) -> dict:
    """R2: for every class and every randomisation, the difference of the class's share between the arms with its simultaneous
    (Bonferroni over class × randomisation) 95 % interval — twice:
    - unstratified: all actions of an arm together;
    - stratified: Mantel-Haenszel risk difference within (instance, tool, the randomisation's own parameter) — the strata the causal
      effects use (metrics.holdback_effect), because the randomisation is only random within them (Z7: the hold probability changed
      0.05 → 0.2 on 16.11.2026; a period's base rate otherwise drifts into the comparison — Simpson's paradox).
    passed = present (≥ 1 occurrence) and, for every randomisation with two arms, the stratified interval within ±equivalence.
    rows: (class, before) or (class, before, (instance, tool)) for every randomised action, all outcomes. Units: held_back — every
    action that carries the hold coin (hold_probability); exploration — only actions with shown hints that were not held back (only
    they can be explored; agreed with the Z7 recount, 01.12.2026); use-rate and layer arms — every action that carries the field. Pure."""
    classes = sorted({r[0] for r in rows} | set(CLASSES))
    tests = [(c, r) for c in classes for r in ARMS]
    z = NormalDist().inv_cdf(1 - 0.05 / (2 * max(1, len(tests))))
    out: dict = {"equivalence": equivalence, "z": round(z, 3), "classes": {}}
    for cls in classes:
        present = sum(1 for r in rows if r[0] == cls)
        res, ok = {}, present > 0
        for name, (field, treat, param) in ARMS.items():
            arms: dict = {}
            strata: dict = {}
            for r in rows:
                b = r[1]
                if field not in b or (name == "exploration" and (not b.get("shown") or b.get("held_back"))):
                    continue
                a = b[field] if treat is None else (bool(b[field]) == treat)
                n = arms.setdefault(a, [0, 0])
                n[0] += r[0] == cls
                n[1] += 1
                key = (tuple(r[2]) if len(r) > 2 else ()) + ((b.get(param),) if param else ())
                st = strata.setdefault(key, {})
                m = st.setdefault(a, [0, 0])
                m[0] += r[0] == cls
                m[1] += 1
            if len(arms) < 2:
                res[name] = {"state": "one arm or none"}
                continue
            k1, k0 = sorted(arms, key=str, reverse=True)[:2]
            (x1, n1), (x0, n0) = arms[k1], arms[k0]
            p1, p0 = x1 / n1, x0 / n0
            se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0) or 1.0 / max(n1, n0)
            num = den = var = 0.0
            used = 0
            for st in strata.values():
                if k1 not in st or k0 not in st:
                    continue
                (a1, m1), (a0, m0) = st[k1], st[k0]
                w = m1 * m0 / (m1 + m0)
                q1, q0 = a1 / m1, a0 / m0
                num, den, used = num + w * (q1 - q0), den + w, used + 1
                var += w * w * (q1 * (1 - q1) / m1 + q0 * (1 - q0) / m0)
            entry = {"arms": [str(k1), str(k0)], "share": [round(p1, 5), round(p0, 5)], "n": [n1, n0],
                     "unstratified": {"difference": round(p1 - p0, 5), "interval": [round(p1 - p0 - z * se, 5), round(p1 - p0 + z * se, 5)]}}
            if den:
                d, sd = num / den, (math.sqrt(var) / den) or 1.0 / max(n1, n0)
                lo, hi = d - z * sd, d + z * sd
                entry["stratified"] = {"difference": round(d, 5), "interval": [round(lo, 5), round(hi, 5)], "strata": used}
                entry["equivalent"] = -equivalence <= lo and hi <= equivalence
            else:
                entry["stratified"] = {"state": "no stratum with both arms"}
                entry["equivalent"] = False
            ok = ok and entry["equivalent"]
            res[name] = entry
        out["classes"][cls] = {"present": present, "randomisations": res,
                               "passed": ok and any("equivalent" in v for v in res.values()),
                               **({} if present else {"state": "absent — nothing to exclude"})}
    out["may_exclude"] = [c for c, v in out["classes"].items() if v["passed"] and c in CLASSES]
    return out
