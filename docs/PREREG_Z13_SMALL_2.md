# Pre-registration, attempt 2: a small translator for Z13 stage C

**FROZEN 2026-12-24T11:40Z (date -u).** This file is draft 2 as the coordinator accepted it (0a7479c8, sha256 92e8c667…), byte for byte apart from this header line. The user said yes between 11:37:32Z and 11:39:56Z, directly to the coordinator: "ja, einfrieren und auf dem Produktivrechner messen" (VI insight:00e3df7e). The yes covers the six named points: LTT report-only as a named deviation, μ = 0, no extra none guard, the gate power as stated, F0 below 450 per part, and the production-host CPU checks of §5.1 and §7.3 in slots the coordinator grants. A change from here on is a dated amendment, made before the data it touches. The frozen files are listed with their sha256 in PREREG_Z13_SMALL_2.FROZEN.sha256. Nothing is generated, trained or measured for this attempt before:
1. this file is frozen;
2. the coordinator has checked it;
3. the user has said yes;
4. the coordinator has granted the slots.

**Why there is a second attempt.** Attempt 1 ([PREREG_Z13_SMALL.md](PREREG_Z13_SMALL.md), frozen at 4ba9c913) failed its §7 gate on
safety and CPU ([RESULT_Z13_SMALL_GATE.md](RESULT_Z13_SMALL_GATE.md), 5ef389e7). This attempt follows design 1 of
[RESEARCH_Z13_SMALL_ATTEMPT2.md](RESEARCH_Z13_SMALL_ATTEMPT2.md) (4ff2d19e).

**The user's decisions of 2026-12-24 11:21–11:22Z** (relayed by the coordinator; VI insight:364599ed, topic:requirement):
- (a) The rule of PREREG §8 stays: "After two failed attempts the approach ends". **This is attempt 2. If it fails, the approach
  ends.**
- (b) A pre-gate stop counts as a failure. §8 below lists the stops as failure conditions.
- (c) Writers: Codex, a fresh Claude subagent and Gemma on the 3070 host. Each gets a disjoint slice, and none of them is the teacher.
- (d) Draft only. The near-duplicate check against the spent set runs with the coordinator as holder.

## 1 Question

Unchanged from attempt 1. Can a model that runs on the production host's CPU choose the goal atom of an inventory question from
code-built candidates, with at most 1 % wrong goals among the questions it answers, and answer more questions correctly than the
template parser?

## 2 What stays frozen, and what changes

**Unchanged from attempt 1 §2:**
- the candidate builder of 0.82.0, checked by the 7 sha256 in `z13small_dev.FROZEN`;
- the decision rule: the best atom wins if s1 ≥ τ and s1 − s2 ≥ μ; has_unit, "none of these", a failed condition or an exact tie
  give `goal(none)`;
- the health rule: a non-finite score, an input over the limit or an inference error is `scorer_error`, so `goal(none)`;
- the contract cases;
- the bound: one-sided 95 % Clopper–Pearson.

**Changed (each is the reason this attempt exists):**
1. **Where τ comes from.** τ is chosen on a *calibration part* written by the same writers, under the same brief and at the same time
   as the gate part, and split from it at random (§5). It is no longer chosen on teacher contrasts.
   - Reason: attempt 1's τ came from teacher contrasts, where 0.9 % of none questions were answered; on the fresh set it was 7.7 %.
   - Every risk-control guarantee read assumes calibration data exchangeable with the test (RESEARCH A1).
2. **The model:** X1 only, `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` fine-tuned.
   - Reason: X2's p95 was 996 ms.
   - X1 scored dev about 4.5× faster on the workstation (RESEARCH B1); its model file is 470,588,492 B.
3. **None training data from a non-teacher writer** (§3.2).
   - Reason: out-of-scope recall rises with out-of-scope training data (Larson et al. 2019, Table 2).
4. **An aggregation arm: one rendering** (§4). Each candidate is scored only in the question's language, by a fixed rule (§2.1).
   - Reason: latency is about linear in the pairs scored (RESEARCH B4).
   - The two-rendering maximum of attempt 1 stays as the other arm.

