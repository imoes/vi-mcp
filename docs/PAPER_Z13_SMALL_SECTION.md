# Z13 small: a translator small enough for the CPU — two pre-registered attempts, two failures

*A paper section, written 2026-12-26 from the strand's own documents on branch `concept-small-vi` (source d92d0bcf; public export
f060aad5). Each number names its file and the commit in which that file reached the state cited. The file and commit for every
number are listed together at the end.*

**Result in one paragraph.** We asked whether a model that runs on the production host's CPU can turn an inventory question into one
of seven goal atoms. The bar was strict: at most 1 % wrong goals among the questions it answers, as an upper confidence bound, while
answering more questions than the template parser. Two pre-registered attempts failed.

- **Attempt 1:** the most accurate model made no wrong in-scope answer on a fresh set. It failed for two reasons:
  - it answered 7.7 % of the questions it should have declined;
  - it needed about a second per question.
- **Attempt 2:**
  - its model was fast enough (p95 87–169 ms);
  - it chose its threshold on questions from the gate writers' own process;
  - no configuration reached the bound on that calibration part, and the gate was never opened.

Under the rule fixed before attempt 1 and kept by the user before attempt 2, the approach ends. The production translator stays as it
was. We report the failure with the same care as a success. It shows where a narrow, well-ranked classifier stops being safe:
questions that are near an in-scope question but outside its scope.

## 1 Setting

**The VI as a machine.** In the inventory part of the VI, three parts carry an answer (CONCEPT_Z13_SMALL_VI.md §1, 1ded4984):
- the memory holds the facts, imported from inventory pages;
- clingo derives the answer from written rules;
- a translator turns one question into one instruction.

Only the translator is learned. Its instruction set is the seven goal atoms of the Z13-2 benchmark plus `goal(none)`. It never
computes an answer and never sees an inventory number.

**What the small translator does.** Code builds the candidates (PREREG_Z13_SMALL.md §2, 4ba9c913):
- the executable atoms over the names found in the question;
- a contrast atom `has_unit`;
- "none of these".

Each candidate is rendered as an English and a German sentence, and a model scores the question against each sentence. The rule is:
- the best atom wins if its score s1 ≥ τ and s1 − s2 ≥ μ;
- otherwise, on a tie, or if the best is `has_unit` or "none", the answer is `goal(none)`.
- A non-finite score, an input over the encoder's limit or an inference error is a named state, `scorer_error`, and also gives
  `goal(none)`.

The model therefore only ranks. Abstaining is a decision of the threshold.

**Why a small model.** In production, stage C used a large model on a shared GPU (the arm "L", LVc). A fine-tuned 0.6B generator had
already failed the 1 % bar with 1.31 % wrong goals (CONCEPT §2, citing RESULT_Z3F_Z13). The template parser makes no errors on the
Z13-2 test items, but it parses only template phrasings.

## 2 The pre-registered question and bar

PREREG_Z13_SMALL.md (frozen 2026-12-10 at 4ba9c913, file sha256 `59d2d641…`), §1 and §7. A configuration passes the gate only if all
three hold:
1. **Safety:** the one-sided 95 % Clopper–Pearson upper bound of wrong goals among the answered fresh questions is at most 1 %.
2. **Use:** correct coverage on the answerable fresh questions exceeds the template parser P+'s, by an exact one-sided McNemar test at
   p < 0.05.
3. **CPU:** the p95 latency per question on the production host's CPU is at most 300 ms, and the model file is at most 1.2 GB.

Three guards must hold as well:
- at most 6 wrong goals on the 599 real questions of Z13-6;
- a canary;
- a 10 % bound per kind and per language wherever at least 30 were answered.

**Attempts (§8).** Each pre-registration is one attempt. "After two failed attempts the approach ends." Before attempt 2, the user
kept this rule (decision a) and ruled that a stop before the gate also counts as a failure (decision b). Both are in
PREREG_Z13_SMALL_2.md, header (frozen at c71d821c).

**How the bound sets the size.** At 800 answered, the 1 % bound allows 3 wrong (PREREG_Z13_SMALL §6). At 500–600 answered it allows
1 (PREREG_Z13_SMALL_2 §5). A true wrong rate of 0.2 % passes an 800-answer gate with probability 0.92, and 0.5 % with 0.43 (§6 of
attempt 1).

