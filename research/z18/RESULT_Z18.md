# Z18 RESULT: a per-sentence FOL reader (≤ 1.7B) plus clingo against the fine-tuned Qwen3-4B of arXiv 2601.09446

Status: **scored and counted.** The coordinator counted first and checked the outputs byte for byte (2026-12-14, §6), and this
recount gives the same files. Prereg: `PREREG_Z18.md` (frozen 8e704c31) and Amendment 1 `PREREG_Z18_AMEND1.md` (frozen 7285a828).
Scorer: frozen `z18_score.py` (sha256 9854825c…). The tables below come from `z18_tables.py`, which only formats the scorer's JSON.

## 1. Outcome (as frozen, §7 of the prereg)

**FALSIFIED: R1.7 does not beat the 4B on ProntoQA or on ProverQA-hard.** The primary scoring (`rerun/final`, Amendment 1) and the
secondary scoring (`out/` as it is) give the same outcome and the same median-seed numbers on all three external benchmarks.

| benchmark | bar (4B, Table 2) | needed at n | R1.7 median seed | Wilson lower | BEATEN | E1.7 median seed | clingo not shown |
|---|---|---|---|---|---|---|---|
| ProntoQA | 64.40 % | 343 / 500 | 45 / 500 (9.0 %, seed 3) | 6.8 % | no | 342 / 500 (68.4 %) | yes (R−E −0.594; McNemar b 9, c 306, p 1.0) |
| ProverQA-hard | 43.00 % | 237 / 500 | 156 / 500 (31.2 %, seed 3) | 27.3 % | no | 239 / 500 (47.8 %) | yes (R−E −0.166; b 32, c 115, p ≈ 1.0) |
| FOLIO (secondary) | 40.39 % | 97 / 204 | 76 / 204 (37.3 %, seed 3) | 30.9 % | no | 157 / 204 (77.0 %) | yes (R−E −0.397; b 18, c 99, p ≈ 1.0) |

- FOLIO with the unknown record counted against us: (k − 1) / 203 = 0.369, Wilson lower 0.306.
- **0.6B clause holds:** R0.6's median seed on T-PW is 590 / 600 = 0.983 > 0.6867 (secondary: 584 / 600 = 0.973). The prereg labels
  this clause **"weak, in-distribution"**: T-PW is in the training distribution, and 68.67 % is a 5-shot value of a model that was
  not fine-tuned. Exploratory (§5.2): 2380 of the 4495 distinct T-PW sentences (52.9 %) occur verbatim among the reader training
  sentences, and both base models write all 4495 lines byte-identically; the clause shows recall of the training language rather
  than reading.
- **Gate 0** passed on all three parts before any GPU use (G0-PW, G0-PQ, G0-FO; recount 5314b81c).
- **"clingo not shown" on all three benchmarks:** the end-to-end control E1.7 (same base, same data sources, label only) is far
  better than the reader on every external benchmark.
- **Against the prereg's expectations (§9, Schätzung before data):** R1.7 on ProntoQA was expected at about 75 % (55–92) and came
  out at 9 %; ProverQA-hard was expected at about 45 % (30–62) and came out at 31 %. E1.7 was expected near the majority class on
  ProntoQA (55–65 %) and came out at 68 %; on ProverQA-hard 35–45 % expected, 48 % measured. The expectation that naming
  consistency is the main risk (§9, FOLIO line) is consistent with the exploratory counts in §5, which do not prove it.

## 2. Amendment 1: the oom-row rerun

- The original outputs had rows marked out of memory at batch size 1 (R0.6 s1/s2/s3 64 each, R1.7 s1 16; all other files 0).
- Rerun at batch size 1 in a fresh process, 2026-12-13T23:06:17Z to 2026-12-14T00:40:27Z, before HARD_END 01:03:05Z. All 208 keys
  were reached (`not_rerun` 0). End classes: eos 204, runaway 3 (R0.6 s2 1, R0.6 s3 2), oom again 1 (R1.7 s1).
- **The refuting observation of Amendment 1 §1 (most rerun rows OOM again or run away) did not occur: 4 of 208.** This supports,
  and does not prove, the explanation that the batch-halving recursion inside the exception handler cascaded down to batch 1.
- The 20 files without oom rows are byte-identical in `rerun/final` and `out/`. The coordinator's independent check: same row
  counts and key sets in all 24 files, no duplicate keys, 0 non-oom rows changed, the one oom-again row byte-equal to its original.
- Effect on the scores: only reader cells whose files had oom rows change (table "Secondary minus primary" below). The decision
  does not change.

## 3. Runs

| step | arm | seconds per seed (s1 / s2 / s3) |
|---|---|---|
| train | R1.7 | 2747 / 2747 / 2745 |
| train | R0.6 | 1505 / 1506 / 1504 |
| train | E1.7 | 7556 / 7545 / 7540 |
| reader inference, all six test sets | R1.7 | 490 / 472 / 478 |
| reader inference, all six test sets | R0.6 | 447 / 490 / 473 |
| label inference, per bench | E1.7 | pronto 25, proverh 36, folio 13, pw 32, easy 20, medium 27 (each seed) |

- One RTX 3070 (8 GB), image `claude-ft-bench:cuda-gcc` pinned by id, `--network none`, `HF_HUB_OFFLINE=1`. Slot 1 and slot 2:
  every step exit 0; slot-2 peak GPU memory 4501 MiB.
