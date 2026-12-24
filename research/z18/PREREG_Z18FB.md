# Z18 step 2 PREREG (Z18FB): does the inconsistency fallback beat the baseline on ProverQA medium?

Status: **FROZEN for the coordinator's check (written 2026-12-19, `date -u` 19:43:01Z).** Nothing runs before the coordinator has
checked this freeze and its pins and has booked a GPU slot. There is no smoke test.

This file replaces the draft `PREREG_Z18FB_DRAFT.md` (commit a9e979ea). The coordinator chose item source A, ProverQA medium, at
19:34:37Z, with seven conditions. §11 maps each condition to the section that meets it.

## 1. Why, and what this can and cannot show

- **What came before.** Z18V (RESULT_Z18V, FALSIFIED) and step 1 (exploratory, post hoc, recounted by the coordinator;
  `z18v_step1.json` 973e4568…, `z18v_step1b.json` f84bcd21…) found the following.
  - On ProverQA-hard, V's written vocabulary makes the B reader's theory **inconsistent** on 171–183 of 500 items per seed.
  - The rule "W's answer, unless W's theory is inconsistent; then the baseline's answer" gave 197 / 186 / 152 correct, against
    156 for the baseline.
  - **That rule was chosen after seeing the hard data.**
- **Scope.** This study tests whether the same rule, frozen now, also wins on a **new difficulty level**: ProverQA medium.
  - It is a confirmation of a rule chosen post hoc on hard. It is **not** a replication on hard.
  - A SUPPORTED verdict says nothing about hard. The hard numbers stay exploratory.
  - The verdict text will repeat this scope sentence.
- Step 1b found no general "merge" cause beyond cores of two sentences. So what is tested here is the **routing rule**, not a new
  writer.
- **Prior evidence.**
  - SatLM (arXiv 2305.09656, §3.2, Table 5) uses an unsatisfiable solver result to abstain. Its UNSAT rates are 2.4 % on GSM-Sys,
    1.5 % on GSM and 15.5 % on Clutrr.
  - No source we read tests a fallback to a second reader (research note: VI insight:45b4e693).

## 2. Items, and what is already known about them

- **Source.** ProverQA dev `medium.json`, sha256 `053210391c40a46e3f126a3ef54067659232cbc02204a6fdbe09df32a396c61e`
  (pinned in `z18_data.PINS`). It has 500 items with 3–5 reasoning steps (ProverQA README).
- **Testable items.** All 500 are testable, with 5,439 lines (context sentences plus statement). This was counted by
  `z18fb_data.py`, report `fb_report.json`. Testable means every gold FOL line of the item normalises (`z18inv_data.inventory`,
  the same rule as in Z18 B and Z18V). The test runs on all 500 items.
- **Fresh for W.**
  - No V, B or W output exists on medium; none of these models has been run on it.
  - No Z18 model trained on medium.
- **Training overlap**, counted by code (`z18fb_data.overlap`) against the 5,439 medium lines:

  | training file | sha256 (first 16) | rows | exact line hits | near line hits | items with an exact hit |
  |---|---|---|---|---|---|
  | B `b_train.jsonl` | fcfc0ba7ae2f553a | 21,544 | 0 | 0 | 0 |
  | K `k_train.jsonl` | b5f1f4b1bcd7d4fb | 21,544 | 0 | 0 | 0 |
  | R1.7 `r_train.jsonl` | 56594eedbcacd78c | 21,544 | 0 | 0 | 0 |
  | V `v_train.jsonl` | 52557e84c99c0e74 | 3,647 | 0 | 0 | 0 |

  - "Exact" means equal after lowercasing, joining whitespace and removing a final full stop (`z18v_data.norm`).
  - "Near" means equal after keeping only letters and digits (`z18fb_data.loose`).
  - The coordinator counted V independently earlier: 0 exact and 0 near among 5,439 sentences.
