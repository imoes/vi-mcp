"""Feasibility count for docs/PREREG_FEEDBACK_TRAINING.md (exposures only).

Usage: python3 -I scripts/feasibility_feedback_training.py DB_PATH SINCE_ISO
READ ONLY (mode=ro, query_only). Exposures per hint only: no outcome is read (no ok, no success, no error text, no lift).
Output: counts and distributions only, never a hint id. First run 2026-12-06 12:58Z (draft 2 rule); draft 3 adds the per-q
propensity check and counts separating units only among actions that offered both hints.
"""
import json
import sqlite3
import sys
from collections import Counter, defaultdict

db, since = sys.argv[1], sys.argv[2]
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
con.execute("PRAGMA query_only = 1")
cur = con.execute("SELECT instance, data FROM object WHERE kind = 'experience' AND ts >= ? AND data LIKE '%\"offer\"%'", (since,))
skipped = Counter()
raw = {"eps": defaultdict(lambda: [0, 0]), "hold": defaultdict(lambda: [0, 0])}      # hint -> [shown, not shown]
joint = defaultdict(lambda: [0, 0])                                                  # hint -> [shown, not shown], 0 < pi < 1
coshown = defaultdict(Counter)                                                       # hint -> co-hint -> co-shown count
sep = defaultdict(Counter)                                                           # hint -> co-hint -> separating units
units_per_action = []
qstats = {}  # logged q -> [eligible actions, held actions]
actions = 0
for inst, data in cur:
    d = json.loads(data)
    v = d.get("before") or {}
    if inst == "vi":
        skipped["instance vi"] += 1
        continue
    if v.get("from_memory"):
        skipped["from_memory"] += 1
        continue
    if (v.get("gate") or {}).get("arm") == "gate":
        skipped["gate arm"] += 1
        continue
    offer = v.get("offer") or {}
    if not isinstance(offer, dict) or not offer:
        skipped["no offer"] += 1
        continue
    actions += 1
    shown = set(v.get("shown") or [])
    q = v.get("hold_probability") or 0.0
    held = bool(v.get("held_back"))
    kept = []
    offered = set(offer)
    qc = qstats.setdefault(round(float(q), 4), [0, 0])
    if any(isinstance(p, (int, float)) and p > 0 for p in offer.values()) and q > 0:
        qc[0] += 1
        qc[1] += held
    for h, p in offer.items():
        if not isinstance(p, (int, float)):
            continue
        s = h in shown
        if 0 < p < 1:
            raw["eps"][h][0 if s else 1] += 1
        if q > 0 and (s or (held and h in (v.get("held_back") or []))):
            raw["hold"][h][0 if s else 1] += 1
        pi = p * (1 - q)
        if 0 < pi < 1:
            joint[h][0 if s else 1] += 1
            kept.append((h, s))
    units_per_action.append(len(kept))
    for h, s in kept:
        for g, t in kept:
            if g == h:
                continue
            if s and t:
                coshown[h][g] += 1
            if s != t and g in offered:  # draft 3: only among actions that offered both (kept implies offered)
                sep[h][g] += 1
    eh = d.get("error_hints")
    if eh:
        skipped["error-hint draws (separate coin, not in step 1)"] += 1
        raw.setdefault("error", Counter())["held" if d.get("error_held_back") else "shown"] += 1


def dist(m, k=5):
    both = sum(1 for a, b in m.values() if a >= k and b >= k)
    return {"hints": len(m), f">={k} shown and >={k} not shown": both,
            "shown units": sum(a for a, _ in m.values()), "not-shown units": sum(b for _, b in m.values())}


ident = 0
for h, (a, b) in joint.items():
    if a < 5 or b < 5:
        continue
    heavy = [g for g, c in coshown[h].items() if c >= 0.5 * a]
    if all(sep[h][g] >= 5 for g in heavy):
        ident += 1
print("window from", since, "| actions with an offer kept:", actions, "| skipped:", dict(skipped))
print("raw coin eps (0<p_offer<1):", dist(raw["eps"]))
print("raw coin hold-back (q>0, would-be-shown list):", dist(raw["hold"]))
print("error-hint coin (actions):", dict(raw.get("error", {})))
print("joint pi units (0<pi<1):", dist(joint))
print("hints passing the identification rule (>=5/5 and >=5 separating units per heavy co-hint):", ident)
for q, (n, k) in sorted(qstats.items()):
    if n:
        se = (q * (1 - q) / n) ** 0.5 if 0 < q < 1 else 0.0
        print(f"logged q {q}: eligible actions {n}, held {k} = {k / n:.4f}; within q +- 3 SE: {abs(k / n - q) <= 3 * se}")
c = Counter(units_per_action)
print("kept units per action:", dict(sorted(c.items())))