- Every output went to the coordinator unread with its sha256 (slot 1: `SHA256SUMS_slot1`; slot 2: `SHA256SUMS_slot2`, 76 files;
  rerun: `SHA256SUMS_rerun`, 130 files, `SHA256SUMS_rerun_final` d4f41094…). The coordinator counted first each time.
- **Operational notes** (named here, as the prereg asks; none of them changes a frozen rule):
  - The models were loaded by hub id from a dedicated cache directory mounted at `/root/.cache/huggingface`
    (`HF_HUB_OFFLINE=1`); the cache and its `model_record.txt` are the record of the exact weights.
  - The 0.6B blobs were copied dereferenced into that cache.
  - The slot script was run as `bash ./z18_slot.sh` because its file mode on the host was 644.
  - `new_tokens` in the meta files is the padded batch length, not the per-row length.
  - `base_revision` is `null` in the run records: transformers 5.23.0 leaves `_commit_hash` unset. Named deviation (Amendment 1
    §1, Finding 2); the revision is proven from the cache.
  - The second slot was started by a chain script after slot 1 (`chain2.sh`).
  - Batch splits after an out-of-memory error are not logged; only rows that fail at batch 1 are visible.

## 4. Full tables

### Primary (rerun/final)

| arm | bench | seed | correct / n | accuracy | Wilson lower | yield | acc. on answered | failures |
|---|---|---|---|---|---|---|---|---|
| R1.7 | pronto | 1 | 23 / 500 | 0.046 | 0.031 | 0.986 | 0.047 | unparsed 7 |
| R1.7 | pronto | 2 | 58 / 500 | 0.116 | 0.091 | 0.946 | 0.123 | unparsed 27 |
| R1.7 | pronto | 3 (median) | 45 / 500 | 0.090 | 0.068 | 0.932 | 0.097 | unparsed 34 |
| R1.7 | proverh | 1 | 156 / 500 | 0.312 | 0.273 | 0.892 | 0.350 | inconsistent 5, runaway 1, too_big 1, unparsed 47 |
| R1.7 | proverh | 2 | 163 / 500 | 0.326 | 0.286 | 0.896 | 0.364 | inconsistent 7, too_big 1, unparsed 44 |
| R1.7 | proverh | 3 (median) | 156 / 500 | 0.312 | 0.273 | 0.886 | 0.352 | inconsistent 8, too_big 1, unparsed 48 |
| R1.7 | folio | 1 | 79 / 204 | 0.387 | 0.323 | 0.946 | 0.409 | unparsed 11 |
| R1.7 | folio | 2 | 75 / 204 | 0.368 | 0.304 | 0.912 | 0.403 | unparsed 18 |
| R1.7 | folio | 3 (median) | 76 / 204 | 0.373 | 0.309 | 0.931 | 0.400 | unparsed 14 |
| R1.7 | pw | 1 | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R1.7 | pw | 2 (median) | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R1.7 | pw | 3 | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R1.7 | easy | 1 (median) | 205 / 500 | 0.410 | 0.368 | 0.976 | 0.420 | inconsistent 1, unparsed 11 |
| R1.7 | easy | 2 | 209 / 500 | 0.418 | 0.376 | 0.968 | 0.432 | inconsistent 2, unparsed 14 |
| R1.7 | easy | 3 | 196 / 500 | 0.392 | 0.350 | 0.966 | 0.406 | inconsistent 4, unparsed 13 |
| R1.7 | medium | 1 | 193 / 500 | 0.386 | 0.344 | 0.954 | 0.405 | inconsistent 1, unparsed 22 |
| R1.7 | medium | 2 (median) | 195 / 500 | 0.390 | 0.348 | 0.956 | 0.408 | unparsed 22 |
| R1.7 | medium | 3 | 199 / 500 | 0.398 | 0.356 | 0.958 | 0.415 | inconsistent 2, too_big 1, unparsed 18 |
| R0.6 | pronto | 1 (median) | 27 / 500 | 0.054 | 0.037 | 1.000 | 0.054 | none |
| R0.6 | pronto | 2 | 77 / 500 | 0.154 | 0.125 | 1.000 | 0.154 | none |
| R0.6 | pronto | 3 | 24 / 500 | 0.048 | 0.032 | 1.000 | 0.048 | none |
| R0.6 | proverh | 1 (median) | 134 / 500 | 0.268 | 0.231 | 0.740 | 0.362 | inconsistent 14, unparsed 116 |
| R0.6 | proverh | 2 | 130 / 500 | 0.260 | 0.223 | 0.660 | 0.394 | inconsistent 38, unparsed 132 |
| R0.6 | proverh | 3 | 141 / 500 | 0.282 | 0.244 | 0.796 | 0.354 | inconsistent 15, runaway 1, unparsed 86 |
| R0.6 | folio | 1 | 77 / 204 | 0.377 | 0.314 | 0.922 | 0.410 | unparsed 16 |
| R0.6 | folio | 2 | 69 / 204 | 0.338 | 0.277 | 0.936 | 0.361 | unparsed 13 |
| R0.6 | folio | 3 (median) | 72 / 204 | 0.353 | 0.291 | 0.863 | 0.409 | inconsistent 3, runaway 3, unparsed 22 |
| R0.6 | pw | 1 | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R0.6 | pw | 2 (median) | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R0.6 | pw | 3 | 590 / 600 | 0.983 | 0.970 | 0.998 | 0.985 | inconsistent 1 |
| R0.6 | easy | 1 | 196 / 500 | 0.392 | 0.350 | 0.916 | 0.428 | inconsistent 15, unparsed 27 |
| R0.6 | easy | 2 | 180 / 500 | 0.360 | 0.319 | 0.864 | 0.417 | inconsistent 29, runaway 1, unparsed 38 |
| R0.6 | easy | 3 (median) | 182 / 500 | 0.364 | 0.323 | 0.898 | 0.405 | inconsistent 17, unparsed 34 |
| R0.6 | medium | 1 (median) | 170 / 500 | 0.340 | 0.300 | 0.822 | 0.414 | inconsistent 17, unparsed 72 |
| R0.6 | medium | 2 | 160 / 500 | 0.320 | 0.281 | 0.732 | 0.437 | inconsistent 48, unparsed 86 |
| R0.6 | medium | 3 | 173 / 500 | 0.346 | 0.306 | 0.852 | 0.406 | inconsistent 17, unparsed 57 |
| E1.7 | pronto | 1 | 324 / 500 | 0.648 | 0.605 | 0.940 | 0.689 | unparsed 30 |
| E1.7 | pronto | 2 | 420 / 500 | 0.840 | 0.805 | 0.996 | 0.843 | unparsed 2 |
| E1.7 | pronto | 3 (median) | 342 / 500 | 0.684 | 0.642 | 0.910 | 0.752 | unparsed 45 |
| E1.7 | proverh | 1 (median) | 239 / 500 | 0.478 | 0.435 | 1.000 | 0.478 | none |
| E1.7 | proverh | 2 | 245 / 500 | 0.490 | 0.446 | 1.000 | 0.490 | none |
| E1.7 | proverh | 3 | 225 / 500 | 0.450 | 0.407 | 1.000 | 0.450 | none |
| E1.7 | folio | 1 (median) | 157 / 204 | 0.770 | 0.707 | 1.000 | 0.770 | none |
| E1.7 | folio | 2 | 154 / 204 | 0.755 | 0.692 | 1.000 | 0.755 | none |
| E1.7 | folio | 3 | 160 / 204 | 0.784 | 0.723 | 1.000 | 0.784 | none |
| E1.7 | pw | 1 (median) | 563 / 600 | 0.938 | 0.916 | 1.000 | 0.938 | none |
| E1.7 | pw | 2 | 554 / 600 | 0.923 | 0.899 | 1.000 | 0.923 | none |
| E1.7 | pw | 3 | 565 / 600 | 0.942 | 0.920 | 1.000 | 0.942 | none |
| E1.7 | easy | 1 | 345 / 500 | 0.690 | 0.648 | 1.000 | 0.690 | none |
| E1.7 | easy | 2 | 321 / 500 | 0.642 | 0.599 | 1.000 | 0.642 | none |
| E1.7 | easy | 3 (median) | 322 / 500 | 0.644 | 0.601 | 1.000 | 0.644 | none |
| E1.7 | medium | 1 | 309 / 500 | 0.618 | 0.575 | 1.000 | 0.618 | none |
| E1.7 | medium | 2 (median) | 300 / 500 | 0.600 | 0.556 | 1.000 | 0.600 | none |
| E1.7 | medium | 3 | 291 / 500 | 0.582 | 0.538 | 1.000 | 0.582 | none |

