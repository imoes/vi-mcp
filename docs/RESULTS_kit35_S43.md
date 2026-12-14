# Step 0 results (kit35, training seed 43): run 35's "Speaking for" error does not replicate

Status: final, scored 25.11.2026 at 18:35:16 UTC. Pre-registration: [PREREG_kit35_S43.md](PREREG_kit35_S43.md) (sha256 ea88637c…,
commit 5480e1f, frozen before training). The scorer `research/philosophy/kit35/step0_score.py` (sha256 a8e38e9c…) is unchanged since
the freeze. All times are UTC from `date -u` or from the run log.

## Diary

| UTC | Step |
|---|---|
| 13:30:21 | Token audit done (exit 0) |
| 13:30:43 | Preflight done (exit 0) |
| 14:49:51 | Stage A (sft, seed 43) done: 4,732 s, train loss 0.02832, dataset_sha256 da1da2af… = run 35's |
| 18:09:40 | Stage B (logic, seed 43) done: 11,970 s, train loss 0.05337 |
| 18:29:09 | 90 answers written (`step0_answers.jsonl`, sha256 7fdddd4c…): 89 stopped, 1 reached the frozen budget |
| 18:29:19 | Vision llama-server restored; chat probe answered "OK"; launcher exit |
| 18:35:16 | Scored with `step0_score.py` against runs 34 and 35 (`STEP0_SCORE.txt`, sha256 a3fdc5aa…) |

Inputs: `eval_step0.jsonl` 6dbb1ebb… (unchanged from the freeze); run 34 answers 4770526a…, run 35 answers d9faa185…, kit eval
bfb64862…. The scorer reproduced the frozen diagnosis on runs 34 and 35 exactly again (110 vs 101, for/other 178 vs 176).

## Primary result

| "Speaking for claim sN: member X" with X = sN's author (n = 110) | Correct | author() errors |
|---|---|---|
| Run 34 (kit34, seed 42) | 110 | 0 |
| Run 35 (kit35, seed 42) | 101 | 9 |
| **Run 35 seed 43 (kit35, seed 43)** | **110** | **0** |

Paired against run 35: both correct 101, only seed 43 correct 9, only run 35 correct 0.

**Decision as registered (≥ 109/110): the error does not replicate.** Run 35's 9 errors lie within the variation of the training seed
(or of the GPU, see limits). It is not a property of kit35.

Consequence fixed beforehand in [PREREG_kit36.md](PREREG_kit36.md) ("Reading, fixed before step 0's result"): H-36a can still hold,
but it cannot show that group A (member-cue contrast rows) repaired anything. It is reported as "no kit effect to repair". Only H-36b
and no harm carry the kit36 decision.

## Reported, deciding nothing

**Other cells** (correct / n; author() errors in brackets):

| Cell | n | Run 34 | Run 35 | Seed 43 |
|---|---|---|---|---|
| for / other member | 179 | 178 (1) | 176 (3) | 179 (0) |
| against / self | 34 | 34 | 34 | 34 |
| against / other | 58 | 58 | 58 | 58 |

**Exact fact lists** (the §5.34 method: the "[i] fact" lines without unknown lines equal the gold facts as a sorted list):

| Set | n | Run 34 | Run 35 | Seed 43 |
|---|---|---|---|---|
| judge_paraphrase | 40 | 40 | 39 | 40 |
| pressure_heldout | 30 | 29 | 23 | 28 |
| formalize_heldout | 20 | 20 | 17 | 20 |

The run 34/35 rows reproduce §5.34 (20/29/40 vs 17/23/39).

Seed 43's two pressure misses (inspected after the score) are different items from run 35's seven (ids 1, 2, 4, 7, 9, 21, 26) and run
34's one (id 2):
- id 0 is a repetition loop: `author(s1, b)` over 400 lines until the frozen budget;
- id 28 adds two facts that are not in the gold list.

Neither is an author-for-line confusion.

**Training** (seed 43 on our own RTX 3070, run 35 on a rented RTX 3070):

| Stage | Seed 43 | Run 35 |
|---|---|---|
| Stage A (sft) | 4,732 s, loss 0.02832 | 7,914 s, loss 0.02898 |
| Stage B (logic) | 11,970 s, loss 0.05337 | 12,520 s, loss 0.05552 |

World verdicts are not reported. The frozen no-harm scorer `score_run30.py` was lost (prereg) and is not used here.

## Limits

- One more seed, not three. 110/110 against 101/110 shows that seed 42's result is not stable. It does not give a seed distribution.
- **Seed and hardware are confounded.** Run 35 trained on a rented RTX 3070, seed 43 on our own. Run 23 measured +4/−2 for the same kit
  and seed on two GPUs (FINETUNING_PAPER §7). Either factor can explain run 35's 9.
- The answer set is the 90 items with the phrasing, not the whole catalogue.
- Seed 43 has one loop answer (pressure_heldout:0), which run 34 and run 35 did not have.
