# Z18 research: the external bar, the benchmarks and their data (13.12.2026)

Written after 11:05:25Z (date -u). Goal Z18: GOALS.md at 315ac2ca; report docs/RESEARCH_NEW_GOALS_2026-12-13.de.md, candidate 1.

**How the sources were read.** Web pages were read through a fetch agent that returns verbatim quotes. Each source gives its
reading depth: what was read verbatim, and what came only as a model summary. Summaries are marked and not relied on for a number.
The data files were cloned or downloaded and inspected **by metadata only** (§4).

## 1. The external bar: arXiv 2601.09446

**Source.** "Improving Symbolic Translation of Language Models for Logical Reasoning", Thatikonda, Han, Buntine, Shareghi. Only v1
exists, dated 14.01.2026; NeusymBridge workshop @ AAAI 2026; CC BY 4.0.

**Reading depth.**
- Verbatim: the abs page and the full v1 HTML (§1 to §7, Limitations, Appendices A to G, in two fetches).
- Not read: the PDF (not readable as text) and the code repository. The repository link in the paper,
  github.com/RamyaKeerthy/ProofFOL, returns HTTP 404.

**What the 4B is.** It is **not an end-to-end model.** A fine-tuned model translates the problem into first-order logic (FOL), and
the prover Prover9 derives the label. The assignment's word "end-to-end" is therefore corrected in the draft.

**Table 2** (§4.1). Cells are ExcRate / Acc in %. ExcRate is "the percentage of valid FOL statements that successfully parse
through the tool" (§5).
- "ICL denotes in-context learning (5-shots)".
- "SFT+ denotes SFT on symbolic ProofWriter and FOLIO combined".
- "Increment" means incremental inference on top of SFT+.