### Primary: predictions by gold label (scorer field by_gold_label)

| arm | bench | seed | counts |
|---|---|---|---|
| R1.7 | pronto | 1 | False:right 13, False:wrong 229, True:right 10, True:wrong 248 |
| R1.7 | pronto | 2 | False:right 26, False:wrong 216, True:right 32, True:wrong 226 |
| R1.7 | pronto | 3 | False:right 19, False:wrong 223, True:right 26, True:wrong 232 |
| R1.7 | proverh | 1 | False:right 1, False:wrong 182, True:right 2, True:wrong 141, Uncertain:right 153, Uncertain:wrong 21 |
| R1.7 | proverh | 2 | False:right 2, False:wrong 181, True:right 2, True:wrong 141, Uncertain:right 159, Uncertain:wrong 15 |
| R1.7 | proverh | 3 | False:right 3, False:wrong 180, True:right 1, True:wrong 142, Uncertain:right 152, Uncertain:wrong 22 |
| R1.7 | folio | 1 | False:right 4, False:wrong 59, True:right 11, True:wrong 61, Uncertain:right 64, Uncertain:wrong 5 |
| R1.7 | folio | 2 | False:right 4, False:wrong 59, True:right 9, True:wrong 63, Uncertain:right 62, Uncertain:wrong 7 |
| R1.7 | folio | 3 | False:right 5, False:wrong 58, True:right 7, True:wrong 65, Uncertain:right 64, Uncertain:wrong 5 |
| R1.7 | pw | 1 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R1.7 | pw | 2 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R1.7 | pw | 3 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R1.7 | easy | 1 | False:right 19, False:wrong 135, True:right 29, True:wrong 151, Uncertain:right 157, Uncertain:wrong 9 |
| R1.7 | easy | 2 | False:right 22, False:wrong 132, True:right 27, True:wrong 153, Uncertain:right 160, Uncertain:wrong 6 |
| R1.7 | easy | 3 | False:right 17, False:wrong 137, True:right 18, True:wrong 162, Uncertain:right 161, Uncertain:wrong 5 |
| R1.7 | medium | 1 | False:right 1, False:wrong 153, True:right 4, True:wrong 143, Uncertain:right 188, Uncertain:wrong 11 |
| R1.7 | medium | 2 | False:right 4, False:wrong 150, True:right 1, True:wrong 146, Uncertain:right 190, Uncertain:wrong 9 |
| R1.7 | medium | 3 | False:right 8, False:wrong 146, True:right 1, True:wrong 146, Uncertain:right 190, Uncertain:wrong 9 |
| R0.6 | pronto | 1 | False:right 13, False:wrong 229, True:right 14, True:wrong 244 |
| R0.6 | pronto | 2 | False:right 42, False:wrong 200, True:right 35, True:wrong 223 |
| R0.6 | pronto | 3 | False:right 10, False:wrong 232, True:right 14, True:wrong 244 |
| R0.6 | proverh | 1 | False:right 1, False:wrong 182, True:right 1, True:wrong 142, Uncertain:right 132, Uncertain:wrong 42 |
| R0.6 | proverh | 2 | False:right 8, False:wrong 175, True:right 5, True:wrong 138, Uncertain:right 117, Uncertain:wrong 57 |
| R0.6 | proverh | 3 | False:right 1, False:wrong 182, True:right 2, True:wrong 141, Uncertain:right 138, Uncertain:wrong 36 |
| R0.6 | folio | 1 | False:right 7, False:wrong 56, True:right 9, True:wrong 63, Uncertain:right 61, Uncertain:wrong 8 |
| R0.6 | folio | 2 | False:right 4, False:wrong 59, True:right 5, True:wrong 67, Uncertain:right 60, Uncertain:wrong 9 |
| R0.6 | folio | 3 | False:right 7, False:wrong 56, True:right 7, True:wrong 65, Uncertain:right 58, Uncertain:wrong 11 |
| R0.6 | pw | 1 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R0.6 | pw | 2 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R0.6 | pw | 3 | False:right 200, True:right 199, True:wrong 1, Uncertain:right 191, Uncertain:wrong 9 |
| R0.6 | easy | 1 | False:right 16, False:wrong 138, True:right 24, True:wrong 156, Uncertain:right 156, Uncertain:wrong 10 |
| R0.6 | easy | 2 | False:right 13, False:wrong 141, True:right 23, True:wrong 157, Uncertain:right 144, Uncertain:wrong 22 |
| R0.6 | easy | 3 | False:right 14, False:wrong 140, True:right 19, True:wrong 161, Uncertain:right 149, Uncertain:wrong 17 |
| R0.6 | medium | 1 | False:right 2, False:wrong 152, True:right 3, True:wrong 144, Uncertain:right 165, Uncertain:wrong 34 |
| R0.6 | medium | 2 | False:right 7, False:wrong 147, True:right 4, True:wrong 143, Uncertain:right 149, Uncertain:wrong 50 |
| R0.6 | medium | 3 | False:right 3, False:wrong 151, True:right 2, True:wrong 145, Uncertain:right 168, Uncertain:wrong 31 |
| E1.7 | pronto | 1 | False:right 203, False:wrong 39, True:right 121, True:wrong 137 |
| E1.7 | pronto | 2 | False:right 222, False:wrong 20, True:right 198, True:wrong 60 |
| E1.7 | pronto | 3 | False:right 194, False:wrong 48, True:right 148, True:wrong 110 |
| E1.7 | proverh | 1 | False:right 51, False:wrong 132, True:right 49, True:wrong 94, Uncertain:right 139, Uncertain:wrong 35 |
| E1.7 | proverh | 2 | False:right 50, False:wrong 133, True:right 44, True:wrong 99, Uncertain:right 151, Uncertain:wrong 23 |
| E1.7 | proverh | 3 | False:right 48, False:wrong 135, True:right 34, True:wrong 109, Uncertain:right 143, Uncertain:wrong 31 |
| E1.7 | folio | 1 | False:right 43, False:wrong 20, True:right 62, True:wrong 10, Uncertain:right 52, Uncertain:wrong 17 |
| E1.7 | folio | 2 | False:right 39, False:wrong 24, True:right 60, True:wrong 12, Uncertain:right 55, Uncertain:wrong 14 |
| E1.7 | folio | 3 | False:right 43, False:wrong 20, True:right 60, True:wrong 12, Uncertain:right 57, Uncertain:wrong 12 |
| E1.7 | pw | 1 | False:right 188, False:wrong 12, True:right 188, True:wrong 12, Uncertain:right 187, Uncertain:wrong 13 |
| E1.7 | pw | 2 | False:right 186, False:wrong 14, True:right 183, True:wrong 17, Uncertain:right 185, Uncertain:wrong 15 |
| E1.7 | pw | 3 | False:right 195, False:wrong 5, True:right 192, True:wrong 8, Uncertain:right 178, Uncertain:wrong 22 |
| E1.7 | easy | 1 | False:right 87, False:wrong 67, True:right 128, True:wrong 52, Uncertain:right 130, Uncertain:wrong 36 |
| E1.7 | easy | 2 | False:right 78, False:wrong 76, True:right 106, True:wrong 74, Uncertain:right 137, Uncertain:wrong 29 |
| E1.7 | easy | 3 | False:right 80, False:wrong 74, True:right 114, True:wrong 66, Uncertain:right 128, Uncertain:wrong 38 |
| E1.7 | medium | 1 | False:right 59, False:wrong 95, True:right 88, True:wrong 59, Uncertain:right 162, Uncertain:wrong 37 |
| E1.7 | medium | 2 | False:right 59, False:wrong 95, True:right 70, True:wrong 77, Uncertain:right 171, Uncertain:wrong 28 |
| E1.7 | medium | 3 | False:right 53, False:wrong 101, True:right 69, True:wrong 78, Uncertain:right 169, Uncertain:wrong 30 |

