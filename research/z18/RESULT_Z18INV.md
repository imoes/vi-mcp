# Z18 step B RESULT: a reader given the item's (oracle) vocabulary reads ProverQA-hard much better

Status: **counted; recounted by the coordinator 2026-12-17T15:11Z (own script sha c219b4cd…).**
- The coordinator recounted the HB verdict, the §5 table, the robustness label, B-shuf, FOLIO and C-c, with its own code; it reused
  only the frozen `z18_fol.decide`. All numbers agree.
- The mechanism checks m1–m5 and the expectation notes in §6 are my count only.

**Correction, 2026-12-17 after 18:45Z: what this result called `runaway` was lost output, not looping.** This was found in the Z18V
post-hoc analysis. The coordinator counted it independently (18:42–18:44Z), and I counted it with `z18v_oomorder.py`, commit 689eb3c8,
and `z18_oomtouch.py`, commit 79875b93. Both counts are exploratory, post hoc and counts only.
- How it happens: when a batch of size 1 hits CUDA `OutOfMemoryError`, `z18inv_infer.run` writes that row as `end: runaway` with
  `oom: true`, 0 new tokens and an empty raw. Whatever the model had already generated is thrown away.
- In this run, every row with `end: runaway` is such an OOM row. There are no genuine runaways.
- OOM rows per file (s1 / s2 / s3):

  | file | OOM rows | ProverQA-hard testable items touched | FOLIO testable items touched |
  |---|---|---|---|
  | inv_B | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
  | invshuf_B | 600 / 640 / 2,156 | 282 / 302 / 458 | 45 / 12 / 15 |
  | invshuf_K | 0 / 64 / 64 | 0 / 44 / 44 | 0 / 0 / 2 |

- The "no OOM" under **Run** applies only to the container (docker `OOMKilled` false). Inside, the infer code caught the OOMs listed
  above.
- **B-shuf:** the wording "the reader loops until the context ends" (§0) and "runaway generations" (§1) are wrong. These items are
  wrong because their reader output was lost (an infrastructure failure scored as wrong), not because of observed looping. B-shuf is
  descriptive, so no verdict depends on it. What B-shuf's collapse says about B's dependence on a matching inventory is confounded
  by these losses.
- **K, an arm of the HB verdict:** on seeds 2 and 3, 44 testable ProverQA-hard items each were lost to OOM and scored wrong. So
  K's 147 / 145 are lower bounds, and B vs K (125 : 12) is not yet robust to this.
  - B vs the baseline is not affected: B has 0 OOM rows, and the baseline's deciding s3 has no `runaway` failures.
  - **B vs K holds in the worst case**, with every K item lost to OOM counted as right and K's deciding seed re-picked by the median
    rule: 107 : 36, p = 1.1 × 10⁻⁹.
    - This was recounted by the coordinator at 2026-12-17T18:48Z (own script sha 22e67c50…).
    - It is exploratory and post hoc: a robustness check, not a new test. My script is `z18inv_kbound.py` (commit 6055c817), run at
      18:48:18Z; its output `z18inv_kbound.json` has sha 6bee0318….
    - In the worst case K is 151 / 191 / 189, and the deciding seed becomes s3. Of the lost items, B s2 had 20 right and 24 wrong on
      seed 2, and 21 right and 23 wrong on seed 3.
    - Every B seed (239–283) stays above 189, so "stable over seeds" also holds.
    - The gain over K is +0.226 as scored and at least +0.142 in the worst case.
    - HB stays **SUPPORTED**.

**Scope.** Prereg PREREG_Z18INV.md, revision 4, frozen in commit 30455d68. Amendment 1 is in commit 972f1469 (§12 of the prereg; it
was accepted by the coordinator before any output was read). **B uses an oracle vocabulary taken from the item's gold FOL.** It is an
upper-bound test of the vocabulary hypothesis of Z18 A, not a deployable reader (prereg §2).

**Run.**
- RTX 3070 (8 GB), 2026-12-17T04:09:47Z → 13:46:32Z (docker inspect, coordinator), exit 0, no OOM, peak GPU memory 7,839 MiB (slot
  log).
- Image claude-ft-bench:cuda-gcc. host.json: torch 2.7.1+cu128, transformers 5.23.0, trl 1.18.0, peft 0.21.3, datasets 5.2.0,
  accelerate 1.15.0. `differs_from_z18_image` is empty, so B and K ran with the same software as the Z18 baseline.
- Batch 8 × gradient accumulation 2 (the baseline used 16 × 1).
- No smoke test. The slot was HARD_END-bound at start + 48 h, with a non-binding cap: the user's rule is no time cap on model runs.
- Projection after B s1 (out/projection.json, 3e248c78…): the full plan (K seeds 2, 1, 3; C-c on; no stop). It was recounted
  independently by the coordinator and by me.
- Output hashes: `OUTPUTS_Z18INV.sha256`. Scoring command: §7.

## 0. Before the verdicts: what is excluded, failing or corrected

