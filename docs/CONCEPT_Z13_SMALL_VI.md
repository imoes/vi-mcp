# Concept: stage C without a large model

**Draft 2, 2026-12-10, after the coordinator's and Codex's reviews.** The owner's goal: stage C answers inventory questions with a small model trained here, not with a large
model on a shared GPU. This is a concept, not a pre-registration. Nothing is trained and nothing is measured for it yet. Every
claim about the small model below is a hypothesis.

## 1 What the virtual intelligence is

The VI does not need a model that knows the inventory or can reason about it. Three parts carry the work, and only one of them is learned:

| Part | What it does | Where it lives | Learned? |
|---|---|---|---|
| Memory | The facts: nodes, guests, containers, units, images, operating systems | inventory pages → `inventory_facts` | no, imported |
| Reasoning | Derives the answer, four-valued, with a derivation | clingo, `rules/inventory.lp` | no, written and tested |
| Interface | Turns one question into one instruction, or abstains | the translator | **yes, the only learned part** |

It works like a machine:

- **Instruction set:** the seven goal atoms of Z13-2 and `goal(none)`.
- **Processor:** clingo.
- **Memory:** the facts.
- **Decoder:** the translator. It never computes an answer and never sees a number of the inventory.

Two consequences:

1. **The small model does not need to know the inventory.** Names enter as slots from the gazetteer (`kb.known_names()`, units, images).
   A new host needs no retraining. The model only learns how people ask the seven questions. Here the hypothesis is that a small
   model is enough: the task is narrow.
2. **A large model has no place in the request path.** It may help offline, as a teacher that writes training phrasings. It never
   answers a production question.

This matches the rest of vi-mcp. Knowledge lives outside the weights: in the database, in the kNN datastore of
[KNN_LM.md](KNN_LM.md), and in the world of [VIRTUAL_MACHINE.md](VIRTUAL_MACHINE.md). The learned part stays small and is frozen by its hash.

## 2 What was tried, measured

| Translator | Kind | Result | Its limit |
|---|---|---|---|
| template parser (`inventory_translate`, `parser`) | rules | 490/490 exact, 0 wrong on the Z13-2 test items | only template phrasings parse |
| Z3-F 0.6B (`small`) | small model, generates the atom | wrong goal 1.31 % > 1 % → CANNOT REPLACE (RESULT_Z3F_Z13) | too many wrong goals |
| LC2 from scratch | tiny model trained from zero | failed its gate on 2026-12-01 | |
| LVc on the 35B (stage C today) | large model, grammar + second check | 4 wrong of 599, coverage 218 of 403 (RESULT_Z13_6) | needs the large model; NaN faults |

The small generator failed on wrong goals, not on coverage. LVc already writes only inside a grammar built from the offered names
(`inventory_lvc.gbnf_goal`), so "it cannot invent an atom" does not set a scorer apart from it. What differs is the model's size and
kind: the hypothesis is that a small discriminative model makes the same choice as well, on the CPU, without text generation.

## 3 The design: choose, do not generate

1. **Candidates, by code (exists, frozen before any test data is read):**
   - every type whose slots can be filled from the offer (`inventory_rules.names_for(kb, [], q)`, `mentioned`), as its canonical
     sentence (`inventory_lvc.SENT`, English and German), plus the contrast `has_unit` and "none of these";
   - `has_unit` is a rejection contrast, not an eighth type: choosing it gives `goal(none)`, as in LVc today.
   With n names, u units and i images there are 4n + 2nu + ni + i executable or contrast candidates before the two languages; the
   p95 of that number on real questions is reported, because latency grows with it.
2. **Scorer, the small model (new):** a cross-encoder rates each pair of question and candidate sentence.
   - Size: a multilingual encoder of 100–300 M parameters, run on the CPU inside the request.
   - The two renderings of one atom are combined into ONE score, the maximum, before the runner-up is taken.
3. **Abstention (new):** the best atom wins only if its score is above a threshold **and** ahead of the second atom by a margin. Both
   are chosen on dev only. Below them the result is `goal(none)`, and the search answers alone.
4. **A second check is an arm, not a given.** LVc confirms each goal with a second call ("same"/"different"). Whether the scorer
   needs a check of its own is measured, not assumed: arm with and arm without a second scoring of the chosen atom against "none".
5. **Reasoning and derivation (exist):** clingo, four values, `incomplete`, named refusals; unchanged.
6. **Health:** a score that is not finite, an input cut at the encoder's length limit, or an inference error each gives a named state
   and the plain search. The canary stays as a health check only; it is not a semantic test. The model file is loaded only when its
   sha256 equals the configured one (the pattern of the distilled-router A/B, branch distill-ab, not released yet). States: `off`,
   `no_model`, `sha_mismatch`, `invalid`, `on`.

### The contract the candidates cannot cover (they must give `goal(none)`)

Names are matched as written (`inventory_rules.py:84–120`). There is no alias lookup and no path from an address or a guest to its
node. So these questions have no right candidate and must abstain:
- an alias or an abbreviation of a host;
- an IP address;
- an indirect reference ("the node of guest X");
- a unit or image under another name;
- two hosts whose short names collide;
- a sum over several nodes;
- an unsupported filter ("guests with more than 8 GB");
- a list where the type is a count ("which containers …").

Candidate recall is measured separately from the scorer. A missing candidate is the builder's error, a wrong choice is the scorer's.

## 4 Data