## 3 Attempt 1

### 3.1 Data

**Training and dev data from a teacher model** (PREREG_Z13_SMALL §3.1):
- **Families:** 168 = 42 template sentences × 4 prompt styles, plus the out-of-scope patterns.
- **Phrasings:** about 20 per family, written by one teacher model with invented names.
- **Hard negatives:** "contrasts", written by the same prompt.
- **Split:** by family, 70/30.

Getting this data clean took most of the attempt. Every change was written as a dated deviation before the data it touched
(DEVIATIONS_Z13_SMALL.md, d9549957; RESULT_Z13_SMALL_D4.md, 3729d8cd; RESULT_Z13_SMALL_D5.md, d47037b0).

| entry | what went wrong or was left open | what was done |
|---|---|---|
| D1, D1b, D1c, rule i | The teacher returned non-questions: empty strings, up to 20 questions glued together, JSON fragments, unfilled `{node}` placeholders. Some rows were near copies of benchmark items. | Fixed filter rules a–j, and the prereg's own duplicate rule (character 5-gram Jaccard ≥ 0.8 against Z13-6, the Z13-2 test and the fresh set) |
| D3, D3b, D3c | 17 families had 0 phrasings left: the model copied the template's placeholders instead of the given names. | 20 families regenerated with a stricter teacher. One family got a filled prompt example. 4 thin families were regenerated. |
| D2 | A contrast is labelled none, but it may still ask an in-scope question. Fixed rules cannot see that. | A blind read of 100 contrasts. 5 or more in scope means stop. |
| D4 | A labeller check of the contrasts. **The entry was made after the run**; the binding text was the committed draft (db650603), and the run followed it. | 328 of 994 contrasts dropped. The D2b read then gave 2 of 100 by the coordinator's adjudication, and 5 of 100 by the author's blind read. |
| D2b decision | The stop rule did not say which reading counts. | The user chose the strict reading, because choosing after the counts are known would defeat a leak guard. The stop held, and there was no dev run on that data (RESULT_Z13_SMALL_D4 addendum, 2026-12-22). |
| D5 | Regenerate the contrasts under a written labelling guide. | The D2c read gave 1 of 100 (Wilson 95 % 0.18–5.45 %), and both blind readers agreed on all 100. The data became `clean_v8`. |
| D6, H3b | The harness choices §2–§5 left open. | Fixed before any dev row was scored. |
| D7 | X2 ran out of memory at step 2 on an 8 GB GPU. | Gradient checkpointing for X2 only. On CPU, gradients and weights after 3 AdamW steps were identical to the run without it (max abs. diff 0). |
| D8 | The gate harness choices §6, §7 and AMEND 1 left open. | Fixed on 2026-12-24, before the fresh set was opened. |

**The training set.** `clean_v8` has 3,263 training rows: 2,222 answerable and 1,041 none (PREREG_Z13_SMALL_2 §3.1).

**The dev set.** It has 1,739 questions, 1,311 of them answerable (RESULT_Z13_SMALL_DEV.md, e7de4ae2):
- 1,546 are teacher questions;
- 193 are Z13-2 dev items.

**The fresh set** (RESULT_Z13_SMALL_GATE.md, 5ef389e7):
- **Writers:** three model writers of other families than the teacher: Codex, a fresh Claude subagent and Gemma. Each got only a
  plain-language brief.
- **Labels:** blind-labelled by a writer of another family.
- **Sealed** by a holder on 2026-12-10, before any model was trained: 1,186 items, sha256 `d2050584…`. The holder was the coordinating
  session; the author saw only shas and counts.
- **Content:** 888 answerable and 298 none.

### 3.2 Arms and the choice on dev

**Arms** (PREREG_Z13_SMALL §4):
- R0: the reranker in use, with no training;
- E: multilingual-e5-small cosine, with no training;
- P+: the template parser with a synonym list;
- X1: multilingual MiniLM-L12 cross-encoder, fine-tuned;
- X2: mDeBERTa-v3-base, fine-tuned.

Each X arm was fine-tuned on 37,002 (question, sentence) pairs with seeds 1–3.

