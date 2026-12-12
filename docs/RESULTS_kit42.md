# kit42 (reader-only kit): results

**Decision by the frozen rule: H1 is seed-dependent, and there is no harm on T. The prereg has no reading for this outcome;
"absence of evidence is not read as a negative result".**
- **At seed 44 a retrain alone crosses the per-seed threshold; R's seed-44 label is not separable from retraining** (the pre-stated
  sentence for yardstick Y1).
- **"No harm" holds for T only.** On kit40 H, R has fewer items with exactly the right facts than C in all three seeds, at seed 46 by
  1 : 34.
- **The main finding for the next step is the spread between runs.** The same kit trained twice with the same seed gave 55 and 105
  right verdicts of 160 on the blind set N.

Prereg: `PREREG_kit42_reader.md` (0b860dd8…). Scorer: `research/philosophy/kit42/score_kit42.py` (e3b35972…), unchanged. R is the
reader-only kit (k42s44–46), C the kit40 adapters (s44–46), R′ and C′ their second trainings at seed 44.

## Runs

- **Answers:** RTX 3060, vi-ft-kits 35a1540. `kit42-reader-3060` (SHA256SUMS 11087b36…) and `kit42-pre-3060` (a3ea61cf…) check OK. C's
  answers on T are C8's, on kit40 H kit40's; their shas equal the stored copies.
- **Scoring:** 2026-12-08, 04:27:12–04:28:19Z (date -u), on the CPU host, every call twice, identical, exit 0, empty stderr. Main call
  f581c94d…, Y1 559ca0c1…, Y1R b7b5191d….
- **Recount:** the coordinator's own program (own fact parser; answers and duties compared as structures; only
  `philosophy_train.verdict` shared) agrees with every count sent. H2 was not recounted.
- **Finishes:** 2,555 of the 2,560 new answers end at the block end. Four stop before it, and one reaches the token budget (k42s45,
  kit40:H:107, counted as wrong). All five are on kit40 H.

## H1 and no-harm (these decide)

Pairs are "R only : C only". H1 is arm 2 (the model reads, `evaluate` under kollektiv 1.2.0 gives the verdict) on T + kit40 H, 320 items.

| Seed | R right | C right | Pairs | p | Label |
|---|---|---|---|---|---|
| 44 | 206 | 182 | 35 : 11 | 0.00054 | holds |
| 45 | 200 | 194 | 16 : 10 | 0.33 | no effect |
| 46 | 204 | 209 | 12 : 17 | 0.46 | no effect |

| Seed | facts_exact on T, R / C | Pairs | p | Holm | Harm |
|---|---|---|---|---|---|
| 44 | 22 / 31 | 3 : 12 | 0.035 | 0.105 | no (a near miss) |
| 45 | 32 / 28 | 4 : 0 | 0.125 | 0.25 | no |
| 46 | 32 / 29 | 4 : 1 | 0.375 | 0.375 | no |

**Yardsticks at seed 44, H1's measure:** Y1 (C′ against C) 199/182, 31 : 14, p = 0.016, crosses. Y1R (R′ against R) 197/206, 14 : 23,
p = 0.19, does not.

## Beside the labels: T and kit40 H do not tell one story

Uncorrected p; none of this decides.

| Seed | arm 2, T | arm 2, kit40 H | facts_exact, kit40 H |
|---|---|---|---|
| 44 | 69/62, 14 : 7, p = 0.19 | 137/120, **21 : 4**, p = 0.0009 | 97/106, 11 : 20, p = 0.15 |
| 45 | 67/61, 8 : 2, p = 0.11 | 133/133, 8 : 8, p = 1 | 97/104, 8 : 15, p = 0.21 |
| 46 | 70/65, 8 : 3, p = 0.23 | 134/144, **4 : 14**, p = 0.031 | 94/127, **1 : 34**, p = 2e-9 |

- Seed 44's win comes mostly from kit40 H, where seed 46 loses.
- The loss on kit40 H is partly copies: R more often writes the same fact twice. With copies removed by code, R / C are 128/110, 128/122 and
  126/138. The copies change no verdict.

## Descriptive

**The blind set N (160 items; counts only, no sentence read).**

| | seed 44 | seed 45 | seed 46 | second training, seed 44 |
|---|---|---|---|---|
| arm 2, R / C | 55 / 97 | 110 / 78 | 86 / 86 | 105 (R′) / 104 (C′) |
| R only : C only | 2 : 44 | 37 : 5 | 13 : 13 | |
| facts_exact, R / C | 40 / 82 | 92 / 63 | 70 / 66 | 85 (R′) / 81 (C′) |

