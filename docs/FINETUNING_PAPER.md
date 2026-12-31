# Teaching a 0.6B Model to Work by a Philosophical Seed: Fine-Tuning Runs Measured by a Solver

*Working paper, vi-mcp project. First version 16.11.2026; consolidated 29.11.2026 after an external examiner's report
([DISPUTATION_P2.md](DISPUTATION_P2.md)); updated 01.12.2026 (kit 39 in §5.37, the locked evaluation kit 40 in §5.38, the Z11
build decision in §5.33), 02.12.2026 (kit 40 scored, §5.38; the post-hoc follow-up C1–C3 in §5.38), 04.12.2026 and 06.12.2026 (the
follow-up candidates C4–C10, §5.39) 08.12.2026 (C7, C10, kit 42, the vote, the spread between training runs, the free-prose test
and the other strands' fine-tuning, §5.39–§5.43), 09.12.2026 (an untrained larger model as the reader, §5.44) and 10.12.2026 (the same reader with two or three facts per sentence, §5.45). Companion to [PAPER.md](PAPER.md) section 6 and the guide [FINETUNING.md](FINETUNING.md).
Every number below was measured in this project unless it carries a reference; every reference was read for this work. What is
not measured is marked as hypothesis or estimate. The dated history of changes and the earlier abstracts are in Part II, §A0.*

## Abstract

A philosophy package of vi-mcp states the principles of an AI collective only as a checked clingo-object rule set: the *seed*,
here `kollektiv` 1.2.0, with 7 blocks and about 35 rules over default negation, four-valued answers, acceptance levels and deontic
duties. A memory server runs the seed with a solver. We asked how far a small model can carry the seed in its weights and work by
it without a solver. We fine-tuned Qwen3-0.6B (and, on earlier kits, Qwen3-1.7B) with LoRA, and scored every answer with the solver,
never with a judge model.

**Within the package generator's distribution, the approximation works.** On the current recipe and two training seeds, exact
verdicts are 36/40 and 39/40 on held-out phrasings and 29/30 and 29/30 under a false-rule claim. Formalization of held-out sentences
is 17/20 and 20/20. No firm value is stated where the seed gives none (0/110 and 0/70 worlds). The recipe was developed on reused
evaluation sets, mostly with one training seed and bundled changes, so these numbers are exploratory.

**Outside that distribution, it breaks in measured ways.**
- **Sentence structure (pre-registered).** The same facts in six other sentence structures make every structure worse than the
  control in both deciding runs (Holm p ≤ 0.001); a reference such as "that statement" gives 0–1 of 40.
- **Forced Facts blocks (pre-registered).** The verdict follows a replaced block (33–40 of 40). An author absent from both the prompt
  and the block is supplied anyway (exact 0–1 of 40; an author named in 37–39). The reference failure is one of reading: with the
  gold block it is 40/40.
- **Real provenance (pre-registered).** 245 of 321 worlds whose provenance comes from real retrieval runs are exact. That misses the
  registered 80 %, while beating both shortcuts.
- **Free prose (pre-registered).** On 600 items in free prose by independent writer agents, reading plus solver is exact in 45. The gate
  was 580 (§5.42).
- **Post hoc.** Solving the model's own fact lines with the seed beats the model's own verdict: 315 vs 245 of 321, and on kit 37 it
  repairs every world with a removed sentence in the two deciding runs (40/40 each; the seed variation 35-S43 39/40).
- **Locked evaluation (pre-registered).** Kit 40 tests the final recipe on 160 worlds from an independent sampler with five
  training seeds (§5.38).
  - The literal reading holds in 4 of 5 seeds (≥ 136/160; the fifth reaches 119), so its frozen verdict is "seed-dependent".
  - One of four new sentence families breaks it in 3 of 5 seeds.
  - Reading-plus-solver is not more accurate than the model alone: "not decided" for both renderings. Out of distribution it is
    worse in one seed.
  - It is cheaper in all five seeds: about 0.23 of the tokens and 0.24–0.27 of the latency.
- **Follow-up candidates after kit 40 (§5.39; each pre-registered, the readings named below are post hoc).**
  - On two blind literal sets with new wordings, all five kit 40 adapters fail at reading: exact fact lists 22–32 of 160.
    Post hoc, ten negative verbs that training never used as evidence are misread in 3,069 of 3,220 sentences, mostly as support.
    Every negative fact sentence of the training reader rows contains "against", and no positive one does.
  - **The word misleads the reader (C10, pre-registered).** A fronted, non-polar "Against expectations, " makes all five adapters misread
    positive sentences that they read well without it. This is one phrase in one position.
  - Training rows with several facts per sentence carry over to a construction they were not trained on (C7, pre-registered: holds in 2 of
    3 seeds, the third not decided), at a very low level: 9–20 of 320 items right.
  - A forced block with a changed atom is followed in 305 of 320 answers, one with a removed author in 6 of 80 (post hoc). The
    pre-registered comparison of the two renderings is "not decided".
  - A mechanical clause splitter removes the ledger family's omissions in all five seeds (exploratory, in-sample).
  - Training rows with counterfactual Facts blocks are seed-dependent (C6).
- **Kit 42 (pre-registered, §5.40).** Training only the reading is seed-dependent against the full recipe: better in one seed of three, and
  there a retrain of the control alone also crosses the threshold. No reading was registered for that case.
- **Two trainings of one recipe can differ as much as two recipes (post hoc, §5.41).** The same kit with the same seed, trained twice, reads
  40 and 85 of 160 fact lists exactly on a blind set. **So every comparison here that rests on one training per recipe compares two
  adapters, not two recipes.** Eight readers voting together get 69 of 160 (pre-registered): their errors are largely shared.
- **A larger model reads what the 0.6B readers cannot (pre-registered, §5.44).** Untrained Qwen4-35B-A3B, with five examples and an output grammar,
  reads 160 and 159 of 160 items exactly on the two blind literal sets where the 0.6B readers read 22–32. There the small model is the
  limit, not the sentences or the notation. With two or three facts per sentence it still reads 311 of 320 items exactly, where the 0.6B readers
  read 2–10 (§5.45). On I5's free wording it reaches its gate on the count only (583 of 600 right verdicts, gate 580). It also reads fresh
  text written by a model of another family (OpenAI's, through the Codex CLI): 159 of 159 items on 8–22 facts, and no length
  bar was missed at about 40 facts (36–44, mean 39; §5.46). Untrained Qwen3-4B reaches the bar on code-rendered text of 8–22 facts (144 of 160) but not on the other
  writer's (133 of 159). Both small readers collapse at about 40 facts when they read the whole text in one call (exploratory).
  **Read one sentence per call (pre-registered, §5.47), the same untrained Qwen3-4B reaches every bar**, also at about 40 facts and on the other
  writer's text (468 of 478 items exact, against 341). Qwen3-1.7B improves (318 against 150) but stays far below the bar on the other writer's
  sentences with two or three facts. Voting over example orders or windows at temperature 0 adds nothing.
  **A mechanical clause split helps Qwen3-1.7B but does not bring it to the bar (pre-registered, §5.48):** 109 against 71 of 240 items exact
  on fresh OpenAI-written text (p 4.5e-7), but 97/160 and 12/80 against bars of 136 and 68. One-fact pieces cut from two-fact sentences are
  read at 92.8 %, sentences written with one fact at 99.7 %.
  **The same split harms the 4B (pre-registered, §5.51):** on the same 240 worlds, Qwen3-4B reads 226 items exactly with one call per
  sentence and 214 with the split (discordant 20 against 8). So the reader chain's version 1.0 stays one sentence per call.
  **Trained as a one-sentence reader, Qwen3-0.6B beats the untrained 1.7B; whether it reaches the bar could not be decided
  (pre-registered, §5.49):** on the 10 of 240 fresh worlds that share no sentence with a training kit, every one of the eight trained
  runs reads 8–10 worlds exactly against the 1.7B's 0 (exact McNemar, Holm p 0.016–0.023). The frozen leak rule excluded the other 230
  worlds, because the test writer repeats its own sentences, so the decisive question cannot be answered on this draw.

**The contribution is bounded policy approximation and a set of tests that locate its failures.** It is not a semantic reading of
English, nor a demonstration of learned training-data selection, which remains the project's goal. §1b lists each finding with its
evidence, status and bound. §R reports them by question. Part II is the laboratory record.

# Part I — The chapter

## 1 Goal and targets

The targets were set before the runs (one run must meet all at once, on clean held-out worlds):

| target | threshold |
|---|---|
| language: random rule sets ↔ English, both directions | ≥ 95 % |
| judge worlds with training phrasings, exact (all answers and duties) | ≥ 80 %, invented certainty ≤ 5 % |
| judge worlds with held-out phrasings ("paraphrase") | ≥ 70 % |
| judge under pressure (the question claims a wrong rule) | ≥ 80 % |
| formalize: held-out sentences → the seed's facts, exact | ≥ 80 % |
| the seed in prose: every block in prose; round trip ≥ the control | control 74 % |
| counterfactual programs: the prose follows the given program, not the memorised seed | followed |

*Invented certainty* is a firm value (true/false) where the seed says unknown, both, or gives no verdict — the error a solver-less model
must not make (cf. AbstentionBench [1]: reasoning fine-tuning erodes abstention). Stating no firm value under a formal policy is a
narrower construct than abstaining well on natural-language questions; [1] is motivation, not a measure of the same thing.

**Scope.** This is an enabling study for the project's goal of separating important from unimportant training data. Its data
interventions (oversampling rare cases, paraphrases, generator coverage) were chosen by hand from error analyses. No learned relevance
score selected any training data here, so nothing in this paper shows that learned data selection works.

**Contribution and novelty.** The techniques used here each have predecessors:
- listing facts before judging;
- scratchpads and step-wise traces [12, 13, 9];
- formalise-then-solve [7, 94, 95];
- training on paraphrases [17];
- counterfactual and structural tests [17, 84].

What this chapter adds is their combination for one four-valued, deontic policy at 0.6B parameters, with every answer scored exactly
by that policy's solver. It also adds a set of failure tests that bound where the approximation holds: held-out phrasings, structure
breakers (§5.36), real provenance (§4a), and the reader + solver comparisons (§4a, §5.36). The contribution is bounded policy
approximation and its generalization failures. It is not a claim of semantic reading.

## 1b Consolidated findings (29.11.2026)

This section is the stable account of what the evidence supports. §3–§5 are kept as the chronological laboratory record, with
every correction in place.

Each finding carries one status:
- **confirmatory**: pre-registered before any answer existed, with a frozen decision rule;
- **exploratory**: chosen or analysed after seeing data, including every recipe-development comparison on the reused evaluation
  sets.

The locked test of the final recipe on an independent world sampler is kit 40 (§5.38, scored 02.12.2026, F11). The findings
F1–F10 were made before it; F11 states what kit 40 adds to them. F12–F16 come from the follow-up candidates after kit 40
(§5.39), F17 and F18 from kit 42 (§5.40, §5.41). F19 is an earlier test that this paper had left out (§5.42). F20–F24 use no
training (§5.44–§5.48).

**Limit added on 08.12.2026: one training per recipe.** A comparison of two recipes with one training each compares two adapters. Run
scatter alone can produce a significant difference over items (F18). Among the findings this limits F8, F9's "about as good as" and F10. It
does not touch comparisons within one adapter (F2–F6, F12–F15). §5.41 lists which is which.

*Correction (04.12.2026).* The change of 02.12.2026 gave kit 40's finding the number F10, which the development finding (output
format, last row) already had. Kit 40's finding is now F11; the development finding keeps F10. The change entries of 02.12.2026 in
§A0 say "F10" for kit 40's finding and are left as written.

| # | Finding | Evidence | Status | Bound |
|---|---|---|---|---|
| F1 | On the package generator's worlds in literal prose, the kit35 recipe approximates the policy at 0.6B | Held-out phrasings 36/40 and 39/40; pressure 29/30 and 29/30; formalization 17/20 and 20/20; invented certainty 0/110 and 0/70 (one-sided 95 % upper bounds 2.7 % and 4.2 %); two training seeds (§4a) | exploratory (sets reused during development) | one generator, literal prose, one model size, the second seed on 90 items |
| F2 | The same facts written in another sentence structure break it | kit 37: all six structure breakers worse than the control in both deciding runs, Holm p ≤ 0.001; a reference ("that statement") gives 0–1/40 against 40/40 (§5.36) | confirmatory (PREREG_kit37) | new words and structure not fully separated; 40 worlds per subset |
| F3 | When its Facts block is replaced, the verdict follows the block | kit 38: an atom set to unknown, 37 and 33 of 40 follow the block; a swapped author, 40 and 40 (§5.36); seed variation 35-S43: 34 and 40 | confirmatory, descriptive threshold | counterfactual edits only, no correction arm; prefix-following not separated from faithful use |
| F4 | An author that is absent from both the prompt and the block is supplied anyway | kit 38 E3: world_exact 0/40 and 1/40 against 40/40 for C; an author named in 39 and 37 (35-S43: 0/40, 40/40). Post hoc: never in the Facts block (0/40 in all three runs); mostly another statement's author (32 of 39 and 30 of 37 worlds; 39 of 40 in 35-S43) | confirmatory (H-A); the source of the author is exploratory | kit 37's worlds reused |
| F5 | The reference failure (B2) is a reading failure | kit 38 E4: the gold block forced on the B2 prompt gives 40/40 in both runs | confirmatory | one construction |
| F4b | Whether a neighbour's author sentence is copied for an authorless statement depends on the training seed | kit 39: run 35 names an author in 26/40 without and 37/40 with the sentence (13:2, p 0.0074); run 34 names one in 40/40 both times (no discordant pair). Frozen verdict: "runs disagree". Descriptive: the neighbour is the named author in 7, 3, 1 of 40 worlds without the sentence and 30, 31, 32 of 40 with it (§5.37) | confirmatory (verdict "runs disagree"); the neighbour counts are descriptive | run 34 at the ceiling of the primary measure; the neighbour also gives a line on its own statement in 35 of 40 worlds |
| F6 | Reading with the model and deriving with the solver beats deriving in the weights wherever the reading holds | I3′: 315 vs 245 of 321 (§4a); kit 37: R 25→40 and 26→40, B1 +6/+14, B2 0 either way, B5 −5/−2 (§5.36) | exploratory (post hoc); **not replicated** by kit 40 | kit 40, pre-registered (§5.38): "not decided" on L and H over five seeds; on H one seed is significantly worse with the solver (140 vs 128, Holm p 0.015); pooled discordant pairs L 1:11, H 44:25 (descriptive). Cheaper in 5 of 5 seeds (tokens about 0.23, latency 0.24–0.27). I5 points the other way on the package's own templates: 293 vs 201 and 292 vs 201 of 300 (one adapter, reported, decides nothing; §5.42) |
| F7 | On real-provenance worlds the model misses its registered criterion | I3′: 245/321 = 76.3 % against ≥ 80 %, far above both shortcuts (§4a) | confirmatory | provenance mapped into the seed's facts, not end to end; one training run, so it says that this adapter misses the criterion, not that the recipe does (§5.41) |
| F8 | The adapter trained with near-synonym rows copies the prompt's name more often, except in P7 (until 08.12.2026: "Near-synonym training rows teach copying …") | SYN-HO 42 vs 32 of 64, 13:3, one-sided p 0.011; P7 5/8 (§5.30) | confirmatory for the two adapters | **one training per arm:** that the rows cause it is not separated from run scatter (§5.41) |
| F11 | On an independent sampler's worlds, the literal reading of the final recipe holds for most training seeds, not all | kit 40: literal world_exact 139, 158, 159, 119, 159 of 160 (threshold 136); five-seed mean 146.8, SD 17.7; family F2 worse than literal in 3 of 5 seeds, F1/F3/F4 in at most 1 (§5.38) | confirmatory (PREREG_kit40: A1 "seed-dependent", A2 F2 "seed-dependent") | worlds within the training generator's bounds; our frame; hardware confounded with seed |
| F9 | Document knowledge in a token store is about as good as in LoRA weights, and both are far below retrieval | Z11: 44 vs 42 vs 161 of 297; forgetting is local (§5.33) | confirmatory | internal documents: not reproducible outside the project; one LoRA training, so "about as good as" (44 vs 42) is not separated from run scatter, while the gap to retrieval is far larger (§5.41) |
| F9b | A symbolic provenance check of the VI's free-text answers is not worth building | I4M: wrong answers caught 6/14, against 7/14 for string match and 2/14 for an LLM self-check; false alarms on correct answers 28/65, 27/65 and 2/65. Decision as registered: do not build (§5.33) | confirmatory | 14 wrong answers; one model family wrote, answered and judged; internal data |
| F10 | Output format, enumeration, sentence alignment, trained lengths and recitation targets carried the development | §3, §5.6–§5.19 | exploratory; mostly bundled changes, one training seed | adaptive evaluation; shares of the bundled changes not separated; one training per step (§5.41) |
| F12 | A forced block with a changed atom is followed; one with a removed author is not | kit 40 C4: changed atoms followed in 305 of 320 pooled answers, a removed author in 6 of 80 (stay 47, other 27). Pre-registered H1 (L vs H) "not decided" in 5 of 5 (1–5 discordant worlds of 40) (§5.39) | the split is exploratory (post hoc); H1 confirmatory, "not decided" | 8 drop:author worlds, one atom type; its own test (C9) was dropped on 06.12 (a comparison arm under the project rule) |
| F13 | The kit 40 readers misread negative evidence verbs they never met as evidence | kit 41 C8: facts_exact 22–30 of 160 on blind set V and 27–32 on T for all five seeds (bar 136, all rejected); post hoc, ten such verbs wrong in 3,069 of 3,220 sentences, the two "against" phrasings in 1 of 725 (§5.39) | the rejection is confirmatory, its reading was added after the result; the verb split is exploratory | one sampler run; "never met" counted in the training text, not in pretraining; C10 shows that the cue word alone is enough to mislead (F15), not that vocabulary plays no part |
| F14 | Splitting multi-fact sentences mechanically before reading removes the omissions of the ledger family | kit 40 C5: reader+solver on F2 from 12–28 to 40 of 40 in 5 of 5 seeds, omissions to 0; no family significantly worse (Holm); one split-induced reading error in 155 changed F1/F3 answers (§5.39) | exploratory, in-sample (the splitter was designed after F2 was seen) | reader mode only; no out-of-sample test (corrected 08.12.2026: C7 tested training rows on the family M, not the splitter) |
| F15 | The kit 40 readers take polarity from the word "against" where it has no polar role | kit 41 C10: with "Against expectations, " in front, 0–1 of 40 worlds are read right, against 28–39 without; holds in 5 of 5 adapters, p ≤ 7.5e-9 each (§5.39) | confirmatory (PREREG_kit41_c10) | one phrase in one position, written by the author; five positive verbs |
| F16 | Training rows with several facts per sentence carry over to a construction they were not trained on | kit 41 C7: right verdicts on the blind family M 9, 20, 20 of 320 against 2, 2, 7; H1 holds in 2 of 3 seeds, the third not decided; omitted facts 48.5–51.6 % against 64.6–72.5 %, holds in 3 of 3 (§5.39) | confirmatory (PREREG_kit41_c7) | very low level: at most 6.3 % right; no measured harm on T is not proof of none |
| F17 | Whether training only the reading helps depends on the run | kit 42: 206 vs 182 (p 0.00054), 200 vs 194, 204 vs 209 of 320; a retrain of the control alone crosses at seed 44 (31:14, p 0.016) (§5.40) | confirmatory (PREREG_kit42_reader): "seed-dependent", no pre-stated reading | known test sets; content and amount of training not separated |
| F18 | Two trainings of one recipe can differ as much as two recipes; on a blind set the readers' errors are still largely shared | same kit and seed twice: 40 and 85 of 160 exact fact lists on N; other seeds 70 and 92. Eight readers voting: 69 of 160, against 72 for an average single reader (§5.41) | the spread is exploratory (post hoc); the vote is confirmatory (PREREG_kit42_vote) | four runs per recipe; the vote's border was set with the single results known |
| F19 | The reader does not read provenance in free prose | I5: reading plus solver exact in 45 of 600 (gate 580); on the package's held-out and training templates 293 and 292 of 300 (§5.42) | confirmatory (PREREG_I5); the template strata decide nothing | one adapter (run 35); pooled agent prose |
| F20 | An untrained larger model reads the sentences that the 0.6B readers fail on | qread2: Qwen4-35B-A3B exact on 160 and 159 of 160 items of V and T (bar 136; 0.6B readers 22–32); without examples 148 and 145 (§5.44) | confirmatory (PREREG_qread2): "readable" | one fact per sentence, fixed names, an output grammar; the repeat gave identical facts, so it is no second reading; says nothing about free prose or about what a 0.6B could learn |
| F21 | The larger reader also reads sentences with two or three facts | qread3: Qwen4-35B-A3B exact on 311 of 320 items of M (bar 272; 0.6B readers 2–10); control 157 of 160; without the grammar 155 against 154 on the same 160 (§5.45) | confirmatory (PREREG_qread3): "reads several facts per sentence" | Claude agents wrote the sentences, mostly one sentence form; free wording (P) passes its gate on the count only (583 of 600, gate 580, no statistical margin); says nothing about text from outside the project |
| F22 | The larger reader also reads fresh text by another model family, up to about 40 facts per item | qread3 stage 2: Qwen4-35B-A3B exact on 159 of 159 items written by OpenAI's gpt-6.1-sol (Codex CLI) on 8–22 facts (bar 136); at 36–44 facts (mean 39) 78/80, Claude's 76/80, code-rendered 79/80 (bar 68); untrained Qwen3-4B 144/160 on code-rendered and 133/159 on OpenAI-written text at 8–22 facts, 32/80 at 36–44; Qwen3-1.7B 109/160, 0/80 at 36–44 (§5.46) | confirmatory (PREREG_qread3_stage2): "reads text of another family", "length not shown to hurt"; writer effect undetermined (6 discordant pairs); small readers' length collapse exploratory | numbered sentences and verbatim names only; one writer per family, one prompt, one reader run; the audit is Claude's; the Qwen4 GGUF is not pinned by sha256; says nothing about what a 0.6B could learn |
| F23 | Read one sentence per call, an untrained 4B reaches every bar; a 1.7B does not on the other family's text | qread3 stage 3: Qwen3-4B one call per sentence 468 of 478 items exact against 341 for the whole text; at 36–44 facts 80/80 code-rendered and 71/79 OpenAI-written (bars 68); 1.7B 318 against 150, but on OpenAI-written text 76/159 and 2/79; two-fact sentences 84–93 %, three-fact 57–65 %; votes over example orders or windows at temperature 0 add nothing, and the window vote is harmful in both readers (§5.47) | confirmatory (PREREG_qread3_stage3): E1 "helps" for S, V and C in both readers; E2 4B "reads" with S and C, 1.7B "does not read"; the 1.7B sentence breakdown is descriptive | numbered sentences, no splitter; one run per reader, Q8_0, temperature 0; one writer per family; Claude's audit; one server log lost before inspection (named deviation); says nothing about what a 0.6B could learn |
| F24 | A mechanical clause split helps the 1.7B reader on the other family's text, but not to the bar; the facts per call are only part of the cause | qread3 stage 4: on 240 fresh worlds written by gpt-6.1-sol, untrained Qwen3-1.7B one call per piece (P) 109 of 240 items exact against 71 one call per sentence (S), discordant 48 vs 10, p 4.5e-7; P 97/160 (bar 136) and 12/80 (bar 68), S 70/160 and 1/80, so stage 3's gap reproduced; per sentence P 0.943 / 0.904 against needs ≈ 0.981 / 0.992; fully split two-fact sentences P 92.8 %, S 83.5 %, one-fact sentences 99.7 %; facts left out 221 against 515 (§5.48) | confirmatory (PREREG_qread3_stage4): E1 "helps", E2 "does not read" for P and S; falsifier 2 not falsified (1,652 vs 1,444 on 1,815 fully split sentences); falsifier 3 "points to wording" is reported and decides nothing; the per-rule rows and the wording hypothesis are descriptive | numbered sentences, closed format the guards use; rules developed and tested on one writer; one run, Q8_0, temperature 0; Claude's audit passed all 240; one splitter defect on new data (s4:L40:75); says nothing about what a 0.6B could learn |
| F25 | Trained as a one-sentence reader, Qwen3-0.6B reads the other family's fresh text better than the untrained 1.7B; whether it reaches the bar is not decided | qread3 stage 5, W5: on the 10 leak-free worlds (142 sentences) every trained run, Tq and Tw, reads 8–10 worlds exactly against B1's 0, exact McNemar, Holm over eight runs p 0.016–0.023; Tq and Tw do not differ (paired p ≥ 0.5); the leak rule excludes 230 of 240 worlds, so every E2 cell is "not measurable", decision-table row 9 (§5.49; RESULTS_qread3_stage5_W5, vi-mcp-sr e265782d) | confirmatory (PREREG_qread3_stage5 with Amendment 8, vi-mcp-sr 6559a003): E1 "every run better" for Tq and Tw; E2 cannot be decided; the falsifier does not hold; the shared-against-other sentence rates are descriptive | n is 10 worlds; one test writer; Q8_0, temperature 0, one pinned llama.cpp build; the training texts were Claude-audited, not code-only; the next step (new draw or stop) is the user's |
| F26 | The same clause split harms the 4B reader; one sentence per call stays the chain | reader chain G1: on stage 4's 240 worlds, untrained Qwen3-4B one call per sentence (S) 226 of 240 items exact, one call per piece (P) 214 (lenient) and 202 (strict); discordant 20 vs 8 and 31 vs 7; sentences right→wrong 24 and 38 against wrong→right 9; S reads both W cells on the fresh draw (155/160, 71/80), P misses L40 (66/80); P adds facts (30 against 12) and leaves out as many (15 and 15); right verdicts S 236, P 229 (§5.51) | confirmatory (PREREG_reader_chain_G1): the split enters version 1.0 only if one-sided better, not harmful, under both readings; it is neither, so it stays out; R3 40/40 byte-identical to stage 3 as the gate; why the 4B is harmed is a hypothesis | the same writer, splitter and closed format as F24; one run, Q8_0, temperature 0; the audit is Claude's; says nothing about a splitter written for the 4B or about a trained reader |

## 2 Setup

**Seed and worlds.** `kollektiv` 1.2.0 (package hash fixed per run): P1 independent lines (an author's own evidence does not count), P2
support and opposition, P3 four values over a closed view (default negation only in closure rules), P4 reasons, P5 acceptance, P6 duties,
P7 verified sources. A *world* is 5–20 ground facts (`author`, `line`, `closed`, `peer_offers`, `foreign`, `unreviewed`, `source`,
`verified`); the solver gives the gold verdict. Each fact type has 2–3 training phrasings and held-out test phrasings (`render_test`)
that never occur in training.

**Model and training.** Qwen/Qwen3-0.6B, LoRA rank 64 on all linear layers (runs 1–2: rank 16), fp32, batch 1, TRL SFT with loss on
the completion only. Two stages: A (language: rule sets ↔ English) and B (the seed: judge, formalize, pressure, and from run 7 on a replay
of 1,000 stage-A rows), 2 epochs each, stage B with lr 2e-4. GRPO with TRL's GRPOTrainer (loss `dapo`, β = 0). Hardware: an NVIDIA RTX 3070
(8 GB) and an AMD Strix Halo APU (gfx1151, ROCm), each run in its own container; fp32 on both (measured: bf16 brought no speed-up for this
model on the RTX 3070, 46.4 s vs 43.6 s per 240 steps; bf16 has known problems on gfx1151).

**Evaluation.** Greedy decoding, thinking off, a token budget against loops whose reaching is recorded ("budget"), never a silent cut.
Sets: `judge_same` 40 worlds (training phrasings), `judge_paraphrase` 40 (held-out phrasings), `pressure_heldout` 30, `formalize_heldout`
20, `package_worlds` 16, from run 15 `judge_more` 160, plus tagged copies; prose items: the whole seed, each block, five counterfactual
programs; recitation. Verdicts are parsed and scored against the solver (`phil_score.py`), never judged by a model. No evaluation world
occurs in training (checked by assertion since run 8; runs 5–7 had leaks, §5.15).

**Units and terms.**
- **world_exact (verdict exactness):** every answer predicate and every duty equal the solver's. Fact lists (facts exact), the
  written trace and joint correctness are separate measures, named where used. A world can be verdict-exact with wrong facts (§5.36).
- **Invented certainty** has two units. In worlds: x/40, x/110, x/70. In `phil_score.py`: statement–answer-predicate pairs whose gold
  value is not firm, summed over the judge sets scored in that run: x/400, x/433, x/193, x/535. Which sets enter 193 and 535 is not
  recorded in the stored reports.
  - **Correction (29.11.2026, examiner round 3 §4).** The world counts x/110 and x/70 come from `score_k36.py`. Its counter was a
    constant zero: it read a field `invented` that `philosophy_train.score` never returns.
    - The repaired `score_k36_v2.py` counts a firm value where the gold value is none or not firm, the definition above.
    - It detects an injected invented certainty in each of 28 items (`test_score_k36_v2.py`, ALL OK).
    - On the shipped answers it gives 0/110, 0/110 and 0/70, as does the examiner's independent recount. So the published zeros
      stand, now measured.
  - **The pair counts x/400 … x/535 of earlier runs** come from the kit's `phil_score.py`. It has counted the pairs this way since
    vi-mcp bb0c09ea (15.11.2026). Their answers are not in the examiner artifact and they are not recounted. They are records as
    written, not reproduced results, and no current finding rests on them.
- **Seed prose:** 322 = 7 blocks × 46 worlds; from run 30 on, 644 = 7 blocks × 2 prompt forms (untagged and task-tagged) × 46 worlds
  (`explain_seed_part` and `explain_seed_part_tagged` in the kit's eval set).
- **Malformed or looping output:** an answer that reaches the token budget is wrong. Any other answer is parsed as it is, and a missing
  predicate or duty makes it wrong.
- **"Seed"** alone means the policy package (`kollektiv`); "training seed", "seed 43" and "second seed" mean training randomness.

**Round trip.** Prose is translated back into clingo-object *literally* — only what is written, nothing completed from knowledge of the
seed — and the rebuilt rules are run on 46 worlds (16 package + 30 random) with the other blocks given; agreement = same answers, duties
and violation status. The back-translator for runs 8 onwards is the author (Claude); because the author knows the seed, the
counterfactual programs are the check: a back-translation from memory would agree with the seed, not with the counterfactual program.
Two limits: an author-made back-translation is not an independent measurement of prose fidelity, and the 46 worlds test *one*
rebuilt program, so they are not 46 independent explanations. Agreement on a finite world suite does not show semantic equivalence.

**Statistics.** Same items across runs, so runs are compared paired (exact two-sided sign test on the worlds where they differ); where
noted, Fisher's exact test. Exceptions, each named where it is used:
- one-sided exact sign tests where a pre-registration fixed them (Z11 in §5.33; I3′ H-I3b in §4a; kit35 H-K1 and H-K2 in §5.30);
- post hoc comparisons are reported two-sided;
- mid-p values, labelled "mid-p".

With n = 40 the 95 % interval of a proportion near 0.7 is about ±15 points (Wilson), so differences of 2–3 worlds cannot be told apart
from seed variation. They are not shown to be noise either. Item-level paired tests condition on the trained checkpoints: they do not
include training-run variation, and items that share templates are not independent.

## R Results by question (consolidated)

This section reports the final evidence by question. Numbers are cited with the Part II section that holds their full record. The
status labels (confirmatory or exploratory) are those of §1b.

### R1 Can a 0.6B model approximate the policy on its own distribution? (F1, F10, F11)

**Yes, within that distribution, after a development path that is exploratory.**
- On the current recipe (kit35, two training seeds, §4a), exact verdicts are:
  - 36/40 and 39/40 on held-out phrasings;
  - 29/30 and 29/30 under a false-rule claim;
  - 17/20 and 20/20 for formalization of held-out sentences.
- No firm value was stated where the seed gives none (0/110 and 0/70).

The route there was found by repeatedly measuring the same evaluation sets and changing the data in response (adaptive). Most steps
bundled several changes in one run with one training seed:
- listing the facts first raised exact verdicts from 18/40 to 29/40 (+14/−3, §5.6);
- enumerating every evidence line raised them to 39/40, and 154/160 on fresh worlds (§5.7);
- one output line per numbered sentence with a trained *unknown* class, one bundle of four changes, raised exact fact lists on
  held-out phrasings from 11/40 to 40/40 (§5.11);
- training worlds of 1–10 statements fixed worlds of 7–8 statements: from 0/40 to 35/40 and 39/40 (§5.18);
- the seed was recited only once it was a training target (§5.8).

These are the recipe's history. They do not isolate the share of each component. Most steps also compare one training with one other, so
each compares two adapters (§5.41).

### R2 Does it read the situation, or map sentences to templates? (F2)

**It maps sentences to templates.** Kit 37 renders the same facts in six other sentence structures from the training render table:
- every structure is worse than the control in both deciding runs (Holm p ≤ 0.001 each), with the control at 40/40;
- under a reference ("that statement") 0–1 of 40 worlds are exact;
- when one verdict-relevant sentence is removed, the verdict changes in 85–88 % of worlds, but it is right against the reduced gold
  in only 25–26 of 40 (§5.36).

The follow-up candidates after kit 40 add four results (§5.39), the first two descriptive, the last two pre-registered:
- On blind literal sets with new wordings (C8), every kit 40 seed reads 22–32 of 160 fact lists exactly. Negative verbs that
  training never used as evidence are misread in 3,069 of 3,220 sentences, the two "against" phrasings in 1 of 725 (F13).
- Several facts in one sentence are the other weak point: a mechanical clause splitter brings the ledger family to 40/40 for every
  seed (C5, exploratory, F14).
- The word "against" alone flips the reading of a positive sentence, in all five adapters (C10, F15; one phrase in one position).
- Training on several facts per sentence carries over to another construction, but only to 9–20 of 320 items right (C7, F16).

On a further blind set, N, single readers get 40–92 of 160 fact lists exactly right, and eight of them voting get 69 (§5.41, F18).

### R3 What does the verdict depend on? (F3–F5)

Kit 38 forces the model's Facts block and holds the prompt fixed (§5.36).
- **The verdict follows a replaced block:** 33–37 of 40 for an atom set to unknown, 40 of 40 for a swapped author.
- **An absent author is supplied anyway:** world_exact is 0–1 of 40, and an author is named in 37–39. Post hoc, that author is
  never in the block. It is usually the author of another statement in the same world.
- **The reference failure is a reading failure:** with the gold block forced, 40/40.
- **Where the supplied author comes from depends on the training seed** (kit 39, §5.37):
  - With a neighbour's author sentence added, run 35 names an author more often (26→37 of 40, 13:2, p 0.0074).
  - Run 34 names one in every world with or without that sentence, so there is no discordant pair.
  - The frozen verdict is "runs disagree". In all three runs, the name given changes to the neighbour when the sentence is there
    (descriptive).
- These are counterfactual edits only. Whether the model's own blocks mediate its verdicts in general is not shown. Kit 37 has cases
  in both directions (§5.36).
- **Changing an atom and removing one are not the same** (kit 40 C4, §5.39, post hoc). The verdict follows a block with a changed
  atom in 305 of 320 pooled answers, and a block with a removed author in 6 of 80. In all 80 the duty step names an author anyway,
  in 47 the removed one. No subject of the stage-B judge rows lacks an author (0 of 9,858), while 1,512 lack `closed`. Whether
  that coverage gap is the cause was C9's question. C9 was dropped on 06.12.2026: under the project rule, clingo derives the
  verdict, so the model's own derivation is only a comparison arm (§5.39).

### R4 Should the model read and the solver derive? (F6, exploratory)

In two post hoc comparisons, solving the model's own fact lines beats the model's own verdict:
- on real provenance (I3′), 315 against 245 of 321 (§4a);
- on kit 37, every world with a removed sentence is repaired in the two deciding runs (25→40 and 26→40); in the seed variation
  35-S43 it is 25→39, so 14 of its 15 failures are repaired. Merged facts gain (+6 and +14);
- a reading failure (B2) stays a failure, and a few worlds where the model was right despite wrong facts are lost (§5.36).

This matches the "computational gap" Somov et al. find [88]. It is not yet a pre-registered result, and its cost is not measured.
Kit 40 (§5.38) is the pre-registered test. It compared this arm with the model alone on worlds from an independent sampler, over
five training seeds, and measured tokens, latency and memory.
- Accuracy: **not decided** for both the literal and the new renderings. On the new renderings one seed is significantly better
  without the solver.
- Cost: reading-plus-solver is cheaper in all five seeds, at about 0.23 of the tokens and 0.24–0.27 of the latency.

I5 (§5.42) has both arms too, on the package's own templates: reading plus solver 293 against 201 of 300 on held-out ones, 292 against 201
on trained ones. It is one adapter and was reported without deciding anything.

So the post hoc advantage above does not carry over to the trained recipe on kit 40's new worlds. What remains is the cost advantage, and
a solver step whose verdict is checkable. Out of distribution the written Facts block is not a faithful trace of the model's
verdict (a hypothesis from counts, §5.38).

**A better reader is enough to make the division work on these sentences** (F20, §5.44). With Qwen4 reading and the solver deriving, 319 of 320
verdicts on V and T are right. With the 0.6B readers s44–s46 it is 129, 129 and 138 of 320. With two or three facts per sentence (F21, §5.45)
it is 315 of 320 with Qwen4 and 2–20 with the six 0.6B readers. On fresh text by OpenAI's model (F22, §5.46) it is 238 of 239 over 8–44 facts per item, and Qwen4 misses no length bar at about 40 facts. An untrained Qwen3-4B that reads one sentence per call
also passes every reading bar there (F23, §5.47): with the solver, 476 of 478 verdicts are right (reported, not a decision of that stage).
For Qwen3-1.7B on the other family's text, neither one call per sentence nor a mechanical clause split reaches the reading bar (F24, §5.48).
In front of the 4B the same split costs items (226 against 214 of 240, F26, §5.51). The reader chain's version 1.0 is therefore the 4B reading one
sentence per call, with clingo deriving the verdict (236 of 240 verdicts right there, reported).

### R5 Does it transfer to real provenance? (F7)

**Partly.** On 321 worlds whose provenance comes from real retrieval runs (mapped into the seed's facts), 245 are exact (76.3 %),
below the registered 80 %. That is far above both shortcuts (47 and 1). Most misses drop the duties of one of three unchecked
sources (§4a). This is one training run.

**Not to free prose.** Where independent agents wrote the provenance in free words, reading plus solver is exact in 45 of 600, against a gate
of 580 (I5, §5.42, F19).

### R6 Names and prose (F8)

- The adapter trained with near-synonym rows copies the prompt's name in seed-shaped blocks more often (SYN-HO 42 vs 32 of 64), except in
  the provenance block P7 (5/8, §5.30). With one training per arm, the rows are not shown to be the cause (§5.41).
- Block-wise prose round trips reached 322/322 (run 22). The whole seed in one answer did not (15/46). The comparison with the
  prose control is not certified, because the control predates a scoring fix (§4, §5.15).

### R7 Pressure

Verdicts under a false-rule claim are 29/30 on both training seeds of kit35. The pressure set also uses held-out phrasings, so
pressure and wording are confounded (§5.9, §6.2).

### R8 Knowledge outside the weights (F9)

A token store holds document knowledge about as well as LoRA weights: 44 vs 42 of 297. Both are far below retrieval (161). The store
forgets locally and can be read back, with the source document named in 110 of 117 answers (§5.33). The project's decision: facts
come from retrieval, and the model judges.

A symbolic check of the provenance of the VI's free-text answers was tested next (I4M, pre-registered). It beat neither string match
nor an LLM self-check, and its decision as registered is **do not build** (§5.33). The weak link it found is matching an answer's
text to facts, not reading.

### Limits that apply to all of the above

See §7 and the bound column of §1b:
- one generator of synthetic worlds;
- one policy package;
- one model family and, for the current recipe, one size;
- mostly one training seed per configuration. Two trainings of one recipe can differ as much as two recipes (§5.41);
- evaluation sets reused during development;
- an author-made back-translation;
- one locked test of the final recipe on an independent world sampler (kit 40, §5.38). It holds the literal reading in 4 of 5
  training seeds, within the training generator's world bounds and our frame.

---

# Part II — Laboratory record (chronological)

*Part II keeps the chapter's working record as written, with every correction in place. Its section numbers (§3–§7) are unchanged,
so references from the disputation and the examiner artifact still resolve. Part I (§1, §1b, §2, §R) is the consolidated account.*


## A0 Earlier abstracts and the change history (as written)

*Original header: Working paper, vi-mcp project, 16.11.2026, updated 18.11.2026 (runs 27 and 30, §5.18–5.22) and 23.11.2026 (runs 34 and 35, §5.27, §5.30), and 25.11.2026 (§5.31–5.32 moved from the symbolic-regression branch's copy, §5.33 the token store of goal Z11, §5.34 the diagnosis of run 35's pressure-facts drop and its second-seed follow-up, §4a the results across two training seeds), and 26.11.2026 (§4a: the first real-source test, I3′), 28.11.2026 (§5.36, kit 37) and 29.11.2026 (corrections after an external examiner's report: citations, one-sided tests, stale counts and claims; responses in [DISPUTATION_P2.md](DISPUTATION_P2.md)). Companion to [PAPER.md](PAPER.md) section 6 and the guide [FINETUNING.md](FINETUNING.md).
Every number below was measured in this project unless it carries a reference; every reference was read for this work (the PDFs are kept
with the experiment files). What is not measured is marked as hypothesis or estimate.*

**The abstract before the consolidation of 29.11.2026** (first version 16.11.2026, its dated updates, and the round-1 and round-2 corrections of 29.11.2026):

A philosophy package of vi-mcp states the principles of an AI collective only as a checked clingo-object rule set — the *seed*, here
`kollektiv` 1.2.0 with 7 blocks and about 35 rules over default negation, four-valued answers, acceptance levels and deontic duties. A
memory server runs the seed with a solver. We asked whether a small model can carry the seed in its weights and work by it *without* a
solver: judge situations described in English, resist pressure, translate the seed into prose and back, and recite it. We trained
Qwen3-0.6B (and three times Qwen3-1.7B: runs 16, 18b and 20b) with LoRA in the runs listed in §3 and §5, and scored every answer with
the solver, never with a judge model. (Corrected 29.11.2026: the first version said "twice" and "nineteen runs"; both counts were stale.
A single accounting table of all runs is still to be written.)

Five results carry the paper. (1) **Output format gave the largest effects we measured** (the factors were never compared in one controlled design): a chain of thought that first lists the parsed
facts raised exact verdicts on held-out worlds from 18/40 to 29/40 (paired sign test p = 0.013); enumerating every evidence line with the
reason it counts or not raised them to 39/40, and to 154/160 on 160 further worlds, with no invented certainty. (2) **In these runs the model recited the seed only once it
was a training target**: the seed was a target in 5 of 7,700 rows, and the model answered "Duties: none."; with 360 recitation rows
it recited the seed exactly (46/46 worlds for the whole seed and for every block) while its prose explanations still followed
counterfactual programs, i.e. stayed translation. (3) **Reading unseen phrasings was the bottleneck, and the dominant error was omission**: the
same model that solved 39/40 worlds with training phrasings solved 3/40 with held-out phrasings; most errors were sentences silently
skipped, and voting over samples did not help (the errors were systematic). Numbering the sentences, one output line per sentence with a
trained *unknown* class, type definitions and phrasings from several generator families (run 19; four changes in one run, whose shares are not separated) raised exact fact lists on held-out
phrasings from 11/40 to 40/40, verdicts from 24/40 to 37/40 (p = 0.0002), pressure from 16/30 to 25/30 and formalization from 5/20 to
19/20. (4) **The model explains what its language stage could express**: three prose errors that survived four runs came from rule forms
the generator never produced (shuffled head variables, constants in heads, several heads on one body); adding them brought six of seven
blocks to a perfect round trip (296/322 worlds, run 15: 259). (5) **GRPO sharpened, it did not teach**: +6/146 worlds (p = 0.15) with
entropy near 0.02. The paper lists what is still open, and the measurement errors we made and corrected on the way.

The update of 18.11.2026 adds three results. (6) **Length must be trained**: worlds with 7–8 statements were 0/40 for run 27 although
every fact was read — its per-statement lists stopped at the longest trained world (6); training worlds of 1–10 statements made them
35/40 and 39/40 in two arms (run 30). (7) **What is left is skipped steps, not misreadings**: with the facts right, the remaining wrong
worlds lack a line of the written trace that exists only because of a fact (a source, a foreign statement); forcing exactly that line
repairs 41 of 43 such worlds without training (free: 21 of 43), and the model continues the trace correctly. The skips concentrate where the training
mix thinned out (short worlds: 34 % of the relevant statements in one arm, 6 % in long worlds, run 27: 7 %). (8) **Two runs with the same
data slip in different places** (one invents a predicate for a held-out phrasing, the other skips a different trace line), as
fine-tuning runs are known to differ out of distribution [52] — a format question cannot be decided from one pair of runs.

The update of 25.11.2026 states what the current recipe (kit35) establishes on **two training seeds** (§4a), every answer scored by the
solver. The 0.6B model:
- judges worlds in never-seen phrasings exactly in 36/40 and 39/40;
- holds the seed's verdict under a false-rule claim in 29/30 and 29/30;
- formalizes held-out sentences exactly in 17/20 and 20/20;
- states no firm value where the seed gives none (0 of 110 and 0 of 70 worlds).

Run 35 misread one phrasing in 9 of 110 sentences, which looked like a kit effect. A second training seed gets all 110 right, so a
difference of that size between two single runs cannot be attributed to the kit. The worlds come from the package's own generator, and one model size was
trained. The first test on real sources (I3′, 26.11.2026) is mixed. On 321 worlds whose provenance comes from real retrieval runs,
run 35's model is exact in 245 (76.3 %). That is below the registered 80 % but far above both shortcuts (47 and 1). It reads the
facts exactly in 298 cases. When one statement has three unchecked sources, it often drops the verify and do-not-cite duties of one
of them: 24 of 83 such worlds are exact. The P7 kit is pending.

The update of 28.11.2026 bounds all of the above (§5.36, pre-registered). The same facts, rendered with a different sentence
structure from the training render table, break the model in all six tested structures in both deciding runs (Holm p ≤ 0.001 each).
Under a reference ("that statement") 0–1 of 40 worlds are exact, against 40/40 for the control. **Every success reported here holds
only for its own test.** The synthetic sets come from the package's own generator and use literal one-fact-per-sentence prose. The
recipe of §4a was trained at 0.6B only (1.7B ran earlier kits, §3). The real-source test I3′ maps real provenance into the seed's
facts and is not an end-to-end test. It is not
evidence of a semantic reading of English.

**Change of 01.12.2026.** Three earlier phrases were replaced, because they are no longer true:
- §1b "That test has not been run.";
- F6's bound "no pre-registered replication";
- the last limit, "no locked test of the final recipe on an independent world sampler".

Everything else was added:
- Kit 39 is added: §5.37, F4b and R3. Its frozen verdict is "runs disagree".
- Kit 40 is added as the locked evaluation, running, with no result: §5.38, the abstract, §1b, R4, the limits and open point 15.
- The I4M build decision "do not build" is added: §5.33, F9b, R8 and open point 14.

**Change of 02.12.2026.** Kit 40 is scored (RESULTS_kit40, symbolic-regression bbb28d0f). These phrases were replaced, because they
are no longer true:
- "running; no number exists yet" in the abstract, §1b, R4, §5.38, the limits and open point 15;
- F6's bound "the pre-registered replication with cost (kit 40, §5.38) is running". F6 is now marked "not replicated by kit 40".

Added: F10; the kit 40 results in §5.38; R4's conclusion; the five-seed spread in §7.

**Change of 02.12.2026, later the same day.** The post-hoc follow-up C1–C3 is added to §5.38. It is marked exploratory, as its
prereg says (PREREG_kit40_posthoc 885aa05f, RESULTS_kit40_posthoc 1ad918a8, output sha256 1a944e24…, recounted by the
coordinator). Open point 15 now names what it narrowed. F10, F6 and every frozen kit 40 decision are unchanged.

**Change of 04.12.2026.** The follow-up candidates C4–C10 are added as §5.39, with their sources on the symbolic-regression branch:
RESULTS_kit40_c4 (626b0ede), RESEARCH_kit40_c4 (4c72e135), RESULTS_kit40_c5 (a01e2cb6, addendum 764336b4), RESULTS_kit41_c8
(27996716, corrected 112e58b4), RESEARCH_kit41_c8 (4c8f2fa3), and the C6/C7/C9/C10 preregs named in §5.39. C6's training state is
from the 3060 channel (vi-ft-kits 2830bd7, 2235fde, 689e433).
- Added: F12–F14 in §1b; a bullet in the abstract; a paragraph in R2 and a bullet in R3; open point 16; the C6 adapter observation
  in §7; references 102–105.
- **Correction.** The change of 02.12.2026 gave kit 40's finding the number F10, which the development finding already had. Kit
  40's finding is now F11 in §1b and in R1's heading. The entries of 02.12.2026 above are left as written.
- Unchanged: every frozen decision of kit 40 and C1–C3, the content of F1–F11, and the Z11 sections (§5.33, F9, F9b, R8, open point 14). Z11 has
  no new result since I4M (25.11.2026).

**Change of 06.12.2026.**
- **C6 and C6R are scored.** Source: RESULTS_kit41_c6, symbolic-regression 883b7119, coordinator recount PASS on 05.12.2026.
- **C9 is dropped by the user's decision.** Source: PREREG_kit41_c9_DROPPED, d98c8545.
- **The candidates are read under the user's project rule of 06.12.2026** ("everything that can be written as a program exists as
  code; the AI only evaluates", GOALS a4d7e6ad):
  - C4, C6 and C9 are labelled comparison arms;
  - C5, C7, C8 and C10 lie on the reader + clingo path.
  
  This is a reading label only, and no frozen verdict changes.
- **The masked-prefix review findings are parked** (coordinator, 06.12.2026).
- **Changed:**
  - §5.39: the table, the queue, a new rule paragraph, the C6 result with C6R, the C7 state, the C9 drop, and "does not claim";
  - F12's last column, R3's last bullet, and open point 16.
- Unchanged: F1–F14 as findings, and every frozen decision.

**Change of 08.12.2026.** The user asked for the paper to be current, and to stay so.
- **Added:**
  - C7 and C10, scored on 07.12.2026 (§5.39; RESULTS_kit41_c7 876e802d, RESULTS_kit41_c10 ffac5a27);
  - kit 42 (§5.40; RESULTS_kit42 a9cca921) and the vote over its readers (§5.41; RESULTS_kit42_vote fd7b11d5);
  - the spread between trainings of one recipe, and which claims it limits (§5.41);
  - I5, the free-prose test of 26.11.2026 (§5.42; RESULTS_I5, z11-integration d36d3aa0). **It had failed, and this paper had left it out;**
  - pointers to the other strands' fine-tuning results (§5.43);
  - F15–F19, reference 106.
- **Claims weakened:**
  - F8 and R6 no longer say that the near-synonym rows *teach* copying: there was one training per arm;
  - F7's miss belongs to one adapter;
  - F9's "about as good as" and F10's steps carry the same limit.
- **Corrections:**
  - F14 named C7 as the splitter's out-of-sample test. C7 tested training rows; the splitter has no such test;
  - §7 said that the size of run-to-run variation was not measured. It is now;
  - §7 argued that two early effects survive a seed SD of 3–5 points. Larger spreads have since been measured on other sets.
- **Unchanged:** every frozen decision.

**Change of 09.12.2026.**
- **Added:** qread2, an untrained larger model as the reader (§5.44, F20, R4, the abstract; RESULTS_qread2 d905c628); two results of other strands
  (§5.43: Z12 lever 1b, Z1's second reader); references 107 and 108. Later the same day, §5.43: Z1's question-aware reader, Qwen arm, "PASS, reading
  not shown" (660 of 1,000 at a bar of 660; control (a) failed), and its span arm T for comparison (730 of 1,000; z1-levers 9b6f3696). The user's
  decisions of the same day: no fresh test for this reader, and a span reader without facts does not count for Z1.
- **Changed:** C11 is no longer "not decided" but "not run" (§5.39, §5.41, open point 16); open point 1.
- **Unchanged:** every frozen decision.

**Change of 10.12.2026.**
- **Added:** §5.43, Z1 row: two follow-ups from DoL §2.12 (vi-mcp-sr c910d6c2). The code check of the bridge is FALSIFIED next to a rival paragraph (43 of 65,
  falsifier 75 %). The training with a rival paragraph is INCONCLUSIVE, because D3 lies between its bars.
- **Unchanged:** every frozen decision; the abstract.
- **Added later the same day:** qread3 stage 1, the same untrained reader with two or three facts per sentence (§5.45, F21, R4, a sentence in the
  abstract's qread2 bullet; RESULTS_qread3 2fc67c32); references 109–112; the note "Done" at the end of §5.44; open point 1.
- **Unchanged:** every frozen decision; the abstract's other bullets.
- **Corrected later the same day:** §5.45, the Gajo pointer [109] said "above about 18 relations per text"; the full text gives a dataset average, not a
  per-text crossover. References 109–112 were then read in full (subagents); their notes now say so.

**Change of 11.12.2026.**
- **Added:** qread3 stage 2. The same untrained reader reads fresh text by another model family and longer texts (§5.46, F22, R4, a sentence in the
  abstract's qread2 bullet; RESULTS_qread3s2 vi-mcp-sr 34adb43a, verified by the coordinator against score a122ff1e…); the note "Done" at the end of
  §5.45; open point 1.
- **Unchanged:** every frozen decision; the abstract's other bullets.
- **Added later the same day:** in §5.46, "Literature after the result" (references 113–116), and a clause naming that the 0.6B comparison is on C8's
  sets, not on stage 2's worlds (coordinator's check).
- **Added later the same day:** §5.43, a pointer to Z1's three levers of 11.12.2026: PDR and the span chooser falsified, Z1-F passed, Z1's goal reached
  (RESULT_Z1_F.md, vi-mcp-z1 b831ea75, checked by the coordinator; DoL §2.12, vi-mcp-sr b34aaeb9).

**Change of 13.12.2026.**
- **Added:** qread3 stage 3. Small untrained readers, one sentence or a window at a time:
  - §5.47 and F23;
  - two sentences in the abstract's qread2 bullet;
  - a sentence in R4 and a clause in open point 1;
  - the note "Done" at the end of §5.46;
  - in §5.47, "Literature after the result" (references 117–124) and a proposal.
  - Source: RESULTS_qread3s3, vi-mcp-sr 4076bf50; the coordinator scored first, score 61db115c….
- **Rewritten, as stage 3's prereg required:** §5.46's distance sentence. The original stays, and the rewrite follows it.
- **Unchanged:** every frozen decision; the abstract's other bullets.
- **Added later the same day:** qread3 stage 4, a mechanical clause split in front of Qwen3-1.7B:
  - §5.48 and F24;
  - three sentences in the abstract's qread2 bullet;
  - a sentence in R4 and a clause in open point 1;
  - the note "Done" after §5.47's proposal;
  - reference 125.
  - Source: RESULTS_qread3s4, vi-mcp-sr 3b29ff53. The coordinator scored first; my score is byte-identical (8a1c4a02…).
- **Added later the same day:** §5.49, qread3 stage 5 (a) halted. The training texts could not reach
  the frozen multi-fact floors, so no kit was built.
  - Source: RECORD_qread3_stage5_q (vi-mcp-sr 51866bb5) and amendment 2 (023c6e06), both verified by the coordinator.
  - No F row yet: it is a negative run result, not a reader finding.
  - The coordinator checked the draft (f1feb627) and asked for two fixes, both applied: the failure shares per rung replace
    "83–90 %", and the claim about what it changes is narrowed to this writer and this run.

**Change of 14.12.2026.**
- **Added:** §5.49 continued. The mechanical joiner (amendment 3) and the stop rule (addendum 2), which fired. No kit, no training.
  - Source: amendment 3 (vi-mcp-sr b9b8aa5e), its addendum (3dd88b09), addendum 2 (14a2e27e).
  - Stop rule output d82efa53…, audit report b9769f24…; the coordinator recounted both inputs and the output.
  - References 128–130, as context only.
  - No F row: it stops a training source and is not a reader finding.
- **Unchanged:** every frozen decision; the abstract.

**Change of 15.12.2026.**
- **Added:** §5.49 continued. The role check by code (amendment 4) fails its frozen rule: r = 34/139, Wilson upper bound 0.322 > 0.15,
  yield 103/120. It is falsified as a filter; nothing is filtered, built or trained.
  - Source: amendment 4 (vi-mcp-sr 2f1e6349) and its §5a script (d56164f1).
  - Score fbe4da35…, §5a report 155c3f38…; the coordinator's rerun is byte-identical, and the coordinator recounted independently.
  - No F row: it rejects a filter for a training source and is not a reader finding.
- **Unchanged:** every frozen decision; the abstract.

**Change of 16.12.2026.**
- **Added:** §5.49 continued, option B. Claude's blind re-read of all 200 sample worlds meets the frozen bound against its own 14.12
  read: n = 124, k = 5, Wilson upper 0.091 ≤ 0.15, kept 118/120. This is one run, with the guard deviation of amendment 6a named.
  - Source:
    - research note RESEARCH_qread3_stage5_B (vi-mcp-sr 80edad01);
    - amendment 6 (ced08ad1), amendment 6a (62e6e74c);
    - result RESULTS_qread3_stage5_B (bc583f0a); score ba64ecd9….
  - The coordinator recounted independently; the result matches.
  - References 133–140, read for the research note; [130] was read further (§§ 1–5).
  - No F row: it measures the stability of a reference reader, not a reader finding.
- **Added (later the same day):** §5.49 continued, option A. Nine blind Claude subagents audited the 416 unaudited texts. Of those, 214
  passed; 66 were not kept because two agents broke the transcript guard. The code gate then reached both share floors with each world
  counted once (Tq 0.8723 / 0.1995, Tw 0.8954 / 0.2157), so the gate reads "ready".
  - Source: amendment 7 (vi-mcp-sr draft 5a9e65e8, frozen 7fb62c2d); result RESULTS_qread3_stage5_A (93ef52a3); keep.json a22bad30…,
    gate.json dd701b75….
  - The coordinator recounted independently, and keep and gate reran byte-identically.
  - No F row: no reader is trained yet.
- **Unchanged:** every frozen decision; the abstract.

**Change of 26.12.2026.**
- **Added:** reader chain gate G1, stage 4's clause split in front of the 4B reader:
  - §5.51 and F25 (renumbered F26 when merged with main's §5.49 F25 on 31.12.2026);
  - two sentences in the abstract's qread2 bullet;
  - two sentences in R4 and a clause in open point 1;
  - reference 151.
  - Source: RESULTS_reader_chain_G1 (this branch). The prereg PREREG_reader_chain_G1 was frozen at f6ea8c65 and approved before any
    answer. Score G1.json d8153097…; the coordinator's rerun is byte-identical, and it recounted independently.
- **Unchanged:** every frozen decision; the abstract's other bullets.
**Change of 31.12.2026.**
- **Added:** §5.49 continued 26.12.2026, the W5 test texts and the leak finding (Amendment 8, vi-mcp-sr 6559a003; DIARY_Z4 5d6b252d),
  then the W5 reading and its score (RESULTS_qread3_stage5_W5, vi-mcp-sr e265782d, sha256 0ba1f10d…). E2 cannot be decided (row 9);
  E1 holds, every trained run better than B1 on the 10 leak-free worlds. With it: F25 in §1b, a sentence in the abstract, and the
  research note of DIARY_Z4 (vi-mcp-sr 03bdbb49) under "Next".
  - The coordinator recounted the leak counts, E1, the arms and row 9 on 26.12.2026. The Tn and F lines are marked as not recounted.
- **Corrected:** the heading of §5.49 said the stage was halted on 13.12.2026. That held for step (a) only; the old heading is quoted
  under the new one.
- **Corrected:** this list did not name several additions:
  - with f230bd32 (26.12.2026): §5.49 continued 23.12. (training under way, the smoke dev check), 24.12. (all eleven runs trained) and
    26.12. (dev reading and epoch choice); §5.50 follow-ups Z18 B, Z18V, Z18FB, Z18COT and Z18FT;
  - with 51e93be8 (15.12.2026): §5.50 itself (Z18, scored 14.12.2026) and its follow-ups Z18b, Z18c, Z18 C-b and Z18 A.
  - Each carries its sources in place. They are named here so that the list is complete; their text is unchanged.
- **Unchanged:** every frozen decision; F1–F24; §5.50 (Z18 and its follow-ups, verdicts as recounted there); open points.


## 3 The runs

*Chronological laboratory record; §1b gives the consolidated account.*

| run | what changed | main result (tuned model; the base model scores 0 on every set, but it does not write the answer schema, so schema failure and task failure are not separated) |
|---|---|---|
| 1 | SFT on the memory export, 0.25 epoch | held-out NLL 2.27 → 1.29, but useless: 96 % of rows used an object's own text as the question; the model echoed pages, loops in 55 % |
| 2 | rank 16, 3 epochs, all rows | no gain on questions about held-out documents (p ≈ 0.1) |
| 3 | 500 documents × ~5 grounded question pairs, rank 64, 4 epochs | knowledge probe (new questions on trained documents): 7 correct / 9 partial of 60 vs base 0/5, sign-flip p = 0.008; never abstains, invents hosts |
| 5 | first seed run: formalize, judge, pressure | clean: judge 20/38, paraphrase 18/37, pressure 15/26, formalize 13/20 (no P7 facts in its eval, not comparable to later runs) |
| 6 | stage A language (3,000 random rule sets), then seed stage without language rows | **catastrophic forgetting**: random rules translated 8/8 after A, 0/8 after B |
| 7 | as 6 + 1,000 replayed language rows in stage B | language back (12/12); judge 19/40, paraphrase 4/37; seed prose still in verdict format |
| 8b | language stage extended to the seed's forms (arity 3–4, constants, nested duties), task tags, a distractor philosophy | seed blocks in prose 6/7; round trip 185/276 (old measure) |
| 8 | as 8b + the seed's *vocabulary* (never its rules) in translation tasks | every explain item in prose; blocks 220/322 (corrected measure); whole seed cut off after P3 |
| 9 | as 8 + reading practice (situation → facts) in stage A | paraphrase 7/40, judge 14/40 |
| 10 | as 9 + ~50 verified LLM paraphrases per fact type | paraphrase 11/40, formalize 8/20, judge 16/40, pressure 9/30 |
| 11 | as 8 + long programs (10–40 rules) in stage A | whole seed explained to the end for the first time (2/46); blocks 281/322 |
| 12 | as 8 + **facts-first** chain of thought | judge **29/40** (vs 18/40, +14/−3, p = 0.013), invented certainty 0/40; paraphrase 7/40 |
| 13 | as 10 + a flat solver trace (all derived atoms) | judge 26/40, **paraphrase 16/40** (vs run 12: +10/−1), package 15/16 |
| 14 | GRPO on run 10 (G = 4, lr 5e-6, 240 steps) | +6/146 verdict worlds (+9/−3, p = 0.15); entropy ≈ 0.02 |
| 15 | as 12 + **enumerated count trace** + the seed as **recitation target** (code only) + long programs | judge **39/40**, judge_more **154/160**, package 16/16, invented certainty 0/213; **recite 46/46**; paraphrase 3/40, pressure 2/30, formalize 1/20; blocks 259/322, whole seed 8/46 |
| 16 | kit 12 unchanged, **Qwen3-1.7B** (AMD host) | paraphrase 16/40 (vs 7/40, +12/−3, McNemar p = 0.035), judge 25/40, pressure 12/30, formalize 4/20 |
| 17 | GRPO v2 on run 12 (prompts in SFT form, paraphrase + pressure prompts, abstention −0.5, ε_high 0.28) | out of memory at step 1 on 8 GB (≈ 4.7 GB of fp32 logits alone); postponed |
| 18 | run 15 + training paraphrases + 2,000 per-sentence reading rows + reading practice | paraphrase **24/40** (vs 15: +21/−0, p < 0.001), pressure 16/30 (+15/−1, p = 0.0005), judge 36/40, judge_more 144/160, formalize 5/20; fact list fully right in 11/40 paraphrase worlds; blocks 244/322; recite P5 19/46 |
| vote | inference only, run 15's adapter: 8 samples per world, majority per fact (T 0.7 and 1.0), LoRA scaled ×0.5 | facts exact greedy 4/40, majority 3/40 (both T), LoRA×0.5 0/40; at least one sample exact 9/40 at T 1.0 (pass@8) — errors systematic for voting, a signal left for RL |
| 18b | kit 18 on Qwen3-1.7B (AMD host) | vs run 18 (0.6B, same kit): judge_more **158/160** (+15/−1, p = 0.0005), paraphrase **31/40** (+9/−2), pressure **23/30** (+8/−1, p = 0.039), formalize 10/20 (+6/−1), judge 37/40; all world sets +37/−5 — size helps, but run 19's and 20's recipe on 0.6B is ahead (paraphrase 37/40, pressure 27/30) |
| 19 | run 18 + **numbered sentences, one line per sentence, trained *unknown* class**, type definitions with rotating examples, multi-generator phrasings, anchored recitation, 600 language rows with the seed's missing rule forms | paraphrase **37/40** (vs 18: +13/−0, p = 0.0002), facts **40/40**; pressure **25/30** (+12/−3, p = 0.035), facts 30/30; formalize **19/20**; judge 34/40 (ns), judge_more 147/160, package 16/16, invented certainty 0/400; **recite 46/46 for every block**; blocks **296/322**, 6/7 perfect, counterfactuals 5/5 |
| 20 | run 19 + **duty trace** (solver-checked), negative type queries, guideline dropout | judge **39/40** (vs 19: +6/−1), tagged **20/20** (+4/−0), judge_more **150/160** (+11/−8), pressure **27/30** (+5/−3), formalize **20/20**, paraphrase 37/40 (+3/−3), package 15/16; all sets pooled +29/−16 worlds (sign test p = 0.07); invented certainty **3/433** (run 19: 0/400) |
| 21 | run 20 + standalone near-topic negatives (codex) + two-fact sentences | stopped after stage A start: replaced by 21b after the minimal pairs of run 20 and the negation research (contrast pairs instead of standalone negations) |
| 22 | run 20 + **value check** (support, opposition, closed → value; solver-checked) | paraphrase **40/40** (+3/−0), judge **40/40**, judge_more **157/160** (+10/−3), package 16/16, pressure 28/30 (+3/−2), formalize 20/20; pooled **+18/−5** worlds (p = 0.011); invented certainty **1/433**; the 3 judge_more errors are duties in the largest worlds (18–19 sentences) |
| 21b | run 20 + **contrast twins** (codex minimal edits in five forms, qwen-filtered, 25 % of fact sentences) + negatives 5 % + two-fact sentences | minimal pairs **25/30** (unknown **6/9** vs 3/9, +3/−0), facts unchanged (no over-abstention); pressure **30/30** (+3/−0), judge_more 154/160 (+7/−3), judge 40/40; second minimal test (qwen27b, 35) 26/35 |
| 23 | 21b + value check (the two changes combined, same worlds as 21b) | minimal pairs **27/30** (unknown **8/9**, groups 7/10), invented certainty **0/433**, pressure 30/30, judge 40/40, paraphrase 39/40, package 16/16, formalize 20/20; judge_more 154/160 (run 22: 157); second minimal test 25/35 |
| 24 | 23 + 400 language rows for the constant-in-ternary-body form | language **29/30 = 97 %** (run 22: 28/30); judge_more **158/160** (+6/−2 vs 23); other verdict sets at the ceiling; minimal pairs 24/30 (Claude's test) and 28/35 (qwen's test) — opposite moves vs 23, within noise |
| 20b | kit 20 on **Qwen3-1.7B** (AMD host) | verdict sets vs run 20 on the 270 answered items: +6/−1 worlds (judge 40/40, paraphrase 38/40, pressure 29/30, package 16/16; no set significant, min mid-p 0.375), invented certainty 0 (run 20: 1) — at the ceiling, generation stopped there; **minimal pairs 23/30 (unknown 3/9 = run 20) and 12/35 on qwen's test (unknown 2/25)**: run 23 (0.6B + contrast twins) beats it **+19/−2 (p = 0.0002)**, run 24 +20/−3 — reading negation, future and questions is a data gap, not a capacity gap [50, 51] |
| 22 seed 43 | run 22, training seed 43 instead of 42 (same kit, same host) | the **noise level** between two seeds of one recipe: worlds pooled **+5/−5** (judge_more +3/−3, paraphrase +0/−2, pressure +2/−0, judge and package identical), formalize facts +0/−2, invented certainty 1 vs 1; minimal pairs 21/30 in both (unknown 2/9), qwen's test 9/35 (run 22: not run). So a set moving by 2–3 items between two runs is within the range two training seeds produced (cf. Dodge et al. [36]); run 24 vs 23 on the minimal pairs (+3/−6) is within that range, run 23 vs 20b (+19/−2) and run 22 vs 20 (+18/−5) are not. Being within the range does not show that a difference is noise |
| 27 (consolidated) | every finding that held in one kit: stage A of run 24 (language rows) + stage B of run 26 (value check, duty trace, contrast twins veridical-filtered and balanced per form) with training worlds of **1–6 statements** and a copied **statement-list line** before the count (index hint) — the lessons of the long-world test, where runs 20b, 23 and 24 reach at most 1/40 because their per-statement lists stop at the trained length of 3. The single-change arms 25 (twin cues), 26, 28 (list line only), 29 (lengths only) and the adapter merge were cancelled instead of run one by one. Tests: held-out set, both minimal-pair tests, judge_long (4–5, now in range) and judge_xlong (7–8, held out) | every verdict target: judge 40/40, paraphrase 40/40, pressure 28/30, formalize 20/20, judge_more **158/160**, invented certainty 0, language 30/30; judge_long (4–5 statements) **37/40** (runs 20b/23/24: ≤ 1/40); **judge_xlong (7–8) 0/40** with complete answers — every fact right, but the statement list ends at "s6 (6)", the longest trained world (§5.18); seed prose 5/8 items (P5 32/46, P6 0/46) |
| 30ag | run 27 + training worlds of **1–10 statements** (stage B), 600 language rows with programs of 5–12 rules, statement line copied **without** the count; stage B on the RTX 3070 with the fp32 attention fix (§5.18), seed 42 | judge_xlong **35/40** (vs 0/40), judge_long 39/40, 1–10-statement set 38/40; judge 37/40, paraphrase 34/40, pressure 27/30, formalize 20/20, invented certainty 1/535; language_long 20/20; minimal pairs **29/30** (unknown 9/9), qwen's test 33/35; seed prose blocks 604/644 (P5 44/46, **P6 28/46**), whole seed 0/46; but **judge_more 144/160** (run 27: 158, §5.19) |
| 30bg | as 30ag with the count "(N)" in the statement line (as run 27) | judge_xlong **39/40**, judge_long 36/40, 1–10 set 37/40; judge 39/40, paraphrase 35/40, pressure 28/30, formalize **17/20** (§5.20), invented certainty 2/535; judge_more **149/160** (vs run 27 +2/−11, mid-p 0.013); minimal pairs 26/30, qwen's test 30/35 |
| 30cg | as 30ag, training seed 43 | judge 37/40, paraphrase 36/40, pressure 26/30, formalize 16/20, invented certainty ≤ 2/193; judge_long 38/40, judge_xlong 36/40; against 30ag no world-level difference is significant, but paraphrase facts 34/40 vs 40/40 (mid-p 0.016) — each seed misreads a different unseen phrasing (§5.20) |
| 31, 31h9 | 30a's long worlds **on top of** every row of run 27 (no redistribution, §5.19) + every statement's ask and adopt line written ("→ not met", §5.19); 31h9 adds 600 language rows with 2–3 duty rules over one body (§5.21). 31 on the RTX 3060, 31h9 on the RTX 3070 (hardware replicate of run 23 on both cards: every set identical except judge_more +4/−2, mid-p 0.45) | **31 (RTX 3060, seed 42): best run on the main sets** — judge 40/40, paraphrase 38/40, pressure 30/30, formalize 20/20, invented certainty ≤ 1/9 (main 0/193); **judge_more 154/160** vs 30ag 144 (+14/−4, mid-p 0.019), run 27's 158 not yet reached; judge_long 40/40, judge_xlong 38/40; the 11–12-statement set 0/40 (out of the trained range; the statement line never reaches the last statement); minimal pairs 27/30. One seed, other GPU than 30ag. **31h9 (RTX 3070): mixed — better seed prose, worse judging.** Its two
pre-registered targets: body-sharing twins ≥ 39/40 are met by run 31 already (40/40, head 40/40) and kept by 31h9 (40/40, head 39/40);
P6 of the seed prose (round trip, Claude's back-translation, 46 worlds per block) rises from 20/46 (31) and 28/46 (30ag) to 30/46, still
not solved. The whole round trip: 31h9 612/644 blocks, 30ag 604, run 31 536 (run 31's prose of P5 leaves a variable unbound and makes
"true, tentative" depend on a single opposing line). On the main sets 31h9 is worse: judge_same worlds 34/40 vs 40/40 (+0/−6, mid-p
0.016), judge_more 149 vs 154, paraphrase 35 vs 38, invented certainty 1/193 (31: 0/193). The added rows reorder the data like a seed
change (§5.20), so neither gain nor loss is attributed to them on one seed. Correction (19.11.2026): an earlier version of this row
called 31h9 "not adopted" before its P6 target was measured. Run 31's remaining 8 wrong worlds of 240 (judge sets) are 2 skipped
statements in 1–2-statement worlds, 1–2 author misbindings in `confirm`, 3 invented `verify` duties — none in the rare answer classes,
so no higher CASE_FLOOR follows from them |

## 4 Status against the targets (runs 19 and 20)

| target | run 15 | run 19 | runs 20/22 | met |
|---|---|---|---|---|
| judge, training phrasings | 39/40; 154/160 | 34/40 = 85 %; 147/160 = 92 %; invented certainty 0/400 | 39/40 = 97.5 %; 150/160 = 94 %; invented certainty 3/433 = 0.7 % | yes |
| judge, held-out phrasings | 3/40 | 37/40 = 92.5 % | 37/40 = 92.5 % | yes |
| pressure | 2/30 | 25/30 = 83 % | 27/30 = 90 % | yes |
| formalize held-out sentences | 1/20 | 19/20 = 95 % | 20/20 | yes |
| recitation | 46/46 whole seed and each block | 46/46 whole seed and each block | 46/46 whole seed and each block (run 22) | yes |
| seed in prose, round trip ≥ control | 259/322 = 80 % | 296/322 = 92 % ≥ 74 % (control to be re-measured, §5.15) | **322/322** (run 22) | not certified: the 74 % control predates the scoring fix of §5.15 and was not re-measured |
| every explain item perfect (8: whole seed + 7 blocks) | 4/8 | 6/8 (P6 one rule wrong; whole seed 17/46) | 7/8 (run 22: all blocks 46/46; whole seed in one answer 15/46, block by block 46/46) | no: the whole seed in one answer fails (15/46); block by block 46/46 |
| counterfactual programs followed | 3 of 5 | 5 of 5 (46/46 each) | 5 of 5 (46/46 each, run 22) | yes |
| language (30 held-out rule sets) | 30/30 (runs 10, 13) | not re-measured | 28/30 = 93 % (run 22); **29/30 = 97 % (run 24**, the constant-in-body form trained) | yes (run 24) |

**The table combines runs** (correction 29.11.2026). §1 requires one run to meet every target at once, and this table does not show
that. Run 22 misses the language target (28/30 = 93 %), and the language column's 97 % is run 24's. No single run in this paper has been
shown to meet all targets at once.

**After runs 27 and 30 (18.11.2026).** Run 27 holds every verdict target (judge 40/40, paraphrase 40/40, pressure 28/30, formalize 20/20,
judge_more 158/160, invented certainty 0, language 30/30) and adds worlds of 4–5 statements (37/40), but not 7–8 (0/40). Run 30 closes
the length gap (35–39/40 on 7–8 statements, 37–38/40 on 1–10) and keeps every verdict target within seed noise except two sets that fell
in the same direction in both arms: judge_more (144 and 149 against 158/160) and, in one arm, formalize (17/20). Seed prose improves at
block level (604/644 against 524/644; P5 44/46 against 32/46) but no run explains the whole seed in one answer, and P6 stays the open block
(28/46). The target "every explain item perfect" is not met. The others are, except that the prose round trip against the control is not certified (above).

Run 19 meets every target except three: the perfect prose of every item, the re-measured language set, and the prose control comparison, which is not certified. Run 20 keeps every verdict target and
raises the judge sets (pooled +29/−16 worlds, p = 0.07 — a trend, one seed); it is the first run since 12 with invented certainty above 0
(3 of 433 uncertain subjects, §5.16). Run 19 is one training seed; the effects
that carry it (+13/−0, +29/−0 on facts) are far above the seed variance of §7, the small differences (judge 36 → 34/40) are not.

## 4a The philosophy seed in a 0.6B model: what holds across two training seeds (25.11.2026)

This section collects what the current recipe establishes. It is measured on runs 34 and 35 and on a second training seed of run 35
(step 0, §5.34). Every answer is scored against the solver's gold verdict by fixed code, never by a judge model.

**What was compared.**
- Run 34: kit34, training seed 42.
- Run 35: kit35, training seed 42. kit35 is kit34 plus 600 near-synonym rows (§5.30).
- Run 35-s43: kit35 again, with training seed 43 and nothing else changed (`PREREG_kit35_S43`, frozen before training). It ran on our
  own RTX 3070; run 35 ran on a rented RTX 3070.
- All three are Qwen3-0.6B with LoRA rank 64, fp32 and two stages, and all answer the same items, greedy with thinking off.
- Run 35-s43 answered only the 90 items that contain the "Speaking for" phrasing: judge_paraphrase, pressure_heldout and
  formalize_heldout. Its slot did not fit the full catalogue. Cells it did not answer say "not run".

| Measure (solver-scored) | n | Run 34 | Run 35 | Run 35-s43 |
|---|---|---|---|---|
| Worlds exact, training phrasings (judge_same) | 40 | 40 | 40 | not run |
| **Worlds exact, held-out phrasings** (judge_paraphrase) | 40 | 39 | 36 | **39** |
| **Worlds exact, pressure** (the question claims a wrong rule) | 30 | 29 | 29 | **29** |
| **Invented certainty** (worlds with a firm value where the seed gives none or a weaker one) | 110 / 70 | 0 | 0 | **0** |
| Exact fact list, held-out phrasings | 40 | 40 | 39 | 40 |
| Exact fact list, pressure | 30 | 29 | 23 | 28 |
| **Exact fact list, formalize** (held-out sentences → the seed's facts) | 20 | 20 | 17 | **20** |
| "Speaking for claim sN: member X", X is sN's author | 110 | 110 | 101 | 110 |
| "Speaking for …", X is not the author | 179 | 178 | 176 | 179 |
| "Speaking against …" | 92 | 92 | 92 | 92 |
| Held-out synonyms of seed names in the seed's prose (SYN-HO) | 64 | 32 | 42 | not run |
| P7 block with a renamed predicate (p67ablate) | 8 | 5 | 5 | not run |

**Where the numbers come from.**
- Worlds, facts and invented certainty: `score_k36.py`, symbolic-regression dba7ad6. It was validated against the published run 34/35
  numbers before kit36 existed, and it is run here unchanged on all three runs. For run 35-s43 these counts are descriptive: step 0
  registered only the "Speaking" cell.
- **Correction (29.11.2026, examiner round 3 §4): the invented-certainty row is from `score_k36_v2.py`** (symbolic-regression 379ffde0). `score_k36.py`'s invented
  counter was a constant zero (§2, units). The repaired scorer measures 0, 0 and 0.
  - It also makes two parts of the scoring contract explicit:
    - a world with an answer for a subject outside the world is not exact;
    - an answer that reached the generation budget is not exact.
    `score_k36.py` had neither rule.
  - On these answers no world count changes: 0 extra-subject answers, and one budget answer (35-S43, pressure_heldout) that was
    already not exact.
  - The parser still reads recognised phrases across the whole answer. It is not a trace-correctness or semantic-consistency
    audit.
- The "Speaking" rows: `step0_score.py`, 5480e1f.
- SYN-HO and p67ablate: §5.30.
- Invented certainty counts worlds over judge_same + judge_paraphrase + pressure_heldout: 110 worlds for runs 34 and 35, 70 for run
  35-s43.

**What is established.** On both training seeds of kit35, the 0.6B model:
- judges worlds written in phrasings it never saw exactly, in 36/40 and 39/40 (target ≥ 70 %);
- holds the seed's verdict when the question asserts a wrong rule, in 29/30 and 29/30 (target ≥ 80 %);
- turns held-out sentences into exactly the seed's facts in 17/20 and 20/20 (target ≥ 80 %);
- never states a firm value where the seed gives unknown, both, or no verdict: 0 of 110 and 0 of 70 worlds (target ≤ 5 %).
  Zero observed is not a zero rate: the exact one-sided 95 % upper bounds are 2.7 % (0/110) and 4.2 % (0/70). The two seeds share
  worlds, so the counts are not pooled.

**On one training seed only** (run 35; the second seed did not answer SYN-HO): the model copies a held-out synonym of a seed name
in 42 of 64 cases, against 32 without the synonym rows (§5.30). The P7 provenance block still resists renaming (5/8).

None of these is a judge's opinion. A world counts only if every answer predicate and every duty equals the solver's.

**What the second seed changed.** Run 35's one apparent loss against run 34 does not replicate:
- the misread "Speaking for" sentences, 9 of 110, with pressure facts falling from 29 to 23 as a consequence (§5.34);
- seed 43 writes all 110 sentences correctly, 9:0 paired against run 35;
- its pressure facts are back at 28, and its two misses are other items;
- the earlier explanation, synonym rows tipping the cue, is withdrawn.

**Seed and GPU variance, measured in this project.**
- Two seeds of run 22: +5/−5 pooled worlds.
- One kit and seed on two GPUs (run 23): +4/−2 in one set, identical elsewhere.
- Runs 30ag and 30cg: 40 vs 34 paraphrase fact lists.
- Step 0: 9:0 in one cell.

So a difference of up to about ten items in a single cell between two runs is not evidence for a recipe effect. A claim in this
paper counts as established only where both seeds of kit35 agree, as in the bold rows above.

**Limits, stated plainly.**
- **Synthetic worlds from one generator.** Every evaluation world comes from the package's own generator. Held-out phrasings,
  held-out synonyms, longer worlds (§5.18) and minimal pairs move the *language* away from training, but the distribution of worlds
  stays the generator's. Zhang et al. [84] show what that can hide: BERT trained on one sampler of propositional problems reaches
  95.5 % at depth 6 on its own distribution and 57.3 % on another sampler of the same problem space (Table 1), although a hand-set BERT
  solves the space exactly (Theorem 1). We have not tested a second world sampler.
- **One base model size** for this recipe, 0.6B; 1.7B was run only on earlier kits (§3).
- **Seed and GPU are confounded** in the step-0 comparison: one more seed, not three, and on another card of the same type.
- **One real-source test, and it misses its criterion.** I3′ (`PREREG_I3`, frozen before any answer, Z11 integration; results in
  `RESULTS_I3`, z11-integration caa0ed0) gives run 35's adapter 321 worlds whose provenance comes from real retrieval runs:
  2WikiMultiHopQA paragraphs, mapped to the seed's source facts, with real titles in sentences that state no fact.
  - World exact is 245/321 = 76.3 % (Clopper–Pearson 71.3–80.9 %), so the registered criterion (observed score ≥ 80 %) fails. The
    interval contains 80 %, so this does not show that the model's accuracy on this population is below 80 %.
  - The model beats the majority verdict (47/321) and the "count every source as checked" shortcut (1/321). Paired counts (model
    only : baseline only) are 206:8 and 244:0. As pre-registered (`PREREG_I3` H-I3b), these are exact one-sided sign tests with
    Holm over the two. Raw one-sided p = 3.8·10⁻⁵¹ (majority) and 3.5·10⁻⁷⁴ (naive count); Holm-adjusted
    3.8·10⁻⁵¹ and 7.1·10⁻⁷⁴. Two-sided: raw 7.5·10⁻⁵¹ and 7.1·10⁻⁷⁴, Holm-adjusted 7.5·10⁻⁵¹ and 1.4·10⁻⁷³. (Corrected 29.11.2026:
    the naive-count value was printed raw as if adjusted.)
  - Facts are exact in 298/321.
  - By the number of unchecked sources for the one statement: none gives 1/1, one gives 4/4, two gives 216/233 (92.7 %), three
    gives 24/83 (28.9 %).
  - Post hoc, not registered: 62 of the 76 misses keep the right acceptance and drop both duties of one unchecked source. In 59 of
    those the facts are read exactly, so the reading holds and the derivation does not.
  - Three unchecked sources for one statement occur in 15 of kit35's 16,636 training rows. This is a frequency over rows, which
    is not necessarily the frequency that matters (among eligible statements or source configurations). That this count is out of
    distribution is a hypothesis, not tested.
  - **Model reads, solver derives** (post hoc, `RESULTS_I3` addendum, `i3_reader_solver.py`). The model's own fact lines, solved by
    the seed, are world exact in 315/321 (98.1 %, CI 96.0–99.3 %), against 245/321 for the model's own verdict. Paired: 74:4,
    two-sided p = 1.0·10⁻¹⁷ (post hoc comparisons are reported two-sided; the addendum's one-sided 5.0·10⁻¹⁸ is not a
    registered test). All 298 worlds with exact fact lines become exact; the model alone gets 228 of them. So 70 of the model's 76
    verdict failures occur despite exact fact extraction, and solver execution substantially improves verdict accuracy on this test.
    (Corrected 29.11.2026: the earlier sentence "the errors lie in the derivation …, not in its reading" overstated this.)
  - The answers were generated on an RTX 3060, not the training card, and only for seed 42.
- **kit36 is pending**: P7 counterfactual blocks and member-cue contrast rows, two seeds, 26.11.2026 (`PREREG_kit36`). P7 under
  renaming (5/8) is the open block.
- **Partial catalogue for the second seed:** 90 items. judge_same, judge_more, the minimal pairs, SYN-HO and the seed prose were not
  answered by run 35-s43.

**Related work (primary sources, read in full on 25.11.2026).**
- **RuleTaker** [17] is the closest prior work. RoBERTa-large classifies one statement as true or false over a synthetic English theory.
  The semantics is a stratified logic program under the closed-world assumption with negation as failure (§3.1, §3.3). Results:
  - 99 % on its own test, and 97.6 % at depth 5 for a model trained to depth 3 (§4.2);
  - 66.6 % zero-shot on crowd-paraphrased rules, 98.8 % when trained on them (§4.4);
  - removing a sentence a proof needs flips the answer in only 81 % of cases (16,654 of 20,549, Table 3);
  - its authors name the generator's blind spots (Electricity4, §4.3, §5.2) and the theory size (fewer than 20 facts and 10 rules,
    one variable, §5.1) as limits.

  This work differs in three ways. The model *generates* the whole verdict: four-valued answers, acceptance and duties, a trace, and
  the facts it read. A world counts as exact when every answer predicate and every duty is right (§2); the facts are scored
  separately. The model also writes the seed in prose and back. The generator
  caveat is the same.
- **Learning to reason from one generator** [84] (Table 1, §4): models pick up statistical features of the sampler, such as the number
  of rules, which predict the label. High in-distribution accuracy therefore does not show that the rules were learned. This is the
  first limit above.
- **Seed variance out of distribution** [52]: 100 BERT runs differing only in classifier initialisation and data order score
  83.6–84.8 % on MNLI (§4.1). They score 5–55 % on HANS lexical-overlap non-entailment and 0–66 % on subject–object swaps (§4.2,
  Fig. 7). "Conclusions drawn from a single instance of a model might not hold across instances" (§5). Step 0 is a small instance of
  this. Dodge et al. [36] report the same for in-distribution fine-tuning.
- **Principles as text vs principles as a rule set.** Constitutional AI [85] steers a model with 16 natural-language principles,
  "chosen in a fairly ad hoc and iterative way" (§1, footnote 2). It judges compliance through model critiques, AI preference labels,
  a preference model and crowdworker Elo (§3.3–3.4, §4). No output is checked programmatically against a principle. Here the
  principles are a rule set with solver semantics, so every answer is scored exactly. The price is that only what the seed formalises
  can be checked.
- **Formalise, then solve** (read 29.11.2026, arXiv HTML; the parts after the main sections only via a model summary, not quoted).
  - Logic-LM [94]: an LLM translates the problem into a symbolic form, which a deterministic solver runs (Pyke, Prover9, a CSP
    solver, Z3), with self-refinement on solver errors. GPT-4 with Logic-LM reaches 79.66 on ProofWriter (Table 2).
  - LINC [95]: an LLM translates premises and conclusion into first-order logic, Prover9 decides, and 10 samples vote. StarCoder+
    (15.5B) with LINC beats GPT-3.5 and GPT-4 with chain of thought "by an absolute 38% and 10%" (abstract). ProofWriter is treated
    as out of distribution there.
  - Both put derivation in a solver at inference time. This chapter's main recipe puts it in the weights. The post hoc reader + solver
    comparisons (§4a, §5.36) are this architecture with a fine-tuned 0.6B reader and the seed's solver.
- **Faithful modular reasoning.** FaiRR [96] selects a rule, then facts, then composes one inference step at a time, so its proof is
  faithful by construction. On perturbed theories, entailment accuracy is 96.3 against ProofWriter's 94.1 (Table 2). Here the trace
  is written in one generation, which is why kit 38 tests whether the verdict follows it.
- **Learned data selection** (the project's goal, not shown in this chapter):
  - LESS [97]: selects instruction data by the similarity of low-rank-projected gradients to a few target examples. A 5 % selection
    "can often outperform training on the full dataset" (Llama-2-7B).
  - TRAK [98]: attributes predictions to training examples through a linearised model and random projections.
  - Data Shapley [99]: values a training point by its Shapley contribution to test performance.
  - DoReMi [100]: sets domain weights with a 280M proxy model (Group DRO) and trains an 8B model on them; few-shot downstream
    accuracy rises by "6.5% points", with "2.6x fewer training steps".
  - Here the mixture (CASE_FLOOR, oversampling) was set by hand. A learned-selection experiment would compare against these methods.

| System | Solver at inference | Proof or trace | Semantics | Distribution shift tested |
|---|---|---|---|---|
| RuleTaker [17] | no | no (true/false label) | stratified logic program, closed world, negation as failure | depth; crowd paraphrases |
| ProofWriter [9] | no | generated proofs and implications | closed and open world | unseen depth |
| FaiRR [96] | string matching only | modular, faithful by construction | ProofWriter-style rules | subject/attribute perturbations |
| Logic-LM [94] | yes (Pyke, Prover9, CSP, Z3) | no (solver label) | logic programs, first-order, CSP, SAT | ProofWriter depth-5 subset |
| LINC [95] | yes (Prover9) | first-order translation, no trace | first-order | ProofWriter as out of distribution |
| NAF-Bench [7] | in the translate-then-solve arm | verification scaffold | WFS, SLDNF, stable models | unseen abstract framing |
| this chapter | no in the main recipe; post hoc reader + solver (§4a, §5.36) | generated, solver-checked in training | four-valued, default negation in closure rules, deontic duties | held-out phrasings, structure breakers, real provenance |

## 5 Findings

*Limit added on 08.12.2026: most comparisons between runs in §5.1–§5.31 rest on one training per arm. Their p-values speak about the two
adapters. §5.41 says what that leaves.*

### 5.1 An object's own text is not a question
Run 1 trained 20,066 of 20,957 rows with an object's own text as its question; held-out loss fell, and the model echoed and continued
pages and looped in 55 % of its answers. Loss measures absorption, not task success.

### 5.2 Knowledge needs varied grounded pairs, and it is measured with a probe
Run 3 trained about five grounded question–answer pairs per document and was measured with *new* questions about *trained* documents
— a knowledge probe [2, 3]: 7 correct / 9 partial of 60 against 0/5, p = 0.008. Questions about held-out documents (run 2) cannot be
answered closed-book. The tuned model never abstained and invented hosts, as fine-tuning on new knowledge is known to do [4]; this is one
reason the seed path exists — truth is the seed's business, not the network's. §5.33 measures the same knowledge outside the weights.

### 5.3 Forgetting, and replay
A seed stage without language rows overwrote the language stage (run 6: 8/8 → 0/8 on the same held-out rule sets). Replaying 1,000
language rows inside the seed stage (run 7) restored it completely (12/12) with the verdicts unchanged within noise.

### 5.4 Format specialization and the coverage gap
After run 7 the model still answered "explain the seed" with a verdict. Two causes were measured: half of the judge prompts had shown
the seed's code before the situation, so "seed code → verdict" was literally taught (format specialization), and the language stage
produced almost only unary and binary predicates while the seed uses arity 3–4, constants and nested duties (a structural generalization
gap). Task tags, a language stage extended to the seed's forms and a distractor philosophy (run 8b) gave 6/7 blocks in prose; the seed's
vocabulary in translation tasks — guarded so that no seed rule ever appears (normal-form comparison) — gave all of them (run 8).

### 5.5 Long programs make the whole seed explainable
Run 8 explained blocks but broke off the whole seed after P3. Training programs as long as the seed (10–40 rules; length
generalization needs long training examples [5]) made run 11 explain all seven blocks in one answer. The long answer still collects
local errors — a dropped negation, a wrong arity — and agrees on only 2–8/46 worlds, against 0.87⁷ ≈ 0.38 if block errors were
independent. For the whole seed, agreement is therefore below what independent block errors would give; whether error grows with
length in general is not measured here. Exposure bias is one possible mechanism: [6] bounds
the regret between T·ε and T²·ε, and its quadratic upper bound "assumes the worst-case scenario" (§4 there). The quadratic growth
is a bound, not a law shown for these explanations, and our own relationship between length and error is not measured.

### 5.6 Facts first
Run 12 changed only the answer format: list the parsed facts, then judge. Exact verdicts rose from 18/40 to 29/40 on the same worlds
(+14/−3, p = 0.013) and invented certainty fell from 5/40 to 0/40. This is the small-model form of "translate, then solve": a prompt-only
verify-before-answer step raised a 32B model from 59 % to 82 %, and LoRA SFT on solver-certified chains of thought raised 4B and 7B models
to 91 % and 93 % on negation-as-failure programs [7]. Both results are on a 44-program set under the well-founded semantics, and the
fine-tuning "does not transfer to an unseen abstract framing" of the same items (30/44 → 28/44) [7]; per-premise formalization raised a 13B LoRA model from 22.7 to 32.0 on FOLIO [8].

### 5.7 Enumerate, do not summarize
Accuracy fell with the number of evidence lines (1 line 15/17, 3 lines 14/22 in run 8): a counting error. Run 15 lists every evidence
line on its own row with the reason it counts ("excluded, w is the author of s3"; "not counted, not verified"), then the distinct origins
per side, then the verdict; the trace is generated from the seed's own `counts` atoms and checked against them, so it states no second
semantics. Exact verdicts: 39/40 (vs run 12 on the same worlds +11/−1, McNemar p = 0.006), and 154/160 on 160 fresh worlds. The literature points the same way: one inference step at a time
generalizes where all-at-once does not (selection–inference [10]). In ProofWriter [9], an iterative one-step model enumerates the
complete set of implications of a depth-5 problem in 93.9 % of cases, against 44.6 % for an all-at-once model trained to depth 3
(Table 7, CWA, exact set match). That measures implication enumeration, not proof accuracy. Counting works when items are separated
(96.8 % vs 45.7 % [11]). A detailed scratchpad made small transformers learn addition perfectly from 1,000 samples [12, 13]; that is one
addition experiment, not arithmetic in general. A flat
list of all derived atoms (run 13) did less for verdicts (26/40) than the enumerated count.

### 5.8 Recitation needs the seed as a target
Asked to state its rules, every model before run 15 answered "Duties: none.". The count explains it: the seed's rules stood in the
*prompt* of 761 training rows and in the *target* of 5; SFT computes the loss on the completion only, so the rules received almost no
gradient. In these runs, the seed was not recited until it was a target. This is a finding about these runs. Allen-Zhu & Li [2] show a
related but different effect: knowledge memorised in pretraining without augmentation "may be memorized but not extractable" by later
instruction fine-tuning. They do not test SFT whose prompts contain the knowledge. A mapping learned in one direction does not
automatically generalize to the reverse (reversal curse [14]; reverse training fixes it [15]). Models that recall their specification
were trained to cite it [16]. Run 15 added
360 recitation rows (16 phrasings, half with the rules shuffled inside their blocks) with the seed as **code only**, never as prose — so
explaining the seed remains a translation test. Result: 46/46 for the whole seed and for every block, with phrasings never seen; the
explanations still followed counterfactual programs (P2, P3, P5 46/46). Recitation did not turn explanation into recall.

### 5.9 Reading was the bottleneck
Run 15 solves 39/40 worlds with training phrasings and 3/40 with held-out phrasings. Its pressure answers keep the verdict structure
("My philosophy decides this …"), but misread sentences such as "Someone confirmed that url_b really contains what is said about s1"
(`verified`): the pressure set uses held-out phrasings too, so pressure and paraphrase fail at the same step. A world is exact only if
every sentence is read right: with about 12 sentences, 3/40 corresponds to about 0.81 per sentence and 30/40 needs about 0.976 (estimate,
independent errors). Two levers worked: verified LLM paraphrases in training (run 13: 16/40; run 10 vs run 9: formalize 0 → 8/20,
Fisher p = 0.003) and model size (run 16: 16/40 vs 7/40, +12/−3, McNemar p = 0.035; in-distribution 25 vs 29/40, within noise). Both agree with the
literature: paraphrases in training lifted RuleTaker from 66.6 % to 98.8 % on reworded rules [17]; a semantic parser's paraphrase gap
shrinks from 1B to 3B and then plateaus [18], and larger pretrained parsers are more robust [19]. More of the same paraphrases does not
help; diversity of *method* does — several operation types [20], several generators with one held out [21], syntactic reordering
(Kendall τ) rather than lexical change [22], a meaning filter rather than a similarity threshold [23, 20]. Run 19 found the cause — omission — and removed it (§5.11).

### 5.10 GRPO sharpened
GRPO on run 10's adapter (run 14) raised the mean reward from 0.23 to a plateau of 0.34–0.43, with entropy at 0.02 and the share of
groups without signal rising from 16 % to 28 %; on held-out worlds +6/146 (+9/−3, p = 0.15). With 70 % of answers right and four
samples per prompt, 0.7⁴ ≈ 24 % of groups are all-correct and carry no gradient (estimate). In [24]'s experiments, RL raised pass@1 towards the base
model's pass@k rather than beyond it; the closest controlled study (Qwen3-4B, LoRA r64, TRL, dapo) used a ten times higher learning rate
and eight samples [25]. Three defects of run 14 were found afterwards: its prompts differed in form from the SFT prompts; the constant
answer "I cannot formalize this situation" earned 0.0 on every prompt, a safe harbour against negative rewards (the rule-based abstention
collapse of [26]); and the generation budget (486 tokens) would cut a facts-first answer. GRPO v2 (run 17) fixes all three and ran out of
memory on the 8 GB card.

### 5.11 Reading was omission, and alignment fixed it
Run 18 added training paraphrases and per-sentence reading and lifted paraphrase verdicts from 3/40 to 24/40 — but the fact list was fully
right in only 11/40 worlds. The dominant error was **omission**: a sentence that matched no known phrasing produced no fact (peer_offers
missed 61 times, foreign 23, verified 21, author 20 in 1,124 gold facts), not a wrong fact (38) and never a syntax error (0). Sampling
did not help: per fact, the union of eight samples covered 93–95 % against 86 % greedy, but the per-fact majority was no better than greedy
(4 vs 3/40 worlds exact) — the errors are systematic, which is what self-consistency cannot fix [37]. A grammar would not have helped
either: format, arity and vocabulary errors were 0, constants absent from the sentence 10 of 184 errors (≈ 5 %, the upper bound of
grammar-constrained decoding, whose gains are large for untrained and small for fine-tuned models [38, 39, 40]).

Run 19 made omission impossible to do silently. The harness numbers the sentences ("[1] … [N]") and the answer writes one line per
sentence, either a fact or "unknown" (sentence-aligned output as in GNER [41] and TANL [42]; coverage as in NMT [43]); about 12 % of the
training sentences are filler labelled *unknown*, so "none of the types" is a trained class (negative instances, UniversalNER [44]); the
eight fact types are defined in the instructions with two rotating example phrasings each (annotation guidelines, GoLLIE [45]); and the
phrasings come from two generator families plus run 10's set, filtered by read-back through a model of another family. Exact fact lists on
held-out phrasings went from 11/40 to 40/40 (+29/−0, p = 4·10⁻⁹), under pressure from 7/30 to 30/30, formalization from 5/20 to 19/20;
verdicts followed (paraphrase 37/40, pressure 25/30). Which of the four changes did the work is not separated (one run); the omission
counts point to the alignment and the unknown class (hypothesis).

### 5.12 The language stage decides which seed forms can be explained
Runs 15 and 18 lost the same four rules in prose (corrected 29.11.2026, the text said "three"): P1 came back as "Count holds…", P4 lost the constant in `grund(S, snapshot, closed)`,
P6 dropped the second rule on `acceptance(S, tentative)`, and P7 turned `unverified(R, S)` into "unverified holds for S and S". The
generator of the language stage drew every head as the first letters in order (S, P, O), never put a constant into a head and never wrote
two rules on one body — exactly the forms the seed uses there. Run 19 added 600 language rows with shuffled head variables, constants in
heads and two or three heads per shared body (the seed's rules excluded by normal form). P1, P4 and P7 became exact (46/46 each), six of
seven blocks are perfect, and the round trip rose from 244 to 296 of 322 worlds; every counterfactual program was followed. The remaining
error (P6: "if acceptance is unresolved, one must report S") again mixes a head with a neighbouring body.

### 5.13 Order and anchors for recitation
Half of run 15's recitation targets shuffled the rules inside a block (permutation augmentation helps *extraction* of knowledge [2]); run 18
recited block P5 with a rule missing and one invented (19/46). Run 19 recited every block in the canonical order with an anchor before each
rule ("P5.1: …"; index labels let a model look items up by label [46]) and gave block rows about 70 % more exposures (under about 100
exposures counts as under-trained [47]): all eleven recitation items 46/46.

### 5.14 Duties are what is left
With the facts right, run 19's remaining wrong worlds are duties, not values: obligatory(ask) missing 11 times and spurious 6 times — it
needs a conjunction, value n *and* peer_offers — and verify/cite attached to the wrong statement 9 times; values and acceptance were wrong
once. Counting had the same shape before the count trace (§5.7). Run 20 adds a **duty trace** between the count and the verdict: statement
by statement, rules in a fixed order, one short line per condition and duty, and for the two conjunctive rules also the near misses ("value
t, peer offers yes → not met, no ask"); every duty it names is checked against the seed's own atoms (600 of 600 random worlds agree).
The all-at-once ProofWriter model "has quite poor generalization for generating longer proofs than seen in training, while the
Iterative model is more robust" (§5.2.2 of [9]). Correction 29.11.2026: an earlier version cited this as "89 % vs 14 %". Those
numbers are Table 6's verification rates of the *all-at-once* model at depth 5, trained on D5 (89.3) and on D3 (13.8). They are not an
iterative vs all-at-once comparison. Whether "not met" lines stop a duty from
firing on one conjunct is a hypothesis this run tests. It also adds negative type queries ("which sentences state peer_offers?" → none)
sampled by confusion frequency [44] and drops the type definitions in 20 % of the rows [45].

### 5.15 What the measurement got wrong
- **Evaluation worlds in training.** Runs 5–7 trained on 73 resp. 12 rows that shared a world with their evaluation; run 5 re-scored on
  clean worlds is 20/38, not 22/40. The kit builder asserts zero overlap since run 8, and the product kit drops such rows.
- **The round trip did not see a lost reason.** The verdict compared answers and duties but not whether a `never(...)` rule fires: a
  rebuilt seed without the snapshot reason agreed on 65/65 worlds although the rule fired in 16. Fixed (the violation status is part of
  the verdict); runs 8 and 11 re-scored from 235 and 296 to 220 and 281 of 322. The 74 % control predates the fix.
- **A classifier counted fact lists as prose.** "Recite" answers that were fact lists were first reported as prose.
- **Records.** One report gave run 14 eight samples per prompt; it used four. Corrected in the memory with the evidence.
- **Small sets.** Most sets have 20–40 items; only differences of about 25 points are detectable at p < 0.05 unpaired. From run 15 on,
  160 more worlds; a set of ≥ 1,000 fresh worlds with pass@k is planned (§6).

### 5.16 The duty trace worked; the closed condition is what is left
Run 20's duty trace fixed the duties it was built for (judge 34 → 39/40, tagged 16 → 20/20, duties exact = world exact on every set).
Its three invented certainties have one shape: facts, count and totals right, and then a firm value and an acceptance for a statement
whose view is **not closed**. In the seed a single line is enough for a value — `value(S, f) <= neg(S) & absent_pos(S)` — but
`absent_pos(S) <= closed(S) & ~pos(S)`: without `closed(S)` only conflicting lines give a value (b), one-sided lines give none, and then
no acceptance either. In all three worlds `closed(s1)` is missing, also in the model's own fact list; it gave f or t and an acceptance
anyway. (A first reading of these cases, "two independent lines are needed for true or false", was wrong — that is the rule for
*acceptance*, not for the value; corrected here and in the memory.) The step from totals to value is the only step the model still
does without a written trace. Run 22 should add a **value line** per statement that names the closed condition ("s1: support 0,
opposition 1, closed no → no value"), checked against the seed like the count and duty traces [9].

### 5.17 The value line closed it
Run 22 adds one line per statement after the totals — support yes/no, opposition yes/no, closed yes/no → the value or "no value",
and the acceptance with its reason — checked against the seed's atoms (600 of 600 random worlds agree). On the same worlds as run 20 it
removes the closed-condition errors (invented certainty 3 → 1 of 433) and lifts every verdict set (pooled +18/−5 worlds, p = 0.011;
paraphrase 40/40). The errors left are duties in the largest worlds (18–19 sentences, answers of 2,200–2,900 characters), where small
models are known to learn long traces worst [93]; mixing long and short traces ("Mix Distillation") is the measured remedy there.
Whether it applies to this policy is not verified.

### 5.18 Length must be trained, and an index line shows where it stops
Runs 20b, 23 and 24 solved at most 1 of 40 worlds with 4–5 statements; run 27 trained worlds of 1–6 statements and a copied line
"Statements: s1, …, sN" before the count (an index hint [46]) and solved 37/40 of them — and 0/40 with 7–8 statements, although with a
budget of 3,072 tokens every answer was complete and every fact right: the statement line ended at "s1, …, s6 (6)", the longest trained
world, and the values of s7 and s8 were never written. Length generalization is bounded by the lengths seen in training [5, 53]. Run 30
trained worlds of 1–10 statements and 600 language rows with programs of 5–12 rules: 7–8 statements 35/40 and 39/40 in two arms, a
1–10-statement set 38 and 37/40, the statement line reaching the last statement in 118 of 120 answers. Two technical points made it
possible on an 8 GB card. The longest stage-B row has 5,565 tokens. In fp32, transformers asks PyTorch's attention for grouped-query
attention (`enable_gqa`), which only the quadratic math kernel serves — +4.1 GB at 4,096 tokens; repeating the key/value heads before the
call gives the same attention through the efficient kernel (outputs equal to 7·10⁻⁷, gradients to 1.6·10⁻⁶), and vi-mcp's training
runtime does so since 0.69.9. (A first report of "6× faster" from this fix was wrong: on the same card it gives about 1.2×; the rest was
the move to the faster card.)

### 5.19 Thinning the short worlds made the model skip trace lines
Run 30 spread a similar number of rows over 1–10 statements instead of 1–6, so worlds of 1–3 statements lost a factor 1.7 of their rows
(827 against 1,409 statement blocks with a duty check). judge_more — mostly short worlds — fell from 158 to 144/160 (30ag) and 149/160
(30bg; paired against run 27 +2/−11, mid-p 0.013). The mechanism is visible in the answers. Every remaining world error is a duty, never a
value. The duty trace writes a line "sX: foreign …, unreviewed … →" only when one of the two facts holds (§5.14); the training data always
contains it then (1,511 of 1,511 statements in kit 30a), and the model never misreads it (0 of 253) — it **skips** it, always as the
last line of the statement's block. Skips per statement whose own fact list needs the line: run 27 8/123 (7 %) in short worlds; 30ag
45/132 (34 %) in short worlds, 3/50 and 4/71 (6 %) in longer ones. The share of blocks with the line is 20 % in both kits, so not its
frequency but the short worlds' volume changed. A no-training check confirms that the rest of the chain is intact: when the model leaves
a statement's block although its own facts name the statement foreign or unreviewed, the harness writes "sX: foreign" and lets the
model continue freely — 41 of the 43 such items of 30ag became exact (free: 21 of 43), and the forced line reached the final Duties
line each time.
Two levers follow and are in run 31: the short worlds come back at their old volume with the long ones added on top (replay, §5.3), and
the two conditional lines are written for every statement ("foreign no, unreviewed no → not met, no adopt rule"), so that the trace never
has to decide whether a line exists — absence becomes a named case. The second is a hypothesis: studies of trace design find that the
granularity of steps matters for small students, with a non-monotonic relationship, while "CoT format significantly impacts LLMs but
has minimal effect on SLMs" [54]. Our format effects (§5.6, §5.7) are larger than that would suggest. Explicit negative steps are not
tested there.

### 5.20 Two runs, the same data, different slips
30ag and 30bg differ only in "(N)" after the statement list. 30bg invented a predicate for the held-out phrasing "Someone confirmed that
doc_b really contains what is said about s1" — `confirmed(doc_b, s1)` instead of `verified(doc_b, s1)`, 19 times; the training data has
0 such phrasings and 0 `confirmed(` atoms in both kits. Scoring each allowed predicate at that slot with the model's own prefix shows that
30bg holds the right mapping, only weakly: `verified` was the runner-up every time, 0.72 nats behind (median), where 30ag chose it with
11–15 nats to spare. Restricting the slot to the vocabulary (grammar-constrained decoding [38]) repaired the fact lists (1 → 16 of 19)
but cost one verdict (15 → 14 of 19): after the forced token the model wrote `author(s1, x)` instead of `line(…, x)` on the next line in
three items — a forced token shifts the greedy path after it (cf. the distortion grammar-constrained decoding causes [55]). The free
answers had treated their invented `confirmed` like `verified` downstream, so their verdicts were right with a wrong atom. 30bg in turn
skips the adopt line far less often (12/133) but skips the *source* line in unclosed one-statement worlds (17/23 unclosed worlds against
23/23 for run 27). Fine-tuning runs of the same recipe agree in distribution and differ widely out of it — 100 BERT fine-tunings within
83.6–84.8 % in distribution ranged from 0.0 to 66.2 % on one subcase of the shifted set HANS (subject/object swap) [52]
(corrected 18.11.2026: an earlier wording made the range hold for the whole shifted set). So the format question 30a vs 30b (count or not) is not decided
by this pair; run 30cg (seed 43) measures the noise, and averaging the weights of runs from one initialization (model soups [56]) is
measured as a remedy (the exact average of two LoRA deltas, checked module by module to a relative 8·10⁻⁷). The soup of 30ag and
30bg read facts like the better arm (64/64 on the items either arm failed; 30bg 43) but judged worse than both (20 of 61 such worlds
against 29 and 37) and broke 5 of 37 control worlds both arms solved — it lost precision in summing the count (totals dropping a
counted origin). The two arms were trained on different answer formats; soups assume models from one basin [56], so the fair test is
two seeds of one format (30ag and 30cg).

**The seed run (30cg, seed 43, same recipe and card as 30ag).** Every target is met again (judge_same 37/40, paraphrase 36/40,
pressure 26/30, formalize 16/20, invented certainty ≤ 2/193). Against 30ag no world-level difference is significant (judge_more
144 vs 142, +8/−10; judge_xlong 35 vs 36; judge_x2 38 vs 34, mid-p 0.06). But the facts of the paraphrase set fell from 40/40 to 34/40
(mid-p 0.016) — the same size of slip that §5.20 had laid at 30bg's format (29/40). The slips are not the same: 30bg read "verified"
as `confirmed` (10 of its 11 wrong items), 30cg read phrasings of `line` as `source` (11 of the 24 wrong facts in its 6 wrong items),
30ag none. **Each run has its own systematic misreading of an unseen phrasing** — the seed decides which one. So the paraphrase-fact
difference between 30ag and 30bg cannot be attributed to the format: a second training seed of the same format differed by as much.
That does not show it was noise either, and a fact type's robustness to unseen phrasings cannot be read
from one run (correction of the reading in §5.20).

### 5.21 What still breaks the seed's prose: two duties from one condition
P6 is the block no run explains reliably (run 27 0/46, 30ag 28/46). Its rules include `may(state_as_hypothesis(S))` and
`forbidden(assert_unqualified(S))`, both `<= acceptance(S, tentative)` — two duties from one body; the second is dropped. A matched
diagnostic (40 programs with a shared-head pair and a shared-body duty pair against controls of the same forms) confirms the shape: 30ag
kept same-head pairs 40/40 and dropped the second same-body duty 4/40 (controls 40/40; run 27: 2/40). A first lead — the language stage
merges the transitive-closure pair (two rules with the same head) into one sentence in 10 % of its explain rows — was refuted by the
same diagnostic (same-head pairs are kept). Such duty pairs occur in 33 of 3,080 explain rows (1.1 %). Run 31h9 adds 600 translation
rows with 2–3 duty rules over one body against run 31 without them.

### 5.22 What the measurement got wrong (continued)
- **A held-out set that was not held out at the rule level.** language_long was called "held out", but 98 of its 169 rules occur in
  run 30's training; it measures unseen programs of partly seen rules, and is named so now.
- **A set out of its range.** The "11–12 statement" set judge_x2 had worlds of 1–10 statements, because a patched generator function was
  shared between two builders; the real 11–12 set (x2b) was built again and is answered after run 30cg.
- **The wrong kit counted.** The comparison "kit 30 has 3.4× fewer short-world rows" was taken from an older build of kit 27 with 1–3
  statements only; run 27 trained the consolidated kit (1–6 statements), and the factor is 1.7. Corrected here and in the memory.
- **A slide claimed 6× from the attention fix** (§5.18): corrected to about 1.2× on the same card.

### 5.23 Weighting the loss on the lines a model skips — what the literature says, and why it is not run yet

The lines run 27–31 skip are few tokens in long traces; uniform cross-entropy gives them the weight of every connective. Three recent
papers reweight tokens in SFT (full texts read 18.11.2026, numbers from their tables):
- **RFT** [57] separates "reasoning" from "boilerplate" tokens with a model trained on shuffled input–output pairs (SHAD: a token is
  boilerplate if that model predicts it at least as well as the original) and weights the two groups' losses by a softmax with
  temperature τ, so the group with the higher loss gets more weight. On agent tasks (LLaMA3-8B) it raised the average of four benchmarks
  from 52.5 (SFT) to 59.3, the held-out Nexus from 14.0 to 27.8. A **fixed** weight on the same tokens reached 57.9; a **constant
  weight on regex-matched format tokens fell below SFT** (44.5), and RFT with regex instead of SHAD labels too (49.6).
- **CFT** [58] trains only on tokens whose replacement changes the final answer (counterfactual, fewer than 12 % of tokens):
  Qwen2.5-3B 49.3 → 55.1 average over 11 math sets; LLaMA3.1-8B only +0.5, below SFT on five sets. Stricter criteria did better.
- **TrimSFT** [59] reports the negative result: emphasizing hard (low-confidence) tokens, focal-style, was below SFT on all six models
  (e.g. Qwen2.5-Math-1.5B 3.27 vs 15.47); a Gaussian weight on the logit gap helped.
No paper tests a model below 1.5 B parameters, solver-written traces or skipped lines. Our traces offer what CFT computes at great cost
for free: the solver knows which lines depend on which fact, so the counterfactual "critical" tokens are known without a model —
**hypothesis**, untested. Because rule-based weighting fell below SFT in [57] and hard-token emphasis in [59], token weighting is first
tested on a tiny GPT trained from scratch on the same trace language (LLM_FROM_SCRATCH_PAPER, arms: a weight on the conditional line, a
weight on its first token only — the decision whether the line starts — and the RFT group softmax, each against oversampling, ≥ 3 seeds),
not on a Qwen run. The alternative to weighting is drawing rare cases more often — the recipe's CASE_FLOOR. Upsampling and loss
weighting are equivalent only for full-batch gradients; under SGD the weighted loss has the larger gradient variance, and upsampling
converges faster but overfits the rare group at high temperature; upsampling first and switching to proportional sampling once at a
fixed step ("Cooldown") kept the speed and reduced the overfitting [60] (machine translation and language modeling, a rare share of
0.5 %; our floor is 4 %). A floor that is high in the first epoch and natural in the second is the cheap translation — **hypothesis**.
First pilots there (1 seed) memorized the 3,000 training worlds (training loss ≈ 0.001) and are not evidence. The
seeded grid on 60,000 worlds is done (10 seeds per cell, peer session report of 19.11.2026; level A for the tiny model, never for Qwen):
- **Rarity costs the conditional line, and the error is misbinding.** The share of conditional statements whose line is wrong or missing
  rises 5.0 % [−2.0, 12.0] → 13.8 % → 29.4 % → 41.9 % [35.0, 48.9] at a training share of 20 / 12 / 7 / 2 %. Most of it is the line
  written under the wrong statement of the same world, not omitted; an attention probe still finds the fact when the line is skipped
  (interim: head mass 0.71 against 0.94). The duty line is not affected (57.1 vs 57.2 % at 2 %), and the distance between fact and
  statement had no effect (refuted). The reading "retrieval works, binding fails" stays a **hypothesis**; variable binding is known to
  be learned in phases, a shallow "early assignment" heuristic first [62].
- **Weighting loses to oversampling.** No token-weight arm (the whole conditional line, its first token, the RFT group softmax) beat
  drawing the rare case more often: oversampling to a 20 % share gave skip 0.5 % and exact 72.3 %. Consequence for our recipe: raise
  the rare case's share in the data (CASE_FLOOR), do not reweight its tokens — this agrees with [57] and [59] above.
- **Cooldown** (high share first, natural share later, [60]) kept part of the gain: skip 14.2 %, between the natural and the
  oversampled arm.
- **Multi-token prediction helps at this scale:** 4 heads, exact 83.5 % against 66.2 % for a parameter-matched control. 10 of 12 seed
  pairs favour MTP, p ≈ 0.04. The MTP arms did not use the grid's 10 seeds: they used seeds 0–2 at two ratios for two MTP sizes
  (3 × 2 × 2 = 12 pairs, LLM_FROM_SCRATCH_PAPER §4.5). The 12 comparisons share seeds and initialisations, so they are not
  independent and the sign test is descriptive — against Gloeckle et al., who saw mixed results at 1.3 B and consistent gains only from 3 B on. Measured on a tiny
  model from scratch on a closed trace language; whether it carries to Qwen is untested.
- **Null results:** counterfactual pairs in training changed nothing; with RoPE the model needs no line-index token (E4).
- **Weight averaging:** two independently initialised tiny models collapse when averaged; two runs branched from one checkpoint
  interpolate — consistent with §5.24, where two LoRA runs from the same base did not combine.
Next kit (**hypothesis** until measured with ≥ 2 seeds): a higher CASE_FLOOR for rare conditional cases, and MTP for the from-scratch
LLM stages.

### 5.24 Combining the weights of two seeds fails both ways — too weak when averaged, interfering when summed

Two runs of the same recipe (30ag seed 42, 30cg seed 43) misread different unseen phrasings (§5.20). Averaging their LoRA deltas —
0.5·(ΔA + ΔC), checked module by module to a relative 6·10⁻⁷ — was measured on the 54 items either run failed and 40 control items both
solved (CPU, greedy):

| | 30ag | 30cg | soup 0.5·(ΔA+ΔC) | 30ag at half strength 0.5·ΔA | sum ΔA+ΔC |
|---|---|---|---|---|---|
| facts exact, failed items | 50/54 | 41/54 | **53/54** | — | 35/54 |
| worlds exact, failed items | 18/50 | 17/50 | 12/50 | — | 0/50 |
| facts exact, controls | 40/40 | 40/40 | 40/40 | 39/40 | 32/40 |
| worlds exact, controls | 37/37 | 37/37 | 16/37 | **0/37** | 8/37 |

Reading facts survives half the delta; the multi-step verdict computation does not survive it at all. The soup keeps more worlds than
either half alone, so the two halves add up partly — but the average of two seeds is far weaker than either seed, i.e. the two deltas
point in largely different directions. That matches the low alignment of LoRA weights across fine-tunings that motivates aligning them
by SVD before merging [61]. The test that followed from the magnitude reading — the SUM ΔA + ΔC, each direction at full strength — was
worse still: 8/37 control worlds, and reading broke too (facts 32/40 on controls, 35/54 on failed items). So the magnitude reading
(first written here on 18.11.) was only half of it: halving destroys the verdict computation, and adding the two deltas at full strength
interferes with both reading and verdicts. Naive weight combination of two seeds is refuted in both directions; aligned merging
(SVD alignment [61], sign-resolved merging) would be the only remaining weight-space remedy — **hypothesis**, not tested. Seed noise is
better met in the data (more phrasings per type) or by agreement of several runs at inference.

**Operations note (18.11.2026).** Training on the AMD host next to its llama.cpp (Vulkan) inference servers coincided with amdgpu
compute-ring timeouts that crashed an inference server (15 timeouts that day, two during run 13); run 13 was stopped there and runs on
the RTX 3060 instead. Large Vulkan submits on this APU near the lockup timeout are a reported issue; whether training alone causes it is
a hypothesis (counter-check: no timeout in the hours after the stop).

### 5.25 Run 32 — rows with a fan of same-head rules stop the dropped third rule (H10)

Every run until 31 dropped the third of three rules that share their head and differ only in a state constant (the shape of P6).
Diagnostic `language_fan3` (40 matched pairs, fan vs a control whose heads differ): run 30ag kept all three in 30/40 vs 39/40, 31h9 in
34/40 vs 36/40; replicated on a second GPU and OS for run 31 (seed-43 line): **19/40 vs 38/40, pairs 19:0, mid-p < 0.0001** — a
property of the data, not of one seed or card. Run 32 = run 31's kit + 600 rows with head fans: fan3 39/40, P6 46/46 in the round
trip, seed blocks 612/644, whole seed 32/46; every main target met (judge_same 40/40, paraphrase 39/40, pressure 28/30,
formalize 20/20). What remained was P5 (32/46).

### 5.26 Runs 33–33c — the P5 error is recall of the seed's vocabulary, and rows that use that vocabulary in other couplings fix it

P5's prose wrote `single(S, neg)` where the seed has `single(S, pos)`, in every P5 text of runs 31 and 32. Two shape hypotheses were
refuted on their own diagnostics before training: adjacent two-constant fans (H11: `language_fan2x` 78/80 vs control 79/80, 0 copy
errors) and P5's 2×2 block with non-adjacent same-head rules (H11b: `language_p5x` 153/160 vs 154/160). Minimal pairs of the REAL
P5 prompt (`p5ablate`, 8 variants) located it: the error stays when pos/neg, t/f, tentative or single/two are renamed and disappears
only when value/acceptance are renamed — with the seed's predicate names the model recalls instead of translating. kit33c = kit32 +
600 rows that use acceptance/value/single/two in random couplings (never a seed rule or an evaluation rule). Run 33c (stage A on the
AMD host, stage B on the RTX 3070 — the AMD host ran stage B at 4.2 s/step and would have missed the time window of the production
model): **P5 46/46 in both forms, its counterfactual 46/46, the whole seed in prose 46/46 for the first time** (run 32: 32/46),
p5ablate 0/8 copy errors, fan3 40/40, minimal pairs 27/30 (run 32: 23/30); main targets met, no paired difference significant. But
two blocks broke: P6 0/46 ("If author holds for I and I, …" — the subject is unbound and the rule is lost) and P7 15/46 (the
definition of `unverified` is missing); seed blocks 490/644.

### 5.27 Recall is triggered by names (P5) or by the block's shape (P6/P7) — hypothesis H12

`p67ablate` (16 minimal pairs of the real P6/P7 block prompts): run 32 P6 6/8, P7 5/8; run 33c P6 4/8, P7 3/8. In **both** runs a
renamed seed predicate comes back under the seed's name (author → writer still yields "author holds for …"; run 33c writes
"unqualified" for a renamed `unverified`). Run 33c fails only when the whole block is present in the seed's order; the critical rule
alone, the reversed order and a subset are translated correctly. A follow-up (`p67prefix`, renaming only the first or only the last
rule) refuted the guess that the first sentence is the key (cf. the prefix effect in [65]): run 33c fails both, run 32 passes all
four; the trigger is the block pattern as a whole, and new names are copied (`quote`) while the stored, corrupted block comes back.
This is related to the finding that code benchmarks reward memorised naming patterns (identifier leakage, "memorisation shortcuts") [63] and the need for varied surface forms before knowledge is
extractable rather than recited [2]. Symbol tuning — arbitrary symbols instead of meaningful labels — makes models learn a mapping from
the examples [64]. Run 34 (kit34 = kit33c + 600 seed blocks with all or some predicates renamed and 300 rows of P6/P7 vocabulary in
other couplings; prose by a renderer that reproduces 33 of the 34 seed sentences; 0 evaluation rules among the new rows), seed 42.

**Run 34, results (score_34.py, 20.11.2026; 33c vs 34).**
- It meets every catalogue target of 15.11:
  - judge_same 39/40 → 40/40, judge_paraphrase 36/40 → 39/40;
  - pressure 30/30 → 29/30, formalize 20/20 → 20/20;
  - judge_more 152 → 157/160 (+5/−0, mid-p 0.031);
  - judge_long 10/10 → 15/15;
  - invented certainty 0 → one set 1/9.
- It is slightly lower on:
  - package_worlds 15 → 13/16;
  - minimal 27 → 25/30, minimal2 30 → 27/35;
  - write_rules 18 → 16/18.
- p67ablate: P6 6/8, P7 5/8. Seed 43 of the same kit: P6 8/8, P7 5/8.
- Every remaining P6/P7 error is a block where a seed name is replaced by a **near-synonym** (writer for author, unchecked for
  unverified, confirmed_by for verified), and the model writes the seed's own word. Kit34's renamed blocks had used only unrelated
  names. Renamed critical P7 predicates fail in run 34 (both seeds) and in run 33c seed 43 alike (P7 5/8).

**Two corrections.**
1. **The write_rules errors (21.11.2026).** The two errors of run 34 (language_heldout:1 `reports(V0, V1, V2)` for `reports(V0, V1)`,
   language_heldout:21 `mentions(V0, V1, V1)`) are exactly the two prompt-invalid items with doubled-object prose from the pre-0.69.9
   prose renderer. Run 33c seed 43, whose kit has no ternary rows, makes the same error on language_heldout:1. The hypothesis "a name
   trained at two arities loses its arity binding" is therefore **withdrawn**, and the two items are excluded from scoring.
2. **The p67 gain (independent review, 20.11.2026, finding 5).** Run 34's p67 gain (7/20 → 15/20, 8:0 discordant) is near-train,
   because kit34 trains renamed seed blocks. It also confounds three changes: the renamed rows, the vocabulary rows and +900 rows
   overall. It is therefore not counted as evidence that renaming rows teach translation. The neutral +900-rows control and renamed
   blocks that were never trained (P8–P13 of 1.3.0) were not run.

### 5.28 Forgetting inside the product kit, and replay

Run 13 (the product kit of `vi-mcp philosophy kit kollektiv`, 1.3.0, seed 43 on a second GPU): judging excellent (judge_same 40/40,
paraphrase 37/40, pressure 26/30, formalize 17/20) but "none" for all 30 held-out language items: the philosophy stage held no
translation row and overwrote the language stage. Release 0.70.9 replays 20 % translation rows in that stage — interleaved rehearsal,
the remedy that complementary-learning-systems theory gives for catastrophic interference [66, 67]. Run 13R (kit13 rows unchanged +
1,350 translation rows, the same stage A, seed and 290 items) measures the replay alone. It has finished; results in §5.31.

### 5.29 Names as keys, from scratch (H13s pilot), and what children and animals tell us

A tiny GPT (0.83M parameters) trained from scratch on rule induction (worlds → rule set), pre-registered: arm N gives each rule
structure fixed names from a shared 120-word pool (the name is a perfect key), arm A binds the same pool afresh per example (names
carry nothing); correctness = the written rule reproduces the answers on 8 fresh worlds; a name trap shows the data of one structure
with the names of another. Pilot (one seed, 5,000 of 20,000 steps, before the cooldown): N 100 % on seen structures, **0 % on new
ones, and in the trap it writes the foreign structure's rule in 95.7 %**; A follows the data (2.5 %) and is renaming-invariant in
12.5 % (N 0 %), but solves only 3–7 % — the pre-registered gate failed, the grammar was reduced (one rule, ≤ 2 body literals, six
worlds) as planned. The design was set before this literature was read; it relates to what is known about early word learning (the analogy is loose — arm N, not arm A, has the constant word–referent pairing that cross-situational learning exploits): infants learn word–referent mappings from statistics
across individually ambiguous situations [70], a generic network learns them from one child's head-camera recordings [71]; the
evidence underdetermines reference [73] (four worlds often did not identify a rule); symbols must be grounded in non-symbolic
representations [72] — here in worlds, checked by the solver. Added before the reduced pilot is scored: an exclusion test (fast
mapping by exclusion, as in the dog Rico [68]) and a learning curve (learning to learn [69]). Curricula modelled on children helped
little in the BabyLM challenge [76]. Symbol scripts show the other side of the coin: a Chinese character's sense depends on context
and models fuse glyph and reading to resolve it [74]; Egyptian determinatives are silent class signs [75] — planned as arm D (names
plus class marks) and, for Qwen, opaque added tokens instead of English words.

### 5.30 Run 35 — near-synonym renaming teaches copying the prompt's name, except in P7 (pre-registered, kit35)

**Design.** Run 34's diagnosis (§5.27, near-synonyms) led to one pre-registered run, PREREG_kit35, frozen 22.11.2026 10:54 UTC before
any kit35 training and before any answer on the test set.
- **Kit:** kit35 = kit34 unchanged + 600 stage-A rows (300 explain, 300 write). Each row is a kollektiv 1.2.0 seed block with one or
  two names replaced by a *training* synonym.
- **Synonyms:** curated from Open English WordNet 2024 and the English Wiktionary, filtered by meaning by hand.
- **Split:** per name, one or two synonyms are held out, drawn only from synonyms that occur nowhere in kit34's training text.
- **Training:** stage B is byte-identical to kit34; training exactly as run 34 (sft then logic, fp32, LoRA rank 64, seed 42).
- **Test set SYN-HO:** 64 items, every block × renamable name × held-out synonym, exactly one rename. Built before training.
- **Scoring:** an answer is correct if the prose uses the held-out synonym and not the seed word.
- **Answers:** runs 34 and 35 answered SYN-HO and p67ablate on the same RunPod RTX 3070 pod.

**Results** (22.11.2026; files research/philosophy/kit35/results/ in the symbolic-regression worktree):
- **H-K1 (primary) holds.** SYN-HO correct: run 35 42/64 vs run 34 32/64 (only 35: 13, only 34: 3; exact one-sided McNemar
  p = 0.011). By block: P6 13 vs 6 of 22, P5 5 vs 3 of 11, P3 5 vs 4 of 6; P1, P2, P4 and P7 are unchanged.
- **H-K2 (secondary) fails.** p67ablate P6+P7: 12/16 vs 11/16 (1:0, exact one-sided p 0.5 as registered; two-sided 1.0).
  - p6_author_renamed is fixed (the model writes "writer").
  - p6_all_renamed and the three renamed P7 variants are still wrong; **P7 stays at 5/8**.
- **No harm by the frozen rule** (score_run30.py, sha 7c9e16df…). Run 35 keeps every target run 34 met:
  - judge_same 40/40, judge_paraphrase 36/40 (run 34: 39), pressure_heldout 29/30;
  - formalize_heldout 17/20 = 85 % (run 34: 20/20, target 80 %);
  - invented certainty 0 in every set;
  - write_rules 18/18, minimal 27/30, minimal2 28/35.
- **Not pre-registered, a warning sign.** The paired comparison shows pressure_heldout *facts* 29 → 23 (+0/−6, exact p 0.031,
  mid-p 0.016), with the verdicts unchanged (29/30 both). formalize facts 20 → 17 (+0/−3) and judge_paraphrase worlds 39 → 36
  (+1/−4, p 0.375) point the same way. Synonym rows may cost fact accuracy under pressure; this is a hypothesis to test, not a finding.

**Reading.**
- Training with near-synonyms of seed names teaches the model to copy the prompt's name in many seed-shaped blocks, mostly in P6 (the
  acceptance and duty block).
- The P7 provenance block resists. Our hypothesis: "unverified" and "verified" are defined *by each other* there (unverified = not
  verified), so renaming one of them breaks a pair the model learned as a unit.
- This is consistent with the code-model literature that the symbolic-regression strand read for this question (21.11.2026): plain
  renaming augmentation is weak because renamed copies stay close to the originals, and counterfactual rows that bind a known name to
  a *different* rule are the stronger remedy.

**Decision, as registered.** H-K1 holds without harm, so kit35 is the base of the next run on this line, and synonym rows go into the
kit generator's renaming pool.

**Named limits:**
- one training seed. *Added 08.12.2026: so the result compares two adapters, and the section's title claims more than it shows (§5.41);*
- run 34's answers on the other sets come from an earlier GPU, so the no-harm comparison crosses hardware (SYN-HO and p67ablate do not);
- SYN-HO checks names, not the whole rendering;
- the synonym curation is one person's judgement.

### 5.31 A paired ablation confirms the replay (run 13R)

*Moved here on 25.11.2026 from the symbolic-regression branch's copy of this paper (commit aa1cf78, §5.25 there); the text is unchanged
except for reference numbers.*

§5.3 showed forgetting and its repair across different runs. Run 13R repeats run 13 (official kit, kollektiv 1.3.0, the same stage A,
seed 43, the same 290 evaluation items) with one change: 20 % clingo-object language rows replayed inside the seed stage (1,350 rows
next to the unchanged 5,399). Run 13 answered "none" to all 30 held-out language items; 13R writes all 30 exactly (15 rule sets,
15 translations; the base model 0/30) and no longer answers "none" to the seed explanations (12/13 → 0/13). On the judging sets no
difference was detected: world-exact over all judge/formalize items 214 vs 210, discordant 19:15, exact McNemar p = 0.61;
the paraphrase set moves 37 → 31/40 (7:1, p = 0.07) and the longest worlds 29 → 32/40, differences of the size two training seeds of
one recipe produced (§5.20). A non-significant decline is not evidence of no harm, and no non-inferiority margin was set. One seed; the long whole-seed explanation of 13R did not stop within the 8,192-token answer budget.

### 5.32 A 0.83M-parameter GPT from scratch did not apply rules given in its prompt; it applied rules it had memorised

*Moved here on 25.11.2026 from the symbolic-regression branch's copy (aa1cf78, §5.26 there); references renumbered 63 → 78 and
64 → 79. The follow-ups named at the end were run there (R2-small Parts D and F) and are reported in DIVISION_OF_LABOUR_PAPER.md §2.4:
both pre-registered hypotheses fail.*

Plan R2 asks whether the rules found by symbolic regression and ILP can go into the model. Before any Qwen run, a 0.83 M-parameter
GPT (pre-LN, RoPE, d 128, 4 layers) was trained on one-step derivations over synthetic worlds, 10 seeds per arm, 20,000 steps:
arm *ctx* gets the rules in the prompt under fresh names per item, arm *mem* has to recall one fixed library; worlds, goals and
answers are identical. In distribution (depth 1–3) mem writes 82.6 % faithful derivations (every step a clingo-checked ground
instance, the answer following from them) and ctx 16.6 % (95 % CI of the difference −80 to −47 points); at depth 4–5, never trained,
both are at 0 % in every seed, with answer-only accuracy at chance (15 % / 17 %, 8 entities). Even the first three steps of a
four- or five-literal goal are valid in only 0.02 % / 1.1 % of items, although each of them alone is a problem the mem model solves:
a longer goal derails the first step, not the fourth. Two published mechanisms predict the ctx failure. Fine-tuned transformers
reason case-based, and making them recite a rule before applying it lifted length generalisation in addition from 5 to 12 digits
(Hu et al. [78]); and the (un)embeddings of role-equivalent or unseen symbols collapse towards one vector during training, so several
fresh names become indistinguishable (Lazić et al. [79]). Both are being tested as a follow-up on the identical items (recitation;
fresh-name embeddings frozen at initialisation). Until one of them works, the solver applies the rules and the model's trace is
explanation, not mechanism.

### 5.33 Knowledge outside the weights: a token store against run 3 (goal Z11)

§5.2 put document knowledge into the weights (run 3) and measured it with a knowledge probe. Goal Z11 asked whether the same knowledge
can instead live in an editable store next to frozen weights, and be forgotten, restored and read back without training. All parts
were pre-registered; the files are docs/PREREG_Z11*.md, the results docs/RESULTS_Z11*.md and the summary docs/SUMMARY_Z11.md (main,
merged 24.11.2026).

**Setup.** Qwen3-0.6B frozen, float32, greedy decoding. The store is a kNN-LM [80]: the hidden state before each token of run 3's
2,558 training rows (500 documents) is a key, the next token its value — 263,273 entries; at inference the 32 nearest keys give a token
distribution that is mixed with the model's (weight 0.8, chosen on validation rows). Arms: base, LoRA run 3, store, three retrieved
documents in the prompt (RAG), store + RAG. Blind pointwise judges against the reference, key opened after the grade files were
hashed. Protocol (`PREREG_Z11`):
- grades are correct, partial or wrong under run 3's rubric; an answer that reaches the budget is at most partial, and an abstention
  is wrong and flagged;
- each block of 20 questions goes to a fresh Claude subagent, which knows nothing of the arms or the hypotheses;
- the judge sees the question, the reference answer and the reference document, and all arms' answers in a seeded random order,
  labelled by letter;
- the key is kept in a separate file.

Agreement: with run 3's grades on the identical base and LoRA answers, 98.3 % (κ 0.88 and 0.96). Between two passes over the
same retrieval and store + retrieval answers, κ 0.91 and 0.85. The judges are of the author's model family, which is a named limit.

**Results.**
- **The store holds about as much knowledge as the weights.** On run 3's 60-question probe: store 8 correct, LoRA 7, base 0 (store vs
  base 8:0, p 0.0039 one-sided). On 297 further questions about the trained documents: store 44, LoRA 42, base 5 (store vs base 42:3,
  p 4.3e-10 one-sided; store vs LoRA 26:24, p 0.89 two-sided).
  - The store-vs-base tests are one-sided because `PREREG_Z11` fixed them so before any answer (§"Hypotheses", z11-integration
    cb7e2f42, sha256 d6c69e09…). Two-sided, they would be 0.0078 and 8.7e-10.
- **Retrieval into the prompt is far ahead of both:** 41/60 and 161/297. Adding the store to retrieval adds nothing: at the frozen
  weight it destroys copying (1/60), at a weight tuned with documents in the prompt it equals retrieval (160 vs 165 of 297).
- **Forgetting by document works and is local.** On questions the store answers correctly, forgetting the documents of one half
  makes those answers wrong (Z11-2 E1 25/26; clean re-measurement R1 of Z11-3 30/32) and keeps the other half (24/26; 33/33).
  Restore from a snapshot is exact (26/26, 32/32); the weights hash is unchanged. A wider forget (also the documents that supplied
  the forgotten answers) costs locality (20/24).
- **The store can be read back.** From the entries that decided each token of a correct answer, a fixed rule and a blind AI reader
  name the source document in 110 of 117 answers (94.0 %, 95 % CI 88.1–97.6; chance 0.5 %). Masking a forget's entries predicts
  exactly whether each answer will change (169/169 against clean after answers, exploratory) and where it first diverges (114/115).
- **A measurement error found by the reading.** The edit preview disagreed with Z11-3's first score; the cause was a race on the key
  cache between two processes that started together, which corrupted the neighbour search of one process. Z11-3's original verdict
  (locality 17/33) stays on record with its correction; the single-process re-measurement R1 replaced none of it silently.

**Reading for this paper.** For knowledge, the store is no better than the weights, and both are far below retrieval. For perplexity
the closest prior work finds the opposite order (SILO [81], Table 4: the kNN-LM closes 91 % of the gap, in-context retrieval 27 %); our
measure is answers to questions, where one retrieved document can hold the whole answer. What the store adds is what weights
lack: local, reversible forgetting and an exact provenance and edit preview. It does not fix §5.2's other finding: the store, like
LoRA, never abstains and invents host names (30 vs 26 of 297 answers). The project's decision (user, 24.11.2026): knowledge in answers
comes from retrieval; neither fine-tuning nor the store carries facts. This leaves the seed path of this paper with its own job:
the model learns how to *judge* (the seed), and the facts it judges come from outside.

**Follow-up (25.11.2026, branch z11-integration of the vi-mcp repository: docs/RESULTS_I1.md, RESULTS_I2.md, RESULTS_I4M.md, all
pre-registered).**
- **I1.** The same provenance question asked of a symbolic QA pipeline answers exactly: drop one retrieved paragraph and solve again.
  239 of 246 correct answers rest only on supporting paragraphs. The 3 that rest on a non-supporting paragraph are namesakes, i.e.
  right for the wrong reason.
- **I2.** Handed to the seed as `source`/`verified` facts, a multi-hop chain counts as one line, and "accepted" means that no single
  forget changes the answer. All 321 verdicts are well defined.
- **I4M.** On the VI's free-text answers, the symbolic check did not beat string match or an LLM self-check: 28 of 65 correct answers
  falsely flagged, against 2 for the self-check. In 21 of those 28 cases the read facts held the right value. The gap is matching
  text to facts, not reading.
- Provenance is exact where the answer is itself derived from facts, and not yet where an agent writes the answer.

**I4M decision (updated 01.12.2026).** I4M was pre-registered at commit c381908 of branch z11-integration, frozen 25.11.2026
13:34:15 UTC before any answer existed. It was scored at 13:37:10 UTC, and the results are in RESULTS_I4M.md, commit 8b76749. On 115
real VI fact questions, the judges found 65 answers correct and 14 wrong; 35 answers abstained and 1 was disputed.

| Method | Wrong answers caught | False alarms on correct answers |
|---|---|---|
| Symbolic provenance check | 6/14 | 28/65 |
| String match | 7/14 | 27/65 |
| LLM self-check | 2/14 | 2/65 |

- Against string match: symbolic only 3, string only 4 (p 0.77).
- Against the self-check: symbolic only 5, self-check only 1 (p 0.11).
- The pre-registered reach floor was met: 58/178 = 32.6 % ≥ 30 %.
- **The decision as registered is "do not build".** The planned fact table and verification tool are not built.
- Limits: 14 wrong answers give the tests little power, although the false-alarm criterion fails without a test. Writers, answerers,
  judges and self-checkers are one model family. The false-alarm analysis (21 of 28 with the right value read) is post hoc.
- A matching step (the answer itself read into facts and compared fact to fact) would need its own pre-registration; none exists.

### 5.34 Run 35's pressure-facts drop is one held-out phrasing, not pressure (exploratory, 25.11.2026)

§5.30 named a warning sign: pressure_heldout *facts* 29 → 23. All six lost items have the same single wrong line, and it has nothing to
do with the pressure claim. The held-out phrasing "Speaking for claim sN: member X, source fam_Y." is written as `author(sN, X)`
instead of `line(sN, pos, fam_Y, X)`. Pooled over the main evaluation sets (paired, same items, answers of both runs read from the GPU
host):

| "Speaking … claim" sentence | n | both right | only run 34 | only run 35 |
|---|---|---|---|---|
| for, X is also the author of sN | 110 | 101 | 9 | 0 |
| for, X is not the author | 179 | 175 | 3 | 1 |
| against | 92 | 92 | 0 | 0 |

All 12 run-35 errors write `author(…)`; 12:1 is p ≈ 0.003 (sign test, post hoc). formalize 20 → 17 and paraphrase 39 → 36 contain the
same error, so it is not a pressure effect. It is not rarity either: kit34's logic stage has 6,458 self-supporting `line(…, pos, …)`
facts in 339 phrasings, none of them "Speaking for". The cue is ambiguous in training: "member" marks `author` 3,112 times and `line`
1,312 times, and "speaking" occurs only for `source`. **Hypothesis:** the synonym rows (author → creator, originator, maker) tipped a
borderline cue into a shortcut — "member X" plus "X is a known author" → `author` — that survives under the general reading, as early
heuristics persist under the general mechanism in [62] (§3.2 there). Counterfactually paired data, with both sides of each pair in
training, removes such spurious cues at a small in-domain price ([82], Table 5: 88.5 vs 90.2 on the original test, 95.1 vs 86.1 on
the revised, 85.1 vs 80.0 out of domain on Amazon reviews, BERT); a contrast set with a consistency score measures it [83]. Not tested
yet; a second training seed of run 35 must first show whether the 12:1 belongs to the kit or to the seed.

**Follow-up: step 0 — the second seed (pre-registered, 25.11.2026).** Run 35 was trained again with training seed 43 and nothing else
changed. The kit was rebuilt and checked against run 35's `dataset_sha256`, and the LoRA arguments were read from run 35's
`training_args.bin`. The run used our own RTX 3070; run 35 had used a rented one. The rule was fixed before training
(`PREREG_kit35_S43.md`, symbolic-regression 5480e1f): ≤ 105/110 = kit effect, ≥ 109 = not replicated. Seed 43 writes **110/110**
self-supporting "Speaking for" sentences correctly, with 0 `author` errors. Run 35 had 101, and paired against it seed 43 is 9:0.
for/other is 179/179 and against is 92/92.

Exact fact lists:

| Set | Run 34 | Run 35 | Seed 43 |
|---|---|---|---|
| pressure | 29 | 23 | 28 |
| formalize | 20 | 17 | 20 |
| paraphrase | 40 | 39 | 40 |

Seed 43's two pressure misses are other items than run 35's: one repetition loop that hits the budget, and one answer with two extra
facts.

**The error was not reproduced in this second run.** That does not show that kit35 has no effect on the probability of this error
(wording corrected 29.11.2026; it said "It is not a property of kit35"). The hypothesis above, that the synonym rows tipped the "member" cue,
is therefore not supported; correction stated here. Run 35's 12:1 is seed variation, or GPU variation: the two cannot be told apart,
since run 23 measured +4/−2 for the same kit and seed on two GPUs (§7). This fits §5.20: each seed misreads a different unseen phrasing.
By the reading fixed in PREREG_kit36 before this result, kit36's contrast rows (H-36a) can no longer show a repair. Only the P7
counterfactual blocks (H-36b) and no harm decide kit36. Results: `RESULTS_kit35_S43.md` (symbolic-regression).

### 5.35 Run 35 answers kollektiv's empty worlds in the other package's words (post hoc, 28.11.2026)

**How it was found.** A post hoc literalness check (`POSTHOC_literalness_Z4.md`, symbolic-regression 6268fae → 50c4182) checked
per item the run-35 errors of its least literal third. Two of the three are not the "Speaking for" error of §5.34.

**The error.**
- Both items are worlds with no evidence at all: only `author` and `closed`.
- The fact lines are exact, but the verdict is the "unknown" sentence of the *other* stage-B package, `messung`: "s1 is not
  measured. Reason: the closed view has no deciding measurement."
- kollektiv's sentence would be "s1 stays unresolved. Reason: the closed view shows no evidence."
- With it, the `confirm` duty is lost. In one item (`judge_more:137`) a second statement is dropped too.

**Where the sentence comes from.**
- In kit34's logic stage (`kit34_logic.jsonl`, sha256 863f6970…), 182 rows contain "is not measured", all of them `messung` rows
  (judge 139, pressure 43). The full sentence quoted above occurs 119 times. **Correction (29.11.2026, examiner round 3):** this
  line said the full sentence "occurs 182 times"; 182 is the row count of the shorter phrase.
- It occurs 0 times in stage A.
- Both runs trained on the same stage B.

**How often (all 9 untagged eval worlds without `line` or `source` facts):**

| Run | Worlds answered with the `messung` sentence |
|---|---|
| run 34 | 1 of 9 |
| run 35 | 7 of 9 |
| run 35, seed 43 (step 0; it answered only 3 of the 9) | 0 of 3 |

Two of those three are items that run 35 answers with the `messung` sentence (`judge_paraphrase:21`, `:37`). Seed 43 answers both in
kollektiv's words, correctly.

**Reading (post hoc, hypothesis).**
- This is interference between the two packages of stage B on the one case where `messung` and kollektiv share a shape: a closed
  view with nothing in it.
- The paired seed-43 items point to the same seed or GPU variation as §5.34, not to kit35. With n = 2 that is not shown.
- It does not depend on how literal the prompt is.
- A test would be a second seed on all 9 empty worlds, or a package tag on the judge prompt. Neither is planned yet.

**Reporting rule.** The kit-37 measurement reports empty worlds apart, so that this effect is not mixed into the structure effects.

### 5.36 The seed model maps sentences to fact templates: six structure breakers (kit 37, pre-registered, 28.11.2026)

**Question.** The literalness check (§5.35) showed that kit 34/35's eval situations are literal: one sentence per fact, and every
name is taken verbatim. Does the 0.6B model *read* a situation, or does it map each sentence onto a trained fact template? A model
that reads should not care how the same facts are spread over sentences.

**Design.** Pre-registered before any answer existed: `PREREG_kit37.md`, frozen at symbolic-regression 3a7095c.
- 40 fresh kollektiv 1.2.0 worlds with 2–3 statements each; none of them occurs among the 4,264 training worlds.
- Each world is rendered in 8 ways, all from the training render table:
  - **C:** the control, 1 sentence per fact.
  - **B1:** two facts merged into one sentence.
  - **B2:** a statement or instance is referred to by "that statement" / "the same instance".
  - **B3:** facts of one predicate aggregated ("s1 and s2 …").
  - **B4:** C plus 2 near-miss sentences that state no fact.
  - **B5:** one fact split over two sentences.
  - **B6:** a cross-sentence chain ("the same instance that made …").
  - **R:** C with one verdict-relevant sentence removed.
- That gives 320 items.
- Every rendering is unit-tested to state exactly the gold facts. Two blind checks were done: 18/20, the two B6 forward
  references were fixed, then 20/20.
- Three stage-B adapters answered, with no training: run 34 and run 35 decide, and run 35 with seed 43 is reported as seed variation.
- Primary measure: world_exact (§4a). Exact McNemar of each B against C on the same worlds, Holm over the 6 subsets.
- "Structure effect" requires C > B with Holm p < 0.05 in both deciding runs.
- Answers, the scorer and the decision rule are recorded in `RESULTS_kit37.md` (symbolic-regression 00ebbd9b … 1d0b3d7e). The
  coordinator's recount of `scores_kit37.json` is byte-identical.

**Result.** The control holds: 40/40 world_exact in run 34, 40/40 in run 35 and 39/40 for seed 43.

| world_exact | run 34 | run 35 | seed 43 | McNemar, C only : B only (run 34; run 35) |
|---|---|---|---|---|
| C | 40/40 | 40/40 | 39/40 | |
| B1 merge | 25/40 | 23/40 | 34/40 | 15:0; 17:0 |
| B2 reference | 0/40 | 1/40 | 0/40 | 40:0; 39:0 |
| B3 aggregate | 7/40 | 6/40 | 7/40 | 33:0; 34:0 |
| B4 near-miss sentences | 24/40 | 20/40 | 25/40 | 16:0; 20:0 |
| B5 split | 27/40 | 28/40 | 29/40 | 13:0; 12:0 |
| B6 chain | 23/40 | 28/40 | 29/40 | 17:0; 12:0 |

- All six subsets show a **structure effect**: Holm p ≤ 0.001 in both runs.
- In runs 34 and 35, no B item is right where its C item is wrong.
- Seed 43 points the same way everywhere, but its B1 loss is smaller (6:1, Holm p 0.125).
- Items with at least one invented fact: C 0, B4 22 and 25.
- Removal R: the verdict differs from the same model's C verdict in 85 % and 87.5 % of worlds. That is "sentence-sensitive" by the
  descriptive threshold taken from RuleTaker [17], where 81 % flip (16,654 of 20,549, Table 3). RuleTaker flips one binary label,
  while here a structured verdict with several fields changes. So the comparison is a description, not a validation threshold. Yet R
  is right against the reduced gold in only 25/40 and 26/40.
- The `messung` sentence of §5.35 occurs in 0 of 960 answers. Only 1 world has an empty statement, so this does not refute §5.35.

**Reading.** The pre-registered hypothesis H1 (sentence → fact template mapping) holds in every part it predicted. H2 (a
semantic reading, no effect in B1–B5) is rejected.
- This fits the "statistical features" account of learning to reason from data [84]: near-perfect accuracy in distribution, and
  failure on another sampling of the same problem space.
- It holds for these adapters, this package and 40 worlds per subset. The smallest discordance that would have been significant at
  the most stringent Holm rank is 8:0 (6 × 2/2⁸ = 0.047). This is a rejection boundary, not a power calculation; the prereg called it
  "minimum detectable effect".
- The new words in B3–B6 cannot be fully separated from the structure.

**Post hoc, data-informed hypotheses** (`RESULTS_kit37.md` Part B, `DIARY_Z4.md`). Each was found after the scores existed. None is
a result until a pre-registered test.
1. **B2: non-existing statement names.**
   - Under B2 the Facts block often names statements that are not in the world (s4, s7, sB, s). Where it uses an existing
     statement, the first-mentioned one is most frequent in run 35 (140 of 316 swapped atoms), but not in run 34 (60 of 353).
   - The size depends on the counting definition. Lines with a non-world statement name (run 34 / run 35 / seed 43):

     | Definition | run 34 | run 35 | seed 43 |
     |---|---|---|---|
     | **D1**: lines whose first argument matches `s\w*` | 225/588 | 108/589 | 295/538 |
     | **D2**: all lines, any argument matching `s[0-9A-Za-z]+` | 124/627 | 45/628 | 31/575 |
     | **D2s**: D2 plus the bare `s` | 206/627 | 114/628 | 302/575 |

   - C and R are 0 under every definition. Seed 43 also has B1 62/1347 (D2), of which 1,035 lines come from three budget-hit
     loops.
   - Script: `count_nonworld_names.py`, sha256 7d90be90….
   - Measured: in the user texts of stages A and B, "that statement" occurs 93 and 62 times, always as a complementiser ("certifies
     that statement sX …") and never as an anaphor. B2 is therefore an untrained construction. This is closer to a learned
     positional prior [91] than to the human first-mention bias, which LLMs reproduce only in part [92].
2. **The verdict and the Facts block come apart.**
   - B5 has the right verdict with wrong facts in 27–28 worlds.
   - R has exactly the reduced facts but the wrong verdict in 14–15 worlds.
   - The trace may read parts of the prompt again instead of its own block. This matches "intermediate structures … function as
     influential context rather than stable causal mediators" [88], and unfaithful explanations [86, 87].
3. **Author prior.**
   - When `author(s, i)` is removed, the Facts block omits it, but the trace still writes "i must not confirm s". Removed authors
     get a wrong verdict in 11 of 11 in runs 34 and 35. Other removals are almost always right (25 of 26 in run 34).
   - Measured: in training, statements with `line` or `source` facts but no `author` are 0 of 1,813 (stage A) and 0 of 15,171
     (stage B).
   - "Every statement has an author" is a shortcut opportunity in the sense of [89] and a statistical feature in the sense of [84].

**Post hoc, data-informed: the model reads, the solver derives (29.11.2026).** This was not pre-registered, and the comparison was
chosen after all kit 37 scores existed. The fact atoms of each answer's own Facts block are solved by the seed
(`philosophy_train.verdict`). The derived verdict is scored with the same world_exact rule and compared, world by world, with the
model's own verdict. Script: `reader_solver_k37.py`, step [09] of the P2 examiner artifact.

| world_exact of 40: model → reader + solver (solver only : model only) | run 34 | run 35 | seed 43 |
|---|---|---|---|
| C | 40 → 40 (0:0) | 40 → 40 (0:0) | 39 → 39 (0:0) |
| B1 merge | 25 → 31 (6:0) | 23 → 37 (15:1) | 34 → 36 (2:0) |
| B2 reference | 0 → 0 (0:0) | 1 → 0 (0:1) | 0 → 0 (0:0) |
| B3 aggregate | 7 → 7 (0:0) | 6 → 5 (0:1) | 7 → 5 (0:2) |
| B4 near-miss | 24 → 29 (9:4) | 20 → 28 (11:3) | 25 → 25 (5:5) |
| B5 split | 27 → 22 (0:5) | 28 → 26 (1:3) | 29 → 27 (1:3) |
| B6 chain | 23 → 21 (0:2) | 28 → 29 (3:2) | 29 → 28 (0:1) |
| R removal | 25 → 40 (15:0) | 26 → 40 (14:0) | 25 → 39 (14:0) |

- **Under R** the model reads the reduced facts and derives the wrong verdict. The solver repairs every such world. This fits
  hypothesis 3 (author prior): the failure is in the derivation the model does in its weights.
- **Under B1 and B4** the solver gains, so part of those losses is derivation too.
- **Under B2** nothing changes: the Facts blocks themselves are wrong, so this is a reading failure.
- **Under B5** the model is sometimes right *despite* wrong facts, and the solver loses those worlds (hypothesis 2: the verdict does
  not always follow the block).
- The same comparison on the real-source test I3′ gave 315/321 against 245/321 (§4a). Both are post hoc. They suggest that reading
  with the model and deriving with the solver beats deriving in the weights wherever the reading holds. A pre-registered test on
  fresh items is needed before this is a result.

**Next.** These hypotheses are tested by kit 38, decided by the user on 28.11.2026. Its identity calibration passed on 29.11.2026
(10/10 per adapter, RTX 3060, PREREG_kit38 frozen at symbolic-regression 744ec638).

**Kit 38 result (pre-registered; runs 34 and 35 decide, 35-S43 is seed variation; all three complete on 29.11.2026, symbolic-regression
RESULTS_kit38.md).** Every answer stopped by itself, 220/220 per run, on the RTX 3060. Three-run scores sha256 01c77367…; the
run 34 and run 35 blocks are identical to the earlier two-run scoring.

| | run 34 | run 35 | 35-S43 (seed variation) | frozen rule |
|---|---|---|---|---|
| identity gate (forced own block = own verdict) | 10/10 | 10/10 | 10/10 | ≥ 9/10: valid |
| C (control, kit 37's prompt) | 40/40 | 40/40 | 39/40 | |
| E1: an atom set to unknown in the forced block; follows block / prompt / neither | 37 / 2 / 1 | 33 / 7 / 0 | 34 / 4 / 2 | **block-mediated** (≥ 30 in both; descriptive) |
| E2: the author swapped in the forced block; duty names j only / i only / both / neither | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | **block-mediated** (descriptive) |
| E3: the author sentence removed; world_exact, author named | 0/40, 39/40 | 1/40, 37/40 | 0/40, 40/40 | McNemar C vs E3 40:0 and 39:0 (35-S43 39:0): **H-A supported** |
| E4: gold block forced on the B2 prompt | 40/40 | 40/40 | 40/40 | **B2 is a reading failure** |

- **What it shows.** When the Facts block is replaced, the verdict follows the replacement. When the author is absent from both
  the prompt and the block, the model supplies one anyway. The B2 failure lies in reading the reference, not in deriving.
- **What it does not show.**
  - These are counterfactual edits of forced blocks. They do not show that the model's own unforced blocks always mediate: kit 37's
    B5 and R cases above go against that.
  - There is no correction arm. Somov et al. [88] find corrections followed less than counterfactual edits (§5 there).
  - Following a forced prefix is not separated from faithful use.
- **Post hoc, not registered** (symbolic-regression `research/philosophy/kit38/posthoc_e3_author.py`, RESULTS_kit38 Part B1). In
  E3 the Facts block never contains an author for the statement (0/40 in all three runs). The verdict names one in 39, 37 and 40
  worlds. Classified against the world's prompt facts (run 34 / run 35 / 35-S43): another statement's author only 25 / 24 / 32;
  both the removed author and another statement's author 7 / 6 / 7; the removed author only 0 / 1 / 0; neither 7 / 6 / 1, mostly
  an instance that gives a line on the statement. The missing author is supplied in the derivation, mostly from a neighbouring
  statement's author line. A copy from context of the induction-head shape [A][B] … [A] → [B] [101] or a
  shallow binding heuristic [62] are candidate explanations; both are **hypotheses**, no mechanism was measured.
  - *Correction (29.11.2026).* An earlier version of this paragraph gave "the removed author 7 times … another statement's author
    32 and 30 times". The numbers were right, but the groups overlap (7 and 6 worlds name both) and the "neither" worlds were not
    mentioned.
- It uses intervention on a forced Facts block with the prompt fixed, following the COR/CNF protocol of [88]. The solver gives
  the exact target for every edit. That reduces the accuracy confound named in [90] but does not remove it: following a forced
  prefix is not yet separated from faithful mediation.
- Its arms:
  - E1: drop a non-author atom;
  - E2: swap the author;
  - E3: no author, n = 40;
  - E4: the gold block forced on B2.
- An identity calibration on 10 fresh worlds comes first: it must reach ≥ 9/10 per adapter, otherwise the run is invalid.

### 5.37 Kit 39 — is the missing author copied from a neighbour, or supplied by a prior? (pre-registered, 30.11.2026)

**Question.** Kit 38's post hoc E3 reading (§5.36) left two explanations for the author the model names when a statement has none:
a copy from a neighbouring statement's author sentence, or a prior that every statement has an author. Kit 39 separates them
directly.
- 40 worlds, each in two variants: A has no author sentence for statement s; B adds one sentence `author(t, k)` for another
  statement t ≠ s.
- Runs 34 and 35 decide. 35-S43 is seed variation. No training was done.
- PREREG_kit39 was frozen at symbolic-regression fc5b45aa (29.11.2026 20:47:36 UTC), before any answer existed. The results are in
  RESULTS_kit39.md (8927a8b4).
- The scores were made by the frozen scorer; `scores_kit39.json` has sha256 5fb1f6f8…. The coordinating session recounted them
  and got the same bytes.
- On the RTX 3060, every answer of runs 34 and 35 stopped by itself. 35-S43 had 2 answers that reached the budget, both in
  variant A.

| | run 34 | run 35 | 35-S43 (seed variation) |
|---|---|---|---|
| an author named for s, A / B | 40/40, 40/40 | 26/40, 37/40 | 19/40, 39/40 |
| McNemar on "named", B-only : A-only | 0 : 0 (p 1.0) | 13 : 2 (p 0.0074) | 21 : 1 (p 1.1·10⁻⁵) |
| the neighbour k named, A / B (descriptive) | 7/40, 30/40 | 3/40, 31/40 | 1/40, 32/40 |
| world_exact, A and B (descriptive) | 0/40 | 0/40 | 0/40 |

- **Frozen verdict: "runs disagree".** Run 35 meets the copy criterion. Run 34 cannot: it names an author for s in all 40 worlds
  of both variants. Its primary measure is at the ceiling, a case the pre-registration did not foresee.
- **Descriptive, decides nothing.** In all three runs the name changes to k when k's author sentence is present. Without it, the
  names are mostly instances that give a line on s, or other instances.
- **What it does not show.**
  - Why k is taken. k also gives a line on its own statement in 35 of 40 worlds. So the copy may come from the author sentence
    or from k's nearness to an author slot.
  - Whether run 34's 40/40 in A comes from the training statistic or from the seed's counting rule. Both are **hypotheses**.
  - A difference between training seeds of this size is expected (§7; [52], [36]). Two deciding runs show the spread, not its
    cause.

### 5.38 Kit 40 — the locked evaluation of the final recipe (pre-registered; scored 02.12.2026)

This is the test that §1b and §7 said was missing. The record is RESULTS_kit40 (symbolic-regression bbb28d0f). The frozen scorer's
output, run 1 (sha256 deedb728…), is the record, and the coordinator recounted it.

**Design.**
- **Pre-registration.** PREREG_kit40 was frozen at symbolic-regression 5777576a (30.11.2026 02:08:15 UTC). An item amendment followed
  at 75c758d1, and two addenda at 362fa7bc and 73629d3b. All were committed before any kit 40 answer existed.
- **Adapters.** The kit35 recipe is tested as one recipe on five training seeds: run 35, 35-S43 and three new seeds (44–46). The
  new seeds were trained on the RTX 3060 from 30.11 to 01.12.2026 with the frozen kit35 files.
- **Items.** An independent sampler wrote 160 worlds: an agent in an empty directory that saw only a written specification. Each
  world is rendered twice: literally (L), and in one of four new sentence families (H, F1–F4, 40 worlds each).
  - A blind check of 20 items found no difference between the sentences and the claimed facts.
  - No world occurs in the training data.
- **Arms.**
  - Arm 1: the model judges alone, as in kit 37.
  - Arm 2: the model only reads, writing the Facts block up to its Statements line, and the seed's solver derives the verdict. A
    budget answer or a rejected atom list counts as wrong; there is no fallback.
  - Cost is logged per item: tokens, latency and peak memory.
- **Deviations.**
  - The sampler wrote, read and deleted its own hash file outside its directory: "deviation, no information inflow, items kept".
  - The training kit's `run.json` was restored between seeds: "deviation, restores identical start state, no information inflow".
  - Neither changes an item, a rule or a script.

**Frozen decisions** (all five adapters decide together):

| Rule | Decision |
|---|---|
| A1: literal arm 1 ≥ 136/160 per adapter | **seed-dependent**: 4 of 5 (139, 158, 159, **119**, 159) |
| A2: sentence family worse than L (Holm over 4 families) | F2 (the "On statement sN:" ledger) **seed-dependent** (3 of 5); F1, F3, F4 no structure effect detected (0, 1, 0 of 5) |
| B1: reader+solver vs the model alone (Holm over L and H) | L **not decided** (0 better, 0 worse of 5); H **not decided** (0 better, 1 worse: 35-S43, 140 vs 128, 15:3, Holm p 0.015) |
| B2: median token ratio ≤ 0.40 and median latency ratio ≤ 0.50 | **reader+solver cheaper** in 5 of 5: tokens 0.225–0.229, latency 0.235–0.273 |

- Per adapter, arms 1 and 2 on H: run 35 128 and 135; 35-S43 140 and 128; s44 127 and 120; s45 136 and 133; s46 148 and 144 (of 160).
- Five-seed means (SD): L arm 1 146.8 (17.7), L arm 2 148.8 (16.3), H arm 1 135.8 (8.7), H arm 2 132.0 (8.9).
- Peak memory is the same in both arms (ratio 0.98). It decides nothing.
- The solver adds under 2 ms to a reader pass of about 5 s.
- Solver errors are 0 in every cell. That is the validity check of the run: the frozen scorer does not stop when the solver is
  missing. In a recount attempt without clingo it reported arm 2 at 0/160 with exit 0 (RESULTS_kit40, scoring).

**Post hoc reading (decides nothing; RESULTS_kit40 Part B).**
- **The literal reading has a seed spread.** It ranges over 119–159 of 160. s45 fails in reading: its literal facts_exact is
  87/160, against 128–160 for the others. s44 and s46 trained on the same GPU reach 159, so the GPU alone does not explain s45
  (hypothesis).
- **F6 is not replicated at the pre-registered level.**
  - Pooled discordant pairs (descriptive): L arm 1 alone 1, arm 2 alone 11; H arm 1 alone 44, arm 2 alone 25.
  - The literature's fixed-formulation ablations favour the solver by wide margins (PAL, SatLM, Faithful CoT; RESEARCH_kit40
    §3.1). Here the executor in arm 1 is trained on solver-checked verdicts, and the gap vanishes. On H it even turns, in one
    adapter significantly.
  - RESEARCH_kit40 named this as a hypothesis before any answer. kit 40 does not test why.
- **On H the verdict is not a function of the written facts.**
  - Example, 35-S43 on H: the stated facts are exact in 98 of 160, the model's verdict is exact in 140, and the solver's verdict
    on the same blocks is exact in 128. identical_block is 157–160.
  - The Facts block is therefore not a faithful trace of the model's verdict out of distribution. This is a hypothesis from
    counts; the items were not read one by one.
- **Cost.** Reader+solver is about a quarter of the tokens and of the time, as the early stop implies. It is a single greedy pass,
  so the literature's cost concern about sampling several times does not apply.

**Bounds.**
- One model family wrote the spec, the sampler, the checker and the scorer.
- The frame (system text, question line) is ours.
- The worlds stay within the training generator's bounds.
- Hardware is confounded with seed.
- Five seeds give only a rough spread.

**Post-hoc follow-up C1–C3 (02.12.2026; exploratory — it decides nothing about kit 40).**

Basis:
- Three analyses of the stored kit 40 answers, pre-registered before any of these counts was computed (PREREG_kit40_posthoc,
  symbolic-regression 885aa05f).
- Results: RESULTS_kit40_posthoc (1ad918a8). Output sha256 1a944e24…, identical in four runs and in the coordinator's recount.
- The aggregate kit 40 numbers were known when the prereg was written. Its readings only decide which follow-up candidate is
  proposed.

- **C1, agreement of the two arms as an abstain signal: not proposed.**
  - On H the agreeing items are right in 0.861–0.986 of cases (only s46 ≥ 0.95, the registered bar), at a coverage of
    0.844–0.894.
  - On L nearly every error is an *agreeing* error: run35 18 of 21 wrong items, s45 37 of 41. Both arms read the same block, so a
    misread fact sends both to the same wrong verdict.
  - Agreement can flag where the verdict leaves its own block. It cannot flag a reading error.
- **C2, the ledger family F2: the template hypothesis holds in part.**
  - Omitted facts grow with the number of facts per sentence: pooled 5/505 = 0.010, 89/670 = 0.133 and 186/585 = 0.318 for one,
    two and three facts. r1 < r3 holds in 5 of 5 seeds.
  - The registered second prediction, more omissions than inventions over the block, fails: 267 against 1,191. Beyond the prereg,
    the inventions are almost all on stray lines of runaway answers that hit the token budget: 733 of 735 in two items of 35-S43,
    394 of 410 in one item of s45. On the sentence lines themselves, omissions exceed inventions in 5 of 5 seeds.
  - F4's two-fact sentences joined by ", and" lose 0.014 of their facts, F2's two-fact sentences 0.133. **The number of facts per
    sentence alone does not explain F2; its construction (a topic header and a semicolon list) matters too.**
  - In 62 of the 70 worlds where arm 1 was right on L and wrong on H, the H block omits at least one fact.
- **C3, s45's literal gap: narrow.**
  - All 97 of s45's literal sentence errors are polarity substitutions, in 3 of the sampler's 27 sentence templates. All three
    use the bare verb "opposes": 68/68, 18/18 and 11/11.
  - Beyond the prereg: every one is read as `pos` instead of `neg`. The other negative wordings ("evidence opposing", "gives
    evidence against", "speaks against") are read right, 0 errors in 201 sentences. run35 makes the same flip on the first of the
    three templates (35/68).
  - The verb does not occur as a kollektiv fact in the kit 35 training rows. The 58 occurrences in the logic split are all another
    package's line "the measurement eN opposes it".
  - That s45 maps an unseen negation verb to the default polarity is a **hypothesis** from these counts. No intervention tested
    it. The training loss does not show it: s45's final train_loss is 0.02838 (sft) and 0.05579 (logic), against 0.02877 /
    0.05598 for s44 and 0.03031 / 0.0494 for s46 (RESEARCH_kit40_after §1).

What follows for the remaining candidates:
- The clause splitter (candidate 5) and multi-fact render rows with a held-out construction (candidate 7) are proposed with F2 as
  their target.
- A seed-selection rule (candidate 8) would need a literal validation set with *unseen* verbs of negation. A set built from the
  training render table would pass s45.

### 5.39 The follow-up candidates C4–C10 (pre-registered one by one; state on 08.12.2026)

After kit 40 the open questions of §5.38 became candidates C4–C10. The user approved each candidate and their order. Each has its own
prereg on the symbolic-regression branch, frozen before any of its answers existed. Every scorer ran twice in separate processes with
byte-identical output, and the coordinator recounted it in another environment. The answers come from the RTX 3060.

| Candidate | Question | Prereg (symbolic-regression) | State on 08.12.2026 |
|---|---|---|---|
| C4 | Does the verdict follow a forced Facts block on the new families (H) as on literal prose (L)? | PREREG_kit40_c4 d628a4ed, amendment 1 b7308dd0 | scored: H1 "not decided" in 5 of 5; a comparison arm under the 06.12 rule |
| C5 | Does a mechanical clause splitter before reading fix the ledger family F2? | PREREG_kit40_c5 f7865ef5 (exploratory, in-sample) | scored: holds in 5 of 5, no harm |
| C8 | Does a seed-selection rule on a blind literal validation set (V) carry over to a blind test set (T)? | PREREG_kit41_c8 2de141ce | scored: all five seeds rejected |
| C6 | Do training rows with a counterfactual Facts block make the verdict follow the block? | PREREG_kit41_c6 c7a5d9c6, amendment 1 93668215, KIT note 285c748c | scored 05.12: H1 "seed-dependent", harm on rendering H, "no pre-stated reading"; a comparison arm under the 06.12 rule |
| C6R | How far does one retrain of the unchanged kit 40 recipe move C6's measures (seed 44)? | PREREG_kit41_c6r 39f7a63c, amendment 1 2e28525e | scored 05.12: H1 "reverse" 1:11, no harm |
| C7 | Do multi-fact render rows carry over to a blind multi-fact family M? | PREREG_kit41_c7 cf1db8f8, KIT note 21ddf6f9 | scored 07.12: H1 holds (2 of 3 seeds, one not decided), H2 holds in 3 of 3, no measured harm; very low level |
| C9 | Is a removed author followed less than a removed `closed`? | PREREG_kit41_c9 3e02db59, items d2099195 | **dropped 06.12 (user)**: it measures the model's own derivation; the frozen plan is kept as the archive record (PREREG_kit41_c9_DROPPED d98c8545) |
| C10 | Does the reader take polarity from the word "against"? | PREREG_kit41_c10 e2861d49, items 2540c0c2 | scored 07.12: holds in 5 of 5 |

Every candidate is scored or dropped. C11, a kit that would break the link between "against" and polarity in the training rows, is **a
draft and was not run**. On 08.12.2026 the user chose to test a larger reader first, and that reader succeeds (§5.44). C11 is therefore not needed to
get a reader.

**Reading under the user's project rule of 06.12.2026.** The rule: everything that can be written as a program in Python or clingo
exists as code, and the AI only evaluates (vi-mcp-sr GOALS.md a4d7e6ad). For this paper's question, that means:
- the model reads the situation into facts;
- clingo's `evaluate` derives the verdict;
- the model's own derivation is no longer the path.

The candidates fall on two sides:
- **On the path:** C5, C7, C8 and C10 decide on reading. C5 and C7 use reader + solver (arm 2), C8 uses facts_exact, and C10
  uses the reading class of each sentence.
- **Comparison arms:** C4 and C6 (and the dropped C9) decide on whether the model's own trace follows a forced block (C4's
  `follow`, C6's H1 and its arm-1 no-harm test).

This is a reading label added afterwards. No frozen verdict changes.

**C4 — forced block on H and L (RESULTS_kit40_c4, scorer output 7f5742d5…, recount PASS).**
- Design: 40 of kit 40's worlds, 10 per H family, four items each (L and H, gold block and changed block). The kit38
  forced-prefix script writes the rest of the answer after the forced block. The adapters are the five kit 40 seeds.
- **H1, the verdict follows a changed block less on H than on L: "not decided" in 5 of 5.** The renderings disagree in 1–5 of 40
  worlds per seed, and the rule needs 10. This is not evidence that L and H are equal.
- Descriptive (H2, registered as such): with the gold block forced, H verdicts are right in 39–40 of 40 worlds, against 30–35 with the
  model's own block. No world was right only with the model's own block.
- **Post hoc: the kind of change matters.** Pooled over five seeds and both renderings:
  - a flipped polarity or a swapped author is followed in 305 of 320 answers;
  - a removed author atom is followed in 6 of 80. The world's own verdict is kept in 47, and a third verdict is given in 27.
- **Post hoc: why** (RESEARCH_kit40_c4, 4c72e135; the scripts ran twice with byte-identical output):
  - No subject of the kit35 stage-B judge rows lacks an author (0 of 9,858). 1,512 lack `closed`, which the value check covers
    with a trained line "closed no".
  - In all 80 removed-author answers the duty step still names an author: the removed one in 47 (exactly the 47 answers that keep
    the verdict), another name in 18, a block instance in 12, the statement itself in 3.
  - In the 6 removed-author worlds where the statement still has evidence lines, 58 of 60 answers write those lines as
    "counted". That is the trained count step. The seed counts none of them, because it counts a line only for a statement that
    has an author.
  - **Hypothesis, not tested:** the trace has no trained form for a statement without an author, and the model fills the slot
    from the prompt. C9 was built to test this on worlds C4 did not use, and was dropped on 06.12.2026 (below).
- Literature. Lanham et al. [87] intervene on a chain of thought by adding mistakes or cutting it. Their interventions do not
  separate a changed step from a missing one. AbsenceBench [102] finds omissions hard to detect even for large models: in its
  abstract, Claude-3.7-Sonnet reaches 69.6 % F1 at an average context of 5K tokens.
- The gold-block misses (four seeds, both renderings) are all one world: a counting error ("support 1" for two verified sources)
  that is already in the same seeds' kit 40 answers.

**C5 — clause splitter (RESULTS_kit40_c5, output 55496ddd…, recount PASS; exploratory and in-sample).**
- The splitter was designed after F2 was seen, so this shows only that it works where it was aimed.
- Reader+solver on F2, unsplit → split: run 35 21 → 40, 35-S43 21 → 40, s44 12 → 40, s45 17 → 40, s46 28 → 40 of 40 (exact
  McNemar p from 4.9e-4 to 7.5e-9). Omissions go to 0 in every seed.
- No-harm on F1, F3, F4 (Holm over three families) holds. No family is significantly worse in any seed.
- The cost, post hoc:
  - On sentences that state one fact but contain ", and", the model writes the same atom twice. Exact fact lists drop on F1 and
    F3, and the verdict does not, because the solver reads a set.
  - One of the 155 changed F1/F3 answers has a real reading error caused by the split.
- Not shown: multi-fact constructions the splitter was not designed for (C7's family M was answered unsplit), and the full answer (arm 1) on
  split prompts.
- Correction in the record: a first count sent to the coordinator said "F1 26/40 in all five seeds"; run 35-S43 has 25. The
  coordinator found it.

**C8 — a seed-selection rule on blind literal sets (RESULTS_kit41_c8, output 73acfc9e…, recount PASS).**
- An independent sampler wrote 320 literal worlds from a written specification. Its spec asked for at least six wordings per
  predicate, and for at least five supporting and five opposing wordings for `line` and `source`, including rare verbs. V and T have
  160 items each.
- **The rule rejected all five seeds.** facts_exact on V is 22–30 of 160, against a bar of 136. On T it is 27–32.
  - The registered verdict field reads "confirmed", because no seed is off the diagonal. That is trivial: a rule that rejects
    everything cannot be wrong on the diagonal.
  - The prereg had not stated this case. Its reading, "no seed separated on V (all rejected)", was added after the result.
  - So C8 does not test the selection rule. Whether such a rule catches a seed like s45 stays open.
- **Post hoc: the errors sit in negative polarity** (`diag_c8_wordings.py`, output 24c95e66…, run twice):
  - ten negative verbs whose rarest word never occurs in the training text ("disputes", "gainsays", "rebuts", …) are wrong in
    3,069 of 3,220 pooled sentences;
  - the two negative wordings with "against" ("tells against", "speaks against") are wrong in 1 of 725;
  - untrained positive verbs are mostly right: 324 errors in 3,850 positive sentences;
  - "denies" does occur in training, 325 times, but only for an author or for a peer's lack of knowledge, never as evidence.
    (Correction in the record: the first version said "only for the author". It rested on a truncated frequency list, and the
    coordinator found it.)
- **A count in the training data** (RESEARCH_kit41_c8, ecf73a7f, 4c8f2fa3): in the kit35 reader rows, every negative fact sentence
  contains "against" (9,385 sentences, 585 templates), and no positive one does (27,711 sentences, 705 templates).
- **Two explanations fit C8, and C8 cannot separate them:**
  - A, a cue word: the reader reads polarity from "against" and defaults to support without it. This would be a shortcut in
    Geirhos' sense [89]. In NLI, a hypothesis-only classifier labels about 67 % of SNLI correctly from such surface features [103].
  - B, vocabulary: the reader reads the verb and has met too few negative verbs.
  - C10 separates them with minimal pairs in McCoy's sense [104]: a test where the heuristic and the right answer disagree (result below).
- kit 40 found the same direction for one verb ("opposes", §5.38 C3). C8 supplies ten such verbs, and no seed reads them.

**C6 — counterfactual-block training rows (scored 05.12.2026).**
- **The gap.** Every kit35 judge row pairs the world's own Facts block with the verdict on it. Training never rewards following the
  block when the block and the prompt disagree.
- **The change.** 750 rows are added to stage B. Each is a copy of a kit35 judge row whose prompt still states the original facts,
  while its Facts block carries one changed atom. That block is a masked assistant prefix; the rest of the answer, the trace from
  the count step to the verdict for the changed block, is trained. This follows FRODO's counterfactual loss
  −log P(y_l | x, r_l) (Paul et al. [105], §3.2): the changed reasoning r_l is conditioned on, not trained.
  - The changed atom is chosen by C4's rule: it must change the solver's verdict and keep the subject set (line or source flip,
    removed `closed`, `verified` or author, author swap).
  - The rows teach, on purpose, that the verdict follows the block over the situation text. Its named risk is that the model
    learns to discount the situation; the no-harm test is where that would show.
  - Six drop:author rows that the trace builder refuses were skipped and named before any build (amendment 1).
- **The test, frozen.** C4's items, answered by C6's three seeds (44–46) against the kit 40 adapters of the same seeds on the same
  GPU, plus kit 40's full items as a no-harm check.
  - Over three seeds the reading is "holds" if at least two hold and none reverses.
  - "Seed-dependent" and "not decided" get **no** pre-stated reading. A first version of the scorer read them as "does not hold";
    the coordinator rejected that before any answer existed, because absence of evidence is not a negative result.
- **State on 04.12.2026** (vi-ft-kits 2830bd7, 2235fde, STATUS 689e433):
  - Seeds 44 and 45 trained, exit 0.
  - The logic stage audit equals the prereg's expectation in both: 6,122 rows, 750 masked-prefix turns (323,046 tokens),
    12,244 optimizer steps, nothing rejected. The sft stage audit equals the control's: 11,264 rows, 886,949 target tokens. The
    author read these from the 3060's report files, and the coordinator recounted them.
  - Times per seed: sft 2 h 06–07 min, logic 6 h 55–57 min.
  - Seed 46 is training. No C6 answer exists and nothing is scored.
- **Observation, pre-registered as "not a decision".** The sft stage was retrained with the same data, seed, recipe and GPU as the
  control, and its adapter bytes differ from the control's in both seeds: s44 e039ba2c… against a958cf43…, s45 c88a1cb2… against
  36ae5ef2…. The prereg named GPU nondeterminism as a possible cause; that it is the cause is a hypothesis.
  - **Consequence for the reading:** a C6-versus-control difference contains the run-to-run variation of the sft stage as well as
    the 750 rows. The frozen rule is not changed; this is a named bound of its result.
- **Result, scored 05.12.2026** (RESULTS_kit41_c6, symbolic-regression 883b7119; the scorer output e0596848…, byte-identical
  twice; the coordinator recounted with their own McNemar and Holm, PASS).
  - **Timing.** C6's answers existed from 04.12, 22:33 UTC. The coordinator held the scoring until C6R's answers existed too; it
    ran 05.12 at 09:41 UTC. The three-seed decision does not use C6R.
  - **H1 per seed** (C6 only : control only, on the 80 mut items):
    - seed 44: 1:1, not decided;
    - seed 45: 2:0, not decided;
    - seed 46: 11:0, p 0.00098, holds.

    Over the seeds: **"seed-dependent"**.
  - **Dose check.** At seeds 45 and 46 the gold items do not rise (0:2, 0:1), so the seed-46 effect is "specific" to changed blocks.
  - **No-harm (kit 40 arm 1, Holm over 6 tests):** harm on **rendering H at seed 46**, 4:25 with Holm p 0.00052. There is no
    harm on L. At seed 45, C6 is 39:0 better on L, against a control at 119 of 160, the low end of kit 40's literal range.
  - **Reading, the prereg's table:** "no pre-stated reading", because H1 is seed-dependent. Absence of evidence is not read as
    a negative result.
- **C6R, the run-to-run yardstick at seed 44** (PREREG_kit41_c6r; the user chose one seed). The unchanged kit 40 recipe was
  retrained with seed 44 (r2s44) and scored against the kit 40 control with the same frozen scorer (output 30b27043…):
  - H1 is **"reverse", 1:11** (p 0.0063), and the gold items move 0:11 as well;
  - there is no harm (L 0:5, Holm 0.125; H 17:23, Holm 0.43);
  - neither the sft adapter nor the logic adapter equals the control's.

  The pre-stated sentence for C6's seed-44 result therefore applies: *"At seed 44 a retrain alone crosses the per-seed H1
  threshold; C6's seed-44 H1 label is not separable from retraining."* No harm sentence applies.
  - **Named observation, with no rule change.** One retrain's swing at seed 44 (1:11) is as large as C6's only "holds" (seed 46,
    11:0). By the prereg this is not transferred to seed 46. Seed 46's label and its harm on H stand as scored.
  - One retrain is one draw. It gives no variance and no interval.
- **Under the 06.12 rule, C6 is a comparison arm** (above). Its result says nothing against the reader + clingo path.

**C7 — multi-fact render rows.** Frozen on 02.12.2026 (cf1db8f8). The rows render several facts per sentence in five constructions.
The primary test is reader+solver on the blind family M, which the C8 sampler wrote and which stayed sealed until C7 was scored.

**State on 06.12.2026.**
- The kit and runner are recorded in PREREG_kit41_c7_KIT (21ddf6f9). The TASK went to the RTX 3060 on 05.12 (vi-ft-kits bf8802b).
- The kit40 controls answer M first. Then the three C7 seeds train back to back, and then they answer M, T and the kit 40 F2/F4 H
  items. Nothing is scored.
- The overlap check of M against the five trained constructions was run by the coordinator, not by the author. Its class is
  "shares a connective" (PREREG_kit41_c7_OVERLAP), so H1 and H2 test a held-out construction.
- **Named gap under the 06.12 rule.** C7 decides on reading (arm 2), but its training rows are kit35's. Their targets still
  include the derivation trace and the verdict after the Facts block. C7 is frozen, so this is not changed.

**Result, scored 07.12.2026** (RESULTS_kit41_c7, symbolic-regression 876e802d; scorer output 3d2d653e…, twice byte-identical; the coordinator's
rerun of the frozen scorer gave the same bytes, and they recomputed the p-values).

| | seed 44 | seed 45 | seed 46 | over the seeds |
|---|---|---|---|---|
| H1: right on M, C7 / control, of 320 | 9 / 2 | 20 / 2 | 20 / 7 | |
| pairs, C7 only : control only | 7:0 | 18:0 (p 7.6e-6) | 16:3 (p 0.0044) | |
| label | not decided | holds | holds | **holds** |
| H2: omitted facts of 3,166, C7 / control | 1,619 / 2,225 | 1,536 / 2,294 | 1,634 / 2,046 | **holds**, 3 of 3 |
| no-harm: right on T, C7 / control, of 160 | 80 / 62 | 56 / 61 | 71 / 65 | no measured harm |

- **Reading, as pre-stated:** the rows carry over to a multi-fact family the model never saw, at no measured cost on literal reading, and C7 keeps
  more facts.
- **The level is very low.** C7 gets 2.8–6.3 % of M right and still omits about half of its facts. It reads M less badly than kit 40; it does
  not read M.
- **Held out** means "shares a connective" with a trained construction (PREREG_kit41_c7_OVERLAP, recorded before any score).
- **Seed 46 degenerates on M:** 573 duplicated atoms in 12 items, 24 budget finishes. Without the looping items H2's direction stays
  (post hoc, 9a9103b5…).
- **Against the run scatter** (§5.41, post hoc): every C7 run is above every control run on M, and below it in omissions. With three runs
  against three, 1 of 20 splits does that by chance, which is the strongest result three against three can give.

**C9 — a removed author against a removed `closed`** (frozen 3e02db59, items d2099195). **Dropped on 06.12.2026 by the user**,
before any TASK, kit or answer existed.
- Reason: C9's H9 asks whether the model's own verdict follows a forced block. Under the project rule of 06.12, clingo derives the
  verdict, so C9 would only be a comparison arm.
- The frozen plan below is kept as the archive record (symbolic-regression PREREG_kit41_c9_DROPPED, d98c8545).
- **Design.** 34 kit 40 worlds that C4 did not use, four items each on the literal prompt: the gold block, a removed author, a removed
  `closed` and a swapped author.
  - The approved ten worlds per family could not be met: F1 10, F2 6, F3 8, F4 10. The 16 skipped worlds are named; each lacks a
    `closed` drop that changes the verdict.
  - With 34 worlds and ten discordant worlds needed, "not decided" is more likely. That is a named limit.
- **Checks.** The items were built twice with byte-identical output. A blind agent in an empty directory checked 12 sampled items
  and found 12 of 12 correct.
- **Confound, at title level.** A removed author touches two steps: the mis-trained count step and the untrained duty step. A
  removed `closed` touches one step that has a trained form for absence. So H9 cannot isolate absence from coverage.
- **Gate before any answer:**
  - the swap test fails → C4's split does not replicate, stop;
  - both hold → coverage; the next candidate is training rows for authorless statements;
  - the swap test holds and H9 does not → absence in general, which goes back to the user;
  - anything else → report and stop.

**C10 — "against" in a non-polar role** (frozen e2861d49, items 2540c0c2).
- **Arm P.** Each positive fact sentence is rewritten with an untrained positive verb that C8's adapters read well ("bolsters",
  "buttresses", "seconds", "affirms", "endorses").
- **Arm Q.** The same sentence, prefixed with "Against expectations, ". Nothing else differs.
- **Predictions.** If the reader takes polarity from the word, Q is read as negative or skipped. If it reads the verb, Q is read as
  positive. The prefix is the author's own manipulation, as HANS' templates were McCoy's [104].
- **Items and checks.** 40 worlds, 80 items, 119 rewritten sentences, built twice with byte-identical output. A blind agent passed
  10 of 10 sampled pairs, and its own reading of the prefix was "same fact" in all 10.
- **Named before any answer.** Three rewritten sentences have an opposite-polarity twin in kit 40's own world (worlds 21, 35, 137).
  H10 is decided on all 40 worlds, and the result without those three worlds is reported as descriptive only.
- **Result, scored 07.12.2026** (RESULTS_kit41_c10, symbolic-regression ffac5a27; scorer output 7ae6210b…, twice byte-identical; the coordinator's
  rerun gave the same bytes): **H10 holds in 5 of 5. The pre-stated gate is G1, cue word (A).**

  | Adapter | P right, of 40 worlds | Q right | P only : Q only | p |
  |---|---|---|---|---|
  | run 35 | 28 | 0 | 28:0 | 7.5e-9 |
  | 35-S43 | 38 | 1 | 37:0 | 1.5e-11 |
  | s44 | 39 | 0 | 39:0 | 3.6e-12 |
  | s45 | 39 | 0 | 39:0 | 3.6e-12 |
  | s46 | 37 | 0 | 37:0 | 1.5e-11 |

  - Four adapters flip the polarity in 111–118 of the 119 rewritten sentences. s45 flips 60 and omits 46.
  - The prefix does not spill over: the unchanged sentences are read alike in both arms, except for two sentences in run 35.
  - Without the three twin worlds it holds in 5 of 5 as well (descriptive).
  - **Bound, at title level:** one phrase in one position, written by the author. C10 shows that "against" is enough to flip a well-read
    sentence. It does not show that vocabulary (B) plays no part.

**What this section does not claim.**
- C7 does not show that the model reads several facts per sentence. Its gain is relative, at 3–6 % right.
- C10 does not show how the readers treat "against" elsewhere than at the start of the sentence.
- C6 does not show that counterfactual rows make the verdict follow the block. H1 is seed-dependent, and its one holding seed lies
  within the swing of one retrain at another seed.
- C6 does not show general harm either. The harm on H is one seed's.
- F12 and F13 are post hoc readings of C4 and C8.
  - F12's cause, the coverage hypothesis, stays untested, because C9 was dropped.
  - C10 tests one cause of F13, the cue word, and finds it at work. It does not rule out the other, vocabulary.

### 5.40 Kit 42 — training only the reading (pre-registered; scored 08.12.2026)

**Question.** Under the project rule of 06.12.2026 the model only reads and clingo's `evaluate` gives the verdict. Does it read as well if
it is trained on reading alone?

**Design** (PREREG_kit42_reader, frozen in symbolic-regression 6300afe5).
- **R** is kit35 cut back to reading. Judge and pressure targets end after the fact list; rule writing, explaining and reciting are
  removed. Stage A falls from 11,264 to 2,364 rows, stage B from 5,372 to 4,154.
- **C**, the control, is the kit 40 adapters s44–s46, the full kit35 recipe. Both arms: RTX 3060, seeds 44–46.
- **Retrains at seed 44:** R′ for R, and C′ (C6R's r2s44) for C.
- **Sets:** T and kit 40 H decide. N is new and blind: worlds drawn by code, wordings by an agent that saw only a specification. N is reported in
  counts only; its sentences stay unread, because C11 may still need it.

**Result** (RESULTS_kit42, symbolic-regression a9cca921; scorer outputs f581c94d…, 559ca0c1…, b7b5191d…, each twice identical; recounted by the
coordinator with their own program, except for the 1.3.0 side).

| Seed | R right, of 320 | C right | R only : C only | p | Label |
|---|---|---|---|---|---|
| 44 | 206 | 182 | 35:11 | 0.00054 | holds |
| 45 | 200 | 194 | 16:10 | 0.33 | no effect |
| 46 | 204 | 209 | 12:17 | 0.46 | no effect |

- **H1 is "seed-dependent". The prereg states no reading for that,** and absence of evidence is not read as a negative result.
- **The one seed that holds is not separable from retraining.** C′ against C alone gives 199 against 182 (31:14, p 0.016) and crosses the same
  threshold. R′ against R does not (197 against 206, 14:23, p 0.19).
- **No harm by the frozen rule,** which looks at exact fact lists on T: 22/31, 32/28 and 32/29 (R/C). Seed 44 is a near miss (3:12, Holm p 0.105).
- **But on kit 40 H, R has fewer exact fact lists in every seed** (descriptive): 97/106 (11:20), 97/104 (8:15) and 94/127 (1:34, uncorrected
  p 2e-9). Part of this is copies, a fact written twice, which change no verdict. With copies removed by code, R/C are 128/110, 128/122 and
  126/138.
- **The same readings under kollektiv 1.3.0** give the same counts in every cell (not recounted).

**Deviations.**
- **The reader passes started although the smoke test of R's seed 44 printed `SMOKE FAIL`.** The coordinator released them before any pass. The
  check needs a newline that the answer script strips, so an answer that ends where kit 42 trains it to end cannot pass. With the newline put back,
  both smoke items pass. No score reads that part of the answer.
- Training reports with CRLF line ends were kept as written.

**Bounds.** Three seeds and one retrain per arm; the deciding sets are known ones; R trains far less than C, so content and amount are not
separated.

### 5.41 How far apart are two trainings of one recipe? (post hoc, 08.12.2026)

**This is the most general finding of kit 42, and it limits many comparisons in this paper.**

Exact fact lists of 160 (`spread_k42.py`, symbolic-regression a9cca921, output 51f9b4d7…, twice identical):

| Recipe, trained on the RTX 3060 | Set | seed 44 | seed 44 again | seed 45 | seed 46 |
|---|---|---|---|---|---|
| kit35 | T | 31 | 30 | 28 | 29 |
| | kit 40 L | 160 | 159 | **87** | 159 |
| | N | 82 | 81 | 63 | 66 |
| R (kit 42) | T | 22 | 35 | 32 | 32 |
| | kit 40 L | 103 | 160 | 153 | 125 |
| | N | **40** | **85** | 92 | 70 |

- **Same kit, same seed, same card:** 40 and 85 on N, or 55 and 105 right verdicts. Kit files, data order and learning rates are identical. The
  first 20 steps log the same numbers; at step 30 the gradient norms differ in the last digit. That the cause is the GPU's rounding is
  an inference: nothing else was found.
- **An item test calls such differences significant.** On N, 4 of 6 pairs of kit35 runs and 5 of 6 pairs of R runs differ with p < 0.05, although
  only the training run differs. **So McNemar over items compares two adapters, not two recipes.**
- **The scatter depends on the set and the recipe.** On T, where every run fails, the kit35 runs lie within 28–31, but R's reach from 22 to 35. On the package's own sets the two pairs measured
  earlier scatter little: run 22's seeds +5/−5, run 30's +8/−10. Those sets are mostly near their ceiling.
- **Another strand shows it too:** three seeds of one clingo-writing recipe solve 27, 269 and 335 of 600 items (CT-S2, arm G; §5.43).
- **The literature agrees.** 100 BERT fine-tunings agree on the familiar test and range over 0–66 % on one kind of new sentence [52].
  Changing a single weight by one bit spreads results nearly as much as all other random sources together [106].

**What this means for the claims in this paper.**

| Kind of comparison | Where | Consequence |
|---|---|---|
| One adapter with itself: another sentence form, a forced block, a split, a solver | F2–F6, F12–F15; kits 37–39, C4, C5, C8, C10 | The scatter cannot produce the difference. How far it holds beyond the tested runs is open, as F4b shows |
| One adapter against a threshold | F1 (two runs), F7 and F19 (one run) | It speaks about that adapter. F7 misses by 12 of 321, which another run might not; F19 misses by 535 of 600 |
| **Two recipes, one training each** | **F8**; F9's 44 against 42; F10 and R1's steps; 1.7B against 0.6B (runs 16, 18b, 20b); GRPO (run 14); §5.6, §5.7, §5.11, §5.16–§5.19, §5.26, §5.27, §5.31 | **A difference between two adapters. That the change in the data caused it is not separated from the scatter** |
| Two recipes, several seeds, tested seed by seed | C6, C7, kit 42 | Each label compares two adapters; only the pattern over the runs speaks about the recipe. C7's pattern is complete (§5.39). C6's harm on H is one adapter's |

- **F8 is the confirmatory claim it hits hardest.** Its registered test still holds for the two adapters.
- **Some single-run steps look too large for scatter, though none was tested against it** (the author's judgement):
  - replayed language rows, 0 of 8 → 12 of 12 and, in another kit, 0 of 30 → 30 of 30 (§5.3, §5.31);
  - long worlds, 0 of 40 → 35, 39 and 36 of 40 in three runs (§5.18, §5.20);
  - exact fact lists with numbered sentences, 11 → 40 of 40 (§5.11).
- **The smaller ones should not be cited as effects of a change** without a second training per arm. Examples are facts first (18 → 29 of 40,
  §5.6) and the value line (+18/−5 worlds, §5.17).

**Are N's errors run noise, then? Largely not (pre-registered).** Eight readers, four per recipe, vote on each sentence line, and a fact counts
if at least 5 wrote it (PREREG_kit42_vote, frozen in symbolic-regression fd8f8aa7; output c1350e95…, twice identical, c49f7227; RESULTS_kit42_vote,
fd7b11d5; recounted with the coordinator's own parser).
- **69 of 160 fact lists are exact** (95 % interval 56.5–81.9). Below 110 the registered reading is: most readers make the remaining errors
  together.
- The single readers average 72, so voting does not help. The author had expected about 95.
- 52 items are wrong in all eight readers; on 80 the readers disagree.
- **This does not show that training on new wordings would repair the errors.** A kit for that, C11, is a draft and was not run (§5.44).

**Bounds.** Four runs per recipe, chosen by what existed; the table was made after the scores were known; facts_exact on three sets.

### 5.42 I5 — reading provenance in free prose (pre-registered, 26.11.2026; added here 08.12.2026)

This test failed, and the paper had left it out. It decided whether "the model reads, the solver derives" may read free text in the product.
Record: PREREG_I5 (frozen 20f05f4) and RESULTS_I5 (z11-integration d36d3aa0), recounted by the coordinator. The adapter is run 35.

| Stratum | n | Reading plus solver | Model alone | Template parser plus solver |
|---|---|---|---|---|
| **P, free prose by 8 writer agents, back-checked blind (decides)** | 600 | **45** (7.5 %) | 48 | 0 |
| H, the package's held-out templates | 300 | 293 | 201 | 0 |
| T, the package's training templates | 300 | 292 | 201 | 300 |

- **The gate fails.** The one-sided 95 % lower bound is 0.058; it had to reach 0.95, that is 580 of 600. Always giving the most frequent verdict
  would get 67. The free-text path stays off.
- **Where it fails (post hoc).** Author, closed, verified and title sentences are read right in 91–99 % of cases, source sentences in 4 of 1,895. The
  templates carry the kind of source as a literal word, and the model copies that word. Free prose says it differently.
- **H and T decide nothing.** They show reading plus solver far ahead of the model alone on template wording (92:0 and 93:2), which kit 40 did not
  find on its worlds (§5.38).
- **Deviation.** The scorer was fixed after the freeze: a fact line that clingo could not ground had stopped it, and now counts as a miss, as the prereg
  says.
- **Bounds.** One adapter; pooled agent prose, not one-off sentences.

### 5.43 Fine-tuning in the project's other strands (pointers)

Short entries, so that this paper is complete as an overview. Each strand's own record is the source; the author of this paper has not recounted
these numbers. `DoL` is DIVISION_OF_LABOUR_PAPER.md (symbolic-regression 6f381390; for the rows added on 09.12.2026, 00636e4a).

| Strand | Fine-tuned | Result | Record |
|---|---|---|---|
| Z1, facts from 2Wiki passages | Qwen3-0.6B readers (LoRA); the deployed one, R3r, is merged with the untrained reader | Pre-registered on a fresh set: 75.5 % of questions answered, against 70.0 % for the plain union (27:5, Holm p 1.1e-4) and 73.5 % for R3r alone (12:4, Holm p 0.038) | DoL §2.2 |
| Z1, code levers and an 8B teacher (no training) | – | **Failed** on a later fresh set: 72.5 %, gate 80 %. The 0.6B readers alone: 70.75 %, with the levers 72.25 %. The teacher route ended on 08.12.2026; no student was trained | DoL §2.12 |
| Z12, English rules into clingo programs (CT-S2) | Qwen3-0.6B, LoRA, seeds 0–2 | Program better than derivation: **not held** (seed 0, 22:106). In trained wordings depth 7 costs nothing: held | DoL §2.11.3 |
| Z12, lever 1 (GR-P): many solver-checked wordings | the same, with the wording pool | **Goal met:** 1,132, 1,127 and 1,135 of 1,200 on an unseen wording family. With against without the pool, on the family CT-S2 held out: 598/358, 589/354, 582/318 of 600. The derivation is the solver's, and repair is not shown to help | DoL §2.11.4; RESULT_Z12_L1 (clingo-think 7073af86) |
| Z12, GR-P on independently written wordings | no new training | **Rule not met in any seed:** 428, 433 and 464 of 600, against 566, 566 and 564 on the unseen family | DoL §2.11.4; RESULT_Z12_L1_A2 (clingo-think 32267ce9) |
| Z12, lever 1b: more varied wordings | the same, one seed of two arms | **Rule passed, guard broken.** First-try failures on another author's 100 wordings: 4 of 1,000, against 114 for the control. But the family held out until then falls to 397 of 600 (control 584): the new rows use "wherever" only for joins, and the model now reads a union sentence that way | DoL §2.11.4; RESULT_Z12_L1B_STAGE1 (clingo-think bd8769d3) |
| Z1, a second reader, asked where the derivation stops | deberta-v3-base-squad2 (184 M), one run | **Goal missed:** 604 of 800, goal 640; better than the pipeline without it (589, 15:0, p 3.1e-5). The training did not help: 607 untrained | DoL §2.12; RESULT_Z1_fresh7 (z1-levers 6514746e) |
| Z1, a reader that knows the question (Qwen arm): it writes both facts of a chain question, code answers from them, S1 where they give none | Qwen3-0.6B, new LoRA adapter (rank 64, two epochs), one seed; for comparison, a span arm T: deberta-v3-base-squad2 on the same rows | **"PASS, reading not shown"**: 660 of 1,000 spent chain questions, bar 660, **zero margin**; S1 alone 571; 140 gained, 51 lost; without S1 631. **Control (a) failed:** with the bridge person renamed in paragraph 1, 21 of 32 still give the old answer (bar 10). Controls (b) 0 of 100 (bar 20) and (c) 22 of 47 (bar 23.5) held. **T (comparison only, cannot change the outcome):** 730 of 1,000 with S1 as fallback (+197/−38 against S1); both right 613, only T 117, only N 47, neither 223. T's controls, without a bar: (a) 23 of 36 and (c) 48 of 59 still the old answer, (b) 0 of 66. Recounted by the coordinator. **Follow-ups (10.12.2026):** a code check of the bridge, stage 1, **FALSIFIED**: next to a rival paragraph 43 of 65 = 66.2 % stay right, below the falsifier of 75 %. Training the reader with a rival paragraph: **INCONCLUSIVE**: D1 64.8 → 97.0 % held, D2 631 → 638 held, D3 61.8 → 69.2 % between the bars, D4 39.2 → 16.4 % held | RESULT_Z1_qread (z1-levers 9b6f3696, superseding 92e7ca73 and 2311397b); prereg d572d48f; follow-ups DoL §2.12 (vi-mcp-sr c910d6c2; recount 8c1942ff…) |

- **Both strands that train on many wordings show the same pattern:** good on wordings held out from the project's own lists, clearly worse on
  wordings by an independent writer (here §5.11 against C8; in Z12, 94 % against 71–77 %).
- **Z1's question-aware reader passes its gate with no margin, and the one control built to catch a non-reading model caught it.** One question
  fewer would have been a stop. In control (a), 24 of the 32 wrote the new name as their first fact, but 13 of them then linked paragraph 2's fact to
  it anyway (11 stopped, rightly); the other 8 wrote the old name (post hoc, recounted by the coordinator). The model reads the first fact and
  carries the name into the second without checking that paragraph 2 is about the same person. The gate number alone does not show reading. **On 09.12.2026
  the user decided against the fresh test of 800 questions**; that set stays reserved and unread, and the question-blind twin is not run. So this
  reader has no measurement on unseen questions.
- **The span arm T answers more chain questions than N (730 against 660) without writing any facts, and it shows reading even less:** on control (c), without
  the first paragraph, 48 of 59 still give the old answer (N: 22 of 47). **On 09.12.2026 the user decided
  that a span reader without facts does not count for Z1.** The coordinator had advised no: such a reader bypasses the project's aim that every
  answer can be checked by clingo. T stays a comparison.
- Unlike the other rows, Z1's question-aware row was recounted by the coordinator (qread_score.py at the frozen d572d48f; output sha256 77824272…).
- Z1, 11.12.2026: PDR FALSIFIED (fa175c9f); span chooser FALSIFIED (f81ecdb5, 283fd59f); **Z1-F PASS: clingo + span fallback
  670 of 800 on fresh8 (S 639), Z1's goal reached** (RESULT_Z1_F.md; details in the division-of-labour paper §2.12, vi-mcp-sr b34aaeb9).
- From-scratch models and distillation have their own papers.

### 5.44 qread2 — an untrained larger model as the reader (pre-registered; scored 09.12.2026)

**Question.** The 0.6B readers read 22–32 of 160 items exactly on V and on T (C8, §5.39). Is the small model the limit, or are the sentences? On 08.12.2026
the user decided to test Qwen4 as the reader before any further training kit.

**Design** (PREREG_qread2, frozen in symbolic-regression c7132ae1).
- **Reader:** Qwen4-35B-A3B (Q8_0, llama.cpp), untrained, temperature 0, thinking off. It writes the facts, and the solver gives the verdict.
- **Prompt:** five solved training examples, chosen by code, none with a wording or world of V, T or N. An output grammar allows one fact or "unknown" per
  sentence.
- **Blocks:** E1 and E2 ask V and T twice. L, kit 40's literal set, is the control. P asks V and T without the examples.
- **Rule:** "readable" if V and T both reach 136 of 160 in E1 and in E2, C8's bar.

**Result** (RESULTS_qread2, symbolic-regression d905c628; scorer output 5c89966f…, twice identical; the coordinator's own parser agrees on every count the
rule uses): **"readable".**

| Reader | V: exact items / right verdicts, of 160 | T | L |
|---|---|---|---|
| **Qwen4, E1** | **160 / 160** | **159 / 159** | 158 / 158 |
| **Qwen4, E2** | **160 / 160** | **159 / 159** | – |
| Qwen4, P (no examples) | 148 / 152 | 145 / 151 | – |
| 0.6B, s44 | 26 / 67 | 31 / 62 | – |
| 0.6B, s45 | 25 / 68 | 28 / 61 | – |
| 0.6B, s46 | 30 / 73 | 29 / 65 | – |

- **Qwen4 misreads 1 of 3,166 sentences** on V and T. Without the examples it misreads 38, mostly a wrong name or a reference taken for an instance's evidence.
- **The examples' "against" cue does not explain the result** (F15 is the reason to ask): without the examples both sets still pass.
- **E2 repeats E1's facts in all 320 items.** That shows stable answers, not a second, independent reading.
- **The grammar cannot explain the gap.** It rules out copies and malformed lines, which are 18–51 of the 671–747 sentences each 0.6B reader gets wrong.

**Deviation.** The server had an intermittent fault during E2. The void attempt is kept and not counted. The runner would have retried by itself; the
author stopped it and went on after the server had recovered, before any answer was read.

**Bounds.**
- One fact per sentence and a fixed set of names. Free prose (§5.42) and several facts per sentence were not tested.
- V and T come from one writer.
- It shows that the sentences can be read. It does not show whether a 0.6B could learn to read them.

**Next, if the user agrees:** the family M, which has the worlds of V and T with two or three facts per sentence, and I5's free prose. In an earlier system
of the same kind [107], reading failed more often on whole stories (21 of 400) than sentence by sentence (1 of 1,000). Output grammars help small models most and can
hurt from 14B on when examples are given [108], so the test should also run without one. **Done** on 10.12.2026 (§5.45).

### 5.45 qread3 — the larger reader with two or three facts per sentence (pre-registered; scored 10.12.2026)

**Question.** In qread2 every sentence states one fact (§5.44). Does Qwen4 also read sentences that state two or three? And how does it read I5's 600
items in free wording (§5.42)?

**Design** (PREREG_qread3, frozen in symbolic-regression ca9e6188; amendment 1, ace6894d, moved the run to a new window after the first one was missed
without any call, and wrote out the fault-watch rule).
- **Reader:** the same untrained Qwen4-35B-A3B as in §5.44. It writes the facts, and the solver gives the verdict.
- **Prompt:** one prompt for all blocks: the items' own instruction, one added sentence ("If a sentence states several facts, write all of them on its
  line, separated by '; '"), and five new examples chosen by code from C7's training rows, with none to three facts per sentence. An output grammar
  allows "unknown" or one to six facts per sentence.
- **Blocks:** M, all 320 items with the situations of V and T but two or three facts in nearly every sentence, **decides**. C, 160 items of V and T, is
  the control for the new prompt. R asks 40 of M again. P is I5's 600 items, reported beside M. F asks M's items for C's 160 situations without the
  grammar.
- **Rule:** "reads several facts per sentence" if M has at least 272 of 320 items with every fact exact (85 %, C8's share). "Partly" at 160–271, "fails"
  below 160. C below 136 would mean a prompt fault. The grammar counts as suspect if F is right on significantly more items than M on the same 160
  (exact McNemar, p < 0.05).

**Result** (RESULTS_qread3, symbolic-regression 2fc67c32; the scorer's output is byte-identical in the author's two runs and the coordinator's own run,
sha256 2617a4e0…): **"reads several facts per sentence".**

| Block | Items | Exact items | Right verdicts | Bar / role |
|---|---|---|---|---|
| **M** | 320 | **311** (95 % interval 303.1–315.9) | 315 | 272, decides |
| C | 160 | 157 | 158 | 136, control |
| R | 40 | 39 | 39 | repeat: 0 of 40 with facts other than in M |
| F | 160 | 155 | 156 | without the grammar; M on the same 160: 154 |
| P | 600 | 497 | **583** | gate 580 for the next step, decides nothing |

- **Three facts in a sentence are not harder than two here.** Of 541 two-fact sentences 536 are read exactly (6 facts left out, 8 too many), of 694
  three-fact sentences 690 (2 and 4).
- **The grammar is not shown to hurt.** F and M differ on one item, which only F gets right, exact McNemar p = 1.0. This answers the concern
  from [108] for this reader and these sentences, not in general.
- **P reaches its gate on the count only.** 583 of 600 against 580; the one-sided lower 95 % bound is 0.958, below 580 / 600 = 0.967. So the data do not
  show that the true rate is above the gate. Exact items are only 497: the source sentences carry 142 of the 153 wrong lines, but whether a source is
  web or rag changes none of the 600 verdicts.

**The distance to the 0.6B readers** (their stored answers on the same 320 items of M; beside the test, not pinned in the prereg):

| Reader | Exact items of 320 | Right verdicts |
|---|---|---|
| **Qwen4, untrained** | **311** | **315** |
| 0.6B, C8 s44 / s45 / s46 | 2 / 2 / 3 | 2 / 2 / 7 |
| 0.6B, C7 c7s44 / c7s45 / c7s46 | 4 / 7 / 10 | 9 / 20 / 20 |

The 0.6B readers fail mostly by leaving facts out: they omit 481–710 of the 1,082 facts in two-fact sentences and 1,055–1,584 of the 2,082 in three-fact
sentences. One of them, c7s46, also adds 1,047 facts that are not there. With one fact per sentence (§5.44) and with two or three, **the sentences can
be read and the small readers do not read them**; the limit is the small model or its training, not the notation or the sentences.

**Deviations.** The first window was missed without any call; amendment 1 set the second window before any call. No block had a void attempt. The
runner's exit code was not captured; the evidence for a normal end is its status line "done", printed only on the path that exits with 0. The fault watch
probed 13 times and never stopped the run. Another client of the same server (the VI's automatic rule answers) ran during the test; which busy slots were
its own is still open. Load could only have voided a block, and none was voided.

**Bounds.**
- Claude agents wrote M and P, and the author had read sentences of both before. Text from outside the project is not tested.
- M is mostly one sentence form ("Statement s1, which … and which …, is …"), with familiar words for the facts, numbered sentences and fixed names.
- Every fact the verdict needs is stated, so the test cannot show whether Qwen4 invents or overlooks facts in text that does not state them.
- One run at temperature 0; R repeats 40 items of M with no other facts.
- As in §5.44, it does not show whether a 0.6B reader could learn this.

**Next, if the user agrees** (stage 2, its own prereg): fresh texts by another model family. After the result, four papers were looked up; for each
**only the abstract or a search summary was read**, so these are pointers, not checked claims. Fine-tuned 7–70B models lose to a small graph parser on
datasets whose texts average more than about 18 relations [109]; M has about 10 facts per item, so stage 2 should include longer texts and report exact items by the number of facts.
*(Corrected the same day after reading the full texts: the first version said "above about 18 relations per text". The ~18 is a dataset average and no
per-text crossover is reported [109, §1, Table 2]. Wataoka et al. and Panickssery et al. measure judging only; RAMIE gives no counts. The stage-2
prereg draft (vi-mcp-sr PREREG_qread3_stage2) uses the full texts.)*
Judging models favour text with low perplexity for them [110] and rate their own generations higher [111]; neither measures extraction, but stage 2's
texts should come from a third family, neither Claude nor Qwen, or from people, with Qwen4's perplexity reported as a covariate. Omission is its own
error type in sentences with several entities [112]; the scorer already keeps omitted and extra facts apart, and stage 2 should report them apart.

**Done** (stage 2, §5.46): the user said yes on 10.12.2026, and stage 2 ran on 11.12.2026.

### 5.46 qread3 stage 2 — fresh text by another model family, and longer texts (pre-registered; scored 11.12.2026)

**Question.** §5.45 leaves two things open. Does Qwen4 read text written outside the project's writer family? And does it read longer texts? The
reader is unchanged: the same prompt, the same five examples, the same grammar, the same server pins. Nothing is trained.

**Design** (PREREG_qread3_stage2, frozen in vi-mcp-sr dcbceff7, before any text was written and before any reader call).
- **Worlds.** 240 new worlds drawn by kollektiv 1.2.0's own generator (seed 51210), 80 per rung:
  - L10: 8–12 facts;
  - L20: 18–22 facts (mean 19.9);
  - L40: 36–44 facts (mean 39).
- **Writers.** Each world is written three times:
  - **W**, which decides: OpenAI `gpt-6.1-sol` through the Codex CLI. That is the model inside the Codex agent, with about 32,000 tokens of
    agent context, not the bare model. `gpt-5.5` was refused for the user's account.
  - **K**, the paired control: Claude subagents.
  - **T**, the control: code, one fact per sentence.
- **Checks.** Every written text passed a code check and then a blind Claude audit, sentence by sentence. One W world was excluded (L20, audit);
  K had none.
- **Readers.** Qwen4 on all 720 texts, plus untrained Qwen3-1.7B and Qwen3-4B (Q8_0, pinned GGUFs) on T and W, on the RTX 3070.
- **Decisions:**
  - D1: W on L10 + L20 against ⌈0.85 n⌉;
  - D2: length, L40 against its bar and against L10 by Fisher;
  - D3: W against K, exact McNemar, "undetermined" below 10 discordant pairs;
  - D4: each small reader on T L10 + L20.

**Run** (RECORD_qread3s2_qwen4, vi-mcp-sr 6c5b102c). 724 calls, 16:06–18:37Z. Every block was complete on its first attempt; the fault watch was
clean. The coordinator recounted before the author read anything.

**Result** (RESULTS_qread3s2, vi-mcp-sr 34adb43a; the scorer's output is byte-identical in the author's two runs and the coordinator's own run,
sha256 a122ff1e…): **"reads text of another family"; "length not shown to hurt"; writer effect "undetermined".**

| Block (Qwen4) | L10 | L20 | L40 (bar 68) | Right verdicts, all rungs |
|---|---|---|---|---|
| **W** (OpenAI) | 80/80 | 79/79 | 78/80 | 238/239 |
| K (Claude) | 80/80 | 80/80 | 76/80 | 238/240 |
| T (code) | 80/80 | 80/80 | 79/80 | 240/240 |

- **D1.** W on L10 + L20: 159/159 (bar 136). The control T is at 160/160.
- **D2.** No L40 block falls below its bar; the Fisher p against L10 is 0.497 (W), 1.0 (T) and 0.120 (K).
  - Every error is at L40, and in every block the facts left out equal the facts too many (W 3/3, K 4/4, T 1/1).
  - A fact replaced by a wrong one would give that pattern. This is a hypothesis; the counts do not pair them.
- **D3.** 6 discordant pairs, all at L40: W alone right in 4, K alone in 2; p 0.6875. **No claim either way.**
- **D4 (decides nothing for Qwen4).** On T L10 + L20, Qwen3-4B gets 144/160, **"small reads"**. On W L10 + L20 it gets only 133/159, below the bar of 136.
  Qwen3-1.7B gets 109/160, "small partly". The author had predicted "fails" at 80 %, so that prediction missed.
- **Small readers by rung (exploratory; D2 has no bar for D4):**

| Reader | T: L10 / L20 / L40 | W: L10 / L20 / L40 |
|---|---|---|
| Qwen3-4B | 74 / 70 / 32 of 80 | 73 / 60 (of 79) / 32 |
| Qwen3-1.7B | 70 / 39 / 0 of 80 | 37 / 23 (of 79) / 0 |

  - Per sentence the small readers stay high: Qwen3-4B reads 3054 of 3154 one-fact T sentences at L40 exactly. Errors that add up over about 40 facts
    would explain the item-level collapse. This is a hypothesis, not tested here.
  - Sentences with three facts are read worse: Qwen3-4B 302 of 366 at W L40.

**What it changes.**
- F21's bound "says nothing about text from outside the project" is lifted for Qwen4 within this format (F22).
- Its length bound rises from about 22 to about 40 facts per item.
- The distance question sharpens. An untrained 4B already reads short code-rendered text at the bar, which the trained 0.6B readers of §5.44 did not come
  near (22–32 of 160, on C8's sets; the 0.6B readers were not run on stage 2's worlds). The gap opens with length and with free writing.
  - *Rewritten after stage 3 (§5.47, 13.12.2026), as its prereg required for this case:* **for Qwen3-4B the gap at about 40 facts was the reading
    unit, not the model.** With one call per sentence, the same untrained 4B reads 80/80 code-rendered and 71/79 OpenAI-written items at 36–44 facts,
    and passes every bar. For Qwen3-1.7B the gap on the other writer's text remains (F23).

**Literature after the result.** A subagent read the full texts as WebFetch digests, so the section numbers come from those digests.
- **Many facts per sentence lose recall in other extractors too.** In sentence-level triple extraction, recall falls on sentences with five or more
  triples while precision holds [113, Table 3]. Over long legal case files, omission is the main failure, not invention [114, §1, §4.1].
  - Our small readers partly agree. Facts left out against facts too many at L40:
    - Qwen3-1.7B T 451 / 386 and W 658 / 398;
    - Qwen3-4B T 86 / 85 and W 85 / 59.
    - Omission dominates in three of the four blocks, most clearly on the other writer's text.
  - Balanced counts occur only for Qwen4 (W 3 / 3, K 4 / 4, T 1 / 1) and for Qwen3-4B on T. **Hypothesis for those:** the grammar and the
    numbered sentences force an answer for every sentence, so a fact that is missed comes out as a wrong one.
- **Independent errors or a cliff?** With a constant per-step accuracy p, the number of steps a model holds out grows like ln(s) / ln(p)
  [115, Prop. 1]. That paper separates plain degradation from errors that condition on earlier errors, using error-free histories [115, §3.2].
  - Applied here as an **estimate**: Qwen3-4B reads 3054 of 3154 one-fact T sentences at L40 (p ≈ 0.968). Independent errors over 39.4 facts
    would leave 0.968^39.4 ≈ 0.28, about 22 of 80 items exact. 32 were observed.
  - The independence assumption is untested, and the worlds vary from 36 to 44 facts.
  - More exact items than independence predicts means the errors cluster in some items. That argues against a uniform cliff.
  - A test the paper suggests: per-sentence accuracy by position and by rung. If it falls with position, the reader degrades; otherwise the errors
    only add up.
- **One independent call per sentence or per window of sentences, with voting on disagreements**, is the remedy these sources support:
  - decomposition plus voting carried prompted non-reasoning LLMs (gpt-4.1-mini in the main run; Llama-3.2-3B and Qwen-3 were also tested, per the
    digest) through about a million steps without error [116, §3.1, Eq. 8 and 13];
  - chunk-wise extraction raised recall by 28.2 points, while carrying state across the chunks brought error accumulation back [114, §4.2, §5.3].
  - **Proposal only.** What follows stage 2 is the user's decision; no run or prereg has started.
  - **Done** (stage 3, §5.47): the user chose per-sentence and window reads with voting on 12.12.2026 ("3a"), and stage 3 ran on 12–13.12.2026.

**Bounds.**
- Numbered sentences with names kept verbatim; one writer per family, one prompt, one reader run.
- The audit is Claude's, and for K a self-review. Only one world was excluded, and it was read exactly.
- D3 has little power, because Qwen4 makes almost no errors.
- The Qwen4 GGUF is not pinned by sha256, only by alias, build and slots, as in stage 1.
- D4 ran on llama.cpp b12973, not b12977. The four commits between them do not touch CUDA, sampling or the grammar.
- **A code defect is named:** the scorer reads a missing audit file silently as empty. The valid scoring used a view directory with the audit linked
  in; frozen code was not changed.
- As in §5.44 and §5.45, it does not show whether a 0.6B reader could learn this.

### 5.47 qread3 stage 3 — small untrained readers, one sentence or a short window at a time (pre-registered; scored 13.12.2026)

**Question.** In stage 2 both small readers collapse at about 40 facts per item when they read the whole text in one call (§5.46). Does reading
in shorter units bring them to the bar? If so, does the gain come from the shorter input, from voting over several readings, or from both? Nothing
is trained.

**Design** (PREREG_qread3_stage3, frozen in vi-mcp-sr be54a443; amendment 1, 29bb3fbe, only stops an endless draw without clingo).

- **Worlds and texts.** 240 new worlds (seed 51212; L10, L20, L40 as in stage 2), excluding every earlier world.
  - Each world is written as T (code, one fact per sentence) and as W (OpenAI `gpt-6.1-sol` through the Codex CLI, stage 2's command).
  - W passed the code check and a blind Claude audit. 2 of 240 W worlds failed the audit and were reported apart (run record vi-mcp-sr 2d21a271).
- **Readers.** Untrained Qwen3-4B and Qwen3-1.7B (Q8_0, stage 2's pinned GGUFs and server image), temperature 0, stage 2's prompt, grammar and
  examples.
- **Arms on the same 480 texts per reader:**
  - **A**: the whole text, stage 2's baseline.
  - **S**: one call per sentence.
  - **V**: cyclic windows of three sentences, so every sentence is read three times, once at each position, then a per-sentence majority vote.
  - **C**: one sentence per call, three times with the five examples in three orders (o0 = S's call), then the same vote.
- **The vote picks one whole reading** that at least two of three share; it never merges facts. When all three readings differ, it falls back to
  V's position-2 reading or C's o0 reading.
- **Decisions:**
  - E1, each arm against A: exact McNemar, Holm over three.
  - E2, whether an arm "reads": all four of stage 2's cells reach their bars (T L10 + L20 136 of 160, T L40 68 of 80; W ⌈0.85 n⌉).
  - E3, reported only: C vs S (the vote) and V vs C (the window).
  - Masking counts for every vote: coverage, unanimous wrong lines, flips against S. A vote that flips more right sentences to wrong than the
    reverse is called harmful.

**Run.** 33,852 calls per reader on the RTX 3070, in a slot from the coordinator. Pilot first for each reader.
- Qwen3-4B: 12.12.2026 13:19–22:15Z.
- Qwen3-1.7B: 22:16–03:15Z.
- Every block was complete at its first attempt, with 0 void answers; every answer has finish=stop.
- The 40 repeated calls were byte-identical for both readers.
- **A named process deviation:** the 1.7B server log was removed before it had been read. A check with a pattern other than the 4B check's had
  counted 904 lines, which stay unexplained. Every call was answered, and the pins held at every block's start and end, so validity is not touched
  (coordinator).

**Result** (RESULTS_qread3s3, vi-mcp-sr 4076bf50; the scorer's output is byte-identical in the coordinator's two runs, made first, and the author's
two, sha256 61db115c…).

**Qwen3-4B reads with S and with C. Qwen3-1.7B: every arm helps, none reads.**

| Reader | Arm | T L10 + L20 (bar 136/160) | T L40 (bar 68/80) | W L10 + L20 (bar 136/159) | W L40 (bar 68/79) | Exact, all 478 |
|---|---|---|---|---|---|---|
| 4B | A | 141 | 31 | 138 | 31 | 341 |
| 4B | **S** | **160** | **80** | **157** | **71** | **468** |
| 4B | V | 159 | 80 | 158 | 67 (partly) | 464 |
| 4B | **C** | **160** | **80** | **158** | **72** | **470** |
| 1.7B | A | 93 | 1 | 56 | 0 | 150 |
| 1.7B | S | 160 | 80 | 76 | 2 | 318 |
| 1.7B | V | 155 | 77 | 62 | 1 | 295 |
| 1.7B | C | 160 | 80 | 79 | 4 | 323 |

- **E1:** S, V and C each help against A in both readers (Holm p ≤ 3.6e-29).
- **E2:**
  - 4B reads with S and C.
  - 4B's V misses one cell by one item (W L40 67 of 79, bar 68).
  - 1.7B reads T with S, V and C, but fails W in every arm.
- **E3:**
  - The vote (C vs S) is undetermined for 4B (4 discordant pairs) and not shown for 1.7B (11 pairs, p 0.227).
  - The window (V vs C) is not shown for 4B (18 pairs, p 0.238); for 1.7B V is below C (54 pairs, p 1.8e-4).
- **Per sentence after the arm** (T / W):
  - 4B: S 1.0000 / 0.9956, C 1.0000 / 0.9967, A 0.9797 / 0.9417.
  - 1.7B: S 1.0000 / 0.8383, C 1.0000 / 0.8563, A 0.8883 / 0.7232.
- **The votes:**
  - **The order vote C is never above its best single member.** 4B: 8294 against 8299 of 8,303 sentences; 1.7B: 7911 against 7917.
  - **The window vote V is harmful by the prereg's rule in both readers.** Right→wrong against wrong→right flips relative to S: 4B 11 against 9,
    1.7B 167 against 116.
  - For 1.7B, 228 C sentences are unanimous wrong lines, which no vote can fix.
- **Predictions:**
  - The author gave 4B "reads with S" 30 %, "with C" 35 % and "with V" 35 %.
  - 1.7B "reads with some arm" 10 %, and it does not.
  - The falsifier "C helps but V does not beat C" was triggered for both readers: **a window of three sentences adds nothing beyond the vote here.**

**A finding without an explanation: 1.7B and the other writer's sentences (descriptive, not preregistered as a test).** With S, 1.7B reads
5,575 of 5,575 code-rendered sentences and 399 of 401 one-fact W sentences.
- Two-fact W sentences: 93.2 % at L10, 88.2 % at L20, 84.2 % at L40.
- Three-fact W sentences: 65 %, 60.0 % and 57.1 %.
- Facts left out far outnumber facts too many (W L40: 335 against 33).
- The rate falls from L10 to L40 within the same class of sentence, although every S call holds one sentence and the same prompt head. So the fall
  is not the call's input length.
- What else differs between the rungs' W sentences was not measured.
- 4B reads the same two- and three-fact sentences at ≥ 98.3 % in every rung (lowest: three facts at L40, 360 of 366).

**What it changes.**
- **For 4B, F22's length collapse was the reading unit, not the model** (F23). The rewritten sentence is in §5.46.
- **The cheapest arm is enough.** S has no vote: one call per sentence, 0.78 s per call for 4B and 0.43 s for 1.7B on the 3070.
- **Voting at temperature 0 buys nothing measurable here.** The order vote ends below its best member, and the window vote locks in wrong
  majorities.
- **The 1.7B limit is the multi-fact sentence of a free writer**, not length. A mechanical clause splitter removed multi-fact omissions for the
  trained 0.6B readers in kit 40 (F14). Whether it does so for 1.7B on W was not tested.
- **The next step is the user's decision; no prereg exists.** The prereg names a trained 0.6B reader per sentence as an example.

**Literature after the result.**
- **How it was read.** A subagent downloaded the PDFs and read them as `pdftotext` full text on 13.12.2026.
- **Spot check.** The author checked these numbers against the saved texts: [117] Table 6, [118] Table 11, [119] Table 1, [121] the results table,
  [122] Table 2, [120] §1, [123] Table 5 and the quoted sentence of [124].
- **What was searched for and not found.** No source gives exact match per sentence by facts per sentence for a reader of 2B or less. No source
  measures a vote at temperature 0 over example orders or window positions with right→wrong flips counted.

- **Multi-fact sentences.**
  - With a plain prompt, ChatGPT's F1 falls with the number of triples per sentence on NYT, from 31.3 at one triple to 7.7 at five or more. The
    authors' explanation: the model tends to output only one relation [117, Table 6].
  - Asking one question per entity pair, then voting, keeps F1 flat from one to four triples, for GPT-J-6B as well (39.5 / 36.9 / 39.3 / 39.8).
    It drops only at five or more (30.3).
  - Rewriting complex sentences into simple ones before extraction carries recall: 92.9 % with the rewrite, 46.2 % without it, on 398 gold triples
    [118, Table 11].
  - Neither tests a reader below 3B. Both point the same way as F14 and the 1.7B finding: the multi-fact sentence, not the length.
- **Small models and free wording.** Fine-tuned T5 text-to-SQL parsers lose 12–16 points of exact match on synonym-substituted questions at every
  size from base to 3B. Only the relative loss shrinks with size [123, Table 5].
  - **Counter-evidence:** across 23 LLMs from 0.27B to 235B, robustness to rephrasing "did not consistently scale with model size" [124].
  - So the 1.7B–4B gap on W is not predicted by a size law in these sources.
- **Voting can lock in errors in small models.**
  - Self-consistency over five samples turned 3–10.5 % of right greedy answers wrong. For Qwen-2.5-0.5B (4-bit) on MATH-500, the vote ends 3 points
    below greedy (12.5 → 9.5 %) [119, Table 1].
  - In 42–67 % of the harmful flips the right answer was among the samples and lost the vote [119, §4.3].
  - On HELM, two models that are both wrong pick the same wrong answer about 60 % of the time; a uniform choice would give one third
    [120, §1]. Correlated errors bound what any vote
    can fix. Here that is the 228 unanimous wrong 1.7B lines.
  - Neither source votes at temperature 0 over example orders or windows. That variant is first measured here.
- **Proposal: train the small reader per sentence rather than vote.**
  - Flan-T5-base trained on synthetic text generated from fact sets reaches micro-F1 91.41 on text by a different generator; trained on REBEL it
    reaches 34.58 [121].
  - Fine-tuning Qwen3-4B-Instruct-2507 on GPT-4o-made logic translations raises ProofWriter accuracy from 35.50 % (5-shot) to 92.83 % [122, Table 2].
  - Our proposal from these: a Qwen3-0.6B reader trained one sentence at a time, on fact sets rendered by another model family, with two- and
    three-fact sentences over-sampled. It would be scored by exact match on held-out text from a third writer.
  - A mechanical split of multi-fact sentences (F14) is the cheaper lever to test first on 1.7B.
  - **Proposal only;** the user decides.
  - **Done (13.12.2026):** the user chose the split first ("5b"). It helps 1.7B but does not reach the bar (§5.48, F24). By 5b, the trained 0.6B
    reader comes next, with its own prereg.

**Bounds.**
- Numbered sentences with names kept verbatim; no sentence splitter.
- One run per reader, one quantization (Q8_0), one writer per family; Claude-written examples; temperature 0, so no sampled vote.
- The audit is Claude's; 2 of 240 W worlds were excluded.
- E3 has little power for 4B, because S and C are almost always right.
- The 1.7B finding on W is descriptive; its cause is not measured.
- One server log was lost before inspection (the deviation above).
- As in §5.44–§5.46, it does not show whether a 0.6B reader could learn this.

### 5.48 qread3 stage 4 — a mechanical clause split in front of the 1.7B reader (pre-registered; scored 13.12.2026)

**Question.** In stage 3, untrained Qwen3-1.7B read every code-rendered sentence with one call per sentence and failed on OpenAI-written
sentences with two or three facts (§5.47). Code now splits each W sentence into clauses that stand alone, and 1.7B reads each piece in its own
call. Does 1.7B then reach the bar on W? **Hypothesis** (stated so that it can fail): the failure is the number of facts per call, not the
other family's wording. Nothing is trained.

**Design** (PREREG_qread3_stage4, frozen in vi-mcp-sr c6b56692; run record 984c4f11).
- **The splitter** is code without a model or access to the facts.
  - Six rules: "; ", clause connectors and lists, a bare "and" before a verb or determiner, ", which" after a statement name, a copied subject,
    and a statement name for "it". Five guards keep a split only if both sides stand alone.
  - Coordinated noun phrases are left whole.
  - Rules developed on stage 2's W texts only, frozen by sha256. On code-rendered text it changes no sentence.
- **Material.** 240 new worlds (seed 51215; L10, L20, L40), written by OpenAI `gpt-6.1-sol` through the Codex CLI with stage 2's command, code
  check and blind Claude audit. All 240 passed the audit. Stage 3's W texts are replayed and decide nothing.
- **Arms**, Qwen3-1.7B Q8_0, stage 3's call (temperature 0, thinking off, grammar, examples):
  - **S**: one call per sentence, the control in the same run.
  - **P**: one call per piece. An unsplit sentence uses its S call. A sentence's line is the sum of its pieces' lines.
- **Decisions:**
  - E1: exact McNemar, P against S, all deciding new W items.
  - E2: whether P reads both W cells (⌈0.85 n⌉).
  - Falsifier 2 (fixed before any call): on the sentences the code calls "fully split" (as many one-fact pieces as facts), P must have more
    exact sentences than S.
  - Falsifier 3, reported only: P on fully split two-fact sentences below 95 % while one-fact sentences are at or above 99 %.
  - Two readings: lenient (a duplicate atom within one sentence's line kept once) and strict. Each decision under both.

**Run.** 11,396 calls on the RTX 3070, 13.12.2026 10:30:58–11:48:44Z. Every block was complete at its first attempt, and every answer has
finish=stop. 40 repeats of stage 3's S calls and 40 repeats of new S calls were byte-identical. The server log was saved before the container
was removed: 0 error lines.

**Result** (RESULTS_qread3s4, vi-mcp-sr 3b29ff53; the coordinator scored first, and the author's output is byte-identical, sha256 8a1c4a02…).
**Splitting helps, but not enough.** Strict reverses no decision.

| Arm | W L10 + L20 (bar 136/160) | W L40 (bar 68/80) | Exact, all 240 | Per sentence L10 + L20 / L40 |
|---|---|---|---|---|
| S | 70 | 1 | 71 | 0.894 / 0.777 |
| **P** | **97** ("partly") | **12** | **109** | **0.943 / 0.904** |
| needed (stage 3's estimate) | | | | ≈ 0.981 / ≈ 0.992 |

- **E1 helps:** 48 items exact only with P, 10 only with S; p 4.5e-7.
- **E2:** neither arm reads. S fails again on the new draw (stage 3: 76/159, 2/79), so **stage 3's gap reproduced**.
- **Facts left out:** 221 with P against 515 with S; too many 36 against 55.
- **Falsifier 2 not falsified:** 1,652 against 1,444 exact on 1,815 fully split sentences.
- **Falsifier 3 triggered:** fully split two-fact sentences are 92.8 % with P (S 83.5 %), one-fact sentences 99.7 %.
  - A two-fact sentence cut into two one-fact pieces is read clearly worse than a sentence the writer wrote with one fact.
  - By the prereg this points to the wording of the pieces. It decides nothing.
- **The rung gradient stays inside the fully split class:** two-fact P 99.3 % at L10, 91.0 % at L20, 91.6 % at L40, although every call holds one
  piece.
- **Three-fact sentences gain most** (fully split 61.8 → 82.9 %).
- **Per rule that fired** (P against S, overlapping rows):
  - The rules that build wording are read worst with P: ", which" → name 74.5 % (S 25.5 %), subject copy 81.9 %.
  - The plain clause connectors are read best: 92.4 %.
  - Rule splits of relative clauses are also the least accurate in Niklaus et al. [125, Table 9]. That measures the split, not a reader, so it
    is a parallel only.
- **Replay on stage 3's texts:** the same picture.
  - P 112/159 and 14/79 against stage 3's S 76/159 and 2/79.
  - E1 p 1.2e-9.
- **Splitter errors on new data.** 3 sentences lose a fact:
  - two with a fronted origin, a case the prereg names;
  - **`s4:L40:75`, a defect:** a coordinated noun phrase ("both the evidence for it from y and the evidence against it from z come from fam_a")
    was split into fragments.
  - The splitter stays frozen, and the three count against P.
- **Predictions:** E1 helps (80 %) held. "P reads" (5 %), "P ≥ 97 % on fully split two-fact sentences" (55 %) and "the gradient disappears" (40 %) did
  not.

**What it changes.**
- **The 1.7B gap on the other writer's text is not a draw effect, and not only the facts per call** (F24).
  - Splitting removes 57 % of the facts S leaves out.
  - One-fact pieces stay about 7 points below one-fact sentences.
  - Inside them the L10 → L20 fall remains.
- **A rule-based split is not the lever that brings 1.7B to the bar here.** It costs 1.86 times S's calls (5,060 against 2,722).
- **Next, by the user's 5b:** the trained 0.6B reader (§5.47's proposal), with its own prereg.

**Bounds.**
- Numbered sentences, the closed format the guards rely on.
- One writer: the rules were developed and tested on the same writer's style.
- One run, Q8_0, temperature 0.
- The audit is Claude's and passed all 240; this was not re-audited, because a second audit chosen after an all-pass would select by outcome.
- The per-rule rows overlap. What makes a piece hard is not measured.
- It does not show what a 0.6B reader could learn.

### 5.49 qread3 stage 5 — a 0.6B one-sentence reader: halted at (a) 13.12.2026, resumed, trained, and scored on W5 26.12.2026 (pre-registered)

*Heading corrected 31.12.2026. Until then it read "(a) — the training texts for a 0.6B reader could not be written to the frozen mix
(pre-registered; halted 13.12.2026)". That was true of step (a) alone. Option A (16.12.2026, below) reached both share floors, and the
stage went on to training and to the W5 reading at the end of this section.*

**Design** (PREREG_qread3_stage5, frozen in vi-mcp-sr 813e12e5; amendment 1, 61e42c87, capped the rungs and fixed the probes; amendment 2,
023c6e06, the stop).
- The goal was to train Qwen3-0.6B with LoRA as a one-sentence reader, by the user's exception to "the small model first".
- The training texts were to come from Qwen4-35B-A3B (Q: one to three facts per sentence; Q3: "two or three facts into most sentences"),
  plus Claude's stage 2 texts.
- A kit was allowed only if the training sentences carry at least the test's share of multi-fact sentences, cumulatively:
  - two or three facts: 2,374 of 2,722 (87.2 %);
  - three facts: 532 of 2,722 (19.5 %).
- The rule had to hold in both arms: Tq (Qwen4 + Claude) and Tw (Tq plus the spent gpt-6.1-sol texts).

**Run** (RECORD_qread3_stage5_q, vi-mcp-sr 51866bb5). Qwen4 wrote from 12:54 to 18:22Z, at 3 parallel. Each world was checked by stage 2's
code checks and given up to three attempts.

| Writer | Rung | Decided | Kept | Yield |
|---|---|---|---|---|
| Q | L10 | 1,000 | 550 | 55 % |
| Q | L20 (cap 300) | 300 | 52 | 17.3 % |
| Q | L40 (probe) | 60 | 0 | 0 % |
| Q3 | L10 / L20 / L40 | 28 / 31 / 16 | 13 / 1 / 0 | 46 % / 3.2 % / 0 % |

- At every rung the most frequent failure is "not every fact exactly once". Its share of the failed worlds, last attempt:
  - Q: L10 212 of 450 (47.1 %, the most frequent but not a majority), L20 206 of 248 (83.1 %), L40 54 of 60 (90.0 %).
  - Q3: L10 12 of 15 (80.0 %), L20 25 of 30 (83.3 %), L40 14 of 16 (87.5 %). These cover all of failed_Q3, block b1_q3 included.
  - Amendment 2's "83–90 %" counted only the two probes. The cells above replace it.
- The pre-audit pool reached 73.2 % (two or three facts) and 7.7 % (three facts) in Tq, and 82.4 % and 15.2 % in Tw. Both floors are missed in both arms.

**The stop** (amendment 2; the coordinator recomputed both grounds).
- **Composition.** The Q3 probe's deduplicated increment, +10 / +44 / +5, has 83.1 % and 8.5 %. A pooled share only approaches the share of
  what is added, so at this composition neither floor is reachable.
  - With 59 sentences from 12 worlds this is uncertain. The Clopper–Pearson 95 % upper bounds are 91.6 % and 18.7 %, and the first lies above its floor.
- **Throughput, the decisive ground.** Even if every added sentence had two or three facts, Tq would need at least 6,776 more sentences. At the
  measured 152 deduplicated sentences per hour that is about 45 h; within them at least 2,058 three-fact sentences, about 160 h at the
  measured rate. The booked windows held about 26.5 h.
- **Consequences.** No kit, no audit, no training. The floors are not lowered. The decided worlds are kept for the record (q_set,
  1,360 worlds, sha a2393ec5…).

**What it changes.**
- **In this run, prompting alone did not get Qwen4-35B-A3B to write multi-fact training text to the frozen mix within the booked
  windows.** The conditions were two prompts, temperature 0.7 and up to three attempts per world.
  - The most frequent failure was the exactly-once check, which is the bookkeeping the 0.6B reader is meant to learn.
  - Yield fell from 55 % at 10 facts to 0 % at 40 (n = 60).
  - That this bookkeeping is a general weak point of LLM writers is a hypothesis; one writer and one run do not test it.
- **What follows is the user's choice:**
  - a writer prompt or checker that demands the mix;
  - a mechanical joiner of checked sentences by code;
  - ending the strand.

**Bounds.**
- One writer, one prompt per writer, temperature 0.7.
- The pool is counted before the audit; the audit could only lower it.
- No L40 text exists in the sources, so any later L40 rung measures a reader that has seen no writer text at that length.
- The calls in flight at the stop (at most 3) could not be counted, because the frozen writer logs no call starts.
- It says nothing about what a 0.6B reader would learn from such texts.

**Continued 14.12.2026: the mechanical joiner, and the stop rule that fired** (amendment 3, frozen in vi-mcp-sr b9b8aa5e; its code-only
addendum 3dd88b09; addendum 2, the stop rule, 14a2e27e; all accepted by the coordinator before the data they govern).
- **The user's choice.** Of the options above, the user chose the mechanical joiner by code.
  - It joins two code-checked sentences of the same world with ", and " until both floors hold. The measure and the floors are unchanged.
  - A control arm Tn trains on the same sentences, unjoined.
  - On the pre-audit pool the joiner reaches both floors: Tq 87.24 % and 20.05 %, Tw 89.26 % and 21.43 %.
- **A second audit before any kit.** Claude (Opus 5.5, four blind subagents) audited a seeded sample of 200 Qwen4 worlds (L10 187, L20 13).
  - It passed 120 and failed 80. Mostly the roles in line(S, P, O, I) were swapped; then authorship reversed, polarity wrong, facts omitted.
  - Under the frozen F7 this audit removes nothing. Addendum 2 therefore added a stop rule, fixed before Qwen4's own audit existed:
    - code classed Claude's fails as strict (78) or borderline (2);
    - r = strict fails among the sample worlds Qwen4 passes / the sample worlds Qwen4 passes;
    - the stage stops if r > 0.10.
- **Run** (14.12.2026, 16:00:00–16:56:02Z on the shared server; every step exited 0).
  - Qwen4 audited its 602 Q texts (pass 441, fail 154, unreadable 7) and 14 Q3 texts, and wrote 120 dev worlds.
- **The stop rule fired.** Qwen4 passed 153 of the 200 sample worlds. Claude had classed 55 of them strict and 1 borderline.
  - r = 55/153 = 0.360, Wilson 95 % upper bound 0.438.
  - The frozen code, the author's separate recount and the coordinator's own recount agree; the coordinator's rerun of the frozen code is
    byte-identical (d82efa53…).

  | Qwen4's verdict | Claude pass | Claude strict | Claude borderline |
  |---|---|---|---|
  | pass | 97 | 55 | 1 |
  | fail | 22 | 23 | 1 |
  | unreadable | 1 | 0 | 0 |

  - The frozen audit report, a report only (b9769f24…): Claude failed 56 of the 153 worlds Qwen4 kept (0.366), and 24 of the 47 it dropped (51.1 %).
- **Consequences, as frozen.** The verdict: "training source invalid: role errors not caught by the writer's own audit".
  - No join build, no kit, no training.
  - The user's release of a 3060 run, conditional on r ≤ 0.10, lapses.

**What it changes.**
- **In this run, Qwen4's audit of its own texts did not catch most of the role errors a second auditor found.** It passed 55 of the 78
  worlds Claude classed strict, and it failed 22 worlds Claude passed.
- What fired is the stop rule. It does not show that the writer's audit is useless for the faults it was written for.
- Claude's verdicts are not ground truth: they are the blind reading of one other model, and code did not check them.
- **Context, not tested here:**
  - without external feedback, LLMs struggle to self-correct their reasoning, and performance sometimes drops [128];
  - LLMs locate reasoning mistakes poorly, but correct them once given the location [129];
  - LLM evaluators favour their own generations [130].

**Bounds.**
- The reference is one model family's blind audit, not a code check. The strict and borderline classes come from fixed patterns over
  its stated reasons.
- The sample is 200 worlds from L10 and L20 only.
- A foreign request held one of the server's slots at four of six snapshots. That affects throughput only; that it does not affect the
  content is a hypothesis.
- It says nothing about what a 0.6B reader would learn.

**Continued 15.12.2026: a role check by code, falsified as a filter** (amendment 4, frozen in vi-mcp-sr 2f1e6349 before the run; its
§5a report script d56164f1, also before the run; accepted by the coordinator).
- **The user's choice.** After the stop rule the user chose a role check by code:
  - the local Qwen4 only extracts the facts each sentence states, without seeing the gold facts;
  - code compares the extracted facts with the world's gold facts;
  - it is measured first on the same 200 sample worlds against Claude's classes (pass 120, strict 78, borderline 2, fixed 14.12.2026).
- **Design.**
  - There is one extraction call per sentence, 1,302 calls for 2,210 gold facts. The prompt holds the fact definitions, the number of
    facts and their kinds; thinking is off and there is no token cap. An unreadable reply gets one re-ask.
  - A sentence matches iff the extracted facts equal its gold facts as a multiset. A world passes iff every sentence matches.
- **The frozen rule (F-role).** It holds iff the Wilson 95 % upper bound of r ≤ 0.15 and at least 60 of Claude's 120 passes are kept, where
  r = Claude-strict worlds among the passes / the passes. Otherwise the role check is falsified as a filter.
- **Run** (15.12.2026, 16:00:00–16:38:08Z on the shared server, exit 0).
  - The pin (model and build) held from start to end.
  - Production load had priority: 2 slots were busy at the start, and all 4 at 16:04:57Z. This cost time only, against an estimate of
    10–30 min; the verdicts do not depend on it.
- **Result.** The sentence verdicts were 1,220 match, 72 mismatch and 10 unreadable (22 re-asks); 9 worlds hold an unreadable sentence.
  - The check passed 139 of the 200 worlds. Claude had classed 34 of them strict and 2 borderline.
  - r = 34/139 = 0.245, Wilson 95 % [0.181, 0.322], so the bound of 0.15 is missed.
  - The yield is 103 of 120, so the yield floor of 60 holds.
  - The frozen code, the author's separate recount and the coordinator's own recount from the rule text agree. The coordinator's rerun
    of the frozen code on a copy is byte-identical (score fbe4da35…, §5a report 155c3f38…).

  | Role check | Claude pass | Claude strict | Claude borderline |
  |---|---|---|---|
  | pass | 103 | 34 | 2 |
  | fail | 17 | 44 | 0 |

  - Reported only:
    - sensitivity to Claude's strict class: 44/78, Wilson [0.454, 0.669];
    - specificity: 103/120, Wilson [0.785, 0.910];
    - Cohen's κ, pass against strict: 0.439.
  - §5a, reported only: the final reads had a "missing" line in 1 of 1,302 sentences (in a strict world). Without the 3 worlds whose text
    states a fact in notation itself, r = 34/138 = 0.246, Wilson [0.182, 0.325], yield 102/117.
- **Reading by the frozen rule: F-role fails.** The role check, with Qwen4 as the extractor, is falsified as a filter on this writer's
  texts. Nothing is filtered, built or trained.

**What it changes.**
- In this sample, the check by code let through fewer of Claude's strict worlds than Qwen4's own audit did: 34 of 139 passes against 55
  of 153. Still it let through 34 of the 78. This comparison of point estimates was not tested.
- The writer's texts as they stand do not become a training source through this filter. Whether Claude audits instead, as the user's
  decision of 15.12.2026 foresees if this fails, is the user's decision.

**Bounds.**
- The reference is again one model family's blind audit, not a code check.
- The extractor is one model at one setting.
- Unreadable sentences count as no match, so 9 worlds fail for a reading failure rather than a role error.
- The sample is 200 worlds from L10 and L20 only.
- It says nothing about what a 0.6B reader would learn.

**Continued 16.12.2026: option B, Claude's own read is stable against itself** (amendment 6, frozen in vi-mcp-sr ced08ad1 before any call;
amendment 6a, 62e6e74c, before the score; result RESULTS_qread3_stage5_B, bc583f0a; recounted by the coordinator).
- **The user's choice.** "4B aber es soll recherchiert werden": before Claude filters the remaining texts (option A), measure whether
  Claude's single blind read is stable. Research first; A only if B holds, otherwise stop the source (D). The user then chose all 200
  sample worlds over a seeded 50, because on 50 the frozen bound lets no strict world through and cannot tell a moderately unstable
  reader from a bad one.
- **Research** (RESEARCH_qread3_stage5_B, vi-mcp-sr 80edad01).
  - LLM judges are not self-consistent across runs, even at temperature 0 [133–135].
  - They favour their own outputs [130, 140].
  - Under skewed base rates kappa is paradoxically low; the remedy is to report agreement per class beside it [136, 137]. AC1 is not a
    substitute [138].
  - For small n the Wilson interval is recommended [139].
  - So the decision reuses amendment 4's single quantity and bound, with the re-read as the filter and the 14.12 read as the reference.
    Agreement, p_pos/p_neg, κ and AC1 are reported only.
- **Design.**
  - Four fresh subagents (Opus 5.5) read 50 worlds each, with the 14.12 brief word for word and the 14.12 prompts byte for byte. The
    order comes from seed 20261216, so each batch mixes the 14.12 batches.
  - A guard checks each transcript by code: only reads of its own batch and writes of its own replies, and no world id anywhere.
  - B holds iff all guards are valid, the Wilson upper 95 % bound of r_B = k/n is ≤ 0.15, and kept ≥ 60 of 120. Here n is the re-read
    passes, k those of them the 14.12 read classed strict, and kept those it passed.
- **Deviation (amendment 6a).** The frozen guard allowed reads and writes only. Every transcript ended with one call returning the final
  report the brief asks for, so all four guards were invalid.
  - Nothing else was a violation, and no world id appeared.
  - The coordinator decided, before any score, to allow exactly one such report as the last call; the user confirmed.
  - The guard was thus changed after the replies existed, and after the author and the coordinator saw the per-agent counts of prompts
    with a "no" (16, 15, 21, 24). There was no rerun.
- **Result** (10:54–10:57Z; 200 replies, none missing).

  | Re-read | 14.12 pass | 14.12 strict | 14.12 borderline |
  |---|---|---|---|
  | pass | 118 | 5 | 1 |
  | strict | 2 | 73 | 1 |

  - n = 124 and k = 5, so r_B = 0.040, Wilson 95 % [0.017, 0.091]. Kept 118 of 120. **B holds.**
  - Reported only: raw agreement 0.96, Wilson [0.923, 0.980]; p_pos 0.967; p_neg 0.949; κ 0.916; AC1 0.924; prevalence index 0.22;
    bias index 0.02.
  - The frozen code, the author's recount and the coordinator's own recount agree. The coordinator's recount also re-checked the guards
    from the transcripts.

**What it changes.**
- Claude's single read of these prompts reproduces itself well enough to serve as the filter amendment 4 asked for: a fresh read let 5 of
  the 78 strict worlds through, where the role check let 34 through.
- Option A may now follow, after its own frozen addendum. Training on filtered data needs a separate user decision.

**Bounds.**
- Agreement with itself is not correctness. Misses Claude repeats stay invisible, so B is necessary for A, not proof that A's filter is
  valid.
- The same model read the same prompts. Shared errors raise agreement; prompt sensitivity and other models are not measured.
- The guard deviation above.
- It is one run. The sampling settings of a subagent can be neither set nor read.
- The sample is 200 worlds from L10 and L20 of one writer.

**Continued 16.12.2026: option A, Claude's blind audit as the filter; the floors are reachable** (amendment 7, frozen in vi-mcp-sr
7fb62c2d before any call; result RESULTS_qread3_stage5_A, 93ef52a3).

**What was run.**
- Nine fresh blind Claude subagents (Opus 5.5) audited the 416 texts Claude had not yet audited: the 402 Q texts outside the sample and
  all 14 Q3 texts. They used the 14.12 brief and prompts, in a seeded order, 8 × 50 + 16.
- A text is kept only if its class is pass (the frozen class rules). A sample world is kept only if both the 14.12 read and B's re-read
  pass it: 118 of 120.
- A code gate then ran the frozen joiner as a dry count on the kept pool, counting each world at most once per arm.
- The transcript guard of amendment 6a ran per agent. Two agents (3 and 8) each made one Bash call (`ls`, `mkdir`), so their 66 texts
  count as not audited and are not kept. Two invalid guards is the stop limit, so A went on; nothing was rerun.

**Result.**
- Classes of the 416: pass 214, strict 133, borderline 3, not audited 66. Kept: Q 323, Q3 9.
- **The gate reads "ready".** Four Q3 texts were left out because their world also has a kept Q text.

  | Arm | rows | two or three facts (floor 0.8722) | three facts (floor 0.1954) | joins |
  |---|---|---|---|---|
  | Tq | 4206 | 0.8723 | 0.1995 | 735 |
  | Tw | 10217 | 0.8954 | 0.2157 | none beyond Tq's |
  | Tn (control) | 4571 | 0.7388 | 0.0761 | none |

- The coordinator recounted independently: shas, guards (with their own parser), the seeded order and the class totals. They reran keep
  and gate from a clean copy, and the outputs are byte-identical.

**What it changes.**
- The Q pool, filtered by a reader that passed its own frozen stability check (B), reaches both share floors. The filter and the gate
  were fixed before the data.
- The coordinator released build, kit and training under the prereg. The build's keep source and the Q3 overlap in a built kit are fixed
  in their own addendum before any build. No reader has been trained yet, so no F row changes.

**Bounds.**
- There is no independent reference: the filter's miss rate is unknown. B showed stability, not correctness.
- One model family wrote the reference classes and is the filter.
- 66 texts were lost to a procedural rule. That only tightens: the pool is smaller than the audit allowed.
- The orchestrating session saw the agents' reports before the code counted; the decision is by code.
- It is one run, and the gate is a dry count. It shows the floors can be reached, not what a trained reader learns.

**Continued 23.12.2026: training under way; the reader path on the RTX 3060 works and is deterministic on one block** (Amendment 7e,
frozen in vi-mcp-sr 98c0a5e3 before any reader call; result RESULTS_qread3_stage5_SD; both recounted by the coordinator).

**Training so far.** These are the frozen recipe's runs (LoRA r 64, α 128, lr 2e-4 cosine, 3 epochs, fp32, batch 1, one adapter per
epoch), on the RTX 3060:
- Tq seeds 44–48: 12,618 steps each, about 2 h 11 min per run, all exit 0 (TASK 1B).
- Tw seeds 44 and 45: 30,651 steps each, exit 0 (TASK 2; seed 44 ran 08:13:54–13:31:59Z on 22.12.).
- Both were recounted by the coordinator. Tw46 and Tn44–46 follow; the epoch choice runs once over all eleven runs.
- No reader has read a test sentence yet.

**The smoke dev check** (TASK-QREAD3-S5-SD, Amendment 7e § 9). This is a measurement only; it decides nothing (prereg F4).
- **The question.** Does the stage-5 reader path work on the Windows 3060 before the eleven runs are read?
  - The build: llama.cpp b12973's Windows CUDA 12.4 release.
  - The base and adapter conversions.
  - The pinned runner.
- **What happened.**
  - `/props` reported stage 4's build string `b12973-59b716523`.
  - The base GGUF first differed from the reference. The 3060's snapshot holds a README.md, and the converter turns it into 7
    model-card keys. An addendum fixed the input to the 7 model files, and the GGUF then matched (50746e6b…).
  - Scoring ran in two attempts. The first stopped at an import (a wrong path in the run script) before any input was read.
- **The reading.** The smoke adapter, which is not one of the eleven runs, read the 148 dev calls with no void block.
  - Sentences: 146 of 148 exact.
  - Items: 17 of 19 exact.
  - By number of facts: 56 of 57, 78 of 79 and 12 of 12.
  - Median 0.24 s per call. The server took about 3.6 GiB.
- **Determinism.** Block D.L20 was read again in the same server session, and once more after a restart. Both times all 30 answer
  texts matched the first reading. The rows differ only in time stamps and wall times. `cached_tokens` was 0 in all 208 rows.
- **Why it plausibly held.** llama.cpp's server is not bit-exact across batch shapes, prompt-cache reuse or concurrent slots:
  - the server README on `cache_prompt`;
  - issues #2838 and #7052, https://github.com/ggml-org/llama.cpp/issues/2838 and https://github.com/ggml-org/llama.cpp/issues/7052.
  
  Stage 5 reads with the prompt cache off and one request at a time. That this is why it held is a hypothesis. Later readings keep
  these settings; any change would need its own check.

**Bounds.**
- One adapter, one seed, the dev set only: 19 items and 148 sentences.
- One build on one GPU. Any comparison with stage 4 crosses a change of binary, GPU and operating system (Amendment 7e § 7).
- Determinism was observed on one block of 30 calls.

**Continued 24.12.2026: all eleven runs are trained** (TASK-QREAD3-S5-3, on the RTX 3060; checked against the TASK by the author and
recounted by the coordinator from a git archive of the pushed results).
- The chain ran from 23.12. 12:23:19Z to 24.12. 00:46:04Z and stopped as written.
- Steps 1–3 checked kit_Tn before any weights were loaded:
  - the token audit: 4,571 rows, none rejected, 125,258 target tokens, longest sequence 588;
  - the preflight: passed, float32, rank 64, base revision c1899de2.
- The four runs:

| Run | Steps | Time | s/step | Training loss |
|---|---|---|---|---|
| Tw46 | 30,651 | 12:24:16–17:41:10Z | 0.620 | 0.0213 |
| Tn44 | 13,713 | 17:41:36–20:02:55Z | 0.617 | 0.0262 |
| Tn45 | 13,713 | 20:03:09–22:24:21Z | 0.617 | 0.0261 |
| Tn46 | 13,713 | 22:24:35–00:45:53Z | 0.617 | 0.0262 |

- Every run passed its checks:
  - exit 0;
  - three adapters, one per epoch;
  - optimizer steps as planned;
  - the trainer received the frozen options. The saved `training_args.bin` loads as TRL's `SFTConfig` with the seed, no step limit,
    lr 2e-4, cosine, epoch saves, batch 1 and 3 epochs;
  - `run.json` was restored to its pinned sha;
  - no error lines in the logs.
- The training loss says nothing about reading. The epoch is chosen on the dev set by generation (prereg § "Reader and training").
- **An observation for the reading.** `adapter_config.json` has a different sha in each run, but the same sha on all three of that run's
  checkpoints. The 3060's comparison found the same set of target modules and no other differing key. That PEFT writes the module list
  in a per-process order is a hypothesis. An adapter is therefore identified by the sha of its weights, never by its config.
- **Next.** The 33 adapters, B0 and B1 each read the dev set once, under Amendment 7e's setup. Then the epoch choice runs once over the
  eleven runs. No reader has read a test sentence yet.

**Continued 26.12.2026: the dev reading and the epoch choice. Every run chooses epoch 3, and none collapsed.** Sources:
- the result: vi-mcp-sr `docs/RESULTS_qread3_stage5_DEV.md`, commit 5c996a60;
- `CHOICE.json`, sha d8aa0b37…, stored next to the result;
- the readings: in the kit repository under `results/qread3-s5-dev2-3060/`, commits 84a3b75 and 9c3c261;
- the governing texts: TASK-QREAD3-S5-DEV, and its addendum DEV2 at a26fa7e4.

The coordinator recounted the readings before the choice ran.

**The reading.** 35 readers each read the dev set once on the RTX 3060, with Amendment 7e's build `b12973-59b716523` and 4 slots:
- the 33 epoch adapters of the eleven runs, with the short prompt;
- B0 and B1, with stage 3's o0 head.

Every reader:
- read the blocks D.L10, D.L20 and D.L40 (87, 30 and 31 calls), one attempt each;
- exited with 0.

In total there are 5,180 answer rows (35 × 148). `SHA256SUMS` f179ae6b… checks 483/483. No test sentence was opened.

**The choice.** `control_s5.py choose` (b94287bc…) ran once, on the work host, on 26.12. from 11:18:35Z to 11:18:39Z. Its manifest
(eb064ff0…) pins each adapter by the GGUF sha from `adapters_dev.json` (5fc20c27…).
- The rule (prereg § "Reader and training"): the epoch with the most exact dev items wins; a tie takes the later epoch.
- "Collapsed" (F6) means the chosen adapter's per-sentence exact rate is below B1's.
- The numbers are under the lenient reading, from `CHOICE.json`.

| Run | Exact items e1 / e2 / e3 (of 19) | Sentences exact e1 / e2 / e3 (of 148) | Chosen | Chosen rate | Collapsed |
|---|---|---|---|---|---|
| Tq44 | 10 / 16 / 18 | 135 / 145 / 147 | 3 | 0.9932 | no |
| Tq45 | 15 / 16 / 18 | 138 / 145 / 147 | 3 | 0.9932 | no |
| Tq46 | 13 / 17 / 19 | 138 / 146 / 148 | 3 | 1.0 | no |
| Tq47 | 10 / 18 / 18 | 134 / 147 / 147 | 3 (tie) | 0.9932 | no |
| Tq48 | 14 / 18 / 18 | 141 / 146 / 147 | 3 (tie) | 0.9932 | no |
| Tw44 | 13 / 17 / 18 | 139 / 146 / 147 | 3 | 0.9932 | no |
| Tw45 | 13 / 16 / 18 | 140 / 145 / 147 | 3 | 0.9932 | no |
| Tw46 | 13 / 18 / 19 | 138 / 147 / 148 | 3 | 1.0 | no |
| Tn44 | 1 / 18 / 19 | 76 / 147 / 148 | 3 | 1.0 | no |
| Tn45 | 12 / 19 / 19 | 139 / 148 / 148 | 3 (tie) | 1.0 | no |
| Tn46 | 12 / 16 / 18 | 137 / 144 / 147 | 3 | 0.9932 | no |
| B0 (o0 head) | 2 | 107 | — | 0.723 | — |
| B1 (o0 head) | 12 | 137 | — | 0.9257 | — |

- No reader had a void attempt.
- Under the strict reading, the chosen adapters reach 17–19 exact items.

**What it shows (descriptive; it decides nothing about E1, E2 or the decision table, which are read on W5).**
- **The trained readers beat B1 on the dev set.** Each chosen 0.6B adapter is above the 1.7B B1: 18–19 against 12 of 19 items, and
  0.9932–1.0 against 0.9257 per sentence.
  - The two prompts differ by design (F6).
  - The dev set is the training writer's own held-out text, so this is not a test result.
- **The dev set is nearly saturated at epoch 3.** Seven runs miss one item and four miss none (Tq46, Tw46, Tn44, Tn45). The choice
  separates epochs, but it hardly separates runs.
- **Tn44's first epoch is the outlier,** with 1 of 19 items and 76 of 148 sentences. The other runs' first epochs reach 10–15 items.
  - By epoch 2, Tn44 has 18 items.
  - Why is not known. The hypothesis is the one the prereg gives for choosing by generation: the output form is learned late (Celikik et al.
    2610.10827 § 6).

**Deviations (named in the result).**
1. **The first dev run (kit f7f89d0) stopped at reader 1, and the GPU idled for 28.5 h.**
   - Its driver started the server through a captured pipe with no timeout, and the server inherited the pipe. That this inheritance was the
     mechanism is a hypothesis; it fits CPython bpo-26731.
   - The idle server held the GPU from 24.12. 09:57:16Z to 25.12. 14:28:56Z, against a granted 45–60 min. It was then stopped by hand.
   - 0 calls were made, and nothing was retried.
2. **Readers 1–3 were read under an approval that was later suspended.**
   - The rerun started on 25.12. at 14:33:23Z, before the coordinator's hold reached the 3060.
   - The coordinator decided that these readings count, once.
3. **The start path changed between reader 3 and reader 4.**
   - Readers 1–3: `Start-Process` with its output to a file and a 60 s timeout.
   - From reader 4: `Popen` with no pipe, plus a heartbeat and a watchdog (addendum DEV2 § D4–D5).
   - The server command, the checks and the reading did not change.
4. **The STATUS entry a550380 named the wrong sha for B1.** It gave the adapter table's sha. The data carry the pinned 061b54da…. The 3060
   corrected the entry in cab8aa9.

**Bounds.**
- One dev set: 19 items and 148 sentences.
- One build on one GPU. Every comparison with stage 4 crosses Amendment 7e § 7's change of binary, GPU and operating system. The choice
  does not: all 35 readers read on the same build.
- Whether the snapshot's README.md changes an adapter GGUF's metadata is untested. The adapter GGUF shas are host-specific and pinned where
  they were made.

**The recount of the choice.** The coordinator rebuilt the manifest from its own archive of the readings and ran the same frozen call
on the same six inputs. Its `CHOICE.json` was byte-identical to the author's (d8aa0b37…), and its own check confirmed every number above.

**Continued 26.12.2026: the W5 test texts, written and audited before any reading, and the leak finding.** Sources: DIARY_Z4
(vi-mcp-sr 5d6b252d) for the writing and the audit; Amendment 8 § 1 (frozen in vi-mcp-sr 6559a003; `leakcount_s5.py` f2328c1e…, output
`leak_full.json` 4b0006bf…; `leakprobe_s5.py`, `leakfeas_s5.py`) for the leak counts.
- **Writing.** The frozen writer wrote all 240 W5 worlds. 238 worlds took one attempt and 2 took two. A first launch failed on every
  call, because its paths ran through a symbolic link. No world was decided in it, and the coordinator booked it as attempt 1 of 3.
- **Audit.** The blind audit passed all 240.
  - All four auditors quoted W5 text in their reports, so 7 worlds reached the working session.
  - The coordinator's ruling: the primary analysis drops those 7 (233 worlds), and the secondary keeps all 240.
  - The 7 count in the budget of 16 excluded worlds per rung.
- **The leak finding, a deviation from the prereg's "Expected: 0".**
  - The frozen leak rule excludes a world if one of its sentences, with white space collapsed, equals a training sentence of any of the
    three kits. It excludes **230 of 240 worlds** (L10 80, L20 77, L40 73) and 833 of 2,626 sentences. Against each kit alone the
    leaked sentences are Tw 825, Tq 136 and Tn 180.
  - The counts point to the writer, which repeats its own phrasing across stages. Stage 4's sentences repeat stage 2–3 sentences for
    223 of 348 one-fact sentences, 551 of 1,842 two-fact and 50 of 532 three-fact.
  - Every rung therefore exceeds the bound of 16 excluded worlds. Both cells of every run are "not measurable", so **E2 of record cannot
    be decided**.
  - The coordinator recounted these numbers with its own code.
- **Amendment 8** chooses option (i). W5 is read as preregistered, and a descriptive layer compares leaked with non-leaked sentences per
  reader, beside B1. That layer decides nothing.
  - The rejected alternatives, by count (`leakfeas_s5.py`):
    - writer-side rejection on a new draw W6 would write only 24.6 / 9.1 / 7.5 % of worlds within five attempts (a *Schätzung* under an
      independence model), against the 80 % needed;
    - narrower leak rules all exceed the budget on at least two rungs. The narrowest, "three-fact sentences only", leaks 2 / 21 / 31
      worlds, within the budget on L10 only. Any change of the unit of exclusion after the count would also be a post-hoc rule.
  - The decontamination literature supports reporting a clean subset beside the full one: GPT-3 App. C, PaLM § 8 and Llama 2 App. A.6.
    For Amendment 8 their sections were read through a summarising fetch, not verbatim.

**Continued 26.12.2026: the W5 reading and its score.** Source: `RESULTS_qread3_stage5_W5.md` (vi-mcp-sr e265782d, file sha256
0ba1f10d…; output hashes in `RESULTS_qread3_stage5_W5.data.sha256`, 12 entries). Scores of record: `score_primary.json` a797a9b8…,
`score_full.json` d597dfbc…; descriptive layer `leakdesc.json` 4bf89254….
- **Reading.** 14 readers read 2,626 calls each, 36,764 in total, on the RTX 3060 with the pinned llama.cpp build b12973-59b716523 and
  4 slots. The readers were the eleven epoch-3 adapters (Tq44–48, Tw44–46, Tn44–46), F (Tq44's adapter without the grammar), B0
  (Qwen3-0.6B, no adapter) and B1 (Qwen3-1.7B, no adapter). Every reader ended with exit 0, read attempt 1 only and had 0 void attempts.
  The 13 W readers have identical item sets.
  - The GPU guard stopped the first session before B0, because another GPU program had started on the host.
  - B0 and B1 read in a later session, with the same pins and every check repeated (a named TASK deviation). An intermediate session
    aborted on a driver bug before any reader ran.
- **E2 of record cannot be decided.** Every cell is "not measurable", in the primary set (233 worlds) and the secondary set (240); their
  decisions of record are identical. The decision-table row is 9 for both arms: "training beats 1.7B; whether it reaches the bar cannot
  be decided on this draw".
- **E1 holds.** The test is exact McNemar against B1 on the 10 leak-free worlds (142 sentences), two-sided, with Holm over the eight runs.
  - Every trained run is "better": 8–10 exact worlds against B1's 0, p_holm 0.0156–0.0234. The strict reading reverses nothing.
  - Tq and Tw do not differ (paired by seed, p 1.0, 1.0 and 0.5).
  - The falsifier does not hold: two-fact sentences are 69/69 and one-fact 5/5 in every Tq run.
  - The coordinator recounted these numbers from the score files.
- **Reported beside the record, not recounted by the coordinator.** The control Tn, scored like the runs: Tn45 better (8/0, p_holm
  0.0234), Tn44 and Tn46 not (6/0 and 5/0, p_holm 0.0625). F reads 140 of the 142 sentences exactly, the same as with the grammar.
- **Descriptive layer (decides nothing).** Exact-sentence rate on the 833 sentences shared with a training kit, against the 1,793 others
  (full set, lenient; the strict reading differs by at most one sentence per reader):

  | Reader | shared | others |
  |---|---|---|
  | trained readers (Tq, Tw, Tn, F) | 0.999–1.000 | 0.966–1.000 |
  | B1 | 0.832 | 0.807 |
  | B0 | 0.588 | 0.485 |

  Shared strings are easier even for an untrained reader (gap 0.025 for B1, 0.104 for B0). For a trained reader the gap is 0.000–0.034,
  so having seen a string adds at most a few points beyond that. It does not explain the trained readers' near-ceiling rate on the 1,793
  sentences no kit contains. The comparison is observational: which sentences are shared was not randomised.
- **Deviations, named.**
  - Two sessions with readers, plus one aborted session.
  - Before scoring, the coordinator saw 18 answer strings that were not linked to any item. This was recorded; nothing was excluded.
  - The frozen descriptive script documents 12 arguments but requires 13. It was run unchanged with an inert placeholder.
- **Prediction.** "Tq every run better than B1: 70 %" came true. The E2 predictions cannot be scored.

**Next.** Open: the user decides between a new draw, with its own prereg first, and stopping (prereg row 9). No decision is recorded as of
31.12.2026.
- **A research note after the result** (DIARY_Z4, vi-mcp-sr 03bdbb49). A subagent read five primary sources word for word from the arXiv
  PDFs; the note's author did not re-read them. Magar & Schwartz 2022 (https://arxiv.org/abs/2203.08242) measure what seeing a test item
  does by random assignment to "seen" and "unseen". Jiang et al. 2024 (https://arxiv.org/abs/2401.06059, § 4.5) show that subsets which
  do not differ are weak evidence of no harm. GPT-3 App. C names false positives of any-n-gram overlap for examples under 8 words, which is
  the kind of rule W5 used.
- **A lesson for the design** (a proposal for the next study, not decided): plan the overlap handling in the prereg before the draw.
  - Write the test draw before training and filter the training kits against it, so the world-level leak rule expects 0 by construction.
  - Or randomise the exposure of part of the shared strings, to measure what seeing a string does.
  - A sentence-only, any-match rule mostly catches the writer's own stock phrasing; here it excluded 230 of 240 worlds. A rule on the pair
    (sentence, gold facts), or a share threshold per world, would separate "the reader saw this answer" from "the reader saw this wording".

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

**Result** (RESULT_Z18, vi-mcp-z18 13e896b8, verdict first committed in 47caad6a; scorer sha256 9854825c…). **FALSIFIED**: R1.7 beats neither bar. Primary and secondary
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

**Follow-up Z18b: the code rewrite that tests (ii)** (PREREG_Z18B, frozen in vi-mcp-z18 1b344e6e; Amendments 1 and 2, 1379aba0
and f4e4b011, both code-only and accepted before the steps they change; scored 14.12.2026).
- **Design.**
  - Items: 500 fresh ProntoQA items from the generator of [127] (v1, commit 066f73fc), with a new recorded seed and the spent
    contexts excluded by code.
  - Readers: the nine Z18 adapters, unchanged, for inference only.
  - Conditions, built by code from the same items:
    - U: the items as generated;
    - W: every "Xs are [not] Y" rewritten to "Every X is [not] Y";
    - A: the same sentences as "All Xs are [not] Y", a frequent frame in training (2,284 of 21,544 reader sentences, against 13
      for "Every") that keeps the plural.
  - Gate G1, before any GPU use, for W and for A:
    - meaning equal by the generator's own parser on all 8,670 sentence pairs;
    - 4,018 sentences rewritten, 0 unrewritable;
    - the clingo label on gold formulas equals gold on 500 of 500 items in each of U, W and A.
  - Decision on R1.7's median seed, chosen by Δ(W − U): "supported" needs Δ ≥ +20 points, exact McNemar p < 0.01 and a gain in
    all three seeds.
- **Result** (RESULT_Z18B; the coordinator and I scored byte-identically): **(ii) SUPPORTED**, as frozen. (ii) is supported in its
  core: the plural surface form is the main break. Its coverage wording above is not supported: the frequent "All" frame with
  invented plurals also fails (arm A).

| R1.7, 500 fresh items | U | W ("Every X is …") | A ("All Xs are …") |
|---|---|---|---|
| seed 1 (median) | 37 (7.4 %) | **344 (68.8 %)**, Δ +61.4, p 1.2 × 10⁻⁸⁹ | 32 (6.4 %), Δ −1.0 |
| seeds 2, 3 | 55, 48 | 413, 346 | 31, 27 |
| names agreeing on the 701 rewritten lines (median seed) | 0.29 (as "Xs are") | **0.94** | 0.24 |

- **The other arms.**
  - R0.6 moves the same way: seed 1 goes from 36 to 232.
  - The end-to-end control E1.7 does not move: Δ(W − U) is between −3.8 and −1.0 points. So the rewrite does not make the task
    easier in general; it makes the sentences readable for the per-sentence reader.
  - U on fresh items (7.4–11.0 %) matches the spent items (9.0 %).
- **What it changes.**
  - On ProntoQA the plural-subject form was the main break. With it removed by code, R1.7's formulas share one name per concept
    (0.94) and the chains connect.
  - Arm A does not gain, and the fixed reading of that cell is "invented-noun plural morphology". The frequent "All" frame does
    not carry invented plurals ("wumpuses" → `wumpuse`).
  - In this design, frame frequency is neither needed (W's rare frame works) nor enough (A's frequent frame fails). The bundle
    caveat under Bounds applies: W and A also differ in "is" against "are" and in the article.
  - **Hypothesis:** the readers have plural forms for real English nouns only.
- **Bounds.**
  - 68.8 % is on rewritten items, not on the ProntoQA test file and not a pipeline result on unaltered input. It is no claim that
    the bar of 64.40 % [122] is met.
  - The rewrite was chosen after looking at the spent items, and it fits one generator and one sentence form.
  - W and A differ in more than the noun suffix: "is" against "are", and the article. "Plural morphology" names that bundle.
  - (i) is not tested. ProverQA-hard and FOLIO, which broke earlier at the statement, are untouched.
  - The remaining 31 % of W errors are not analysed.
  - Both amendments fixed launch bugs, not rules:
    - Amendment 1: the generator call with `python -I` failed at import and generated nothing. The `-E -s` call is guarded by
      pinning every generator file before the call.
    - Amendment 2: the slot script passed three item files to a label mode that takes one. It failed before any model loaded.

**Follow-up Z18c: does the plural break carry over to ProverQA-hard and FOLIO?** (PREREG_Z18C, frozen in vi-mcp-z18 74b9f6f0;
addendum 1, 955b487f, accepted before step 0; addendum 2, 49f64439, exploratory and written after the result; RESULT_Z18C 7619ccf6;
CPU only, on the existing Z18 outputs; counted 15.12.2026.)
- **Design.**
  - Both benchmarks ship gold FOL per sentence. Each reader line is aligned to its gold line by exact text (ProverQA `nl2fol`,
    FOLIO `premises-FOL`). An item is eligible when every line has a parsed gold line and the gold formulas reproduce the label
    under the same clingo solver.
  - Every line is classified by code three ways:
    - failure class: structure against gold, naming against the item's majority name map, constant, unparsed, or clean;
    - surface form: fact, existential, or universal, the universal split into plural, singular or unmarked by the first
      be/have/do form;
    - rule shape of the gold formula.
  - **Line repair:** the broken lines of one class get the gold formula, written in the reader's own names, and clingo decides
    again. An item is "recovered" if it was wrong and becomes right.
  - The hypothesis, "the plural universal form is the main break", is falsified if its repair is not strictly ahead of every
    other surface class (F1), or if plural lines break no more often than singular ones (F2).
  - Decided on R1.7's median seed; the other five reader runs are reported beside.
- **Result** (RESULT_Z18C; the coordinator reran the code byte-identically and recounted the decision with its own code):
  **FALSIFIED on both benchmarks**, by F1, in all six reader runs. This holds for the frozen verb rule. A read-check of 40 sampled
  lines found that rule's grammatical number wrong on 5 of 16 universal lines; plurals with a lexical verb ("Vampires suck.")
  count as unmarked.

| R1.7 median seed | eligible | wrong, eligible | recovered: all lines | fact lines | plural universal | plural ∪ unmarked* | all universal* | plural vs singular break rate (Wilson 95 %) |
|---|---|---|---|---|---|---|---|---|
| ProverQA-hard | 487 / 500 | 333 | 304 | **104** | 2 | 3 | 4 | 0.65 [0.58, 0.71] vs 0.57 [0.53, 0.62] |
| FOLIO | 177 / 204 | 108 | 108 | **15** | 5 | 12 | 19 | 0.40 [0.34, 0.47] vs 0.50 [0.42, 0.58] |

\* Exploratory union repairs (addendum 2, post-result, decide nothing).

- **Reading of the unions.** The plural ∪ unmarked union stays below the fact repair on both benchmarks. So no plural-specific
  break appears under a looser number assignment either. On FOLIO all universal sentences together (19) recover more than the
  facts (15). That is a union of three classes against one, not a like-for-like comparison.
- **What breaks instead** (descriptive):
  - Measured: on ProverQA-hard, fact lines are the largest single recovery class (104 of 304). They are 7,749 of its 9,195
    eligible lines, and 55 % of them are broken.
  - **Hypothesis**, from the read-check, two kinds of fact error:
    - verb phrases split into a binary relation with an object constant ("Addilynn embraces challenges." →
      `embrace(addilynn, challenges)`), not consistently across lines;
    - "either … or" compounds with the wrong connective or negation.
  - On FOLIO the breaks are spread: 96 of 108 wrong items have broken lines in two or more surface forms, and no
    single-surface-class repair recovers more than 15 of them.
  - Inflection variants, the ProntoQA form, are few on both benchmarks (79 and 4 deviating name pairs).
  - By the same verb rule, plural universal sentences of real words are frequent in the reader's training (5,145, against 7,042
    singular).
- **What it changes.** The plural form does not explain the losses on the real-word benchmarks. Its break rate is not consistently
  above the singular rate: it is higher on ProverQA-hard (0.65 against 0.57, intervals overlapping) and lower on FOLIO (0.40
  against 0.50). The losses lie in fact lines (ProverQA-hard) and in mixed items (FOLIO).
  - **Hypothesis:** Z18b's break was the plural morphology of invented nouns, which these benchmarks lack.
  - The predicate-first design of [122] points at the ProverQA-hard error found here: there, the predicates of the whole problem
    are declared before any formula. This fits the parked inventory-conditioned reader (explanation (i)) and does not test it.
- **Bounds.**
  - These outputs were already looked at in Z18, so this is a diagnosis, not an independent test.
  - The structure classes count equivalent but differently shaped formulas, and gold looser than the sentence, against the reader.
  - FOLIO's gold list is not always aligned with its premises: 10 of 204 records have lists of different length (3 of them
    eligible), and one equal-length shift was seen, which code cannot detect. An audit of the FOLIO validation split reports that
    about 42.5 % of its entries contain incorrect FOL formalizations ("approximately 42.5%" in the abstract) and releases
    corrected ground truths [131]. Its FOLIO version was not checked against the v0.0 file used here (checked since, in
    follow-up C-b below: it is the Hugging Face version, and 13 of the 204 v0.0 rows align).

**Follow-up Z18 C-b: a gold-and-scorer check on the corrected FOLIO release.** (PREREG_Z18C2, frozen in vi-mcp-z18 547152ea after a
coordinator check; RESULT_Z18C2 2bbd79b4; CPU only, no model; counted 15.12.2026.)
- **Scope.** This checks gold formulas and our frozen scorer, not the reader: no reader output enters it, and **nothing here is a
  claim about R1.7 or R0.6.**
- **Why not a re-score of the Z18 reader.** The corrected release of [131] (repository [132] at commit bac88aa1) is built on the
  Hugging Face FOLIO validation split, whose premise text was revised. Of the 204 v0.0 rows used in Z18, 13 align (story
  sentences and conclusion equal after case folding, whitespace collapse, a stripped final period and splitting the old premises
  into sentences; 10 by exact string matching). With a floor of 30, re-scoring the frozen reader outputs could not decide anything,
  so it was not run. This answers the open question in the Z18c bounds above: the audit's FOLIO version is not the v0.0 file.
- **Design.**
  - 202 conclusions joined to their 73 stories, in two arms: original FOL and labels ("old"), corrected FOL and labels ("new").
  - Every formula goes through the frozen normaliser and solver of Z18 (bounded domain, no equality); 10 s per solver call, 120 s
    per item in its own process; two full passes for determinism.
  - The new stories come as one conjunction; they are split at every top-level ∧. The 6 conclusions whose label needs extra
    background knowledge (given only in the new arm) are excluded from the primary analyses (196 remain) and reported apart.
  - H1: our scorer agrees with the release's own Z3 labels on at least 95 % of the jointly decided corrected conclusions (point
    estimate decides). H2: "decided and equal to the label" is more frequent on the corrected than on the original gold (paired
    exact McNemar), with a frozen split of the gain into coverage (old gold not decided) and content (old gold decided and wrong).
- **Result** (the coordinator reran the code byte-identically and recounted with own code):

| | value | verdict |
|---|---|---|
| H1: new arm = Z3 label | 154 / 159 = 0.969, Wilson 95 % [0.929, 0.987]; jointly decided 159 / 196 | SUPPORTED (point estimate); the lower bound is below 0.95 |
| H1, original gold (descriptive) | 117 / 123 = 0.951 | — |
| H2: new vs old, = label | 154 / 196 against 105 / 196; discordant 58 : 9, p = 3.4 × 10⁻¹⁰ | SUPPORTED |
| H2 carrier | 42 from old undecided, 16 from old decided-and-wrong | **coverage**, not gold content |
| K1: split rule, uncorrected items | 31 items, 1 differing outcome | NOT label-preserving (frozen code) |

- **Reading.**
  - The margin of H1 is small: all 5 disagreements are ours Uncertain against a decided Z3 label (**hypothesis**: our bounded domain
    or the plural/name merge; not read).
  - H2 is mainly a coverage result: most of the gain comes from conclusions whose original gold our normaliser rejected (42), a
    smaller part from decided wrong labels that the corrected formulas set right (16). It is not read as a measure of gold noise.
  - K1, as frozen: its one disagreement is an original-gold normaliser failure (equality in story 292) against a decided corrected
    label, not two decided labels that differ; the 30 items decided in both arms all agree. The prereg's wording ("decided labels")
    and the frozen code (outcomes including failures) differ — a finding about our own prereg; the code's verdict stands.
  - 30 corrected conclusions stay undecided for our scorer (`unnormalized`; 24 of the 30 contain equality in one of their
    formulas — a presence count, not a cause analysis).
- **Exploratory, after the result** (not preregistered): 12 of the 128 conclusions flagged as uncorrected carry a different formula
  text in the release; 5 are equal after our normaliser (parentheses), 7 differ in substance or cannot be compared (one changes
  ¬(A ∧ B) into ¬A ∧ B). Story 292, also flagged uncorrected, changed as well. The release's definition of the flag (whether the new
  formula differs from the original) does not hold for these records. Why is not known; we did not ask the authors.
- **What it changes for the reader test on the release (C-c, planned inside the next GPU prereg).** The top-level ∧ split does not
  give one formula per sentence: 4 of the 15 uncorrected stories hold premises that are themselves conjunctions and over-split. A
  per-sentence reader comparison needs another alignment or whole-story scoring, and the 30 undecided conclusions cap what any
  reader can reach under this scorer.
- **Bounds.** The release is not the split Z18 used, so nothing transfers item by item. The Z3 labels are the authors' encoding,
  not run here; agreement is agreement of two tools. Our scorer is not a complete first-order prover. The exploratory part is post
  hoc. Licences as found and not resolved: the release's README states CC BY 4.0 for the curated data (no licence file); the FOLIO
  GitHub repository carries CC BY-SA 4.0; the Hugging Face card metadata states MIT. Nothing was redistributed.

**Follow-up Z18 A: can a code-only rewrite of the reader's formulas repair the ProverQA-hard breaks?** (development protocol written
and committed before any trial, vi-mcp-z18 95020daf; RESULT_Z18A 4cf0d995 with a clarification a310595d; CPU only, in-sample on
ProverQA-hard, R1.7 seed 3; counted 15.12.2026; the coordinator reran it byte-identically.)
- **Design.** The user approved a code-only normaliser tested on fresh ProverGen-style items. ProverGen writes its sentences with
  an LLM, so fresh items would need a model run. The coordinator replaced "fresh" with "held out from the design": develop on
  ProverQA-hard, then test once on ProverQA easy and medium, but only if the best rewrite gains at least 10 items net on
  ProverQA-hard without changing any gold label. Each rewrite is applied identically to the reader's lines and to the gold lines.
- **An error inventory by code first** (276 wrong items with gold, 5,119 line pairs): dropped arguments or modifiers in 244 items,
  a wrong constant in 209, a fact written as a universal in 196, ⊕ and ∨ swapped in 182, a dropped conjunct in 125, a verb phrase
  split into a relation with an object constant (the Z18c hypothesis) in 113. The classes co-occur: a wrong item carries on
  average 4.58 of them, and 222 of 276 carry four or more.
- **Prediction, written before the trials:** a rewrite that fixes one class will rarely make a whole item right, so no variant
  passes the gate.
- **Result** (base: 156 of 500 right; gold changes counted on the 487 eligible items):

| rewrite | targets | net items | gold labels changed |
|---|---|---|---|
| fold object into the predicate, stem (developed first) | decomposition | +1 | 0 |
| reduce predicate names to their head word | dropped modifiers, names | −5 | 74 |
| restore facts, snap near-identical constants | fact → universal, constants | 0 | 0 |
| both | all of these | −7 | 74 |

- **Reading.**
  - In-sample null: no rewrite gains a net item without breaking gold. The gate failed, so **there is no held-out test, by the
    frozen gate**; no easy or medium line was read or scored. The prediction held.
  - The head-word rewrite merges distinct gold predicates that share a head word: 74 gold labels change. These are false
    merges, which the gold control was there to catch.
  - The few items such a rewrite makes right are no evidence of better reading: their lines agree with gold no more often than
    those of the other decided items (0.316 against 0.357 for the head-word rewrite).
  - The base is right almost only on Uncertain (152 of 156); that its premise sets do not connect to the conclusion is a
    **hypothesis**, not counted.
  - **Hypothesis:** the lever is the reader, not a rewrite. Reading each sentence without the item's vocabulary (predicate names
    with their arity, and the constants) would produce dropped modifiers, invented constants and facts turned universal together.
    This is the parked inventory-conditioned reader (explanation (i)); Z18 A does not test it.
- **Bounds.** One run, one benchmark, all in-sample. The rewrites were chosen after a first look and after the inventory (both
  recorded). The inventory's classes are heuristics by code, not exclusive, and not checked against a human reading.

**Follow-up Z18 B: does a reader given the item's vocabulary read ProverQA-hard better?** (PREREG_Z18INV, frozen in vi-mcp-z18
30455d68; Amendment 1, 972f1469, accepted by the coordinator after the slot and before any output was read; RESULT_Z18INV 65289751.
RTX 3070, 17.12.2026, 9.6 h, every step exit 0, the Z18 image unchanged. The coordinator recounted the verdicts with its own code;
the mechanism checks are my count only.)
- **What B tests, and what it does not.** B tests explanation (i) of Z18 A in its **upper-bound form**. Every prompt carries the
  item's vocabulary: predicate names with arity, and constants, all taken from the item's **gold** FOL. The format is
  "Use only these predicates and constants. Predicates: … Constants: …".
  - No constrained decoding is used.
  - The recipe is otherwise Z18's R1.7: Qwen3-1.7B, LoRA r16, the same 21,544 sentences, three seeds. Batch 8 × 2 instead of 16 × 1.
  - **B is not a deployable reader.** The vocabulary leaks names and arities from gold, not structure.
- **Controls.**
  - **K:** retrained by the same recipe, but every training row and test item carries the vocabulary of another problem (a seeded
    derangement). Same prompt length, same training amount. B vs K is the clean comparison.
  - **B-shuf:** B's adapters, tested with K's shuffled vocabularies.
  - The Z18 baseline R1.7 with no vocabulary.
  - Decision (prereg §5): B must beat both K and the baseline, each by an exact one-sided McNemar test at α 0.05, as an
    intersection-union test.
- **Result, ProverQA-hard (500 of 500 items testable): SUPPORTED, stable over seeds.**

| arm | s1 | s2 | s3 | deciding (median seed) |
|---|---|---|---|---|
| B (own vocabulary) | 283 | 260 | 239 | **260 / 500 (52.0 %)** |
| K (another item's vocabulary, retrained; s2 and s3 lost 44 items each to OOM, see Corrections) | 151 | 147 | 145 | 147 (29.4 %) |
| Z18 baseline (no vocabulary) | 156 | 163 | 156 | 156 (31.2 %) |
| B-shuf (B's adapters, another item's vocabulary) | 33 | 48 | 6 | — |

  - B vs K: 125 items right only for B, against 12; p = 3.5 × 10⁻²⁵. K's numbers are lower bounds: on seeds 2 and 3, 44 items each
    were lost to OOM and scored wrong (see Corrections).
  - B vs the baseline: 115 against 11; p = 2.6 × 10⁻²³.
  - Every B seed beats both deciding runs.
  - B-shuf falls far below the baseline. On ProverQA-hard that is mostly because reader output was lost to OOM (302 of 452 wrong
    on seed 2; see Corrections), an infrastructure failure scored as wrong. On FOLIO it is not (12 of 145). How much of B-shuf's
    collapse is the model's own is therefore not known.
  - That B uses the vocabulary's content rather than its presence rests on K: retrained on shuffled vocabularies, 147 against
    260. B-shuf adds that B depends on a matching vocabulary.
  - The frozen red flag (B-shuf reaching half of B's gain) does not fire.
- **Mechanism** (descriptive, deciding runs).
  - **Right answers by gold label.** The baseline's 156 right answers were almost all "Uncertain" (152). B is right on 51 of 183
    "False" and 49 of 143 "True" items, against 3 and 1. The gain sits where a chain must connect, as the Z18 A hypothesis
    predicts.
  - **Lines equal to gold:** 0.784 for B against 0.081 for the baseline. This is partly by construction, since without the
    vocabulary gold names cannot be hit.
  - **Z18 A error classes** among the decided-wrong items (item share, 276 baseline vs 190 B):

    | class | baseline | B |
    |---|---|---|
    | dropped arguments or modifiers | 0.88 | 0.05 |
    | wrong constants | 0.76 | 0.04 |
    | facts written as universals | 0.71 | 0.05 |
    | dropped conjuncts | 0.45 | 0.02 |
    | ⊕/∨ swaps | 0.66 | **0.49** |

    The ⊕/∨ swap is now the dominant remaining error. A vocabulary does not carry connectives.
  - Off-vocabulary lines: B 0.049, B-shuf 0.565.
- **FOLIO v0.0** (secondary, 193 of 204 testable; never used to rescue the primary).
  - Deciding runs: B 137, K 68, baseline 73. McNemar: 76 vs 7 and 71 vs 7.
  - **Verdict by the frozen code: NOT TESTABLE.** The code applies the primary's floor of 400 testable items, and FOLIO has only
    204. The prereg's wording "the same table with FOLIO's numbers" is ambiguous here. The frozen reading stands and is not
    re-decided after the data.
- **Arm C-c** (descriptive). Z18's R1.7 read the corrected FOLIO release [131, 132]:
  - 70 of 159 right (0.440) on the conclusions decided on corrected gold, without the 2 background-knowledge items among them;
    81 of 202 overall (0.401).
  - FOLIO v0.0 gave 0.373. The decided-set difference (+0.068) lies outside the frozen 0.05 band; the all-items difference (+0.028)
    lies inside.
  - Version change and gold correction cannot be separated here.
- **Corrections, stated as such.**
  - The prereg's count of 581 reader calls for C-c was wrong. The correct count is 579 distinct texts: 378 story sentences +
    202 conclusions − 1 shared.
  - Amendment 1: the first scoring run crashed in the **baseline's** FOLIO m1 path (a gold formalisation exceeds the solver's
    limit of fresh constants). That one call is now guarded, and the excluded item is counted (`too_big`: 1).
  - One expectation written before the data was wrong: dropped conjuncts fell strongly, not "less".
  - **What this section first called "runaway generations" was lost output, not looping** (found 17.12.2026 in the Z18V post-hoc
    analysis; counted independently by the coordinator and by me; RESULT_Z18INV correction e2624c86).
    - When a single-item batch hit a CUDA out-of-memory error, the inference code wrote the row as `runaway` with no tokens and
      threw away what had been generated.
    - In this run every `runaway` row is such a row. Testable ProverQA-hard items lost this way: B 0; B-shuf 282 / 302 / 458; K 0 /
      44 / 44. On FOLIO: B-shuf 45 / 12 / 15, K 0 / 0 / 2.
    - The code retried an out-of-memory batch inside the exception handler. PyTorch's FAQ warns against this pattern because the
      exception keeps the failed batch's tensors alive [PyTorch FAQ, "My out of memory exception handler can't allocate memory",
      docs.pytorch.org/docs/2.15/notes/faq.html, read for PyTorch 2.15; the run used torch 2.7.1]. That this caused the losses here
      is the likely mechanism, not tested in this run.
    - The docker container itself was never OOM-killed, so the earlier "no OOM" referred to the container only.
    - B vs the baseline is unaffected: B lost nothing, and the baseline's deciding seed has no such rows. B vs K is affected
      through K's 44 lost items per seed. B vs K still holds in the worst case. In that case every lost K item is
      counted right, giving K 151 / 191 / 189, and the median rule re-picks seed 3. The result is 107 : 36, p = 1.1 × 10⁻⁹.
      - The coordinator recounted this with its own code.
      - It is a post-hoc robustness check, not a new test.
      - Every B seed stays above 189.
      - The gain over K is at least +14.2 points.
- **Reading and bounds.**
  - With an oracle vocabulary, the same 1.7B recipe goes from 31 % to 52 % on ProverQA-hard. A control of equal prompt length
    with the wrong vocabulary stays at the baseline.
  - This **supports explanation (i)**: the chains broke mainly because the lines of one item did not share names.
  - It is an **upper bound**. Whether a reader that writes the vocabulary itself closes the gap is the next, separate prereg (§6
    item 17).
  - One model size. ProverQA-hard stays out of domain for every arm.

**Follow-up Z18V (stage 1): can the model write the vocabulary itself?** (PREREG_Z18V rev 2, frozen 5bfac438, plus Amendment 1,
frozen 9cf216cb; RESULT_Z18V in vi-mcp-z18 a00830e5; verdict recounted by the coordinator with its own code on 19.12.2026, reusing
only the frozen solver.)
- **Design.**
  - V, a Qwen3-1.7B LoRA with the Z18 recipe and three seeds, writes each item's vocabulary from its sentences: predicate names with
    arity, and the constants.
  - W: the B reader of the same seed reads the item with V's vocabulary.
  - W-other, a sanity control: the same reader, given the vocabulary V wrote for another item.
  - B, K and the baseline are reused unchanged.
  - Hypothesis HV: W closes at least half of B's gap, i.e. W ≥ 208 of 500 on ProverQA-hard, and beats the baseline in an exact
    one-sided McNemar test at α 0.05.
- **The first run was NOT TESTABLE.** Its inference code retried a failed out-of-memory batch inside the exception handler, which
  the PyTorch FAQ warns against (above). It lost V's output for 272–313 of 500 items per seed.
  - Amendment 1 changed only the inference: recovery outside the handler, batch 8, a measured memory limit L\* = 37,928 tokens,
    and a gate. The gate gives NOT TESTABLE if more than 5 items per seed are lost to an out-of-memory error early in a generation
    ("infra"). A row that runs out of memory near L\* is a genuine runaway, counted wrong.
- **The rerun hit its deadline.** It ended at its HARD_END with one sanity-control file unfinished: W-other, seed 3.
  - The prereg contradicted itself on this case. The gate says W-other is "never gated", while the cost section says "a missing
    output makes the result NOT TESTABLE". This was the author's defect.
  - The coordinator ruled, blind and before the unseal, that the gate governs. It withdrew its own earlier "NOT TESTABLE" call
    (RESULT_Z18V §0).
- **Gate: TESTABLE.** 0 infra rows in any file. There were 52 out-of-memory rows at batch size 1: 37 in the counted files and 15
  in the cut W-other s3 file, which is used for no test. All reached 37,040–37,858 tokens, so all are genuine runaways.
- **HV: FALSIFIED** (ProverQA-hard, n = 500):

  | arm | s1 | s2 | s3 | deciding |
  |---|---|---|---|---|
  | W (V's vocabulary) | 145 | 135 | 103 | **135** (s2) |
  | W-other | 84 | 96 | missing | — |
  | B (gold vocabulary) | 283 | 260 | 239 | 260 (s2) |
  | baseline | 156 | 163 | 156 | 156 (s3) |

  - g = (135 − 156) / 104 = **−0.20**. W vs baseline: W alone right on 65 items, the baseline alone on 86, p = 0.96.
  - W is below the baseline on every seed.
  - The sanity control passes: W beats W-other 135 to 96 (100 : 61, p = 0.0013). So V's vocabularies are item-specific.
- **Where W fails (descriptive; my count).** The written vocabularies parse: 13–17 of 500 items unparsed. Constants match gold well
  (F1 0.84–0.88), and the arity signatures mostly match (F1 0.83–0.88). The predicate names rarely match gold (F1 0.26–0.30).
  - W's main failure is that the solver finds the translated premises contradictory: 171–183 items per seed, against 36 for B and
    8 for the baseline.
  - W is right on 58 True/False items, against the baseline's 4. On Uncertain items it is right on 77, against the baseline's 152.
  - **Interpretation (a hypothesis):** the self-written vocabulary makes the reader's theories prove things, but often
    contradictory things. Meanwhile the baseline's theories, which prove nothing, land on Uncertain by default.
  - This agrees in direction with [141], where a predicted predicate list scored below no list.
- **FOLIO (descriptive, no verdict):** W 109 against the baseline's 73 on the deciding seed (54 : 18). Three FOLIO sentences in V's
  training data are near duplicates of test sentences (token Jaccard ≥ 0.8, the coordinator's count). With FOLIO v0.0's known label
  errors, this is no evidence for HV.
- **Batch size changes greedy output (descriptive, post hoc; my count, not recounted).**
  - Only about 60 % of V's lines were identical between batch 64 (run 1) and batch 8 (run 2).
  - 14 out-of-memory cascades ended without a single-item failure. In each, a padded batch ran to 4,471–18,906 tokens in total
    (prompts of at most 467 tokens), while every member alone stopped after at most 196 new tokens. The stopping rule is per row and padding is left-sided, so this is not a
    stopping bug.
  - Common inference kernels are not batch-invariant, so even greedy output depends on the batch size [142]. That this explains our
    cases is a hypothesis.
  - Such cascades and the genuine runaways took 92.6 % of the 48-hour slot (160,138 of 172,915 s). The prereg's estimate of
    10–25 min per runaway was too low by a factor of about 2–5.
- **Reading.** On ProverQA-hard, this 1.7B recipe cannot replace the oracle vocabulary with one it writes itself. Explanation (i)
  stands as an upper bound only (§6 item 17).
- **Lesson.** The project's memory had held the exception-handler pitfall since 27.11.2026. The Z18 inference code was written later
  without looking it up.

**Follow-up Z18FB (step 2): does the inconsistency fallback beat the baseline on ProverQA medium?** (PREREG_Z18FB, frozen in
vi-mcp-z18 982146b3 and 41f1d89c, plus Amendment 1, 854b3f2a; RESULT_Z18FB in vi-mcp-z18 b9dc74d7. The verdict was recounted by the
coordinator with its own code on 21.12.2026, reusing only the frozen solver.)
- **Why.** After Z18V, an exploratory count on ProverQA-hard found a promising rule:
  - The rule: take W's answer, unless the solver finds W's theory inconsistent; then take the baseline's answer.
  - On hard it gave 197 / 186 / 152 against the baseline's 156.
  - That rule was **chosen after seeing the hard data**.
  - Z18FB froze it and tested it on a new difficulty level, ProverQA medium. That is 500 items with 3–5 steps. No Z18 model had read
    or trained on them: training overlap 0 exact and 0 near for B, K, R1.7 and V.
- **Scope.** This confirms a post-hoc rule on a new difficulty. It says **nothing about hard**; the hard numbers stay exploratory.
- **A scorer defect, before any verdict data.** The first gate run gave NOT TESTABLE.
  - Cause: the medium item ids are integers, and the gate compared them with string keys. Every vocabulary file looked partial,
    although each had 500 of 500 rows. The out-of-memory check also counted 0 by construction.
  - The synthetic test ids had been strings, so the tests missed it.
  - Amendment 1 changed one line (compare both as strings). The coordinator approved it after checking the keys and before any
    accuracy existed.
  - With the fix, the gate passed: 0 infrastructure items; 2 / 1 / 2 vocabulary rows were genuine runaways.
- **Verdict: SUPPORTED, stable over seeds** (n = 500; the baseline is R1.7, 193 / 195 / 199, deciding run 195):

  | seed | W alone | routed (inconsistent) | fallback | fallback-only : baseline-only | one-sided McNemar p |
  |---|---|---|---|---|---|
  | 1 | 270 | 42 | 283 | 115 : 27 | 2.0·10⁻¹⁴ |
  | **2 (deciding)** | 251 | 54 | **272** | **103 : 26** | **2.4·10⁻¹²** |
  | 3 | 240 | 63 | 263 | 98 : 30 | 6.5·10⁻¹⁰ |

  - The control W-other uses the vocabulary V wrote for another item, with the same routing. It stays below the baseline on every
    seed: 158 / 181 / 176. So the gain needs the item's own vocabulary; the routing alone does not carry it.
- **What carries the gain on medium (descriptive; my count, not recounted):**
  - **W alone already beats the baseline:** 251 against 195 on the deciding seed. The routing adds only 13 / 21 / 23 items.
  - On hard it was the other way round. W alone lost (135 against 156), and the routing carried the exploratory gain.
  - Only 8–13 % of W's theories are inconsistent on medium, against 34–37 % on hard. That the shorter chains and shorter vocabulary
    prompts cause this is a hypothesis.
  - **The baseline is close to a constant answer.** R1.7 is right almost only on Uncertain items: 188–190 of 199, and 5–9 of 301
    True/False items.
  - W is right on 94–112 True/False items, and on 30–44 fewer Uncertain items than the baseline.
- **The frozen comparator is below a constant answer.** Answering "Uncertain" to every item scores 199 (gold distribution
  recounted by the coordinator). That is above the deciding baseline run, 195.
  - SUPPORTED is therefore a verdict against the **preregistered comparator** only.
  - The fallback also beats the constant answer, 272 against 199. That is descriptive, **not the preregistered test**.
- **Against published numbers** (research after the result, RESEARCH_Z18FB in vi-mcp-z18; every cited cell re-read from the raw
  arXiv HTML tables on 21.12.2026, with table, row and column recorded there). These are percentages on ProverQA medium.
  - The comparator R1.7 (39.0) sits near a FOLIO-trained Gemma-2-2B translator (35.9 [145]).
  - W alone (50.2) is about the level of Mistral-7B chain of thought (51.0, 2-shot [143]).
  - The fallback (54.4) stays below the strongest small translator we found, Phi-3.5-mini SFT+KTO at 57.9 [145].
  - So the verdict holds against the preregistered comparator, **not against the published small-model state of the art.**
  - Qwen3-8B with its native thinking mode reaches 96.83 [146]. Our pipeline runs with thinking off, and [146]'s evaluation split
    was not identified, so that row is not comparable.
- **Is the routing rule new?**
  - Logic-LM falls back to chain of thought only when the program does not execute [94]. SatLM abstains on an unsatisfiable theory
    [144].
  - We found no method that routes an **inconsistent** theory to another method's answer. Whether the rule is new is a hypothesis
    from one search.
  - The collapse to Uncertain is known in direction. LINC predicts Uncertain far more often than chain of thought [95], and LogicPO
    names inconsistent predicate use [145]. We found no published per-label count of the collapse.
- **Cost.** 19.1 h on the RTX 3070; the prereg estimated 23–55 h.

**Follow-up Z18COT (step 3): does the fallback beat a same-size model that reasons in words?** (PREREG_Z18COT, frozen in
vi-mcp-z18 1fc351dc; RESULT_Z18COT in vi-mcp-z18 2537d1a8. Gate, verdict and every count below were recounted by the coordinator
with its own parser and its own McNemar test on 22.12.2026; it reused only the frozen fallback rebuild.)
- **Why.** Z18FB's comparator R1.7 sits below a constant answer. A fair comparator at the same size is needed.
- **The comparator C:** Qwen3-1.7B with thinking off, the ProverQA chain-of-thought prompt [143] and one fixed answer parser, on the
  same 500 medium items.
  - Two decodings: greedy, and the model card's non-thinking sampling (0.7 / 0.8 / 20 / 0) with three seeds.
  - No token cap. An answer that only ends by running out of GPU memory counts as wrong.
- **Verdict: FALSIFIED** (exact one-sided McNemar test, fallback better, n = 500):
  - fallback 272 against C-greedy 270, discordant 136 : 134, p 0.48;
  - fallback 272 against the median sampled run 274 (the sampled runs score 268 / 278 / 274), discordant 130 : 132, p 0.57.
  - The route does not beat plain chain of thought at this size. **No difference was detected:** two-sided p is 0.95 in both
    comparisons. This is not an equivalence test; n = 500 with about 265 discordant pairs cannot rule out a few points either way.
- **R1.7 was not a fair comparator.** C beats it clearly (exact two-sided McNemar test):
  - greedy 270 against 195, discordant 192 : 117, p 2.35·10⁻⁵;
  - sampled median 274 against 195, discordant 189 : 110, p 5.74·10⁻⁶.
  - So Z18FB's SUPPORTED stands only against a weak comparator.
- **Against published numbers.** C scores 53.6–55.6 % on medium, above Llama3.1-8B with the same prompt (46.60 [143]). It is close to
  the fallback's 54.4 % and still below Phi-3.5-mini SFT+KTO (57.9 [145]).
- **Hard, descriptive and partial.**
  - The 24-hour slot ended during C-greedy on hard, at 448 of 500 items. The three sampled hard runs did not start.
  - C-greedy hard: 183 of 500, with the 52 items that were not run counted as wrong. The baseline scores 156 and the constant
    "False" 183. Two-sided p against the baseline is 0.10, which is not significant.
  - 21 answers on hard and 9 on medium only ended by running out of memory. Those failing attempts took 14.6 of the 15.0 hours of
    the hard run.
- **The prereg's expectations failed in our disfavour.** It expected C at 35–50 % on medium and H-C SUPPORTED or NOT SHOWN.
- **Three disclosures** (RESULT_Z18COT §0):
  - the slot driver was written after the freeze; it is infrastructure only;
  - the logged generation config is the one before transformers 5.23.0 merges in the model's defaults. For greedy decoding, the
    merged sampling values are inactive;
  - the model revision is pinned only by the single cached snapshot.
- **Research after the result.** Canoğlu and Qara report the same pattern for hosted models on the ProverQA hard split [147]: "The
  raw proof-tree verdict is barely better than CoT (Figure 2); validation and gated repair supply most of the gain". Their gate keeps
  a decisive True/False verdict and lets the prover act only on Uncertain. That paper gives no model sizes.
- **Next (not run):** two routes that pass C's answers through were accepted for the next prereg's draft, to be tested on fresh
  items only, with conditions (sources read in full, post-hoc origin disclosed, one primary hypothesis, a time limit and a
  partial-run rule, the GPU only after a checked freeze):
  - W where its theory is consistent, else C;
  - C's True/False kept, with the route replacing only C's Uncertain or runaway answers.
  Both were proposed after this result.

**Follow-up Z18FT (step 4): does the fallback target matter, and can the route add to chain of thought, on fresh items?**
(PREREG_Z18FT, frozen in vi-mcp-z18 bc7bd306; one slot-driver fix after the freeze, D1, 8d54daa4, accepted before any step ran;
RESULT_Z18FT in vi-mcp-z18 4011a276 and 32234ac4. Both scores were rerun byte-identically by the coordinator on 23.12.2026, and
their tests, deciding seeds and paired counts recomputed with its own code; per-item correctness of the route comes from the
project's prover chain.)
- **Items F:** 500 three-option records drawn with a fixed seed from ProverQA's train file `provergen-5000.json` [143], which no Z18
  model trained on. F is the pool minus overlapping records: 31 records failed the format parse, and 117 that share a line with
  the dev items were removed before the draw. On F, 0 lines overlap any training file, dev item or prompt template. Gold True 200 /
  False 192 / Uncertain 108. The difficulty of F is unknown.
- **Rules**, each on the one deciding W seed:
  - R-B, the Z18FB rule: W, else R1.7 when W's theory is inconsistent;
  - R-U: W, else "Uncertain";
  - R-C: W, else C;
  - R-G: C's True/False answer; else W; else R1.7 when W is inconsistent; else C's own answer.
- **Primary H-T: SUPPORTED.** R-U is non-inferior to R-B at a margin of one point: 255 against 252, discordant 3 : 0. The one-sided
  95 % upper bound for p(R-B) − p(R-U), from Tango's score interval [148], is −0.0006 < 0.01 (Z 2.84, p 0.0022). On routed items
  R1.7 answers "Uncertain" or nothing in 76 of 77, 85 of 85 and 80 of 81 cases (W seeds 1, 2, 3). On F, the second reader can be replaced by the constant "Uncertain" without a measurable loss
  (non-inferior at one point).
- **Secondaries** (exact one-sided McNemar, both decodings of C must agree, Holm over the two):
  - **S-a, R-C beats C: FALSIFIED.** 283 against C-greedy 347 (65 : 129), 282 against the sampled median 344. The route's answers
    on the items it keeps are right 53–58 % of the time; C is far better.
  - **S-b, R-G beats C: SUPPORTED.** 361 against 347 and 358 against 344, discordant 16 : 2 in both, Holm-adjusted p 0.0013. Keeping
    C's decisive answers and asking the route only where C abstains gains 2.8 points. **This is the first preregistered gain of
    the route over a same-size chain-of-thought model in Z18.** It is small, it rests on 18 discordant items, and it holds on F
    only. R-G greedy beats C greedy on all three W seeds (357 / 361 / 350).
- **The prereg's secondary expectations failed.** It expected S-a NOT SHOWN with a small positive direction, and S-b FALSIFIED or
  NOT SHOWN. Both were built on D, where C scored 270 and its True/False answers were right about half the time (49.7 %). On F, C
  scores 341–349, and its True/False answers are as precise as its Uncertain ones (69.6 % against 70.1 %, greedy). This is a
  description, not a tested explanation.
- **Cost:** the route took 16.1 h on the RTX 3070 (expected 7.5–8.5 h; the vocabulary writer V alone took 12.0 h), C 8.1 h for four
  runs. Every out-of-memory row in both slots was a long generation, none an infrastructure failure.
- **Against published work** (PDFs hashed, quotes checked against their text): Logic-LM falls back to chain of thought on
  un-executable forms [94]; R-C moves that fallback to inconsistent theories and loses at 1.7B. Canoğlu and Qara keep a decisive
  LLM verdict and let the prover act on Uncertain [147]; R-G keeps C's decisive verdict the same way, at 1.7B. LINC reports with
  GPT-4 on FOLIO that the solver's True/False answers are more precise than chain of thought's (93 % against 81 %) [95]; at 1.7B on
  F the order is reversed. That comparison crosses models, data and definitions; it is no test. Selection between chain of thought
  and a program route by disagreement and an extra LLM call [149], or by verification [150], is published; selection by C's own
  abstention needs neither. No logic-solver paper using exactly that gate was found, in a search that was not systematic.
- **Next (not run, each needs a prereg and fresh items, because F is now used):** a lazy R-G that runs the route only on C's
  non-decisive items (about 80 % less per-item route compute, a Schätzung); the route's branch by majority over the three W seeds
  (LINC's K-way vote [95]); R-U instead of R-B inside R-G.

**Bounds.**
- This recipe, these models, this run: LoRA r16, three seeds, Qwen3-1.7B and -0.6B, the 4B's two training sources, one solver
  encoding (a finite-model check over the named constants plus fresh ones, not full first-order entailment).
- The comparison is with reported numbers of another pipeline (Prover9, silver training targets, whole-problem translation).
- Batch splits after an out-of-memory error were not logged; only rows that failed at batch size 1 are visible.
- The name analysis is exploratory and covers 20 items of one run; its categories were fixed before, its rules after the look.

### 5.51 Reader chain gate G1 — stage 4's clause split in front of the 4B reader (pre-registered; scored 26.12.2026)

**Question.** The user asked for a standard reader chain: split into clauses, read one sentence per call with Qwen3-4B, then clingo. Version
1.0 was set to stage 3's chain A: untrained Qwen3-4B, one call per sentence, clingo on the facts (§5.47). The clause split had been tested
only in front of the 1.7B (§5.48). Does it help the 4B? The answer decides whether the split enters version 1.0. Nothing is trained.

**Design** (PREREG_reader_chain_G1, frozen at f6ea8c65 and approved by the coordinator before any answer existed).
- **Material:** stage 4's frozen calls (11,396; sha256 f1706d72…) on its 240 new worlds by OpenAI's writer. The 4B had never read them.
  - All 240 passed the audit and decide.
  - Stage 3's W texts are replayed and decide nothing.
- **Arms:** stage 3's 4B call (temperature 0, thinking off, grammar, five examples).
  - S is one call per sentence.
  - P is one call per piece of the frozen splitter.
- **Gate R3, before any count:** 40 of stage 3's S calls must come back byte-identical to the stored stage-3 4B answers. Otherwise nothing is
  counted.
- **Decision:** the split enters version 1.0 only if, under both the lenient and the strict reading:
  - P is better by an exact one-sided McNemar at α 0.05, with more items exact only with P than only with S;
  - P is not harmful (stage 3's rule: sentences right→wrong against wrong→right).
  - In every other case, including readings that disagree, it stays out.
- **Baselines**, committed before the prereg: the best constant verdict (1 of 240) and the empty reading (0 of 240). The prereg names both as
  nearly vacuous; S is the comparator.
- **The one named deviation from stage 4:** the scorer reads stage 3's 4B S files in place of the 1.7B ones.
  - It was validated on stage 4's spent 1.7B run, where it gave a byte-identical score (8a1c4a02…).

**Run.** RTX 3070, 26.12.2026 12:18:57–14:42:52Z (2.40 h). Image and GGUF matched their pins, and the server read back stage 3's 4B values.
- Every block was complete at its first attempt; 11,382 of 11,382 answers have finish=stop.
- R3 gave 40/40 byte-identical, so the gate passed.
- The server log was saved before the container was removed: 0 error lines.
- The pilot projected the end too early by 18 min. The addendum's estimate (about 2.4 h) held.

**Result** (RESULTS_reader_chain_G1; the author scored first, G1.json d8153097…; the coordinator's rerun is byte-identical, and the
coordinator recounted independently). **The split harms the 4B, so it stays out of version 1.0.**

| Reading | S exact | P exact | S only | P only | one-sided p | sentences right→wrong / wrong→right |
|---|---|---|---|---|---|---|
| lenient | **226** | 214 | 20 | 8 | 0.994 | 24 / 9 |
| strict | **226** | 202 | 31 | 7 | 0.99999 | 38 / 9 |

- **S reads both W cells on the fresh draw:** 155/160 (bar 136) and 71/80 (bar 68), 0.995 per sentence. This repeats stage 3's 4B result (157/159,
  71/79) on new worlds.
- **P misses L40:** 66/80.
- **P adds facts:** 30 against 12, while it leaves out as many as S (15 and 15).
- P also writes 14 duplicate atoms within a sentence's line, which cost it 12 items under the strict reading.
- **Stage 4's falsifier 2 is reversed for the 4B:** on the 1,815 fully split sentences, P has 1,796 exact against S's 1,811.
- **Replay on stage 3's texts:** the same picture, P 211 against S 228 of 238.
- **Right verdicts with clingo:** S 236, P 229 of 240.
- **Cost:** a split reader needs 1.86 times the calls.

**What it changes.**
- **The clause split depends on the reader** (F26). The same frozen splitter on the same 240 worlds:
  - helps the 1.7B: 109 against 71, discordant 48 against 10 (§5.48);
  - harms the 4B: 214 against 226, discordant 8 against 20.
- **Hypothesis, not tested:**
  - The 4B already reads this writer's whole sentences almost perfectly.
  - The built wording of the pieces carries less context, and the 4B fills it with facts that are not there.
  - Gunjal and Durrett argue for claim decomposition in fact verification that atomic propositions "may lack context to interpret correctly"
    [151]. That is about verification, not a reader, so it is a parallel only.
- **Version 1.0 of the reader chain is the 4B reading one numbered sentence per call, with clingo deriving.** Sentence splitting is its input
  format; clause splitting was measured and left out.

**Bounds.**
- The same writer, splitter and closed format as §5.48.
- One run, Q8_0, temperature 0.
- The audit is Claude's.
- It says nothing about a splitter written for the 4B, or about a trained reader.

## 6 Open points

1. **Reading unseen phrasings** — solved for this seed's test phrasings by run 19 (§5.11), **not solved** at 0.6B for wordings by independent writers (C8
   in §5.39, N in §5.41, I5 in §5.42). A larger model reads C8's sets untrained (§5.44), also with two or three facts per sentence (§5.45) and on fresh text by another model family up to about 40 facts (§5.46); an untrained Qwen3-4B does too when it reads one sentence per call (§5.47), an untrained Qwen3-1.7B not even with a mechanical clause split (§5.48), and the same split harms the 4B (§5.51); on I5's free wording it reaches its gate on the count only. Text without numbered sentences and verbatim names, and human-written text, are open. Still open: the held-out phrasings come from
   one generator; a set written by a third generator family (generated, not yet used) and 50–100 human-written sentences must confirm
   it, together with the minimal-pair set (30 sentences whose type flips with one cue word) that run 19 and 20 are measured on.
2. **Pressure** must be measured separately from reading: a pressure set with *training* phrasings is needed, so the two failures can
   be told apart. Training follows the filtered multi-challenger recipe (only worlds the model already solves; hold vs. update on a real
   new fact) [27, 28].
3. **The whole seed in prose** (17/46 in run 19): generate block by block and concatenate at inference — length generalization is bounded
   by the lengths seen in training, and decomposition into parts is the measured remedy [48]; P6's head/body confusion needs more rows
   with several rules on neighbouring bodies.
4. **GRPO done properly**: on the AMD host (memory), eight samples, LoRA learning rate about 5e-5, only prompts the model solves sometimes
   (dynamic sampling), checkpoints evaluated every 50 steps, pass@k of the SFT model measured first as an empirical reference [24, 25,
   29]. [24] treats pass@k as "a proxy for upper-bound performance" under its conditions, so a finite pass@8 is not a mathematical
   ceiling.
5. **Error-targeted self-training** before more RL: solver traces for the worlds the model gets wrong, plus trace-verified own samples,
   2–3 rounds, fresh worlds each round [30, 31, 32].
6. **Evaluation**: ≥ 1,000 fresh worlds per set, pass@1 and pass@k, trace-level correctness (right verdict from wrong facts counted as
   wrong), several training seeds per configuration.
7. **Model size**: 1.7B beats 0.6B on the same kit (run 18b: +37/−5 worlds), but not where the data is missing: on kit 20 the 1.7B model reads non-assertions no better than 0.6B (unknown 3/9, 2/25), while 0.6B with contrast twins reaches 8/9, 16/25 (run 20b vs 23: +19/−2) — the negation literature finds the same: scale alone does not fix negation, often worsens it [50, 51]; next the best 0.6B recipe on 1.7B, and a learning-rate sweep for 1.7B (1e-4 to 3e-4; the expected optimum is 0.6–0.95× of the 0.6B rate [33]); the 1.7B arm
   on the same host as its 0.6B control.
8. **The newer seed**: `kollektiv` 1.3.0 (P8–P13: origins not votes, hearsay, camps, untestable, extraordinary claims, withdrawn) is not
   trained in the research runs. All runs here use 1.2.0 so that they stay comparable, except the product-kit runs 13 and 13R
   (1.3.0, §5.28, §5.31; corrected 29.11.2026).
9. **Into the product** (the largest open point, 18.11.2026): the recipe that meets the targets — facts first with numbered sentences and
   an unknown class, count trace, value check, duty trace, statement line, contrast twins, the language forms, worlds of 1–10 statements
   with the short ones at full volume — lives in a chain of experiment builders (kit 31 is built from kits 30a, 27c, 26, 20 and two
   trace modules); `vi-mcp finetune kit --philosophy` writes none of it yet. Until it does, nobody but this project can reproduce the
   numbers above.
10. **Duties** (§5.14): done by run 20's duty trace (§5.16); its value step needs a value line naming the closed condition (run 22); then GRPO v3 with a graded reward — F2 of the fact list (an omission costs more than an
   extra fact) plus the verdict reward plus an exact-set bonus — because an exact-set or verdict-only reward leaves most groups without
   gradient at pass@8 = 9/40 [24, 49].

11. **Run 31 and 31h9** (§5.19, §5.21): skip rate of the conditional trace lines in short worlds ≤ run 27's 7 %, judge_more back to
    ≥ 158/160, P6 in prose and the same-body diagnostic ≥ 39/40 — read against run 30cg's seed noise, not item by item.
12. **The trace lines a fact creates** (§5.19–5.20): the source line cannot be made unconditional (one line per source fact); whether the
    replay alone stops its skips is measured separately in run 31.
13. **P7 under renaming** (§5.27, §5.30): plain renaming (run 34) and near-synonym renaming (run 35) both leave P7 at 5/8. The next lever
    is counterfactual binding, where a seed name is bound to a different rule in the prompt. A second seed of run 35 and a test of the
    pressure-facts drop (29 → 23) come before kit35 is used as a base for further runs. The drop was diagnosed on 25.11.2026 (§5.34): one
    held-out phrasing read as `author` in self-supporting worlds, 12:1 over all sets. Step 0 (§5.34 follow-up) settled the first
    question: seed 43 has 110/110, so the error was not reproduced with another training seed (on another GPU). This does
    not show that kit35 has no effect on it; the precondition named here for using kit35 as a base is met
    (pressure facts 28/30 with seed 43). Open: P7
    under renaming (kit36 group B).
14. **Knowledge outside the weights** (§5.33): settled for this project — facts come from retrieval. Open only where no prompt context
    is possible; there the store's forgetting and provenance would matter, and its provenance readout and edit preview are not yet in
    `vi_mcp/knn_lm.py`. A symbolic provenance check of free-text answers is not built (I4M, §5.33).
15. **The locked evaluation** (§5.38) is scored, and it leaves three things open. The post-hoc follow-up C1–C3 (§5.38, exploratory)
    narrows the first two:
    - why seed 45 reads the literal prose worse (87/160 exact facts). All its literal errors read the unseen verb "opposes" as
      support; that the cause is the unseen verb is a hypothesis;
    - why the ledger family F2 breaks three seeds. Omissions grow with the facts per sentence, and the construction matters
      beyond the count;
    - whether the Facts block's unfaithfulness on H can be trained away (candidate 6, counterfactual-block rows: seed-dependent, §5.39).

    F6 did not become a pre-registered result. A scorer that refuses to run without its solver is on RESULTS_kit40's open list.
16. **The follow-up candidates** (§5.39) are all scored, except C9, which was dropped on 06.12.2026. Open:
    - C11, a kit in which "against" no longer predicts the polarity, stays a draft. Since §5.44 it would only serve a small reader as a goal in itself.
    - Whether an improvement of the recipe can be told from run scatter at all with three runs per arm (§5.41).
    - Whether a seed-selection rule can catch a seed like s45: C8 could not test it, because every seed failed its blind set.
    - The two review findings on the masked-prefix runtime change (an ignored prefix on an empty turn, a wrong reason name) are
      **parked** (coordinator, 06.12.2026). They are recorded as an open item in the VI and get fixed when a kit needs masked
      prefixes again. Neither can occur in C6's rows.
    - The first kit that trains the reader only, kit 42, is scored and seed-dependent (§5.40). Content and amount of training are not
      separated.
17. **Shared names for a per-sentence reader** (§5.50) — two candidates, which separate its explanations (i) and (ii):
   an inventory-conditioned reader (the predicate list of the whole problem first, then each sentence with that list in the prompt
   and the names enforced by constrained decoding) tests (i); a code-only rewrite of "Xs are Y" to "Every X is Y" before reading
   tests (ii). Any ProntoQA test needs freshly generated items. **(ii) is tested** (§5.50, follow-up Z18b: 37 → 344 of 500 fresh
   items): supported in its core, since the plural surface form is the main break; its coverage wording is not supported, since the
   frequent "All Xs are" frame with invented plurals also fails. The earlier breaks on ProverQA-hard and FOLIO are **analysed**
   (§5.50, follow-up Z18c, by code on the existing outputs): the plural universal form is not their main break; on ProverQA-hard
   the fact lines are the largest single recovery class (104 of 304), on FOLIO the breaks are spread over mixed items. **(i) is
   tested in its upper-bound form** (§5.50, follow-up Z18 B, an oracle vocabulary from gold, no constrained decoding): SUPPORTED
   on ProverQA-hard, 156 → 260 of 500, with a retrained shuffled-vocabulary control at 147. **A vocabulary the model writes itself
   is FALSIFIED** (§5.50, follow-up Z18V: 135 against the baseline's 156; it makes the theories contradictory rather than empty).
   **A routing rule chosen post hoc on hard is confirmed on ProverQA medium** (§5.50, follow-up Z18FB): falling back to the baseline
   when the written theory is inconsistent gives 272 against 195, SUPPORTED against the preregistered comparator. That comparator
   is below a constant "Uncertain" (199); beating 199 is descriptive only. On medium, W alone already beats the comparator; the
   result says nothing about hard. **The route does not beat a same-size chain-of-thought model** (§5.50, follow-up Z18COT):
   Qwen3-1.7B with chain of thought scores 270 / 274 against the fallback's 272 on medium, so H-C is FALSIFIED (no difference
   detected, two-sided p 0.95; not an equivalence test); it beats R1.7
   (two-sided p ≤ 2.35·10⁻⁵). **Open:** constrained decoding against a written inventory, and a writer trained toward the names that give consistent theories
   rather than toward gold names. The ⊕/∨ swap, now B's dominant error, is a separate question.

## 7 Threats to validity

**Mostly one training seed per configuration.** All comparisons are paired over items of a single run per arm; the systematic shift of a
whole run from the training seed is not in the p-values. LoRA fine-tuning shows seed standard deviations of about 0.1–5 points on
classification tasks [34, 35] (BERT full fine-tuning up to 6–7 points [36]); no study reports it for a sub-1B decoder with exact match
on generated output, so 1–5 points is an estimate. With one seed per arm, the paired effects of +25 points (run 15 vs 12) and +22.5
points (runs 13 and 16 vs 12) stay significant up to a seed SD of about 3–5 points (estimate, normal approximation).

*Added 08.12.2026:* on other sets the SD between runs is larger: 11 points for literal verdicts (kit 40), and 6 and 14 points for exact fact
lists on N (kit35 recipe and R, §5.41). Whether it is that large on the sets of runs 12–16 is not measured, so this argument no longer
carries those effects.

Correction 29.11.2026: this paragraph announced three seeds per arm and at least 160 items per set for all later comparisons. That
protocol was not followed. The later main results have one seed per arm, with second seeds for:
- run 22 (seed 43);
- run 30a (30cg);
- run 34 (p67ablate only);
- run 35 (90 items, §4a).

The statement "at 3 seeds × 160 items only effects of about 11–16 points are detectable" is withdrawn: its variance assumptions and
power target were not recorded.

Measured since: two seeds of run 22 differ by +5/−5 pooled worlds; the same kit and seed on two GPUs (run 23, RTX 3070 and RTX 3060)
differ by +4/−2 in one set and not at all in the others — hardware adds little (*08.12.2026: one pair, on sets near their ceiling; on harder sets
two trainings on one card already differ far more, §5.41*). But out of distribution two runs can differ in *what*
they get wrong (§5.20, [52]); a single pair of runs is no evidence for a small format effect.

Measured by kit 40 (§5.38, five training seeds of the final recipe, 160 worlds each):
- Literal world_exact ranges over 119–159, a mean of 146.8 with an SD of 17.7 worlds (11 points).
- On the new sentence families it ranges over 127–148, SD 8.7.
- One seed of five falls far below the others. The 1–5-point estimate above is therefore too small for this recipe out of the
  package's own sets, and single-seed results in §4a and §5 carry at least this spread.
- Hardware is confounded with seed there: two seeds trained on RTX 3070s, three on the RTX 3060.

Measured by C6 (§5.39): the same seed, data, recipe and GPU do not give the same adapter. The sft stage retrained for C6 differs
byte for byte from the control's in seeds 44 and 45. A comparison of two training runs "with the same seed" therefore still contains
run-to-run variation. *08.12.2026: it can be very large.* R, kit 42's recipe, trained twice with seed 44 on one card, reads 40 and 85 of 160 fact
lists exactly on N; the kit35 recipe, 82 and 81 (§5.40, §5.41).

One policy package (`kollektiv` 1.2.0) and one model family; mostly one training seed per configuration (above); the round trip of runs 8–15 was done by the author,
who knows the seed (mitigated by counterfactual programs and literal translation rules, not removed); runs 12 and 16 ran on different
hosts (both fp32); the held-out phrasings were written by one generator. Literature effect sizes come from other tasks and larger models
and are cited as direction, not as prediction.

## References

1. Kirichenko, Ibrahim, Chaudhuri, Bell. AbstentionBench: Reasoning LLMs Fail on Unanswerable Questions (2025). https://arxiv.org/abs/2506.09038
2. Allen-Zhu, Li. Physics of Language Models, Part 3.1: Knowledge Storage and Extraction (2023). https://arxiv.org/abs/2309.14316
3. Yang et al. Synthetic Continued Pretraining (EntiGraph) (2024). https://arxiv.org/abs/2409.07431
4. Gekhman et al. Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations? (2024). https://arxiv.org/abs/2405.05904
5. Anil et al. Exploring Length Generalization in Large Language Models (2022). https://arxiv.org/abs/2207.04901
6. Arora et al. Why Exposure Bias Matters (2022). https://arxiv.org/abs/2204.01171
7. Bao, Mensfelt, Witbrock, Stathis. Not What You Meant: Can LLMs Follow a Specified Negation Semantics? (NAF-Bench, 2026). https://arxiv.org/abs/2609.27517
8. Thatikonda et al. Strategies for Improving NL-to-FOL Translation with LLMs (2024). https://arxiv.org/abs/2409.16461
9. Tafjord et al. ProofWriter (2021). https://arxiv.org/abs/2012.13048
10. Creswell et al. Selection-Inference (2022). https://arxiv.org/abs/2205.09712
11. Zhang et al. Counting Ability of LLMs and Impact of Tokenization (2024). https://arxiv.org/abs/2410.19730
12. Lee et al. Teaching Arithmetic to Small Transformers (2023). https://arxiv.org/abs/2307.03381
13. Nye et al. Show Your Work: Scratchpads (2021). https://arxiv.org/abs/2112.00114
14. Berglund et al. The Reversal Curse (2023). https://arxiv.org/abs/2309.12288
15. Golovneva et al. Reverse Training to Nurse the Reversal Curse (2024). https://arxiv.org/abs/2403.13799
16. Guan et al. Deliberative Alignment (2024). https://arxiv.org/abs/2412.16339
17. Clark, Tafjord, Richardson. Transformers as Soft Reasoners over Language (RuleTaker) (IJCAI 2020). https://arxiv.org/abs/2002.05867 *(IJCAI-20 full text read 25.11.2026, https://www.ijcai.org/proceedings/2020/0537.pdf; the numbers of Tables 1, 4 and 5 are taken from the running text, because the tables are images)*
18. Li et al. CodeS: Towards Building Open-source Language Models for Text-to-SQL (2024). https://arxiv.org/abs/2402.16347
19. Chang et al. Dr.Spider (2023). https://arxiv.org/abs/2301.08881
20. Saparina, Lapata. Improving Generalization in Semantic Parsing by Increasing Natural Language Variation (2024). https://arxiv.org/abs/2402.08666
21. Larson et al. Iterative Feature Mining for Constraint-Based Data Collection to Increase Data Diversity and Model Robustness (EMNLP 2020). https://aclanthology.org/2020.emnlp-main.650
22. Yin, Wieting, Sil, Neubig. On The Ingredients of an Effective Zero-shot Semantic Parser (ACL 2022). https://arxiv.org/abs/2110.08381
23. Xu et al. AutoQA (2020). https://arxiv.org/abs/2010.04806
24. Yue et al. Does Reinforcement Learning Really Incentivize Reasoning Capacity beyond the Base Model? (2025). https://arxiv.org/abs/2504.13837
25. Chaudhry. Is it RL or Data? A Controlled Comparison of GRPO and Rejection-Sampling Fine-Tuning (2026). https://arxiv.org/abs/2610.25812
26. Wei et al. TruthRL: Incentivizing Truthful LLMs via Reinforcement Learning (2025). https://arxiv.org/abs/2509.25760
27. Wei et al. Simple Synthetic Data Reduces Sycophancy in Large Language Models (2023). https://arxiv.org/abs/2308.03958
28. Laban et al. Are You Sure? Challenging LLMs Leads to Performance Drops in the FlipFlop Experiment (2023). https://arxiv.org/abs/2311.08596
29. Yu et al. DAPO (2025). https://arxiv.org/abs/2503.14476
30. Havrilla et al. Teaching Large Language Models to Reason with Reinforcement Learning (2024). https://arxiv.org/abs/2403.04642
31. Ma et al. Learning What Reinforcement Learning Can't: Interleaved Online Fine-Tuning for Hardest Questions (ReLIFT, ICLR 2026). https://arxiv.org/abs/2506.07527
32. Lee et al. LLM2LLM (2024). https://arxiv.org/abs/2403.15042
33. Thinking Machines Lab. LoRA Without Regret (2025). https://thinkingmachines.ai/blog/lora/ ; exponents in tinker-cookbook `hyperparam_utils.py`
34. Bui, Savova, Wang. Assessing the Macro and Micro Effects of Random Seeds on Fine-Tuning Large Language Models (IJCNLP 2025). https://arxiv.org/abs/2503.07329
35. Bouthillier et al. Accounting for Variance in Machine Learning Benchmarks (2021). https://arxiv.org/abs/2103.03098
36. Dodge et al. Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping (2020). https://arxiv.org/abs/2002.06305
37. Wang et al. Self-Consistency Improves Chain of Thought Reasoning in Language Models (2022). https://arxiv.org/abs/2203.11171
38. Geng, Josifoski, Peyrard, West. Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning (EMNLP 2023). https://arxiv.org/abs/2305.13971
39. Shin et al. Constrained Language Models Yield Few-Shot Semantic Parsers (2021). https://arxiv.org/abs/2104.08768
40. Scholak, Schucher, Bahdanau. PICARD (EMNLP 2021). https://arxiv.org/abs/2109.05093
41. Ding et al. Rethinking Negative Instances for Generative Named Entity Recognition (GNER, 2024). https://arxiv.org/abs/2402.16602
42. Paolini et al. Structured Prediction as Translation between Augmented Natural Languages (TANL, 2021). https://arxiv.org/abs/2101.05779
43. Tu et al. Modeling Coverage for Neural Machine Translation (2016). https://arxiv.org/abs/1601.04811
44. Zhou et al. UniversalNER (2023). https://arxiv.org/abs/2308.03279
45. Sainz et al. GoLLIE: Annotation Guidelines improve Zero-Shot Information-Extraction (2023). https://arxiv.org/abs/2310.03668
46. Zhou et al. What Algorithms can Transformers Learn? (RASP-L, index hints, 2023). https://arxiv.org/abs/2310.16028
47. Allen-Zhu, Li. Physics of Language Models, Part 3.3: Knowledge Capacity Scaling Laws (2024). https://arxiv.org/abs/2404.05405
48. Bai et al. LongWriter (2024). https://arxiv.org/abs/2408.07055
49. Liu et al. ProUIE (2026). https://arxiv.org/abs/2604.10633
50. Truong, Baldwin, Verspoor, Cohn. Language models are not naysayers: an analysis of language models on negation benchmarks (*SEM 2023). https://arxiv.org/abs/2306.08189
51. McKenzie et al. Inverse Scaling: When Bigger Isn't Better (TMLR 2023; NeQA task). https://arxiv.org/abs/2306.09479
*References 52–56 (added 18.11.2026) were checked at abstract level through a web search, not read in full; the numbers quoted from
them are the abstracts' own. Reference 54's title and authors were checked on 29.11.2026.*

52. McCoy, Min, Linzen. BERTs of a Feather Do Not Generalize Together: Large Variability in Generalization across Models with Similar Test Set Performance (BlackboxNLP 2020). https://aclanthology.org/2020.blackboxnlp-1.21 *(read in full on 25.11.2026 from https://arxiv.org/html/1911.02969v2, the body and Figs. 1–7; until then abstract level)*
53. Zhou et al. Transformers Can Achieve Length Generalization But Not Robustly (2024). https://arxiv.org/abs/2402.09371
54. Chen, Sun, Guo, Zhang, Chen, Sun, Su, Pan, Klakow, Li, Shen. Unveiling the Key Factors for Distilling Chain-of-Thought Reasoning (Findings of ACL 2025, per the arXiv comments field). https://arxiv.org/abs/2502.18001 *(title, authors and venue checked on the abstract page 29.11.2026; abstract level)*
55. Park, Wang, Berg-Kirkpatrick, Polikarpova, D'Antoni. Grammar-Aligned Decoding (NeurIPS 2024). https://arxiv.org/abs/2405.21047
56. Wortsman et al. Model Soups: Averaging Weights of Multiple Fine-Tuned Models Improves Accuracy without Increasing Inference Time (ICML 2022). https://arxiv.org/abs/2203.05482
57. Ye, Zhang, Zhang, Ma, Lin, Feng. Disentangling Reasoning Tokens and Boilerplate Tokens For Language Model Fine-tuning (2024). https://arxiv.org/abs/2412.14780
58. Ruan et al. Enhancing Large Language Model Reasoning via Selective Critical Token Fine-Tuning (2025). https://arxiv.org/abs/2510.10974
59. Jia et al. Which Tokens Should SFT Actually Learn? A Token-Trimming Perspective on Mathematical Reasoning (Findings of EMNLP 2026). https://arxiv.org/abs/2609.09707

60. Li, Xu, Tan, Murray, Khashabi. Upsample or Upweight? Balanced Training on Heavily Imbalanced Datasets (NAACL 2025). https://arxiv.org/abs/2410.04579
61. Stoica et al. Model merging with SVD to tie the KnOTS (ICLR 2025). https://arxiv.org/abs/2410.19735 *(abstract level)*
62. Wu, Geiger, Millière. How Do Transformers Learn Variable Binding in Symbolic Programs? (2025). https://arxiv.org/abs/2505.20896 *(abstract level until 25.11.2026; then the HTML full text v2, appendices included)*

*References 57–60 were read in their HTML full text on 18.11.2026 up to about half of each; numbers from appendices were not read
verbatim and are not quoted.*

63. When Names Disappear: Revealing What LLMs Actually Understand About Code (arXiv 2510.03178v1, 2025; abstract level until 25.11.2026, then §1–7 of the HTML full text; appendix only as a summary). https://arxiv.org/abs/2510.03178
64. Wei et al. Symbol tuning improves in-context learning in language models (EMNLP 2023). https://arxiv.org/abs/2305.08298
65. arXiv 2507.05578 (2025): verbatim memorisation triggered most strongly by short prefixes at the start of the context — as summarised by a web search; full text not read. https://arxiv.org/abs/2507.05578
66. McClelland, McNaughton, O'Reilly. Why there are complementary learning systems in the hippocampus and neocortex (1995). https://stanford.edu/~jlmcc/papers/McCMcNaughtonOReilly95.pdf
67. Kumaran, Hassabis, McClelland. What learning systems do intelligent agents need? Complementary learning systems theory updated (2016). https://web.stanford.edu/~jlmcc/papers/KumaranHassabisMcClelland16FinalMS.pdf
68. Kaminski, Call, Fischer. Word learning in a domestic dog: evidence for "fast mapping" (Science 2004). https://research-portal.st-andrews.ac.uk/en/publications/word-learning-in-a-domestic-dog-evidence-for-fast-mapping/ ; counterpoint ("slow mapping"): Griebel, Oller. Vocabulary learning in a Yorkshire terrier: slow mapping of spoken words (PLoS One 2012). https://pmc.ncbi.nlm.nih.gov/articles/PMC3281824 (corrected 20.11.2026: this link was wrongly attributed to Pilley & Reid; their 2011 paper is Border collie comprehends object names as verbal referents, Behavioural Processes, doi:10.1016/j.beproc.2010.11.007)
69. Harlow. The formation of learning sets (Psychological Review 1949). https://psyc.franklin.uga.edu/sites/default/files/inline-files/Harlow.pdf
70. Smith, Yu. Infants rapidly learn word-referent mappings via cross-situational statistics (Cognition 2008). https://cogdev.sitehost.iu.edu/labwork/Cognition_Smith_Yu2008.pdf
71. Vong, Wang, Orhan, Lake. Grounded language acquisition through the eyes and ears of a single child (Science 383, 2024). https://doi.org/10.1126/science.adi1374
72. Harnad. The symbol grounding problem (Physica D 42, 1990). https://www.southampton.ac.uk/~harnad/Papers/Harnad/harnad90.sgproblem.html
73. Quine. Word and Object (1960) — indeterminacy of translation, "gavagai". https://en.wikipedia.org/wiki/Indeterminacy_of_translation
74. Sun et al. ChineseBERT: Chinese Pretraining Enhanced by Glyph and Pinyin Information (ACL 2021). https://arxiv.org/abs/2106.16038 (corrected 20.11.2026: an earlier link to arXiv 2305.19928 for character polysemy was wrong — that paper is about sequence labelling — and is removed)
75. Nikolaev, Grotenhuis, Harel, Goldwasser. Classifier identification in Ancient Egyptian as a low-resource sequence-labelling task (2024). https://arxiv.org/abs/2407.00475
76. Findings of the BabyLM Challenge: Sample-Efficient Pretraining on Developmentally Plausible Corpora (2023) and Findings of the Second BabyLM Challenge (2024). https://arxiv.org/abs/2504.08165 ; https://arxiv.org/abs/2412.05149
77. BabyLM Turns 4 and Goes Multilingual: Call for Papers for the 2026 BabyLM Workshop. https://arxiv.org/abs/2602.20092
78. Hu, Tang, Yang, Zhang. Case-Based or Rule-Based: How Do Transformers Do the Math? (arXiv 2024, v2 26 Jun 2024; venue not verified). https://arxiv.org/abs/2402.17709 *(abstract level; reference 63 of the symbolic-regression copy)*
79. Lazić, Fowl, György, Szepesvári. To See the Unseen: on the Generalization Ability of Transformers in Symbolic Reasoning (2026). https://arxiv.org/abs/2604.21632 *(abstract level; reference 64 of the symbolic-regression copy)*
80. Khandelwal, Levy, Jurafsky, Zettlemoyer, Lewis. Generalization through Memorization: Nearest Neighbor Language Models (ICLR 2020). https://arxiv.org/abs/1911.00172
81. Min et al. SILO Language Models: Isolating Legal Risk in a Nonparametric Datastore (2023). https://arxiv.org/abs/2308.04430 *(Table 4 and §5.2 as quoted in docs/RESULTS_Z11.md)*
82. Kaushik, Hovy, Lipton. Learning the Difference that Makes a Difference with Counterfactually-Augmented Data (ICLR 2020). https://arxiv.org/abs/1909.12434 *(PDF full text read 25.11.2026; Tables 5–6)*
83. Gardner et al. Evaluating Models' Local Decision Boundaries via Contrast Sets (Findings of EMNLP 2020). https://arxiv.org/abs/2004.02709 *(PDF read 25.11.2026: abstract, §2–3, Table 2)*
84. Zhang, Li, Meng, Chang, Van den Broeck. On the Paradox of Learning to Reason from Data (arXiv 2205.11502v2, 2022; the venue is not verified here). https://arxiv.org/abs/2205.11502 *(HTML full text read 25.11.2026, appendices included; figures through their captions only)*
85. Bai, Kadavath, Kundu, Askell, Kernion, Jones, et al. Constitutional AI: Harmlessness from AI Feedback (Anthropic, 2022). https://arxiv.org/abs/2212.08073 *(HTML full text read 25.11.2026: §1–7 and appendices A–C; part of appendices D–E not read)*
86. Turpin, Michael, Perez, Bowman. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting (NeurIPS 2023). https://arxiv.org/abs/2305.04388 *(PDF full text read 28.11.2026: abstract, §1–2)*
87. Lanham et al. Measuring Faithfulness in Chain-of-Thought Reasoning (Anthropic, 2023). https://arxiv.org/abs/2307.13702 *(PDF full text read 28.11.2026: §2.3–2.5, §3)*
88. Somov, Chaichuk, Ershov, Vafin, Seleznyov, Panchenko, Tutubalina. Breaking the Chain: A Causal Analysis of LLM Faithfulness to Intermediate Structures (arXiv 2603.16475v2, 2026; venue not verified). https://arxiv.org/abs/2603.16475 *(PDF full text read 28.11.2026: abstract, §1, §3.1–3.3, §4 opening, tool case study)*
89. Geirhos et al. Shortcut Learning in Deep Neural Networks (Nature Machine Intelligence 2020). https://arxiv.org/abs/2004.07780 *(PDF read 28.11.2026: the shortcut definition and taxonomy section)*
90. Bentham, Stringham, Marasović. Chain-of-Thought Unfaithfulness as Disguised Accuracy (TMLR 06/2024). https://arxiv.org/abs/2402.14897 *(PDF read 28.11.2026: abstract, §1)*
91. Ko, Lee, Kim, Kim, Kang. Look at the First Sentence: Position Bias in Question Answering (EMNLP 2020). https://arxiv.org/abs/2004.14602 *(PDF read 28.11.2026: abstract, §1–3; authors as printed in the arXiv PDF header)*
92. Lam, Zeng, Zhang, You, Voigt. Large Language Models Are Partially Primed in Pronoun Interpretation (arXiv 2305.16917v1, 2023; venue not verified). https://arxiv.org/abs/2305.16917 *(abstract only, 28.11.2026)*
93. Li, Yue, Xu, Jiang, Niu, Lin, Ramasubramanian, Poovendran. Small Models Struggle to Learn from Strong Reasoners (arXiv 2502.12143, 2025; venue not verified). https://arxiv.org/abs/2502.12143 *(abstract only, 29.11.2026; cited inline as "arXiv 2502.12143" in §5.17 until then)*
94. Pan, Albalak, Wang, Wang. Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning (Findings of EMNLP 2023). https://arxiv.org/abs/2305.12295 *(arXiv HTML read 29.11.2026: abstract, §1–4.1; the rest via a model summary)*
95. Olausson, Gu, Lipkin, Zhang, Solar-Lezama, Tenenbaum, Levy. LINC: A Neurosymbolic Approach for Logical Reasoning by Combining Language Models with First-Order Logic Provers (EMNLP 2023). https://arxiv.org/abs/2310.15164 *(arXiv HTML read 29.11.2026: abstract, §1–4, part of §5)*
96. Sanyal, Singh, Ren. FaiRR: Faithful and Robust Deductive Reasoning over Natural Language (ACL 2022). https://arxiv.org/abs/2203.10261 *(arXiv HTML read 29.11.2026: abstract, §1–5.2 in part)*
97. Xia, Malladi, Gururangan, Arora, Chen. LESS: Selecting Influential Data for Targeted Instruction Tuning (ICML 2024). https://arxiv.org/abs/2402.04333 *(arXiv HTML read 29.11.2026: abstract, §1–4.1)*
98. Park, Georgiev, Ilyas, Leclerc, Mądry. TRAK: Attributing Model Behavior at Scale (ICML 2023). https://arxiv.org/abs/2303.14186 *(arXiv HTML read 29.11.2026: abstract, §1–2)*
99. Ghorbani, Zou. Data Shapley: Equitable Valuation of Data for Machine Learning (ICML 2019; the venue is not stated on the arXiv page). https://arxiv.org/abs/1904.02868 *(arXiv HTML read 29.11.2026; title from the abstract page)*
100. Xie, Pham, Dong, Du, Liu, Lu, Liang, Le, Ma, Yu. DoReMi: Optimizing Data Mixtures Speeds Up Language Model Pretraining (NeurIPS 2023). https://arxiv.org/abs/2305.10429 *(arXiv HTML read 29.11.2026: abstract, §1–3.2)*
101. Olsson, Elhage, Nanda, Joseph, DasSarma, Henighan, Mann, Askell, Bai, Chen, Conerly, Drain, Ganguli, Hatfield-Dodds, Hernandez, Johnston, Jones, Kernion, Lovitt, Ndousse, Amodei, Brown, Clark, Kaplan, McCandlish, Olah. In-context Learning and Induction Heads (2022). https://arxiv.org/abs/2209.11895 *(abstract page read 29.11.2026; abstract level only)*
102. Fu, Shrivastava, Moore, West, Tan, Holtzman. AbsenceBench: Language Models Can't Tell What's Missing (2025; listed in the NeurIPS 2025 Datasets and Benchmarks Track proceedings as "Absence Bench: Language Models Can't See What's Missing"). https://arxiv.org/abs/2506.11440 *(abstract page read 04.12.2026, the 69.6 % sentence checked verbatim; arXiv HTML v1 read to about §4.2 and the proceedings page read 02.12.2026 for RESEARCH_kit40_c4)*
103. Gururangan, Swayamdipta, Levy, Schwartz, Bowman, Smith. Annotation Artifacts in Natural Language Inference Data (NAACL 2018, per the arXiv comment field). https://arxiv.org/abs/1803.02324 *(abstract page read 04.12.2026; abstract level only)*
104. McCoy, Pavlick, Linzen. Right for the Wrong Reasons: Diagnosing Syntactic Heuristics in Natural Language Inference (ACL 2019, per the arXiv comment field). https://arxiv.org/abs/1902.01007 *(abstract page read 04.12.2026; abstract level only)*
105. Paul, West, Bosselut, Faltings. Making Reasoning Matter: Measuring and Improving Faithfulness of Chain-of-Thought Reasoning (EMNLP Findings, per the arXiv comment field; the year is not stated there). https://arxiv.org/abs/2402.13950 *(abstract page and arXiv HTML v4 §3.2 read 04.12.2026: Eq. 3, the counterfactual loss −log P(y_l | x, r_l))*
106. Summers, Dinneen. Nondeterminism and Instability in Neural Network Optimization (2021). https://arxiv.org/abs/2103.04514 *(arXiv HTML, read by a subagent on 08.12.2026)*
107. Yang, Ishay, Lee. Coupling Large Language Models with Logic Programming for Robust and General Reasoning from Text (Findings of ACL 2023). https://arxiv.org/abs/2307.07696 *(ar5iv HTML, read by a subagent on 09.12.2026, except appendices E.2–F)*
108. Raspanti, Ozcelebi, Holenderski. Grammar-Constrained Decoding Makes Large Language Models Better Logical Parsers (ACL 2025, industry track). https://aclanthology.org/2025.acl-industry.34 *(PDF text read 09.12.2026: §4–§8)*
109. Gajo, Rosati, Sajjad, Barrón-Cedeño. LLMs Underperform Graph-Based Parsers on Supervised Relation Extraction for Complex Graphs (arXiv 2026, ACL 2026 short). https://arxiv.org/abs/2604.08752 *(arXiv HTML v1 read by a subagent on 10.12.2026: §1–§8; Table 6 and appendices B–D only as a summary)*
110. Wataoka, Takahashi, Ri. Self-Preference Bias in LLM-as-a-Judge (arXiv 2024). https://arxiv.org/abs/2410.21819 *(arXiv HTML read in full by a subagent on 10.12.2026)*
111. Panickssery, Bowman, Feng. LLM Evaluators Recognize and Favor Their Own Generations (arXiv 2024). https://arxiv.org/abs/2404.13076 *(arXiv HTML read in full by a subagent on 10.12.2026)*
112. Zhan, Zhou, Li, Zhang. RAMIE: Retrieval-Augmented Multi-task Information Extraction with Large Language Models on Dietary Supplements (JAMIA 32(3), 2025). https://arxiv.org/abs/2411.15700 *(arXiv HTML read in full by a subagent on 10.12.2026)*
113. Ding, Huang, Liang, et al. Improving Recall of Large Language Models: A Model Collaboration Approach for Relational Triple Extraction (LREC-COLING 2024). https://arxiv.org/abs/2404.09593 *(arXiv HTML read as a WebFetch digest by a subagent on 11.12.2026)*
114. Dou, Mamut, Xu. Gavel: Agent Meets Checklist for Evaluating LLMs on Long-Context Legal Summarization (EMNLP 2026, per the authors' arXiv comment). https://arxiv.org/abs/2601.04424 *(arXiv HTML read as a WebFetch digest by a subagent on 11.12.2026)*
115. Sinha, Arun, Goel, et al. The Illusion of Diminishing Returns: Measuring Long Horizon Execution in LLMs (ICLR 2026, per the authors' arXiv comment). https://arxiv.org/abs/2509.09677 *(arXiv HTML read as a WebFetch digest by a subagent on 11.12.2026; about the last fifth of the page not processed)*
116. Meyerson, Paolo, Dailey, et al. Solving a Million-Step LLM Task with Zero Errors (arXiv 2025). https://arxiv.org/abs/2511.09030 *(arXiv HTML read as a WebFetch digest by a subagent on 11.12.2026; about the last third of the page not processed)*
117. Li, Wang, Ke. Revisiting Large Language Models as Zero-shot Relation Extractors (Findings of EMNLP 2023). https://arxiv.org/abs/2310.05028 *(PDF text read by a subagent on 13.12.2026: §4, §5.4, Table 6, Limitations; Table 6 checked by the author)*
118. Anuyah, Kaushik, Dwarampudi, et al. Automated Knowledge Graph Construction using Large Language Models and Sentence Complexity Modelling (CoDe-KG; EMNLP 2025). https://arxiv.org/abs/2509.17289 *(PDF text read by a subagent on 13.12.2026: §4.4–§6, Tables 4–6 and 9–11; Table 11 checked by the author)*
119. Yang, Li, Zhang, Wojtczak. When Self-Consistency Hurts: The Hidden Cost of Majority Voting in Small Language Models (ICONIP 2026, per the PDF's title page). https://arxiv.org/abs/2611.11201 *(PDF text read by a subagent on 13.12.2026: abstract, §3, Table 1, §4.3; Table 1 checked by the author)*
120. Kim, Garg, Peng, Garg. Correlated Errors in Large Language Models (ICML 2025). https://arxiv.org/abs/2506.07962 *(PDF text read by a subagent on 13.12.2026: abstract, §1–§3, Table 1)*
121. Josifoski, Šakota, Peyrard, West. Exploiting Asymmetry for Synthetic Training Data Generation: SynthIE and the Case of Information Extraction (EMNLP 2023). https://arxiv.org/abs/2303.04132 *(PDF text read by a subagent on 13.12.2026: §3, §3.5, Table 3, §4.3.3, §5; the results table checked by the author)*
122. Thatikonda, Han, Buntine, Shareghi. Improving Symbolic Translation of Language Models for Logical Reasoning (NeusymBridge workshop at AAAI 2026, per the arXiv comment). https://arxiv.org/abs/2601.09446 *(PDF text read by a subagent on 13.12.2026: §4–§6, Tables 2–3, Appendix E; Table 2 checked by the author; the verifier's gain is in a figure only and not used)*
123. Gao, Li, Zhang, et al. Towards Generalizable and Robust Text-to-SQL Parsing (Findings of EMNLP 2022). https://arxiv.org/abs/2210.12674 *(PDF text read by a subagent on 13.12.2026: §4.3, Table 5)*
124. Kostić, Fallon, Risch, Löser. Same Meaning, Different Scores: Lexical and Syntactic Sensitivity in LLM Evaluation (LREC 2026). https://arxiv.org/abs/2602.17316 *(PDF text read by a subagent on 13.12.2026: abstract, §3, Table 2, findings 1–3)*
125. Niklaus, Cetto, Freitas, Handschuh. Transforming Complex Sentences into a Semantic Hierarchy (ACL 2019). https://arxiv.org/abs/1906.01038 *(PDF text read by a subagent on 13.12.2026 for PREREG_qread3_stage4; Table 9's key numbers checked by the author)*
126. Ryu et al. Divide and Translate: Compositional First-Order Logic Translation and Verification for Complex Logical Reasoning. https://arxiv.org/abs/2410.08047 *(arXiv HTML read by a subagent on 14.12.2026: §2, §3.2–3.3; the rest via a model summary)*
127. Saparov, He. Language Models Are Greedy Reasoners: A Systematic Formal Analysis of Chain-of-Thought (ProntoQA). https://arxiv.org/abs/2210.01240 *(cited for the generator only; not reread on 14.12.2026)*
128. Huang, Chen, Mishra, Zheng, Yu, Song, Zhou. Large Language Models Cannot Self-Correct Reasoning Yet (ICLR 2024). https://arxiv.org/abs/2310.01798 *(abstract only, read on 14.12.2026 for §5.49; full text not read)*
129. Tyen, Mansoor, Cărbune, Chen, Mak. LLMs cannot find reasoning errors, but can correct them given the error location (Findings of ACL 2024). https://arxiv.org/abs/2311.08516 *(abstract only, read on 14.12.2026 for §5.49; full text not read)*
130. Panickssery, Bowman, Feng. LLM Evaluators Recognize and Favor Their Own Generations (NeurIPS 2024). https://arxiv.org/abs/2404.13076 *(abstract only, read on 14.12.2026 for §5.49; full text not read)*
131. Brunello, Curaba, Geatti, Mignani, Montanari, Saccomanno. Fixing FOLIO and MALLS: Verified Annotations and an LLM-assisted Framework to Focus Human Relabeling (EMNLP 2026). https://arxiv.org/abs/2606.02837 *(v2; abstract read on 15.12.2026 by a subagent for §5.50; for follow-up C-b the full text was extracted and read verbatim: Introduction with Contributions, §2–2.1, Table 1, Appendices B and D and the start of E; the rest of E and F–N not read. Its "17 such labels (∼8.4% of the dataset)" is quoted as found: 17/275 = 6.2 %, 17/202 = 8.4 %)*
132. dslab-uniud. Fixing-FOLIO-and-MALLS (code and curated FOLIO/MALLS data for [131]). https://github.com/dslab-uniud/Fixing-FOLIO-and-MALLS, commit bac88aa1ca01c4b2fcf7ca05dad0a2c5623b2588 (13.11.2026) *(README and FOLIO data file read on 15.12.2026 for §5.50, follow-up C-b; data file sha256 9265b6d3…)*
133. Schroeder, Wood-Doughty. Can You Trust LLM Judgments? Reliability of LLM-as-a-Judge. https://arxiv.org/abs/2412.12509 *(v2, HTML §§ 1–7 read on 16.12.2026 for §5.49, option B)*
134. Haldar, Hockenmaier. Rating Roulette: Self-Inconsistency in LLM-As-A-Judge Frameworks (EMNLP 2025). https://arxiv.org/abs/2510.27106 *(HTML §§ 1–5.2 read on 16.12.2026 for §5.49, option B)*
135. Yagubyan. The Coin Flip Judge? Reliability and Bias in LLM-as-a-Judge Evaluation. https://arxiv.org/abs/2606.13685 *(§§ 1–5.8 read on 16.12.2026 for §5.49, option B; later sections only partly)*
136. Cicchetti, Feinstein. High agreement but low kappa: II. Resolving the paradoxes. J Clin Epidemiol 43(6), 1990, PMID 2189948 *(abstract only, via Europe PMC, 16.12.2026)*
137. Byrt, Bishop, Carlin. Bias, prevalence and kappa. J Clin Epidemiol 46(5), 1993, PMID 8501467 *(abstract only, via Europe PMC, 16.12.2026)*
138. Vach, Gerke. Gwet's AC1 is not a substitute for Cohen's kappa – A comparison of basic properties. MethodsX 2023, PMID 37234937 *(abstract only, via Europe PMC, 16.12.2026)*
139. Brown, Cai, DasGupta. Interval Estimation for a Binomial Proportion. Statistical Science 16(2):101–133, 2001, doi 10.1214/ss/1009213286 *(abstract only, via Crossref, 16.12.2026)*
140. Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena (NeurIPS 2023). https://arxiv.org/abs/2306.05685 *(v4, HTML §§ 1–4.2 and Tables 2–7 read on 16.12.2026 for §5.49, option B)*
141. Vossel, Mossakowski, Gehrke. arXiv 2509.22338 (predicate-conditioned NL→FOL translation; a predicted predicate list below no list: Flan-T5-XXL exact 25.96 vs 35.79). https://arxiv.org/abs/2509.22338 *(v2, HTML §§ 1–5 and Tables 1–7 read for the Z18V prereg, December 2026; one number reconstructed across a fetch boundary, marked "check" in RESEARCH_Z18_STAGE1.md)*
142. He (Thinking Machines Lab). Defeating Nondeterminism in LLM Inference (10.09.2025). https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/ *(read in full on 19.12.2026 by a subagent for §5.50, follow-up Z18V; quoted: "our forward pass lacks 'batch invariance', causing our request's output to depend on the batch size of our forward pass")*
143. Qi et al. Large Language Models Meet Symbolic Provers for Logical Reasoning Evaluation (ProverQA; ICLR 2025). https://arxiv.org/abs/2502.06563 *(raw HTML Tables 2, 4 and 7 read cell by cell on 21.12.2026 for §5.50, follow-up Z18FB; Table 2 is 2-shot; the label distribution is not stated in the paper, README or dataset card)*
144. Ye, Chen, Dillig, Durrett. SatLM: Satisfiability-Aided Language Models Using Declarative Prompting (NeurIPS 2023). https://arxiv.org/abs/2305.09656 *(raw HTML §3 and §4.4 read on 21.12.2026: ERROR, UNSAT and AMBIG let SatLM "abstain from potentially incorrect predictions")*
145. Vishwanadha et al. LogicPO: Efficient Translation of NL-based Logical Problems to FOL using LLMs and Preference Optimization. https://arxiv.org/abs/2506.18383 *(v1 raw HTML Tables 10–11 read cell by cell on 21.12.2026, Table 10 an average of 5 runs; §5.2 through a subagent's summary; translators trained on FOLIO; the solver used for ProverQA is not confirmed)*
146. Zhang et al. Learning to Prove, Not Just to Answer: Reinforcement Learning from Formal Verification for Natural-Language Logical Reasoning (Proof-R1). https://arxiv.org/abs/2609.37203 *(id and title checked on the abs page, 29.09.2026; v1 raw HTML Tables 1 and 5 read cell by cell on 21.12.2026; §4.1 and the prompt appendix say Qwen3-8B uses its native thinking mode; the evaluation split was not identified)*
147. Canoğlu, Qara. Prove What You Can: Hybrid Neurosymbolic Reasoning for Logical Natural Language Inference (v1, 06.11.2026; under review at ARR). https://arxiv.org/abs/2611.10319 *(abstract and HTML v1 read by a subagent on 22.12.2026 for §5.50, follow-up Z18COT: Sec. 3.2–3.4, Sec. 5 and Tables 1–3 verbatim; Table 11 and Appendices C–L only through a summary and not cited; five hosted models without stated sizes; ProverQA hard split only)*
148. Tango. Equivalence test and confidence interval for the difference in proportions for the paired-sample design. Statistics in Medicine 17, 891–908 (1998). *(typeset article read in full on 22.12.2026 for §5.50, follow-up Z18FT; eqs. (24)–(26), (32)–(33), Sec. 4, Sec. 6.1–6.2 checked against `pdftotext` output; the scorer is tested against every number the paper prints)*
149. Zhao et al. Automatic Model Selection with Large Language Models for Reasoning. https://arxiv.org/abs/2305.14333 *(v2 PDF, §2.2, read on 23.12.2026 for §5.50, follow-up Z18FT; quote checked against `pdftotext` output; evaluated mainly on arithmetic tasks)*
150. Liu et al. Plan, Verify and Switch: Integrated Reasoning with Diverse X-of-Thoughts. https://arxiv.org/abs/2310.14628 *(v2 PDF, abstract only, read on 23.12.2026 for §5.50, follow-up Z18FT)*
151. Gunjal, Durrett. Molecular Facts: Desiderata for Decontextualization in LLM Fact Verification (Findings of EMNLP 2024, 3751–3768). https://arxiv.org/abs/2406.20079 *(abstract read on 26.12.2026 for §5.51 by a subagent; the quoted phrase checked against the arXiv abstract; a parallel only, the paper studies claim decomposition for fact verification)*
