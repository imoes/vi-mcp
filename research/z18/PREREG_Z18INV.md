# Z18 step B PREREG (FROZEN): does a reader given the item's vocabulary read ProverQA-hard better? With arm C-c flagged

Status: FROZEN revision 4, 2026-12-15, with the run code (§11 pins). Nothing has run on a GPU. Next: the coordinator's freeze check.
After that, the slot only when the user has chosen a host option and the coordinator has booked it.
- Revision 4 adds the run code and three changes that the code forced (§7):
  - B-shuf rides with every B seed;
  - batch 8 × accumulation 2 replaces the shortening rule;
  - the stop condition now needs K.
- Revision 3 (7e3d2f44) added the counted CPU numbers (§2, §3, §4, §6, §7). The coordinator accepted them.
- Revision 1 (f4688b1b) was checked by the coordinator. Revision 2 adds its fixes 1–7:
  - the slot hosts and the projection rule (§7);
  - the inventory coverage floor (§2);
  - the inference-only control B-shuf (§3, §5);
  - which comparison is the clean one (§5);
  - the intersection-union test (§5);
  - the C-c sentence-count check (§6);
  - B-shuf's expectation (§8).
- The coordinator checks the frozen version before a GPU slot is asked for.

User decision 2026-12-15, relayed by the coordinator: steps A, B and C approved. B is "reader (i), given the predicate inventory WITH
arity". It runs under the framework release: RTX 3070 or 3060, public or synthetic data, at most about 12 h of GPU time for every
arm of this prereg together.

## 1. Why

- Z18 A (RESULT_Z18A, 4cf0d995) found that a wrong ProverQA-hard item of reader R1.7 carries on average 4.58 co-occurring error
  classes: dropped arguments or modifiers, wrong constants, facts written as universals, ⊕/∨ swaps, dropped conjuncts. No code-only
  rewrite of the formulas gained a net item.
- Its hypothesis: the reader translates each sentence without knowing the item's vocabulary (predicate names with arity, constants),
  so the lines of one item do not share names, and the chain does not connect.
- The Z18 reader trained only on ProofWriter and FOLIO-train sentences (z18_data.py: r_train 21,544 rows, prompt "Write this sentence
  as one first-order logic formula.") and saw no item context.
- B tests the hypothesis directly. The reader gets the item's vocabulary in every prompt.

## 2. What B is, and what it is not

- **The vocabulary is the gold one (an oracle vocabulary).** For each item, code extracts the predicate names with their arity and
  the constants from the item's own gold FOL. Sources: ProverQA `nl2fol` + `conclusion_fol`; FOLIO `premises-FOL` + `conclusion-FOL`;
  for training, ProofWriter `representation` and FOLIO-train `premises-FOL`.
  - This leaks names and arities, not structure. The reader still has to choose which predicate a phrase means, the connectives, the
    quantifiers and the polarity.
  - If even an oracle vocabulary does not help, the hypothesis is refuted in its strong form. If it helps, a reader that writes the
    vocabulary itself (stage 1) is the next, separate prereg.
  - B is therefore an **upper-bound test** of the vocabulary hypothesis. It is not a deployable reader, and the prereg, the RESULT and
    the paper say so.
- **Inventory format** (frozen): one line `Predicates: name/arity, …` in sorted order, then one line `Constants: …` sorted, then the
  sentence. Names are canonical (`z18_fol.canon`).
  - Prompt: "Use only these predicates and constants.\n{inventory}\nWrite this sentence as one first-order logic formula.\nSentence:
    {s}".
  - No constrained decoding: the reader may still write other names. Its rate of off-inventory names is reported.
- **Coverage gate for the training targets (checked by code before the freeze).** A training row is *covered* if every
  predicate/arity and every constant in its target formula, after the same canonical names, is in that row's inventory.
  - If fewer than **90 %** of the B training rows are covered, the extraction is fixed first. No freeze happens below the floor.
  - Why: a reader trained on targets that leave the inventory learns to ignore it.
  - The freeze records the covered share, overall and per source (ProofWriter, FOLIO-train).
  - **Counted (z18inv_data.py, build1, 15.12.2026): 21,544 of 21,544 rows covered (1.000).** This holds by construction: a
    problem's inventory contains the names of every gold line of that problem, the target included, in the same canonical names.
    So the gate guards the extraction code, not the data.
  - The informative number is K's coverage: 921 of 21,544 rows (0.043; ProofWriter 921 of 19,946, FOLIO 0 of 1,598). K's shuffled
    inventory almost never contains the target's names, and no K row got an inventory identical to its own.
  - 17 gold lines of the problems used do not normalise. They add no names, and their sentences are not training rows.

## 3. Arms

| arm | model | training rows | inventory at test | seeds | status |
|---|---|---|---|---|---|
| **B** | Qwen3-1.7B LoRA, Z18 R1.7 recipe unchanged | the 21,544 Z18 reader rows, each with its own problem's inventory | the item's own | 1, 2, 3 | primary |
| **B-shuf** | the B adapters, no new training | none | another item's (the same seeded derangement as K's test) | 1, 2, 3, with every B seed (never cut, §7) | control, descriptive |
| **K, shuffled control** | same as B | the same rows, each with the inventory of another problem (a seeded derangement within the same source) | another item's (seeded derangement within the benchmark) | 1, 2, 3; cut to 1 if needed (§7) | control |
| **Z18 baseline** | the existing R1.7 adapters, seeds 1–3 | existing | none | existing outputs, no rerun | comparison |
| **C-c (flagged)** | the existing R1.7 adapters, seeds 1–3 | none | none | 1, 2, 3 | separate arm, cut first |

