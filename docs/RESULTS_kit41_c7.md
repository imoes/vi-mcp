# kit41 C7 (multi-fact render rows, seeds 44–46): results

**Decision (frozen rule, three seeds):**
- H1 **holds**: s45 and s46 hold, s44 is not decided (7 discordant), none reverses.
- H2 **holds** in 3 of 3 seeds.
- No-harm on T **holds**: no seed is significantly worse after Holm.

**Pre-stated reading** (PREREG_kit41_c7, row H1 holds / no-harm holds, qualified by H2 holds): *multi-fact rows transfer to a
never-seen multi-fact family, at no measured cost on literal reading, **and** C7 keeps more facts.*

**What the reading does not say.** The gain is relative and the level is very low:
- C7 gets M right in arm 2 on 9, 20 and 20 of 320 items (2.8–6.3 %); the control gets 2, 2 and 7.
- C7 still omits about half of M's gold facts (48.5–51.6 %); the control omits 64.6–72.5 %.
- So C7 does not "read M". It reads M less badly than kit40.

Prereg: `PREREG_kit41_c7.md`, frozen (sha256 ab080580…, pins in `PREREG_kit41_c7.sha256`), with the kit note `PREREG_kit41_c7_KIT.md`
(21ddf6f9). Everything was frozen before any M answer existed.

**M overlap class.** The coordinator's checker agent recorded "shares a connective with K_i", not "same as K_i", before any C7 score
was read (PREREG_kit41_c7_OVERLAP). By the pre-stated rule, M is reported as **held out**.

## Runs

**Answers.** The RTX 3060 wrote them, in vi-ft-kits:
- **C7 answers:** `results/kit41-c7-reader-3060` (7a14dd3, SHA256SUMS 8b3615b3…). M, T and F2F4H for c7s44/45/46, nine passes, all
  exit 0.
- **Control M:** `results/kit41-c7-ctrl-M-3060` (1d646fb). These are the kit40 adapters s44–s46 on M, answered in the same TASK
  after the freeze.
- **Control T:** `results/kit41-c8-3060` (TASK-KIT41-C8).
- **Control F2/F4 H:** kit40 `answers_reader_sN`, the pins of PREREG_kit40_posthoc (bba72d0f / b73737c2 / 80d5292d).

**Adapters.** The logic adapters' sha256, from the pass log `times.txt`, are c7s44 efec8d32…, c7s45 30c2c201… and c7s46 c40b96cb….

**Scorer.** `research/philosophy/kit41/c7/score_c7.py` 4a87e20c…, equal to the freeze pin.
- It ran on 2026-12-07 at 06:43 UTC (date -u), on the CPU host, as a systemd scope with MemoryMax=6G, OMP=4 and `-B`.
- It ran twice. Both outputs are `c7_run1.json` = `c7_run2.json` = 3d2d653e…, exit 0, with empty stderr.
- Inputs: `SHA256SUMS` f77ff9e3…. Every file matches its pin. Items: M a68a04a9…, T baf289d2…, eval_kit40 4dedd298…. Seed package
  kollektiv120.py e5e6a546….
- **Recount.** The coordinator downloaded the inputs independently and ran the frozen scorer. The output was byte-identical
  (3d2d653e…). They also checked all nine McNemar p values by exact binomial and checked the Holm step by hand. Confirmed.

## Tables

**H1, primary, M arm 2 (320 items).**

| Seed | C7 right | Control right | C7-only : control-only | p (exact McNemar) | Verdict |
|---|---|---|---|---|---|
| s44 | 9 | 2 | 7 : 0 | 0.0156 | not decided (< 10 discordant) |
| s45 | 20 | 2 | 18 : 0 | 7.6e-6 | holds |
| s46 | 20 | 7 | 16 : 3 | 0.0044 | holds |

**H2, secondary, omissions on M.** 3,166 gold facts per arm.
- d is the control's omissions minus C7's, per item.
- p is from the exact two-sided sign-flip test.

| Seed | C7 omitted | Control omitted | Σ d | Nonzero items | p | Verdict |
|---|---|---|---|---|---|---|
| s44 | 1,619 (51.1 %) | 2,225 (70.3 %) | +606 | 253 | 1.4e-67 | holds |
| s45 | 1,536 (48.5 %) | 2,294 (72.5 %) | +758 | 270 | 6.1e-69 | holds |
| s46 | 1,634 (51.6 %) | 2,046 (64.6 %) | +412 | 237 | 4.4e-32 | holds |

Omissions by facts per sentence, C7 vs control:

| k | Gold facts | s44 | s45 | s46 |
|---|---|---|---|---|
| 1 | 2 | 0 vs 0 | 0 vs 0 | 0 vs 0 |
| 2 | 1,082 | 547 vs 708 | 481 vs 710 | 516 vs 689 |
| 3 | 2,082 | 1,072 vs 1,517 | 1,055 vs 1,584 | 1,118 vs 1,357 |