### Primary: T-PW with the directional forward chainer (secondary, decides nothing)

| arm | seed | correct / n | failures | by gold label |
|---|---|---|---|---|
| R1.7 | 1 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R1.7 | 2 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R1.7 | 3 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R0.6 | 1 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R0.6 | 2 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R0.6 | 3 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |

### Primary decision block

```json
{
 "needed": {
  "pronto": "343/500",
  "proverh": "237/500",
  "folio": "97/204"
 },
 "clingo_qualifier": {
  "pronto": {
   "R_minus_E": -0.5940000000000001,
   "b": 9,
   "c": 306,
   "p_one_sided": 1.0,
   "clingo_not_shown": true
  },
  "proverh": {
   "R_minus_E": -0.16599999999999998,
   "b": 32,
   "c": 115,
   "p_one_sided": 0.9999999999995303,
   "clingo_not_shown": true
  },
  "folio": {
   "R_minus_E": -0.3970588235294118,
   "b": 18,
   "c": 99,
   "p_one_sided": 0.9999999999999991,
   "clingo_not_shown": true
  }
 },
 "beaten": {
  "pronto": false,
  "proverh": false,
  "folio": false
 },
 "folio_203": {
  "k_minus_1_over_203": 0.3694581280788177,
  "wilson_lower": 0.30606167174143833
 },
 "outcome": "FALSIFIED (pronto, proverh not beaten)",
 "clause_0_6B": {
  "accuracy": 0.9833333333333333,
  "bar": 0.6867,
  "falsified": false,
  "label": "weak, in-distribution"
 }
}
```

