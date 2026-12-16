# Z7 query adapter on judged pairs: result

**Decision: Q worse.** The query adapter fitted on time-faithful judged pairs (Q) ranks the best positive lower than plain cosine
(C) on the 95 TEST searches. Mean RR(Q) − RR(C) = −0.08605, 95 % cluster bootstrap [−0.15104, −0.01988]; the upper bound is below 0,
which is the frozen rule for "Q worse" (PREREG §5). The adapter stays off in the product (PREREG §6); nothing changes there.

## 1. What was run

| Item | Value |
|---|---|
| Pre-registration | `PREREG_Z7_QA_PAIRS_DRAFT.md`, frozen in commit 852fb4e9 (marker `PREREG_Z7_QA_PAIRS.FROZEN`, 2026-12-16T12:02:04Z), after three read-only Codex reviews |
| Frozen file shas | PREREG e8541590…0717 · measure_judged.py f8e3f644…89fa · test_measure_judged.py 846a57c1…0f3c · label_census.py 589718ef…cb · dry_split.json c3c0d117…fffb (49 tests passed at the freeze) |
| Data | read-only copy of the production database (opened `mode=ro&immutable=1`), sha256 213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69, the same before and after the run |
| Command | `measure_judged.py <copy> <copy sha> RESULT_Z7_QA_PAIRS.json` at git HEAD 852fb4e9 |
| Versions | scikit-learn 1.4.2, numpy 2.5.4, scipy 1.18.1 |
| Run | 2026-12-16T12:11:42Z – 12:12:35Z (date -u), rc 0 |
| Output | `RESULT_Z7_QA_PAIRS.json` (copied next to this file), sha256 99bb82b52202beac3479d684e9ae09a47ca98c3d3076d0304dc6ca9f9d4e657a |

## 2. Deviation: the first run crashed at the write

The first run (start 2026-12-16T12:10:09Z, end 12:11:04Z, rc 1) was given a directory instead of a file as the output path and failed
with `IsADirectoryError` when it opened the output for writing. It printed and wrote no measured value: a search of its log for
result words and four-decimal numbers finds nothing (log sha256 8778779a…cca5). The second run used a file path and is the run reported
here. The measurement is deterministic (fixed split, fixed bootstrap seed 20261216), so a repeat cannot draw a different result; the
repeat fixed only the output path.

Also named: scipy 1.18.1 emitted `OptimizeWarning: Unknown solver options: iprint` four times from scikit-learn's L-BFGS fit (an option
scikit-learn 1.4.2 passes and this scipy no longer knows). It is not a `ConvergenceWarning`, which the frozen code treats as an error
and which did not occur.

## 3. Design counts (fixed by the dry split, confirmed by the run)

- Eligible judged searches 316 (excluded: 654 without both a positive and a negative, 16 with no pool vector on a side, 4 positives
  outside the pool). Every one of the 986 judged searches links to a conversation via `search_key`.
- Split: train 220 → final fit 219 (corrected, see §7: 221 = floor(316 × 0.7) → 220 after 1 removed for the same text as TEST →
  219 after 1 dropped by the label-time filter); DEV 44, DEV_eval 43; TEST 95 searches, 95 texts,
  48 clusters (sizes 1: 27, 2: 9, 3: 8, 4: 1, 5: 1, 7: 1, 10: 1). Pool 112,965 objects.
- TEST positives 173, all in the pool; 32.9 % are also positives of the final fit; 44 have a vector newer than their search, 0 an
  object newer; 2,151 pool objects were born at or after the TEST start. One judge version in TEST.

## 4. Numbers

| Measure | C (cosine) | Q (adapter, pairs) | P (adapter, pseudo-labels) |
|---|---|---|---|
| MRR, full pool | 0.42513 | 0.33908 | 0.14903 |
| MRR, cosine top 50 (stable sort) | 0.42484 | 0.36823 | 0.31682 |
| Hit@1 | 0.29474 | 0.21053 | 0.06316 |
| Hit@4 | 0.53684 | 0.44211 | 0.22105 |
| unjudged share at top 1 | 0.537 | 0.684 | 0.895 |
| unjudged share in top 4 | 0.674 | 0.750 | 0.887 |

- **Primary, Q − C:** −0.08605, cluster CI [−0.15104, −0.01988]; search-level CI (sensitivity only) [−0.15481, −0.01814].
- **P − C:** −0.27609, cluster CI [−0.37600, −0.17999].
- **Harm / gain:** Q ranks the best positive lower than C on 54 TEST searches and higher on 22.
- **c chosen on DEV_eval:** c_Q = 0.01, c_P = 0.01, the smallest value of the grid. DEV MRR: C 0.44782; Q 0.24110 / 0.15858 / 0.12985
  and P 0.12262 / 0.05377 / 0.03000 at c = 0.01 / 0.1 / 1.0.
