# PREREG CT EI B (FROZEN 14.12.2026): expert iteration on Qwen3-0.6B against SFT on gold at equal total trained tokens

**Status:** FROZEN on 14.12.2026: draft 3 (§7: the two measured timing smokes; all three seeds on the RTX 3070 by the user's
decision of 14.12.2026), checked by the coordinator. sha256 in PREREG_CT_EI_B.sha256, code in CODE_CT_EI_B.sha256. No model has
been trained or sampled for it.
- **The user's yes:** stage B, on the afternoon decision sheet of 13.12.2026 (item 4). The coordinator relayed it after date -u
  16:08:05Z, with one condition: a frozen prereg first.
- **What it builds on:**
  - PREREG_CT_EI_DRAFT.md §4–§5, §11 and §13 (design and cost of stage B);
  - the stage-B code draft 049f4d11 (10.12.2026);
  - the lessons of EI-A1 (PREREG_CT_EI_A_AMEND1.md, RESULT_CT_EI_A1.md 8d1c3c6c).
- **What this file changes:** where it differs from PREREG_CT_EI_DRAFT.md, this file holds for stage B.
- **Seeds and hosts** were set by the user on 10.12.2026 (VI insight:cca4fd95…): 3 seeds, NVIDIA cards only.

## 0. What EI-A1 taught, and how stage B takes it in