Gate 0: {"G0-PW": true, "G0-PQ": true, "G0-FO": true}

### Secondary minus primary (cells that differ)

| arm | bench | seed | primary correct | secondary correct | primary failures | secondary failures |
|---|---|---|---|---|---|---|
| R1.7 | proverh | 1 | 156 | 151 | inconsistent 5, runaway 1, too_big 1, unparsed 47 | inconsistent 5, runaway 16, too_big 1, unparsed 46 |
| R0.6 | proverh | 1 | 134 | 128 | inconsistent 14, unparsed 116 | inconsistent 13, runaway 35, unparsed 102 |
| R0.6 | proverh | 3 | 141 | 134 | inconsistent 15, runaway 1, unparsed 86 | inconsistent 14, runaway 38, unparsed 77 |
| R0.6 | folio | 1 | 77 | 76 | unparsed 16 | runaway 6, unparsed 12 |
| R0.6 | folio | 2 | 69 | 64 | unparsed 13 | runaway 10, unparsed 13 |
| R0.6 | folio | 3 | 72 | 62 | inconsistent 3, runaway 3, unparsed 22 | inconsistent 3, runaway 23, unparsed 21 |
| R0.6 | pw | 2 | 590 | 532 | inconsistent 1 | inconsistent 1, runaway 58 |
| R0.6 | pw | 3 | 590 | 584 | inconsistent 1 | inconsistent 1, runaway 6 |
| R0.6 | easy | 1 | 196 | 195 | inconsistent 15, unparsed 27 | inconsistent 15, runaway 6, unparsed 27 |
| R0.6 | easy | 2 | 180 | 178 | inconsistent 29, runaway 1, unparsed 38 | inconsistent 29, runaway 7, unparsed 37 |
| R0.6 | easy | 3 | 182 | 178 | inconsistent 17, unparsed 34 | inconsistent 17, runaway 10, unparsed 34 |
| R0.6 | medium | 1 | 170 | 165 | inconsistent 17, unparsed 72 | inconsistent 16, runaway 15, unparsed 72 |

### Secondary: T-PW with the directional forward chainer (secondary, decides nothing)

| arm | seed | correct / n | failures | by gold label |
|---|---|---|---|---|
| R1.7 | 1 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R1.7 | 2 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R1.7 | 3 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R0.6 | 1 | 600 / 600 | none | False:right 200, True:right 200, Uncertain:right 200 |
| R0.6 | 2 | 542 / 600 | runaway 58 | False:right 184, False:wrong 16, True:right 174, True:wrong 26, Uncertain:right 184, Uncertain:wrong 16 |
| R0.6 | 3 | 594 / 600 | runaway 6 | False:right 197, False:wrong 3, True:right 198, True:wrong 2, Uncertain:right 199, Uncertain:wrong 1 |

### Secondary decision block

