# Z18 stage 1 RESULT (Z18V): a vocabulary the model writes itself does not close B's gap — FALSIFIED

Status: **counted; the verdict was recounted by the coordinator 2026-12-19T19:09Z with its own code** (own V-line regex, own W/W-other
scoring, baseline, median seed, exact one-sided McNemar and verdict table; only the frozen solver `z18_fol` with clingo 5.8.3 was
reused). The arm counts, deciding seeds, g, the McNemar tests and the sanity check in §1, the gate counts in §2 and the FOLIO
numbers in §3 agree with that recount.
- **My count only, not recounted:** the failure-class table in §1, inventory quality (§4), the mechanism checks m3/m4 (§4), the run-1 agreement (§5), the cost
  counts (§6) and the post-hoc cascade count (§5). They are descriptive.

**Scope.** Prereg `PREREG_Z18V.md`: rev 2 (§§1–10), frozen in 5bfac438, plus Amendment 1 (§11), frozen in 9cf216cb. The prereg's
sha256 is cf4b4cc1…, pinned in `PREREG_Z18V_A1.sha256`. HV asks whether V, a Qwen3-1.7B LoRA that writes an item's vocabulary
(predicate names with arity, and constants) from the item's sentences, lets the B reader keep at least half of B's gain over the
baseline on ProverQA-hard (prereg §1, §4).

There were two runs:
- **Run 1: NOT TESTABLE.** Output was lost to out-of-memory errors (§7).
- **Run 2, Amendment 1:** TESTABLE, and HV is **FALSIFIED** (§1).

## 0. Before the verdict: the deadline, a prereg defect, and the coordinator's ruling

- **The run stopped at its deadline.** The Amendment-1 slot ran from 2026-12-17T18:58:05Z until HARD_END at 2026-12-19T19:00:00Z
  (slot log). There it stopped during `inv_Wother_s3`, its last step, at 8,928 of 10,468 rows by the last progress line
  (18:57:14Z). Every other step had finished, with exit 0 and a `.done` marker.
- **The prereg contradicts itself on exactly this case.** It is my defect as the author: I named it at 19:00:36Z, without
  recommending a reading.
  - §11.4, the gate: "The gate gives NOT TESTABLE in any of these cases: the preflight is missing; a V or W output file of any seed
    is missing; [more than 5 infra items] … W-other is a sanity control and FOLIO is descriptive; both are reported per class and
    never gated."
  - §11.7, the cost section: "If the slot reaches it before all outputs exist, a missing output makes the result NOT TESTABLE
    (§4 row 1)."
  - The only missing file was a W-other file. Under §11.4 it does not gate; read literally, §11.7 says it does.
- **The coordinator ruled that §11.4 governs.** The ruling was blind, made before the unseal: `RULING_Z18V_A1_HARDEND.md`, commit
  1d1ace6b.
  - **Reasons:** §11.4 is the specific, operative gate. Only this reading keeps §4, §11.4 and §11.7 consistent, because §4's
    verdict reads only W and the baseline. HARD_END was meant only to bound a hung run.
  - **Consequence:** `inv_Wother_s3` counts as missing. Its partial file is used for no test. The W vs W-other sanity check is
    reported for s1 and s2 and named missing for s3.
- **Correction.** Between 18:57Z and 19:01Z the coordinator called the outcome "NOT TESTABLE": in its status object, to the user
  and to me. That applied §11.7 literally, and the coordinator withdrew it in the ruling. The relayed "NOT TESTABLE" was wrong;
  the result is TESTABLE.
- **Timeline** (`date -u`):

  | time (2026-12-19) | event |
  |---|---|
  | 19:00:00Z | stop at HARD_END |
  | 19:00:36Z | I report the clause conflict to the coordinator |
  | about 19:02Z | coordinator ruling (1d1ace6b) |
  | 19:05:27Z | post-hoc script `z18v_cascades.py` committed before the unseal (327a7f5a) |
  | 19:06Z | unseal; the coordinator and I each verify the 10 sealed hashes |
  | 19:07:02–19:07:21Z | gate, frozen scorer, cascades (my run) |
  | 19:09Z | coordinator recount |