| EI-A1 finding (source) | Stage B |
|---|---|
| The old verify() let wrong programs through: finding D1 of RESULT_CT_EI_A.md, and 98 of 1,136 different mutants escaped it (Amendment 1 §1.2) | **the stage-B verifier** ei_b_verify.verify (verify_informative with **n = 200** informative sets within 1,200 draws, §8a) in the loop and in the primary metric; audit2 behind the invalidity rule; pre-checks V1–V3 (§8) on stage-B data |
| More steps on gold data beat EI by far: a2 − a = +24.488 points, b − a2 = −22.225 points (RESULT_CT_EI_A1.md, Limits 1) | **Primary control a_tot: equal TOTAL trained tokens** (b1 + b2). The control at equal final steps (a_fin, EI-A1's primary) is reported only |
| The frozen hand check was not done by the scorer (RESULT_CT_EI_A1.md, Hand check) | The hand check is a tool (ei_b_handcheck.py) with a fixed sample and a stop rule (§6) |
| The power model's discordance 0.20 was optimistic on single seeds (RESULT_CT_EI_A1.md, Limits 4) | X = 2.6 is kept and the limit is named (§5) |

## 1. Question and hypotheses

**Question.** Does training on verified self-generated programs (expert iteration, EI) beat training on the code's gold programs
for the same questions, when both get the same total number of trained tokens?

**H1 (primary).** Arm b (EI, 2 rounds, reset to the start adapter each round) has a higher greedy first-try accuracy on the blind
set than arm a_tot (SFT on gold at equal total trained tokens).

**H1c (secondary, tested only if H1 holds: fixed sequence).** Arm c′ (b plus verified code variants of G for questions without a hit) beats arm b.

**Expectation, stated before data (Hypothese):** b does not beat a_tot. On the from-scratch model, EI lost by 22.2 points at equal
total steps (RESULT_CT_EI_A1.md). The test stays directional for b, as frozen in stage A, and §5 has a row for the opposite
outcome.

**Terms (one meaning each):**
- **Trained tokens:** all tokens (prompt and target) of all rows of all optimizer steps, as `ei_qwen.train` counts `ntok`.
- **Equal total:** a_tot's trained tokens are within ±2 % of b1's plus b2's.
- **Equal final:** a_fin's trained tokens are within ±2 % of b2's.
- **Correct:** the greedy program did not hit the token budget, and the stage-B verifier (ei_b_verify.verify, n = 200) accepts it.
- **Uninformative question:** a question whose gold program answers something on fewer than 200 of up to 1,200 dense fact
  sets drawn with the verifier's tag (§4).
- **Confident wrong:** refused with exactly "answer set differs on item facts", i.e. one answer set with a wrong answer/1 set.
- **Ahead:** a seed's accuracy for the new arm is strictly higher than for the old arm. A tie is not ahead.
- **Discordant item:** an item that one arm of a pair gets correct and the other does not.

## 2. Material (all pinned)

**Data:** synthetic or public only, which the 3060 rule requires. No VI data enters.

| What | File | sha256 | Origin |
|---|---|---|---|
| base model | Qwen/Qwen3-0.6B, revision c1899de289a04d12100db370d81485cdf75e47ca | (HF revision) | public |
| start adapters | CT-S2 GR s0 / s1 / s2, adapter_model.safetensors | 542e764e… / a476b5f5… / d8d19b37… (ct_rlvr.START_ADAPTER_SHA) | LoRA trained on code-made CT-S2 data |
| replay rows | train_GR.jsonl, 12,000 rows (CT-S2) | 97504bbb39bb40bbabb2823daccec2aa34d75caa8df72ea7586bfc92961954b5 | code-made |
| EI training pool | train_BF4.jsonl, 2,000 family-4 questions, depths 5 and 7 | 1dcc3a35ba8b7cc05fa79d4cd8b9ef92b8d080b8bf5e3cd8e5c8f7e4ef53dc0c | code-made (draft §11.2) |
| blind set | blind_BF4.jsonl, 1,000 family-4 questions, depths 5 and 7 (500 each) | 4e5eb5ce17f0446538af5b0ced67890b75dc1f92ca3273011d39d496308dd9cf | code-made, sealed (draft §5, P8) |
| calibration programs | p3b_s0.jsonl: GR s0's greedy and 8 samples on the 200 P3 questions | 8183b495ede2ede3c6eee3db565430513a2840948a78ba70700b4f5c2cb1dbd0 | pre-check P3, 09.12.2026 |
| P3 questions | p3b_questions.jsonl | 9ca00ccc3add39e7f847ffdf5004a3bcdd0f4fddef06f1673292b16986c7c4da | code-made |

- **Training questions:** a seeded 1,000 of train_BF4 (tag "ct-ei:train:B:sample"). It is the same sample for every seed and
  round.
- **Disjointness:** train_BF4 against the blind set, the students' data and the P3 samples, checked when they were built
  (draft §11.2, results_ei/train_questions.json). This prereg adds no new set.
- **Engine:** clingo 5.8.3 (pin, draft §3).
- **Software:** torch 2.7.1+cu128, transformers 5.23.0, peft 0.21.3. These are the 3070 image's versions (p3b_s0.jsonl.meta.json)
  and the 3060's for kit42 (vi-ft-kits results/kit42-*).

## 3. Procedure per seed (run_ei_b.py; one seed per call)

1. **Checks:** the code's sha256 (code.sha256), the clingo version, and the start adapter's sha256 against the pin. Any mismatch
   stops the run.
2. **Arm b, round 1:** K = 8 samples per training question at T = 1.0 from the start adapter. No top-k or top-p; budget 384
   tokens; the seed tag is "ct-ei:B:s<seed>:r1".
   - The stage-B verifier decides on each distinct sample that did not hit the budget.
   - Before round 1, uninformative training questions are removed from the sample for every arm, and counted in the log (§4).
   - At most 2 distinct accepted programs are kept per question over the rounds, shortest first in tokens.
3. **b1:** the START adapter continued on train_GR plus the kept programs: 750 steps, 16 rows per step, lr 2e-4, warm-up 5 %
   then cosine, clip 1.0, fp32 (the CT-S2 GR recipe).
4. **c1:** like b1, plus 2 code variants of G (ei_variants) for every training question without an accepted program in round 1.
5. **Round 2, arm b:** 8 samples from b1; keep over rounds 1 and 2; **b2** = the START adapter (reset) continued on train_GR
   plus the kept programs, 750 steps.
6. **Round 2, arm c′:** 8 samples from c1; keep over rounds 1 and 2; **c2** = the START adapter continued on train_GR plus the
   kept programs plus 2 variants for every question still without a hit, 750 steps.
7. **a_tot (primary control):** the START adapter continued on train_GR plus the gold G of all 1,000 training questions, for as
   many steps as `plan_steps` needs to reach b1's plus b2's trained tokens. Seed tag "ct-ei:B:s<seed>:a".
8. **a_fin (reported only):** the same rows, the same batch order and the same seed tag as a_tot, token-matched to b2 alone. So
   a_tot and a_fin share their first batches and differ only in steps, the token target and the length of the cosine schedule.
9. **Evaluation:** start, a_tot, a_fin, b (= b2) and c′ (= c2) answer the blind set greedily, and give 8 samples at T = 1.0 on a
   seeded 200-item subsample (tag "ct-ei:B:pass8:s<seed>").
10. **Outputs:** the run writes SHA256SUMS and SHA256SUMS_WEIGHTS. Adapters stay on the host; only their hashes travel.
    STOP-EI-B.md next to the kit ends the run between steps, and the run resumes at file level.

## 4. Blind set, exclusion, metric

- **Exclusion (the coordinator's decision, 13.12.2026, before the freeze and before any result):** blind item
  **ei-blind-BF4-D5-0** is dropped from every arm and seed. So n = 999 per seed, and the scorer's `EXCLUDED` holds exactly
  this id.
  - **Deviation, named:** just before 16:10:28Z (date -u directly after), while checking the data format, I printed the first
    ~1,500 bytes of blind_BF4.jsonl (sha 4e5eb5ce…). That is this item's D trace, G, answer and facts.
  - No model saw it. Nothing in this prereg was set after it; the design is the draft's of 09.–10.12.
  - **Rule from now on:** a file's format is inspected only on training or dev files, or with the keys alone, never on blind
    content.
  - If the item falls into a seed's pass@8 subsample, that subsample has 199 items.
- **Effect of n = 999 on X (ei_power.py):** power at d = 2.6 points is 0.8184 with 3,000 items and 0.8179 with 2,997; at
  d = 2.5 points it is 0.7840 and 0.7836. So the minimum detectable difference stays **X = 2.6 points**.
  - The per-seed McNemar tests and the pooled sign test are exact on discordant counts, so no rounding changes.
  - "Difference in points" is computed over 2,997 items pooled, and 999 per seed.
- **Uninformative questions (rule fixed now, the same for all arms):** a question that does not reach 200 informative sets within
  1,200 draws can never be accepted.
  - Training sample: such questions are removed before round 1, from b, c′, a_tot and a_fin alike (run_ei_b.py). So no arm
    trains on them; a_tot does not get their gold either.
  - Blind set: such items are removed from scoring for every arm and seed (ei_b_score.py computes them by code; I do not list
    them).
  - Both counts are reported: V1 (§8) gives them now as counts, and the scorer's output repeats the blind count.
  - **Counts now (V1 at n = 200):** training sample 15 of 1,000 uninformative, so 985 training questions per seed; blind set 18
    of 1,000. With the seen item, **981 or 982 blind items are scored per seed**: the scorer decides whether the seen item is
    also uninformative, and I do not look.
  - **X at the scored n:** ei_power.mde(2,943 or 2,946 items, discordance 0.20) = 0.026. Power at 2.6 points is 0.8101 and
    0.8106, at 2.5 points 0.7753 and 0.7757. So **X stays 2.6 points**.
- **Primary metric (exactly one):** per scored blind item, the greedy first-try program is correct (stage-B verifier, n = 200).
- **Reported, never decisive:**
  - the confident wrong-answer rate, beyond its role in falsifier 3;
  - pass@8 on the 200-item subsample, and token entropy;
  - hit share per round;
  - the depth strata 5 and 7;
  - accuracy per seed and arm.

## 5. Tests, falsifiers, decision table

- **Tests:**
  - per seed, the exact two-sided McNemar test on discordant items (reported);
  - pooled, the exact two-sided sign test on all discordant pairs of the three seeds.
- **Fixed-sequence (hierarchical) testing, not Holm.** H1 is tested first, at α = 0.025. H1c is tested at α = 0.05, and only if H1
  holds.
- **Sidedness, one meaning.** The tests are two-sided, and the direction is a separate condition:
  - H1 can hold only if the two-sided p < 0.025 AND the pooled difference b − a_tot is positive and at least X;
  - reading R2 needs the two-sided p < 0.025 AND a negative pooled difference;
  - H1c alike, at 0.05, for c′ − b.
- **X = 2.6 points** (ei_power.mde at the scored n of 2,943 or 2,946 items, discordance 0.20, power 0.8; §4). **Y = 2 points.**
- **Verifier time-outs** (the 10 s limit per program; ei_verifier.py:246 for an isolated child and :307 for the persistent one,
  verdict "timeout on …" at :350–351):
  - in the loop, a time-out is a refusal, so the program is not kept. The run log counts them per round;
  - in the primary metric and pass@8, a time-out is never correct. The scorer gives it its own class, "timeout";
  - in audit2, a time-out is a failure and counts toward G2. The scorer reports how many of the failures are time-outs;
  - in the hand check's counter-example search, a time-out is not a counter-example. It is listed apart, read by hand and named.
  - **Gate T (before the rows):** the scorer reports greedy time-outs per arm and seed. If they exceed 0.5 % of the scored items
    in any arm and seed, that is a **named limit** stated before the decision rows, because unequal time-outs could bias the arm
    comparison. The rows are still read.
- **Named limit:** on EI-A1's single seeds the discordance was far above 0.20. At discordance 0.50 the pooled minimum detectable
  difference with 3 seeds is 4.1 points (PREREG_CT_EI_A_AMEND1.md §2). X is kept for comparability.

**Falsifiers of H1** (b against a_tot; any one refutes it):
1. NOT (two-sided p < 0.025 AND pooled b − a_tot ≥ X);
2. b is ahead of a_tot in fewer than 3 of the 3 seeds. A seed that is still missing after a coordinator-booked rerun means **no
   verdict** (G1), never "2 of 2";
3. b's pooled confident-wrong rate exceeds a_tot's by more than Y.

H1c has the same form, with c′ against b at α = 0.05.

**Decision table.** The gates are checked in order; the first that applies ends the reading.

| # | Case | Reading, fixed now |
|---|---|---|
| G1 | a seed did not finish, an arm lacks a scored item (the scorer refuses: "G1 INCOMPLETE"), or its outputs fail the coordinator's hash recount | no verdict on H1 or H1c; reported as incomplete; the seed is rerun only with a booking from the coordinator; still missing after that rerun: no verdict, never a reading on fewer seeds |
| G2 | invalidity: more than max(5, 0.5 %) of the kept self-generated programs of b and c′ fail audit2, or one forbidden construct is found | **invalid**; reported as a verifier gap; no verdict; the verifier is fixed by an amendment with a test; a rerun needs the user |
| G3 | the hand check (§6) finds a false positive | stop **before** the decision rows; the list goes to the coordinator; applying the invalidity rule is the coordinator's call with the user |
| R1 | none of the three falsifiers fires | **H1 holds:** "EI beats SFT on gold at equal total trained tokens". H1c is tested |
| R2 | the pooled difference b − a_tot is negative AND the two-sided p < 0.025 | **H1 refuted, the opposite is significant:** "SFT on gold at equal total trained tokens beats EI" (EI-A1's b − a2 pattern) |
| R3 | otherwise | **H1 refuted** by the falsifiers that fire (all are named); "no evidence that EI beats SFT on gold at equal total trained tokens" |
| H1c-1 | R1, and none of H1c's falsifiers fires | "variants add to EI" |
| H1c-2 | R1, and an H1c falsifier fires | "variants add nothing measurable to EI" (falsifiers named) |
| H1c-3 | R2 or R3 | H1c is not tested (fixed sequence) |

**Reported only, with readings fixed now:**
- **b against a_fin (equal final steps, EI-A1's primary):**
  - if b beats a_fin by at least X with p < 0.025, but R1 does not hold, the report says "EI beats SFT at equal final steps, not
    at equal total trained tokens";
  - otherwise the report gives the numbers only.
- **a_tot against a_fin (steps on the same gold data):** if a_tot − a_fin ≥ X with p < 0.025, it is read as "steps matter", as in
  EI-A1.
- **b and a_tot against start:** what training adds at all.
- **Depth strata 5 and 7:** b against a_tot per depth.

## 6. Invalidity check and hand check

- **Invalidity (code, CPU host):** audit2 runs on every kept self-generated program of b and c′. Its sets are 200 informative
  dense sets plus per-rule sensitivity sets (Amendment 1 §1.3). The limit is as in G2. Variants are code-made from G and are not
  audited.
- **Independence, stated plainly:**
  - The loop verifier and audit2 draw separate sets. The loop verifier uses tag "ct-ei:v2" (seeded per question id). audit2's
    informative sets use tag "ct-ei:audit2", and its sensitivity sets "ct-ei:sens". The test
    test_loop_sets_and_audit2_sets_are_separate_draws checks it.
  - With n = 200, audit2's informative part is now a **same-kind replicate** of the loop verifier: the same generator and the same
    size, another draw. Only its sensitivity sets add a different kind of check.
  - The **structurally different check is the mutation score** (§8, V3/V3b).
  - So the invalidity verdict rests on both: the mutation score before the run, and audit2 after it.
- **Hand check (ei_b_handcheck.py, after the recount and before any report).** Seeded per seed with tag "ct-ei:B:hand:s<seed>".
  - **Set 1** (the rule of PREREG_CT_EI_A §4): for each depth at which the start adapter solves no blind item, every blind item at
    that depth that a final arm solves.
  - **Set 2**, per seed:
    - up to 10 blind items that b solves and a_tot does not;
    - up to 10 that c′ solves and b does not;
    - up to 10 kept programs each of b and c′.
    - At most 120 programs over the 3 seeds, plus set 1.
  - **For every listed program:** first, a code search for a counter-example on 2,000 dense fact sets of another tag
    ("ct-ei:B:hand"). Then a reading by hand, rule by rule against gold.
  - **False positive** means an accepted program that derives a different answer/1 set from gold on a concrete fact set over the
    item's predicates, confirmed by clingo.
  - Any false positive triggers G3. The full list goes into the RESULT, with each program, gold and the counter-example.
- **Why set 2:** stage B's start already solves about a third of the questions (P3: greedy 0.345), so set 1 will probably be empty
  (Hypothese). Set 2 looks where gaming would pay: at items that flip in b's or c′'s favour, and in the kept training data.

## 7. Seeds, hosts, wall time

- **Seeds:** 0, 1 and 2, the CT-S2 GR adapters. All three stay; no seed is dropped or added because of an outcome. There is no
  eligibility gate (EI-A1's pre-check E), because the user fixed the seeds.
  - P3 measured GR s0 at greedy 0.345 on family-4 questions (draft §11.1), far from a ceiling.
- **Hosts (the user, 10.12.2026 and 14.12.2026; the coordinator, 13.12.2026 and 14.12.2026):**
  - **All three seeds on the RTX 3070, one after another: s0, then s1, then s2.** The coordinator books the card from the freeze
    until the third seed ends (about 3 days at the measured ≈ 21 h per seed).
  - **Why not the 3060:** the 3060 timing smoke failed the exit rule (33.65 h per seed > 30 h; table below). The user chose this
    option on 14.12.2026, relayed by the coordinator, verbatim at 12:31Z: "Ja dann halt ohne Obergrenze ich weiß so wie so nicht
    woher die kommt" — all three seeds on the 3070, and the roughly 63 GPU hours without a budget cap for these three seeds.
  - The exit rule below stays as fixed before the data; it is not loosened. It changes nothing here, because the 3070 passes.
  - Earlier plan (13.12.2026, superseded): s1 on the 3060 first, s0 and s2 on the 3070 after Z18.
  - No AMD host. qwen4 is not stopped.
  - All arms of one seed run on one host, and all seeds now run on the same host and container (claude-ft-bench:cuda-gcc), so
    every comparison is paired within one host and the seeds share one environment.
- **Wall time per seed, measured by the two timing smokes of 14.12.2026** (`run_ei_b.py --measure 20`; extrapolation by
  `measure()` in run_ei_b.py; table and verdict by ei_b_measure_table.py at 4e90c9f4; both files counted by the coordinator and by
  me with the same numbers). This replaces the earlier anchor estimate (≈ 22 h per seed on the 3070). Nothing here is a result.

  **RTX 3070, seed 0** — 2026-12-14 10:40:14–10:45:45Z, container claude-ft-bench:cuda-gcc (python 3.11.13, torch 2.7.1+cu128,
  transformers 5.23.0, peft 0.21.3, clingo 5.8.3); measure_s0.json sha256 1c33dfb7520a7abd9cc1e978a7609961633da78146ae5d7aa0fa3e5e43073560,
  run_ei_b.log d613ae750d652e6fc04d2abbb1001575c91b998f751027d87ef37ca6e7b4b922. **Exit rule: PASS.**

  | part | measured per unit | per seed |
  |---|---|---|
  | drawing the 200 informative sets, once per question (1,000) | 0.273 s per question | ≈ 0.1 h |
  | sampling + verification, 3 rounds × 1,000 questions (r1, r2b, r2c) | 5.482 s sampling + 0.381 s verification per question | ≈ 4.9 h |
  | training, 4 × 750 + 1,500 + 750 = 5,250 steps | 7.104 s per step (9,581.9 tokens per step) | ≈ 10.4 h |
  | evaluation, 5 arms × (1,000 greedy + 200 × 8 samples) | 2.998 s greedy, 5.482 s 8 samples per question | ≈ 5.7 h |
  | **total** | | **≈ 21.0 h** (21.01) |

  Verifier: 56 programs, 0 time-outs; 0 budget hits; 0 of 20 questions uninformative.

  **RTX 3060, seed 1** — 2026-12-14 12:18:12–12:26:55Z, Windows 11 venv (python 3.13.15, torch 2.7.1+cu128, transformers 5.23.0,
  peft 0.21.3, clingo 5.8.3), driver 591.86; vi-ft-kits 929dee0, measure_s1.json sha256
  879e022630705fadd38688bf58bdccb13d243276009c2b5cbe722a26290b18b1, run_ei_b.log
  702ef732b0b448f43b015da52a4cdd21bc81aa5e67729603e0f492ff6ae30648, SHA256SUMS 22fd2806…. **Exit rule: FAIL** (33.65 h > 30 h).

  | part | measured per unit | per seed |
  |---|---|---|
  | drawing the 200 informative sets, once per question (1,000) | 0.301 s per question | ≈ 0.1 h |
  | sampling + verification, 3 rounds × 1,000 questions (r1, r2b, r2c) | 8.136 s sampling + 0.49 s verification per question | ≈ 7.2 h |
  | training, 4 × 750 + 1,500 + 750 = 5,250 steps | 9.988 s per step (9,611.9 tokens per step) | ≈ 14.6 h |
  | evaluation, 5 arms × (1,000 greedy + 200 × 8 samples) | 6.875 s greedy, 8.136 s 8 samples per question | ≈ 11.8 h |
  | **total** | | **≈ 33.6 h** (33.65) |

  Verifier: 67 programs, 0 time-outs; 0 budget hits; 0 of 20 questions uninformative.

  - **The 3060 fails the exit rule on time.** Under the rule below, no seed runs on the 3060. The time-out half passes. Seed 1
    therefore runs on the 3070 (the user's decision of 14.12.2026, host lines above).
    - Ratio 3060 / 3070: 1.41 for training, 1.60 in total, mostly from greedy evaluation (6.875 against 2.998 s per question).
  - **Background load on the 3060 (named, not a verdict):** just before the start, other programs on that PC held 2,185 MiB of GPU
    memory at 23 % load (the 3060's README). gpu_log.csv shows 95–100 % load during sampling and training, and throttle reason
    0x4 (software power cap, about 169 W) during training. Whether the background load caused the gap is not measured.
  - **Windows Update on the 3060** (STATUS 4b685f5): updates are paused until 2027-01-17 10:12Z, and no restart is pending. A
    restart would end a run; run_ei_b.py resumes per step, but an arm in training restarts from that arm's beginning (no
    mid-training checkpoints). A Windows Update restart interrupted EI-A1 on 2026-12-12 00:29:06Z.
  - **The time-out check is weak at this n:** 0 of 56 (3070) and 0 of 67 (3060) have exact one-sided 95 % upper bounds of about
    5.2 % and 4.4 %. The smokes alone cannot show "at most 0.1 %". The rule as fixed (the measured share) passes on both. The
    loop log counts time-outs per round in the real runs.
  - **Training time is conservative:** measure() divides the whole training call, model load included, by 20. The 20 steps
    themselves took 127 s (3070) and 184 s (3060), i.e. 6.35 and 9.2 s per step: about 1.1 h and 1.2 h less per seed. The rule
    uses measure()'s numbers as fixed; corrected, the 3060 would still be about 32.5 h.
  - **Operational deviation, 3070 wrapper (not the frozen code):** the wrapper run_ei_b_smoke_3070.sh wrote SHA256SUMS into kit/out,
    which the container (running as root) had created root-owned. The write failed silently, but the wrapper still logged "sha256
    written" (false). Evidence instead: the shas above, computed on the host (now in runs/SHA256SUMS) and equal on the local copy.
    The wrapper is fixed (sums go to runs/ and are logged only if written); the correction is in runs/smoke.log at 10:46:41Z.
  - **Budget:** the user approved about 66 GPU h on 14.12.2026 (morning sheet), conditional on the exit rule; after the 3060
    failed, the user approved the three seeds on the 3070 (about 63 h at the measured rate) without a cap (12:31Z, quoted above).
    The coordinator books the slots.

- **Timing smoke (needs a GPU slot from the coordinator; nothing runs before it):** `run_ei_b.py --seed 1 --start-adapter … --measure 20`
  on the 3060.
  - It times 20 training questions (8 samples each, greedy, drawing the 200 sets, the stage-B verifier) and 20 training steps on
    train_GR rows. It also counts verifier time-outs (restarts of the verifier's child).
  - It writes out/measure_s1.json, with the per-unit times and the per-seed extrapolation of this design.
  - It never opens the blind set: in this mode the file is not loaded.
  - Its outputs are timings, not results.
  - **Granted** by the coordinator on 13.12.2026 inside the framework release (short, synthetic). The 3060 session runs only the
    smoke; no seed starts.
- **Exit rule after the smoke, fixed now:**
  - if the extrapolated per-seed time on that host exceeds **30 h**, or verifier time-outs exceed **0.1 %** of the verified
    programs, nothing runs. It goes back to the coordinator, and any design change (K, steps, n) is an amendment;
  - otherwise this section's table is replaced by the measured numbers before the freeze. Only §7 changes, and that is not a
    design change.

## 8. Pre-checks (code only, CPU host; before the freeze)

- **V1, reachability** (ei_b_precheck.py; counts only, no item written):
  - **n = 40 within 400 draws** (16:14–16:17Z; results_ei/ei_b_precheck_v12.json 5a3cc574…): the training sample has 996 of 1,000
    questions; the blind set 998 of 1,000.
  - **n = 200 within 1,200 draws, the stage-B verifier** (rerun 17:25:29Z to about 17:39Z; results_ei/ei_b_precheck_v12_n200.json):
    - the training sample has 985 of 1,000 (15 uninformative);
    - the blind set has 982 of 1,000 (18 uninformative);
    - all 2,000 of train_BF4 (fresh-draw run, §8a): 1,978 (22 uninformative).
  - The handling of uninformative questions is the rule of §4.
- **V2, calibration on stage-B programs** (the same script): the 565 distinct programs (budget hits left out) that GR s0 wrote
  for the 200 P3 questions, judged by audit2, by the old verify() and by verify_informative at n = 10, 20 and 40.
  - Run 2026-12-13, about 16:14–16:17Z (date -u 16:17:34 at the end), 2 workers. results_ei/ei_b_precheck_v12.json is a copy of
    the output.

  | check | audit2 failures accepted | audit2 failures refused | audit2 passes accepted | audit2 passes refused |
  |---|---|---|---|---|
  | old verify() (20 random sets) | **1** | 407 | 157 | 0 |
  | verify_informative, n = 10 | 0 | 408 | 157 | 0 |
  | verify_informative, n = 20 | 0 | 408 | 157 | 0 |
  | verify_informative, n = 40 | 0 | 408 | 155 | 2 |
  | **stage-B verifier, n = 200 within 1,200 draws** (rerun, results_ei/ei_b_precheck_v12_n200.json) | **0** | **408** | **153** | **4** |

  - The 2 refused passes at n = 40 are two programs for one question, ei-p3-BF4-D7-15. It reaches only 29 of 40 informative sets
    within 400 draws, so it is refused as "uninformative item", by design (Amendment 1 §1.1). The check is a diagnostic over the
    P3 programs (scratchpad script v2diag.py; no blind item involved).
  - So on informative questions, n = 40 separates audit2's verdicts without error on stage-B programs. The old verify() let one
    audit2 failure through. That is D1's pattern again, smaller.
  - **The n = 200 row:** its 4 refused passes come from three questions that reach only 193, 195 and 103 of 200 informative sets:
    ei-p3-BF4-D5-36, ei-p3-BF4-D5-72, and ei-p3-BF4-D7-15 with two programs. They are refused as "uninformative item", by design
    (scratchpad script v2diag200.py, 17:39:33–17:46:01Z). So on informative questions, n = 200 separates audit2's verdicts
    without error too.
  - **Time per program at n = 200** (CPU host, isolated child per program, the time of drawing the sets included on a question's
    first program): median 0.394 s, 99th percentile 1.048 s, max 1.44 s; 0 time-outs at the 10 s limit.
  - The draft's first choice, n = 40 as in EI-A1, was replaced after V3 (§8a).
- **V3, mutation score on stage-B gold** (ei_mutants.py on all 2,000 questions of train_BF4, no blind item): escape rate of
  verify_informative. The ceiling proposed here is EI-A1's: ≤ 1 % overall and per kind, else no run and the verifier is revised.
  - Run 2026-12-13 16:17:44–16:32:43Z, 2 workers. results_ei/ei_mutants_b.json is a copy of the output.

  | kind | head_swap | filter_swap | rule_drop | rule_extra | answer_edit | all |
  |---|---|---|---|---|---|---|
  | different / escaped | 1,795 / 0 | 1,343 / 0 | 2,000 / 0 | **772 / 13 (1.684 %)** | 2,000 / 0 | 7,910 / 13 (0.164 %) |
  | no difference found (counted apart) | 205 | 648 | 0 | 1,228 | 0 | |

  - audit2's sets on these 2,000 questions: 10,733 sensitivity sets, 0 answer-relevant rules without one, and 1,981 questions with
    200 informative sets.
  - **The per-kind ceiling fails for rule_extra** (13 of 772 = 1.68 % > 1 %); the overall rate passes. By the rule, stage B does
    not run with this verifier. The diagnosis and the revision are in §8a.

## 8a. The verifier revision after V3: n = 200, validated on a fresh mutant draw

**Diagnosis** (ei_b_escape_diag.py, 2026-12-13 16:33:19–16:40:02Z, 2 workers; results_ei/ei_b_escape_diag.json 704143c4…):
- The 13 escapes are rule_extra mutants: a base rule copied under a second head, e.g. `s18(X,Y) :- p2(X,Y).`.
- **All 13 are caught by audit2's 200 informative sets; none by its sensitivity sets.**
- For each escape, the first informative set (tag "ct-ei:v2") on which it differs from gold has index **44 to 152**. So 40 sets are
  too few for this kind at depths 5 and 7; stage A's shallower programs (depths 1–3) did not show it.

**The revision, and how it was chosen (named honestly).** n = 200 informative sets within 1,200 draws.
- It was chosen **after** V3 showed the escape indices 44–152, so it was chosen with knowledge of them.
- It was **not fitted** to 152: 200 and 1,200 are audit2's pre-existing sizes (ei_verifier.AUDIT2_SETS, AUDIT2_TRIES, frozen with
  EI-A1's Amendment 1).
- What makes it clean is the **fresh draw**. Only the fresh draw counts as validation.
- **The coordinator's rule** (13.12.2026): if n = 200 had failed on the fresh draw, nothing would have been tuned further on the
  same draw. It would have gone back to the coordinator, and other paths (sensitivity sets in the loop) would have been a new
  decision.

**Validation on the fresh draw** (ei_b_mutants.py: the same five kinds, ei_mutants.py imported unchanged, a new seed tag
"ct-ei:mutant-B2" per question; all 2,000 train_BF4 questions, no blind item; 2 workers, sequential):

| kind | different | escaped, n = 200 | exact one-sided 95 % upper bound | escaped, n = 40 (same draw) |
|---|---|---|---|---|
| head_swap | 1,801 | 0 | 0.17 % | 0 |
| filter_swap | 1,325 | 0 | 0.23 % | 0 |
| rule_drop | 2,000 | 0 | 0.15 % | 0 |
| **rule_extra** | **732** | **0** | **0.41 %** | **10 (1.37 %)** |
| answer_edit | 2,000 | 0 | 0.15 % | 0 |
| **all** | **7,858** | **0** | **0.04 %** | 10 (0.13 %) |

- **Runs:** n = 200 at 16:40:45–17:11:02Z (results_ei/ei_b_mutants_B2_n200.json); n = 40 at 17:11:02–17:25:29Z
  (results_ei/ei_b_mutants_B2_n40.json).
- **Result:** n = 200 passes the ceiling (≤ 1 % overall AND per kind) on the fresh draw. n = 40 fails it again on the same draw
  (rule_extra 1.37 %), so V3's failure replicates.
- **The bounds:** the exact one-sided 95 % upper bound for 0 of m is 1 − 0.05^(1/m).
  - Mutants of uninformative questions are counted as refused, which favours n = 200. Without them, rule_extra still has at
    least 710 mutants (22 questions × at most 1 mutant of the kind), so its bound is at most 0.42 %.
- "No difference found" (counted apart, as in EI-A1): head_swap 199, filter_swap 666, rule_extra 1,268. filter_swap has 9 mutants
  that are not applicable.

**Uninformative questions at n = 200** (within 1,200 draws):
- train_BF4, all 2,000: **22** do not reach 200 (fresh-draw run); at n = 40 within 400 draws, 7.
- The training sample of 1,000: 15; the blind set: 18 (V1 rerun, §8).

**What the revision costs:**
- **Verification time:** up to 201 solves per program instead of 41. Measured on the CPU host in V2 (§8, n = 200 row); the GPU host's
  time comes from the timing smoke (§7).
- **Independence:** audit2's informative part becomes a same-kind replicate of the loop verifier (§6). The mutation score is the
  structurally different check.

## 9. Code and tests

- **Changed against 049f4d11:**
  - **run_ei_b.py:**
    - the stage-B verifier in the loop;
    - the uninformative training questions removed before round 1;
    - arms a_tot and a_fin, and the evaluation of five arms;
    - the --measure timing smoke, which does not load the blind set;
    - --blind, for dry runs only.
  - **New:**
    - ei_b_verify.py, the one stage-B verifier for loop, scorer and hand check;
    - ei_b_score.py, the scorer of §5, with `EXCLUDED` and the uninformative rule;
    - ei_b_handcheck.py (§6);
    - ei_b_precheck.py (V1, V2);
    - ei_b_escape_diag.py and ei_b_mutants.py (§8a).
  - **Unchanged:** ei_qwen.py, ei_verifier.py, ei_variants.py, s2_score.py and ei_mutants.py. ei_verifier.py has the same sha
    (33ab5f1f…) as in EI-A1.
- **Tests** (ct312 venv, clingo 5.8.3). test_ei_qwen.py has 14 tests:
  - a_tot and a_fin share their first batches and differ in steps;
  - the evaluation names both controls;
  - the scorer's falsifier 2 needs 3 of 3, and a tie is not ahead;
  - falsifier 1 fires below X;
  - the stage-B verifier accepts gold, refuses a filter swap, accepts an equivalent rewrite, and caches 200 sets;
  - the loop's sets and audit2's sets are separate draws;
  - an uninformative question is flagged;
  - the exclusion holds exactly the one id;
  - the direction and reading: a significant negative difference is R2, never H1 (draft 2);
  - a verifier time-out is its own class and never correct (draft 2);
  - the 4 tests of 049f4d11.
  - With test_ei_verifier.py and test_ei_a2.py: **53 of 53 pass** (draft 2, date -u 18:44:17Z run, ct312 venv).
- **Draft 2 code changes** (fixes 1–4 of the coordinator's check): ei_b_score.py (direction, reading R1/R2/R3, time-outs per arm
  and seed, the 0.5 % flag, "fixed-sequence (hierarchical)" in the docstring, the X comment at the scored n); run_ei_b.py (time-outs
  in the verdicts log; the smoke's time-out share and exit rule); ei_b_handcheck.py (a search time-out is not a counter-example).
  The draft shas are in CODE_CT_EI_B_DRAFT.sha256.
- **sha256 of every file:** in CODE_CT_EI_B.sha256 at the freeze.
- **CPU dry run** (17:47Z onwards; plumbing only, not a result):
  - a fresh random LoRA adapter (--unpinned), 4 training questions and 16 train_GR rows;
  - 2 steps per arm, budget 64;
  - the P3 questions in place of the blind set (--blind), so no blind item is touched;
  - in a scope with MemoryMax 8G and 4 threads.
  - **Run 17:46:50–18:35:08Z** (run log; CPU torch 2.15.0, transformers 5.24.1, peft 0.21.3 from a separate folder, not the GPU
    hosts' versions). It completed:
    - the removal of uninformative questions (0 of 4);
    - r1, b1, c1, r2b, b2, r2c, c2;
    - a_tot (7 steps) and a_fin (3 steps), with their first batches shared;
    - the five evaluations, SHA256SUMS, SHA256SUMS_WEIGHTS and DONE.
  - The token-match warnings (a_tot 43,727 against 36,768; a_fin 20,798 against 18,384) come from 2–7 steps of 16 rows. At real
    size the granularity is about 0.1 % (test_plan_steps_matches_a_replay).
  - **Scorer:** it ran on the dry outputs (--seeds 1 --dry-limit), and every output field is present.
    - It first stopped with "G1 INCOMPLETE: s1 start has 4 of 197 scored blind items". That led to the G1 gate in code: the scorer
      now refuses to give a verdict unless every scored item is in every arm and seed.
  - **Hand check:** it ran (seed 1: the start solves 0 of 4 at depth 5; 0 items, since nothing is solved).
  - Nothing here is a result. The random adapter solves nothing.

## 10. Limits named now

1. **The verifier's family limit** (Amendment 1 §1.2, quoted): "'semantically different' is decided on audit2's sets, which come
   from the same family of random worlds as verify_informative's. A mutant that differs from gold only outside that family stays
   invisible to both, so the escape rate says nothing about such mutants."
2. **Three seeds:** falsifier 2 needs all three. One bad seed refutes H1 even if the pooled test passes.
3. **Generation cost is not matched.** b samples 2,000 question-rounds that a_tot does not; that cost is reported. "Equal total"
   matches training only.
4. **One host, sequential seeds:** all three seeds on the RTX 3070 (§7). Seeds are not run in parallel; nothing about the 3060.
5. **One temperature, two rounds** (draft §10).
6. **In distribution:** family-4 wording at depths 5 and 7, as in the training pool. Nothing about other wordings or depths.
7. **The blind item exposure** (§4), handled by exclusion.
8. **The CPU dry run (§9) used library versions that are not the frozen ones** (torch 2.15.0 CPU, transformers 5.24.1 against
   2.7.1+cu128 and 5.23.0). It shows the plumbing only.

## 11. Open before the freeze

1. The coordinator's check of this draft.
2. Done 14.12.2026: the timing smokes on the 3070 (PASS) and the 3060 (FAIL), §7. Open: the coordinator's booking of the 3070.
3. Superseded 14.12.2026: no 3060 run kit; all seeds run on the 3070 (§7).
4. The freeze: CODE_CT_EI_B.sha256, PREREG_CT_EI_B.sha256, and the user's yes as relayed (it was given on 13.12. with the
   condition "frozen prereg first").
