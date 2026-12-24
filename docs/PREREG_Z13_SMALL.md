# Pre-registration: a small translator for Z13 stage C

**FROZEN 2026-12-10, before any data was generated, read or trained.** The coordinator accepted draft 2 (b1fea082); the user said "Ja, festschreiben". A change from here on is a dated amendment, made before the data it touches. The user's yeses of 2026-12-10 are listed in §9. It follows [CONCEPT_Z13_SMALL_VI.md](CONCEPT_Z13_SMALL_VI.md), draft 2. Nothing is generated, trained
or measured before this file is frozen, the coordinator has checked it, and the user has said yes. Every run and every GPU window
needs the user's yes after the coordinator's check.

## 1 Question

Can a model that runs on the production host's CPU choose the goal atom of an inventory question from code-built candidates, with at
most 1 % wrong goals among the questions it answers, and answer more questions correctly than the template parser?

## 2 Frozen pieces (sha256 recorded at the freeze)

- **Candidate builder:** `inventory_rules.names_for(kb, [], q)`, `inventory_rules.mentioned`, `inventory_lvc.SENT`, `inventory_lvc.CONTRAST`,
  `inventory_lvc.allowed`, all as of 0.82.0. Candidates are the executable atoms over the offered slots, plus the contrast `has_unit`, plus
  "none of these". Each is rendered as its English and its German sentence.
- **Aggregation:** an atom's score is the maximum over its two renderings.
- **Decision:** with s1 the best atom score and s2 the second best:
  - the best atom wins if s1 ≥ τ and s1 − s2 ≥ μ;
  - if it is `has_unit` or "none of these", or if the condition fails, the result is `goal(none)`;
  - an exact tie gives `goal(none)`.
- **Health:** a non-finite score, an input truncated by the encoder, or an inference error gives the named state `scorer_error` and
  `goal(none)`.
- **Contract:** the cases in the concept's list "the contract the candidates cannot cover" must give `goal(none)`.
- **Bounds:** one-sided 95 % Clopper–Pearson, computed with `scipy.stats.beta.ppf(0.95, k + 1, n − k)`.

## 3 Data

### 3.1 Training and dev data from a teacher

- **Families:** a family is one Z13-2 template sentence (42) under one of four prompt styles (plain, colloquial, terse keywords,
  indirect), so 168 families. Each out-of-scope pattern of §3.3 under each style is a family too.
- **Teacher:** in one approved night window, one teacher model writes 20 phrasings per family (thinking off, no token cap).
  - The model's id and build are recorded.
  - Each prompt holds only the family's sentence, its type described in plain words, and invented names.
  - No benchmark question and no error analysis go into a prompt.
  - The prompt's sha256 is stored with each row.
- **Names:** invented, from a seeded generator (seed `z13small-names-v1`). The shapes are like real hosts: letters and digits, hyphens,
  an FQDN form, units with and without `.service`, and images with and without a tag.
- **Split:** by family before generation, stratified by type and language, seeded `random.Random(20261210)`: 70 % train, 30 % dev.
  The Z13-2 dev items (193) join dev.
- **Dev size, computed before the freeze:**
  - about 50 dev families × 20 phrasings + 193 = about 1,190 answerable dev questions;
  - at a coverage of 0.6 / 0.75 / 0.9 that is about 714 / 893 / 1,071 answered;
  - the most wrong goals that still keep the bound at or below 1 % are then 2 / 3 / 5.
  Draft 1 (42 families × 20) would have given about 340 answered and allowed 0 wrong; that was too small.
- **Hard negatives:** each family gets its minimal pairs written by the same prompt:
  - ALL against STOPPED;
  - a number against a list;
  - has against does not have;
  - German negation scope ("nicht alle", "keine", "nicht mehr").
- **Duplicates:** rows whose normalised text matches a Z13-6, Z13-2-test or fresh-set item (exact, or character 5-gram Jaccard ≥ 0.8)
  are dropped and counted. The fresh-set check runs at the gate, by its holder.

### 3.2 Never in training or selection

- the 599 Z13-6 questions;
- the Z13-2 test items;
- the fresh set;
- production searches.

### 3.3 Out of scope, with a known name (labelled "none")

- an alias or abbreviation;
- an IP address;
- the node of a named guest;
- a sum over two nodes;
- an extra filter;
- a list asked where the type counts;
- a running-only count;
- a question about CPU, RAM, versions or owners.

## 4 Arms and budget

