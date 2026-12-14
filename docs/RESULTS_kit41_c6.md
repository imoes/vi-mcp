# kit41 C6 (counterfactual-block rows) and C6R (a second kit40 control, seed 44) — results

**Decision (frozen rule, three seeds): H1 is "seed-dependent", and the no-harm test finds harm on rendering H. The prereg's reading
table gives "no pre-stated reading".** Only seed 46 holds (11:0). The same seed 46 is worse than its control on kit40 H (4:25). C6R
shows that at seed 44, retraining the unchanged kit40 recipe alone moves H1 by 1:11, the same size as C6's only "holds".

Preregs:
- C6: `PREREG_kit41_c6.md` (frozen in c7a5d9c6), amendment 1 (93668215) and the kit note `PREREG_kit41_c6_KIT.md` (285c748c).
- C6R: `PREREG_kit41_c6r.md` (frozen in 39f7a63c, sha256 1597ef0e…) and amendment 1 (2e28525e).
All of them were frozen before any C6 or C6R answer was scored.

**Timing.** C6R's prereg says that C6 is scored as soon as its answers exist and does not wait for C6R.
- C6's answers existed from 2026-12-04, 22:33 UTC (the coordinator's record).
- The coordinator held the scoring until C6R's answers existed too. That was the coordinator's hold, not the author's choice.
- So C6 was scored on 2026-12-05 at 09:41 UTC, after C6R.
- C6's frozen three-seed decision does not use C6R.
- No C6 or C6R outcome was seen by anyone before these scorer runs.

## Runs

**Answers.** The RTX 3060 wrote them, in vi-ft-kits as of ee45449. `sha256sum -c SHA256SUMS` is clean in all six results
directories.

| Adapter | C4 answers (160) | kit40 full answers (320) | logic adapter |
|---|---|---|---|
| kit40 control s44 / s45 / s46 | 88106e6e / 73b90a75 / 4aca2408 | ef187344 / df59aa5b / d9cd654a | dfca4c27 / 081513a5 / d0d2a1c0 |
| C6 c6s44 / c6s45 / c6s46 | 56a6cae5 / 0ae97b3c / a6349be6 | 02c73cbe / ef9ffc50 / 9f86de37 | d66042d6 / 2afb21c6 / fc9c3c9f |
| C6R r2s44 | 0f4862cd | dafcb904 | 209dc4bc |

Where the answer files come from:
- C6: `results/kit41-c6-c4-3060` and `results/kit41-c6-full-3060`.
- C6R: `results/kit41-c6r-c4-3060` (a1451fe) and `results/kit41-c6r-full-3060` (8c049a7).
- Control: `results/kit40-c4-3060` and `results/kit40-answers-3060`.

Checks on the answer files:
- Every file has as many unique ids as lines.
- The C4 answers all end with "stop".
- Full answers that ended at the budget: control 1 / 2 / 0, C6 4 / 2 / 0, r2s44 2.
- Each C6 and C6R logic adapter sha appears twice in the answer passes' `times.txt`, and it equals the sha in the training
  directory's `ADAPTER_sN.sha256`.

**C6R training** (vi-ft-kits 2f79654), checked by the coordinator:
- sft adapter 1be99916…, logic adapter 209dc4bc…; both stages exited 0.
- Audit: sft rows 11,264, rejected {}.
- `masked_prefix_turns` is absent, which counts as 0 under amendment 1.
- run.json was restored to 6e5c2ae9….
- Neither adapter equals kit40 s44's (sft a958cf43…, logic dfca4c27…).

**Inputs.**
- `score_c6.py` dc1df025…
- `eval_c4.jsonl` ecf4892c…
- `eval_kit40.jsonl` 4dedd298…
- `kollektiv120.py` e5e6a546…

The 11 repository pins of `PREREG_kit41_c6r.sha256` check OK.