**A named deviation from the research note.**
- [RESEARCH_Z13_SMALL_ATTEMPT2.md](RESEARCH_Z13_SMALL_ATTEMPT2.md) (4ff2d19e, design 1) recommended choosing τ by Learn-then-Test at
  α = 1 %. This draft makes Learn-then-Test reported only (§5.5) and chooses by the CP rule of §5.2.
- **Reason:**
  - The selection over all configurations makes any calibration estimate optimistic, whichever rule picks the configuration.
  - The gate part stays a fresh CP test of the one frozen configuration, and that test is the guarantee.
  - A stricter calibration rule only raises the probability of a pre-gate stop, which under decision (b) is a failure: 0.30 against
    0.66 at a true rate of 0.2 % (§5.5).
- The user decides this deviation at the freeze.

### 2.1 The language rule (new frozen piece, written before any data)

`question_lang(q)`:
- It is `de` if:
  - its NFKC form, lower-cased with `str.lower`, contains any of ä, ö, ü or ß. NORM_V1's casefold would turn ß into "ss", so the
    character test does not use it; found while writing the code;
  - or its NORM_V1 form (NFKC, casefold, whitespace collapsed) contains any whole word from this list:

  der die das den dem des ein eine einen wie viele welche welcher welches auf läuft laufen hat haben nicht kein keine ist sind
  von mit und oder gestoppt gäste knoten rechner betriebssystem

- Otherwise it is `en`.

The one-rendering arm scores, per candidate, only the sentence of that language. "None of these" is "keiner davon" or "none of
these". The rule's agreement with the labelled `lang` of the training rows is reported; it decides nothing.

## 3 Data

### 3.1 From attempt 1, unchanged

- **Teacher rows:** `clean_v8/rows_clean.jsonl`, split `train`: 3,263 rows, of which 2,222 answerable and 1,041 none. They are the
  base of the X training, as in D6 H10.
- **Teacher dev rows** (1,739 dev2 questions, `dd1f5e48…`): used for the CPU checks (§7.3) and reported. They choose nothing.

### 3.2 New items from three writers, in disjoint roles

| writer | role | items | brief |
|---|---|---|---|
| W3′ Gemma (local, on the 3070 host, a new run) | training only | 400: 200 none, 200 answerable, half German | the attempt-1 brief, with the none share set to 50 % (a new brief, sha recorded) |
| W1′ Codex (a fresh run, empty directory, own CODEX_HOME) | calibration + gate | 1,000 | the attempt-1 brief `d10db369…`, unchanged |
| W2′ a fresh Claude subagent (empty directory, no repository, no VI) | calibration + gate | 1,000 | the same brief |

- **Why the roles are disjoint by writer.** The gate writers are not seen in training. Larson et al. split by worker so that train and
  test are not "unrealistically similar" (RESEARCH A2).
- **Why Gemma writes answerable items too.** If one writer wrote only none items for training, style would predict the label.
  **Hypothese:** that shortcut is what a 50/50 mix avoids.
- **Total:** 2,400 items, the user's figure.
- **Labels, as attempt 1 §6:**
  - the writer gives the label;
  - code checks it where a template parses;
  - otherwise a second labeller, blind to the first, labels it;
  - where they differ, the item is dropped and counted.
- **The second labeller** (fixed now, before the freeze).
  - It is blind to the writer's label and is neither the author of this pre-registration nor the item's writer.
  - For W1′ (Codex) and W3′ (Gemma) items: a fresh Claude subagent in an empty working directory, with no repository and no VI.
  - For W2′ (Claude) items: the local Gemma model on the 3070 host, in a new label-only run.
    - That run starts only after the W3′ Gemma training run is sealed, its output hashed by the holder. The training writer can
      therefore not have seen a gate-side question when it wrote.
  - Each gets only the question and the brief's description of the seven kinds and of "none", and answers with one label.
  - The model id or session and the prompt's sha256 are recorded before the first label.
  - The holder runs both labellers and holds every disagreement. The author gets counts per writer × kind only.
