# Z18 step 2 PREREG (DRAFT, not frozen): does the inconsistency fallback beat the baseline on fresh items?

Status: **DRAFT for the coordinator's check. Nothing runs before the freeze, the coordinator's check and a GPU slot.**
One decision is open and must be made before the freeze: the item source (§2). Everything else is written for both options.

## 1. Why

- Z18V (RESULT_Z18V, FALSIFIED) and step 1 (exploratory, post hoc, recounted by the coordinator; `z18v_step1.json` 973e4568,
  `z18v_step1b.json` f84bcd21):
  - V's written vocabulary makes the B reader's theory **inconsistent** on 171–183 of 500 ProverQA-hard items per seed.
  - On the remaining items, W is ahead of the baseline. For W s2: 135 right against 105 on the 329 items that are not routed.
  - The rule "W's answer unless W's theory is inconsistent, then the baseline's answer" gave 197 / 186 / 152 against 156.
    W-other under the same rule gave 135 / 145, below the baseline.
  - **That rule was chosen after seeing the data.** This prereg tests it on items no Z18 model has read.
- Step 1b found no general "merge" cause beyond 2-sentence cores. So the step tested here is the **routing rule**, not a new
  writer.
- **Prior evidence:**
  - SatLM (arXiv 2305.09656, §3.2, Table 5) uses an unsatisfiable solver result to abstain.
  - Its UNSAT rates: 2.4 % on GSM-Sys, 1.5 % on GSM and 15.5 % on Clutrr.
  - No source we read tests a fallback to a second reader (research note VI insight:45b4e693).

## 2. Items (OPEN DECISION for the coordinator)

| option | source | count | fresh? | difficulty | baseline |
|---|---|---|---|---|---|
| **A** | ProverQA dev `medium.json` (sha 05321039…, pinned in z18_data.PINS) | 500 | never read by V, B or W, and no Z18 model trained on it. **But it was a Z18 test set for the baseline** (RESULT_Z18: R1.7 193 / 195 / 199) | 3–5 steps (README) | reused unchanged: R1.7 s1–s3 outputs of Z18 |
| **B** | ProverQA train `provergen-5000.json` (same generator as the test sets; excluded from all Z18 training, PREREG_Z18.md §4) | a seeded sample of N (proposal N = 500), drawn by code | never used in Z18 at all | unknown: the file has no level field and no FOL (PREREG_Z18.md §5 note) | **new** R1.7 inference, 3 seeds |
| C | newly generated hard items (ProverGen) | — | fresh | 6–9 steps | — **not feasible:** needs Prover9 (declined, PREREG_Z18.md §11) and a generator LLM |

- **My recommendation is A**, with its defect named.
  - A keeps the ProverQA format and its per-sentence gold FOL, so the descriptive core counts can be repeated.
  - It needs no new baseline inference, because the R1.7 outputs on medium are frozen.
  - What makes A fresh for this question: the fallback's outcome needs W on these items, and W has never been run on them.
  - **Defect:** medium is not hard (3–5 steps). And the baseline's medium numbers are known to me (RESULT_Z18 lines 91–93).
- B is fresh in every sense, but its difficulty is unknown. Its items must be split into context sentences, question and label
  from free text by code; that parser is new code and a new risk. It also adds three baseline runs.
- Whichever source is chosen, **no item text is read by a person or an AI session before the outputs are scored.** Format checks
  read keys and counts only. This is the blind-set rule.

## 3. Arms and inference (no training)

| arm | vocabulary | reader | inference |
|---|---|---|---|
| W | written by V (`V_s<i>`, frozen Z18V adapters) for the item | B reader of the same seed (`B_s<i>`, frozen) | V vocab + reader |
| W-other (control) | V's vocabulary for the item's frozen partner (seeded derangement, SHUFFLE_SEED 1818, as in Z18V) | as W | reader |
| baseline | none | Z18 R1.7 (frozen) | A: reused; B: new |

- **Inference code:** `z18v_infer_a1.py`, unchanged (sha 36782933…).
  - batch 8;
  - out-of-memory recovery outside the except block;
  - an L\* preflight;
  - greedy decoding, thinking off, bf16, no token cap (user rule).
- **Batch size is fixed at 8.** Step 1's post-hoc count showed that greedy output depends on the batch size (RESULT_Z18V §5).
- **Order in the slot:** L\* preflight → vocab V s1, s2, s3 → per seed: items, W reader, W-other reader. For B, the R1.7 baseline
  runs first, per seed.

## 4. The one gate list (applied before the verdict; nothing else gates)

The result is **NOT TESTABLE** if, and only if, one of these holds:
1. the L\* preflight output is missing;
2. any of these files is missing for any seed: V vocab, W reader, or baseline reader (B only; for A the frozen baseline files must
   match their pinned hashes);
3. on any seed, more than 5 test items (1 %) are touched by an `infra` row (batch-1 OOM below 0.9·L\*) in V vocab ∪ W reader
   ∪ baseline reader (B only).

