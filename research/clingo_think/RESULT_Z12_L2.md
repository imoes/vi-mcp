# Result of PREREG_CT_Z12_L2: vote against repair at ≤ 3 calls (evaluation only)

**Status:** confirmatory for L2-H1 and L2-H2 as registered (PREREG_CT_Z12_L2.md, sha 3ae5e403…, frozen in clingo-think 5fbc3a5c before
the run). The analysis file was recounted by the coordinator on 2026-12-04 at 09:53Z: it reran byte-identically, and the coordinator
counted testD7 independently from the per-item records. Sections marked *descriptive* are registered descriptive counts (§5 of the
prereg) or a named observation; they test nothing.

## 1. Run

- **Where:** RTX 3070, job directory of CT-S2, runner run_z12_l2_3070.sh. Log runs_z12_l2/run.log, times UTC, 04.12.2026.
- **Checks:** hashes OK at 09:03:43 (S2 code.sha256, DATA_S2.sha256, CODE_Z12_L2.sha256).
- **Vision server:** stopped at 09:03:44; restarted at 09:49:51; its probe answered at 09:50:01 ("OK").
- **Smoke:** 16 testI items, unscored: exit 0, 8.5 s per batch of 16, no budget hits.
- **Jobs:** GR_s0 830 s, GR_s1 944 s, GR_s2 979 s, all exit 0. No OOM splits. The 3 h watchdog never fired.
- **Outputs:** copied read-only to ~/Dev/data/ct/z12_l2/, and `sha256sum -c` of the host's SHA256SUMS gave 4/4 OK.

  | file | sha256 |
  |---|---|
  | GR_s0.vote.json | 8d1caed5… |
  | GR_s1.vote.json | a4356d5e… |
  | GR_s2.vote.json | b689bbbd… |

- **Analysis:** results_z12/analysis_z12_l2.json, sha 7d4ed1c0…, from
  `python3 -I analyze_z12_l2.py ~/Dev/data/ct/s2main/c2 ~/Dev/data/ct/z12_l2/GR_s{0,1,2}.vote.json`.
- **Scorer reproduction check:** each stored first try that was flagged was scored again with the Amendment 2 scorer. It
  disagreed with the stored score on 0 items in every seed and file.

## 2. Registered tests (testD7, paired by item, exact two-sided McNemar; Holm over H1–H2 within a seed)

| seed | vote only vs repair only (L2-H1) | p (Holm) | vote only vs perm only (L2-H2) | p (Holm) |
|---|---|---|---|---|
| 0 (primary) | 42 vs 8 | 1.2e-6 (2.3e-6) | 33 vs 11 | 0.0013 (0.0013) |
| 1 | 18 vs 45 | 0.0009 (0.0012) | 16 vs 43 | 0.0006 (0.0012) |
| 2 | 18 vs 28 | 0.18 (0.37) | 19 vs 25 | 0.45 (0.45) |

**Verdicts (rule of §4: Holm p < 0.05 in seed 0 AND the same direction in seeds 1 and 2):**
- **L2-H1, vote > repair: NOT HELD.** Seed 0 favours the vote, but seeds 1 and 2 point the other way.
- **L2-H1, repair > vote: NOT HELD.** Seed 0 points against it.
- **L2-H2, vote > perm: NOT HELD.** Same pattern as H1.
- **Decision (§4, fixed before data):** keep repair; the loop's form is not the gap.
- **Falsifier of the research note** (repair − vote ≥ 0.05 in two of three seeds): not met. Repair − vote is −0.057, +0.045 and
  +0.017.

## 3. Descriptive (registered, §5)

| seed | file | first try | repair (stored "info") | perm (stored) | vote | retry | any of the 3 programs semantic (upper bound) |
|---|---|---|---|---|---|---|---|
| 0 | testD7 | 388 | 358 | 370 | 392 | 389 | 393 |
| 1 | testD7 | 315 | 354 | 354 | 327 | 322 | 329 |
| 2 | testD7 | 296 | 318 | 314 | 308 | 306 | 311 |
| 0 | testD5 | 374 | 339 | 356 | 376 | 374 | 378 |
| 1 | testD5 | 312 | 338 | 340 | 329 | 320 | 329 |
| 2 | testD5 | 254 | 284 | 280 | 267 | 264 | 270 |