- **What I have already seen on medium.** This is declared in full here.
  - The baseline's medium accuracies and failure counts, RESULT_Z18 lines 91–93:
    - R1.7 s1: 193 / 500 (inconsistent 1, unparsed 22);
    - R1.7 s2: 195 / 500 (the median run; unparsed 22);
    - R1.7 s3: 199 / 500 (inconsistent 2, too_big 1, unparsed 18).
  - The same three accuracies, recounted today by `z18fb_score.py baseline`. Its output was counts only:
    193 / 195 / 199, deciding seed 2, all three file pins match.
  - From the builder:
    - testable 500 of 500;
    - no partner left without a match;
    - V prompt length: mean 165.1 tokens, longest 369;
    - the overlap counts above.
  - **No per-item exposure.** I have read no medium item text, no per-item baseline answer, no per-item gold label and no per-item
    failure. The baseline's per-item outputs exist and are frozen (§3); I have not opened them.
- **Blind-set rule.** No person or AI session reads medium item text before the outputs are scored. Format checks read keys and
  counts only.

## 3. Arms and inference (no training)

| arm | vocabulary | reader | inference |
|---|---|---|---|
| W | written by V (`V_s<i>`, frozen Z18V adapters) for the item | B reader of the same seed (`B_s<i>`, frozen) | V vocab, then reader |
| W-other (control) | V's vocabulary for the item's frozen partner (seeded derangement, SHUFFLE_SEED 1818, as in Z18V) | as W | reader |
| baseline | none | Z18 R1.7 (frozen) | **reused**: the Z18 R1.7 outputs s1–s3, pinned by hash (§9) |

- **Inference code:** `z18v_infer_a1.py`, unchanged (sha256 36782933…).
  - batch 8;
  - out-of-memory recovery outside the except block;
  - an L\* preflight;
  - greedy decoding, thinking off, bf16, no token cap (user rule).
- **Batch size is fixed at 8.** Step 1's post-hoc count showed that greedy output depends on the batch size (RESULT_Z18V §5).
- **Order in the slot** (`z18fb_slot.py`, tested in `test_z18fb_slot.py`):
  1. L\* preflight;
  2. vocab V s1, s2, s3;
  3. per seed, W items and then the W reader (s1, s2, s3);
  4. the W-other reader for s1, s2, s3.

  **Every verdict file comes before every control file.** This differs from Amendment 1, where W-other s1 ran before W s2. So
  HARD_END can cut only a control.

## 4. The one gate list (applied before the verdict; nothing else gates)

The result is **NOT TESTABLE** if, and only if, one of these holds (`z18fb_score.gate`):

1. the L\* preflight output is missing or has no repeat;
2. one of the three frozen R1.7 output files is missing or differs from its pinned sha256 (§9);
3. for any seed, one of these verdict files is missing or partial:
   - V vocab `vocab_V_s<i>.jsonl` (partial = not one row per testable item);
   - the W item file `w_s<i>_medium.jsonl`;
   - W reader `inv_W_s<i>.jsonl` (partial = not one row per line of every W item);
4. on any seed, more than 5 items (1 % of 500) are touched by an `infra` row in V vocab ∪ W reader.
   - `infra` = a batch-1 OOM row whose total length is below 0.9·L\*.
   - A batch-1 OOM row at or above 0.9·L\* is `long`: a genuine runaway. It counts as wrong and never gates. This is the same
     classification as the Amendment 1 gate (`z18v_gate_a1.oom_class`).

**A missing or partial W-other file never changes the verdict.** It is reported with its row count, its expected row count and
the number of missing keys, and it is not used. Only a complete W-other file is scored.

**HARD_END changes nothing in this list.** A step cut at HARD_END leaves a missing or partial file, and only the list above decides
what that means. No other section restates this.

## 5. Primary contrast and verdict

- **Fallback rule** (as in step 1, frozen here; `z18v_step1.fallback`):
  - Per item and seed, the answer is W's answer, unless the frozen solver's failure for W is `inconsistent`.
  - In that case the answer is the comparator's answer on that item.
  - All other W failures stay wrong. This includes `writer_unparsed`, the case where V's line does not parse.
  - Correct means the answer equals gold.
