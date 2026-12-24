# Result Z13 small dev run, partial: P+, E and R0 on dev (X pending)

**Partial — X pending; §5 runs only after X1/X2.**

**Outcome so far:** no configuration of P+, E or R0 is eligible under PREREG §5. Eligible means a one-sided 95 % Clopper–Pearson
bound of at most 1 % on wrong goals among the answered dev questions. The coordinator recomputed every number independently.

- **Plan:**
  - PREREG_Z13_SMALL 4ba9c913, §2, §4 and §5;
  - D5.7, the data swap to `clean_v8`;
  - D6, the harness choices H1–H11, H10b and H3b, committed before any dev row was scored.
- **Code:**
  - 8e53381c, the harness;
  - 8b1adb9e, the D6 additions and the runtime versions;
  - cbe82b00, H3b, the teacher gold in short-name form.
  The frozen-piece check gave 7 × ok before every step.
- **Runtime:** a venv with Python 3.12.3, torch 2.6.0+cpu and transformers 4.48.3. Each step ran as one process on the workstation:
  `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0`, nice 10, OMP 4, torch threads 4, HF offline. It ran in the
  coordinator's CPU slot.
- **Dev set:** 1,739 questions.
  - 1,546 teacher questions, the dev split of clean_v8;
  - 193 Z13-2 dev items, `items/dev_items.jsonl` 5886aa2d…, against their own Kb.
  - 1,311 are answerable.
  - Candidates per question: min 1, p50 5, p95 9, max 17.

Times are `date -u`, 2026-12-22.

## Steps

| step | time (Z) | wall | max RSS | result | output sha256 |
|---|---|---|---|---|---|
| questions, dev1 | 17:44:23 | 32.9 s | 67 MB | Gate 2 stopped: 490 gold not in candidates (489 FQDN versus the short-name convention, 1 fused name). H3b followed. dev1 is kept as evidence. | `dev1/questions.jsonl` 0f35b03c… |
| questions, dev2 | 17:46:46 | 34.7 s | 67 MB | Gate 2 passes: gold not in candidates 1. Zero-atom questions: teacher 20, Z13-2 0. Gold short form in a merged group: 191. | `questions.jsonl` dd1f5e48… |
| P+ | 17:47:25 | 33.2 s | 132 MB | parsed 174, no template match 1,565 | `p_plus.json` 1ea7e6e8… |
| score E | 17:48:05–17:49:59 | 113 s | 1.2 GB | health ok 1,739 / 1,739 | `scores_E.jsonl` 48b0217d… |
| score R0 | 17:50:10–18:31:36 | 2,486 s | 2.95 GB | health ok 1,739 / 1,739 | `scores_R0.jsonl` 14e8f8d8… |
| grid E R0 | 18:31:41 | 0.9 s | — | 91 configurations: E 45, R0 45, P+ 1. scorer_error 0 in each. | `configs.jsonl` fac12582… |

## Dev numbers (n = 1,739, answerable 1,311)

| arm | configurations | eligible | lowest CP bound | maximum coverage |
|---|---|---|---|---|
| P+ | 1 | 0 | 0.01707 (174 answered, 174 correct, 0 wrong; coverage 174/1311 = 0.1327) | the same configuration |
| E | 45 | 0 | 0.11123 at τ 0.71302, μ 0 (472 answered, 431 correct, 41 wrong; coverage 431/1311 = 0.3288) | 943/1311 = 0.7193 at τ 0.70241, μ 0 (1,452 answered, 509 wrong, CP 0.37170) |
| R0 | 45 | 0 | 0.07238 at τ 0.98868, μ 0 (348 answered, 331 correct, 17 wrong; coverage 331/1311 = 0.2525) | 1094/1311 = 0.8345 at τ 0.04870, μ 0 (1,546 answered, 452 wrong, CP 0.31200) |

P+ is not eligible because of its size alone. With 0 wrong, the 1 % bound needs at least 299 answered questions, and P+ answered 174.

Reasons a question got goal(none), at the configurations above:
- E: below τ 1,133 or 153; best is has_unit 114; best is none 20.
- R0: below τ 1,352 or 154; best is has_unit 19; best is none 20.

## The coordinator's recount

Record: `dev2/coordinator_recount.txt`, sha256 d14462a0…, mode 0444. It ran 18:32:43–18:34:14Z on worktree cbe82b00, with the frozen
check at 7 × ok.
- The input hashes match.
- The coordinator used its own §2 decision code, measures and scipy CP: n 1,739, answerable 1,311, gold not in candidates 1. It
  recomputed all 90 grid configurations with 0 mismatches. Eligible: E 0, R0 0.
- P+ was recomputed through the frozen offer/parse_template after the synonym rules, and the result is identical.
- The scores were re-scored with the coordinator's own model code on a sample seeded 20261222:
  - E, 40 questions: max |diff| 2.6e-8;
  - R0, 20 questions: max |diff| 1.0e-6.

## Observations (facts about the frozen rules, deciding nothing)

1. **The τ grid stops at the 0.9 decile** of dev s1. The most selective configuration therefore answers about the top tenth of the
   s1 distribution. Stricter thresholds are not in the frozen grid, and none were added.
2. **E's scores sit in a narrow band.** E's τ values span 0.70241–0.71788, because the e5 cosines cluster and σ(cos) compresses them
   further. This follows the literal reading of H6.
3. **The consequence under §5 and §8.** If X1 and X2 are not eligible either, §5 ends with `failed_no_eligible`, since
   configurations answered at least 500 questions. That would count as failure 1 of 2 under §8. This states the frozen rule; it
   predicts nothing about X.

## Named limits

- Teacher gold host names are in short-name form (D6 H3b). 191 dev questions have a gold whose short form stands for more than one
  gazetteer name. Production has the same convention.
- The P+ synonym list is derived from train rows only. Both D2c readers had seen 32 dev contrasts before it was fixed (D6 H9).

## Next

The X trainer (BCE, 3 epochs, learning rate 2e-5, batch 32, maximum length 128, fp32, seeds 1–3, pairs from train rows through the
H3b gold function) goes to the coordinator for review as its own commit. It trains on the 3070 class only in a GPU slot from the
coordinator, after the current holder ends. Then X1 and X2 are scored on the same dev questions, and §5 runs over all arms.