| set | setting | Gemma-3-4B | Phi-4-mini | Qwen-2.5-3B | **Qwen-3-4B** |
|---|---|---|---|---|---|
| ProofWriter | ICL | 74.50/58.33 | 87.00/68.67 | 36.67/25.50 | 42.67/35.50 |
| ProofWriter | SFT+ | 98.83/96.83 | 100/97.83 | 96.83/93.33 | 95.00/92.83 |
| ProofWriter | Increment | 98.50/96.50 | 100/97.83 | 96.50/93.00 | 96.50/94.17 |
| FOLIO | ICL | 58.13/33.00 | 45.32/28.08 | 27.59/19.21 | 6.40/3.45 |
| FOLIO | SFT+ | 66.00/36.95 | 61.08/38.92 | 57.63/30.05 | 60.10/**40.39** |
| FOLIO | Increment | 69.95/40.89 | 62.07/38.92 | 55.17/30.54 | 58.13/38.42 |
| ProntoQA | ICL | 5.60/0.80 | 6.40/2.60 | 4.40/0.40 | 2.80/1.20 |
| ProntoQA | SFT+ | 51.80/23.20 | 44.60/30.60 | 55.60/21.60 | 62.20/51.60 |
| ProntoQA | Increment | 50.80/23.60 | 52.40/34.80 | 54.40/19.20 | 80.60/**64.40** |
| ProverQA | ICL | 28.40/9.40 | 48.40/18.20 | 7.60/3.00 | 0.00/0.00 |
| ProverQA | SFT+ | 65.80/33.60 | 42.20/24.40 | 50.40/22.20 | 64.80/40.80 |
| ProverQA | Increment | 69.40/35.60 | 53.40/31.00 | 50.20/20.20 | 70.40/**43.00** |

The report's bar of 64.4 / 43.0 / 40.39 is confirmed: these are Qwen-3-4B's best accuracies (ProntoQA and ProverQA with Increment,
FOLIO with SFT+).
- As counts: 322 of 500, 215 of 500, and 82 of 203 (82/203 = 40.394 %; 82/204 would be 40.196 %).
- Gemma-3-4B Increment has FOLIO 40.89, slightly higher. The bar names Qwen-3-4B as the report did; the draft says so.

**Evaluation sets** (§5).
- "we use the test set provided by pan2023logic, consisting of 600 and 500 records" (ProofWriter, ProntoQA); "ProntoQA is a
  test-only benchmark".
- ProverQA: "we used 500 records of the 'hard' subset of the test set".
- FOLIO: "we used 203 development records for test". The public validation file has 204 records, and **which one was dropped is
  not stated.**

**Metric.**
- Labels: "True, False, or Uncertain" (§3.1).
- Failures are not said explicitly to count as wrong. But Acc ≤ ExcRate in every cell, which is consistent with unparsed
  outputs counting as wrong (Hypothese).
- How the two-way ProntoQA is handled: not found.

**Training data of the 4B.**
- "The train data is 15,000 data points with depth-5 from ProofWriter dataset", with FOL written by GPT-4o (silver).
- The Prover9 filter leaves "10,424 records" (App. B). The training is "on FOL translations from ProofWriter and FOLIO" (§5).
- No ProntoQA or ProverQA data in training, so both are out of distribution for the 4B. **FOLIO is in distribution** (FOLIO train).
- Training: LoRA (rank not stated), 3 epochs, batch 64, lr 1e-4, weight decay 0.01, one A100 (App. F).
- Inference: 8-bit, temperature 0.1, at most 1,000 new tokens.

**Below 2B.** No model under 2B in the paper; the smallest is Qwen2.5-3B.

## 2. Logic-LM's test sets (the source of the 4B's ProntoQA and ProofWriter sets): arXiv 2305.12295

**Reading depth.**
- Verbatim: the HTML up to about character 40,000 (incl. §4 "Datasets"), and the repository README, data listing and LICENSE.
- Summary only: the rest, including App. B and Table 5.

**ProntoQA:** "We use the hardest 5-hop subset for evaluation"; README: "the 5-hop subset of the _fictional characters_ version,
consisting of 500 testing examples".

**ProofWriter:** the open-world (OWA) subset, depth 5. "we randomly sample 600 examples in the test set and ensure a balanced label
distribution".

**FOLIO:** "We use the entire FOLIO test set for evaluation, consisting of 204 examples". This is the public validation split under
another name; see §4.

**Licence:** MIT (Copyright 2023 Liangming Pan).

**Fallback** (from the Z1-F research): "For these un-executable cases, we fall back on using chain-of-thought" (§4.1).

## 3. The benchmarks

**ProntoQA** (Saparov & He, ICLR 2023, arXiv 2210.01240; repo asaparov/prontoqa).
- Reading depth: verbatim §1 to §5.1, README and LICENSE; summary only from §5.4 on.
- Format: context, query ("True or false: …"), chain of thought, label True/False.
- Hops 1, 3 and 5 in the paper. The concept names are fictional ("wumpus").
- Examples are generated; there is no fixed split.
- Licence: Apache-2.0 (code and generator). The paper is under CC BY 4.0.

**ProverQA** (Qi et al., ICLR 2025, arXiv 2502.06563; github opendatalab/ProverGen; HF opendatalab/ProverQA).
- Reading depth: verbatim §3.3 and the README; App. D to F and the HF card body only as summary, later read locally (§4).
- Verbatim: "easy (1-2 steps), medium (3-5 steps), and hard (6-9 steps)"; the hard set also has "more diverse reasoning
  directions". Each problem has "two types of distractions".
- Size: 1,500 = 500 per level, in the split named "dev"; the 4B paper calls it the test set.
- Labels: True / False / Uncertain.
- Training set: 5,000 instances made by **the same generator** (provergen-5000.json).
- **Licence: none named.** The card says "Dataset sources comply with public repository licenses (MIT for names, WordNet for
  keywords)"; no LICENSE file is in the repository or on HF.

**FOLIO** (Han et al., arXiv 2209.00840; github Yale-LILY/FOLIO; HF yale-nlp/FOLIO).
- Reading depth: verbatim §1 to §5.1, README and LICENSE; HF page only partly (licence and gating text).
- Verbatim: "1,001/203/226 examples" for train, validation and test. The public files have 1,004 train and 204 validation records
  (§4). The test set is unreleased ("the unreleased test set").
- Labels: True / False / Unknown in the paper and in the train file. The validation file and Logic-LM say "Uncertain".
- Licence: GitHub v0.0 is CC BY-SA 4.0. The HF release is tagged MIT and **gated** (conditions must be accepted), and it is an
  improved version. **The draft uses the GitHub v0.0 files, not the gated HF version.**

**ProofWriter** (Tafjord, Dalvi, Clark, Findings of ACL 2021, arXiv 2012.13048; zip from the AllenAI S3 bucket, V2020.12.3).
- Reading depth: the arXiv abstract page and the zip's README (read locally).
- OWA: "negative rule conditions treated as hard negation, rather than negation-as-failure".
- Each fact and rule has a **formal "representation"**, e.g. `("cow" "needs" "dog" "+")` and
  `((("something" "is" "big" "+")) -> ("something" "chases" "dog" "+"))`. So gold reader targets can be built **by code**.
- **Licence: not named in the README.** The dataset page redirects straight to the zip.

## 4. Local copies (metadata only; no question text read)

Under `~/Dev/data/z18/src/` (data directory, not in the repository):

| source | commit or file | licence |
|---|---|---|
| Logic-LLM | git d29f1e5e7203e8826cb9c41ba3003e43dc0b9d34 | MIT |
| FOLIO | git 5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d | CC BY-SA 4.0 |
| prontoqa | git 0a6412b6fddf46324a1cb96e066dd7b3d89b87d6 | Apache-2.0 |
| ProverGen | git 1d8abd227912cee0b24819eb373ceba80979cb49 | none named |
| ProverQA (HF) | git e2561beed450272690da658d21ae667570dbbafc | none named |
| ProofWriter | proofwriter-dataset-V2020.12.3.zip bbc56949…fd1fc26 | not named |

**What was looked at** (between 11:02:28Z and 11:05:25Z by date -u, `z18_census.py` → data_census.jsonl): record count, field names, label counts, the sha256 of
each file, and the distinct answer-option lists. **No question, context or FOL text of a test file was printed.**
- Answer options: ProntoQA A True / B False. ProverQA and FOLIO A True / B False / C Uncertain. ProofWriter A True / B False /
  C Unknown.
- Label counts of the test files are therefore known: ProntoQA 258 A / 242 B; ProverQA-hard 143 / 183 / 174; FOLIO 72 / 63 / 69.
  This is disclosed. They are not used for any design choice except the majority-class baselines in the draft.
- The Logic-LM FOLIO dev file and the GitHub v0.0 validation file both have 204 records with the same label counts (72 / 63 / 69).
  They have different fields: only v0.0 has `premises-FOL` and `conclusion-FOL`.
- The ProverQA test files carry gold FOL (`nl2fol`, `conclusion_fol`). The scorer and the reader never read these fields.

**Training data counted** (train files only, text allowed):
- ProofWriter OWA depth-5 train: 3,322 theories, 19,760 unique fact and rule sentences, and 69,810 questions (True 19,932,
  False 19,932, Unknown 29,946).
- FOLIO v0.0 train: 1,004 examples, 340 stories, 1,656 unique premises.

## 5. Consequences for the design (taken into the draft)

1. **The bar is a translator plus prover.** Our arm differs in model size, in reading one sentence per call, in gold targets (ours)
   against silver ones (theirs), and in the solver (clingo instead of Prover9). The draft names every one of these differences.
2. **Training data for a fair comparison: the 4B's two sources only,** ProofWriter and FOLIO train. No ProverQA train (same
   generator as the test), no ProntoQA generator, nothing from a test file.
3. **Test sets: exactly the 4B's files.** ProntoQA is Logic-LM's 500 (5-hop fictional). ProverQA-hard is all 500 of dev/hard.json.
   FOLIO is the 204 v0.0 validation records; the 4B used 203, and that is a named ambiguity of one question.
4. **Unknown/Uncertain need an open-world encoding.** clingo works under a closed world. For each question the draft guesses the
   truth value of every ground atom over the named constants (a choice rule), adds the premises as constraints, and asks two
   questions: is there a model with the conclusion false, and is there one with it true?
   - True if none has it false; False if none has it true; Uncertain if both exist.
   - Over the named constants plus fresh ones for existentials, this is a finite-model check, not full FOL entailment. That limit
     is named, and its agreement with the gold labels is measured on gold FOL from the training data before any GPU use (oracle gate).
5. **No public result below 2B was found** (report, 13.12.2026). Not re-searched here.

## 6. After the result (2026-12-14): how the published translators keep names consistent

Why: RESULT_Z18.md §5.4 (exploratory) shows that the per-sentence readers' formulas do not connect off-distribution: on ProntoQA
the statement's predicates are in the context, but about two thirds of the context predicates occur in only one formula, against
9 % on T-PW. Question for the primary sources: how do Logic-LM, LINC and the 4B paper keep predicate names consistent across
sentences? Read on 2026-12-14 (after 00:57Z, date -u) by four web-fetch subagents from the arXiv HTML versions and the GitHub
prompt files; the PDFs came back as binary. Claims marked [summary] come from a model summary of a cut page, not from verbatim
text, and are not checked.

**arXiv 2601.09446 (the bar; Thatikonda, Han, Buntine, Shareghi; https://arxiv.org/html/2601.09446, v1).**
- Whole problem, not per sentence. §4.1: "Translating natural language into FOL, however, requires capturing formal semantics at
  the passage level rather than the sentence level." Following Logic-LM, "we first generate the set of predicates and then derive
  the corresponding FOL statements for each sentence."
- A predicate list is declared first, "to ensure semantic consistency" (§4.1). Output format (App. C, Fig. 8): `Predicates:` with
  one `Name(x);` per line, then `Premise_First-order:` lines of the form `formula ::: sentence`, then `Conclusion_First-order:`.
- Training target (§4.1): X = S ‖ P ‖ FOL(S), i.e. problem, predicate list, formulas; loss over the whole input (§5, App. F).
- The 64.40 % on ProntoQA (our bar) is the **Incremental** inference (§4.2): stage 1 generates the predicate list P̂ from the
  problem, stage 2 generates FOL(S) conditioned on S and P̂. Table 2: Qwen3-4B Incremental ExcRate 80.60, Acc 64.40 on ProntoQA.
- An optional verifier (Gemma-3-4B-Instruct, 3-shot) checks only the predicate list: validity and arity (§4.2, App. E).
- No lexicon or name normaliser. Name consistency is measured as predicate coverage and usage against references (§6.2, Table 3).
- Their error analysis names arity and type errors on ProntoQA, attributed to "fictional abstractions such as 'jumpus'" (§6.1).
- Code link in the paper (github.com/RamyaKeerthy/ProofFOL) returned 404 on 2026-12-14.

**Logic-LM (Pan et al., arXiv 2305.12295, EMNLP Findings 2023; prompts from github.com/teacherpeterpan/Logic-LLM).**
- One prompt per problem: the template ends in `Problem: [[PROBLEM]] Question: [[QUESTION]]` (models/prompts/ProntoQA.txt,
  FOLIO.txt); the code that fills it was not read, so "one call" is inferred from the template.
- Predicates declared first: ProntoQA.txt instructs "1) define all the predicates in the problem 2) parse the problem into logic
  rules based on the defined predicates 3) write all the facts … 4) parse the question". FOLIO.txt has `Predicates:` before
  `Premises:`. Constants are not declared.
- No lexicon or normalisation; a self-refinement loop repairs solver errors (§3.3; README `--maximum_rounds 3`), not names.
- Telling detail: the ProntoQA demonstration itself declares `Wumpus($x, bool)` and then writes a rule with `Wumpuses($x, True)`.
  Nothing checks names.

**LINC (Olausson et al., arXiv 2310.15164, EMNLP 2023).**
- One generation per problem: premises in `<PREMISES>`, the conclusion in `<CONCLUSION>`, the model writes `TEXT:`/`FOL:` pairs in
  one `<EVALUATE>` block (App. D; the D.4 detail is [summary]).
- No predicate list, lexicon or normalisation. K = 10 samples; samples that do not compile are dropped, the rest vote (§3).
- Error classes (§5.1): L1 implicit information missing, L2 information lost by the choice of representation, L3 syntax errors
  (38 % StarCoderPlus, 24 % GPT-3.5, 13 % GPT-4; most often one symbol with several arities), L4 translation mistakes [summary].
  Name inconsistency is not a class of its own; App. E.4 [summary] shows `NotLiveAtHome` beside `-LiveAtHome`.
- LINC predicts Uncertain on 57 % of FOLIO items, with precision 93 % and recall 60 % on True/False (§5.2): the same direction as
  our readers, much milder.

**Sentence-level translators.**
- LogicLLaMA (Yang et al., arXiv 2305.15541): LLaMA-7B, sentence-level NL→FOL pairs, no cross-sentence mechanism; evaluated per
  sentence by logical equivalence, not by problem accuracy.
- CLOVER (Ryu et al., arXiv 2410.08047): per-sentence translation **against a shared theory** T̂ of declared sorts and functions
  generated first for the whole problem (§2: "we first generate a theory T̂ … and then generate T̂-satisfiable formula φ̂_k for
  each sentence"), with SAT-based verification; gpt-4o. Removing compositional translation costs 7.3 / 14.6 points on
  AR-LSAT / ZebraLogic [summary].
- SatLM (Ye et al., arXiv 2305.09656): declarations at the top of one generated program; consistency follows from the single
  program; no isolated effect reported.

**What this means for Z18.** Every published route that works on these benchmarks shares one vocabulary per problem: Logic-LM and
the 4B declare the predicates first, the 4B's best ProntoQA number comes from a separate predicate stage, and CLOVER keeps
per-sentence translation but conditions every sentence on a shared declaration. Our readers translate each sentence with no
knowledge of the others. RESEARCH §5.1 already named "reading one sentence per call" as a difference from the bar; the prereg
chose it on purpose (short outputs for a small model, one call per distinct sentence). The result and §5.4 make it the most
likely cause of the failure (Hypothese until tested).

**Improvement proposal (one, not yet a prereg): an inventory-conditioned per-sentence reader with names forced by code.**
1. **Stage 1, inventory:** the reader first writes the predicate list of the whole problem (name and arity per line), as in the
   4B's Incremental stage 1. Training targets come by code from the gold formulas of the same ProofWriter and FOLIO training
   problems: collect the canonical predicates of all lines of a problem.
2. **Stage 2, per sentence with the inventory in the prompt:** each sentence is translated as now, but the prompt carries the
   inventory (CLOVER's shared theory, in our notation). Training pairs: the existing per-sentence pairs with their problem's
   inventory prepended. Outputs stay short, so the small-model advantage of per-sentence decoding is kept.
3. **Names forced by code, not by the model:** decoding of stage 2 is constrained so that every predicate token is a name of the
   inventory with its arity (a grammar or prefix constraint on generation); a fixed rule rejects any line with a name outside the
   inventory. Identity of names is then a property of the decoder, not a hope (rule "Code statt KI").
4. **What it would test, and how it could fail:** connectivity (§5.4) should rise towards the T-PW level on ProntoQA; if it does
   and accuracy does not, the break is elsewhere (wrong rule direction, polarity). Stage 1 is a new failure point: a wrong
   inventory forces wrong names everywhere, so the inventory is counted separately (coverage/usage against the gold inventory, as
   in the 4B's Table 3, on training-side dev data only).
5. **First check (needs a GPU slot and a prereg; not booked):** ProntoQA's test file has no gold formulas, so an oracle inventory
   cannot be built for it. The first check runs on held-out training-side problems (ProofWriter dev, FOLIO train stories not used
   in training): does inventory conditioning keep T-PW at 600 / 600, and does it raise connectivity (§5.4 measure) on FOLIO-side
   items? Any test of ProntoQA must use freshly generated items (RESULT §5.5: the 500 are design-touched).
