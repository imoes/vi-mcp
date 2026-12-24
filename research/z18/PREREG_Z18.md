# PREREG Z18: a reader of at most 1.7B writes logic, clingo decides, on ProntoQA, ProverQA-hard and FOLIO (13.12.2026)

**Status: FROZEN with the commit that adds PREREG_Z18.sha256** (revision 2; written after 11:35:47Z, date -u).
- Draft after 11:05:25Z. **Revision 1** after 11:10:24Z, from the coordinator's check of b81079cb (received at 11:09Z by the
  coordinator's own stamp). **Revision 2** from two findings while writing the code, sent to the coordinator and accepted by it
  (its answer is stamped "11:2xZ, time not measured"). The changes are listed in §13.
- **Nothing runs before the coordinator's check of this freeze.** The freeze holds this text, the code, its tests and the data pins
  (PREREG_Z18.sha256).
- **Goal:** Z18, adopted by the user on 13.12.2026 (GOALS.md at 315ac2ca).
- **Sources:** [RESEARCH_Z18.md](RESEARCH_Z18.md), with the reading depth given per source.
- **Release path:** the data are public, so a frozen prereg plus the coordinator's check fall under the framework release
  (≤ 12 h on CPU, 3060 or 3070). GPU slots go through the coordinator only.

## 1. Question

Do Qwen3 models of 0.6B and 1.7B parameters, fine-tuned only to translate one sentence at a time into first-order logic (FOL),
beat the fine-tuned Qwen3-4B of arXiv 2601.09446 when clingo derives the answer? The three benchmarks are ProntoQA (5-hop,
fictional), ProverQA-hard and FOLIO.

**Correction to the assignment's wording.** The 4B bar is **not an end-to-end model**. It is a FOL translator, fine-tuned on
ProofWriter and FOLIO, with the prover Prover9 behind it (RESEARCH §1). The end-to-end model in this draft is our own same-size
control (§5, arm E).