- **Abstention of Q (descriptive):** floor 14.27 (10th percentile of the inner fit's top score on DEV), stop rate 5.3 % of all TEST
  searches, 2.7 % of the 37 hard ones.

## 5. Reading (what the numbers support, and what they do not)

- **Supported:** on this data, with this grader, a per-dimension query weighting fitted on judged pairs makes the ranking worse than
  cosine, and the pseudo-label variant much worse. DEV already pointed the same way: Q's DEV MRR falls monotonically as c grows, and
  the grid's smallest c was chosen, so the fitted weighting pulls away from what helps.
- **Not separable here: pooling bias.** The labels exist only for objects that past cosine searches showed. Q and P put more unjudged
  objects at the top (68 % and 90 % at top 1, against 54 % for C), and an unjudged object counts as not relevant. Part of the loss
  can therefore be truly relevant objects that were never graded (PREREG §7). The restricted view (cosine top 50) shrinks the gap
  from −0.086 to −0.057 but does not remove it. A fair test of a different ranker needs labels on what that ranker shows (an
  interleaved or randomised pool), not more fits on cosine-pooled labels.
- **Hypothesis, not tested:** with 219 searches and 1,024 dimensions the weighting is underdetermined; a low-rank or strongly
  regularised form might not lose, but this pre-registration tested one arm and one rule only.

## 6. Limits (from PREREG §7, unchanged)

One LLM grader; cosine-pooled labels; `ok`-free relevance only (no downstream success); one database copy; 48 clusters, so the
interval is wide. The H arm is outside this pre-registration and was not tested.

## 7. Corrections after Codex's read-only check (2026-12-16, codex#20261216848, answer to question:05eedbe8…, 13:29Z)

Codex confirmed "Q worse" by §5 on these judgments. It found the 28 design fields of the JSON equal to `dry_split.json`, the MRR, Hit,
DEV and interval values matching, and `git diff --stat 852fb4e9 1a5923f6` touching only the two result files. It could not redraw the
interval from aggregates. The decision does not change. These statements above were wrong or imprecise; they are corrected here and
not silently replaced:

1. **§3, train 220 → 219: wrong cause named.** The text said "1 removed for the same text as TEST". The JSON says
   `train_removed_same_text_as_test` 1 and `train_searches_dropped_by_label_time` 1: 221 = floor(316 × 0.7) → 220 by the same-text
   removal → 219 by the label-time filter. Corrected inline in §3.
2. **§3, "4 positives outside the pool":** `excluded.positives_outside_pool_dropped` = 4 counts **searches** with at least one positive
   outside the pool, not objects. TEST coverage of positives is 1.
3. **§2, "a repeat cannot draw a different result":** too strong. A fixed seed alone does not guarantee bitwise identity across
   processes. Precise: the measurement was computed twice and one run is evaluable; the first wrote no value (log check above).
4. **§5–6, "cosine-pooled labels":** the aggregates show only that the judged objects were **earlier shown** hits, of a cosine or
   hybrid search; `search_kind` is not reported in the result. P combines explicit and implicit negatives. Read "cosine-pooled" in §5
   and §6 as "pooled from earlier shown hits".
5. **§5, the hypothesis "219 searches and 1,024 dimensions is underdetermined":** the number of searches alone does not prove that the
   regularised problem is underdetermined. Codex's diagnosis instead (a provable property of the code, **not** a proven sole cause of
   this result): the features are redundant — for x = q ⊙ h, φ = (Σx, D·x), so φ0 = mean(φ1:); the L2 solution satisfies a = mean(b), and
   the effective weights are s = a·1 + D·b. `fit_pairs` fits a fresh regression in which the cosine solution is no prior, so c → 0
   shrinks toward 0, not toward the all-ones weighting (vi_mcp/query_adapter.py:190–218, research/z7/query_pairs.py:136–167; checked
   by Codex on a synthetic case against the original `Adapter.fit_pairs`, maximum deviation of the effective scales 8.2e−14).
   Codex's proposed follow-up (a separate study, not run, no re-optimising on this TEST): centre s on its mean and normalise it to a
   direction u (null case u = 0), score hᵀ[q ⊙ (1 + αu)], α fixed on early DEV including α = 0, fresh time-separated cases, the union
   of both methods' top k judged blind. Its synthetic function test (10 seeds, hidden permuted diagonal) gave MRR cosine 0.51379, free
   Q weights 0.03478, the correction 0.58619; that is a test with known truth, not evidence of benefit in production.