- **Testable:** ProverQA-hard 500 of 500, FOLIO v0.0 193 of 204 (counted before the freeze, prereg §4).
- **Failures count as wrong** (as in Z18). Per arm and seed they are in the tables below.
  - B-shuf is dominated by `runaway`: 282, 302 and 458 of 500 on ProverQA-hard. On FOLIO it is not: 45, 12 and 15 of 193.
    *Corrected:* these are reader lines lost to a caught CUDA OOM, not loops (see the correction under the status line).
- **Amendment 1.** The first scoring run crashed (15:04:39Z → 15:04:52Z, exit 1).
  - Cause: the gold solver call in the m1 path of the **baseline** on FOLIO raised `too_big`.
  - Fix: that one call is guarded, and the excluded items are counted by class in `excluded_gold_failure`. On FOLIO that is
    baseline m1 `{"too_big": 1}`. Every other m1 is `{}`.
  - The crash revealed nothing about B, B-shuf, K or C-c. No other code path changed.
- **Count correction** (no procedure change): the prereg's count of 581 reader calls was wrong (§6). The correct count is 579
  distinct texts: 378 story sentences + 202 conclusions − 1 shared.
- **C-c denominator:** the 161 conclusions decided on the corrected gold (RESULT_Z18C2), minus the 2 background-knowledge items among
  them (6 in all) = **159**. Beside it: all 202.

## 1. HB, ProverQA-hard (primary): **SUPPORTED, stable over seeds**

Correct out of 500 (accuracy). The deciding seed is the median seed by accuracy (`z18_score.median_seed`).

| arm | s1 | s2 | s3 | deciding |
|---|---|---|---|---|
| **B** (own inventory) | 283 (0.566) | **260 (0.520)** | 239 (0.478) | s2 |
| K (trained and tested with a shuffled inventory; s2 and s3 lost 44 items each to OOM, see the correction) | 151 (0.302) | **147 (0.294)** | 145 (0.290) | s2 |
| Z18 baseline R1.7 (no inventory) | 156 | 163 | **156 (0.312)** | s3 |
| B-shuf (B adapters, shuffled inventory at test) | 33 | 48 | 6 | — |

| comparison (deciding runs, exact one-sided McNemar) | B right only | other right only | p |
|---|---|---|---|
| B vs K (the clean comparison) | 125 | 12 | 3.5 × 10⁻²⁵ |
| B vs baseline | 115 | 11 | 2.6 × 10⁻²³ |

- Table row 4: B > K and B > baseline, both p < 0.05, so **SUPPORTED** (an intersection-union test, no correction).
- Every B seed (239–283) beats K's (147) and the baseline's (156) deciding runs, so the label is **stable over seeds**.
- The gain is +0.226 over K and +0.208 over the baseline, on the deciding runs.
- B's Wilson 95 % lower bound on s2 is 0.476. The baseline s3 point estimate is 0.312.

**B-shuf (descriptive):** on seed 2, B right only 223, B-shuf right only 11, p = 8.7 × 10⁻⁵³. B-shuf's gain over the baseline is −108
items, against B's +104, so there is **no red flag**.
- B-shuf falls far below the baseline. On ProverQA-hard that is mostly by `runaway` (302 of 452 wrong on seed 2); on FOLIO it is
  not (12 of 145). *Corrected:* every one of these `runaway` items is a reader line lost to a caught CUDA OOM, not an observed
  generation. The coordinator and I counted this independently (see the correction under the status line).
- That B uses the inventory's *content* rather than its presence rests on K: retrained on shuffled inventories, 147 against 260.
  B-shuf adds that B depends on a matching inventory.

## 2. Mechanism checks (descriptive, ProverQA-hard, deciding runs)

- **m2, lines equal to gold** after canonical names: B 7,077 / 9,026 = **0.784**; baseline 674 / 8,274 = 0.081.
  - This is partly by construction: without the vocabulary the baseline cannot hit gold names. It shows that B's lines mostly
    become gold lines.
- **m4, right items by gold label:**

  | | False right | True right | Uncertain right |
  |---|---|---|---|
  | B | 51 / 183 | 49 / 143 | 160 / 174 |
  | baseline | 3 / 183 | 1 / 143 | 152 / 174 |

  - The baseline's 156 were almost all "Uncertain", the label a chain gets when it does not connect.
  - B's gain lies in True/False items, where the chain must connect. That is the pattern the Z18 A hypothesis predicts (names
    shared across the lines of one item).
- **m1, Z18 A error classes** on decided-wrong items whose gold decides correctly (item share):

  | class | baseline (276 items) | B (190 items) |
  |---|---|---|
  | dropped argument or modifier | 0.884 | 0.047 |
  | wrong constant | 0.757 | 0.042 |
  | fact written as universal | 0.710 | 0.053 |
  | other name | 0.678 | 0.090 |
  | ⊕/∨ swap | 0.659 | **0.495** |
  | dropped conjunct | 0.453 | 0.021 |
  | decomposed | 0.409 | 0.000 |
  | polarity | 0.029 | 0.021 |

  - As expected before the data (prereg §8), the name and fact classes fall most.
  - The ⊕/∨ swap falls least and is now B's dominant remaining error.
