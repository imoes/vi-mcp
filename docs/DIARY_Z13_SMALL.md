# Research diary Z13 small: a small CPU translator for Z13 stage C

Times are from `date -u`. Every entry names its document, commit or sha. The full numbers are in the RESULT notes.

**Question:** can a model that runs on the production host's CPU choose the goal atom of an inventory question from code-built
candidates? The bar is at most 1 % wrong goals among the answered questions (one-sided 95 % Clopper–Pearson), and more correct
answers than the template parser P+ ([PREREG_Z13_SMALL.md](PREREG_Z13_SMALL.md) §1).

**Outcome:** two attempts, two failures. The approach ends under the rule of two failures (PREREG_Z13_SMALL §8; the user's decision
of 2026-12-24 11:22Z).

## Attempt 1 (PREREG_Z13_SMALL, frozen 2026-12-10 at 4ba9c913)

- **2026-12-10:** prereg frozen.
  - The fresh set was written by W1 (Codex), W2 (Claude) and W3 (Gemma), blind-labelled crossed by family, and sealed by the holder:
    1,186 items, sha `d2050584…` (VI insight:3f9a40d7).
- **2026-12-15 to 12-22:** the teacher data and the filter rounds D1–D5, and the dev harness D6.
  - [DEVIATIONS_Z13_SMALL.md](DEVIATIONS_Z13_SMALL.md);
  - results [RESULT_Z13_SMALL_D4.md](RESULT_Z13_SMALL_D4.md) and [RESULT_Z13_SMALL_D5.md](RESULT_Z13_SMALL_D5.md).
- **2026-12-22/23:** the dev run over the arms R0, E, P+, X1 and X2, the latter with gradient checkpointing (D7).
  - [RESULT_Z13_SMALL_DEV_PARTIAL.md](RESULT_Z13_SMALL_DEV_PARTIAL.md);
  - [RESULT_Z13_SMALL_DEV.md](RESULT_Z13_SMALL_DEV.md), commit e7de4ae2;
  - §5 choice: X2 seed 1, τ 0.999483, μ 0.
- **2026-12-24 morning:** the §7 gate, [RESULT_Z13_SMALL_GATE.md](RESULT_Z13_SMALL_GATE.md), commit 5ef389e7. **FAIL:**
  - safety: 23 wrong of 702 answered, all on none items, CP95 4.61 %;
  - CPU: p95 996 ms against 300 ms on the production host;
  - use and all guards passed.
  - On dev, 0.9 % of none items were answered; on the fresh set 7.7 %.

## Attempt 2 (PREREG_Z13_SMALL_2, frozen 2026-12-24T11:40Z at c71d821c)

- **10:44Z:** the user's go, "dann mache weiter mit z13 und wie immer zuerst recherchieren".
  - Research note [RESEARCH_Z13_SMALL_ATTEMPT2.md](RESEARCH_Z13_SMALL_ATTEMPT2.md), 4ff2d19e, from 17 primary papers.
  - The cause of attempt 1's failure: τ was calibrated on another process than the test.
  - Design 1: X1, multi-writer none training, τ on a calibration split of the gate writers' own process.
- **11:22Z:** the user's decisions:
  - (a) the two-failures rule stays;
  - (b) a pre-gate stop counts as a failure;
  - (c) the writers;
  - (d) draft only.
- **11:40Z:** prereg frozen; FROZEN.sha256 `ec10da8b…` over 16 files.
  - Amendment [AMEND_Z13_SMALL_2_1.md](AMEND_Z13_SMALL_2_1.md), approved at 5067ac1a: the brief by its text sha `af7da907…`, three
    runs per calibration/gate writer, the Codex command.
- **11:50–12:08Z:** W3′ Gemma, the training writer.
  - With thinking off it gave 40 items behind a prose refusal. The top-up at the template default gave 400 lines.
  - Recorded in [DEVIATIONS_Z13_SMALL_2.md](DEVIATIONS_Z13_SMALL_2.md) E1.
- **12:09–12:26Z:** W1′ Codex, 3 × 400 items; the sign-in copies were deleted with tombstones. The holder ran W2′, Claude, 3 × 400.
- **12:30–13:33Z:** the Gemma second labels for W2′. At the thinking default, a batch thought for over 30 minutes and was cut off;
  all 1,200 were redone with thinking off (E2).
- **13:34Z:** the holder's split: calibration 1,136 items, gate 1,144 items (`2eb05b69…`, sealed).
- **13:39–13:55Z:** X1 seeds 1–3 trained on the 3070 host, 40,612 pairs each, all clean.
- **14:00–14:05Z:** §5.1 CPU on the production host: X1-2 p95 169.4 ms, X1-L p95 86.6 ms. Both arms were eligible.
- **14:06–14:12Z:** calibration scoring and §5: **F2.**
  - None of 114 configurations reaches CP ≤ 1 % with at least 500 answered.
  - At 500 or more answered there are always 6 or more wrong: answered none items, and in-scope errors as well.
  - The coordinator's recount is byte-identical.
  - [RESULT_Z13_SMALL_ATTEMPT2.md](RESULT_Z13_SMALL_ATTEMPT2.md).
- **The gate part is never opened.** The approach ends.

## Lessons with evidence

- **Calibrate the threshold on the test's own process** (attempt 1 → attempt 2). A τ from one writer's out-of-scope items did not
  carry to other writers (VI insight:a98bd4c0). The matched calibration of attempt 2 showed the miss before the gate.
- **Thinking off only after a cut** (E1, E2; VI insight:cd773762). Switching it off pre-emptively made the Gemma writer refuse a
  long list. Leaving it on made the Gemma labeller think without end.
- **Speed and accuracy pulled against each other.** X2 was accurate in scope (0 wrong in 679) but at 996 ms. X1 is fast (87–169 ms)
  and makes in-scope errors.
- **`casefold()` turns ß into "ss"**: a character test after NORM_V1 can never fire (VI insight:c329568a).
- **A directory copied read-only keeps its mode on the target.** Make it writable before deleting it (attempt 1 cleanup, two-step
  rm).