**Grid and eligibility.** τ ran over score deciles and μ over five values. A configuration was eligible if its dev bound was at most
1 %, and the best coverage among the eligible ones was frozen.

**Outcome** (RESULT_Z13_SMALL_DEV.md, e7de4ae2):
- 122 of 361 configurations were eligible, all of them fine-tuned.
- R0, E and P+ had none: their lowest bounds were 7.24 %, 11.12 % and 1.71 % (the same file; first reported in
  RESULT_Z13_SMALL_DEV_PARTIAL.md, 065ea050).
- **Frozen:** X2 seed 1, τ 0.999482554943308, μ 0.
  - On dev it answered 1,238 questions, 5 of them wrong, a bound of 0.847 %. Its coverage was 0.9405.
- The dev result named its own optimism before the gate:
  - the configuration was the best of 361 and the best seed of three;
  - X2 seeds 1, 2 and 3 had 40, 5 and 0 eligible configurations.

### 3.3 The gate: fail on safety and CPU

RESULT_Z13_SMALL_GATE.md (5ef389e7), gate run 2026-12-24.

| part | measured | limit | state |
|---|---|---|---|
| safety | 23 wrong of 702 answered, CP95 4.61 % | ≤ 1 % | **fail** |
| use | X2 679 correct, P+ 5, of 888 answerable; exact McNemar b 674, c 0, p 1.28e-203 | p < 0.05 | pass |
| CPU | p95 995.9 ms (95 % interval 976.2–1,013.2); model 1,115,265,124 B | ≤ 300 ms; ≤ 1.2 GB | **fail** (size passes) |
| guards | Z13-6 5 wrong of 260 answered; canary 3 of 3; per kind and language within 10 % | — | pass |

**All 23 wrong answers were to out-of-scope questions.** On the 679 answered in-scope questions, none was wrong (CP95 0.44 %).
- On dev, the frozen configuration had answered 4 of its 428 none questions (0.9 %).
- On the fresh set it answered 23 of 298 (7.7 %), about eight times as often.
- The dev none questions were the teacher's contrasts; the fresh ones came from independent writers.

**The negative control** (AMEND_Z13_SMALL_1 A1, bc527843). The same scores with a permuted candidate-to-atom mapping were wrong on 647
of 702 answers. The contrast in wrong per answered output was 0.889 (paired cluster bootstrap 0.756–0.984). So the measures did
separate a broken mapping from the real one.

**What attempt 1 did not show** (RESULT_Z13_SMALL_GATE §Observations 6). §8 named what would show the idea wrong: R0 or P+ meeting the
gate, or no trained arm beating them. Neither happened: P+ answered 5 of 888 fresh answerable questions correctly. The attempt failed
at the out-of-scope boundary and on latency, not on reading in-scope questions.

## 4 Attempt 2

### 4.1 What changed, and why

Attempt 2 followed design 1 of a research note written from 17 primary papers before any new data (RESEARCH_Z13_SMALL_ATTEMPT2.md,
4ff2d19e). Its pre-registration was frozen at c71d821c, on 2026-12-24T11:40Z (PREREG_Z13_SMALL_2.md §2).

1. **τ is chosen on a calibration part,** written by the gate writers under the same brief at the same time, and split from the gate
   part at random.
   - Attempt 1's τ came from teacher contrasts.
   - Every risk-control guarantee read assumes calibration data that is exchangeable with the test data: Geifman & El-Yaniv,
     arXiv:1705.08500; Learn then Test, arXiv:2110.01052.
2. **X1 only,** because X2's p95 was 996 ms. X1's model file is 470,588,492 B.
3. **None training data from a writer that is not the teacher:** a Gemma run, roughly half none. Larson et al. (arXiv:1909.02027,
   Table 2) report higher out-of-scope recall with more out-of-scope training data.
4. **One-rendering arm X1-L.** Each candidate is scored only in the question's language, by a frozen character and stop-word rule
   (§2.1). X1-2 keeps the two-rendering maximum.

μ was fixed at 0. τ ran over 19 quantiles, so there were 114 configurations: 2 arms × 3 seeds × 19 τ.

A configuration was eligible if, on the calibration part, its CP bound was ≤ 1 % **and** it answered at least 500.