- **Baseline comparator:** the baseline's deciding run. That is the median-accuracy seed of R1.7 on these items
  (`z18_score.median_seed`), which is s2 with 195 / 500. The scorer recomputes the comparator and reports the frozen expectation
  next to it.
- **Deciding seed of the fallback,** fixed now: the median of the three fallback accuracies (`z18_score.median_seed`, ties by seed
  number).
- **Test:** an exact one-sided McNemar test, fallback (deciding seed) against the baseline (deciding run), at **α = 0.05**, on all
  500 items.
  - On routed items the two arms give the same answer. So the test in effect compares W with the baseline on the items where W's
    theory is consistent. This is stated here, not hidden.

| row | condition | verdict |
|---|---|---|
| 1 | a gate condition of §4 holds | NOT TESTABLE |
| 2 | fallback ≤ baseline on the point estimate | FALSIFIED |
| 3 | fallback > baseline, p ≥ 0.05 | NOT SHOWN |
| 4 | else | SUPPORTED |

- **Minimum effect: none.** The verdict uses only the point estimate and the McNemar test. No size threshold is added.
  - This is a deliberate choice. A rule chosen post hoc should first show that it holds at all on new items.
  - The expected gap is stated in §7 as a Schätzung, and it gates nothing.
- **Robustness label** (reported, not part of the verdict): "stable over seeds" if every seed's fallback beats the comparator
  with p < 0.05; otherwise "median only".
- **All three seeds are reported for every arm,** each with:
  - the routed count;
  - the comparator's correct count on routed items;
  - W alone;
  - the oracle upper bound.

## 6. Controls and descriptive counts (never gated, never change the verdict)

- **W-other with the same fallback,** per seed with a complete file, against the comparator. It shows whether the item-specific
  vocabulary carries the gain or only the routing does.
- **Oracle upper bound per seed:** an item counts as right if W or the comparator is right.
- **Also reported:**
  - W as scored, with no fallback, per seed;
  - failure classes per arm and seed;
  - the batch-1 OOM counts (long and infra) per file.
- **Not part of this prereg:** the step-1 core classes and the step-1b pair shares. Their scripts are fixed to ProverQA-hard. If
  they are run on medium later, that run is exploratory, labelled post hoc, and comes after the verdict.

## 7. Expectations (before any data; Schätzung)

- **Routed share:** on ProverQA-hard it was 34–37 % per seed. Medium has shorter chains and V prompts about 40 % shorter (mean 165
  against 274 tokens), so perhaps fewer items are routed. My guess is 20–35 %.
- **Fallback minus comparator on the deciding seeds:** my guess is +10 to +40 items above 195.
  - "Not shown" or "falsified" are both possible. On hard, the seeds already spread from 152 to 197, and the comparator on medium
    is stronger relative to its difficulty.
- **W-other with fallback:** near or below the comparator.

## 8. Cost, GPU and HARD_END

- **GPU:** the RTX 3070, booked by the coordinator.
- **A1 measured** on the RTX 3070 (RESULT_Z18V §6), per seed:
  - vocab on 693 items: 20.8k / 33.3k / 25.4k s;
  - W reader: 1.2k / 7.2k / 4.3k s;
  - W-other reader: 12.7k / 18.6k / ≥ 45.2k s (cut).
  - 92.6 % of that slot was out-of-memory cascades.
- **Scaled to 500 medium items** (Schätzung; the runaway rate on medium is unknown):
  - vocab about 15–24k s per seed;
  - W about 1–5k s per seed;
  - W-other about 9–33k s per seed;
  - preflight about 1.2 h;
  - **total about 23–55 h.**
- **HARD_END:** slot start + 72 h. Under the user's rule there is no time cap. HARD_END only bounds a hung or exploding run, and
  its consequence is §4 alone.

