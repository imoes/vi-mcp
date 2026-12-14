# kit41 C6: counterfactual-block rows — pre-registration (frozen)

**Limit at title level: dose confound.**
- C6 gets about 756 extra stage-B rows (about +14 % steps) that its control never saw.
- A difference between C6 and its control can come from more training as well as from counterfactual content.
- No sham arm with the same number of plain rows is trained; that would need the user's decision for about 25 h more of 3060 time.
- The descriptive gold-item check below (H1-gold) separates the two only in part.

**Status.** Frozen on 03.12.2026, from `DRAFT_PREREG_kit41_c6.md` (vi-mcp-sr 6c783467, sha256 91628335…). Two conditions held at the
freeze:
- vi-mcp-86 reviewed the masked-prefix change (vi-mcp branch masked-assistant-prefix, commit 6f2feb85) on 03.12.2026: PASS, with two
  minor findings that do not block C6 (below).
- The coordinator gave the OK to freeze on 03.12.2026, option (a): freeze on the reviewed runtime bytes, fix the findings after C6.

At the freeze no C6 row was built, nothing was trained, and no C6 answer existed. The builder (`build_c6.py`) had **not been run on
data**.

**Approval and decisions.**
- The user approved candidate 6 on 02.12.2026 (RESEARCH_kit40_after §5.6).
- The user's design answers of ~12:00 UTC on 02.12.2026:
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
for the control. Control adapter shas (kit40 `train-sN/ADAPTER_sN.sha256`):

| Seed | sft | logic |
|---|---|---|
| 44 | a958cf43… | dfca4c27… |
| 45 | 36ae5ef2… | 081513a5… |
| 46 | 6214c18c… | d0d2a1c0… |

## Training runtime (the reviewed bytes)

- The kit's `training_runtime.py` is `git show 6f2feb85:vi_mcp/training_runtime.py` (vi-mcp), byte for byte:
  sha256 **fa06b92804eb051a2ea442da10a2e0ee2bc528188d36753b77ba00ec0890e4fd**.
- The control's kit copy is sha256 34e18797… (kit40 `run_kit40.py` KIT_FILES). That is the file at 6f2feb85's parent
  (`git show 6f2feb85^:vi_mcp/training_runtime.py`), so the only runtime difference between C6 and its control is 6f2feb85's
  change: `masked_prefix` support in `prepare()`. `train.py` (d5acfc3b…) is unchanged.
- **Review findings, kept out of C6.**
  - F1: a `masked_prefix` on an assistant turn with empty content and no tool calls is skipped before the mask check (ignored,
    not refused).
  - F2: a `masked_prefix` on non-string content ends under the wrong reason name ("chat_template_error").
  - Neither case can occur in C6's rows: every counterfactual assistant turn has non-empty string content, and its
    `masked_prefix` is that content up to the end of its Statements line. F1 would be visible in the token audit (fewer
    masked turns than counterfactual rows).
  - The fixes come in a separate commit **after** C6, each with a test, and vi-mcp-86 re-reviews that commit. Nothing of it goes
    into C6's kit.
- The branch stays unmerged and unpushed until the user decides.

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

**Build.**
- Command: `build_c6.py CLINGO_OBJECT_ROOT KIT35_DIR OUT_KIT_DIR`, with `/usr/bin/python3.12 -B` and `PYTHONDONTWRITEBYTECODE=1`.
  - CLINGO_OBJECT_ROOT holds `git archive v0.66.0 clingo_object` (the tree recovered_1_2_0 was accepted on).
  - KIT35_DIR is kit40's training kit35 (its SHA256SUMS lists the shas below).
- The builder runs **twice** into two separate directories. Both outputs must be byte-identical; otherwise nothing is trained.
- Then `training_runtime.py` in the output is replaced by the reviewed bytes above.
- The output shas, the builder's summary (row counts, mutation kinds, "no candidate" count) and the token audit go into a follow-up
  note, `PREREG_kit41_c6_KIT.md`. That note changes nothing in this file.

**Token audit: a hard stop.** In the built kit, with the kit's own `train.py` and the Qwen3-0.6B tokenizer, nothing loaded but the
tokenizer:
1. `train.py --stage logic --tokenizer-only --fp32` must report:
   - `rejected: {}`;
   - `rows` = `examples` = 5,372 + the number of counterfactual rows;
   - `masked_prefix_turns` = the number of counterfactual rows.
2. `train.py --stage sft --tokenizer-only --fp32` must give the control's stage-A audit unchanged (train.jsonl is byte-identical),
   with `masked_prefix_turns` 0.
