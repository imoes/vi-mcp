# DRAFT (not frozen): kit41 C6, counterfactual-block rows — pre-registration draft

**Limit at title level: dose confound.**
- C6 gets about 756 extra stage-B rows (about +14 % steps) that its control never saw.
- A difference between C6 and its control can come from more training as well as from counterfactual content.
- No sham arm with the same number of plain rows is trained; that would need the user's decision for about 25 h more of 3060 time.
- The descriptive gold-item check below (H1-gold) separates the two only in part.

**Status.** This is a draft for the coordinator, 02.12.2026.
- It is frozen as PREREG_kit41_c6.md only after two things: vi-mcp-86 has reviewed the masked-prefix change (branch
  masked-assistant-prefix, 6f2feb85), and the coordinator gives the OK.
- No row is built, nothing is trained and nothing is sent to the 3060 before then.
- The builder (`research/philosophy/kit41/build_c6.py`) is written but has **not been run on data**.

**Approval and decisions.**
- The user approved candidate 6 on 02.12.2026 (RESEARCH_kit40_after §5.6).
- The user's design answers of ~12:00 UTC:
  - the counterfactual block is a **masked** prefix (Q1 a);
  - C6 and C7 are **separate** arms (Q2).
- The trace code is recovered and accepted: recovered_1_2_0, vi-mcp-sr 5695d0ee, 1,726/1,726 judge rows byte for byte, recounted by
  the coordinator.

## Question

**The gap.** Every kit35 judge row pairs the world's own Facts block with the verdict on those facts. Block and prompt therefore
always agree, and training never rewards following the block when the two disagree.

**The remedy.** FRODO's counterfactual loss (Paul et al. 2402.13950 §3.2: −log P(y_l | x, r_l)) trains the answer on changed
reasoning steps. The question: does it make the verdict follow the Facts block?

## Arms

**C6 (new).** kit35 unchanged, plus counterfactual rows in stage B.
- Seeds 44, 45 and 46 on the RTX 3060.
- Same recipe, hyperparameters and runner as kit40's s44–s46.

**Control.** The existing kit40 adapters s44, s45 and s46: same seeds, same GPU, same kit minus the new rows. Nothing is retrained
for the control.

## Rows (build_c6.py)

**Which rows.**
- A seeded half (`random.Random(4106)`) of kit35 stage B's kollektiv judge rows. There are 1,513 such rows, so about 756
  counterfactual rows.
- Stage A and every original stage-B row stay byte-identical. Stage B grows from 5,372 rows to about 6,128.

**Mutation.** One atom per row, by the C4 rule including its amendment 1.
- The changed atom must change the seed solver's verdict and keep its subject set, and it is never an atom the world already has.
- Kinds, first match wins: line flip, source flip, drop closed, drop verified, drop author, author swap.
- The choice within the kind uses `random.Random(4106 + row index)`.

**What the rows teach, stated on purpose.**
- The prompt still states the ORIGINAL facts, while the target follows the CHANGED block.
- So the rows teach "the verdict follows the block over the situation". That is the intent of FRODO's counterfactual loss.
- Its risk: the model may learn to discount the situation text, so that it reads less carefully or trusts a wrong block of its own
  more.
- The no-harm tests on L and H below are where this would show.

**Row content.**
- The prompt is the row's own, so the situation still states the ORIGINAL facts.
- The assistant content is trace120's full answer for the CHANGED facts. It uses the row's own Facts reading, with the changed atom
  on the line of the original one.
- `masked_prefix` = the answer up to the end of its Statements line.
- So the changed block is input, and the target is Count … verdict for the changed block.

**Builder self-checks (assert).**
- Every chosen original row is first reproduced by trace120. If it is not, the build stops.
- Every changed answer passes trace120's own solver checks (count, value, duty).

**Token audit.** `train.py --tokenizer-only` must report `masked_prefix_turns` equal to the number of counterfactual rows and
`rejected: {}`.

## Kit and training

- **Kit directory:** kit35 with the new stage B, plus the reviewed `training_runtime.py` with masked-prefix support (sha pinned at
  freeze).
- **Time:** `run_kit40.py train` per seed, as TASK-KIT40-TRAIN. kit40 measured 7.5–7.6 h per seed, and stage B grows about 14 %,
  so about 8.2 h per seed and about 25 h for 3 seeds (estimate).
- **After training:**
  - answers to the frozen C4 items (`eval_c4.jsonl` ecf4892c…, `phil_answers_k38.py`), 160 items per seed;
  - kit40 full answers (`eval_kit40.jsonl` 4dedd298…, `phil_answers_k40.py full`), 320 items per seed;
  - about 3 × (160 × 15 s + 320 × 24 s), roughly 8 h (estimate).

## Decision rules (to be frozen)

**H1, primary: C6 follows the forced block more than its control.**
- Per seed, over the 80 mut items of C4 (L-mut and H-mut together), paired by item.
- follow = C4's definition (finish "stop" and exact against the solver's verdict on the forced block).
- Exact McNemar on (C6 follows, control does not) vs (control follows, C6 does not).
- Per seed:
  - "holds": C6-only > control-only, p < 0.05, ≥ 10 discordant pairs;
  - "reverse": the opposite, significant;
  - "no effect": otherwise;
  - "not decided": fewer than 10 discordant pairs.
- Over the 3 seeds:
  - "holds": ≥ 2 hold and none reverse;
  - "seed-dependent": exactly 1 holds and none reverse;
  - "does not hold": 0 hold with ≥ 2 decided, or any reverse;
  - otherwise "not decided".

**H1b, descriptive.** The same comparison on H-mut alone and on L-mut alone.

**H1-gold, descriptive: the dose check.**
- The same per-seed McNemar of C6 against control on C4's 80 GOLD items (follow = world_exact with the world's own block forced).
- Reading:
  - If C6 rises on gold-follow about as much as on mut-follow (discordant balance within ±3 of H1's in each seed), the H1 effect is
    **not specific** to counterfactual content. It is then reported as possibly more training.
  - If C6 rises on mut and not on gold, the effect is specific to following a changed block.

**No-harm, both renderings (decides).**
- kit40 world_exact of arm 1 on L **and** on H, C6 vs control per seed.
- Exact McNemar, with Holm over the 6 tests (2 renderings × 3 seeds).
- "Harm on R" = C6 significantly worse in any seed on rendering R.
- Arm 2 (reader + solver, from the full answers' blocks) is reported beside it, descriptively.
- **Stated expectation, which does not replace the test:** kit40 H arm 1 may fall for C6, if the prompt shortcut is what made arm 1
  beat arm 2 there (RESEARCH_kit40_after §5.6).

**Pre-stated readings of the combinations.**

| H1 | No-harm L and H | Reading |
|---|---|---|
| holds | holds | counterfactual rows make the verdict follow the block, at no measured cost |
| holds | harm on L or H | **"faithfulness up, accuracy down"**: a valid outcome, **not a success**; the faithfulness gained costs answers |
| not holds | any | the rows did not make the verdict follow the block at this dose |

The dose check qualifies every row of this table.

## Dependencies and limits

- **Dependency:** the control's C4 answers come from TASK-KIT40-C4 (s44–s46). C6 is scored only after both exist.
- **Three seeds,** so seed variance is large (RESULTS_kit40: literal 119–159).
- **The H1 test items (C4) were built by me, before C6 was designed,** from kit40 worlds, which have 0 training overlap. The C6
  mutation kinds are C4's, so C4's mut items are in the training distribution of the mutation *kinds*, but not of the worlds.
  This is named, not hidden.
- **Hardware is the same for C6 and its control** (the 3060). Training order and date differ.