```json
{
 "needed": {
  "pronto": "343/500",
  "proverh": "237/500",
  "folio": "97/204"
 },
 "clingo_qualifier": {
  "pronto": {
   "R_minus_E": -0.5940000000000001,
   "b": 9,
   "c": 306,
   "p_one_sided": 1.0,
   "clingo_not_shown": true
  },
  "proverh": {
   "R_minus_E": -0.16599999999999998,
   "b": 32,
   "c": 115,
   "p_one_sided": 0.9999999999995303,
   "clingo_not_shown": true
  },
  "folio": {
   "R_minus_E": -0.3970588235294118,
   "b": 18,
   "c": 99,
   "p_one_sided": 0.9999999999999991,
   "clingo_not_shown": true
  }
 },
 "beaten": {
  "pronto": false,
  "proverh": false,
  "folio": false
 },
 "folio_203": {
  "k_minus_1_over_203": 0.3694581280788177,
  "wilson_lower": 0.30606167174143833
 },
 "outcome": "FALSIFIED (pronto, proverh not beaten)",
 "clause_0_6B": {
  "accuracy": 0.9733333333333334,
  "bar": 0.6867,
  "falsified": false,
  "label": "weak, in-distribution"
 }
}
```

## 5. EXPLORATORY (not preregistered; decides nothing)

Everything in this section was counted after the coordinator's GO for reading, with `z18_explore.py` (counts only, no text). It
uses the frozen scorer's own `score_reader` and `z18_fol` functions, so every label is exactly the scored one. The coordinator
first counted the predicted-label distribution independently (its scratchpad script `z18_pred_dist.py`); the counts below agree.

**5.1 The readers answer "Uncertain" almost always off-distribution.**

| reader run | ProntoQA predicted Uncertain (gold has no Uncertain) | ProverQA-hard predicted True or False | FOLIO predicted True or False |
|---|---|---|---|
| R1.7 s1 / s2 / s3 | 470 / 415 / 421 of 500 | 5 / 6 / 5 of 500 | 19 / 14 / 14 of 204 |
| R0.6 s1 / s2 / s3 | 473 / 423 / 476 of 500 | 4 / 19 / 7 of 500 | 19 / 14 / 16 of 204 |

- On ProntoQA every decided answer of every reader run is right: R1.7 23/23, 58/58, 45/45; R0.6 27/27, 77/77, 24/24 decided items
  correct. The accuracy is low because the goal is almost never derived, not because the derivations are wrong.
- On ProverQA-hard and FOLIO, almost all correct reader answers are gold-Uncertain items answered Uncertain (e.g. R1.7 s3
  ProverQA-hard: 152 of 156 correct answers are gold Uncertain).
- ProverQA easy and medium show the same pattern (Uncertain on 352–473 of 500).

**5.2 T-PW: the six reader runs are identical, and the ten errors are the semantics class of Gate 0.**

- All **4495** T-PW sentence lines are byte-identical in all six reader runs (R1.7 and R0.6, three seeds each).
- So all six runs have the same counts (590 right, 9 wrong, 1 inconsistent) and the **same ten wrong items**.
- The ten: gold Uncertain → False 6, gold Uncertain → True 3, gold True → inconsistent theory 1.
- With the directional forward chainer (`z18_pwfc.py`, ProofWriter's own semantics; the prereg's secondary that decides nothing)
  the same formulas score **600 / 600** in all six runs (`out/` R0.6 s2 542 and s3 594 only because of the runaway rows that
  Amendment 1 reran).
- These are exactly the two classes Gate 0 found on ProofWriter dev with gold formulas: "classically stronger" (gold Unknown,
  classical entailment decides; G0-PW 205) and classically inconsistent theories (G0-PW 70). They are not the same items: Gate 0
  ran on OWA depth-5 dev, T-PW is the Logic-LM ProofWriter test file. So on T-PW the readers write formulas from which
  ProofWriter's own semantics derives every gold label (600 / 600); the ten misses come from the classical labelling semantics.
