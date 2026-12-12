"""kit41 C11, for draft 9 only (a calculation on assumptions, not data): what does the stop after each run cost, and what does it save?

usage: futility_c11.py      -> JSON on stdout, seeded, no timings
N only. Control: the four kit35-recipe runs of the RTX 3060 on N (82 63 66 81), as in kit42/posthoc/power_c11_runs.py. "Confirmed on N" needs
every one of three C11 runs above 82. The stop: after run 1 and after run 2, training ends if that run is not above 82.
C11 run = M + noise, noise SD 10, 15 or 23 (kit35 measured 9.9, R 23.1), clipped to 0..160. M is the author's belief N(98, 22), and for comparison
draft 8's N(105, 21) and a kit that changes nothing, M = 73.
Per case: p_run1 = run 1 passes; runs = expected number of trained runs; confirmed_with_stop and confirmed_without (must be equal: the stop
only ends series that can no longer be confirmed); usable = all three >= 136; any_usable = at least one of the TRAINED runs >= 136."""
import json
import random

BAR, USABLE, N = max(82, 63, 66, 81), 136, 100000


def case(mean, spread, sd):
    r = random.Random(f"c11-futility-{mean}-{spread}-{sd}")
    c = dict.fromkeys(("p_run1", "runs", "confirmed_with_stop", "confirmed_without", "usable", "any_usable"), 0)
    for _ in range(N):
        m = r.gauss(mean, spread)
        t = [round(min(160, max(0, r.gauss(m, sd)))) for _ in range(3)]
        trained = []
        for x in t:
            trained.append(x)
            if x <= BAR:
                break
        c["p_run1"] += t[0] > BAR
        c["runs"] += len(trained)
        c["confirmed_with_stop"] += len(trained) == 3 and trained[-1] > BAR
        c["confirmed_without"] += min(t) > BAR
        c["usable"] += min(t) >= USABLE
        c["any_usable"] += max(trained) >= USABLE
    return {k: round(v / N, 3) for k, v in c.items()}


if __name__ == "__main__":
    print(json.dumps({f"M ~ N({m}, {s}), run SD {sd}": case(m, s, sd) for m, s in ((98, 22), (105, 21), (73, 0)) for sd in (10, 15, 23)}, indent=1))
