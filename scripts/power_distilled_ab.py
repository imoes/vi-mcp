"""Sample size of docs/PREREG_DISTILLED_ROUTER_AB.md §4 — unequal allocation, in code (the project rule: what can be computed is code).

For a share s in the distilled arm (k = (1 − s)/s controls per distilled action), success p in control and p + d in the distilled arm,
two-sided α and power 1 − β, the distilled arm needs
    n₁ = (z_{1−α/2} + z_{1−β})² · (p₁(1 − p₁) + p₀(1 − p₀)/k) / d²        (p₁ = p + d, p₀ = p)
actions before clustering, times a design effect DE for conversations. Days = n₁·DE / (s · hinted actions per day).
Usage: python3 scripts/power_distilled_ab.py [--p P] [--d D] [--share S] [--de DE] [--per-day N]"""
from __future__ import annotations

import argparse
import json
import math
from statistics import NormalDist


def n_distilled(p: float, d: float, share: float, alpha: float = 0.05, power: float = 0.80) -> float:
    z = NormalDist().inv_cdf
    k = (1 - share) / share
    p1 = min(max(p + d, 0.0), 1.0)
    return (z(1 - alpha / 2) + z(power)) ** 2 * (p1 * (1 - p1) + p * (1 - p) / k) / d ** 2


def plan(p: float, d: float, share: float, de: float, per_day: float, alpha: float = 0.05, power: float = 0.80) -> dict:
    n1 = n_distilled(p, d, share, alpha, power)
    return {"p": p, "d": d, "share": share, "alpha": alpha, "power": power, "design_effect": de, "hinted_per_day": per_day,
            "n_distilled_raw": math.ceil(n1), "n_distilled": math.ceil(n1 * de), "n_control": math.ceil(n1 * de * (1 - share) / share),
            "days": round(n1 * de / (share * per_day), 1)}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--p", type=float, default=0.95)
    a.add_argument("--d", type=float, default=0.01)
    a.add_argument("--share", type=float, default=0.10)
    a.add_argument("--de", type=float, default=1.5)
    a.add_argument("--per-day", type=float, default=4500)
    o = a.parse_args()
    print(json.dumps(plan(o.p, o.d, o.share, o.de, o.per_day), indent=2))