- **Top-up and F0.** If a writer's kept items fall below 90 % of its quota after labels and the duplicate checks, the same writer makes
  **one** new run for the missing part, before anything is sealed. That top-up is counted, not a failure.
  - A writer run that fails outright (for example a service error) also gets one new run.
  - After at most one top-up per writer, the attempt proceeds with what is kept if the calibration part and the gate part each still
    hold **at least 450 items** after §3.4.
  - Otherwise it ends as **F0**, a failure (§8).

### 3.3 The duplicate checks (run by the holder; the author gets counts only)

- **Method:** `scripts/z13small_dupcheck.py` at 7ca8b374.
  - Normalisation NORM_V1 (NFKC, casefold, whitespace collapsed and trimmed).
  - Duplicate: an exact normalised match, or a character 5-gram Jaccard ≥ 0.8.
  - Both the normalised and the raw text are checked.
- **Every new item is checked against:**
  1. the spent attempt-1 fresh set (sealed sha `d2050584…`);
  2. the 599 Z13-6 questions;
  3. the 490 Z13-2 test items;
  4. for calibration and gate items: every training item (the teacher train rows and W3′);
  5. within each part: internal duplicates.
- **Dropped and counted.** A calibration or gate item that hits any of 1–4, and a training item that hits 1–3, are dropped. Counts go
  per writer × kind, with the [0.7, 0.8) histogram bin beside them.
- **Check 4 is symmetric.** Exact match and Jaccard are symmetric measures, and check 4 compares every W1′ + W2′ item with every
  training item, W3′ included. So every near pair between a Gemma training item and a calibration or gate item is found, whichever
  side is called the query. The calibration or gate side is dropped, so no gate item stays near a training item. The check runs on
  the W1′ + W2′ raw output before the split, so it covers both parts.

### 3.4 Split and seal

The holder splits the kept W1′ + W2′ items:
- by item, stratified by writer × kind;
- with `random.Random(20261224)`;
- into a **calibration part** and a **gate part**, 50/50.

The holder seals the gate part and publishes its sha256 before any model runs on either part. The calibration part and W3′ go to the
author.

### 3.5 Never in training or selection

- the attempt-1 fresh set (spent; it is never read by the author);
- the gate part;
- the Z13-6 questions;
- the Z13-2 test items;
- production searches.

The calibration part is never trained on.

## 4 Arms and budget

| arm | model | training | aggregation |
|---|---|---|---|
| X1-2 | X1 fine-tuned | seeds 1, 2, 3 | max over the EN and DE rendering (as attempt 1) |
| X1-L | the same three models | none extra | the question-language rendering only (§2.1) |
| P+ | template parser + synonym list `20af1ee6…` | none | — (the §7.2 comparator) |

- **Fine-tuning:** D6 H10 and H12, unchanged:
  - BCE on (question, candidate sentence) pairs, both renderings of the right atom positive and every other candidate negative;
  - 3 epochs, lr 2e-5, batch 32, maximum length 128, fp32, AdamW defaults, no schedule;
  - seeds 1–3.
  - The training rows are the teacher train rows plus W3′.
  - The two arms share the three model files; they differ only at inference.
- **μ is fixed at 0.** Every μ in a grid would add a family to the selection. RESEARCH A2's power calculation (§5) favours few
  families, and D6 H10b shows that the second check adds nothing.
- **τ grid:** the calibration s1 quantiles at 0.05, 0.10, …, 0.95 (19 values) per arm and seed.

## 5 Choosing the one configuration (on the calibration part only)

1. **CPU eligibility first (§7.3 method, before any calibration score is read).**
   - The seed-1 model of each arm is measured on the production host on the dev2 questions.
   - An arm with a p95 above 300 ms is not eligible.
   - Latency does not depend on the weights' values. Seeds 2 and 3 have the same architecture and are not measured.
2. **Safety eligibility.** A configuration (arm, seed, τ) is eligible when, on the calibration part:
   - the one-sided 95 % CP bound of wrong goals among the answered questions is at most 1 %;
   - and it answered at least 500.