- K has the same prompt length and format, and the same training amount. It rules out "a longer prompt" and "more context tokens" as
  the explanation, and it is retrained like B.
- B-shuf shows whether B uses the inventory's *content*. If B-shuf is close to B, the gain does not come from the vocabulary.
- **Training rows** need a problem id per sentence. The Z18 rows are keyed by sentence text: a sentence that occurs in several
  problems keeps its first problem, by the deterministic source order of `z18_data.py`. Counted: 6,220 of 21,544 sentences occur in
  more than one problem (3,647 problems used).
- **Identity check (counted):** without the inventory, the rebuilt rows are byte-identical to the Z18 reader rows (sha256
  56594eed…, `step3/data_report.json`). B and K rows differ from them only in the prompt.
- **Shuffle:** a seeded single cycle (seed 1818) over the problems of one source, or over the testable items of one benchmark. A
  partner with an inventory identical to the own one is skipped for the next partner on the cycle (three FOLIO conclusions of one
  story shared one). Counted after the skip: 0 identical in K training, ProverQA-hard and FOLIO test.

## 4. Benchmarks and deciding runs

- **Primary:** ProverQA-hard, 500 items. Gold FOL for the inventory exists for every item whose `nl2fol` covers all its sentences.
  - Items without a complete inventory are NOT TESTABLE for B, B-shuf and K, and are counted.
  - The testable count is computed by code before the freeze. Below 400 of 500, no run is frozen.
  - Operational definition: an item is testable if every line of its `nl2fol` and its `conclusion_fol` normalises under
    `z18_fol.folio_formula`.
  - **Counted: 500 of 500 ProverQA-hard items testable; FOLIO 193 of 204.**
  - The baseline is still scored on all 500, and every comparison uses the items testable in both arms.
- **Secondary:** FOLIO v0.0 validation, 204 items. The inventory comes from `premises-FOL` + `conclusion-FOL`. The 10 records with
  unequal list lengths stay in, because the inventory does not need the per-line alignment.
- Not used: ProntoQA, ProofWriter, ProverQA easy and medium.
  - ProntoQA and ProofWriter: the reader already reaches 0.98 on ProofWriter, and ProntoQA was Z18b's topic.
  - Easy and medium stay held out for a later test, named here so that nothing is spent on them now.
- **Deciding run per arm:** the median seed by accuracy, the `z18_score.median_seed` rule of Z18. The baseline deciding run is R1.7
  s3 on ProverQA-hard (156/500) and R1.7 s3 on FOLIO (76/204), RESULT_Z18.md lines 81 and 84.
- Scoring: the frozen `z18_fol` / `z18_score` path, unchanged.

## 5. Hypotheses and decision

**HB (ProverQA-hard, primary).** The B deciding run is right on more items than:
- (1) the K deciding run. This is **the clean comparison**: both are retrained by the same recipe and differ only in the inventory's
  content.
