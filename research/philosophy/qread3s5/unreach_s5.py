"""qread3 stage 5, Amendment 2: the unreachability test for the multi-fact floors.

usage: unreach_s5.py POOL_BEFORE.json POOL_NOW.json

Both files are pool_s5.py outputs. POOL_BEFORE is the pool right before the Q3 probe (pool_q_l40probe.json); POOL_NOW is a later one.
For each arm (Tq, Tw) the increment is POOL_NOW's deduplicated counts by facts minus POOL_BEFORE's. A pooled share is a weighted average of the
old pool and the increment, so it can never pass a floor that the increment's own share is below. For each arm and each floor that the
current pool misses, the floor is "unreachable at this composition" when the increment's share is below it. An arm is unreachable when at
least one of its missed floors is. The stop holds when both arms are unreachable. Integer arithmetic only, with the floors of
s5_common.TEST_COUNTS (2,374 of 2,722 and 532 of 2,722). It prints JSON and exits 0 in every decided case; it refuses (exit 2) when an
increment is empty or negative in total, because then no composition is measured.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from qread3s5 import s5_common as S5  # noqa: E402


def _counts(pool, arm):
    return {k: int(pool[arm]["by_facts"][str(k)]) for k in (1, 2, 3)}


def test(before, now):
    tc = S5.TEST_COUNTS
    tn = sum(tc.values())
    floors = {"two_or_three": (lambda c: c[2] + c[3], tc[2] + tc[3]), "three": (lambda c: c[3], tc[3])}
    rep = {"floors": {f: f"{num} of {tn}" for f, (_, num) in floors.items()}, "arms": {}}
    for arm in ("Tq", "Tw"):
        b, c = _counts(before, arm), _counts(now, arm)
        inc = {k: c[k] - b[k] for k in (1, 2, 3)}
        n_inc, n_now = sum(inc.values()), sum(c.values())
        if n_inc <= 0:
            raise SystemExit(json.dumps({"refused": f"{arm}: increment total {n_inc}, no composition measured"}))
        per = {}
        for f, (sel, num) in floors.items():
            pool_holds = sel(c) * tn >= num * n_now
            inc_below = sel(inc) * tn < num * n_inc
            per[f] = {"pool_share": round(sel(c) / n_now, 4), "increment_share": round(sel(inc) / n_inc, 4),
                      "pool_holds": pool_holds, "unreachable": (not pool_holds) and inc_below}
        rep["arms"][arm] = {"increment_by_facts": inc, "increment_n": n_inc, "per_floor": per,
                            "unreachable": any(p["unreachable"] for p in per.values())}
    rep["stop"] = all(a["unreachable"] for a in rep["arms"].values())
    return rep


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    with open(argv[1]) as f:
        before = json.load(f)
    with open(argv[2]) as f:
        now = json.load(f)
    print(json.dumps(test(before, now), indent=1, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv)