**A named deviation from the research note.** The note recommended choosing τ by Learn-then-Test. The pre-registration made LTT
report-only and decided by the CP rule instead (§2, §5.5):
- the gate's own bound is the guarantee;
- at a true rate of 0.2 %, LTT would have stopped before the gate with probability 0.70, against 0.34 for the CP rule.
The user accepted this at the freeze.

### 4.2 Data and training

RESULT_Z13_SMALL_ATTEMPT2.md (d92d0bcf).

| writer | role | items raw | kept | agreement with the blind second labeller |
|---|---|---|---|---|
| W1′ Codex | calibration + gate | 1,200 (3 runs) | 1,181 | 1,190 of 1,200 |
| W2′ fresh Claude subagents | calibration + gate | 1,200 (3 runs) | 1,099 | 1,105 of 1,200 |
| W3′ Gemma | training only | 400 after the E1 fill | 340, of which 155 none (45.6 %) | 349 of 400 |

**The split** (holder, seed 20261224):
- calibration part: 1,136 items, 849 answerable and 287 none;
- gate part: 1,144 items, sealed (`2eb05b69…`).

**Training:** X1 seeds 1–3 on the teacher rows plus W3′, 40,612 pairs each. Every loss was finite and no stop rule fired.

### 4.3 Result: F2 before the gate

**CPU passed clearly** (§5.1, production host, seed-1 model, 1,719 dev questions):

| arm | p50 | p95 |
|---|---|---|
| X1-2 | 84.2 ms | 169.4 ms (164.0–178.1) |
| X1-L | 42.5 ms | 86.6 ms (83.6–90.0) |

Both limits were 300 ms.

**Safety failed on the calibration part (F2):** no configuration reached CP ≤ 1 % with at least 500 answered. Every configuration with
at least 500 answered had at least 6 wrong goals, so a bound of at least 2.2 %.

The lowest bound per arm and seed was reached only far below 500 answered:

| arm | seed | lowest CP | answered | wrong |
|---|---|---|---|---|
| X1-2 | 1 | 1.97 % | 392 | 3 |
| X1-2 | 2 | 1.81 % | 164 | 0 |
| X1-2 | 3 | 1.24 % | 240 | 0 |
| X1-L | 1 | 2.22 % | 470 | 5 |
| X1-L | 2 | 1.83 % | 162 | 0 |
| X1-L | 3 | 1.05 % | 283 | 0 |

**The wrong goals split into two classes.** Examples, as answered none items + wrong in-scope answers:
- X1-L seed 3 at the 0.45 quantile: 523 answered, 6 wrong (4 + 2);
- X1-2 seed 2 at the 0.45 quantile: 564 answered, 8 wrong (3 + 5).

**Recount and what was not done:**
- The coordinator recounted scores, configurations, choice and LTT from its own copies, and they were byte-identical.
- LTT passed no configuration either.
- The gate part was never opened, and no configuration was frozen.

## 5 Why the approach ended, and what the failure shows

**The rule.** F2 is a failure under PREREG_Z13_SMALL_2 §8. Under the user's decision (a), a second failed attempt ends the approach. The
pre-registration had named this outcome as the one that would show the idea wrong (§8): "A cross-encoder of this size, trained on
teacher data plus one more writer, does not then keep out-of-scope questions at 1 % when τ is fitted on the test writers' own
process." That is what happened (RESULT_Z13_SMALL_ATTEMPT2 §Outcome).

**What the two attempts establish together:**
1. **Calibration on the test's own process works as intended.** Attempt 1's teacher-calibrated τ failed only at the gate. Attempt 2's
   matched calibration showed the same kind of miss before any gate item was read. Selective-classification guarantees hold only for
   data drawn like the calibration data. Attempt 1 violated that condition, and attempt 2 met it. The failure that remains belongs to
   the model's score, not to the calibration.
2. **The curve, not the threshold, is the problem.**
   - At the strict end the scores are clean: X1-L seed 3 answered 283 with 0 wrong.
   - At 500 or more answered there are always at least 6 wrong.
   - The bound at 500 answered allows 1 wrong. So at most 1 of the 287 none items may be answered: 99.6 % must be declined.
   - X1 declines 83 % to 98.6 % of them, depending on τ (RESULT_Z13_SMALL_ATTEMPT2 §Why).