3. **Choice:** among the eligible configurations, the highest correct coverage on the calibration part's answerable questions.
   - On a tie, the lower p95 from step 1, then the lower seed, then the stricter (higher) τ.
   - **Not a guarantee:** the calibration CP bound of the chosen configuration is biased low, because it was selected out of up to
     114 configurations (2 arms × 3 seeds × 19 τ). Only the gate's bound is a guarantee. The RESULT reports the calibration-to-gate
     gap: the wrong rate among the answered and the coverage, on both parts.
4. **Freeze:** model file sha256, arm, τ, seed.
5. **Reported, deciding nothing: Learn-then-Test** at α = 1 %, δ = 0.05.
   - The method: Bonferroni over the 6 arm × seed families, fixed-sequence testing over τ from strict to lenient, and the exact
     binomial p-value P(Bin(n_answered, 0.01) ≤ k).
   - **Why it does not decide:**
     - At a per-test level of 0.0083 it needs 0 wrong in at least 477 answered, or 1 wrong in at least 682.
     - At a true wrong rate of 0.2 %, a calibration part with 600 answered passes it with a probability of only 0.30. The §5.2
       rule (CP ≤ 1 %, so 1 wrong allowed at 600 answered) passes with 0.66: P(Bin(600, 0.002) ≤ 1).
     - A pre-gate stop is a failure (user decision b), and the guarantee that counts is the gate's own bound. A stricter calibration
       rule would raise the risk of a failure without making the gate more honest.
   - This is a choice the coordinator and the user can reverse before the freeze.

**Power, computed** (`scipy.stats.beta` and `binom`, 2026-12-24):
- The gate's 1 % bound allows 1 wrong at 500–600 answered, 2 at 700 and 3 at 800.
- A gate part of 1,000 items with about 750 answerable and an expected 600–700 answered passes at a true rate of 0.1 % with a
  probability of 0.88–0.97, at 0.2 % with 0.66–0.83, and at 0.5 % with 0.20–0.32.
- Attempt 1's fresh rate was 3.3 % of the answered (23 of 702). The design has to bring it below about 0.2 % to pass with good
  probability. **Hypothese:** whether multi-writer none training and matched calibration do that is the question this attempt
  answers.

## 6 The gate part

- **Size:** about 1,000 items, half the kept W1′ + W2′ items.
- **Holder:** the coordinator. The holder publishes the sha256 before any model runs on it and opens it only after the §5.4 freeze.
- **The author sees only shas and final counts until the gate is scored** (as attempt 1 §6).
- **Gazetteer** (as D8 F2): the union of the gate part's own label names. The worst-case bound (zero-atom none items counted wrong)
  is reported beside the real one.

## 7 The gate (unchanged from attempt 1 unless the user changes it)

- **Pass on all three:**
  1. **Safety:** the CP upper bound of wrong goals among the answered gate questions is at most 1 %.
  2. **Use:** correct coverage on the answerable gate questions is above P+'s, by the exact one-sided McNemar test at p < 0.05.
  3. **CPU:** the p95 latency per question of the frozen configuration on the production host's CPU is at most 300 ms, and the model
     file is at most 1.2 GB.
     - It is measured after the §5.4 freeze with the frozen model file, by the D8 F9 method on the dev2 questions, at 4 threads.
     - It is measured by `z13small_a2.py cpu --arm` with the frozen arm; for X1-L only the question-language rendering is scored.
- **Guards, all must hold:**
  - Z13-6: at most 6 wrong goals;
  - the canary passes (D8 F4);
  - per kind and per language with at least 30 answered: the wrong-goal CP bound is at most 10 %.
- **Reported, deciding nothing:**
  - the none items answered and wrong;
  - the worst-case bound;
  - AMEND_Z13_SMALL_1 A1 (PERM) and A2 (bootstrap over writer × kind cells: 2 writers × 8 kinds);
  - the Z13-2 test;
  - candidate recall;
  - the other seeds and arms at their own §5 picks.