**Command.**
- `score_c6.py kollektiv120.py eval_c4.jsonl eval_kit40.jsonl SEED=C4_A,C4_B,FULL_A,FULL_B …`, run from the vi-mcp-sr root.
- Interpreter: /usr/bin/python3.12 with clingo 5.8.3 and `-B`.
- Limits: `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, `OMP_NUM_THREADS=4`, one process at a time.

| Call | Seeds | A (listed first, "c6" in the output) | B ("control") |
|---|---|---|---|
| C6 | 44, 45, 46 | C6 | kit40 control |
| Y1, the C6R yardstick | 44 | r2s44 | kit40 control |
| Y2, descriptive | 44 | C6 c6s44 | r2s44 |

**Outputs.** Each call ran twice in separate processes, between 09:41:07 and 09:41:28 UTC. Every run exited 0 with empty stderr,
and the two outputs of each call are byte-identical.
- C6: **e05968480f55635db5b3727efec3084fbb24a064685050854eea84319afda09d**
- Y1: **30b270434d3b2d794df1d9f1ccd281c75b11893a38c00dd7cc8d3659968651d6**
- Y2: **50f7bf39fca8abb7ffc314971024300fedeef1d9e33ca7ed2df15f8d44a25cb4**

The kit41 data directory's `c6_score/` holds:
- `in/`, the inputs, with `SHA256SUMS_in` e281e2cc…;
- both runs of each call with their stderr files, with `SHA256SUMS_out` 0578dfcf….

**Recount: PASS** (the coordinator, 09:43 UTC). The coordinator used:
- their own pairing;
- their own exact two-sided McNemar (math.comb);
- their own Holm over the 6 no-harm tests.

Only the frozen judges `score_c4.judge` and `score_k40.exact` were reused. Every count, p value and verdict matches.

## C6: the frozen decision

The counts are discordant pairs, written b:c with b = C6 only and c = control only. The p values are exact McNemar.

**H1, primary.** Follow on the 80 C4 mut items, per seed:

| Seed | C6 / control follow | b:c | p | Verdict |
|---|---|---|---|---|
| 44 | 65 / 65 | 1:1 | 1 | not decided |
| 45 | 65 / 63 | 2:0 | 0.5 | not decided |
| 46 | 64 / 53 | 11:0 | 0.00098 | **holds** |

**Over the seeds: "seed-dependent"** (1 holds, 2 not decided, none reverse).

**No-harm (decides).** kit40 arm 1, C6 vs control, with Holm over the 6 tests:

| Seed | L: C6 / control, b:c, Holm p | H: C6 / control, b:c, Holm p |
|---|---|---|
| 44 | 158 / 159, 0:1, 1 | 124 / 127, 15:18, 1 |
| 45 | 158 / 119, **39:0**, 2.2e-11 (C6 better) | 124 / 136, 10:22, 0.20 |
| 46 | 158 / 159, 0:1, 1 | 127 / 148, **4:25, 0.00052: harm** |

**Harm on H** (seed 46); no harm on L.

**Reading (the prereg's table, as `score_c6.py` prints it): "no pre-stated reading"**, because H1 is seed-dependent.
- The absence of evidence is not read as a negative result.
- The H1 label "seed-dependent" and the harm on H are reported beside it.

**Descriptive** (decides nothing):

| Seed | L-mut b:c | H-mut b:c | Without drop:author (post hoc, 64 items) | Gold b:c (C6 / control) | Dose reading | arm 2 L b:c | arm 2 H b:c |
|---|---|---|---|---|---|---|---|
| 44 | 1:1 | 0:0 | 0:0 | 0:0 (78 / 78) | not applicable | 0:1 | 12:14 |
| 45 | 0:0 | 2:0 | 1:0 | 0:2 (76 / 78) | specific | 37:0 | 7:22 (p 0.0081) |
| 46 | 6:0 (p 0.031) | 5:0 (p 0.063) | 11:0 (p 0.00098) | 0:1 (77 / 78) | specific | 0:0 | 2:20 (p 0.00012) |

- At seed 46, all 11 H1 discordant items lie outside the 16 drop:author items.
- At seed 45, C6 gains 39:0 on kit40 L arm 1 over a control that scored 119 of 160. That control value is the low end of kit40's
  literal range (RESULTS_kit40: 119–159).

## C6R: the run-to-run yardstick at seed 44

**Y1, retrain (r2s44) vs kit40 control s44.** The same recipe, data, seed and GPU; only the training run differs.

| Measure | r2s44 / control | b:c | p | Verdict |
|---|---|---|---|---|
| H1, 80 mut | 55 / 65 | **1:11** | 0.0063 | **reverse** |
| L-mut / H-mut | — | 0:2 / 1:9 | 0.5 / 0.021 | not decided / reverse |
| without drop:author (64) | 54 / 64 | 0:10 | 0.0020 | reverse |
| gold, 80 | 67 / 78 | 0:11 | 0.00098 | (dose reading not applicable) |
| no-harm arm 1, L | 154 / 159 | 0:5 | Holm 0.125 | no harm |
| no-harm arm 1, H | 121 / 127 | 17:23 | Holm 0.43 | no harm |
| arm 2 L / H | 159 / 160 and 136 / 120 | 0:1 / 24:8 | 1 / 0.0070 | descriptive |

**Y2, C6 s44 vs the retrain** (descriptive):
- H1 is 11:1 (p 0.0063), "holds"; gold is 11:0, dose reading "not specific".
- No-harm arm 1: L 5:1, H 20:17. Arm 2: L 1:1, H 3:21 (p 0.00028).
- C6 s44 matches the kit40 control (1:1), so Y2 mostly mirrors Y1.

**The pre-stated sentence** (PREREG_kit41_c6r, chosen by Y1's H1 verdict "reverse"), added to C6's seed-44 result:

> At seed 44 a retrain alone crosses the per-seed H1 threshold; C6's seed-44 H1 label is not separable from retraining.

**No-harm sentence: not added.** Y1 shows no harm on L or on H (Holm p 0.125 and 0.43), so "At seed 44 a retrain alone shows harm
on R" does not apply.

**Named observation, descriptive, no rule change** (stated with the coordinator's recount):
- The retrain-vs-control swing at seed 44 (1:11) is as large as C6's only "holds" (seed 46, 11:0).
- Y1's gold also moves, by 0:11.
- So a per-seed H1 of the size C6 reached lies within one retrain's swing.
- By the prereg this is **not** transferred to seed 46: s46's "holds" and its harm on H keep their frozen labels and get no C6R
  sentence.

**Adapter observation** (pre-registered as an observation):
- r2s44's sft adapter (1be99916…) differs from kit40 s44's (a958cf43…) and from C6 s44's (e039ba2c…).
- r2s44's logic adapter (209dc4bc…) differs from kit40 s44's (dfca4c27…).
- The same seed, data, recipe and GPU do not reproduce the adapter bytes. This matches the sft observation in PREREG_kit41_c6r.

## Limits

- **Three seeds** for C6, and seed variance is large (RESULTS_kit40: literal 119–159).
- **One retrain at one seed** is one draw from the run-to-run distribution. It gives no variance and no interval, and it is not
  transferred to seeds 45 and 46.
- A "no harm" in Y1 does not show that retraining is harmless in general.
- **The H1 test items (C4) were built by the author** from kit40 worlds before C6 was designed (PREREG_kit41_c6, "Dependencies and
  limits"). drop:author is trained in at most one C6 row but makes 16 of the 80 mut items per seed (amendment 1).
- **The runtime differs from the control's** by vi-mcp 6f2feb85's masked-prefix change only. C6R uses the control's runtime.
- **One-seed Holm.** For Y1 and Y2, the frozen scorer's no-harm Holm runs over 2 tests (L and H), not 6. That is how it handles one
  seed.

## What this does not claim

- It does not claim that counterfactual rows make the verdict follow the block. H1 is seed-dependent, and the one holding seed is
  within one retrain's swing at another seed.
- It does not claim that C6 harms accuracy in general. Harm on H was found in one seed (s46), and C6R did not test that seed.
- It does not claim that retraining at seed 44 is typical of the other seeds.