**No-harm, T arm 2 (160 items, decides).**

| Seed | C7 right | Control right | C7-only : control-only | Holm p | Harm |
|---|---|---|---|---|---|
| s44 | 80 | 62 | 20 : 2 | 3.6e-4 (C7 better) | no |
| s45 | 56 | 61 | 4 : 9 | 0.53 | no |
| s46 | 71 | 65 | 20 : 14 | 0.53 | no |

This is **no measured harm**, not proof of no harm. In s45, C7 is behind on T by 4 : 9. That is not significant, but it points the
other way.

**Descriptive.**
- **kit40 F2/F4 H (80 items).** C7 vs control: s44 74 vs 47 (28 : 1, p 1.1e-7), s45 79 vs 55 (24 : 0, p 1.2e-7), s46 80 vs 65
  (15 : 0, p 6.1e-5). The author had seen these families when writing the construction list, so this is not held out.
- **M strict facts_exact, C7 / control:** s44 4 / 2, s45 7 / 2, s46 10 / 3.
  - facts_exact_dedup is the same in every seed.
  - dup_atoms: s44 1 / 1, s45 0 / 29, s46 **573** / 3.
- **Named counts:**
  - missing answers: 0 everywhere;
  - solver errors: M control 1 / 1 / 4, M C7 0 / 0 / 5, T control 0 / 0 / 1, everything else 0.
- **M finishes** (tuned_finish: block_end / budget / stop):

  | | s44 | s45 | s46 |
  |---|---|---|---|
  | C7 | 320 / 0 / 0 | 315 / 4 / 1 | 290 / 24 / 6 |
  | Control | 320 / 0 / 0 | 313 / 6 / 1 | 299 / 21 / 0 |

  - In arm 2 a budget answer counts as wrong. H2 scores it from the block it has.
  - T C7: s44 and s45 160 / 0 / 0, s46 159 / 0 / 1. F2F4H C7: 80 / 0 / 0 in every seed.

## s46: a seed-specific degeneration sign, and a post-hoc check

On M, c7s46 shows signs of degeneration that the other seeds do not show:
- 573 duplicated atoms, against the control's 3. They sit in 12 items.
- 24 budget and 6 stop finishes.
- 5 solver errors.

This is a pathology of that seed on M. It does not appear on T or F2/F4 H, and the control s46 shows it only partly (21 budget
finishes, 3 duplicates).

**Post-hoc check, descriptive only.** It was asked for by the coordinator after the recount and is not in the prereg. Does H2 survive
without the looping items?
- Script: `research/philosophy/kit41/c7/posthoc_c7_loops.py` 9c94f341…. It reuses score_c7's `omissions`, `sign_flip` and `paired`
  unchanged.
- Run twice, byte-identical: 9a9103b5…, exit 0, empty stderr.
- "Looping" means that in either arm, the answer did not end at its block, or its reader block repeats an atom on a sentence's own
  line.

| Seed | Items left | Σ d (nonzero, p) without finish ≠ block_end | Σ d (nonzero, p) also without duplicates | H1 on what is left |
|---|---|---|---|---|
| s44 | 320 / 318 | +606 (253, 1.4e-67) | +600 (251, 5.7e-67) | 6 : 0, not decided |
| s45 | 308 / 306 | +723 (259, 8.6e-66) | +719 (257, 6.8e-67) | 17 : 0 |
| s46 | 271 / 267 | +349 (200, 1.3e-28) | +346 (198, 3.4e-28) | 16 : 3 |

- In s46, H2's direction and size survive without the looping items: Σ d goes from +412 to +346 on 267 items.
- H1's discordant pairs in s46 are unchanged (16 : 3). No C7-only win comes from a looping item.
- This decides nothing. It only shows that the pathology does not carry the result.

## Context, not a decision

- C6R measured at seed 44 that retraining the unchanged kit40 recipe alone moves C4's arm 2 by 1 : 11 (RESULTS_kit41_c6). C7's H1
  discordances on M (18 : 0, 16 : 3) are larger than that, but C6R measured a different set (C4), so this is no yardstick for M.
- C7's stage B differs from kit40 only in 756 re-rendered rows. C7 trains on 1.3 % *fewer* target tokens. So the gain is not a dose
  of more training (PREREG_kit41_c7, token audit).

## Limits

- **Three seeds.** One of them (s44) is not decided on H1.
- **The level is very low.** The decisions are relative to kit40.
- **Wording.** M uses the independent sampler's wording for every fact. H1 tests the construction and the wording together. T
  measures the wording alone, and on T C7 is not worse.
- **"Held out"** rests on the checker's class "shares a connective".
- **The author's exposure to M** was 3 lines of the generator and M's counts (PREREG_kit41_c7, Limits).
- **The s46 check is post hoc.** It was defined after the scores had been read.