- **Training overlap (counted at the coordinator's request, `z18_explore.py train_overlap`):** 2380 of the 4495 distinct T-PW
  sentences (52.9 %) occur verbatim as a reader training sentence, and for all 2380 every one of the six runs writes the training
  target byte for byte. The other 2115 are new sentences of the same template language; they too are byte-identical across the
  six runs. No sentence of ProntoQA (0 of 2307), ProverQA-hard (0 of 9449), FOLIO (0 of 572), ProverQA easy (0 of 2525) or
  medium (0 of 5349) occurs in the training sentences. (No T-PW theory equals a training theory: `data_report.json`,
  `proofwriter_theories_equal_to_a_T-PW_context` 0; the overlap is per sentence.) So the T-PW number measures, to about half,
  recall of training sentences and, for the rest, the templated language of the training distribution, not reading.

**5.3 Reading (Hypothese, not checked).** The clingo chain is fine where the formalization shares one vocabulary, as in ProofWriter's
templated language. Off-distribution, the sentence-by-sentence formulas apparently do not connect, so the conclusion is never
derived and the label falls to Uncertain. A plausible mechanism is predicate and constant names drifting between sentences that
were translated independently (plural against singular, different words for one concept). The prereg's §9 named naming
consistency as the main risk. §5.4 counts this; it supports a break inside the chain and does not support plural or spelling
variants as its main form.

**5.4 Symbol overlap and chain connectivity (counts only; `z18_explore.py overlap` and `chain`).** Both use the scorer's parser,
canonical names and plural merge, per item over all its lines; items with an unparsed line are left out (their count is given).

| bench | reader run | items parsed | mean share of statement predicates in context | items with all statement predicates in context | items whose statement connects to the facts (undirected implication graph) | orphan predicate share |
|---|---|---|---|---|---|---|
| ProntoQA | R1.7 s1 / s2 / s3 | 493 / 473 / 466 | 0.977 / 0.986 / 0.974 | 481 / 466 / 454 | 23 / 58 / 45 | 0.64 / 0.62 / 0.64 |
| ProntoQA | R0.6 s1 / s2 / s3 | 500 / 500 / 500 | 0.994 / 0.999 / 0.997 | 494 / 499 / 498 | 28 / 77 / 25 | 0.68 / 0.62 / 0.66 |
| ProverQA-hard | R1.7 s1 / s2 / s3 | 452 / 456 / 452 | 0.412 / 0.439 / 0.420 | 165 / 182 / 172 | 151 / 151 / 146 | 0.66 / 0.64 / 0.65 |
| ProverQA-hard | R0.6 s1 / s2 / s3 | 384 / 368 / 413 | 0.363 / 0.382 / 0.408 | 126 / 123 / 151 | 104 / 105 / 121 | 0.66 / 0.66 / 0.65 |
| FOLIO | R1.7 s1 / s2 / s3 | 193 / 186 / 190 | 0.607 / 0.645 / 0.603 | 95 / 98 / 94 | 36 / 32 / 33 | 0.56 / 0.58 / 0.56 |
| FOLIO | R0.6 s1 / s2 / s3 | 188 / 191 / 179 | 0.568 / 0.592 / 0.548 | 82 / 93 / 77 | 31 / 34 / 21 | 0.60 / 0.61 / 0.58 |
| T-PW (reference) | all six runs | 600 | 0.983 | 590 | 575 | 0.09 |

Definitions: "connects" = every statement predicate is reachable from the predicates of the context formulas that mention a
constant of the statement, along implication edges (antecedent predicates → consequent predicates, both ways for ↔), taken
undirected so contraposition is allowed; this is a name graph, not a proof. "Orphan" = a context predicate that occurs in exactly
one context formula and not in the statement; in a connected chain an intermediate predicate occurs at least twice.

- **ProntoQA: the statement's predicates are in the context (0.97–1.00), but the chain between the facts and the statement is
  broken.** Only 23–77 of about 500 items connect, and the connected items are exactly the decided ones (R1.7: 23 / 58 / 45
  connected, 23 / 58 / 45 correct; R0.6: 28 / 77 / 25 connected, 27 / 77 / 24 correct). About two thirds of all context predicates
  are orphans, against 9 % on T-PW.
- The structure of the formulas looks right: on ProntoQA 93.5–93.8 % of the R1.7 context formulas are quantified implications, and
  an item has 1.07–1.12 distinct constants on average (the one entity), so category words are not written as constants.
- **CORRECTED by §5.5 (the look at 20 items): the next statement is wrong.** It read: "Plural and spelling variants are not the main
  form of the break:" a looser stem (underscores removed, ies → y, trailing es/s
  and a leading is_/are_/a_/an_ dropped) pairs only 3 / 21 / 22 of 7109 / 6389 / 6813 ProntoQA orphans (R1.7) with another
  predicate of the item; R0.6 150 / 25 / 206 of 7930 / 6361 / 7460. The stem rule was too weak: it maps the reader's wrong
  singular `yumpuse` to `yumpuse` but the correct `yumpus` to `yumpu`, so the commonest variant never matched. §5.5 shows that
  plural and spelling variants are the main form.
- An edit distance ≤ 2 between stems pairs about half of the ProntoQA orphans (R1.7 s3: 3481 of 6813), but this count is confounded:
  ProntoQA's invented category words are built to differ by single letters (Erinnerungswissen, from the ProntoQA paper,
  arXiv 2210.01240; not rechecked here), and T-PW also gives 107 of 389 (27.5 %). It is reported and not interpreted.
- ProverQA-hard and FOLIO break earlier: the statement's predicates are often absent from the context (mean share 0.36–0.44 on
  ProverQA-hard, 0.55–0.65 on FOLIO; all of them present in 123–182 of 368–456 parsed ProverQA-hard items and 77–98 of 179–193
  parsed FOLIO items).
- **Reading (Hypothese at the time, now CORRECTED by §5.5):** it said the names differ "in a way that is neither a plural nor a
  near-spelling variant". The look in §5.5 shows the opposite: the commonest form is a wrong singular of an invented plural.

**5.5 A look at 20 broken ProntoQA chains (categories fixed before looking; approved by the coordinator).**

- **Sample, drawn by code:** `z18_explore.py sample`: 20 not-connected ProntoQA items of R1.7 seed 3 (the median seed), drawn
  with `random.Random(20261214).sample` from the sorted list of not-connected item ids (421 not connected, 45 connected, 34 with
  an unparsed line). Ids: ProntoQA_11, 45, 95, 118, 129, 134, 138, 145, 155, 157, 183, 222, 256, 259, 281, 391, 394, 427, 429,
  468.
- **What may be read:** the source sentences and the reader formulas of those 20 items only. ProntoQA is public; short examples may
  be quoted.
- **Categories (fixed in this commit, before any formula was seen).** For each item, every break between the facts and the
  statement is assigned to one category:
  - (a) a synonym or different word for one concept;
  - (b) a compound or phrase folded into the predicate name;
  - (c) a negation folded into the name (for example `not_shy` against `¬shy`);
  - (d) plural against singular, or a spelling variant;
  - (e) a wrong argument or constant;
  - (f) other, described.
  Counts per category, per item and per break, go here.
