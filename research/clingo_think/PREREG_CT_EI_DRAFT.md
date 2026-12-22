# PREREG CT EI (DRAFT, NOT FROZEN): verifier-filtered expert iteration on clingo programs

**Status:** draft 2. It is still for the coordinator's check and the user's decision, it is not frozen, and it has no sha256
file. No model has been trained or sampled for it.
- Draft 1 was written 2026-12-09 from 10:20Z (date -u, commit cdcca91c). The coordinator checked it after 10:33Z, and draft 2
  takes in those answers.
- Only the user can release a run. The user released the GPU pre-checks P3 and P7 ("2 ja", 11:56:25Z), pre-checks only. P4 is
  dropped; nothing is frozen and no arm is trained.
- The read-only and code-only pre-checks P2, P5, P6, P8 and P9 were released by the coordinator and are done (§7).

**What exists as code** (clingo 5.8.3 in the CPU host's ct312 venv; tests at 2026-12-09T10:45Z: 36 of 36 pass):
- `ei_verifier.py`: the hardened verifier (ca97b4a8…, after the P3 build fixes); test_ei_verifier.py (92f66d79…), 27 tests.
- `ei_variants.py` (b31f8bad…): arm (c′)'s equivalent variants; test_ei_variants.py (5a787173…), 4 tests.
- `ei_sample.py` (bf3d8675…): temperature sampling for the from-scratch model; test_ei_sample.py (ba7c9418…), 5 tests.
- `ei_verifier_check.py` (d5748b13…), output results_ei/ei_verifier_check_GRP_s0.json (b20eb561…, under 5.8.3).
- `ei_power.py` (433fc093…), output results_ei/ei_power.json (248878da…).
- `ei_blind.py` (bdbc3752…), output results_ei/p8_blind.json (e36c8bc2…).
- `ei_tokenizer_check.py` (1a26e8f8…), output results_ei/p5_tokenizer.json (8c012538…).
- results_ei/variants_s1a_dev.json (7ddc6e69…).

## 0. Sources and what each one carries here

The basis is the report "Wie DeepSeek logisches Denken trainiert" (sections "Den Prüfer härten…" and "Ein vorregistrierbarer
Test…"; the report folder, 2026-12-09 10:06Z) and its notes. Every number this draft relies on was re-read in the primary source on
2026-12-09 (arxiv.org/html, quotes and sections as below).

| Claim used here | Source, place | What it says |
|---|---|---|
| Reset to the start model each round | Havrilla et al., arXiv 2403.04642 §4.1 | "we generate data with the SFT checkpoint but reset training to start from the pretrained base model … this model resetting is crucial" |
| EI beats sparse PPO from SFT | ebd. Table 1 | Llama-2 7B GSM8K maj@1: SFT 0.41, EI 0.48, sparse PPO 0.44; n = 2 rounds from SFT |
| K and temperature | ebd. §3, §4.2, §4.3 | K = 96 at T = 1.0, "filter out incorrect solutions and duplicates"; K = 4 converges "only a few percentage points lower" |
| Iterations, not data size, carried Prover V1 | arXiv 2405.14333 Table 4 (§4.3.3) | miniF2F-test 34.0 → 46.3 % over iterations (pass@128 in Table 4; the abstract says 64 samples: the paper is inconsistent) |
| Gold tasks can be wrong | ebd. §3.3 | "at least 20% of the formal statements … were incorrect" |
| Verifier gaps under RL | DeepSeek-Prover-V2 v2, arXiv 2504.21801 §3.2, App. B | the 7B "skill discovery" was a Lean 4.9.0 apply? bug (report, [Volltext]; not re-read today) |
| No std normalisation | Dr. GRPO, arXiv 2503.20783 §3.1–3.2 | "simply remove the 1/\|o_i\| and std(…) normalization terms" |
| Filter all-0/all-1 groups | DAPO, arXiv 2503.14476 §3.2 | "A zero advantage results in zero policy gradients"; KL term excluded (§2.3) |
| Random- and format-reward controls | Spurious Rewards, arXiv 2506.10947v2 §2.2, §7 | Qwen2.5-Math-7B MATH-500 +21.4 random vs +29.1 ground truth; random and format rewards recommended as baselines |
| clingo version in solver-in-the-loop ASP | arXiv 2512.17093 | "We use clingo v.5.7.1" |
| Power of a paired comparison | Miller, arXiv 2411.00640 §5 | normal-approximation MDE for paired differences; McNemar is not in that paper, so §5 here computes the exact test itself |
| Project pilot signal | VI insight:e622f92f… (user decision 07.12.) | mixed groups P0 3/20, P1 2/20, P2 5/20 (bar 6/20); token entropy per generation at most about 0.014 at T = 1 |
| From-scratch student | the from-scratch session (40), message 2026-12-09 10:22Z (§2) | CT S1A arm G, sizes, accuracies, budget |

## 1. Question and hypotheses

**H1 (primary).** Two rounds of expert iteration (EI) with the hardened clingo verifier as the filter, each round restarting from the
same start checkpoint (2403.04642 §4.1), give higher greedy first-try accuracy on a frozen blind set than SFT of equal training
cost from the same start (arm b against arm a).

**H1c (secondary, Holm).** Adding verified code-made equivalent variants of the gold program (arm c′, the user's choice) for
training questions without any verified student hit raises that
accuracy further (arm c′ against arm b).

**Decision rule, not a hypothesis:** whether GRPO may be pre-registered again (§8).

## 2. Order: stage A before stage B (project rule "small model first")

**Stage A, the from-scratch small model, 10 seeds.** The user decided on 26.11.2026 that the student of solver-verified program
distillation is the from-scratch model (VI insight:33bdc184…). the from-scratch session (40) named the only candidate on 2026-12-09 (read 10:22Z,
its sources in brackets):
- **Model:** CT S1A part A, arm G, 4,838,912 parameters, d 256, 6 layers, 8 heads, RoPE, closed vocabulary of 195 tokens
  (ct-s1a/s1a_train.py:30), maxlen 1,755 (s1a_train.py:93); 20,000 rows, 5,000 steps, batch 32, lr 1e-3.
- **Task:** notation transfer. The prompt gives facts, the rules in arrow syntax and the goal. The target is the same rules as
  a clingo program plus `answer(Y) :- …` and `#show answer/1.`. The model writes the program; it does not infer rules.
- **Accuracy, greedy, of 300 per seed** (results/ct-s1a-3060/run_ct_s1a.log):
  - testI s0–s9: 164, 53, 299, 300, 285, 300, 300, 300, 299, 63;
  - testD5: 9, 0, 3, 0, 3, 2, 1, 0, 2, 4;
  - testD7: 2, 0, 0, 0, 0, 2, 2, 0, 0, 1.
- **What this means for the design** (40's points, taken over):
  - in distribution 7 of 10 seeds are at the ceiling; at depth 5 and 7 the hit rate is near zero;
  - the seeds are bimodal, so the comparison is paired per seed;
  - testI, testD5, testD7 and dev were all read in CT S1A, so a fresh sealed set is needed;
  - the scored weights exist on the 3060 host and nowhere else:
    - 40 found them neither on the CPU host nor in vi-ft-kits (read-only, 10:40:17Z);
    - the 3060 peer then listed all ten, read-only and on the coordinator's request (relayed between 10:48Z and 10:50Z; VI
      status:z12-ei). Hashes and the identity check are in §7 P7;
  - the kit's gpt.py has greedy decoding only (gpt.py:108). Sampling is now `ei_sample.py` (P9, done). K = 8 at T = 1.0 has
    never been measured for this model.
- **Verifier:** the old answer-only check (s1a_eval.py:70–90) is replaced by `ei_verifier.verify`. 40 notes that the guessing
  baseline is 12.5 % (1 of 8 entities, RESULT_CT_S1A.txt), so an answer-only filter would reinforce wrong programs.

**Stage B, Qwen3-0.6B with the CT-S2 GR adapters, only after stage A** and only if stage A is reported (pass or fail). Start
adapters: GR s0/s1/s2, sha256 in ct_rlvr.START_ADAPTER_SHA (542e764e…, a476b5f5…, d8d19b37…), 3 seeds; 5 if the user allows
the cost (§9).
- **Correction (15:34:22Z, date -u):** draft 1 and 2 wrote here that "GR s0" was already right at the first try on 598/600 of
  testI, 599/600 of testT7, 594/600 of testD7 and 560/600 of testD7F4. That was wrong about the model. The eval file behind those
  numbers (z12_l1_results/GRP_s0/eval.json, d6d0030f…) belongs to **GR-P seed 0**, lever 1's adapter trained on the pool
  wordings (its args: adapter runs/GRP_s0/adapter). It is not the CT-S2 GR start adapter of this stage.
  - The ceiling worry rested on the wrong model.
  - P3 measured the real start adapter (CT-S2 GR s0, 542e764e…) on fresh family-4 questions: greedy 0.345 (§11).
- Stage B's training questions and blind set come from family-4 wording (band BF4), the band P3 selected (§11).

## 3. The hardened verifier (built first, as code, with its own tests)

`ei_verifier.verify(item, program)` accepts only if all of these hold. Each refusal names its class.

| Rule | Implementation | Test (test_ei_verifier.py) |
|---|---|---|
| pinned clingo | `clingo.__version__ == CLINGO_PIN`, else `VerifierError` (never a verdict) | test_engine_pin_mismatch_raises |
| no #script / #include / #external | text screen before any clingo call: the only allowed directive is `#show answer/1.`; any other `#` (also in comments), `@`, `"`, `{`, `\|`, `;`, `:~` is refused | test_directives_are_refused_before_clingo_runs (a #script that would write a file: the file is never created), test_forbidden_syntax |
| no answer atoms written in | AST screen: no facts at all (empty body), no `answer/1` head without a variable, no head over an input predicate (p*/q*) | test_answer_written_in_as_fact_is_refused_even_if_right, test_ground_answer_rule_is_refused, test_head_over_input_predicate_is_refused |
| no constants from outside the question | every constant must occur in the gold program; no numbers, arithmetic or function terms | test_constant_not_in_question_is_refused, test_numbers_and_arithmetic_are_refused |
| answer-set equality and count | `-n 2`: exactly one answer set; its answer/1 set equals the gold set (a subset or superset fails) | test_superset_of_answers_fails, test_several_answer_sets_fail |
| unsatisfiable is its own case | zero answer sets → class `unsat`, failure; never "true in all answer sets" | test_unsat_is_its_own_failure_not_vacuous_truth, test_unsat_everywhere_is_refused |
| timeout = failure | all solves in a forked child with a wall-clock limit (10 s) and a 2 GiB address-space limit; a timeout is class `timeout` | test_timeout_counts_as_failure |
| perturbed variants | the same equality against the gold program on 20 random fact sets over the item's predicates and entities (s2_score.random_facts with s2_score.semantic's seed tag; items without `rules.src`, i.e. stage A, use the item's own predicate signatures) | test_right_on_item_but_wrong_on_perturbed_facts_fails, test_signature_facts_for_items_without_src |
| independent audit | `audit()`: 200 denser fact sets from another seed tag | test_audit_accepts_gold_and_is_another_draw |

**Check against existing data** (results_ei/ei_verifier_check_GRP_s0.json; 2026-12-09, 3 min 24 s on the CPU host):
- **Gold programs:** 2,400 of 2,400 accepted by verify(), and 2,400 of 2,400 by the audit (k = 50). Sets: testI, testT7,
  testD7, testD7F4 of Z12 L1.
- **Stored first-try programs of GR-P s0** (2,400; lever 1's adapter, corrected from "GR s0"): verify() agrees with the stored semantic flag on every one (598/2, 599/1, 594/6,
  560/40). No program is accepted that semantic refused, and no semantic-right program is refused.
- **So the hardening refuses nothing the old check accepted on these programs.** It closes gaps that a trained model has not yet
  used (Hypothese: the gaps matter once a filter rewards them).

**Engine version (P2, done):** `CLINGO_PIN = "5.8.3"`, the version of the 3070 training image (train_done.json of the repair,
env) and of the CPU host's ct312 venv, where verification runs (coordinator, 09.12.2026).
- Under 5.8.3 the 27 tests pass (10:39:40Z), and the 2,400-program check gives the same numbers as above
  (results_ei/ei_verifier_check_GRP_s0.json, b20eb561…; run 10:43:25Z, then the home path in its "eval" field replaced by "GRP_s0/eval.json" plus the file's sha256).
- The coordinator first confirmed the pin's refusal: with the old pin 5.8.0, all 27 tests fail under 5.8.3 with VerifierError.
  It then reproduced the check with the pin at 5.8.3.
- 2512.17093 used 5.7.1; we do not follow that.

## 4. Arms (per stage; per seed)

All arms share one start checkpoint per seed, one LoRA configuration (stage B: the CT-S2 one) or one from-scratch optimizer
configuration (stage A: s1a_train.py), the same learning rate and the same card per seed index.
- **(a) SFT control.** From the start checkpoint, SFT on the original training data of the start model, **plus, in the freeze
  candidate, the gold program G of every EI training question** (§11.4, a proposal for the user). It gets the same number of
  optimizer steps and the same number of trained tokens (±2 %) as arm (b) in BOTH rounds together (training compute matched; the
  control is not starved). (b)'s generation cost is reported, not matched (§9). The coordinator confirmed this reading of
  "equally costly SFT" (09.12.2026).
- **(b) Expert iteration, 2 rounds** (the number is fixed in advance):
  - Round r samples K = 8 programs per training question at T = 1.0 from the round-(r−1) model (round 1: the start checkpoint).
    2403.04642 used T = 1.0 and K = 96, and K = 4 cost only "a few percentage points".
  - It keeps the programs that verify() accepts, deduplicated by normalised text, at most 2 distinct per question, shortest first.
  - Then SFT from the **same start checkpoint** (reset, 2403.04642 §4.1) on the original data plus all kept programs.
  - Training questions are drawn from the pre-checked band (§7 P3), seeded; never a blind-set item.
- **(c′) = (b) plus code-made equivalent variants of G** for the training questions with no accepted student program in that
  round. **The user chose (c′)** ("1 code", relayed by the coordinator, 2026-12-09 11:56:25Z), as the coordinator
  recommended by the project rule "code instead of AI".
  - **Why variants and not G:** G is already in (a)'s and (b)'s data, so adding G again would only re-weight the no-hit
    questions. (c′) adds what G lacks: different but equivalent programs, i.e. diversity. The RLVR pilot's suspected gap was
    near-deterministic sampling after SFT on one canonical program per question (token entropy at most about 0.014).
  - **What `ei_variants.variants` does** (seeded per question, up to 2 per question):
    - renames variables per rule (stage A: only the S1A vocabulary's W, X, Y, Z, X1–X6);
    - reorders body literals and rules;
    - introduces an auxiliary relation for one body literal, with a fresh name in s10–s98 that the item does not use.
  - **Checks:** every variant must pass verify(). Test: 120 variants on 40 generated items, all accepted.
  - **CT S1A dev (300 items, already used):** 900 variants, all accepted by verify(), 0 outside the S1A vocabulary
    (results_ei/variants_s1a_dev.json; vocabulary from the 200-step smoke checkpoint of the same data seed).
  - **Cost:** CPU only, no LLM.
- **Not chosen: (c), (b) plus 35B-teacher programs.** The user decided against it (11:56:25Z). It stays here only as a record:
  Qwen4-35B-A3B on the teacher host, problem only, at most 4 tries, verify() decides. Its pre-check P4 is dropped. Its
  tokenizer facts (P5) stay recorded.
- **Shared round 1:** (c′) shares round 1's samples with (b), since the start and the sampling seed are the same.
- **H1c** is stated for (c′) against (b).

## 5. Blind set, metric, test, falsifier

- **Blind set, per stage:** 1,000 items, made by code with a new seed. Stage A uses s1a_data.py's generator; stage B uses
  s2_data.make_item with the held-out templates. All candidate sets are already made and sealed (P8, done):
  - **stage A** (S1A library "ct:lib:s1", new item seeds "ct-ei:blind:A:<band>:<depth>"):
    - blind_A13 (depths 1–3): 58a5a18a…
    - blind_A4: 672183b4…
    - blind_A5: 903af645…
  - **stage B** (family-4 wording, depths 5 and 7, 500 each): blind_BF4 4e5eb5ce…
  - The sets are deduplicated by problem text and by (facts, goal); stage B also by facts and G+facts, against 45 CT-S2/Z12 data
    files. 0 items were dropped for overlap. The stage A check catches a regenerated testI item, so the deduplication works.
  - Gold spot check: 100 of 100 per set accepted by verify().
  - Only the band that P3 selects is opened. The other sets stay sealed and unread.
  - A "new wordings" band for stage B has no set: it would need a wording source that no student has seen.
- **Primary metric (exactly one):** per blind item, the greedy first-try program is accepted by `ei_verifier.verify`
  (engine-pinned, 20 fact sets).
- **Secondary (reported, never decisive):**
  - confident wrong-answer rate: one answer set whose answer/1 set differs from gold;
  - share of runnable programs;
  - pass@8 at T = 1.0 on a seeded 200-item subsample;
  - token entropy per generation;
  - mixed groups per pool (§8);
  - per training question and round: hit (≥ 1 accepted of 8) and "learnable" (hit, but greedy wrong);
  - length distribution;
  - per item, which arm solves it.
- **Test:** per seed, the exact two-sided McNemar test on discordant items (reported).
  - **Pooled:** the exact sign test on all discordant pairs of all seeds, the exact stratified form (under H0 each seed's
    count is Bin(m_s, ½), so their sum is too).
  - **Holm** over H1 then H1c, α = 0.05: H1 is tested at 0.025, and H1c at 0.05 only if H1 holds.
- **Power and X** (ei_power.py; exact, α = 0.025 two-sided, power 0.8): the minimum detectable pooled difference, with the
  discordance ψ (share of items where two arms differ) unknown before the run:

  | stage | seeds × items | ψ = 0.05 | ψ = 0.10 | ψ = 0.20 |
  |---|---|---|---|---|
  | A | 10 × 1,000 | 0.7 | 1.0 | **1.4** |
  | B | 3 × 1,000 | 1.3 | 1.9 | **2.6** |
  | B | 5 × 1,000 | 1.0 | 1.4 | **2.0** |

  (points; per seed alone 2.3 / 3.2 / 4.5.) The cautious column ψ = 0.20 fixes **X = 1.4 points (A), 2.6 (B, 3 seeds),
  2.0 (B, 5 seeds)**. For comparison, EI's gain in 2403.04642 Table 1 is 7 points.
- **Falsifier of H1 (frozen before the first sample):** H1 is refuted if any of these holds:
  1. the pooled difference (b) − (a) is below X, or is not significant at Holm's level;
  2. (b) is strictly ahead of (a) in fewer than ⌈S/2⌉ + 1 seeds (A: fewer than 6 of 10; B: fewer than 3 of 3, or 4 of 5); a tie
     counts as not ahead;
  3. (b)'s pooled confident wrong-answer rate exceeds (a)'s by more than **Y = 2 points**.

  H1c has the same form with (c) against (b).
- **Invalidity rule (not a falsifier):** after each round, code checks every program accepted into (b)'s or (c)'s data:
  - `audit()` (200 dense fact sets);
  - an independent regex for `#`, `@` and ground answer facts.

  If more than max(5, 0.5 % of the accepted programs) fail it, or one forbidden construct is found, the run is **invalid**. It is
  reported as a verifier-gap case (Prover-V2 §3.2), the verifier is fixed by an amendment with a new test, and the run is
  repeated. Every blind item that a final model solves at a depth where its start checkpoint solved none is inspected by hand before any
  report (the teacher check is gone with arm c).

## 6. Where one would see that an assumption is wrong

- **Hit share below the signal check's level in round 1:** if the share of training questions with at least one accepted
  program in round 1 is that low, (b) cannot learn anything new. The result then rests on (c′), and added variants are the lever,
  not self-iteration (report).
- **Accuracy rises, pass@8 does not:** that is DeepSeekMath's "sharpened only" pattern. If pass@8 rises too, it is a real gain.
- **(a) gains as much as (b):** then the gain is more training, not filtering.
- **Gains concentrated on the weak seeds** (stage A s0, s1, s9): the bimodal seeds can carry the pooled test alone. So the
  per-seed count (falsifier 2) is binding.

## 7. Pre-checks before any freeze (who does what; state at commit 6d40bfb9, 2026-12-09T10:47:53Z)

| # | Pre-check | Host / card | State |
|---|---|---|---|
| P1 | verifier tests + check against existing data | CPU host | **done** (§3) |
| P2 | clingo version where verification runs; set the pin; rerun P1 under it | CPU host (ct312 venv), 3070 image log | **done**: pin 5.8.3 (§3) |
| P3 | student hit rate per training question, details below | 3060 / 3070 | **released** by the user ("2 ja", 11:56:25Z) |
| P3 rule | the band is the shallowest one where the median seed's greedy accuracy is ≤ 0.8 AND its hit share is ≥ 0.10 AND its learnable share is ≥ 0.05; else the stage is not frozen and goes back to the coordinator | – | fixed now |
| P4 | teacher pass@4 | – | **dropped**: the user chose (c′), 11:56:25Z |
| P5 | teacher tokenizers against Qwen3-0.6B's tokenizer.json | CPU host + teacher host, read-only | **done**, see below |
| P6 | is Apertus still on the teacher host? | teacher host, read-only | **done**: no |
| P7 | start checkpoints, details below: listed by the 3060 peer; reproduction check pending | 3060 / 3070 | **released** by the user (11:56:25Z; eval only) |
| P8 | generate and seal the blind sets; spot-check 100 gold programs each with verify() | CPU host | **done** (§5) |
| P9 | sampling code for the from-scratch model, with a test that T → 0 reproduces greedy | CPU host | **done**: ei_sample.py, 5 tests (T = 0 equals gpt.greedy token for token; T = 1e-4 too; seeded; entropy rises with T) |

**P3/P7 execution (2026-12-09, released 11:56:25Z):**
- **Training questions** (ei_p3_questions.py, tag "p3", deduplicated also against the sealed blind sets):
  - p3a_questions.jsonl, 300 = 100 per band: bbafdcf5…
  - p3b_questions.jsonl, 200, family 4, depths 5 and 7: 9ca00ccc…
  - Gold accepted by verify(): 300/300 and 200/200 (results_ei/p3_questions.json).
  - ei_blind.py with tag "blind" still reproduces the four sealed shas after its parametrisation (checked before 12:02Z).
- **Stage B:** runs on the 3070 since 2026-12-09T12:04:57Z (date -u in the run log; run_ei_p3b_3070.sh, ei_p3b_qwen.py).
  - Generation only, GR s0, adapter sha checked inside, hard stop 13:19:57Z.
  - Smoke test 12:04:18–12:04:42Z: 2 questions, 17 s, 8 samples each with entropy (structure only).
- **Stage A:** kit ct-ei-p3a (run_ei_p3a_3060.py, ei_sample.py, ei_p7_check.py, p3a_questions.jsonl, code.sha256, README).
  The coordinator pushes it to the 3060 peer.
  - P7 for s0–s9 first; then P3 on the first passing seed of (1, 9, 0) and of (4, 2, 8).
  - Dry run on the CPU host with the 200-step smoke checkpoint: 4 questions; plumbing only, not a result.
- **Scoring:** ei_p3_score.py, 4 tests in test_ei_p3.py, run on the CPU host by the coordinator first (verification never runs on
  the generating hosts).
- **Verifier hardening found while building:**
  - verify() now uses forkserver when the parent has threads, e.g. after torch was imported. fork could deadlock there and would
    count as a timeout.
  - The clingo parser's stderr messages are silenced; the refusal class is unchanged.
  - 40 tests pass.

**P3, student hit rate** (per training question: the share with ≥ 1 accepted of K = 8 at T = 1.0, the "learnable" share, token
entropy, distinct programs):
- Stage A: 100 questions × depth bands 1–3, 4, 5 × seeds {s1, s4}, on the **3060** (synthetic data).
- Stage B: 200 questions × the family-4 band × seed 0, on the **3070**.
- The training questions are made by code with their own seed, never from a blind set.

**P5, tokenizers** (results_ei/p5_tokenizer.json, 10:40:22Z):
- Both 35B-A3B teachers on the teacher host have 248,320 entries against Qwen3-0.6B's 151,669: Qwen4-35B-A3B Q8_0 (pre-tokenizer
  "qwen4") and Qwen3.6-35B-A3B UD-Q4_K_XL ("qwen35").
- Only 281 of Qwen3-0.6B's ids carry the same string. tokenizer.json sha256 aeb13307…, as VI insight:72cb887f… and
  insight:dc4ad204… stated.
- So logit-level distillation is ruled out, and text-level (c) is not affected.
- Stage A: (c′)'s variants fit the 195-token S1A vocabulary: 0 of 900
  outside (§4).

**P6, Apertus** (10:40:05Z, read-only; folder and container list only):
- The model folder of the teacher host holds no Apertus GGUF, and no Apertus container runs. "apertus" occurs only in llama.cpp
  source and template files.
- This matches the VI (folder removed on 04.12., insight:42574adab…).
- The running LLM containers are llama-qwen4 (Qwen4-35B-A3B Q8_0, /qwen4), llama-35b (Qwen3.6-35B-A3B), llama-embed and
  llama-rerank.

**P7, start checkpoints:**
- **Stage A: verify, do not retrain.**
- **The checkpoints:** the 3060 peer's read-only listing (coordinator relay between 10:48Z and 10:50Z; nothing was copied, pushed or
  started) shows `ct-s1a/runs/G_sN/G_sN.final.pt`, each 19,384,565 bytes, next to G_sN.eval.json, G_sN.train.json, job.log and
  ckpt/.
  - The peer dates the files "2025-11-25 10:05Z … 2025-11-26 00:39Z". The year is probably a typo for 2026; unchecked.
  - sha256 as listed:

  | seed | sha256 of G_sN.final.pt |
  |---|---|
  | s0 | 61562163db840693311c7f65de204c22c6dc1d44255dde4d35902f146b29f69f |
  | s1 | 58af9662e67b7badeb3f4ee66bf1066ec32d7b5ef8d0a49206f6f302fe3a3c5d |
  | s2 | 3517ece602516c9655a7930c219268cf444d2db397c1a3638561f6dce0db2896 |
  | s3 | 90bff114043d30e0f6fbae2fc9794862463b86bee96c416700d9a97f68e9775d |
  | s4 | 928896b3891cf35fd04839cba300c3932408426f981f57a9211f5201a4f5627b |
  | s5 | 0ad60c33efd568950a77fd79c48b81d9645aa1623697fcb09413248da13ceac1 |
  | s6 | 5c5532b2935df7977e1feaf161cfb37bb4baeb558589d5d4ec17262a4ffb5748 |
  | s7 | 13bcf0f059b75ee4701e3fbe09c44c845ea385a54c5b697e4b4986e6f805d248 |
  | s8 | ed1d655437c9e1d7220d8472f0c5f68d59ebd197ee8bcbd121a7b4355226c226 |
  | s9 | 41b9c2c262c508ff2f212b83bc72589f9a4dec0516277ee534302e825738cf77 |

- **Identity check (fixed now):** no sha of the weights was recorded at scoring time (vi-ft-kits results/ct-s1a-3060 and
  STATUS.md hold none), so identity is shown by reproduction.
  - On the 3060, with the kit's own s1a_eval.py, each G_sN re-evaluates the scored S1A sets dev, testI, testD5 and testD7.
  - It passes only if every per-seed solved count equals the published one (run_ct_s1a.log; testI s0–s9 = 164, 53, 299, 300,
    285, 300, 300, 300, 299, 63) AND the per-item first-try program text equals the published G_sN.eval.json.gz for at least
    99 % of the items. The 1 % margin is for possible GPU non-determinism; the counts allow none.
  - A seed that fails is not used as a start. It is retrained only with the user's yes.
  - From then on, the listed sha256 is the pin of each start checkpoint, and every EI run checks it before loading.
- Reading the S1A sets again is allowed: they were already read and scored in CT S1A. No EI blind set is touched.
- Stage B: check the GR adapter shas on the 3070 host (read-only).

**Cost and duration of the three waiting pre-checks** (all Schätzung unless marked):

| Pre-check | GPU time | Wall clock | Basis |
|---|---|---|---|
| P3 stage A | ≈ 0.4 h on the 3060 (4,800 samples) + CPU verification ≈ 3 min | ≈ 0.5 h, **plus ≈ 0.8 h first if s1 and s4 must be retrained** | 40: 8,000 samples ≈ 40 min (extrapolated); verification measured 4,800 verify() + 2,400 audits in 204 s |
| P3 stage B | ≈ 0.25–0.35 h on the 3070 (1,600 samples + 200 greedy) | ≈ 0.5 h with model load | smoke test 9.8 s per step for 16 samples incl. update (upper bound 0.6 s per sample) |
| P7 stage A | ≈ 0.7 h on the 3060: 10 × ≈ 4 min of eval (40's measured job of 27.6 min minus 1,386–1,426 s of training ≈ 4 min per seed, derived) | ≈ 1 h | 40's message 10:22Z; the peer's listing |
| P7 stage B | none (sha check) | minutes | – |

## 8. GRPO reopening rule (decision rule, fixed now)

After round 2 of each stage, the pilot's signal check is repeated on the final (b) model of seed 0. That is 20 groups of 8 per pool:
stage B uses the pilot's P0–P2; stage A uses its own three depth bands.
- **GRPO may be pre-registered again only if** at least 2 of 3 pools show ≥ 6/20 mixed groups **and** the mean token entropy
  per generation is above the pilot's (about 0.014, measured with the same code).
- **Then the new GRPO prereg must have:**
  - KL coefficient 0;
  - advantages without standard-deviation normalisation and without per-response length normalisation (Dr. GRPO §3.2).
    `ct_rlvr.advantages` currently divides by the std and must change;
  - all-0 and all-1 groups filtered (DAPO §3.2);
  - control arms with random reward (Bernoulli 0.5, ct_rlvr.reward_r) and with format-only reward (ct_rlvr.reward_f;
    Spurious Rewards §2.2, §7).
- **Otherwise GRPO stays dropped,** and that is recorded.

## 9. Cost per arm (GPU hours; superseded by the measured numbers in §11.6)

The table that stood here (drafts 1–2) rested on two Schätzungen. The P3 runs measured both:
- stage A sampling is much faster than estimated: 300 questions × 9 programs in about 2.5 min per seed;
- stage B sampling is slower: 8.75 s per question for 1 greedy + 8 samples.

§11.6 gives the cost from these measurements.

Plus the one-off costs:
- (c′): none beyond CPU minutes;
- stage A start checkpoints: they exist (P7). A retrain, about 4 h on the 3060, is needed only for seeds that fail the
  reproduction.

Cards and hosts:
- **3070:** free for research.
- **3060:** only synthetic or public data. Both stages qualify: code-generated items, the public Qwen3-0.6B, and adapters and
  variants made from synthetic data. No VI data enters.
- **CPU host:** verification, audit, blind sets and analysis (CPU, ≤ 8 heavy processes).
- **Teacher host:** not used (arm c not chosen).

## 10. Limits named now

- Stage A's task is notation transfer of given rules, not rule finding. A gain there says nothing about reading prose (stage B).
- The verifier's perturbed variants test agreement with the gold program on 20 fact sets, which is not equivalence.
  The audit raises it to 220, still a sample.
- Generation cost is reported, not matched. A reader who wants matched total compute must compare the cost table, not the
  accuracy alone.
- One temperature, two rounds: 2403.04642 reports convergence "after at most four rounds" (App. B), so two rounds
  may under-state EI.
- No paper we read trains a model under 2B with EI on ASP. A null result is new evidence too (report).

## 11. Freeze candidate (2026-12-09; pre-check results and the design they fix)

**Stage A is FROZEN in PREREG_CT_EI_A.md** (the user's "Ja, so starten", relayed 2026-12-10 08:58:20Z, with control (a) on gold G
and falsifier 2 strict). Where they differ, that file holds for stage A. **Stage B below stays a DRAFT** ("Erst nach Stufe A"):
it is decided only after stage A's recounted result.

Everything in this section waits for the user's yes. Nothing is trained before it.

### 11.1 Pre-check results

Recounted first by the coordinator (session d3, from 1f), then by af with the same frozen code. Every number below agrees
(results_ei/p3a_score.json, results_ei/p3b_score.json; P7 per-seed check outputs in the 3060 results).

**P7, the start checkpoints** (3060, 2026-12-09 12:07:33–13:00:45Z; vi-ft-kits 291bc4e, 36 hashes OK):
- All ten CT S1A G checkpoints pass.
- In testI, testD5 and testD7 the solved counts are equal to the published ones.
- The re-run first-try program is identical to the published one in 900 of 900 items per seed.
- So the listed sha256 (§7) are the scored checkpoints.

**P3, stage A** (3060, 13:00:45–13:05:46Z; 100 questions per band, K = 8, T = 1.0):

| band | seed | greedy | hit share | learnable share | mixed groups | distinct of 8 | token entropy mean / max |
|---|---|---|---|---|---|---|---|
| A13 (depths 1–3) | s1 | 0.10 | 0.38 | 0.32 | 0.38 | 7.42 | 0.055 / 0.132 |
| A13 | s4 | 0.93 | 1.00 | 0.07 | 0.65 | 2.20 | 0.009 / 0.017 |
| A4 | s1 | 0.00 | 0.03 | 0.03 | 0.03 | 7.70 | 0.064 / 0.140 |
| A4 | s4 | 0.03 | 0.04 | 0.01 | 0.03 | 4.84 | 0.021 / 0.049 |
| A5 | s1 | 0.00 | 0.00 | 0.00 | 0.00 | 7.90 | 0.074 / 0.150 |
| A5 | s4 | 0.00 | 0.00 | 0.00 | 0.00 | 6.64 | 0.036 / 0.076 |

- By the P3 rule, A13 qualifies (median over the two seeds: greedy 0.515, hit 0.69, learnable 0.195) and is selected.
- A4 (0.015 / 0.035 / 0.02) and A5 (all 0) do not qualify.
- No sample hit the token budget.

**P3, stage B** (3070, 12:04:57–12:34:07Z; GR s0, 200 family-4 questions at depths 5 and 7):
- greedy 0.345, hit 0.49, learnable 0.145, mixed groups 0.235;
- distinct samples 2.8 of 8; token entropy mean 0.0082, max 0.022; 0 budget hits.
- BF4 qualifies and is selected.

### 11.2 What the numbers fix

- **Blind sets:** stage A **blind_A13** (58a5a18a…), stage B **blind_BF4** (4e5eb5ce…). blind_A4 and blind_A5 stay sealed and
  unused.
- **EI training questions** (ei_train_questions.py; tag "train"; deduplicated against the students' data, every blind set and
  the P3 samples; gold verified 1,000/1,000 and 2,000/2,000; results_ei/train_questions.json):
  - stage A train_A13.jsonl, 1,000 questions, 7cc3912f…;
  - stage B train_BF4.jsonl, 2,000 questions, 1dcc3a35…. Each round uses a seeded sample of 1,000 of them (tag
    "ct-ei:train:B:sample"), as the cost in §11.6 assumes.
- **X** (§5, ψ = 0.20, 1,000 blind items per seed): **stage A 1.4 points** (10 seeds); **stage B 2.6 points** with 3 seeds, or
  2.0 with 5. **Y = 2 points.**
- **Stage A works in distribution.** A13 is the depth range of S1A's own training data. A gain there says nothing about depth 4 or
  more, where P3 found almost no hit (A4 hit 0.03–0.04, A5 0). EI cannot start there without another lever. That is a finding,
  stated now.
- **Entropy:** the strong stage A seed (s4, 0.009) and the stage B start adapter (0.008) sample about as narrowly as the RLVR
  pilot did (at most about 0.014). The weak seed s1 does not (0.055).

### 11.3 Seeds: the spread and how stage A treats weak seeds

- **The spread** (coordinator's caveat): on A13 the two P3 seeds differ hugely. s1 is right greedily on 0.10 with 0.32
  learnable; s4 on 0.93 with only 0.07 learnable. The two-seed median (0.515) describes neither.
- **The strata, fixed now from the published CT S1A testI counts** (before any EI number exists):
  - weak = testI < 200 of 300: s0 (164), s1 (53), s9 (63);
  - strong = the other seven (285–300).
- **Rule:**
  1. All ten seeds stay. No seed is dropped or added because of an EI outcome.
  2. The primary test stays the pooled exact test over all ten seeds (§5).
  3. Falsifier 2 stays as frozen: (b) must be strictly ahead in at least 6 of 10 seeds, and a tie counts as not ahead.
  4. Reported, not decisive: the pooled test within each stratum, and the per-seed table.
- **Named risk (Hypothese, from s4's learnable share of 0.07):** the seven strong seeds have little room. H1 can therefore be
  refuted by falsifier 2 even if the weak seeds gain a lot. That outcome would be reported as "EI helps only where the start
  model is weak", not as a pass.
- **The alternative, not proposed:** count only seeds with at least 10 discordant blind items. It would weaken the falsifier after
  P3 was seen, so it is left to the user and not recommended.

### 11.4 The control arm (a): proposal for the user

- **The problem:** our items are code-made, so the gold program G exists for every EI training question. If (a) trains only on
  the original data, (b) gains two things at once: verified self-written programs, and the band's question texts, which (a)
  never sees. The comparison would not isolate the filter.
- **Proposal:** (a) trains on the original data plus G for every EI training question of the round, with the same steps and
  tokens as (b)'s two rounds together. H1 then asks whether verified self-generated programs beat the code's gold programs for
  the same questions at equal training cost.
- **The draft-2 control** (original data only) would be the weaker comparison. It would make a pass easier and less
  informative.

### 11.5 Training settings (fixed by the freeze; the code is written and tested before the first step, its sha by amendment)

- **Stage A** (from-scratch, 3060):
  - continued training from G_sN (the pinned checkpoint), keeping its closed vocabulary; s1a_train.py gets an `--init` option;
  - AdamW, weight decay 0.01, gradient clip 1.0, batch 32, 5 % warm-up, then cosine;
  - **lr 3e-4.** Schätzung: a third of S1A's 1e-3, because training continues from a converged checkpoint.
  - **1,000 steps per round** on train_G (20,000 rows) plus the round's added rows;
  - (a): train_G plus G of train_A13, until its trained tokens equal (b)'s two rounds (±2 %).
- **Stage B** (Qwen3-0.6B, 3070):
  - continued LoRA training of the GR adapter of the seed, with the CT-S2 GR recipe's frozen settings (s2.py cmd_train);
  - **750 steps per round** on the CT-S2 GR training rows plus the round's added rows;
  - (a) the same way, token-matched to (b)'s two rounds.
- **Sampling:** K = 8, T = 1.0, no top-k/top-p (stage B), seeded per seed, round and question. At most 2 distinct accepted
  programs per question, shortest first. A sample that hit the token budget is never accepted.
- **Evaluation:** greedy on the selected blind set, verify() decides. pass@8 at T = 1.0 on a seeded 200-item subsample.

### 11.6 Cost from the measurements

Measured anchors:
- stage A sampling: 300 questions × 9 programs in about 2.5 min per seed (P3, 3060), so about 8.4 min per 1,000 questions;
- stage A training: 1,386–1,426 s per 5,000 steps (S1A), so about 0.08 h per 1,000 steps;
- stage A eval: about 4–7 min per seed (P7 re-runs);
- stage B sampling: 8.75 s per question (P3, 3070), so about 2.4 h per 1,000 questions;
- stage B training: 5,228 s per 750 steps (repair).

| | Stage A per seed (3060) | Stage A, 10 seeds | Stage B per seed (3070) | B, 3 seeds | B, 5 seeds |
|---|---|---|---|---|---|
| (a) SFT, both rounds' steps | 0.16 h | 1.6 h | 2.9 h | 8.7 h | 14.5 h |
| (b) 2 × (sampling 1,000 questions + SFT) | 0.44 h | 4.4 h | 7.8 h | 23.4 h | 39 h |
| (c′) extra (round 1 shared; variants on the CPU) | 0.30 h | 3.0 h | 5.3 h | 15.9 h | 26.5 h |
| eval (greedy 1,000 + pass@8 on 200) × 3 arms | 0.3 h | 3 h | 2.1 h | 6.3 h | 10.5 h |
| **total** | **≈ 1.2 h** | **≈ 12 h** | **≈ 18 h** | **≈ 54 h** | **≈ 91 h** |

All Schätzungen, extrapolated from the measured anchors. Verification runs on the CPU host and costs minutes per round.

### 11.7 Open for the user before a freeze

1. **Control arm (a):** with the gold programs for the same questions (recommended), or the original data only?
2. **Stage B seeds:** 3 (about 54 GPU-h on the 3070) or 5 (about 91 GPU-h)?
3. **Falsifier 2 for stage A:** keep it strict as frozen (recommended), accepting the risk named in §11.3?
4. **The freeze itself:** stage A first (about 12 GPU-h on the 3060). Stage B starts only after stage A is reported.

## 13. Stage B resources (DRAFT for the user's decision sheet; written 2026-12-10 after 11:06Z, nothing runs)

The user decided around 11:05Z, relayed by coordinator d3 (VI insight:003c7708…):
- no RunPod budget until stage A is recounted;
- stage B may use the weekend research window on the AMD host, and that window "may be overrun".

### 13.1 Speed: measured on the 3070, estimated on the AMD host

| | RTX 3070 (measured) | AMD Strix Halo gfx1151, ROCm, fp32 (estimate) |
|---|---|---|
| LoRA training, Qwen3-0.6B | 7.83 M tokens in 5,228 s = **≈ 1,500 tokens/s** (repair train_done.json, 750 steps) | **≈ 310 tokens/s** (AGENTS.md runbook, measured 14.11.2026 at batch 1 with long sequences; our batching differs, so this is a Schätzung) |
| greedy + 8 samples per question | **8.75 s** (P3 stage B, 200 questions) | no measurement; **≈ 15 s** (Schätzung: decoding bound by memory bandwidth, about 256 against 448 GB/s) |
| one training round (750 steps, ≈ 7.8 M tokens) | 1.45 h | ≈ 7.0 h |
| one sampling round (1,000 questions) | 2.4 h | ≈ 4.2 h |
| **one seed, all arms** (§11.6) | **≈ 18 h** | **≈ 60 h** ((a) 14 h + (b) 22 h + (c′) 18 h + eval 4–8 h) |

A 20-minute measurement on the AMD host would replace both estimates: 20 training steps plus 20 questions sampled, in the
first research window after the user's yes. It is not needed if the AMD host is not used (§13.4).

### 13.2 The AMD host's calendar

- **Window:** weekdays 16:00–07:00Z plus weekends.
- **Z17's bookings** (VI insight:5ce059be…): Saturday 12.12. 08:00–14:00Z (dev check); Sunday 13.12. 08:00–18:00Z (stage 3, only
  after a go and the user's yes). Z17 uses /qwen35b and /qwen4, so stage B must not run then.
- **Usable from Friday 11.12. 16:00Z to Monday 14.12. 07:00Z** (correction 11:07:41Z: an earlier version said Friday 12.12. to Monday
  15.12., but Friday is the 11th, checked with date -d): 63 h, minus Z17's 6 h (Saturday) and 10 h (Sunday, if it goes),
  leaves **47–57 h**.
- **Conclusion:** one AMD seed (≈ 60 h, Schätzung) does not fit even then, unless it overruns into Monday's production hours. The
  user allowed overrunning, but production would then run without the stopped services (§13.3).

### 13.3 Memory and services on the AMD host (read-only, 2026-12-10T11:06Z)

- **Now:** RAM 124 GB, 40 GB available; GTT 69.9 of 104 GiB used.
- **Running:** llama-qwen4 (Qwen4-35B-A3B Q8_0, /qwen4), llama-35b (Qwen3.6-35B-A3B, /qwen35b), llama-embed and llama-rerank
  (the VI's live search), plus nginx, openwebui, searxng and vibemk.
- **Memory:** VI insight:df4dccd9… (18.11.) found llama-35b did not fit next to an AMD fine-tuning stage (MemAvailable 4.8 GB).
  A 0.6B LoRA with sequences of about 1,000 tokens needs far less than that run's 6,000-token rows. *Hypothese:* it fits into
  today's about 34 GiB of free GTT.
- **The real risk:** VI insight:14a342cc… (18.11.). Long ROCm training kernels coincided with GPU ring timeouts that crashed
  llama-server containers (Vulkan ErrorDeviceLost), embed among them. That was co-occurrence, not a controlled test.
- **What would have to stop, if the AMD host is used:**
  - **llama-35b** and **llama-qwen4**, for the whole stage-B run on that host (≈ 60 h per seed, Schätzung), and in any case
    outside Z17's windows. They are restarted and probed with a trivial request after the run (procedure in insight:df4dccd9…).
  - **llama-embed** and **llama-rerank** keep running, because the VI search needs them. Named risk: a ring-timeout restart
    of these two during the run.
  - Stopping and starting these services needs the user.

### 13.4 Seeds and what runs where (proposal)

- **3 seeds, NVIDIA only (recommended):**
  - **RTX 3070:** s0, then s2, about 18 h each.
  - **RTX 3060:** s1, after stage A has finished. Stage B's data is synthetic and the model public, so the 3060 is allowed.
    Schätzung about 22 h, since the 3060 is slower than the 3070; unmeasured.
  - **Wall clock:** about 36 h. The AMD host is not touched and no production service stops.
- **5 seeds:**
  - 3070: s0, s2, s3; 3060: s1, s4.
  - Wall clock about 54 h on the 3070 and about 44 h on the 3060 (Schätzung).
  - Optionally one seed on the AMD host over the weekend instead of the 3070's third, with the stops of §13.3. Because of the
    ≈ 60 h it would overrun into Monday production; not recommended.
- **Precondition for all of it:** stage B's EI loop for Qwen (the analogue of run_ei_a_3060.py) is not written yet. It is
  written and tested before the stage-B freeze, which needs stage A's recounted result and then the user.
- **Other bookings take precedence:** bookings on the 3070 (for example qread3's night window, if it uses that card) and the
  3060's stage A run come first. The coordinator holds those calendars.

