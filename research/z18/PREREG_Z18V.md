# Z18 stage 1 PREREG (FROZEN, rev 2): does a vocabulary the model writes itself close B's gap?

Status: **FROZEN with the commit that carries this revision.** Revision 1 was a draft (3b6a096f). Revision 2 takes the coordinator's
decisions (τ, FOLIO, unparsed) and fixes (a)–(e) of 2026-12-17. It adds the counted CPU checks, the run code and the pins (§10).
- The coordinator approved research and a prereg; **no run is approved.** The run needs the coordinator's check of this freeze and
  of the kit pins, and a slot from the coordinator. There is no smoke test.
- Research notes: RESEARCH_Z18_STAGE1.md. Quotes marked (check) there are not yet compared with the PDFs.

## 1. Why

- **What B showed.** Z18 B (RESULT_Z18INV, vi-mcp-z18 08857ec6, recounted by the coordinator) gave the 1.7B reader recipe the item's
  **oracle** vocabulary from gold, i.e. predicate names with arity and the constants.
  - On ProverQA-hard: 156 → 260 of 500 right (deciding runs).
  - K, retrained with another problem's vocabulary, stayed at 147.
  - This supports explanation (i), but only as an upper bound.
- **The question.** Can a model write the vocabulary itself, from the item's sentences, well enough that the B reader keeps much of
  the gain?
- **Prior evidence that it can fail.**
  - In 2509.22338 (sentence level, gold predicate names only), a predicted list scored **below no list**: Flan-T5-XXL exact 25.96
    against 35.79, with the gold list at 63.45.
  - 2409.16461 and 2601.09446 write predicates first but have no oracle or shuffled control. The with/without gain in 2601.09446
    (Qwen3-4B, ProverQA-hard) is 40.80 → 43.00.

## 2. Arms

| arm | vocabulary | reader | new GPU work |
|---|---|---|---|
| **W** | written by V for this item | the B adapter of the same seed | V training, V inference, reader inference |
| **W-other** (sanity control) | written by V for the item's frozen partner (B-shuf's derangement, SHUFFLE_SEED 1818) | as W | reader inference |
| B (upper bound) | gold | B adapters | none: existing outputs, reused unchanged |
| K | shuffled gold | K adapters | none: existing, reused unchanged |
| baseline | none | Z18 R1.7 | none: existing, reused unchanged |

- **V**, the vocabulary writer: Qwen3-1.7B LoRA with the Z18 recipe unchanged (r16, α 32, lr 1e-4, weight decay 0.01, 3 epochs,
  bf16), seeds 1, 2, 3.
  - Batch 4 × gradient accumulation 4, effective 16 as in Z18. V rows are up to 509 tokens; B's were up to 263 at 8 × 2. The padded
    token count of the worst batch stays at or below B's (4 × 509 = 2,036 against 8 × 263 = 2,104). That B's peak memory then holds
    is a **hypothesis**.
- **Pairing (fix d):** W seed i = V seed i, read by B seed i, and the same for W-other. W's deciding run is the median of the three
  W accuracies (`z18_score.median_seed`). The B, K and baseline numbers are reused unchanged.
- **V's prompt** (frozen): "List the predicates with their arity and the constants needed to write these sentences in first-order
  logic.\nSentences:\n{one sentence per line}".
  - At test the item's sentences come in reading order, then the conclusion.
  - In training, a ProofWriter problem gives its facts, then its rules, then its questions, in source order; a FOLIO-train problem
    gives its premises (v0.0 train has no conclusion FOL, as in B).
- **V's target** is one line, because generation stops at a newline as in Z18:
  `Predicates: name/arity, … | Constants: c, …`, sorted, canonical, with `(none)` for no constants.
  - The target is that problem's oracle inventory, built exactly as B's (`z18inv_data.inventory`).
  - Code (`z18v_items.inv_text`, tested identical to `z18inv_data.inv_text`) turns V's line into B's two-line inventory for the
    reader. V's names are passed to the reader as written.
