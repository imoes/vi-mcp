# DRAFT for docs/FINETUNING_PAPER.md in vi-mcp-router — §5.50, one Open-points line, two references

For the coordinator's check. Not inserted anywhere yet. Every number is from research/z18/RESULT_Z18.md (this branch); prereg
PREREG_Z18.md (8e704c31), Amendment 1 (7285a828). Insert §5.50 after §5.49 and before "## 6 Open points"; the Open-points line as
a new last item of §6; the references as 126 and 127 after 125.

---

### 5.50 Z18 — a ≤ 1.7B reader that writes logic sentence by sentence, with clingo deciding, against a fine-tuned 4B translator (pre-registered; scored 14.12.2026)

**Question.** Thatikonda et al. fine-tune Qwen3-4B to translate a whole problem into first-order logic for Prover9 and report
64.40 % on ProntoQA, 43.00 % on ProverQA-hard and 40.39 % on FOLIO [122, Table 2]. Can a reader of at most 1.7B parameters, trained
to write **one formula per sentence**, beat these numbers on the same test files when clingo decides the label? **Hypothesis**
(stated so that it can fail): reading is the hard part, and a small model that reads one short sentence at a time does it well
enough for the solver to do the rest.

**Design** (PREREG_Z18, frozen in vi-mcp-z18 8e704c31; Amendment 1, 7285a828, before scoring).
- **Arms**, LoRA r16, bf16, three seeds each, trained only on the 4B's two sources (ProofWriter OWA depth-5 train, FOLIO train):
  - **R1.7** and **R0.6**: Qwen3-1.7B and Qwen3-0.6B write one Unicode FOL formula per sentence; code grounds the formulas and
    clingo 5.8.3 decides True / False / Uncertain by two finite-model questions (§6 of the prereg).
  - **E1.7**: the end-to-end control, the same base and data, answers with the label only.
- **Gate 0** on CPU before any GPU use, on gold formulas: ProofWriter dev (100 % on gold-decided items), ProverQA's constructions
  against an independent truth-table evaluator (2,000 problems, 100 %), FOLIO consistency (94.7 % ≥ 90 %). All three passed.
- **Goal:** the Wilson 95 % lower bound of R1.7's median seed above the bar on ProntoQA and on ProverQA-hard (343 / 500 and
  237 / 500 needed); FOLIO is secondary. **Qualifier** "clingo not shown" if R1.7 − E1.7 ≤ 0 or McNemar p ≥ 0.05. A **0.6B
  clause**, labelled "weak, in-distribution" in advance: R0.6 above 68.67 % on the ProofWriter test.
- **Amendment 1:** rows that ran out of GPU memory at batch size 1 are rerun at batch size 1 in a fresh process (primary scoring);
  the outputs as they are give the secondary scoring.

**Run.** Two slots on the RTX 3070 (13.12.2026), every step exit 0; R1.7 trained 2,745–2,747 s per seed, R0.6 1,504–1,506 s, E1.7
7,540–7,556 s. 208 rows had run out of memory (R0.6 64 per seed, R1.7 seed 1 16); the rerun reached all 208 before its time limit:
204 ended normally, 3 ran to the length limit, 1 ran out of memory again. The coordinator counted every output first and rescored
both variants byte-identically.

**Result** (RESULT_Z18, vi-mcp-z18; scorer sha256 9854825c…). **FALSIFIED**: R1.7 beats neither bar. Primary and secondary
scoring give the same decision and the same median-seed numbers.

| benchmark | bar [122] | needed | R1.7 median seed | E1.7 median seed | clingo not shown |
|---|---|---|---|---|---|
| ProntoQA | 64.40 % | 343 / 500 | **45 / 500** (9.0 %) | 342 / 500 | yes (McNemar b 9, c 306) |
| ProverQA-hard | 43.00 % | 237 / 500 | **156 / 500** (31.2 %) | 239 / 500 | yes (b 32, c 115) |
| FOLIO (secondary) | 40.39 % | 97 / 204 | **76 / 204** (37.3 %) | 157 / 204 | yes (b 18, c 99) |

- The other seeds: R1.7 ProntoQA 23 and 58, ProverQA-hard 156 and 163, FOLIO 79 and 75; R0.6 is in the same range off the
  training distribution (ProntoQA 24–77, ProverQA-hard 130–141, FOLIO 69–77).
- **The 0.6B clause holds, and says little:** 590 / 600 on the ProofWriter test. 2,380 of its 4,495 distinct sentences occur
  verbatim among the reader training sentences, and all six reader runs (two base models, three seeds) write all 4,495 lines
  byte-identically. The ten misses are the classical-versus-forward-chaining class Gate 0 found; ProofWriter's own forward chainer
  scores the same formulas 600 / 600. The clause measures recall of the training language, not reading.
- **Predictions** (prereg §9, before data): R1.7 about 75 % on ProntoQA (55–92) and about 45 % on ProverQA-hard (30–62) did not
  hold; E1.7 near the majority class on ProntoQA (55–65 %) came out at 68.4 %.

**Exploratory, not pre-registered** (counts by code, `z18_explore.py`; it decides nothing).
- **The readers answer "Uncertain"** almost always off the training distribution: on ProntoQA, which has no Uncertain gold label,
  415–476 of 500 in every reader run. Every decided ProntoQA answer is right (R1.7 23/23, 58/58, 45/45).
