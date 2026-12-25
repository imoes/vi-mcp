"""Z19 Phase 1 daily monitor (PREREG_Z19_PHASE1 §8). Read-only, aggregates only; run by the coordinator once a day.

It reads only these fields of the experiences since t0:
- the design fields of data.before: offer, hold_probability, held_back, withhold_probability, withhold_coins, withheld,
  withhold_exempt;
- for the harm check alone, the ok tag of those actions.
It never computes a per-hint label and never prints a hint id.

Gates:
1. **completeness:** every eligible action (offer and hold_probability not null, the z19_count.sql filter) with held_back empty
   carries withhold_probability and withhold_coins. More than 0.5 % missing on a UTC day means STOP.
2. **SRM:** withheld coins against coins × rho, a two-sided exact binomial test on the cumulative counts. p < 0.001 means STOP.
   Reported beside it: the share without an ok label, by "any withheld" against "none withheld".
3. **harm:** δ = ok(all shown) − ok(at least one withheld), a one-sided confidence sequence:
   - Howard, Ramdas, McAuliffe, Sekhon, arXiv 1810.08240: Thm. 4 / Eq. 23, the stitched boundary Eq. 8 with h(k) = (k+1)^s ζ(s),
     and the IPW score Eq. 25;
   - η 2, s 1.4, l0 1, c 1 after mapping to [0, 1], m 100, α_u 0.10, so α_g 0.20 under the conservative reading of Thm. 4;
   - STOP when the lower bound of δ is above 0 at any unit so far (time-uniform: valid at every look).
4. **technical:** exceptions in the new code path are read from the server log by the coordinator, not here.

Usage:
    python3 scripts/z19_phase1_monitor.py --db /path/vi.db --t0 2027-01-05T10:00:00Z [--until ISO]

Pure standard library: sqlite3, json, math. The database is opened read-only (mode=ro). The output is one JSON object on stdout;
the exit code is 0 for continue, 3 for STOP, 2 for a usage or data error.
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timezone

ZETA_1_4 = 3.1055472779775806       # ζ(1.4), scipy.special.zeta(1.4); checked in tests/test_z19_phase1_monitor.py
ETA, S_POW, M, L0, C = 2.0, 1.4, 100.0, 1.0, 1.0
ALPHA_U = 0.10                      # one side of Thm. 4 at 1 − 2·α_u, so the guardrail error is at most α_g = 0.20
K_MAX = 4                           # HINT_BUDGET: the coin-set size the bound c0 is computed over (§8 rule 3)
COMPLETENESS_MAX = 0.005
SRM_P = 0.001


def boundary(v: float, alpha: float = ALPHA_U, eta: float = ETA, s: float = S_POW, m: float = M, c: float = C,
             l0: float = L0) -> float:
    """Howard et al. Eq. 8, the stitched boundary S_alpha(v ∨ m), with h(k) = (k+1)^s ζ(s); ζ(s) is fixed for s = 1.4."""
    assert s == 1.4, "ZETA_1_4 holds only for s = 1.4"
    v = max(v, m)
    ell = s * math.log(math.log(v / m) / math.log(eta) + 1.0) + math.log(ZETA_1_4 * l0 / alpha)
    k1 = (eta ** 0.25 + eta ** -0.25) / math.sqrt(2.0)
    k2 = (math.sqrt(eta) + 1.0) / 2.0
    return math.sqrt(k1 ** 2 * v * ell + k2 ** 2 * c ** 2 * ell ** 2) + k2 * c * ell


def binom_two_sided(x: int, n: int, p: float) -> float:
    """Exact two-sided binomial p-value: the sum of the probabilities not larger than that of x (the minlike method)."""
    if n == 0:
        return 1.0
    lp = [math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(p) + (n - k) * math.log1p(-p)
          for k in range(n + 1)]
    ref = lp[x] + 1e-7                  # relative tolerance as in common implementations
    top = max(lp)
    total = sum(math.exp(v - top) for v in lp)
    tail = sum(math.exp(v - top) for v in lp if v <= ref)
    return min(1.0, tail / total)


def c0_for(rho: float, k_max: int = K_MAX) -> float:
    return 1.0 / min(min(q, 1 - q) for q in [(1 - rho) ** k for k in range(1, k_max + 1)])


def harm_sequence(units: list[tuple[int, int, int, float]]) -> dict:
    """units: (k, z, y, rho) per labelled coin-set action in time order — k coin-set size, z 1 if none withheld, y ok. Returns the
    path summary of the one-sided lower bound for δ = ok(all shown) − ok(at least one withheld)."""
    t = 0
    sum_y = 0.0
    sum_xp = 0.0
    v = 0.0
    first_cross = None
    lower = None
    est = None
    c0 = None
    for k, z, y, rho in units:
        if c0 is None:
            c0 = c0_for(rho)
        p = (1 - rho) ** k
        yhat = 0.5 if t == 0 else sum_y / t
        x = (z - p) / (p * (1 - p)) * (y - yhat)             # Eq. 25, Ŷ(1) = Ŷ(0)
        xp = (x + c0) / (2 * c0)
        pred = 0.5 if t == 0 else sum_xp / t                 # predictable X̂′
        v += (xp - pred) ** 2
        t += 1
        sum_y += y
        sum_xp += xp
        mean = sum_xp / t
        lower = (mean - boundary(v) / t) * 2 * c0 - c0
        est = mean * 2 * c0 - c0
        if first_cross is None and lower > 0:
            first_cross = t
    return {"units": t, "delta_estimate": est, "delta_lower_bound": lower, "c0": c0, "variance_process": v,
            "first_unit_above_zero": first_cross, "stop": first_cross is not None,
            "method": "Howard et al. 1810.08240 Thm. 4 / Eq. 8 (h(k)=(k+1)^1.4 zeta(1.4), eta 2, m 100), Eq. 25; one-sided, alpha_u 0.10"}


def stored_ts(iso: str) -> str:
    """An ISO time in the stored form of memory.now() (UTC, milliseconds, +00:00), so that the text comparison on object.ts is exact."""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError(f"time without a zone: {iso}")
    return d.astimezone(timezone.utc).isoformat(timespec="milliseconds")


def read(db: str, t0: str, until: str | None) -> tuple[list[dict], dict[str, int]]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        q = ("SELECT id, ts, json_extract(data, '$.before') FROM object WHERE kind = 'experience' AND mode = 'active' AND ts >= ? "
             + ("AND ts < ? " if until else "")
             + "AND json_extract(data, '$.before.offer') IS NOT NULL AND json_extract(data, '$.before.hold_probability') IS NOT NULL "
             "ORDER BY ts, id")
        rows = con.execute(q, (t0, until) if until else (t0,)).fetchall()
        actions = [{"id": oid, "ts": ts, "before": json.loads(b) if b else {}} for oid, ts, b in rows]
        ok: dict[str, int] = {}
        both: set[str] = set()
        ids = [a["id"] for a in actions]
        for i in range(0, len(ids), 900):
            chunk = ids[i:i + 900]
            ph = ",".join("?" * len(chunk))
            for oid, tag in con.execute(f"SELECT object_id, tag FROM tag WHERE object_id IN ({ph}) AND tag IN ('ok:yes', 'ok:no')", chunk):
                val = 1 if tag == "ok:yes" else 0
                if oid in ok and ok[oid] != val:
                    both.add(oid)
                ok[oid] = val
        for oid in both:                                      # both tags: no label (PREREG_Z19 Phase 0 C5)
            ok.pop(oid, None)
        return actions, ok
    finally:
        con.close()


def monitor(db: str, t0: str, until: str | None = None) -> dict:
    t0, until = stored_ts(t0), (stored_ts(until) if until else None)
    actions, ok = read(db, t0, until)
    per_day: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    coins = withheld = exempt_slots = 0
    exempt_ids: set[str] = set()
    rhos: set[float] = set()
    k_over = 0
    missing_ok = {"any_withheld": [0, 0], "none_withheld": [0, 0]}
    units = []
    for a in actions:
        b = a["before"]
        if b.get("held_back"):
            continue
        day = a["ts"][:10]
        per_day[day][0] += 1
        if b.get("withhold_probability") is None or b.get("withhold_coins") is None:
            per_day[day][1] += 1
            continue
        rho = float(b["withhold_probability"])
        rhos.add(rho)
        cs = b.get("withhold_coins") or []
        wh = b.get("withheld") or []
        ex = b.get("withhold_exempt") or []
        coins += len(cs)
        withheld += len(wh)
        exempt_slots += len(ex)
        exempt_ids.update(ex)
        if not cs:
            continue
        if len(cs) > K_MAX:
            k_over += 1
        arm = "any_withheld" if wh else "none_withheld"
        missing_ok[arm][0] += 1
        if a["id"] not in ok:
            missing_ok[arm][1] += 1
            continue
        units.append((len(cs), 0 if wh else 1, ok[a["id"]], rho))
    days = {d: {"eligible_not_held": n, "missing_record": m, "share": (m / n) if n else 0.0} for d, (n, m) in sorted(per_day.items())}
    completeness_stop = any(v["share"] > COMPLETENESS_MAX for v in days.values())
    rho = next(iter(rhos)) if len(rhos) == 1 else None
    srm_p = binom_two_sided(withheld, coins, rho) if rho and coins else None
    srm_stop = srm_p is not None and srm_p < SRM_P
    harm = harm_sequence(units) if units and rho else {"units": 0, "stop": False}
    design_stop = len(rhos) > 1 or k_over > 0
    stop = completeness_stop or srm_stop or bool(harm.get("stop")) or design_stop
    return {
        "window": {"t0": t0, "until": until, "eligible_actions": len(actions)},
        "rho_logged": sorted(rhos),
        "gate1_completeness": {"days": days, "max_share": COMPLETENESS_MAX, "stop": completeness_stop},
        "gate2_srm": {"coins": coins, "withheld": withheld, "share": (withheld / coins) if coins else None, "p_value": srm_p,
                      "threshold": SRM_P, "stop": srm_stop,
                      "no_ok_label": {arm: {"actions": n, "without_ok": m, "share": (m / n) if n else None}
                                      for arm, (n, m) in missing_ok.items()}},
        "gate3_harm": harm,
        "design_checks": {"distinct_rho": len(rhos), "coin_sets_above_k_max": k_over, "stop": design_stop},
        "exempt": {"slots": exempt_slots, "distinct_hints": len(exempt_ids), "share_of_slots": exempt_slots / (exempt_slots + coins)
                   if (exempt_slots + coins) else None},
        "gate4_technical": "read the server log for exceptions in the withholding path (not checked here)",
        "decision": "STOP" if stop else "continue",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", required=True, help="the SQLite database, opened read-only")
    ap.add_argument("--t0", required=True, help="the recorded switch-on time, ISO UTC")
    ap.add_argument("--until", help="optional end of the window (exclusive), ISO UTC")
    a = ap.parse_args(argv)
    try:
        out = monitor(a.db, a.t0, a.until)
    except (sqlite3.Error, ValueError, json.JSONDecodeError) as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        return 2
    print(json.dumps(out, indent=1, sort_keys=True))
    return 3 if out["decision"] == "STOP" else 0


if __name__ == "__main__":
    sys.exit(main())