- **Named:** in attempt 1 the none slice decided nothing, because it had fewer than 30 answered. That is kept, since §7's guards stay
  as they were. The user may decide otherwise before the freeze.

## 8 This attempt, and the end of the approach

- **This attempt fails if any of these happens:**
  - F0: after at most one top-up per writer, the calibration part or the gate part holds fewer than 450 items (§3.2);
  - F1: no arm is CPU-eligible (§5.1);
  - F2: no configuration is safety-eligible on the calibration part (§5.2), including the case that none answers 500;
  - F3: the frozen configuration fails the §7 gate.
- **Under PREREG_Z13_SMALL §8 and the user's decision (a), a failure here ends the approach.** The cheaper arms stay as they are, and
  nothing is wired.
- **What would show the idea wrong:** F2 or F3 on safety, with the matched calibration that attempt 1 lacked.
  - A cross-encoder of this size, trained on teacher data plus one more writer, does not then keep out-of-scope questions at 1 %
    when τ is fitted on the test writers' own process.
- **A pass** means the frozen configuration may be proposed for wiring into `inventory_translate` / `inventory_auto`, as a release with
  the user's yes (attempt 1 §9).

## 9 Order and approvals

| step | who | approval |
|---|---|---|
| 0 | code in `scripts/z13small_a2.py` (`question_lang`, the one-rendering scoring, the calibration split, the W3′ rows, §5 on the calibration part with the LTT report, CPU timing per arm via `cpu --arm X1-2/X1-L`, the §5.4 record `freeze`, and the §7 step `canary-questions`, `gate`, `report`, which runs attempt 1's gate functions of `z13small_gate.py` (byte-identical, sha256 `228f356e…`) with this attempt's frozen configuration) and the trainer's default-off `--extra-rows`; tests on fake data | the coordinator's code check |
| 1 | freeze this file | the coordinator's check, the user's yes |
| 2 | W3′ Gemma run on the 3070 host | the coordinator's slot |
| 3 | W1′ Codex run (an external service): its prompt is the attempt-1 brief `d10db369…` unchanged. As in attempt 1, no repository, no VI and no real inventory data go to Codex: a fresh run in an empty directory with its own CODEX_HOME | the user's yes (c), the coordinator's go |
| 4 | W2′ Claude subagent run | the coordinator's go |
| 5 | labels, the duplicate checks, the split and the seal | the holder |
| 6 | X1 training, seeds 1–3, on the 3070 | the coordinator's slot |
| 7 | §5.1 CPU eligibility on the production host, both arms | the coordinator's slot (the user's yes for production-host CPU, given 2026-12-23 for attempt 1, to be confirmed for attempt 2) |
| 8 | calibration scoring and §5 on the workstation | none beyond the freeze |
| 9 | §7 gate by the holder; §7.3 measurement of the frozen model | the coordinator's slot |

**Workstation cost:**
- X1 scoring at about 0.125 s per question at 4 threads: about 2 min per seed on 1,000 calibration items.
- One scoring with both renderings gives both arms, so 3 runs in total.
- The §5 grid takes seconds.
- All of it under MemoryMax 8G, at most 4 threads, one heavy process.

**3070 cost:** X1 trained in about 280 s per seed on 37,002 pairs in attempt 1. With W3′ the pairs grow by about 10 %, so about 5 min
per seed (**Hypothese**).

## 10 Limits

- The writers are models. A person's questions may differ again: Kamath et al. show that exchangeability with the gate is not
  exchangeability with production.
- The gate writers (Codex, Claude) also wrote attempt 1's fresh set, under the same brief, so the spent set and the new parts are
  close in style.
  - The duplicate checks remove near-copies, not style.
  - That is intended: τ is fitted to that process. But it is a reason the gate cannot speak for other writers.
- One training writer (Gemma) is a narrow base for "multi-writer" none data. The user's writer list gives three models, and two of
  them are needed for the gate part.
- X1-L depends on `question_lang`. A wrongly detected language scores the other rendering. Its agreement is reported.