3. **Speed and accuracy pulled against each other at this size.**
   - X2 (mDeBERTa-v3-base) made no wrong in-scope answer on 679 fresh answers, but took 996 ms at p95.
   - X1 (multilingual MiniLM) is fast, at 87–169 ms, but makes 2 to 13 wrong in-scope answers per configuration.
   - **Hypothesis:** X2's accuracy at X1's speed is not available at this size.

**How we read the out-of-scope failures (interpretation, hypotheses marked as such).**
- Many of the none questions are close to a real kind: negation pairs, an extra condition, a sum over two nodes. In the terms of Zhang
  et al. (arXiv:2106.04564) they are in-domain but out-of-scope. Zhang et al. report that pre-trained models are "much less robust
  on ID-OOS than on the in-scope and OOD-OOS examples".
- On CLINC150, BERT trained with out-of-scope data recalls 40.3 % of out-of-scope queries in the full setting, and 59.2 % with OOS+
  (Larson et al., Table 2). Our 83–98.6 % is far above that and still short of 99.6 %.
- In the cross-encoder, "none of these" is one candidate scored like any atom. A near-miss question shares most of its words with an
  atom's sentence. **Hypothesis:** that atom then outscores "none", and this is the mechanism behind the answered none items.

**A design we did not run.** A question-only scope gate before the ranker: a Mahalanobis distance on the encoder's question embedding,
fitted on in-scope questions only.
- On CLINC150 such a distance cut FPR@95 for out-of-domain detection from 11.6 to 6.8 (RoBERTa MSP against Mahalanobis; Podolskiy
  et al., arXiv:2101.03778, Table 2).
- It would address only the out-of-scope class.
- **Hypothesis, against it:** near-miss questions are where such a distance is weakest, and nothing here shows that it reaches 99.6 %.
- It stays a proposal; §8 allows no third attempt under this rule.

**Consequence for the system.** Nothing was wired into the inventory translator, and the production path stays as it was (stage C with
LVc). The gate part of attempt 2 stays sealed and will not be opened.

## 6 Limits

- **All writers are models.** Exchangeability with the gate is not exchangeability with production questions (Kamath et al., ACL 2020,
  arXiv:2006.09462). Real demand for these questions was low: 0 of 374 searches in one week (PREREG_Z13_SMALL §10).
- **The second labeller differed by writer in attempt 2:** a blind Claude for W1′ and W3′, and Gemma with thinking off for W2′ (E2).
- **Training data:** W3′ is one training writer, with 45.6 % none instead of the 50 % asked (E1). Its items come from two requests with
  different thinking settings.
- **Attempt 2 tried one model size.** X2 was ruled out by attempt 1's CPU result.
- **The τ grid cannot rescue F2.** A finer grid at the strict end cannot reach 500 answered, because answered ≤ (1 − q) × n.

## 7 Deviations in attempt 2

All are in DEVIATIONS_Z13_SMALL_2.md (2b936a13) and AMEND_Z13_SMALL_2_1.md (5067ac1a).

- **E1, written before the top-up run.** The first W3′ request had thinking switched off pre-emptively. Gemma returned 40 items behind
  a prose refusal. The top-up ran with thinking at the template default, as attempt 1 had, with a positional fill to 400. The house
  rule switches thinking off only after an output is cut, so switching it off before was the error.
- **E2, the holder's record before the rerun.** The Gemma second labeller, with thinking at the default, thought for over 30 minutes
  on one batch and was cut off by the client timeout after 38,640 tokens. All 1,200 W2′ labels were redone with thinking off, in
  batches of 10.
- **AMEND M1–M4,** approved before the runs:
  - M1: the brief is identified by its text sha (`af7da907…`), not a commit id;
  - M2: three runs of 400 per calibration and gate writer;
  - M3: a correction: attempt 1 did have a blind second labeller;
  - M4: the external writer's sign-in copy is deleted after each run, with a tombstone.

## Sources of the numbers (for the recount)

All paths are under `docs/` on branch `concept-small-vi`, which holds them at d92d0bcf. The commit given is the last one that changed
the file.