- **How the categories were assigned (after this text was committed, 01c300d3):** by code, `z18_explore.py breaks`, not by
  hand. For each line, the names the sentence asks for are taken by fixed rules (an invented category word `…pus`/`…puses` with
  the singular formed by dropping `es`; a property word after is/are [not]; a constant from "Name is …"). Every asked-for name
  missing from the formula is a deviation, paired in order with an unexpected name of the formula and assigned in the order
  (c) the unexpected name holds non/not in a negated sentence, (e) the asked-for name appears as a constant, (a) the unexpected
  name is an English word (`/usr/share/dict/american-english`, sha256 9e66281f…), (b) it holds an underscore and the asked-for
  name plus more than two letters, (d) edit distance ≤ 3 or the same first two letters, (f) anything else; an atom without
  argument is also (f). I read the 20 items' lines once to check that the rules fit what is there; the counts are the code's.
- **Not an independent test.** The categories were fixed before the look, but the classification rules were written after it
  and checked against the same 20 items; the counts therefore describe these 20 items and are not an independent test of the
  categories.
- **Boundary between (a) and (d).** The rule order puts (a) "English word" before (d) "spelling", so near-spellings that happen
  to be real words count as (a): rompus → rumpus, jompus → jumps, earthy → earthly (vumpus → vampire is borderline). (d) is a
  lower bound and (a) partly holds spelling slips. With (d) checked before (a) (`z18_explore.py breaks_d_first`): (d) 165 in 20
  items, (a) 21 in 15 items, (e) 2, (f) 4; the same 129 lines deviate.

| category | deviations | items with it (of 20) |
|---|---|---|
| (a) a different real word | 55 | 18 |
| (b) compound or phrase in the name | 0 | 0 |
| (c) negation folded into the name | 0 | 0 |
| (d) plural/singular or spelling variant | 131 | 20 |
| (e) wrong argument or constant | 2 | 2 |
| (f) other | 4 | 4 |

- 129 of the 368 lines (35 %) deviate. **By sentence form:** "Xuses are …" (a plural subject) 122 of 171 lines deviate (71 %);
  "Each/Every X is …" 6 of 157 (4 %); "Name is a X" 1 of 40.
- (d), the commonest: the reader forms a wrong singular of an invented plural or keeps the plural, e.g. "Dumpuses are opaque." →
  `∀x (dumpuse(x) → opaque(x))`, "Yumpuses are zumpuses." → `∀x (yumpuse(x) → zumpuse(x))`, "Yumpuses are large." →
  `∀x (yump(x) → large(x))`, "Rompuses are dumpuses." → `… dumpuses(x)`. The scorer's frozen plural merge joins only p with
  p+s/p+es, so `dumpuse` and `dumpus` stay two predicates.
- (a): the reader replaces an invented word by a real English word: "Vumpuses are …" → `vampire(x)`, "Rompuses …" →
  `rumpus`/`rumpuses`, "Jompuses …" → `jumps`, "Impuses are jompuses." → `… jump(x)`, "earthy" → `earthly`.
- (e): "Tumpuses are opaque." → `opaque(tumpus)` (the category written as a constant), 2 times. (f): `∀x (tumpus(x) → wumpux)`
  (an atom without argument) 2 times, `vampire(x) → yampire(x)`, and `¬non_metals(x)` for "metallic".
- **Reading:** the break is the plural of invented nouns. In the reader training data only 21 of 21,544 sentences have the form
  "Xs are …" (2299 start with Each/Every/All; `z18_explore.py train_overlap`, field `training_sentence_forms`); the readers have not learnt to lemmatise an
  unseen plural consistently, and they pull unknown words towards real ones. This is a naming problem in the narrow sense: the
  structure of the formulas is right (§5.4).
- **What it suggests (not a prereg):** a name step by code, before or after the reader, would remove most of (d): anchor every
  predicate to the sentence word it came from and lemmatise all of a problem's words by one rule, or rewrite "Xs are Y" to
  "Every X is Y" before reading. It does not touch (a) unless the anchor is the sentence word itself. The inventory proposal of
  RESEARCH §6 covers (a) and (d) both, and also the missing statement predicates on ProverQA-hard and FOLIO. Any test of this
  on ProntoQA needs freshly generated items (contamination rule above).
- **Contamination rule (the coordinator's condition):** these diagnostics steer the design of any next recipe. **All 500 ProntoQA
  test items now count as design-touched.** A follow-up prereg must test on freshly generated ProntoQA items (the generator of
  arXiv 2210.01240 with a new seed) or on another split, never on these 500.

## 6. Coordinator check

- The coordinator counted every output first: slot 1 (2026-12-13T16:38:52Z), slot 2, the rerun (2026-12-14T00:41:49Z: row counts,
  key sets, 0 non-oom rows changed, 20 files byte-identical, end classes eos 204 / runaway 3 / oom again 1).
- It reran the frozen `z18_score.py` (9854825c…) on scratch copies of `rerun/final` and `out/`: both score JSONs and both stdout
  files are byte-identical to the ones in this record (score_primary.json 4ee8a90e…, score_secondary.json 99923589…).
- It regenerated the tables with `z18_tables.py` from both score JSONs; all 158 table and decision lines occur verbatim in §4.
- It compared the raw T-PW outputs itself: 4495 of 4495 keys identical in all six runs.
- It checked commit 47caad6a (shas of RESULT_Z18.md, z18_tables.py, z18_explore.py; name scan clean) and asked for three fixes,
  made in this version: the reference to this section, the wording of §5.2, and the training-overlap count (§5.2, §1).