- **Unparsed (decision 3):** a V line that is not exactly the format is `writer_unparsed`, with no repair. The item is wrong for W;
  an item whose partner's line is unparsed is wrong for W-other (`partner_unparsed`). Both are counted.

## 3. Data, counted before the freeze (z18v_data.py, build1, 2026-12-17)

- **V training rows:** 3,647 problems, one row each. These are exactly the problems Z18 B used: ProofWriter 3,313, FOLIO-train 334.
  - The sentences come from the source records with B's exclusions (ProofWriter test theories, FOLIO train stories sharing a premise
    with FOLIO validation). The Z18 rows keep a repeated sentence only under its first problem, so they cannot give whole problems.
  - 133,246 sentences in all. Every target parses back to itself.
- **Tokens** (Qwen3-1.7B tokenizer.json, pinned aeb13307…; the chat form as trained): 1,178,476 sequence tokens per epoch, 165,221
  target tokens, longest 509.
  - V prompts at test: ProverQA-hard mean 273.7 tokens, longest 513; FOLIO mean 111.9, longest 258.
- **Train/test disjointness (fix b),** by code, between V's 3,647 training problems and the test items:

  | test set | items | id overlap | story overlap | sentence overlap |
  |---|---|---|---|---|
  | ProverQA-hard | 500 | 0 | 0 | 0 of 9,560 |
  | FOLIO v0.0 validation | 204 | 0 | 0 | 0 of 1,292 |

  - Normalisation: lower case, collapsed whitespace, final period stripped.
  - A story is the sorted set of its normalised sentences; a test story overlaps if that set equals a training problem's.
  - A training ProofWriter "story" also contains its questions, so the story test alone is weak there. The sentence overlap of 0
    already excludes any shared story.
  - All counts are 0, so nothing is dropped.
- **Partner map:** recomputed by B's derangement. Checked identical to B's items (every partner's gold inventory equals B's
  `inv_shuf`).
- **V test items:** ProverQA-hard 500 and FOLIO 193, the items testable in B.

## 4. Hypothesis and decision (frozen)

**HV (ProverQA-hard, primary).** On the deciding runs, the written vocabulary closes at least **τ = 0.5** of B's gap over the
baseline:

  g = (W − 156) / (260 − 156), with the constants fixed:
  - 156 = the baseline deciding run (R1.7 s3);
  - 260 = B's deciding run (s2);
  - both from RESULT_Z18INV §1, vi-mcp-z18 08857ec6.

So W must reach **208 / 500** on the point estimate. The scorer recomputes both constants from the outputs and reports any
difference; the frozen constants decide.

The test is an exact one-sided McNemar on the 500 items, W against the baseline, at α 0.05.

| row | condition | verdict |
|---|---|---|
| 1 | an infrastructure failure: a training or inference crash, a missing seed or a missing output line | NOT TESTABLE |
| 2 | g < 0.5, or W ≤ baseline, on the point estimate | **FALSIFIED** |
| 3 | g ≥ 0.5, but W vs baseline p ≥ 0.05 | NOT SHOWN |
| 4 | else | SUPPORTED |

- **Falsifier:** the written vocabulary closes less than half of B's gap over the baseline. A writer that cannot write a parseable
  inventory counts against HV; it is not a broken test (fix a).
- **Robustness label:** "stable over seeds" if every W seed reaches 208; otherwise "median only".
- **W-other is a sanity control, not evidence (fix c).** It tests "V's inventory is item-specific". Like B-shuf, it will probably
  collapse by runaway, so W > W-other is near-trivial.
  - The RESULT reports W vs W-other on W's deciding seed (counts and exact one-sided McNemar), and names a failed sanity check if
    W ≤ W-other. That does not change the verdict.
  - W's and W-other's failure classes, runaway included, are reported per seed.
- **FOLIO (decision 2):** descriptive only, as in B. The same numbers, no verdict, no floor.

## 5. Inventory quality (descriptive)

- **Per item:** P_gold = the oracle `(canonical name, arity)` set and C_gold = the oracle constants, from B's items. P_w and C_w are
  V's parsed sets after `z18_fol.canon`.
