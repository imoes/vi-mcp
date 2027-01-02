# Note 1 to PLAN_Z2_L3_ZERO.md: the plan's "35 of 40" is a coverage count, not the goal's measure

**Dated note, 2026-12-31 (date -u), strand 72, after the user reopened Z2.** PLAN_Z2_L3_ZERO.md (355327da, sha256 a7ade09f…) is
frozen and is not edited; this separate note records an error in its premise. Its decision rule and the L3-0 verdict (PASS on all
three parts, docs/RESULT_Z2_L3_ZERO.md) are unaffected.

**The error.** "Why this test" says L3 "reaches 35 of 40 on blind_z2b only if all four of saffron, nettle, thistle and kelp
succeed". That counts COVERAGE (tasks solved at all). The goal (GOALS.md, Z2 row) counts tasks with FEWER EVALUATIONS THAN gp2 U
(task medians, ties do not count).

**On the goal's measure:**
- P has 21 of 40 on blind_z2b (RESULT_Z2_W2N_STAGE2.md line 131; score.json vs_G.P.Z2) and 23 of 60 on blind_z2h (score_all.json).
  The coordinating session recounted wins, losses and ties: 21 / 16 / 3 and 23 / 26 / 11.
- **Targets where no win is possible for L3 at P's evaluation counts:** gp2 U's task medians for saffron (134), kelp (461) and signalbox (159) are far below the thousands of
  evaluations P needs there.
- **Targets that are winnable only if L3's median is lower:** nettle (3,993), fishery (3,097), roastery (4,695.5) and
  printshop (5,660.5).
- **Best case with L3, granting every target:** 22 of 40 and 26 of 60.
- **Chance of at least 35 of 40** (binomial, tasks independent): 1.2·10⁻⁵ at 22/40, 8.3·10⁻⁹ at 26/60, 2.0·10⁻⁷ pooled at 48/100.

**Where the error came from.** It started in docs/RESEARCH_Z2_2026-12-31.md §4 (strand 72). It was carried into this plan, into
RESULT_Z2_L3_ZERO §4 and into the closing text, and from there into the figures the user decided on (34 of 40, 13 %). Each of those
files now carries a dated correction.