- **Calls per item (testD7, mean):** repair 2.155 / 2.315 / 2.270, vote 2.167 / 2.363 / 2.297. A flagged item always gets 3 calls
  under the vote, and repair stops early when a repaired program is no longer flagged.
- **Flagged first tries (testD7):** 350, 409 and 389. Among them, at least one of the three programs is semantic in 166, 153 and
  138.
- **The 188 testD7 items with an inverse link, solved:**

  | seed | first try | repair | perm | vote | retry |
  |---|---|---|---|---|---|
  | 0 | 1 | 4 | 4 | 3 | 3 |
  | 1 | 0 | 3 | 2 | 0 | 0 |
  | 2 | 1 | 6 | 6 | 4 | 3 |

- **Inverse clause correct among the sampled programs (testD7):** 4 of 376, 0 of 386 and 7 of 384. Sampling at temperature 0.7
  almost never produces the swapped clause.
- **Answer-only, vote (testD7):** 421 / 342 / 351, chance-corrected 359.6 / 254.3 / 266.4.

**Named observation (descriptive).**
- In seed 0, repair ends below the first try: 358 against 388 on testD7, and 339 against 374 on testD5.
- This fits a report that also flags correct programs: 141–304 of 600 gold programs per file are flagged (PREREG_CT_S2_AMEND1.md),
  and in S2's seed 0, real reports broke 84 of GR's flagged first tries that were already correct (same source).
- The vote does not change an unflagged item. On a flagged item, it keeps a correct first try whenever another program agrees with
  it.
- In seeds 1 and 2, repair gains over the first try (+39, +22 on testD7). The vote gains less (+12, +12). The repair with *another*
  item's report gains as much as with the own report (perm 354, 314).

## 4. What this rules out, and why lever 1 stays the lever (research step after the result)

**What it rules out.**
- The form of the ≤ 3-call loop is not the gap for goal Z12. Neither spending the extra calls on samples with a vote nor on repairs
  wins consistently across seeds, and the direction flips with the seed. This agrees with the literature's caution that loop gains
  must be compared at matched cost and often come from extra attempts rather than from the feedback (Huang et al., arXiv
  2310.01798v2, §4 and Table 7; Kamoi et al., arXiv 2406.01297, §6 checklist).
- Both loops stay near zero on the inverse-link items (at most 6 of 188), and the sampled programs contain the swapped clause in
  only 0–7 of about 380. The model gives the correct reading of the held-out wording almost no probability. A vote can only select
  among readings the model produces, and a gold-free report that flags a program does not say which argument order is wrong.
  Logic-LM finds the same limit of solver feedback: "a valid symbolic representation does not necessarily equate to a 'correct'
  problem formulation" (arXiv 2305.12295v2, §4.4).
- LINC localises the residual errors of its solver pipeline in the translation (arXiv 2310.15164v2, App. A). Our anatomy
  (RESEARCH_Z12_2026-12-04.md §1.2) places them in one held-out wording of argument order.

**Why lever 1 stays the lever (hypothesis).**
- What is missing is the reading itself, so the lever has to change what the model has learned to read, not how its calls are spent.
- Training on varied wordings that clingo verifies (PREREG_CT_Z12_L1.md) targets exactly that. Filtering training data by
  correctness raised accuracy at 6B (STaR, arXiv 2203.14465, Table 1: CommonsenseQA 60.0 direct fine-tune → 72.5). Solver-checked
  traces raised a 13B model far above its few-shot level (LoGiPT, arXiv 2311.06158, Table 2: 36.83 / 52.20 → 81.67 / 96.20).
- No source shows this at 0.6B, which is why lever 1 has a seed-0 gate and a stated falsifier.
- All numbers and quotes of this section were checked against the arXiv PDFs on 04.12.2026.

## 5. Limits

- Evaluation only: the adapters were trained for repair (GR), not for voting.
- Sampling is reproducible only on the same hardware and library versions (seeds per batch are in the prereg).
- The stored repair results used the original scorer in seeds 0–1 and the amended one in seed 2; the reproduction check found no
  disagreement.
- The analysis file, the per-item vote files and this text are in clingo-think; the vote files are on the local data store and in
  the job directory, not yet in the examiner artifact.