3. The reviewed runtime on the **control's** stage-B file (kit35 `logic.train.jsonl`, 863f6970…) must reproduce the control's
   recorded logic audit (kit40 `preparation_sN_logic.json`): rows 5,372, examples 5,372, target_tokens 3,469,691, longest_sequence
   5,806, rejected {}, and `masked_prefix_turns` 0. This shows the runtime change is neutral on rows without a mask.

Any mismatch in any of the three means: no training, report to the coordinator. The coordinator recounts the audit before the
TASK is written.

## Kit and training

- **Kit directory:** kit35 with the new stage B, plus the reviewed `training_runtime.py`.
- **Runner:** kit40's `run_kit40.py` (4ec1054e…), unchanged, called through a small wrapper `run_kit41_c6.py` that only replaces
  `KIT_FILES` with C6's shas (`training_runtime.py` fa06b928…, `split/logic.train.jsonl` = the built file; the other three as in
  kit40). The wrapper is written after the build; its sha goes into the KIT note.
- **Time:** `run_kit41_c6.py train` per seed, as TASK-KIT40-TRAIN. The control measured 2 h 08 min for sft and 5 h 25 min for logic
  (kit40 `train-s44/times.txt`). Stage B grows about 14 %, so about 8.3 h per seed and about 25 h for 3 seeds (estimate).
- **Expected optimizer steps for logic:** 2 × (5,372 + counterfactual rows). The control's were 10,744 = 2 × 5,372.
- **Observation, not a decision:** stage sft is retrained with the same data, seed and recipe as the control. Its adapter sha is
  compared with the control's and reported as equal or not equal. GPU nondeterminism can make it differ.
- **After training:**
  - answers to the frozen C4 items (`eval_c4.jsonl` ecf4892c…, `phil_answers_k38.py` f329607b…), 160 items per seed;
  - kit40 full answers (`eval_kit40.jsonl` 4dedd298…, `phil_answers_k40.py full` 25c7b29e…), 320 items per seed;
  - about 3 × (160 × 15 s + 320 × 24 s), roughly 8 h (estimate).
- **The M family stays sealed.** C6 generates no answer to `eval_c8_M.jsonl` or to any other M item, and nobody reads one. The C6
  TASK states this rule.
- **Order on the 3060:** C6, then C7.

## Scorer

`score_c6.py` implements the decision rules below exactly. It uses `score_c4.judge` (17a19aa0…) for follow and `score_k40`
(4573f6cc…) for kit40 world_exact. It is committed, with its sha and a smoke run, **before** the C6 TASK goes to the 3060, so before
any C6 adapter exists. The smoke run scores the control against itself and must give 0 discordant pairs and "not decided" in every
test. Its sha goes into the KIT note.

## Decision rules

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

- **Dependency:** the control's C4 answers come from TASK-KIT40-C4 (s44–s46; RESULTS_kit40_c4, vi-ft-kits 4ca8b0e). The control's
  kit40 full answers come from vi-ft-kits dc9e5404. C6 is scored only after its own answers exist.
- **Three seeds,** so seed variance is large (RESULTS_kit40: literal 119–159).
- **The H1 test items (C4) were built by me, before C6 was designed,** from kit40 worlds, which have 0 training overlap. The C6
  mutation kinds are C4's, so C4's mut items are in the training distribution of the mutation *kinds*, but not of the worlds.
  This is named, not hidden.
- **Hardware is the same for C6 and its control** (the 3060). Training order and date differ.
- **The runtime differs from the control's** by 6f2feb85's change only. Audit check 3 tests that it is neutral on unmasked rows.

## Pinned inputs (PREREG_kit41_c6.sha256)

| File | sha256 |
|---|---|
| `research/philosophy/kit41/build_c6.py` | 6762eaa5… |
| `research/philosophy/recovered_1_2_0/trace120.py` | 48600bc6… |
| `research/philosophy/recovered_1_2_0/duty_trace.py` | 93c1eaf1… |
| `research/philosophy/recovered_1_2_0/value_trace.py` | e0693567… |
| `research/philosophy/kit40/run_kit40.py` | 4ec1054e… |
| `research/philosophy/kit40/c4/eval_c4.jsonl` | ecf4892c… |
| `research/philosophy/kit40/c4/score_c4.py` | 17a19aa0… |
| `research/philosophy/kit40/score_k40.py` | 4573f6cc… |
| `research/philosophy/kit40/phil_answers_k40.py` | 25c7b29e… |
| `research/philosophy/kit38/phil_answers_k38.py` | f329607b… |
| kit35 `train.py` | d5acfc3b… |
| kit35 `run.json` | 6e5c2ae9… |
| kit35 `split/train.jsonl` | da1da2af… |
| kit35 `split/logic.train.jsonl` | 863f6970… |
| reviewed `training_runtime.py` (vi-mcp 6f2feb85) | fa06b928… |
| `eval_kit40.jsonl` | 4dedd298… |