- **Exact match;** a name with another arity is a miss.
- **Micro-averaged over items:** precision = Σ|P_w ∩ P_gold| / Σ|P_w|, recall = Σ|P_w ∩ P_gold| / Σ|P_gold|, and F1. The same for
  constants and for both pooled.
  - An unparsed item adds |P_gold| to the recall denominator and nothing to precision.
- **Beside it:** the arity-signature match (multisets of arities); the reader's off-inventory rate under W (m3); right items by gold
  label (m4), against the baseline.
- **Why only descriptive:** the solver needs names that are consistent within an item, not gold names. Accuracy decides.

## 6. Expectations (before any data; Schätzung)

- V will write ProofWriter-style names, and ProverQA's gold names differ in style. So exact F1 will be low, perhaps under 0.3, and
  the arity signature higher. Accuracy can still gain.
- W between the baseline and B; my guess is g ≈ 0.3–0.6, so HV can go either way.
- W-other near or below the baseline, mostly by runaway.
- writer_unparsed: a few per cent.

## 7. Cost and host (counted tokens; times are estimates)

- **V training:** 1,178,476 tokens × 3 epochs.
  - At B's measured 3070 rate at batch 8 × 2 (2,239,274 × 3 tokens in 4,693 s, i.e. about 1,431 tokens/s): about 2,470 s per seed.
  - At Z18's 1,238 tokens/s: 2,856 s. Batch 4 × 4 may be slower; this is an estimate.
- **V inference:** 693 prompts per seed, outputs of about 45 tokens (the training targets average 165,221 / 3,647 = 45). Estimate:
  at most 300 s.