**H2 (kollektiv 1.3.0)** gives the same counts as 1.2.0 in every cell. This is not a scoring error: the two gold verdicts differ on 6
items of T and 17 of kit40 H, but on T and kit40 H every R and R′ answer is right under both or wrong under both.

**Omissions** (`posthoc/omissions_k42.py`): empty lines of T's 1,643 sentences: R 149, 124, 122 (R′ 66), C 149, 111, 194 (C′ 122).
Empty lines of kit40 H's 1,170: R 0, 0, 0 (R′ 15), C 0, 3, 6 (C′ 6).

**M** has no R answers, so it is not reported.

## The spread between runs (post hoc)

**Did anything differ between R and R′ besides the GPU's rounding? No difference was found.**
- The two kit folders are identical, and so are the preparation reports (data sha, tokenizer, library versions, seed) and `run.json`.
- In both stages the token counter and the learning rate agree on every logged line (472 and 830). Same rows, same order.
- In stage A, the first 20 steps log identical numbers. At step 30 the gradient norm is 3.113 in one run and 3.112 in the other, and
  from there they drift apart. Stage B starts from the two different stage-A adapters.
- The training code does not ask for deterministic GPU kernels. That the kernels are the cause is an inference: nothing else is left.

**How far apart are runs of the same recipe?** (`posthoc/spread_k42.py`, 51f9b4d7…, twice identical.)

| Measure | kit35 recipe, RTX 3060: s44, C′, s45, s46 | R: s44, R′, s45, s46 |
|---|---|---|
| facts_exact, T | 31, 30, 28, 29 | 22, 35, 32, 32 |
| facts_exact, kit40 L | 160, 159, **87**, 159 | 103, 160, 153, 125 |
| facts_exact, N | 82, 81, 63, 66 | **40**, 85, 92, 70 |
| misread positive sentences, T | 25, 10, 15, 29 | 47, 30, 10, 7 |

- **An item test sees these differences as significant.** On N, facts_exact differs with p < 0.05 in 4 of 6 pairs of the kit35 recipe
  and in 5 of 6 pairs of R. Within a pair only the run differs.
- **So McNemar over items compares two adapters, not two recipes.** This holds for H1 here and for the earlier per-seed tests.
- **The errors come in blocks.** On T, R and R′ read one negative wording right in 1 and 30 of 62 sentences, another in 1 and 16 of 16.
- Averaged over four runs each, R and the kit35 recipe are close: facts_exact on N 71.8 and 73.0.

## Deviations

**1. The reader passes started although the smoke test of k42s44 printed `SMOKE FAIL`.** The coordinator released them in vi-ft-kits
bf970c5 (TASK-KIT42, Step 3), before any reader pass.
- **The rule that was set aside** is in the TASK ("The smoke test must print SMOKE PASS"), not in the prereg.
- **Cause.** The check in `run_kit40.py` needs the newline after the Statements line in the stored full answer. `phil_answers_k40.py`
  stores answers with `.strip()`. An answer that ends right after that line, as kit42 trains it, cannot pass. The check was written
  for kit40, whose answers continue after that line.
- **Checked again by the author** on the pushed smoke files (2737550) and the kit:
  - both items: full mode `stop`, reader mode `block_end`, stored texts equal, block_tokens equal (167/167 and 160/160); full mode
    has one token more, the end of sequence;
  - with the stripped newline put back, the check's own function returns the reader answer for both items;
  - 1,990 of 1,990 training rows with a Statements line end exactly after it, newline included, in kit42 and in kit42_r2.
- **Effect on the scores: none.** Every score reads only the text before "Statements:". `tuned_finish` matters only when it is
  `budget` (arm 2 counts that answer as wrong; the 1.2.0/1.3.0 agreement count skips it). `block_end` and `stop` are scored alike.

**2. CRLF line ends** in the training reports (`preparation_*.json`, `run_after.json`), against the TASK's LF rule. They were kept as
written. No answer file is affected.

## Limits

- **Three seeds, one retrain per arm.** The spread is measured on four runs per recipe.
- **The primary sets T and kit40 H are known sets.** N is blind, but it has the same kind of worlds as the training.
- **R trains far less than C.** Content and amount are not separated.