## 9. Code and pins

- **Code commit** `36e0f30f` on branch z18. The z18fb tests and every other Z18 test pass: 321 tests, ~/Dev/venvs/z18b.

| file | sha256 |
|---|---|
| `z18fb_data.py` | a5125d3ae7a0b0b17fc7608e12765f039b3e91b48a6f6338a759a440e1ace38d |
| `z18fb_score.py` | 04ae368503435754e794d728f91ce29d253d78edb87c5c0c22df6b43bbfb478d |
| `z18fb_slot.py` | c05aac4e2c14aebc3d6e0968c37df89528792658e89c0c84125a25c0abb901d0 |
| `test_z18fb_data.py` | 8a48cb2ba0532bdeb96504c90a0661db0566da06f919426cb0de8b370b035da8 |
| `test_z18fb_score.py` | fa302d18be91ba09f823361ee8a358ed66e25bbc153e446cf6ef98747536a543 |
| `test_z18fb_slot.py` | 046e57305660f844681300cdd0c82c1efcb39ba47284ac29fcbfedc52f0ba29f |

- **Build** (`z18fb_data.py build`; rebuilt once from the committed code into a scratch directory, with byte-identical results):

| file | sha256 |
|---|---|
| `v_items_medium.jsonl` | 7604a852f63d9b663260195a05925ed986269ba3b80c4cee1eb2889c16d54151 |
| `fb_report.json` | f3e44cd33329d132a6323271b0b19601e2545da92d81065d38544a0b9f966f2a |

- **Kit manifest:** `KIT_Z18FB.sha256` (in this directory), sha256
  `590e370155e84bb1148b1514f35f5b5ec170dd677f76527d19f2bcba59ae4189`.
  - It has 20 files: 7 code files (the slot and inference code), `items/v_items_medium.jsonl`, and 12 adapter files.
  - It was computed from the sources by `z18fb_slot.py manifest` without copying. The kit is assembled with
    `z18fb_slot.py kit` only for the slot, and the slot's `check_pins` refuses to start on any difference.
  - The adapters are the Amendment 1 kit's (manifest sha256 f10b0ca8…):
    - V s1 / s2 / s3: c584b755…, 67939e14…, f095bb59…
    - B s1 / s2 / s3: 44b1f6ff…, f15f8e74…, 522b0b7f…
- **Frozen baseline outputs** (Z18 R1.7 on all benches, keyed by sentence text; the gate checks these hashes):

| file | sha256 |
|---|---|
| `main/rerun/final/fol_R1.7_s1.jsonl` | 422e8c4fee322da6298b2e9b3c2a06ee520dc340954afffc61032bc253eecf5c |
| `main/rerun/final/fol_R1.7_s2.jsonl` | 3245d82a8f3fff61734384b88746727fdd0c76ae39dec8ba1a25be3c44cedda0 |
| `main/rerun/final/fol_R1.7_s3.jsonl` | daaec4308ebfefb8403f43dbe42d942034402c24bbc45f68f7ebe357809d1e17 |

- **Items and gold used by the scorer:**
  - `kit/items/items_medium.jsonl`: 2d2ae00f17cace8d1895d895a6e752789d50269926d545911dc8442843ab1397
  - `step3/gold_medium.jsonl`: bf93b7a8077dc95de828d383aac1b5fa5560ba645afc396bb218fb378b91ceb3
- **Reused frozen code:**
  - `z18v_infer_a1.py`, `z18v_items.py`, `z18_fol`, `z18_score`, `z18inv_score`;
  - from `z18v_score`: `score_written`;
  - from `z18v_step1`: `fallback` and `arm_block`;
  - from `z18v_gate_a1`: `lstar`, `touched` and `oom_class`.

## 10. Process