- **m3, off-inventory lines:** B 467 / 9,532 = 0.049; B-shuf 5,017 / 8,881 = 0.565.
- **m5, gain items whose lines mostly differ from gold:** 1 of 114, so **no red flag**.

## 3. FOLIO v0.0 (secondary; never used to rescue the primary)

| arm | s1 | s2 | s3 | deciding (of 193 testable) |
|---|---|---|---|---|
| B | 138 | 136 | 137 | s3: 137 (0.710) |
| K | 69 | 61 | 68 | s3: 68 (0.352) |
| baseline | 76 | 73 | 73 | s3: 73 (0.378) |
| B-shuf | 47 | 48 | 43 | — |

- B vs K: 76 / 7, p = 4.7 × 10⁻¹⁶. B vs baseline: 71 / 7, p = 9.7 × 10⁻¹⁵.
- B-shuf on seed 3: gain over the baseline −30, against B's +64, so no red flag.
- m2: B 0.729, baseline 0.264. m3: B 0.021, B-shuf 0.540. m5: 7 of 69, no red flag.
- m1: B 37 items, baseline 95 items. Baseline `excluded_gold_failure` = {too_big: 1} (Amendment 1).
- **Verdict by the frozen code: NOT TESTABLE.** The code applies table row 1's floor of 400 testable items to FOLIO too, and FOLIO
  has only 204 items (193 testable). Prereg §5 says "the same table with FOLIO's numbers".
  - The code read that as the same floor. A floor scaled to 204 items would have made FOLIO testable.
  - I report the frozen reading and do not re-decide it. FOLIO is descriptive here: the point estimates and p values above go the
    same way as ProverQA-hard.

## 4. C-c: R1.7 on the corrected FOLIO release (descriptive, no claim about B)

| seed | decided set (159) | all 202 |
|---|---|---|
| s1 (deciding) | **70 (0.440)** | 81 (0.401) |
| s2 | 69 (0.434) | 80 (0.396) |
| s3 | 70 (0.440) | 81 (0.401) |

- **HC (descriptive):** 0.440 on the deciding seed against 76/204 = 0.373 on FOLIO v0.0. The difference is +0.068, **outside** the
  0.05 band.
  - On all 202 conclusions the difference is +0.028, inside the band.
  - The two denominators differ (159 decided vs v0.0's 204), so the frozen HC comparison mixes the gold correction with the
    selection of decidable items. As the prereg says, the version change and the gold correction cannot be separated here.

## 5. Reading

- With the item's vocabulary in the prompt, the same 1.7B reader recipe goes from 0.31 to 0.52 on ProverQA-hard (deciding runs) and
  from 0.38 to 0.71 on FOLIO v0.0 (193 testable).
- A control with the same prompt length and training amount, but the wrong vocabulary, stays at the baseline (K 0.29 / 0.35).
- **This supports the Z18 A hypothesis:** the chains broke mainly because the lines of one item did not share names.
- **Limits** (prereg §9):
  - The vocabulary is the oracle one from gold, so this is an upper bound. A reader that must write the vocabulary itself (stage 1)
    is the next, separate prereg.
  - One model size. Batch 8×2 instead of 16×1. ProverQA-hard stays out of domain for every arm.
  - m2 is partly by construction (above).
  - The remaining dominant error is the ⊕/∨ swap. The vocabulary does not carry connectives.

## 6. Expectations vs outcome (prereg §8, written before any data)

| expectation | outcome |
|---|---|
| HB SUPPORTED with a clear gain over baseline and K | yes: +104 / +113 items |
| fact and constant errors fall most; ⊕/∨ and dropped conjuncts less | ⊕/∨ yes (0.66 → 0.49); dropped conjuncts fell strongly (0.45 → 0.02), not "less" |
| K close to the baseline | yes (147 vs 156) |
| B-shuf clearly below B, probably below the baseline | yes, far below both (48 on seed 2) |
| C-c roughly as on v0.0 | on the decided set +0.068, outside the band; on all 202, +0.028 |

## 7. Reproduce

```
OMP_NUM_THREADS=4 systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 <z18b venv>/bin/python -I z18inv_score.py \
  <DATA>/z18 <DATA>/z18/z18inv/out <DATA>/z18/z18inv/build1 \
  <DATA>/z18/z18c2/src/core/dataset/datasets/folio/dataset_rawpairs.jsonl \
  <DATA>/z18/z18c2/out/run_c_b/out/items.jsonl <DATA>/z18/z18inv/result/z18inv_score.json
```

- Scorer `z18inv_score.py` 619704f3… (commit 972f1469), run 2026-12-17T15:08:18Z → 15:08:32Z, exit 0.
- `z18inv_score.json` sha256 6e703bf1800c496faa4bc36ce6cef634abc481dd48bbaa1797ad3974abaf7e71 (21,451 bytes; counts only).