- (2) the Z18 baseline deciding run. This adds the condition "beats what we had". On its own it is confounded by retraining: a new
  LoRA training with an identical recipe can differ by itself (the coordinator's F18 note: 40 vs 85 of 160).

Both are required. Each is an exact one-sided McNemar test on the items testable in both arms, at α = 0.05. Requiring both is an
**intersection-union test**: the claim holds only if each null is rejected at α, so no multiplicity correction applies.

| row | condition | verdict |
|---|---|---|
| 1 | fewer than 400 of 500 items testable, or a training or inference failure in a B seed | NOT TESTABLE |
| 2 | B ≤ K or B ≤ baseline on the point estimate | FALSIFIED |
| 3 | B > both, but either p ≥ 0.05 | NOT SHOWN |
| 4 | else | SUPPORTED |

- Robustness label: SUPPORTED holds "stable over seeds" if every B seed beats the K and baseline deciding runs on the point
  estimate. Otherwise it holds "median only". If K was cut to one seed, that seed is K's deciding run, and the label says so.
- **B-shuf (descriptive, no verdict):** B's deciding seed against B-shuf on the same seed, with the paired counts (b, c) and the exact
  one-sided McNemar p as a description.
  - If B-shuf reaches at least half of B's gain over the baseline, the RESULT names it as a red flag against the vocabulary reading,
    whatever HB's verdict is.
- **Mechanism checks** (descriptive, frozen now):
  - (m1) The error inventory of Z18 A (`z18a_inventory.py`, the same classes) on B's deciding run against the baseline's.
  - (m2) The share of reader lines equal to gold after canonical names.
  - (m3) The rate of off-inventory names, for B and for B-shuf.
  - (m4) The label distribution of B's right items against the baseline's (152/156 on Uncertain).
  - (m5) If B's gain sits in items whose lines still mostly differ from gold, that is named as a red flag, as in Z18 A.
- **FOLIO (secondary):** the same table with FOLIO's numbers. It is reported, never used to rescue a failed primary.

## 6. Arm C-c (flagged; cut first)

- **What.** The existing R1.7 adapters, seeds 1–3, read the corrected FOLIO release: github.com/dslab-uniud/Fixing-FOLIO-and-MALLS
  @ bac88aa1, `dataset_rawpairs.jsonl` sha256 9265b6d3…, fetched on the GPU host at run time and never committed.
  - Story text (`NL_sentence`) is split into sentences by the Z18 splitter `z18_split.sentences`, the same one that read FOLIO v0.0
    in Z18. Revision 2 had a new rule; the Z18 splitter keeps C-c comparable with v0.0. Each sentence and each conclusion is read
    one per call, as in Z18.
  - **Split check (reported, no new rule):** the count of stories where this split's sentence count differs from the release's
    old story line count (`FOL_sentence_old`, split by newlines), with the list of story ids.
    - Counted: 2 of 73 stories differ.
    - 379 story sentences + 202 conclusions = 581 reader calls per seed.
- **Whole-story scoring.** The reader's story lines and its conclusion line go to the frozen solver; the label is compared with the
  release's corrected `label`. No per-sentence alignment to gold is needed. The top-level ∧ split over-splits (RESULT_Z18C2 §3),
  so it is not used.
- **Denominator:** the 161 conclusions our scorer decides on the corrected gold (RESULT_Z18C2 §0), minus the 6 background-knowledge
  items if they are among them. Reported beside it: all 202.
- **Hypothesis HC (descriptive comparison, no verdict on the reader):** R1.7's accuracy on the corrected release lies within 0.05 of
  its accuracy on FOLIO v0.0 (76/204 = 0.373 on the deciding seed).
  - If it lies far outside, either way, the version change or the gold correction matters for reader scores. Which of the two
    cannot be separated here.
  - Reported, not decided. C-c makes no claim about B.
- **Cost:** inference only, about 1,000 sentence calls per seed.

## 7. Hardware, budget, projection

- **Hosts.**
  - The 12 GB RTX 3060 on the peer host (public data are allowed there).
    - Windows 11, a native venv without a container: Python 3.13.15, torch 2.7.1+cu128, transformers 5.23.0, trl 1.18.0,
      peft 0.21.3, clingo 5.8.3 (the coordinator, from the peer's status, 15.12.2026).
    - About 1.7 GB of GPU memory is taken by the desktop before training.
  - The 8 GB RTX 3070, after the run that occupies it now ends, inside the pinned Z18 image (claude-ft-bench:cuda-gcc).
  - The slot decision is the coordinator's. Because the budget (below) exceeds 12 h on the 3060 by the coordinator's estimate, the
    host choice goes to the user's decision sheet.
- **Software differences.** The slot script records the installed versions in `out/host.json` and lists every difference from
  the Z18 image: torch 2.7.1+cu128, transformers 5.23.0, trl 1.18.0, peft 0.21.3, datasets 5.2.0, accelerate 1.15.0.
  - The versions the peer reports match on torch, transformers, trl and peft. datasets and accelerate are not reported.
  - The operating system, Python (3.13 vs the image's), the driver and the GPU differ.
  - B and K run on the same host with the same stack, so B vs K is unaffected. B vs baseline is affected (§9).
- **Training batch (revision 4).** B and K train with per-device batch 8 and 2 gradient accumulation steps (`z18inv_train.py`),
  which is the Z18 effective batch of 16 and the same 4,041 optimizer steps.
  - Why: the rows are up to 1.8 × longer, Z18 peaked at 7,839 MiB of 8 GB with batch 16, and the 3060 has about 10.3 GB free.
  - This replaces revision 2's shortening rule on the 3070, so the inventory is never shortened on either host.
  - The same setting holds for B and K.
- **Measured base on the 3070** (Z18 slot-1 log `main/slot_z18_1.log`, `logs/*`, 13.12.2026):
  - tokenisation 10 s;
  - training 2,747 s for s1 (train_runtime 2,734 s, 3 epochs, 3.384 M tokens, i.e. about 1,238 trained tokens/s);
  - reader inference over 24,664 sentences 490 / 472 / 478 s (s1/s2/s3);
  - peak GPU memory 7,839 MiB of 8 GB.
  - These numbers do not transfer to the 3060. They are used only for the pre-freeze plan.
- **Pre-freeze plan (computed by code on the CPU):**
  - B and K training token counts.
  - Training time on the 3070 scale = tokens × 3 ÷ 1,238.
  - Inference time = the baseline's seconds × (mean prompt tokens with inventory ÷ without). This is an estimate and is labelled so.
  - The longest training row in tokens. (Revision 2's shortening rule is replaced by the batch setting above.)
- **Counted (build1, Qwen3-1.7B tokenizer.json sha256 aeb13307…, Qwen3 chat form with an empty think block):**
  - The calibration reproduces the Z18 audit exactly: the Z18 rows give 1,128,141 sequence tokens per epoch (× 3 = 3.384 M, the
    measured `num_tokens`), 359,654 target tokens and a longest sequence of 146.
  - B rows: 2,239,274 sequence tokens per epoch, longest 263 (1.80 × the Z18 longest; hence the batch setting above).
  - K rows: 2,233,227 per epoch, longest 228. Target tokens unchanged (359,654).
  - Test calls per seed (testable ProverQA-hard + FOLIO, sentences + statements): 10,776. With the inventory, the mean prompt is
    5.0 × longer.
- **Plan on the 3070 scale.** Training is computed from the token counts; inference is an estimate (Schätzung).
  - Training: B 5,426 s per seed, K 5,412 s.
  - Inference: about 1,049 s per seed (B, B-shuf or K).
  - C-c: 34 s.
  - Totals: all arms 11.7 h (estimate); with K at 1 seed 8.1 h.
  - On the 3060 the measured B s1 time decides, by the rule below.
  - The coordinator's estimate for the 3060 is about 1.59 × the 3070 (from one other run, CT EI-B: 21.22 h on the 3070 vs a 33.65 h
    smoke projection on the 3060; a different model and workload, so a Schätzung). By it: all arms about 18.6 h, with K at 1 seed
    about 12.9 h, both over 12 h.
  - Hence the host options go to the user's sheet:
    - (i) the 3070 after its current run;
    - (ii) the 3060 with a cap above 12 h;
    - (iii) the 3060 with B 3 seeds + K 1 seed and no C-c, if the measured projection fits.
- **B-shuf rides with every B seed (revision 4).** Each B seed runs: training, `inv` inference, `invshuf` inference.
  - Why: revision 2 cut B-shuf to "the deciding seed", but the deciding seed needs the gold labels, and those never go to the GPU
    host.
  - B-shuf is one inference per B seed, is counted inside B's cost, and is never cut.
- **Frozen projection rule (`z18inv_slot.plan`, applies on whatever GPU the slot gives).**
  - After B s1 (training + inv + invshuf), the run script computes the remaining time from the MEASURED B s1 wall times. Every
    cost is multiplied by a margin of 1.10:
    - B s2–s3 = 2 × (B s1 training + inv + invshuf);
    - a K seed = B s1 training × (K tokens ÷ B tokens) + B s1 invshuf time (K is tested with the shuffled inventory);
    - C-c = B s1 inv seconds per call × C-c calls × 3 seeds.
  - Remaining time = the slot end − now. The slot end is the earlier of the booked hard end and the slot start + the cap
    (12 h unless the user sets another).
  - It applies the cut order **before starting anything else**:
    - (1) drop C-c;
    - (2) cut K to 1 seed (seed 2);
    - (3) if B s2–s3 + one K seed do not fit, stop at once and report NOT TESTABLE (without K, HB cannot be decided; revision 2
      stopped only if B alone did not fit).
    - B's seeds are never cut.
  - The projection, its inputs and the arms kept are written to `out/projection.json` and logged.
  - K seeds run in the order 2, 1, 3, so that an interruption leaves seed 2.
- **Every step** is a subprocess with a timeout at the slot end. A finished step is skipped on a rerun. A failed step stops the
  slot, and nothing is retried without the coordinator's release.
- **Out of memory** during the run is a failure of that seed, NOT TESTABLE by row 1 if it hits B.

## 8. Expectations (before any data; Schätzung)

- HB SUPPORTED on ProverQA-hard with a clear gain over the baseline (156/500) and over K. The fact and constant errors should fall
  most; ⊕/∨ swaps and dropped conjuncts less.
- K close to the baseline.
- B-shuf clearly below B, probably below the baseline too: a reader trained to trust its inventory and handed the wrong one should
  write wrong names.
- C-c: R1.7 on the release roughly as on v0.0. The corrected gold may raise it a little.
- Risk: the oracle vocabulary makes B look strong, so the paper must not read B as a deployable reader.

## 9. Limits

- An oracle vocabulary. One model size (1.7B). The training data keep their sources (ProofWriter, FOLIO-train). No ProverQA-train is
  used, so ProverQA-hard stays out of domain for every arm.
- The training rows' problem ids for repeated sentences follow the first occurrence.
- The Z18 baseline is from 13.12.2026 on the 3070 inside the pinned image, with batch 16 × 1. B and K may run on the 3060: a
  native Windows venv, another GPU, batch 8 × 2. This is one more reason why B vs K, not B vs baseline, is the clean comparison.

## 10. Sequence

1. Coordinator check of the draft (revisions 1–3 done).
2. CPU work with tests (done, revision 3): rows, coverage, testable count, budget, split check. Run code with tests (revision 4).
   Freeze with pins (§11), then the coordinator's freeze check.
3. The user chooses a host option; the coordinator books the slot. No smoke test before the slot.
4. Run order in the slot: B s1 (training, inv, invshuf), then the projection (§7), then B s2, s3 (each training, inv, invshuf),
   then K seeds 2, 1, 3 (each training, invshuf) as the projection keeps them, then C-c.
5. Hashes of all outputs to the coordinator, unread. Scoring (`z18inv_score.py`) after the coordinator's OK, then the RESULT, then
   the coordinator's recount, then the paper.

## 11. Run code and pins (revision 4)

- **Commands.**
  - CPU host:
    - `z18inv_data.py build SRC RELEASE TOKDIR OUT` → the rows, the items and `inv_report.json`;
    - `z18inv_slot.py kit OUT Z18_MAIN Z18_KIT KIT` → the kit with `expected.sha256` (15 files, 218 MB, no gold label).
  - GPU host: `z18inv_slot.py run KIT HARD_END_ISO [CAP_HOURS]`.
    - On the 3060: natively, with the venv's Python.
    - On the 3070: inside the pinned image, with the kit mounted.
    - The script checks the pins, records the host and its versions, logs GPU memory every 5 s, and runs §10 step 4.
- **Scoring.** `z18inv_score.py DATA SLOT_OUT BUILD RELEASE CB_ITEMS OUT.json`.
  - Arms are scored by the frozen `z18_fol.decide`. The deciding seeds follow `z18_score.median_seed`; with one K seed, that seed
    is K's deciding run.
  - The §5 table (`hb_verdict`); B-shuf on B's deciding seed with the red-flag rule; m1–m5.
  - The baseline is Z18's final reader outputs (`main/rerun/final`).
  - Operational definitions frozen in the code:
    - m2: a reader line equals gold if the canonical texts are equal;
    - m5: red flag if more than half of B's gain items (B right, baseline wrong, gold lines aligned) have fewer than half of their
      lines equal to gold;
    - B-shuf red flag: B-shuf's gain over the baseline is at least half of B's gain over the baseline.
- **Tests** (CPU, no new data; 23 pass):
  - `test_z18inv_data.py` (10) and `test_z18inv_run.py` (13);
  - among them, the baseline scored by `z18inv_score` reproduces RESULT_Z18's 156/500 (R1.7 s3, ProverQA-hard);
  - the m1 path reproduces Z18 A's population of 276 items;
  - the C-c denominator source gives 161 decided.
- **Pins:** `PREREG_Z18INV.sha256` (this file, the code, the tests) and `Z18INV_BUILD.sha256` (the build outputs). The kit's
  `expected.sha256` is listed in `PREREG_Z18INV.sha256`. The Z18 adapters in the kit equal the sha256 lines in the Z18 slot-1 log.

## 12. Amendment 1 (after the slot, before reading any output)

- **Trigger.** The first scoring run crashed:
  - The run went from 2026-12-17T15:04:39Z to 15:04:52Z (date -u), exit 1, with the frozen `z18inv_score.py` sha256 5f1ac66e….
  - The traceback: `bench_block("folio")` → `baseline_mechanism` → `mechanism` (line 169) → `z18_fol.decide_ast` on the gold
    lines → `Failure("too_big", "5 fresh constants")`.
  - The crash happened in the **baseline's** m1 path on FOLIO, which uses Z18's already published reader outputs. It shows only
    that at least one FOLIO item was decided wrong, without a failure, by the Z18 baseline's deciding run, and that its gold
    formalisation exceeds the solver's limit of fresh constants.
  - It shows nothing about any B, B-shuf, K or C-c output. Nothing was written and no output was read.
- **Cause.** The m1 population is the decided-wrong items whose gold formalisation decides to the gold label. That is Z18 A's
  exclusion class `gold_oracle_differs` (`z18a_inventory.py:126-128`). The solver call on the gold had no guard. Z18 A ran on
  ProverQA only, where the solver never fails on gold. The tests covered m1 only on ProverQA.
- **Change** (approved by the coordinator before the change):
  - Only that one `decide_ast` call is wrapped, in `gold_decides`. A gold whose solver call raises `F.Failure` counts as "does
    not decide to the gold label" and leaves the m1 population. It is counted in the new m1 field `excluded_gold_failure`, a
    dict keyed by failure class.
  - The field appears in every m1 output: B and baseline, per benchmark.
  - No other code path changes: the HB verdict, §5, B-shuf, m2, m5 and C-c are byte-identical.
  - Rejected alternatives:
    - raising the solver's limit, because it changes the shared frozen solver;
    - dropping m1 on FOLIO, because it loses data for no reason.
- **Test.** `test_amendment1_gold_solver_failure_is_excluded_and_counted`: an item whose gold raises `too_big` is excluded and
  counted, and a solvable item stays in the population. The ProverQA m1 test still gives 276 and now also asserts an empty
  `excluded_gold_failure`.
  - `test_z18inv_run.py`, `test_z18inv_data.py` and `test_z18.py` together: 83 passed.
- **New hashes:** `z18inv_score.py` 619704f3e1955f1ce1f3c57c1fa2f9ad72a95fd1dbdb9711b973896d20657363 and `test_z18inv_run.py`
  5c6aa54d28f3e4f155d5c6a544b5922e42c39a53ad92d6ccee26ef62af87c6ee. This file's own new hash is in `PREREG_Z18INV.sha256`. The
  frozen revision 4 is commit 30455d68.
- **Count correction** (found during the slot, no procedure change): the prereg's count of 581 reader calls was wrong (§6). The
  correct count is 579 distinct texts: 378 story sentences + 202 conclusions − 1 shared.