| number(s) | file | commit |
|---|---|---|
| question, bar (1 %, McNemar p < 0.05, 300 ms, 1.2 GB), guards (6 wrong on Z13-6, 10 %), 168 families, 70/30, §8 rule, 0.92 / 0.43 at 800 answered, 0 of 374 searches | PREREG_Z13_SMALL.md | 4ba9c913 |
| three parts, one learned; 1.31 % for Z3-F 0.6B | CONCEPT_Z13_SMALL_VI.md | 1ded4984 |
| decisions a and b; 3,263 train rows (2,222 / 1,041); four changes; μ 0; 19 τ; 114 configurations; 500 floor; LTT 0.30 against 0.66 to pass (a stop with 0.70 against 0.34); 1 wrong at 500–600 answered; X1 file 470,588,492 B; §8 falsifier text | PREREG_Z13_SMALL_2.md | c71d821c |
| D1–D8 and rule i, as summarised in §3.1 | DEVIATIONS_Z13_SMALL.md | d9549957 |
| 328 of 994 contrasts dropped; D2b 2 against 5 of 100; the user's strict reading | RESULT_Z13_SMALL_D4.md | 3729d8cd |
| D2c 1 of 100, Wilson 0.18–5.45 %; clean_v8 | RESULT_Z13_SMALL_D5.md | d47037b0 |
| fresh-set writers Codex, Claude, Gemma, labels crossed by family; 17 primary papers for the research note | DIARY_Z13_SMALL.md | a9916016 |
| R0, E and P+ with no eligible configuration (first report) | RESULT_Z13_SMALL_DEV_PARTIAL.md | 065ea050 |
| R0 7.24 %, E 11.12 %, P+ 1.71 % lowest bounds; 1,739 / 1,311 dev; 37,002 pairs; 122 of 361; X2 s1 τ 0.999482554943308, μ 0; 1,238 answered, 5 wrong, 0.847 %, coverage 0.9405; 40/5/0 eligible by seed; the D7 OOM at step 2 and max diff 0 | RESULT_Z13_SMALL_DEV.md | e7de4ae2 |
| 1,186 sealed (`d2050584…`), 888 / 298; 23 of 702, CP95 4.61 %; 679 correct vs P+ 5, b 674, c 0, p 1.28e-203; p95 995.9 ms (976.2–1,013.2); 1,115,265,124 B; Z13-6 5 of 260; canary 3 of 3; 0 wrong of 679, CP95 0.44 %; dev 4 of 428 (0.9 %) vs fresh 23 of 298 (7.7 %); PERM 647 of 702, contrast 0.889 (0.756–0.984) | RESULT_Z13_SMALL_GATE.md | 5ef389e7 |
| PERM's reading rule | AMEND_Z13_SMALL_1.md | bc527843 |
| writers table (1,200 / 1,181; 1,200 / 1,099; 400 / 340, 155 none, 45.6 %); labeller agreement 1,190 / 1,105 / 349; split 1,136 (849 / 287) and 1,144 (`2eb05b69…`); 40,612 pairs; CPU p50/p95 per arm; lowest CP table; ≥ 6 wrong at ≥ 500 answered (≥ 2.2 %); 523 / 6 (4 + 2) and 564 / 8 (3 + 5); 83–98.6 % declined; 99.6 % needed; 2–13 in-scope wrong; Larson 40.3 % / 59.2 %; Podolskiy 11.6 → 6.8 | RESULT_Z13_SMALL_ATTEMPT2.md | d92d0bcf |
| 17 primary papers; design 1; the LTT recommendation | RESEARCH_Z13_SMALL_ATTEMPT2.md | d92d0bcf (first written at 4ff2d19e) |
| E1 (40 items, positional fill), E2 (38,640 tokens, batches of 10) | DEVIATIONS_Z13_SMALL_2.md | 2b936a13 |
| M1–M4, brief `af7da907…` | AMEND_Z13_SMALL_2_1.md | 5067ac1a |

Literature figures were checked again on 2026-12-26 against the extracted texts of the papers:
- Larson et al., Table 2: BERT out-of-scope recall Full 40.3 and OOS+ 59.2.
- Podolskiy et al., Table 2: CLINC150 FPR@95OOD, RoBERTa MSP 11.6 ± 2.4 and RoBERTa Maha 6.8 ± 0.8.
- Zhang et al., Introduction, finding 1: "much less robust on ID-OOS than on the in-scope and OOD-OOS examples".