- **Training:**
  - the 42 Z13-2 template sentences;
  - phrasings that a teacher model writes offline in a night window (thinking off, no token cap);
  - questions out of scope with a known name (as in the list above) as "none of these";
  - hard negatives: minimal pairs for ALL and STOPPED, a number and a list, has and has not, German negation scope ("nicht alle",
    "keine").
- **Names:** invented, like the canary's, so that the model cannot learn the real inventory and cannot leak it.
- **Splits by paraphrase family:** train, dev and test are split by paraphrase family and by the teacher prompt that made them, before
  generation. A renamed or negated variant stays in the family of its source.
- **Teacher provenance:** every row records the prompt's sha256 and its source family. No benchmark question, no error analysis and no
  paraphrase of a test item enters a teacher prompt. Near-duplicates against every test set are checked.
- **Never trained on:**
  - the 599 Z13-6 questions;
  - the Z13-2 test items;
  - the fresh set;
  - production searches.
- **Dev:** the Z13-2 dev items (193) and the dev families of the teacher phrasings. Threshold, margin, size and arm are chosen here only.

## 5 Arms, compared on the same candidates, data and CPU

| Arm | What | Why it is in |
|---|---|---|
| R0 | the existing multilingual reranker as cross-encoder, no training, the same threshold rule | if it passes, nothing needs training |
| P+ | the template parser with a frozen list of synonyms | cheap and auditable |
| E | nearest neighbour of embeddings over the canonical sentences | the simplest learned baseline |
| X | the fine-tuned cross-encoder, with and without its second check | the concept's proposal |
| L | LVc on the large model, as already measured | the reference |

Fixed in the pre-registration: the sizes, seeds, training budget and threshold grid per arm. One arm that fails the fresh set counts as
one attempt under the two-failure rule.

## 6 The gate (to be frozen before any training)

- **Primary: a fresh sealed set** of about 600 questions.
  - Writers: at least three who have never seen the training templates or teacher phrasings.
  - Half German and half English, invented names, about 10 % out of scope, and the cases of the contract list above.
  - Labels: from the writer, checked by code where a template parses, otherwise by a second labeller blind to the first.
  - It is held by someone who chooses no model and no threshold.
- **Decision rule:**
  - the one-sided 95 % Clopper–Pearson upper bound of wrong goals among the answered questions is at most 1 % (0 wrong of 300
    answered gives 0.99 %; 2 of 630 give 1.00 %);
  - and the correct coverage on the answerable questions is above the template parser's on the same set.
  - Per type and per language the counts are reported, each with its bound. A floor per slice is set in the pre-registration.
- **Guard: Z13-6 (599).** It gated LVc, its misses were read, and the candidate sentences took shape on it. So it can only show
  non-inferiority: at most 6 wrong goals, coverage reported. It cannot decide on its own. (6 of 599 is a bound of 1.97 %, not 1 %.)
- **Z13-2 test:** reported as regression.
- **CPU:** a hard p95 latency ceiling and the model size, measured on the production host's CPU before the freeze.
- **Frozen before the fresh set is opened:** the candidate builder, `SENT`, the aggregation, the tie rule and the threshold rule. A
  change after that needs an amendment before any data is read.

**How we would see that the assumption is wrong:** no trained arm meets the decision rule on the fresh set, or R0 or P+ meets it as well
as X. Then a trained model is not worth its upkeep.

## 7 Learning in operation

The model never learns during operation. It changes only through a new frozen version:
1. A question it abstains on is counted with its reason, as the stage A counters do today. The text stays in `search_log`.
2. A person approves a batch for the teacher. The teacher writes phrasings with invented names.
3. Retrain, run the gate again on a new fresh set, and swap the sha256 in the config.

No instance rates itself, and a model's verdict only tightens (the project's rules). The thresholds' calibration is watched: the
share of abstentions per day, and the score distribution against the one on dev.

## 8 Placement and order (estimates)

| Step | What | Estimate |
|---|---|---|
| 1 | Pre-registration: contract, arms, data, gate, budget; the coordinator checks it, the user decides | a day |
| 2 | R0 and P+ on dev (no training, no GPU) | hours |
| 3 | Teacher phrasings in a night window on the inference host (earliest Friday 11.12. 16:00Z), the fresh set by its writers | a night, days for the set |
| 4 | Fine-tuning X and E on the 3070 class | hours each |
| 5 | Dev selection, then the fresh set once | a day |
| 6 | Wiring: `small` in `inventory_translate` and in the goal step of `inventory_auto`, pinned by sha256; a named event for Z7 | a release |

Every run and every window needs the user's yes after the coordinator's check. Until the gate passes, stage C keeps the large model
the owner chose (qwen4, 2026-12-10, unmeasured on that model).

## 9 Limits

- **Demand is low.** In one week 0 of 374 searches without a type cue asked what the rules answer (RESULT_Z13_CUE_FRAME.md on the
  branch z13-cue-sample). The gain is independence from the large model, determinism and cost, not volume.
- English and German only, the seven question types only. Anything else stays with the search.
- Names must be written as the inventory writes them. Aliases would need a resolver, which is a separate piece of work.

## Reviews

- Coordinator (2026-12-10): agrees with choose-not-generate. Added the fresh set as the primary test, Z13-6 as a guard only, R0 as a
  baseline arm, the stop rule on the fresh set and a hard CPU budget.
- Codex (2026-12-10, read only): the candidate contract, choice not being unique to the scorer (LVc already uses a grammar), splits
  by family, teacher provenance, bounds instead of point counts, slices, the arms P+ and E, aggregation of the two languages, health of
  non-finite scores. The missing `distill_ab.py` reference is corrected above.
