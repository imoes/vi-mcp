# Plan L3-0, amendment 1: an undetermined band for part A

**Written 2026-12-31T13:21:48Z (date -u). Committed before strand 72 read any output of part A.**
- The coordinating session asked for it. Its message reports that it had seen no A or B output of the running jobs; it had read the
  plan, the code and old stage 2 files at 13:21:20Z.
- What strand 72 had seen when writing this:
  - the B validity control (P saffron seed 0 rerun, `b/control_z2b_saffron_0.json`; it equals the stored stage 2 file, reported in
    the message after 355327da);
  - the start lines in `starts.txt`;
  - the count of files in the output directory `a/` (12, at 13:21:48Z).
- Strand 72 had **not** seen any A result, and no B result for seeds 6–9.

## The gap in the frozen rule

PLAN_Z2_L3_ZERO.md says its idealisations make A optimistic, "so they cannot turn a true pass into a fail". That covers the two it
names, the look-ahead and counterexample restarts. **It misses a third idealisation that works the other way.**
- The rank counts every body with score > 0 ahead of the reference.
- P does not pay an evaluation for all of them:
  - prunes p1, p2 and p3 skip candidates without evaluating them (`binder_g2_w2n.py`, docstring);
  - unsafe and cached candidates cost nothing (RESULT_Z2_RANK_DIAG.md, "What a rank means": the rank is an upper bound).
- So a sum slightly above 15,000 can still be inside P's budget. The rule was the coordinating session's and was copied correctly;
  the mistake was in it.

## Amendment 1 (replaces the pass rule of part A; part B unchanged)

**Per seed:**
- sum ≤ 15,000: **reached** (unchanged).
- sum > 20,000, or a lower bound > 20,000: **not reached**.
- 15,000 < sum ≤ 20,000, or a job cut before either is known: **undetermined**.

**Per task:**
- **pass** if at least 5 of 10 seeds are reached;
- **fail** if at least 6 of 10 are not reached;
- otherwise **undetermined**.

**Consequences:**
- An undetermined task does not close Z2. It is reported to the coordinating session. The next step would then be to count, for
  those seeds, the candidates P really evaluates (prunes on) up to the reference clause.
- Part B is unchanged.
- If saffron, thistle or kelp clearly fails, the closing rule applies as frozen in PLAN_Z2_L3_ZERO.md.

**The bound of 20,000 is a judgement, not a derived value.** It is one third above the budget. For comparison, the median P/B
evaluation ratio on the hard set was 0.89 (RESULT_Z2_W2N_HARD).