1. The coordinator checks this freeze and the pins.
2. The coordinator books a GPU slot. There is no smoke test.
3. The kit is assembled, and its pins are checked against `KIT_Z18FB.sha256`.
4. The slot runs.
5. The output hashes go to the coordinator.
6. The coordinator unseals the outputs.
7. I run `z18fb_score.py gate`, then `z18fb_score.py score`.
8. The coordinator recounts.
9. RESULT, then the paper.

There is no push without the user's yes.

## 11. The coordinator's conditions (19:34:37Z) and where each is met

| # | condition | where |
|---|---|---|
| 1 | scope wording: a new-difficulty confirmation of a rule chosen post hoc on hard; SUPPORTED says nothing about hard | §1 |
| 2 | declare what I have already seen on medium, and any per-item exposure; W/V medium outputs do not exist | §2 |
| 3 | pin the three R1.7 output files by sha256; the comparator is the median run s2 = 195; the gate checks the hashes | §5, §9, §4 item 2 |
| 4 | before the freeze, count by code the overlap of B's and K's training sentences with medium (also R1.7 and V here) | §2 table |
| 5 | state the expected gap and a minimum effect, or explicitly none | §5 (none), §7 |
| 6 | keep the one gate list; a missing or partial W-other file is reported with its row count and never used | §4 |
| 7 | HARD_END start + 72 h; name the GPU and the expected hours | §8 |

## 12. Amendment 1 (proposed 2026-12-21T09:25Z, after unseal and the first gate run; not applied to slot data until the coordinator approves)

**What happened.** The coordinator unsealed the outputs at 2026-12-21T09:22Z. The first `z18fb_score.py gate` run used the frozen
scorer (04ae3685…) and returned NOT TESTABLE. Its reasons were "seed 1/2/3: vocab V output is partial". Its output is kept as the record:
`gate.json`, sha256 f82088f4…b7a9.

**Cause.** This is a defect in the scorer, not in the data. Each vocab V file has 500 rows. The gate counted 500 keys as missing and 500 as unexpected.
- The medium item ids are integers (0..499), and the vocab rows carry the same integers as their keys.
- `completeness` compares `str(key)` with the set of testable ids, which holds integers. The two sets therefore never meet.
- The same mismatch silences the OOM check. `z18v_gate_a1.touched` derives the item id with `item_of`, which returns a string, and
  then skips every row whose id is not in the set of integers. As a result, `gate_infra_items` was 0 by construction, for vocab V and
  for the W reader.
- The tests did not catch this because their synthetic items had string ids ("m0").

**Fix.**
- The fix is one line in `gate()`: `testable = {str(i) for i in testable}`, so both sides are compared as strings.
- Nothing else changes: the gate conditions, the thresholds, `MAX_INFRA`, the verdict rule and the routing stay the same.
- Outside `gate()`, every id comparison in `score()` is integer against integer and is unaffected.

**Tests.**
- Every scorer test now runs twice, with string ids and with integer ids.
- Before the fix, 9 of the integer-id variants failed, among them the infrastructure boundary (5 items stay TESTABLE, 6 items become NOT TESTABLE).
- After the fix, the scorer tests pass 37/37 and the whole Z18 suite passes 337/337.

**Amended hashes:**
- `z18fb_score.py`: b959e5bb15f99d116a2b7f967a2338360870ee966a92e7ebfc36e8faadfb4d19
- `test_z18fb_score.py`: 5f0c96f9cde56c8bebd07a2b1bc7b6969bc57846d12e1b565f3d3e037e7dfe51

**What I have seen of the slot data before this amendment:**
- the gate's counts (row and key counts, OOM class counts that were 0 because of the defect);
- the L\* preflight (37928, threshold 34135.2);
- the W item file row counts (493, 498 and 497 items with a written inventory).

I have seen no accuracy, no verdict and no reader line. `score` has not been run.

**Decision rule.** The coordinator decides whether amendment 1 applies. If it applies, I rerun `gate` with the amended scorer, and then
`score` only if the gate says TESTABLE. If it does not apply, the frozen result stands as NOT TESTABLE.