- **The chain breaks inside, not at the statement.** On ProntoQA 0.97–1.00 of the statement's predicates occur in the context and
  93.5 % of the formulas are quantified implications, yet only 23–77 items connect the facts to the statement through the
  implication graph, and these are exactly the decided ones. About two thirds of the context predicates occur in one formula only,
  against 9 % on ProofWriter. ProverQA-hard and FOLIO break earlier: the statement's predicates are often missing (mean share
  0.36–0.44 and 0.55–0.65).
- **The names.** Twenty broken ProntoQA items of R1.7's median seed, drawn with a fixed seed after the categories were committed,
  were classified by code: 192 name deviations in 129 of 368 lines — plural or spelling variants 131 (all 20 items), a different
  real English word 55 (18 items), the category written as a constant 2, other 4. "Dumpuses are opaque." becomes `dumpuse(x)`,
  "Yumpuses are large." `yump(x)`, "Vumpuses are …" `vampire(x)`. Sentences with a plural subject ("Xs are …") deviate in 122 of
  171 lines, "Each X is …" in 6 of 157; only 21 of the 21,544 reader training sentences have the plural form.
  - The rules were written after the look and checked on the same 20 items, so the counts describe these items and are not an
    independent test of the categories. "Real word" is checked before "spelling", so near-spellings that are English words
    (rompus → rumpus, jompus → jumps) count there; with the order reversed, spelling 165 and real word 21.
- **Correction kept visible.** A first count (a loose stem) concluded that plural and spelling variants were *not* the main form of
  the break. That was wrong: the stem mapped the wrong singular `yumpuse` to itself and the right `yumpus` to `yumpu`, so the commonest
  variant never matched. The look at the 20 items showed it, and the record marks the first statement as corrected.

**What it changes.**
- **In this run, the sentence-by-sentence formulas did not share one name per concept** (exploratory, above). Two explanations fit
  the counts and predict different fixes.
  - (i) Per-sentence translation itself gives no reason for two sentences to agree; a shared inventory would fix that.
    The contrast with §5.47 fits (i) without testing it: there one call per sentence helped the untrained 4B, but the sentences
    were numbered with their names kept verbatim and a fixed set of names (§5.44, §5.47 bounds), so no reader had to coin a name.
  - (ii) Training coverage: only 21 of 21,544 training sentences have the plural-subject form that breaks most often (122 of 171
    lines, against 6 of 157 for "Each X is …"); rewriting "Xs are Y" to "Every X is Y" by code would fix that.
  - The breaks at the statement on ProverQA-hard and FOLIO point beyond (ii).
  - The two candidates in §6 (Open points) are the tests that separate (i) from (ii).
- **Each of the four routes read for this section** (RESEARCH_Z18 §6) shares one vocabulary per problem: Logic-LM [94] and the 4B
  [122] declare the predicates of the whole problem before any formula, and the 4B's ProntoQA number comes from a separate predicate
  stage; CLOVER [126] keeps sentence-level translation but conditions every sentence on declarations made first; LINC [95]
  translates the whole problem in one generation and also leans towards Uncertain (57 % of FOLIO).
- **The end-to-end control is the better use of the same 1.7B here** (ProntoQA 342, FOLIO 157 against 45 and 76).
- **Contamination rule for any follow-up:** these diagnostics steer the next design, so all 500 ProntoQA test items count as
  design-touched. A follow-up must test on freshly generated ProntoQA items (the generator of [127], a new seed) or another split.

**Bounds.**
- This recipe, these models, this run: LoRA r16, three seeds, Qwen3-1.7B and -0.6B, the 4B's two training sources, one solver
  encoding (a finite-model check over the named constants plus fresh ones, not full first-order entailment).
- The comparison is with reported numbers of another pipeline (Prover9, silver training targets, whole-problem translation).
- Batch splits after an out-of-memory error were not logged; only rows that failed at batch size 1 are visible.
- The name analysis is exploratory and covers 20 items of one run; its categories were fixed before, its rules after the look.

---

**New line for "## 6 Open points"** (as the last item, with the next number):

N. **Shared names for a per-sentence reader** (§5.50) — two candidates, no claim yet, which separate its explanations (i) and (ii):
   an inventory-conditioned reader (the predicate list of the whole problem first, then each sentence with that list in the prompt
   and the names enforced by constrained decoding) tests (i); a code-only rewrite of "Xs are Y" to "Every X is Y" before reading
   tests (ii). Any ProntoQA test needs freshly generated items.

---

**New references** (after 125):

126. Ryu et al. Divide and Translate: Compositional First-Order Logic Translation and Verification for Complex Logical Reasoning.
     https://arxiv.org/abs/2410.08047 *(arXiv HTML read by a subagent on 14.12.2026: §2, §3.2–3.3; the rest via a model summary)*
127. Saparov, He. Language Models Are Greedy Reasoners: A Systematic Formal Analysis of Chain-of-Thought (ProntoQA). https://arxiv.org/abs/2210.01240 *(cited for the generator only; not reread on 14.12.2026)*

Existing references used: [94] Logic-LM, [95] LINC, [122] Thatikonda et al. The 14.12. reading of [94], [95] and [122] (prompt
files, §4.1–4.2 of [122], LINC §3, §5.2) is in research/z18/RESEARCH_Z18.md §6; the reference notes of [94], [95], [122] may get
"re-read 14.12.2026 for §5.50" if the paper keeper wants it.