**Why the "small model first" rule does not apply** (the coordinator's ruling, revision 1). That rule is for training-method
hypotheses. Z18 measures a fixed recipe against an external Qwen bar, on English text that a from-scratch small model cannot read.

## 2. The external bar (Qwen-3-4B row of Table 2, arXiv 2601.09446 v1)

| benchmark | n (theirs) | bar (accuracy) | as a count | their setting | in their training distribution? |
|---|---|---|---|---|---|
| ProntoQA | 500 | **64.40 %** | 322 / 500 | SFT+ with incremental inference | no |
| ProverQA-hard | 500 | **43.00 %** | 215 / 500 | SFT+ with incremental inference | no |
| FOLIO | 203 | **40.39 %** | 82 / 203 | SFT+ | **yes** (FOLIO train) |

- Without incremental inference, Qwen-3-4B has ProntoQA 51.6 and ProverQA 40.8.
- On FOLIO, Gemma-3-4B Increment has 40.89, which is higher. The bar is Qwen-3-4B's row, as the goal names it.
- The 4B's numbers are single runs and come without an interval.

**For scale, the majority class** (from the label counts, RESEARCH §4):
- ProntoQA 258 / 500 = 51.6 %;
- ProverQA-hard 183 / 500 = 36.6 %;
- FOLIO 72 / 204 = 35.3 %.

## 3. Test sets (pinned now; never used for design or training)

| id | file (repo at commit) | n | sha256 |
|---|---|---|---|
| **T-Pronto** | Logic-LLM `data/ProntoQA/dev.json` (d29f1e5e) | 500 | 2d2e9d0adbef05cd66b51d11516b8fb3d3fb2cbc1664867d1123a000f7b11a5f |
| **T-ProverH** | ProverQA (HF) `dev/hard.json` (e2561bee) | 500 | 79428ef614d43729ce82e4d065055fdc6a39abad0f20cb226c5288fc315468e4 |
| **T-FOLIO** | FOLIO `data/v0.0/folio-validation.jsonl` (5d7bb84c) | 204 | 6922c988ef10987bd6545568ee8e63e897af80994591fa20539767da58f8e3d1 |
| T-PW (0.6B clause, §7) | Logic-LLM `data/ProofWriter/test.json` | 600 | ecb47ebdada00671e029bcd7a2fb41bfecf2a216f53b075b77816e46d6615698 |
| beside, after the test | ProverQA `dev/easy.json`, `dev/medium.json` | 500 + 500 | b38f8da5…, 05321039… |

**Already touched** (disclosed, RESEARCH §4): record counts, field names, label counts and the distinct option lists, read by a
census script between 11:02:28Z and 11:05:25Z (the two nearest date -u stamps). No question, context or FOL text of a test file has been printed.

**From now on, a test file is read only by frozen code, after the freeze, in one pass per arm.**

**Which fields the frozen code reads:**
- From a test file: only `context`/`premises`, `question`/`conclusion`, `id` and the gold `answer`/`label`. The gold label is read
  by the scorer only.
- **Never read:** ProverQA's gold FOL (`nl2fol`, `conclusion_fol`), its `reasoning`, ProntoQA's `explanation`, and FOLIO
  validation's `premises-FOL`/`conclusion-FOL`.
- FOLIO validation has no `id` field; the code numbers its records (`folio_val_<line index>`).
- `test_z18.py` checks this on the code.

**FOLIO 203 against 204.** The paper does not say which record it dropped. We score all 204. The goal check counts only on the
two out-of-distribution sets anyway; for FOLIO we report the bound both ways (§7).

## 4. Training data (the 4B's two sources only)

| source | use | how the target is made |
|---|---|---|
| ProofWriter OWA depth-5 train (V2020.12.3 zip bbc56949…; meta-train.jsonl d0501d29…; 3,322 theories, 19,760 unique sentences) | reader R: one sentence → one FOL formula; E: context + question → label | **by code** from the gold `representation` of each fact, rule and question. The 4B used GPT-4o silver FOL; ours is gold, an advantage that is named |
| FOLIO v0.0 train (008d34b7…; 1,004 examples, 1,656 unique premises) | R: premise → FOL; E: premises + conclusion → label | **by code** from `premises-FOL`, normalized to our syntax (§6); rows the normalizer cannot parse are dropped and counted |

**Excluded, with the reason:**
- ProverQA train (`provergen-5000.json`): made by the same generator as the test.
- The ProntoQA generator.
- Every test file.
- Any synthetic data of our own: kept out so that the training sources match the 4B's.

**Overlap checks** (code, before training):
- No ProofWriter train theory may share its theory text with a T-PW item.
  - Already run once after 11:05:25Z (date -u) by an unfrozen one-liner, as an exact string comparison, with nothing printed: 0 of 600 T-PW contexts
    equal a train theory. This is disclosed as a touch of T-PW; the frozen check repeats it.
- A FOLIO train example is dropped if one of its premises equals a T-FOLIO premise. This is stricter than the 4B paper, and the
  count is reported.

## 5. Arms

All arms are LoRA on Qwen3, with the same training recipe: r 16, α 32, lr 1e-4, weight decay 0.01, 3 epochs, as close to the 4B's
App. F as our memory allows. Decoding is greedy with thinking off.

| arm | model | input → output | seeds | role |
|---|---|---|---|---|
| **R1.7** | Qwen3-1.7B | one sentence → one FOL line; code → clingo → label | 3 | **decides the goal** |
| **R0.6** | Qwen3-0.6B | the same | 3 | decides the 0.6B clause (§7) |
| E1.7 | Qwen3-1.7B | context + question → label (A/B/C) | 3 | same-size end-to-end control: does clingo add? |

E0.6 was dropped in revision 1. It decided nothing.

- **The decision uses the median seed per arm and benchmark,** with all three seeds reported.
- **Sentences** are split by code at sentence ends (`z18_split.py`, tested). The question or conclusion is read the same way: "True
  or false: X" → X.
- **Names.** The reader writes predicates and constants from the surface words, in lower snake case: "Fae is a wumpus" →
  `wumpus(fae)`; "If someone is kind and smart then they are cold" → `all x (kind(x) & smart(x) -> cold(x))`. The ProofWriter
  representation fixes this convention by code. FOLIO's CamelCase is normalized by code.
- **Prompts** (`z18_data.py`): the reader gets "Write this sentence as one first-order logic formula.\nSentence: S"; arm E gets
  "Context: …, Question: …, Options: …, Answer with the letter of the correct option only." ProofWriter questions for E use
  "true, false, or unknown" with the options True / False / Unknown; FOLIO uses "true, false, or uncertain".
- **Training data are the same for all seeds** (data seed 18); the training seed is 1, 2 or 3.
- **Precision and batch (revision 2):** bf16 for all arms. Qwen3-1.7B does not fit the 3070's 8 GB in fp32, and the fp32 rule of
  the kit was for one AMD GPU with bf16 bugs, not for this NVIDIA card. Training batch per device: R 16, E 4, no gradient
  accumulation (training_runtime's own default is 1; `z18_train.py` sets it). Inference batch: reader 64, E 8.
- **No token cap** (user rule). One formula per line. Generation stops at the first newline or at EOS, through a stopping
  criterion, not through `max_new_tokens`.
  - The only outer limit is the model's context length. `generation_config.max_length` is set explicitly to the context length,
    so that no Hugging Face default (20 tokens) cuts the output. `test_z18.py` checks that the effective limit is the context
    length and that `max_new_tokens` is unset.
  - An output that reaches the context length is the named class **runaway**. It counts as wrong, is reported, and is never cut
    silently. An out-of-memory error at batch size 1 is also **runaway** (flagged oom); larger batches are split and retried.
  - The same holds for arm E's label output.

## 6. From FOL to a label (code, no model)

1. **Syntax (revision 2: one syntax):** the Unicode forms of FOLIO and ProverGen, ∀x ∃x ¬ ∧ ∨ ⊕ → ↔, parentheses, and atoms
   `p(a)` / `p(a, b)` / `p`. The ASCII aliases of revision 1 are dropped: FOLIO writes "^" three times, apparently for "and",
   which collided with our "^" for exclusive or. Binding, strongest first: ¬ and quantifiers, ∧, ∨, ⊕, → (right-associative), ↔.
   A quantifier's scope reaches as far right as possible. A name bound by an enclosing quantifier is a variable, every other name a
   constant; an unbound u–z letter is unparsed. A line that does not parse is the named class **unparsed**.
   - Names are made canonical by code (CamelCase split, lower case, other characters "_", "+" spelled "plus").
   - **Plural merge** (revision 2): within one problem, if p and p+"s" (or p+"es") occur with the same arity, they become p
     (ProntoQA writes "Wumpuses are tumpuses" next to "Every tumpus is …"). Merges are counted per problem.
2. **Grounding** over the domain D = the constants of the premises and the conclusion, plus one fresh constant per premise
   quantifier that may need a witness (∃ under positive, ∀ under negative polarity, both under ↔ and ⊕) and one per quantifier of
   the conclusion (it is tested both ways); at least one element. More than 4 fresh constants, or a ground formula graph of more
   than 200,000 nodes (revision 2), is the named class **too_big**.
3. **ASP** (clingo 5.8.3):
   - a choice rule over every ground atom (`{ p(c) }.`), which gives an open world: classical truth values, not negation as failure;
   - each premise becomes a constraint, through an auxiliary atom per subformula (a Tseitin-style encoding);
   - **two solver calls:** one for a model with the conclusion false, one for a model with the conclusion true.
4. **Label:**
   - no model at all → **inconsistent** (named class);
   - no model with the conclusion false → **True**;
   - no model with it true → **False**;
   - otherwise → **Uncertain**.
   - On ProntoQA, which has only True/False, an Uncertain counts as wrong.
5. **Errors:** a solver time limit of 10 s per call gives the named class **timeout**. **runaway, unparsed, too_big, inconsistent and
   timeout all count as wrong** for accuracy. **An item with any failed line is wrong as a whole** (the class of its first
   failure is reported). They are also reported as yield (FOL-Proof style, 2611.33078): the answered share, and the
   accuracy on the answered.
6. **Limit:** this is a finite-model check over D, not full FOL entailment (RESEARCH §5.4).

## 7. Decision

**Gate 0 runs on CPU, before any GPU use.** It is code only; no reader is involved and no test file is touched. It runs only after
the coordinator has checked the freeze, and the coordinator counts it first.

| part | what goes through §6 | bar | if it fails |
|---|---|---|---|
| **G0-PW** (revision 2) | gold FOL from the representations of ProofWriter OWA depth-5 **dev** (meta-dev.jsonl 1a2e13c9…, 10,190 questions) | on every question whose gold label is True or False and whose §6 result is not inconsistent: **§6 = gold on 100 %**. Classical entailment contains every forward-chaining derivation, so any miss there is an encoding bug | **NO TEST** (blocks everything) |
| **G0-PQ** | **ProverQA's construction set**: (i) every formula of ProverGen `data/translation_examples.json` and every template of `data/rules.json` (ProverGen at 1d8abd22) must parse; (ii) a differential test of 2,000 seeded random ground problems built only from the `rules.json` templates (→, ∧, ∨, ⊕ in all their listed shapes) with chains of 6–9 steps, where clingo's label must equal the label of an **independent truth-table evaluator** (`z18_tt.py`, separate code, no clingo) | (i) 100 % parsed; (ii) **100 %** agreement, because two exact codes must agree | **ProverQA-hard not scored** (reported as "encoding not shown") |
| **G0-FO** (revision 2) | the gold premises-FOL of FOLIO v0.0 train, per story (340 stories) | all premises of a story normalize, parse and **have a model** under §6, on **≥ 90 %** of the stories | **FOLIO not scored** (reported as such); the main test is not blocked |

- **Normalizer failures** are the named class **unnormalized**, counted against the bar.
- **Why G0-PW changed (revision 2).** ProofWriter's gold labels follow **directional forward chaining**: rules fire forward, never by
  contraposition. §6 is classical, as ProverQA (labelled by Prover9) and FOLIO need, and ProntoQA has no Unknown. A development check
  on 300 ProofWriter **train** theories (the first 300 lines of meta-train.jsonl, after 11:25:57Z, date -u; meta-dev untouched)
  showed:
  - §6 agrees with gold on 6157 of 6290 questions (97.9 %), so the revision-1 bar of 99 % would have given NO TEST by design;
  - a separately written forward chainer agrees on 6290 of 6290;
  - all 133 disagreements are either "classically stronger" (117: gold Unknown, §6 decides; 62 False, 55 True) or classically
    inconsistent theories (16); there are 0 swaps of True and False, and 0 gold-decided items that §6 calls Uncertain.
  - G0-PW also **reports, without blocking**: the overall agreement, the classically-stronger count and the inconsistent count.
- **Why G0-FO changed (revision 2).** FOLIO v0.0 train has premises-FOL but **no conclusion-FOL** in any of its 1,004 records,
  although its README lists the field; only validation, our test set, has it. So no label can be checked. The report says:
  "FOLIO encoding checked for parse and consistency only, not for labels". The 3 FOLIO lines with "^" count as unnormalized.
- **The domain size D** (§6.6, the finite-model check): on G0-PW (revision 2: G0-PW only), the encoding is run a second time with
  **two extra fresh constants**. The report counts how many labels flip, True/False ↔ Uncertain. This shows whether D is large
  enough. It is reported and does not block.
- **Why G0-PQ was changed from the coordinator's proposal.** The proposal was the gold FOL of ProverQA train (`provergen-5000.json`).
  That file **holds no FOL**: it has the fields system / instruction / input / output, with text, a reasoning chain in words and the
  answer. Checked on the train file after 11:08:10Z, where reading text is allowed. ProverGen's own skeleton generator would give
  gold FOL with Prover9 labels, but it needs Prover9, which is not installed; the coordinator declined the download (§11).
- **G0-PQ details (frozen in `z18_gate0.py`):** part (i) covers 106 formulas (the 14 'root' keys and the "logic expression:" lines of
  translation_examples.json, and the 23 rules.json templates with filled slots). Part (ii) uses seed 18 and 2,000 problems: one or
  two constants, 10–18 predicates, a chain of 6–9 rule steps (70 % quantified), 0–4 distractor rules, 0–2 facts, a literal or
  goal-template conclusion. `z18_tt.py` shares no code with `z18_fol.py` (its own lexer, a shunting-yard parser, its own domain rule,
  backtracking with three-valued evaluation, no clingo); `test_z18.py` checks this by import, in both directions and at run time.
  A mutation test (exclusive or encoded wrongly) shows that the differential test finds an encoding bug.
  - Development run (seed 7, not the frozen 18; 300 problems; after 11:25:31Z, date -u): 300 of 300 agree. Labels: 148 Uncertain,
    69 True, 37 False, 46 inconsistent. All 106 formulas parse.
- Coverage limit: G0-PQ shows that the encoding handles ProverQA's constructions; it does not show that a reader writes them.

**The goal** (per benchmark: Wilson 95 % lower bound of R1.7's median seed, all n questions, failures wrong):

| benchmark | BEATEN if the lower bound > | needs at n |
|---|---|---|
| ProntoQA | 64.40 % | ≥ 343 of 500 (68.6 %) |
| ProverQA-hard | 43.00 % | ≥ 237 of 500 (47.4 %) |

- **Outcome:**
  - **PASS** if R1.7 is BEATEN on both;
  - **FALSIFIED** otherwise. The report names which benchmark failed. This is the falsifier of the research report, candidate 1.
- **0.6B clause** (also from the report): if R0.6's median seed is below **68.67 % on T-PW**, the best 5-shot value of the four
  4B-class models in Table 2, then "0.6B route falsified". R0.6 is also reported against the three bars.
  - **Secondary, decides nothing (revision 2, the coordinator's suggestion):** T-PW is also scored for both reader arms with the
    directional forward chainer `z18_pwfc.py` as the label function (ProofWriter's own semantics). It is never applied to ProntoQA,
    ProverQA or FOLIO.
  - **The report labels this clause "weak, in-distribution".** T-PW is in our training distribution, and 68.67 is a 5-shot value of a
    model that was not fine-tuned.
- **FOLIO (secondary, does not decide):**
  - BEATEN if the lower bound is > 40.39 % (≥ 97 of 204).
  - Reported as well with the one unknown record counted against us: (k − 1) / 203.
- **Qualifier "clingo not shown"** per benchmark: R1.7 − E1.7 (median seeds) ≤ 0, or an exact one-sided McNemar test (R1.7
  against E1.7, the median seeds) with p ≥ 0.05.
- **UNDETERMINED:** any arm with fewer than 100 % of the test items attempted (a crash, a missing output) is reported and not scored.
- **Reported for every arm and seed:** accuracy, yield, accuracy on the answered, the named failure classes, by label, and on
  ProverQA easy and medium beside.

## 8. Steps (a failed step stops everything)

1. **Freeze:** the code, the tests, this text, the data pins and the gate definitions, committed together. The coordinator checks it.
2. **Gate 0** on CPU (§7), only after that check: `z18_gate0.py SRC OUT --part all`. The coordinator counts first.
3. **Training data and items** by code: `z18_data.py train SRC OUT` (pair counts, dropped rows with their reasons, the overlap
   checks) and `z18_data.py items SRC OUT` (items without gold for the GPU host; gold files stay with the scorer), committed.
3b. **Smoke slot** on the 3070 (about 30 min, booked through the coordinator; synthetic data only, `z18_data.py smoke`,
   `z18_slot.sh smoke`). Each base model goes through a token audit, a preflight, 1 epoch on 64 synthetic rows, and reader and label
   inference on 4 synthetic items. It shows the chain runs before the long slots. Its outputs are not results.
4. **Two GPU slots on the 3070**, each ≤ 12 h, booked through the coordinator and split by arm, not by seed:
   - **slot 1:** training of R1.7 ×3 and R0.6 ×3, then their inference on all test sets;
   - **slot 2:** training of E1.7 ×3, then its inference.
   - Each arm and seed makes one pass over the test sets. The outputs go to the coordinator unread.
5. **CPU scoring** with frozen `z18_score.py`, after both slots. The coordinator counts first, then I recount.

**Code at the freeze** (hashes in PREREG_Z18.sha256):
- `z18_split.py`, `z18_fol.py` (parser, names, plural merge, grounding, ASP), `z18_data.py` (training pairs, items, smoke data),
  `z18_train.py` (the kit trainer `vi_mcp/training_runtime.py`, unchanged, with no checkpoints, weight decay 0.01 and the batch
  size), `z18_slot.sh`, `z18_infer.py`, `z18_score.py`;
- `z18_tt.py`: the independent evaluator for G0-PQ; `z18_pwfc.py`: the directional forward chainer (secondary, T-PW only);
- `z18_gate0.py`: G0-PW, G0-PQ, G0-FO and the D+2 flip count;
- `test_z18.py` (59 tests, all passing at the freeze with clingo 5.8.3, pytest 9.2.0, Python 3.12.3):
  - the encoding on hand-made worlds, for both z18_fol and z18_tt;
  - precedence, associativity, maximal quantifier scope, the Unicode-only syntax, too_big;
  - a printer round trip and a small differential test on random formulas;
  - the import independence of z18_tt and the mutation test;
  - the normalizers, plural merge, sentence splitting, the forward chainer;
  - the fields read from test records (a key-recording record; forbidden fields carry a sentinel that must not appear);
  - that failures count as wrong, and that a missing output is UNDETERMINED;
  - that `max_new_tokens` is unset and `max_length` equals the context length, and that no call passes a token cap;
  - the Wilson bounds of §7 (343/500, 237/500, 97/204), McNemar, the median seed, and scoring end to end on a fake world;
  - the data steps on a fake source tree, including the overlap drops and the pin check.

## 9. Expected effects (Schätzung, before data)

- **ProntoQA:** its sentences are very regular ("Every X is a Y", "Each X is not Y", "Fae is a X"), close to ProofWriter's style.
  - Per-sentence reading should be high, but a 5-hop item has about 20 sentences, and a wrong relevant one breaks the chain.
  - **R1.7: about 75 % (55–92).** BEATEN on ProntoQA about 3 in 5.
- **ProverQA-hard:** names, distractors, either-or and "or both" constructions; ProofWriter has no disjunction, FOLIO has some.
  - **R1.7: about 45 % (30–62).** BEATEN on ProverQA-hard about 2 in 5.
- **PASS** (both): about 1 in 4.
- **R0.6 on T-PW: about 85 %** (in distribution), so the 0.6B clause probably holds.
- **FOLIO:** about 40 % (28–52); naming consistency across sentences is the main risk.
- **E1.7:** ProntoQA near the majority class (55–65 %); ProverQA-hard 35–45 %. So "clingo not shown" is unlikely on ProntoQA and
  possible on ProverQA.
- **Gate 0:**
  - ProofWriter close to 100 %.
  - The G0-PQ differential test at 100 %, unless the encoding has a bug. A bug would be found here, before any GPU use, which is
    the gate's purpose.
  - FOLIO 85–95 %, so its 90 % bar may fail. If it does, only the secondary FOLIO line is lost.

## 10. Cost (Schätzung)

| part | basis | estimate |
|---|---|---|
| Gate 0, CPU | 10,190 ProofWriter OWA depth-5 dev questions (482 theories) + 1,004 FOLIO + 2,000 G0-PQ problems, two solver calls each, small programs; plus the D+2 rerun | under 2 h |
| R training, per seed | about 21,000 sentence pairs × about 60 tokens ≈ 1.3 M tokens per epoch, 3 epochs | 1.7B ~40 min, 0.6B ~15 min on the 3070 |
| E training, per seed | ProofWriter questions with their theory, about 400 tokens each; **capped by sampling 15,000 questions** (the 4B's count) + FOLIO 1,004 | 1.7B ~2 h, 0.6B ~45 min |
| inference | R: 2,804 test items (incl. easy/medium) × about 18 sentences ≈ 50,000 short generations per arm and seed, batched; E: 2,804 per arm and seed | R ~40 min, E ~15 min per arm and seed |
| slot 1 (R) | training R1.7 3 × 40 min + R0.6 3 × 15 min ≈ 2.75 h; inference 6 × 40 min = 4 h | **about 6.75 h** |
| slot 2 (E) | training E1.7 3 × 2 h = 6 h; inference 3 × 15 min = 0.75 h | **about 6.75 h** |
| smoke slot (revision 2) | 2 bases × (audit, preflight, 1 epoch on 64 rows, 8 short generations) | **about 30 min** |
| total GPU | two slots, each ≤ 12 h, plus the smoke slot | **about 14 h** |

## 11. Limits

- **Contamination:** all benchmarks are public. Qwen3's pretraining may have seen them, and the same holds for the 4B.
- **Gold against silver targets:** our ProofWriter targets are gold (from the representations), theirs silver (GPT-4o). This is a
  real difference in our favour.
- **Per-sentence reading** loses context between sentences ("they", "it"). Code resolves only "they"/"it" to the rule variable
  inside one sentence.
- **Finite-model check** over the named constants, not FOL entailment (§6).
- **Licences:** ProverQA has none named (evaluation only, nothing redistributed); the ProofWriter README names none; FOLIO v0.0 is
  CC BY-SA 4.0. Logic-LLM is MIT and ProntoQA Apache-2.0.
- One run of the 4B per cell, without an interval: our interval is set against a point.
- The 4B's FOLIO set has 203 items, ours 204.
- **No Prover9 comparison** (revision 2): the coordinator declined downloading Prover9. G0-PQ checks the encoding against an
  independent evaluator, not against the prover that labelled ProverQA. Adding it would be an amendment.
- **T-PW is scored against directional gold labels** (revision 2): ProofWriter's labels come from forward chaining without
  contraposition, so classical §6 has a ceiling of about 98 % there (Schätzung from 300 train theories, §7).
- **ProofWriter's "~" polarity** (1,343 positions in train + dev) is read as classical negation, like "-".
- **Plural merge** cannot detect when p and p+"s" are two different predicates in one problem; such a merge would be wrong silently.
  The merge count is reported.
- **G0-FO checks FOLIO's encoding for parse and consistency only**, not for labels (no conclusion-FOL in v0.0 train).
- **Batched greedy decoding in bf16** can differ in rare tokens from unbatched decoding (padding changes the arithmetic). Sentences are
  deduplicated across items, so each sentence has one reading per arm and seed.

## 12. Open points (all answered)

1. Prover9: declined by the coordinator; named as a limit (§11).
2. The G0-PQ differential bar of 100 %: accepted.
3. Revision 2 (G0-PW by gold-decided items, G0-FO by parse and consistency, and the other points of §13): accepted by the coordinator.

## 13. Changes in revision 1 (the coordinator's check of b81079cb)

- §1: the reason why the "small model first" rule does not apply.
- §5: E0.6 dropped; E1.7 keeps 3 seeds; R0.6 keeps 3 seeds.
- §5 and §6: no `max_new_tokens`; stop at a newline or EOS by a stopping criterion; `max_length` = the context length, set
  explicitly and tested; the named class **runaway**.
- §7, Gate 0:
  - G0-PW stays blocking at 99 %;
  - G0-FO blocks only the FOLIO line;
  - new G0-PQ, blocking for ProverQA-hard. It is changed from the proposal because `provergen-5000.json` has no FOL; see the
    reason under §7;
  - new D+2 flip count;
  - the gate runs only after the freeze check, and the coordinator counts first.
- §7: the 0.6B clause is labelled "weak, in-distribution".
- §8 and §10: two slots split by arm (R, then E), about 6.75 h each, 13.5 h in total.
- Resolved from the first draft: ProverQA easy and medium are used beside, after the test, never for development.

## 14. Changes in revision 2 (two findings while writing the code; accepted by the coordinator)

- §7 G0-PW: blocking bar = 100 % on gold-decided, classically consistent questions; overall agreement, classically-stronger and
  inconsistent counts reported. Reason: ProofWriter's labels are directional (development check on train, §7).
- §7 G0-FO: parse and consistency per story (≥ 90 % of 340), because v0.0 train has no conclusion-FOL. The D+2 flip count runs on
  G0-PW only.
- §7: T-PW also scored with the directional forward chainer `z18_pwfc.py`, secondary.
- §6: one syntax (Unicode); precedence ¬ ∧ ∨ ⊕ → ↔ with → right-associative; maximal quantifier scope; plural merge; too_big also for
  ground graphs over 200,000 nodes; an item with any failed line is wrong; the witness rule for fresh constants written out.
- §5: bf16 for all arms; batch R 16 / E 4; prompts written out; out-of-memory at batch 1 counts as runaway.
- §8: step 3 also builds items; step 3b smoke slot with synthetic data; the code list.
- §11: no Prover9 comparison; the T-PW ceiling; "~" polarity; plural-merge limit; G0-FO scope; batched decoding.
- Development runs before the freeze, disclosed: G0-PQ with seed 7 (300 problems) and §6 on 300 ProofWriter train theories. No
  gate input of the frozen runs (meta-dev, seed 18, FOLIO train stories through §6) and no test file was run through the code.