**What a missing control file does:** a missing or partial W-other file never changes the verdict. It is reported as "missing" with
its reason, and the W-other comparison for that seed is named missing. **HARD_END changes nothing in this list.** A step cut at
HARD_END is a missing file, and only the list above decides what a missing file means. No other section restates this.

## 5. Primary contrast and verdict

- **Fallback rule** (as in step 1, frozen here): per item and seed, W's answer, unless the frozen solver's failure for W is
  `inconsistent`; then the baseline's answer on that item. All other W failures stay wrong. Correct means the answer equals gold.
- **Baseline comparator:** the baseline's deciding run, i.e. the median-accuracy seed of R1.7 on these items
  (`z18_score.median_seed`). For A that is the frozen medium run, s2.
- **Deciding seed of the fallback, fixed now:** the median of the three fallback accuracies (`z18_score.median_seed`, ties by seed
  number). The baseline's answer on routed items is the comparator's own answer.
- **Test:** exact one-sided McNemar test, fallback (deciding seed) against the baseline (deciding run), at **α = 0.05**.
  - On routed items the two arms give the same answer, so the test effectively compares W with the baseline on the items where
    W's theory is consistent. This is stated, not hidden.

| row | condition | verdict |
|---|---|---|
| 1 | a gate condition of §4 holds | NOT TESTABLE |
| 2 | fallback ≤ baseline on the point estimate | FALSIFIED |
| 3 | fallback > baseline, p ≥ 0.05 | NOT SHOWN |
| 4 | else | SUPPORTED |

- **Robustness label** (reported, not part of the verdict): "stable over seeds" if every seed's fallback beats the baseline with
  p < 0.05; otherwise "median only".
- **All three seeds** are reported for every arm, with the routed count and the baseline's correct count on routed items.

## 6. Controls and descriptive counts (never gated, never change the verdict)

- **W-other with the same fallback**, per seed, against the baseline. It shows whether the item-specific vocabulary carries the
  gain, or only the routing does.
- **Oracle upper bound per seed:** right if W or the baseline is right.
- W as scored (no fallback), per seed. Failure classes per arm and seed. The batch-1 OOM counts (long / infra) per file.
- **Option A only, gold-dependent:** the step-1 core classes and the step-1b pair-level share on the deciding seed's inconsistent
  items. This uses the frozen scripts `z18v_step1.py` de2bd807 and `z18v_step1b.py` 83af40e7, parameterised by bench only.

## 7. Expectations (before any data; Schätzung)

- **Routed share:** about a third of the items (ProverQA-hard: 34–37 %). Medium has shorter chains, so perhaps fewer.
- **Fallback minus baseline on the deciding seeds:** my guess is +10 to +40 items. "Not shown" is possible: the hard seeds already
  spread from 152 to 197.
- **W-other with fallback:** near or below the baseline.

## 8. Cost and HARD_END (from the measured A1 cost)

- **A1 measured** on the RTX 3070 (RESULT_Z18V §6), per seed:
  - vocab on 693 items: 20.8k / 33.3k / 25.4k s;
  - W reader: 1.2k / 7.2k / 4.3k s;
  - W-other reader: 12.7k / 18.6k / ≥ 45.2k s (cut).
  - 92.6 % of the slot was out-of-memory cascades. Each batch-1 runaway costs about 51 min, including the batch-dependent cascades.
- **Scaled to 500 items** (A; Schätzung; the runaway rate on medium is unknown):
  - vocab about 15–24k s per seed;
  - W about 1–5k s;
  - W-other about 9–33k s;
  - preflight about 1.2 h;
  - **total about 23–55 h.**
- B adds three baseline runs. Their cost from Z18 (not yet looked up for this draft) must be added before the freeze.
- **HARD_END proposal:** slot start + 72 h for A. Under the user's rule there is no time cap; HARD_END only bounds a hung or
  exploding run, and its consequence is §4 alone.
- **Order rationale:** the verdict files (V, W, baseline) come before W-other in every seed, so HARD_END can only cut a control.

## 9. Code and pins (to be completed at the freeze)

- New code:
  - an items builder for the chosen source, following z18v_data.py (V items) and z18v_items.py (W / W-other items);
  - the scorer `z18fb_score.py`: the gate list of §4 and the verdict table of §5, with tests including the gate boundaries and a
    missing W-other file;
  - for B, the item parser with tests.
- Reused frozen code: `z18v_infer_a1.py`, `z18_fol`, `z18_score`, `z18inv_score`, `z18v_score.score_written`,
  `z18v_step1.fallback`.
- Pins: adapters (V c584b755 / 67939e14 / f095bb59; B and R1.7 as in Z18 B), source file hashes, kit hash.

## 10. Process

Freeze → the coordinator checks the freeze and the kit pins → a GPU slot from the coordinator (no smoke test) → hashes to the
coordinator → unseal by the coordinator → gate, then scorer → the coordinator recounts → RESULT → paper. No push without the
user's yes.
