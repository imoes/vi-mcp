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
- Split: train 220 → final fit 219 (1 removed for the same text as TEST); DEV 44, DEV_eval 43; TEST 95 searches, 95 texts,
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
