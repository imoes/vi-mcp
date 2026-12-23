# Z7R-S · VI retrieval weights on Qwen4-generated searches: result

**Decision: stop at DEV. Alpha 0 is locked and TEST was not generated.** On the 100 DEV searches, no nonzero alpha of the learned
centred correction reached the frozen margin. The largest mean lower paired Hit@4 gain over cosine (alpha 0) was 0.00 (alpha 0.25);
the frozen rule locks zero below +0.02 and stops without generating or scoring TEST (`PREREG_Z7RS_DRAFT.md` line 53, no alternate grid).
This is not evidence that the correction is equivalent to cosine. Nothing is activated (PREREG §1).

The estimand is agreement with a blinded second model on synthetic queries from one generator. Every number below carries that
qualification.

## 1. What was run

| Item | Value |
|---|---|
| Pre-registration | `PREREG_Z7RS_DRAFT.md` sha256 90229dcd…c05e, frozen in commit 03f24de0 (2026-12-16); amendments `AMEND_Z7RS_1` to `3a`, and `AMEND_Z7RS_4` (this phase, §3) |
| Code | frozen checkout 59859dd9; `check_code` passed at every stage |
| Roles | teacher Qwen4-35B-A3B; encoder bge-m3 (1024, mean pooling); blinded rater Qwen3.6-35B-A3B. Weights, build, template and props re-observed before DEV and identical to the earlier observations |
| DEV stages | generate, embed, blind, isolated grading, join, lock on 2026-12-23, 10:51:55–11:07:32 UTC (date -u), one coordinator grant per stage |
| Recount | the coordinator's independent recount from sealed inputs (recount-kit-devtest `review()`), with 26 file pins taken only from the receipt chain; it agrees with `decision.json` in every field (`recount.json` = `decision.json`, sha256 0bf3cffe…f04d) |
| Lock | `dev/alpha-lock.json` sha256 c3ea7b12…, alpha 0.0, in receipt eea68d03… |
| Numbers | `RESULT_Z7RS.json` (written from the sealed `decision.json`, no number typed by hand) |

## 2. DEV result (100 cases)

| alpha | Hit@4 [min, max] | mean lower paired gain vs alpha 0 | unknown labels rank 1 / top 4 |
|---:|---|---:|---|
| 0 (cosine) | 0.86 – 0.87 | — | 1 / 4 |
| 0.0625 | 0.85 – 0.86 | −0.01 | 1 / 4 |
| 0.125 | 0.85 – 0.86 | −0.02 | 1 / 4 |
| 0.25 | 0.87 – 0.88 | 0.00 | 1 / 4 |
| 0.5 | 0.72 – 0.73 | −0.15 | 1 / 4 |

- [min, max] are the sharp bounds over the unknown grades. Unknown labels in the union: 10, all from one task (10 passages) that the
  rater answered invalid twice; the other 99 tasks were graded completely.
- Pool: 109,007 objects (100 cases, 100 tasks).
- Selection: the largest mean lower gain is 0.00 < +0.02, so alpha 0 is locked. At alpha 0.5 the correction is clearly worse.

## 3. Deviations

1. **`AMEND_Z7RS_4` (timing).** The frozen plan allows runs only 16:00–07:00 UTC outside weekday production reservations. By a direct
   user decision on 2026-12-23 (about 10:45 UTC), DEV started at once and ran 10:51–11:07 UTC, inside the inference host's weekday
   production hours. The amendment was frozen at 10:46:33 UTC, before any DEV stage. Mechanism: new runner files replace the window
   check at runtime for 2026-12-23 10:45–16:00 UTC only; the frozen code bytes, the input manifest and the TRAIN receipt chain are
   unchanged. Boundary, synthetic end-to-end and counter tests passed before the run. Cases, models, prompts and the decision rule are
   unaffected; a reader who counts the timing rule as part of the design may discount DEV accordingly.
2. **First grader start failed before any request.** The relay that is the grader's only route to the rater could not read its own
   script (file mode). The grader container was never created and no rater request was sent; the second start graded all 100 tasks.
3. **Earlier named deviations** (recorded at the time): amendments 1 to 3a; a data-loss recovery on the analysis host on 2026-12-21
   (E-DL1) with local computation outside the window (E-DL1-T1); the rater re-observation adapted to an unchanged rater and the
   teacher's server configuration change after the role capture (C5); one extra unsaved models request during the C5 re-observation.

## 4. TRAIN (for context; recounted at the time)

- Generation: 750 TRAIN sources → 686 accepted questions (excluded: length 34, ungrounded evidence 30).
- Supervision: 684 graded rows, 658 with an agreed pair of sets, first 500 used (invalid grades 2, no agreed pair 26).
- Fit: 1,817 positive–negative pairs; objective 0.71198 vs 3.46574 at zero; gradient norm 1.0e-8; the direction is nonzero
  (sha256 258b303c…), so the study continued to DEV.
- DEV generation: 150 sources → 133 accepted (copy or answer leak 2, length 8, ungrounded evidence 7), the first 100 used.

## 5. What this means and what it does not

- On synthetic Qwen4 searches graded by a blinded second model, the learned centred correction did not improve Hit@4 over cosine by
  the pre-registered margin on DEV, and the strongest setting harmed it.
- It does not show equivalence: 100 cases, one generator, one rater, and the bounds above.
- It says nothing about field searches; no historical relevance labels were used.
- No adapter is activated and nothing in the product changes.