- **How the ruling was applied, with no code changed.** The gate and the frozen scorer read a view directory (symlinks) that
  holds every output except `inv_Wother_s3.jsonl`. The frozen code treats a missing file as `None` and does not crash:
  - `touched()` uses `rows or []`;
  - `keyed_rows(None)` returns `None`;
  - `score_written` returns `None`.

  So W-other s3 is `None`, and HV reads only W and the baseline (`z18v_score.py` `hv_verdict`).
- **Disjointness of V's training data and the test items** (the coordinator's count at the freeze; normalised exact match plus
  token-Jaccard ≥ 0.8):
  - ProverQA-hard: 0 exact and 0 near duplicates in 9,560 sentences.
  - FOLIO: 0 exact in 1,292 sentences, but **3 near-duplicate FOLIO sentences (Jaccard ≥ 0.8), in 3 items**, by the coordinator's
    count. FOLIO is descriptive, so this was named, not amended.
- **Failures count as wrong:**
  - a V line that does not parse: `writer_unparsed`;
  - a partner line that does not parse: `partner_unparsed`;
  - a reader that runs out of memory at batch 1: `runaway`.

## 1. HV, ProverQA-hard (primary, n = 500 testable): **FALSIFIED**

| arm | s1 | s2 | s3 | deciding seed | deciding correct |
|---|---|---|---|---|---|
| **W** (V's vocabulary, B reader) | 145 | **135** | 103 | s2 | **135** |
| W-other (partner's vocabulary) | 84 | 96 | missing (HARD_END) | — | — |
| B (gold vocabulary, reused) | 283 | 260 | 239 | s2 | 260 |
| baseline R1.7 (reused) | 156 | 163 | 156 | s3 | 156 |

- The constants check matches the frozen values [156, 260].
- **g = (135 − 156) / (260 − 156) = −0.202.** HV needed W ≥ 208 (g ≥ 0.5).
- **W vs baseline:** 135 vs 156. W alone was right on 65 items and the baseline alone on 86; one-sided p = 0.963.
  §4 row 2 (g < 0.5, and W ≤ baseline) gives **FALSIFIED**. The robustness label applies only to SUPPORTED, so there is none.
- **W is below the baseline on every seed**, not only on the deciding one: 145, 135 and 103, against 156.
- **W vs B** (s2): 135 vs 260. W alone was right on 35 items, B alone on 160.
- **Sanity control on W's deciding seed (s2): it passes.** W beat W-other 135 to 96: W alone right on 100, W-other alone on 61,
  p = 0.0013. So V's inventories are item-specific. The missing W-other s3 does not affect this check, because W's deciding seed
  is s2.
- **Failure classes, ProverQA-hard** (my count, not recounted):

  | arm, seed | inconsistent | unparsed | writer/partner_unparsed | runaway | too_big |
  |---|---|---|---|---|---|
  | W s1 | 183 | 31 | 14 | 0 | 0 |
  | W s2 | 171 | 21 | 13 | 2 | 0 |
  | W s3 | 178 | 29 | 17 | 1 | 0 |
  | W-other s1 | 156 | 80 | 14 | 4 | 0 |
  | W-other s2 | 159 | 49 | 13 | 5 | 15 |
  | B s2 | 36 | 13 | — | 0 | 0 |
  | baseline s3 | 8 | 48 | — | 0 | 1 |

## 2. Gate (Amendment 1 §11.4): **TESTABLE**

- **Preflight L\*** = 37,928 tokens, the same in all 3 repeats. The `long` threshold is 0.9·L\* = 34,135.2 tokens of total length.
- **Rows that ran out of memory at batch 1, per seed (s1 / s2 / s3), all files:**
  - vocab_V: 6 / 10 / 8;
  - inv_W: 0 / 2 / 1;
  - inv_Wother: 4 / 6 / (missing).
  - `infra` rows: 0 everywhere. Every row that ran out of memory reached 37,040–37,858 tokens and is `long`, a genuine runaway
    counted wrong.
- **ProverQA-hard testable items touched by `long` rows:**
  - vocab_V: 4 / 8 / 6;
  - inv_W: 0 / 2 / 1;
  - inv_Wother: 4 / 5 / missing.
- **The gate's infra union** (vocab_V ∪ inv_W, ProverQA-hard items): 0 / 0 / 0, against the limit of 5.
- No runaway happened without running out of memory.

## 3. FOLIO v0.0 (secondary, descriptive: no verdict, no floor; n = 193 testable)

| arm | s1 | s2 | s3 | deciding seed |
|---|---|---|---|---|
| W | 118 | 103 | **109** | s3 |
| W-other | 51 | 46 | missing (HARD_END) | — |
| B | 138 | 136 | 137 | s3 |
| baseline | 76 | 73 | **73** | s3 |

- **W vs baseline** (s3): 109 vs 73. W alone was right on 54 items, the baseline alone on 18; p = 1.3 × 10⁻⁵, descriptive.
- **W vs B** (s3): 109 vs 137. W alone right on 8 items, B alone on 36.
- **The FOLIO sanity check is missing.** W's deciding seed on FOLIO is s3, and W-other s3 was cut at HARD_END, so W vs W-other
  for FOLIO's deciding seed is missing.
- V lines that do not parse: 3 / 2 / 2.
- **Read with care.** FOLIO has 3 near-duplicate sentences between V's training data and the test items (§0), and FOLIO v0.0
  carries known label errors (RESULT_Z18C). Prereg decision 2 rules out using FOLIO to rescue the primary.

## 4. Inventory quality and mechanism checks (descriptive; my count, not recounted)

**V's inventories against the oracle (ProverQA-hard, micro-averaged; prereg §5):**

| seed | items unparsed | predicates P / R / F1 | constants F1 | pooled F1 | arity-signature F1 |
|---|---|---|---|---|---|
| s1 | 14 | 0.304 / 0.262 / 0.281 | 0.879 | 0.363 | 0.844 |
| s2 | 13 | 0.334 / 0.274 / 0.301 | 0.864 | 0.378 | 0.878 |
| s3 | 17 | 0.280 / 0.235 / 0.256 | 0.836 | 0.339 | 0.827 |

- **m3, lines off the inventory** (W, deciding s2): 956 of 9,232 parsed lines, 10.4 %.
- **m4, right answers by gold label** (deciding runs):

  | gold label | W s2 | baseline s3 |
  |---|---|---|
  | True | 28 of 143 | 1 of 143 |
  | False | 30 of 183 | 3 of 183 |
  | Uncertain | 77 of 174 | 152 of 174 |

**Interpretation (a hypothesis, not tested).** W gains on True/False items: 58 against the baseline's 4. It loses on Uncertain
items: 77 against 152. Its main failure is `inconsistent`, the solver finding the translated premises contradictory: 171–183 per
seed, against 36 for B and 8 for the baseline.
- This fits the following reading: V's vocabulary lets the reader produce theories that prove things, but often contradictory ones.
- The baseline is mostly right on Uncertain items because its theories prove nothing, and a theory that proves nothing yields
  Uncertain.
- So W trades the baseline's "Uncertain by default" for theories that are often contradictory.
- Why V's vocabulary leads to contradictions was not tested. Candidates are names that merge distinct gold predicates, and
  arities that clash across sentences. The 10.4 % off-inventory lines show that the reader mostly keeps to V's inventory.

## 5. Run-to-run agreement and the out-of-memory cascades (descriptive, post hoc, exploratory)

- **Agreement with run 1** (from the gate; rows without an OOM in both runs, identical raw text and end; run 1 used batch 64, run 2
  batch 8; greedy decoding and the same adapters):
  - vocab_V: 0.591 / 0.650 / 0.595;
  - inv_W: 0.805 / 0.797 / 0.785;
  - inv_Wother: 0.752 / 0.766 / –.

  Only about 60 % of V's lines are identical across the two batch sizes.
- **Why this is expected.** The forward pass of common inference kernels is not batch-invariant, so even greedy output depends on
  the batch size. Source: Thinking Machines Lab, "Defeating Nondeterminism in LLM Inference" (Horace He, 2025-09-10,
  thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/): "our forward pass lacks 'batch invariance', causing our
  request's output to depend on the batch size of our forward pass". Reductions in RMSNorm, matrix multiplication and attention are
  named as the cause.
  - That this mechanism, and not something else, explains our differences is a **hypothesis**. The page describes it, but it was
    not tested here.
- **Cascades** (`z18v_cascades.py`, commit 327a7f5a, committed before the unseal; output `score/z18v_a1_cascades.json`):

  | seed | cascades | with a batch-1 OOM (genuine runaway) | without one: batch-dependent (H1) | H2-compatible | undetermined |
  |---|---|---|---|---|---|
  | s1 | 12 | 6 | 6 | 0 | 0 |
  | s2 | 15 | 10 | 5 | 0 | 0 |
  | s3 | 11 | 8 | 3 | 0 | 0 |

  - **Criterion:** H1 if, for the smallest failing batch, max new tokens + max prompt tokens + 64 is less than the total length T
    at which that batch ran out of memory.
  - **What the H1 cascades show:** all 14 ran out of memory at T = 4,471–4,507 tokens (batch 8), 8,821–8,894 (batch 4) or
    17,837–18,906 (batch 2). Every member of these batches, run alone, stopped after 81–196 new tokens, with prompts of 105–467
    tokens.
  - So in the padded batch at least one row kept generating thousands of tokens without a newline. Alone, the same row stopped.
    The stopping criterion is per row (`StopAtLine` returns one flag per row), and padding is left-sided. So this is not a
    stopping bug in our code.
  - **The coordinator's timing argument agrees.** It was made for the second cascade of vocab_V_s1 on 2026-12-17: after the 2-batch
    ran out of memory, only about 11 s remained until the next progress line, too little for a long finite row.

## 6. Run and cost

- **Hardware:** RTX 3070 (8 GB).
- **Versions** (slot log host line; there is no separate host.json in this slot): torch 2.7.1+cu128, transformers 5.23.0, trl
  1.18.0, peft 0.21.3, datasets 5.2.0, accelerate 1.15.0. `differs_from_z18_image` is empty.
- **Peak GPU memory:** 7,839 MiB (memory.log).
- **Steps and seconds** (slot log):
  - lstar 4,205;
  - vocab_V: s1 20,783, s2 33,261, s3 25,352;
  - inv_W: s1 1,207, s2 7,216, s3 4,328;
  - inv_Wother: s1 12,743, s2 18,648, s3 45,171 (timeout).
- **Out-of-memory cascades used most of the slot.** I summed the `seconds` of every logged OOM batch per step log:
  - per step: vocab_V 20,212 / 32,874 / 24,813; inv_W 6 / 6,029 / 3,137; inv_Wother 11,594 / 17,507 / 43,966;
  - in total 160,138 s of the slot's 172,915 s (92.6 %);
  - 52 batch-1 OOMs (genuine runaways) in total: 37 in the counted files (vocab_V 24, inv_W 3, inv_Wother s1–s2 10) and 15 in the
    cut `inv_Wother_s3` file, which is used for no test (ruling 1d1ace6b). It appears here only as a cost.
- **Deviation from the frozen cost estimate.** §11.7 estimated "about 10–25 min per runaway". The first cascade measured 47.7 min
  (logs/vocab_V_s1.log). The OOM time divided by the batch-1 OOMs is 3,080 s, about 51 min; this includes the H1 cascades' time.
  The estimate was too low by a factor of about 2–5.
- **Output hashes:** `OUTPUTS_Z18V_A1.sha256` (commit f794f38b; 52 entries, relative paths).
  - gate `z18v_a1_gate.json` e7777755…
  - scorer `z18v_a1_score.json` ba3f0471…
  - cascades `z18v_a1_cascades.json` 8d277a17…
  - The 10 sealed output hashes are in the ruling file, and all 10 matched on the copy.

## 7. Run 1: NOT TESTABLE (reported with its counts; prereg §11.1)

- **Slot:** 2026-12-17 15:29:29Z → 18:33:34Z, exit 0, batch 64, with the frozen `z18inv_infer.run`.
- **The frozen scorer gave W 65 / 39 / 46, deciding s3 = 46, FALSIFIED.** The coordinator recounted it at 18:39Z.
- **Then post-hoc counts showed the output was lost, not written wrong.** These counts were committed before they ran: 59a42dbb,
  689eb3c8, 79875b93; the coordinator counted the same independently.
  - Every V row scored `writer_unparsed` by runaway is a CUDA out-of-memory row with 0 tokens and an empty raw: 299 / 313 / 272 on
    ProverQA-hard.
  - Only 6 / 2 / 3 V lines were really malformed.
  - The W readers lost ProverQA-hard items too: 0 / 23 / 31 items touched. So did the W-other readers: 101 / 51 / 192.
- **Mechanism (likely, not tested in the run):** the retry after a batch-1 OOM ran inside the `except` block. The PyTorch FAQ warns
  against this pattern ("My out of memory exception handler can't allocate memory", docs.pytorch.org/docs/2.15/notes/faq.html).
- The coordinator withdrew FALSIFIED and ruled the run NOT TESTABLE under §4 row 1. Amendment 1 changed only the inference
  infrastructure (§11.3).
- **Lesson.** The VI memory has held this exact pitfall since 2026-11-27 (insight:e6368c79). The Z18 inference code was written
  later without looking it up.

## 8. Expectations vs outcome (prereg §6, written before any data)

| expectation | outcome |
|---|---|
| exact predicate F1 low, "perhaps under 0.3"; arity signature higher | 0.28 / 0.30 / 0.26; arity signature 0.83–0.88: **as expected** |
| W between the baseline and B, g ≈ 0.3–0.6 | g = −0.20, W below the baseline on every seed: **wrong** |
| W-other near or below the baseline, "mostly by runaway" | 84 / 96, below the baseline, but mostly by `inconsistent` and `unparsed`; runaway 4 / 5: **direction right, reason wrong** |
| writer_unparsed a few per cent | 14 / 13 / 17 of 500 (2.6–3.4 %): **as expected** |

## 9. Reading

- **On ProverQA-hard, the 1.7B recipe cannot replace the oracle vocabulary with a self-written one.** The self-written vocabulary
  does worse than no vocabulary, on every seed. B's gain (156 → 260) is real (RESULT_Z18INV), but it depends on the vocabulary
  being gold. This matches the prior evidence in 2509.22338, where a predicted predicate list scored below no list (prereg §1).
- **The writer is not the bottleneck in the obvious sense.** V's lines parse (96.6–97.4 %), its constants are mostly right
  (F1 0.84–0.88), and the arities mostly match. The predicate names differ from gold (F1 ≈ 0.28). The damage shows up as
  contradictory theories (§4, interpretation).
- **On FOLIO, W is far above the baseline** (109 vs 73, descriptive). With 3 near-duplicate training sentences and v0.0's known
  label errors, this is no evidence for HV.

## 10. Reproduce

`$D` is the Z18 data directory. Run these under the research-host limits: `OMP_NUM_THREADS=4 systemd-run --user --scope -q
-p MemoryMax=8G -p MemorySwapMax=0 <venv python> -I …`.

```
# view without the partial W-other s3 (coordinator ruling 1d1ace6b)
mkdir $D/z18v/score/a1_in; for f in $D/z18v/run_a1/out/*; do b=$(basename "$f"); [ "$b" = inv_Wother_s3.jsonl ] || ln -s "$f" $D/z18v/score/a1_in/$b; done
z18v_gate_a1.py $D/z18v/score/a1_in $D/z18inv/build1 $D/z18v/score/z18v_a1_gate.json $D/z18v/run/out
z18v_score.py   $D $D/z18inv/out $D/z18inv/build1 $D/z18v/build1 $D/z18v/score/a1_in $D/z18v/score/z18v_a1_score.json
z18v_cascades.py $D/z18inv/tok $D/z18v/kit_a1 $D/z18v/run_a1 $D/z18v/score/z18v_a1_cascades.json   # venv with tokenizers
```