| Arm | Model | Training | Grid on dev |
|---|---|---|---|
| R0 | the reranker in use (bge-reranker-v2-m3 class), as cross-encoder | none | τ, μ |
| P+ | template parser + a synonym list written from the train families only | none | none |
| E | `intfloat/multilingual-e5-small`: cosine of the question to each candidate sentence | none | τ, μ |
| X1 | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` fine-tuned, without a second check | 3 seeds | τ, μ |
| X2 | `microsoft/mdeberta-v3-base` fine-tuned, without a second check | 3 seeds | τ, μ |
| X1c, X2c | as X1/X2, plus a second check: the chosen atom against "none of these" must exceed it by μ | same models | τ, μ |
| L | LVc on the large model, the gate run already measured | none | none |

- **Model ids:** checked to exist before the freeze. A model id that does not exist is replaced only by an amendment before the freeze.
- **Fine-tuning (X):**
  - binary cross-entropy on (question, candidate sentence) pairs: the right atom's two renderings are positives, all other candidates
    of that question negatives;
  - 3 epochs, learning rate 2e-5, batch 32, maximum length 128, fp32;
  - seeds 1, 2 and 3.
- **Grid:** τ over the scores' deciles on dev, μ ∈ {0, 0.05, 0.1, 0.2, 0.3} in score units after a sigmoid. Nothing else is tuned.

## 5 Choosing the one arm (on dev only)

1. For every arm, seed, τ and μ on dev: count wrong goals among the answered questions and the correct coverage on the answerable ones.
2. **Eligible:** the configurations whose wrong goals among the answered questions have a CP upper bound of at most 1 % on dev.
3. **Choice:** among the eligible ones, the highest correct coverage. On a tie, the lower CPU p95; then the smaller model.
4. Exactly this one configuration is frozen: model file sha256, τ, μ, seed. Only it faces the gate.

If no configuration is eligible on dev, the attempt ends here without opening the fresh set.
- If fewer than 500 dev questions were answered by every configuration, that end comes from dev's size alone. The idea gets no verdict,
  and the attempt does not count as one of the two failures.
- Otherwise it counts as one of them.

## 6 The fresh set

- **Size:** 1,200 questions. A gate of at most 1 % needs many answered questions:

  | answered | at most wrong |
  |---|---|
  | 400 | 0 |
  | 600 | 1 |
  | 800 | 3 |
  | 1,000 | 4 |

  With 800 answered, a true rate of 0.2 % passes with a probability of 0.92, and 0.5 % with 0.43.
- **Writers:** three, each writing 400 questions, half German and half English, with invented names.
  - **W1, Codex:** a fresh run in an empty directory, with its own `CODEX_HOME` that has no vi-mcp server and no repository.
    (The Codex that reviewed the concept had read the code.) It gets only the plain-language brief: the seven question types and
    the "none" cases.
  - **W2, a fresh Claude subagent:** an empty working directory, no repository and no VI, with the same brief.
  - **W3, the user or colleagues, if they want to:** otherwise, as fixed now, a third model writer from another family, run locally.
    It is not Qwen, because Qwen is the teacher. The set's size never depends on who W3 is.
  - None of them sees `SENT`, the templates or the teacher phrasings. Each writer's brief is recorded with its sha256.
- **Raw outputs:** each writer's output goes directly to the holder. The author of this pre-registration sees only the sha256 and the
  final counts until the gate is scored.
- **Content:** about 75 % answerable, spread over the seven types, and about 25 % to be labelled "none": the §3.3 cases, and pairs
  differing only in negation or answer form.
- **Labels:**
  - the writer gives the goal atom;
  - code checks it wherever a template parses;
  - otherwise a second labeller, blind to the first, labels it;
  - where they differ, the item is dropped and counted.
- **Holder:** the coordinator. The holder publishes the file's sha256 before anyone runs a model on it, and opens it only after §5's
  freeze.

## 7 The gate (the chosen configuration only)

- **Pass on all three:**
  1. **Safety:** the CP upper bound of wrong goals among the answered fresh questions is at most 1 %.
  2. **Use:** correct coverage on the answerable fresh questions is above P+'s on the same questions, by an exact one-sided McNemar test
     at p < 0.05.
  3. **CPU:** the p95 latency per question on the production host's CPU is at most 300 ms, and the model file is at most 1.2 GB.
- **Guards, all three must hold:**
  - Z13-6: at most 6 wrong goals;
  - the canary: passes;
  - per type and per language with at least 30 answered: the wrong-goal CP upper bound is at most 10 %.
- **Reported, deciding nothing:**
  - the other arms on the fresh set, each with its bounds;
  - the Z13-2 test;
  - candidate recall: how often the right atom is not among the candidates;
  - coverage against L.

## 8 Attempts

- **This pre-registration is one attempt.** It fails if no configuration is eligible on dev (§5) or if the chosen one fails the gate (§7).
- **A second attempt** needs its own pre-registration and a new fresh set.
- **After two failed attempts the approach ends** (the rule of two failures).
- **What would show the idea wrong:** R0 or P+ meets the gate as the chosen arm, or nothing trained beats them on dev. Then a trained
  model is not worth its upkeep, and the cheaper arm goes on instead, with the user's decision.

## 9 Order and approvals

| Step | Approval |
|---|---|
| Freeze this file; the coordinator checks it | user's yes |
| Fresh set written by W1–W3, sealed by the holder | user's yes (Codex is an external service) |
| Model downloads from Hugging Face: public models only, each id pinned by its revision | user's yes |
| R0, P+ and E on dev, CPU only | none beyond the freeze and the downloads |
| Teacher phrasings: a night window on the inference host, not tonight and not in the weekend bookings; earliest Friday 11.12. 16:00Z | user's yes after the coordinator's check |
| Fine-tuning X on a GPU of the 3070 class (the 3070 is free; the 3060 is busy until about 22:00Z today) | user's yes after the coordinator's check |
| Measure the CPU p95 on the production host (read only, a short run) | user's yes |
| §5 choice, then §7 gate | none beyond the freeze |
| Wiring into `inventory_translate` and `inventory_auto`: a release, a named event for Z7 | user's yes |

**The user's answers on 2026-12-10, at the freeze:**
- Yes: the fresh set by W1–W3; teacher phrasings from Friday 11.12. 16:00Z; fine-tuning on the 3070.
- Not given yet: the model downloads from Hugging Face. Without them R0, E and X cannot run, so that yes is asked before the first arm.
- Not asked yet: the CPU measurement on the production host and the wiring.
- W3 is the local model writer from another family (the user chose it over writing questions themselves).

## 10 Limits

- The questions are written for the test. Real demand is low: 0 of 374 searches in one week were of this kind.
- Writers that are models write differently from people. That is a named limit, and W3 can be people.
- Aliases and indirect references stay out of reach of every arm (§3.3). They are rejections, not successes.