- **Reader inference per seed** (B's measured s1): W about 571 s, W-other at most about 780 s.
- **Total:** about 3 × (2,856 + 300 + 571 + 780) ≈ 13,500 s ≈ 3.8 h (estimate), on the RTX 3070, which Z18 B has freed.
- No time cap (the user's rule). HARD_END is set by the coordinator and only bounds a hung step. There is no projection: the
  stage has no arm to cut.

## 8. Limits

- V is trained on ProofWriter and FOLIO-train only, so ProverQA-hard stays out of domain.
- One model size.
- The B reader was trained on oracle inventories, never on written ones. A reader trained on written inventories would be another
  arm and is not in this prereg.
- The ⊕/∨ swap, B's dominant remaining error, is out of scope (noted only).

## 9. Sequence

1. The coordinator's freeze check of this commit.
2. The kit (`z18v_slot.py kit`) is built when Z18 B's adapters are on the kit host. Their sha256 must equal the Z18 B slot log:
   - B_s1 44b1f6ff27de05eb5e15f6370abc86ca1c3f895515a360efb7cb7b83254f9871
   - B_s2 f15f8e7476a5f27624ed93b09054b5e68a2e714c0cdd134c4221f6cd09063bed
   - B_s3 522b0b7fd893362daf072751f8d5fcce39dc17cb0481c8bf10352810a233bfb6

   The kit's expected.sha256 goes to the coordinator for its pin check.
3. The coordinator's approval and slot; no smoke test.
4. Run, per seed: V training → V inference → W and W-other items → W and W-other reader inference.
5. Hashes to the coordinator unread. Scoring (`z18v_score.py`) after its OK, then the RESULT, the coordinator's recount, the paper.

## 10. Run code and pins

- **Code:**
  - `z18v_data.py` builds the data.
  - `z18v_items.py`: the format, the parser, and the W / W-other items. Standard library only; it runs in the slot.
  - `z18v_infer.py`: Z18 B's `z18inv_infer.py` unchanged, plus a `vocab` mode.
  - `z18v_slot.py` reuses Z18 B's `Slot`: pins, host record, memory log, steps with a timeout, skip of finished steps, stop on a
    failed step.
  - `z18v_score.py` does the scoring.
  - Training is `z18inv_train.py` unchanged, with Z18_BATCH 4 and Z18_ACCUM 4.
- **Tests** (CPU): `test_z18v.py`, 22 pass; with `test_z18inv_run.py`, `test_z18inv_data.py` and `test_z18.py`, 105 pass. They
  include:
  - the format round trip and twelve malformed lines;
  - `inv_text` equal to B's for every B inventory;
  - the build counts and the disjointness zeros;
  - the vocab work list (693);
  - the verdict boundaries (207 FALSIFIED, 208 SUPPORTED);
  - an unparsed item scored wrong;
  - a **perfect-writer simulation**: V "writes" the gold inventory. W then reproduces B per seed, W-other reproduces B-shuf
    (33 / 48 / 6), the constants check gives 156 / 260, and F1 is 1.0.
- **Pins:** `PREREG_Z18V.sha256` (this file, the code, the tests) and `Z18V_BUILD.sha256` (the build outputs).

## 11. Amendment 1 (after the first slot and after its outputs were read; FROZEN 2026-12-17)

Status: **frozen after the coordinator's review of draft 325f5e9b (accepted ~18:55Z with notes a–e, all applied).** Rev 2
(5bfac438) §§1–10 stand unchanged; this section adds to them. Code and pins: §11.8.

### 11.1 Why: the first run lost output, so the verdict is NOT TESTABLE

The first slot (2026-12-17 15:29:29Z → 18:33:34Z, exit 0) was scored with the frozen scorer: W 65 / 39 / 46, deciding seed s3 = 46,
verdict FALSIFIED. The coordinator recounted this at 18:39Z. Exploratory post-hoc counts then showed that the output was lost, not
written wrong. They were committed before they ran: `z18v_posthoc.py` 59a42dbb, `z18v_oomorder.py` 689eb3c8 and
`z18_oomtouch.py` 79875b93, and the coordinator counted the same independently.

- Every V row scored as `writer_unparsed` by runaway (299 / 313 / 272 on ProverQA-hard) is a CUDA out-of-memory row: `oom: true`,
  0 new tokens and an empty raw. There is not one genuine runaway. Only 6 / 2 / 3 V lines really were malformed.
- In `z18inv_infer.run`, a batch-1 OutOfMemoryError writes the row as `end: runaway` with no output. The retry of a failed batch runs
  inside the `except` block. PyTorch's FAQ warns against this pattern, because the exception keeps the failed batch's tensors alive
  [PyTorch FAQ, "My out of memory exception handler can't allocate memory", docs.pytorch.org/docs/2.15/notes/faq.html; the run used
  torch 2.7.1]. That this caused the losses is the likely mechanism; it was not tested in the run.
- The W readers lost items too (ProverQA-hard items touched 0 / 23 / 31), and so did the W-other readers (101 / 51 / 192).

The coordinator withdrew the FALSIFIED confirmation and ruled it **NOT TESTABLE** under §4 row 1, an inference failure with lost
output. The first run is reported in RESULT_Z18V as NOT TESTABLE, with its counts.

### 11.2 What the experimenter has already seen (disclosure)

The first run's outputs were unsealed and scored, so this amendment is **not blind**. I have seen:
- the W, W-other, B and baseline counts per seed;
- the V line classes;
- inventory quality, overall and on parsed items only;
- the gold-predicate-count bins.

No raw V line or raw FOL line was printed; all counts were made by code. To keep that knowledge from steering the result, the
amendment changes **only the inference infrastructure** (§11.3). Every decision quantity stays frozen (§11.4). The rerun reuses
the frozen V and B adapters; nothing about V's training changes.

### 11.3 What changes (infrastructure only)

1. **New inference module `z18v_infer_a1.py`**, replacing `z18v_infer.py` / `z18inv_infer.py` in the slot.
   - **Batch 8** instead of 64.
   - **Out-of-memory recovery outside the except block.** The handler only sets a flag. Then the inputs and outputs are deleted,
     `gc.collect()` and `torch.cuda.empty_cache()` run, and only then is the batch split in halves, down to batch 1.
   - **No token cap** (user rule: never max_tokens / n_predict). As frozen: greedy decoding, thinking off, bf16, `max_length` = the
     context length, stop at EOS or at the first token containing a newline.
   - A **counter in the stopping criterion** records the sequence length reached. A batch-1 OOM row keeps `end: runaway`, so the
     frozen scorer counts it as wrong. It adds `oom: true`, `oom_prompt_len`, `oom_total_len`, `oom_generated` and `oom_seconds`.
     Every OOM batch is logged with its size, length and seconds.
2. **Preflight L\*** (mode `lstar`, the first step of the slot).
   - V_s1 on the same card and code, batch 1, on a synthetic prompt with no item data: "Count upward from one, …".
   - EOS and every newline token are forbidden, so generation runs until it fails or reaches the context length.
   - There are 3 repeats. **L\*** is the smallest total length (prompt + generated) at which a repeat ran out of memory. If no
     repeat ran out of memory, L\* is the length reached.
   - L\* is measured as a total length, not as generated tokens only, because the KV cache grows with the total. This differs
     from the coordinator's first wording ("the generated length at which batch 1 OOMs"); the coordinator accepted it, and the
     rows are classified on `oom_total_len`.
3. **Classification of a batch-1 OOM row** (`z18v_gate_a1.py`):
   - `oom_total_len` ≥ 0.9·L\* → **`long`**: a genuine runaway, wrong as frozen.
   - Otherwise → **`infra`**: an infrastructure failure.
4. **Gate** (`z18v_gate_a1.py`), applied before the frozen verdict.
   - The gate gives **NOT TESTABLE** in any of these cases:
     - the preflight is missing;
     - a V or W output file of any seed is missing;
     - on any seed, **more than 5** testable ProverQA-hard items (1 % of 500) are touched by an `infra` row of `vocab_V_s<i>` or
       `inv_W_s<i>`. The two files are counted as a union, so each item counts once.
   - Otherwise the frozen scorer's verdict stands. Its counts include every OOM row (≤ 5 infra items per seed) as wrong.
   - W-other is a sanity control and FOLIO is descriptive; both are reported per class and never gated.
5. **Rerun scope and order** (`z18v_slot_a1.py`): no training. Steps:
   - first the preflight;
   - then `vocab_V_s1`, `vocab_V_s2` and `vocab_V_s3`, so the cheapest diagnostic (how many genuine runaways V produces) exists
     before the long reader work, and stands as a descriptive result even if HARD_END cuts the run;
   - then per seed: the W / W-other items (`z18v_items.py`, frozen), `inv_W_s<i>` and `inv_Wother_s<i>`.
6. **Progress line** per finished batch, appended to the slot log by the inference (date -u, file, rows done of total, OOM batches
   and OOM rows so far: counts only), so the coordinator can project the end from outside without reading outputs.

### 11.4 What does not change

- **§4 decision rule:**
  - baseline 156, B 260, τ 0.5, W ≥ 208;
  - the one-sided exact McNemar test of W against the baseline at α 0.05;
  - the median deciding seed;
  - the robustness label;
  - `writer_unparsed` / `partner_unparsed` counted as wrong.
- **Scorer** `z18v_score.py` (fd6c2b8e…), unchanged.
- **Adapters:**
  - V_s1 / V_s2 / V_s3: c584b755… / 67939e14… / f095bb59… (the first slot's log, extracted by the coordinator);
  - B_s1 / B_s2 / B_s3: unchanged and pinned as in Z18V_KIT.sha256.
- **Items** `v_items_proverh` / `v_items_folio` (b10cb978… / 9d6ebbc3…), the V prompt, the V line format and parser, and the W /
  W-other construction.
- **Falsifier, added:** if V loops (genuine `long` runaways), those items are wrong for W and count against HV, as frozen. The fix
  removes only lost output; it does not excuse a writer that does not stop.

### 11.5 Descriptive additions (no verdict)

- **OOM report:** per seed, file and benchmark, the `long` / `infra` / runaway-without-OOM item counts.
- **Batch-size effect:** for rows without OOM in both runs, the share that is identical between the first run (batch 64) and the
  rerun (batch 8), per file. Greedy bf16 decoding can differ with batch composition. B's frozen 260 was read at batch 64, while W's
  reader now runs at batch 8; this share measures that gap.
- **Named limit, the V line length** (`z18v_a1_counts.py`, commit 54578f90, pinned tokenizer, no model output read):
  - V's training targets have a median of 43 tokens, p99 65 and a maximum of 129.
  - The gold V lines of ProverQA-hard have a median of 124 tokens, p99 196 and a maximum of 222; FOLIO has a median of 38 and a
    maximum of 177.
  - ProverQA-hard therefore asks V for lines longer than any it trained on.

### 11.6 Expectations (Schätzung; informed by the first run, see §11.2)

- With the recovery fix, most of the first run's lost rows should now produce a line.
- Some ProverQA-hard items may run away, because they need lines longer than V's training maximum.
- In the first run, W was right on 65 of 195, 39 of 185 and 46 of 225 parsed ProverQA-hard items (0.20–0.33). If that rate held for
  all 500, W would land at about 100–165, below 208. **I expect FALSIFIED.** This is an expectation, not a rule.

### 11.7 Cost (Schätzung; no time cap, user rule)

- The preflight is 3 batch-1 runs to L\*. KV cache per token is 28 layers × 2 × 8 heads × 128 × 2 bytes ≈ 112 KiB. With about 4 GiB
  left after the bf16 weights, L\* should be about 30–36 k tokens. At an assumed 20–40 tokens/s, each repeat takes about 15–30 min.
- Each genuine runaway costs about 1.9·L\* decode steps (8 → 4 → 2 → 1), about **10–25 min per runaway** on the 3070 (estimate).
  The number of runaways is unknown in advance. **Many runaways can therefore end the slot at HARD_END.**
- **HARD_END = 2026-12-19T19:00:00Z** (set by the coordinator). Under the user's rule there is no time cap; HARD_END only bounds a hung
  or exploding run. If the slot reaches it before all outputs exist, a missing output makes the result NOT TESTABLE (§4 row 1).
  The vocab counts already written stay a descriptive result.

### 11.8 Code, tests and pins (frozen with this amendment)

- **Code:** `z18v_infer_a1.py`, `z18v_gate_a1.py`, `z18v_slot_a1.py`, with tests in `test_z18v_a1.py` (13 tests). These include:
  - the batch bound;
  - no token-cap keyword anywhere, and `max_new_tokens` set only to `None`;
  - both OOM handlers containing nothing but `failed = True`, with the exception left unbound;
  - work lists identical to the frozen ones;
  - the gate boundaries: 5 infra items TESTABLE, 6 NOT TESTABLE, the V ∪ W union, a missing preflight, and L\* when no repeat ran
    out of memory;
  - the kit contents, with no training data;
  - the slot order (vocab for all seeds before the readers) and the progress line.
- **Tests at the freeze:** all Z18 and stage-1 tests pass, 129 of 129.
- **Pins at the freeze:** `PREREG_Z18V_A1.sha256` (this file with §11, the code, the tests, `z18v_score.py`, `z18v_items.py` and the reused infer and slot modules). `PREREG_Z18V.sha256` keeps pinning rev 2 as it was frozen in 5bfac438. Then the kit's
  `expected.sha256`, pin-checked by the coordinator before the slot.

### 11.9 Sequence

1. The coordinator reviewed the draft (325f5e9b; done).
2. Frozen into PREREG_Z18V.md §11 and pinned in one commit (this one).
3. I build the kit and send `expected.sha256` to the coordinator.
4. The coordinator books the 3070 slot. There is no smoke test; the preflight is part of the frozen run.
5. The coordinator extracts the outputs and sends me their hashes unread.
6. After the coordinator's OK, I unseal the files the gate and scorer need. The gate runs first, then the scorer.
7. The coordinator recounts with its own code.
8. RESULT_Z18V reports both runs, the first as NOT TESTABLE. The paper follows after the recount.
