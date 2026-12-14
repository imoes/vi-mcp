"""For C11's estimates (a calculation on assumptions, not data): what a test on runs can see on N.

usage: power_c11_runs.py     -> text, seeded
Control: the four measured kit35-recipe runs of the RTX 3060 on N (82 63 66 81). C11: three runs, run = M + noise,
noise SD 10, 15 or 23 (the measured spreads are 9.9 for kit35 and 23.1 for R). Rule: every C11 run above every control run; of the
35 ways to split seven runs into 3 + 4 that is one (p = 0.029, one-sided). Two views: M fixed; and M uncertain, N(105, 21), which is
draft 8's own expectation (105, 80 % range 75-130). "usable" = all three runs >= 136."""
import random

R = random.Random(20261208)
MEAS = [82, 63, 66, 81]


def go(m, sd, spread, n=4000):
    sig = allu = anyu = 0
    for _ in range(n):
        mm = R.gauss(m, spread)
        t = [min(160, max(0, R.gauss(mm, sd))) for _ in range(3)]
        sig += min(t) > max(MEAS)
        allu += min(t) >= 136
        anyu += max(t) >= 136
    return f"detected {sig / n:.2f}  usable {allu / n:.3f}  at least one run usable {anyu / n:.2f}"


for sd in (10, 15, 23):
    for m in (73, 85, 95, 105):
        print(f"run SD {sd:2}, C11 mean {m:3} fixed:  {go(m, sd, 0)}")
    print(f"run SD {sd:2}, C11 mean 105 +- 21:  {go(105, sd, 21)}")
