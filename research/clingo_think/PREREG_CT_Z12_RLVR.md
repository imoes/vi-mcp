# PREREG CT Z12 RLVR (DRAFT): a guarded RL pilot with clingo as the verifier

**Status: WITHDRAWN before freeze** (07.12.2026, user: "ja, streichen"). Reasons and measured numbers: PREREG_CT_Z12_RLVR_WITHDRAWN.md.
The text below is the last draft, kept as it was.
- **Basis:** user decisions of 06.12.2026, recorded in vi-mcp-sr docs/GOALS.md (commit d1a635c6) and relayed by the coordinator:
  - (a) Qwen3-1.7B is admitted as a comparison next to 0.6B (lever 3);
  - (b) an RL pilot with clingo as the verifier is approved for planning, with controls.
- **Scope:** this is a pilot. Its result decides whether RL is worth a full lever. It does not decide Z12 on its own.

## 0. Sources and reading state

| source | version read | reading state | used for |
|---|---|---|---|
| Shao et al., Spurious Rewards, arXiv 2506.10947 | v2 PDF (41 pp.), appendix A–K | read in full by a subagent, report with section quotes; key passages checked by me against the report | §4 control arm R, clipping rule, logging |
| Yue et al., Does RL really incentivize …, arXiv 2504.13837 | v5 PDF (31 pp.), all appendices | read in full by a subagent, report with section quotes | §6 pass@k protocol, guess check, KL |
| Liu et al., ProRL, arXiv 2505.24864 | v1 PDF (26 pp.), the only version | read in full by a subagent; Fig. 3 and Fig. 5 checked as images | §6 when RL expands, checkpoints |
| Pennino et al., The Interpreter as Teacher, CILC 2026, CEUR Vol-4244 paper33 | PDF (11 pp.) | read in full by a subagent, report with page quotes | §5 KL handling, length monitor, hard-coded answers |

- **Local copies:** ~/Dev/data/ct/papers_rlvr/ (not in the repo).
- **Named limit:** I have not read the four PDFs line by line myself. The numbers below are the subagents' quotes with section or
  page numbers.
- **Spot check (06.12.2026, done by me):** I checked the design-carrying quotes with grep against the saved PDF texts, and all of them
  were found.
  - Shao et al. (paper/plain.txt):
    - the random reward "reward 1 with probability γ" (line 1839);
    - the recommendation "future RLVR research should be … dummy baselines" (226–228);
    - "enforce πθ = πold" for the two no-clipping variants (735);
    - "Random w/ Clipping Disabled" (744–745).
  - Yue et al. (papers/yue.txt):
    - T 0.6 / top-p 0.95 (303);
    - "KL term with coefficient 0.001" (737);
    - n = the largest k (1149).
  - ProRL (papers/prorl.txt):
    - "well-initialized" (206);
    - the reference "hard-reset" (211);
    - "significant negative correlation" (401).
  - Pennino et al. (ceur/paper33.txt):
    - "collapses to short, memorised patterns … 0.814 to 0.672" and "We attribute this" (144–145);
    - the length band 0.009–0.013 (487);
    - Table 2 rows with "+ no KL divergence" (503–506).
  - The remaining numbers in this draft are as the subagents reported them and were not checked one by one.
- **Not read in this round:** the Qwen3 report (2505.09388) and LoRA-specific RL sources. Everything this draft says about LoRA
  learning rates for RL is a **Schätzung** (see §5).

## 1. Question

Can RL with a clingo reward teach the program arm a phrasing it was not trained on, beyond what a random reward does? And if it
helps, does it add capability (pass@k at large k rises) or only sharpen what the start model already samples (pass@1 rises,
pass@64 does not)?

**Why this design and not RL from the base model:**
- Pennino §4.1: the 0.5B model learned nothing zero-shot under GRPO.
- The Qwen3 report says Qwen3's own small models learn reasoning by distillation, not by their own RL (GOALS.md d1a635c6, citing
  2505.09388 Table 21; not re-read here).
- So RL starts from a supervised adapter (a cold start), as ProRL starts from a distilled checkpoint.

**Why the CT-S2 GR adapters as the start, not GR-P:**
- RL needs items on which the start model sometimes fails. Groups in which every sample gets the same reward have zero advantage.
- The CT-S2 GR adapters read the trained families 0–2 almost perfectly (testT7 600/599/599 of 600, GOALS.md row Z12), so trained
  wordings give no signal.
- The Z12 L1 pool wordings are new to them. **Hypothese:** GR's first try on pool-worded items is well below 1, which gives a
  learning signal. §3 checks this before any training.

## 2. What stays as in CT-S2 / Z12 L1

- Item generator s2_data.py, setting c2, scoring s2_score.semantic (the program's answer/1 set on the item's facts equals gold, AND it
  agrees with the gold program on K = 20 seeded random fact sets).
- The test files of Z12 L1, unchanged: ~/Dev/data/ct/z12_l1/data, manifest pool sha 33cdd2f8….
- Greedy decoding for the Z12 metrics; the per-call budget from audit.json; C1 = first try plus up to 2 repairs with the item's own
  report (S2 "info").
- Model Qwen3-0.6B, thinking off, the same prompt as GR. Pennino and the spurious-reward paper both show strong prompt sensitivity,
  so the prompt is fixed across all arms and the baseline is measured with it.

## 3. Training prompts and the signal check

- **RL prompts:** a seeded draw of N_RL items from ~/Dev/data/ct/z12_l1/data/train_items.jsonl (the 10,000 pool-worded training
  items of Z12 L1). Draw seed "ct-z12-rlvr:prompts". No test item and no family-3/4 wording is used; the pool was filtered against
  both (Amendment 2a §4).
- **Signal check (before any RL; descriptive; it decides only whether the pilot proceeds):**
  - Sample G = 8 programs at T = 1.0 from the GR seed-0 adapter on 200 drawn prompts.
  - Count the groups with mixed reward (not all 0, not all 1).
  - The pilot proceeds only if at least 30 % of the groups are mixed. Otherwise the start model is too strong (or too weak) on
    pool wordings, and the pilot goes back to the coordinator with the counts.
  - The 30 % threshold is a judgement. Below it, most GRPO updates are zero.

## 4. Arms (Qwen3-0.6B; each continues the CT-S2 GR adapter of its seed)

| arm | reward per sampled program | role |
|---|---|---|
| **V** (verifier) | **amended 07.12.2026:** 1 if s2_score.semantic(item, program) is true: correct on the item's facts AND the same answer/1 set as the gold program on all K = 20 random fact sets; else 0. (Draft before 07.12: correct on the item only.) | treatment |
| **R** (random) | Bernoulli(0.5), drawn per response, independent of the content; seed "ct-z12-rlvr:R:<s>:<step>" | control: Shao et al. §2.2 / App. B |
| **F** (format), **proposed** | 1 if clingo parses the program and it defines answer/1; else 0 | control: format alone gave large gains in Shao et al. (Fig. 1) |
| **S0** (start) | none: the GR adapter as it is | baseline for before/after |

- **Arm F:** proposed, not required by the brief. It costs one more arm, and it separates "better formatted" from "better logic"
  (Shao et al. Fig. 1; ProRL App. F.1: formatting is easy to learn). Decision: the coordinator's.
- **Seeds:** as in CT-S2, 0, 1 and 2. Arm X seed s starts from GR seed s. The primary analysis is on seed 0. A hypothesis holds only
  if seeds 1 and 2 point the same way (CT-S2 rule).
- **Amendment of 07.12.2026 (DRAFT, before the freeze): V's reward is the semantic check.**
  - User answer, verbatim, given in coordinator 1f's window after 09:44Z (relayed): "Bedeutung prüfen".
  - Reason: in the smoke test (06.12, seed 90) the hack monitor (item-correct but not semantic) reached 0.44 and 0.50 of the samples
    in single generations. An item-only reward would pay those programs.
  - Now: reward_v = s2_score.semantic(...)["semantic"] (on_item and agree == 20). The item-only verdict stays as a logged
    comparison (ct_rlvr.reward_item; TRL monitor "item_monitor", weight 0), and the hack monitor is item = 1 and semantic = 0.
  - The text below ("Why the reward is checked on the item only …") is the pre-amendment reasoning, kept for the record. It is
    superseded for V's reward. The scoring rule is unchanged (semantic).
- **Why the reward is checked on the item only, and scoring on 20 fact sets (superseded for the reward, see the amendment above):**
  - The reward is "the clingo check of the answer", as briefed.
  - Scoring uses the stricter semantic check, so a program that fits only the item's facts is a reward hack that the score does not
    count.
  - The share of programs that are "item-correct but not semantic" is reported per arm and checkpoint as the reward-hacking monitor.
    It is the analogue of Pennino's hard-coded answers (Fig. 3).
  - A program that asserts the gold answer as a fact gets reward 1 on the item and fails the 20 fact sets.
- **Not done here:** an SFT-on-the-same-prompts arm (Yue §4.2: distillation expands the boundary). GR-P of Z12 L1 (SFT from the base
  on the same pool) is reported next to it, descriptively. It differs in start point and compute, and that is named.

## 5. Algorithm and KL handling

- **Algorithm:** GRPO with group-normalised advantage, G = 8 samples per prompt, T = 1.0 for rollouts, the same LoRA as the start (r 16 /
  α 32), fp32, effective batch of prompts B (§8).
- **Clipping:** ε = 0.2 on both sides, and μ = 2 gradient updates per rollout batch.
  - With one update per batch the policy ratio is 1 by construction. Clipping then never acts, and the random arm is null by design
    (Shao et al. footnote 3, App. B.1).
  - **The clip fraction is logged per step.** If arm R shows a clip fraction of 0, the R arm is uninformative. That is reported, not
    hidden.
- **KL: β = 0, no reference model.** Reasons:
  - Shao et al. use λ = 0 (App. A.1).
  - Yue Fig. 16: a KL penalty of 0.001 gave much lower pass@128.
  - Pennino §1 attributes the 7B "reasoning contraction" (one-shot GSM8K 0.814 → 0.672) to the KL penalty.
  - **Named limit:** Pennino's evidence is not clean. "No KL" was only tested together with a length reward, so they never separate
    the two effects, and they report no β. Pennino also reports their KL removal helped little in Lisp (§5.3).
  - The LoRA rank already limits how far the policy can move. That is the anchor this pilot relies on instead of KL.
- **Collapse monitor (Pennino):**
  - Per step: mean program length in tokens, the share of programs shorter than the shortest gold program of the batch, and the share
    with no answer/1.
  - **Pre-stated stop rule:** if the mean length falls below 0.5 × its step-0 value for 3 consecutive logged steps, the run stops and
    is reported as collapsed. A collapsed run is a result, not a failure to hide.
  - No length reward: the targets are programs, not reasoning text, and Pennino's length band is for reasoning tokens.
- **Learning rate (Schätzung, not from a source read in this round):** 1e-5, constant.
  - The source runs are full fine-tunes: 5e-7 (Shao) and 2e-6 (ProRL). LoRA usually needs a higher rate.
  - The smoke test (§8) measures the clip fraction and the KL to the start adapter at 1e-5. If the clip fraction is 0 in V after 20
    steps, the rate is raised once to 3e-5 before the freeze, and that is recorded.
- **Not used:** dynamic sampling (DAPO, ProRL §2.3). It would treat V and R differently, because R almost never has uniform groups.
  The share of zero-advantage groups is logged per arm instead.
- **Trainer: TRL GRPOTrainer** (TRL 1.18.0 in the training image claude-ft-bench:cuda-gcc, read on 06.12.2026). Script:
  ct_rlvr_train.py.
  - **Reason:** it supports the setup directly and is less code to trust than an own loop (coordinator's preference). The
    GRPOConfig fields are:
    - beta (default 0.0), num_iterations (set to 2), epsilon 0.2, loss_type ("grpo" set explicitly; the default is "dapo");
    - scale_rewards "group", num_generations 8, temperature, top_p, max_completion_length (384 = the GR budget of audit.json).
  - **Reward functions** receive the item's columns, trainer_state (for R's step) and log_metric.
  - **Logging:** TRL logs the clip ratio and the mean completion length per step.
  - **Monitors:** the hack monitor is a second reward function with weight 0. The collapse monitor is a callback that stops the run.
  - **Configuration:** the prompts are rendered as GR renders them (thinking off) and passed as plain text. The LoRA continues the
    start adapter (PeftModel, is_trainable). The learning-rate schedule is constant, without warmup.
  - **Still open:** the smoke test must show that the clip ratio is > 0 in arm R, i.e. that μ = 2 actually lets clipping act.
- **Token budget: training cap = evaluation cap of the first try.**
  - The GR format's budget is 384 new tokens per call (audit.json GR budget = 2 × the longest gold target; s2.py eval uses it as
    max_new_tokens for every call).
  - C1 makes at most 3 calls: the first try plus up to 2 repairs, so at most 1,152 tokens in total. That is within the 1,536 total
    of the GOALS.md measure, which is the CT-S0 rule: "1,536 new tokens per item and arm (C1: summed over its calls)".
  - RL trains only the first try, so max_completion_length = 384 is exactly the cap the evaluation applies to that call. Training
    and evaluation reward the same thing.
  - The mismatch between "384 per call" (S2 and Z12 L1) and "1,536 in total" (the goal text) was already named on 04.12
    (RESEARCH_Z12_2026-12-04.md §3). A decision on the goal text is the user's.
- **Truncation:**
  - A completion that reaches 384 tokens without an end token gets reward 0 in every arm, R included
    (ct_rlvr_train.truncated / make_rewards).
  - The truncation rate is logged per step (log_metric "truncation_rate").
  - Nothing is cut silently: TRL keeps the tokens up to the first end token, and a completion without one is counted as truncated.
  - Test: test_truncated_completion_gets_zero_in_every_arm_and_is_logged.

## 6. Evaluation

**Z12 metrics (greedy):**
- C1 and first-try semantic on testD7F4 (primary: family 4, held out from training and from the pool), testD7 (family 3) and testD5F4.
- testT7 and testI as guards.
- Checkpoints: S0 (start), mid (half the steps) and final. ProRL Fig. 4 shows that the regime can change during training. The
  hypotheses use the final checkpoint only, never the best one.

**pass@k (first try, no repair):**
- Items: a seeded subsample of 200 items of testD7F4 (seed "ct-z12-rlvr:passk").
- Samples: n = 128 per item and checkpoint, T = 0.6, top-p 0.95, the same prompt and thinking off for every checkpoint. This is Yue's
  protocol (§3, App. A.2).
- Estimator: the unbiased estimator of Chen et al., pass@k = mean over items of 1 − C(n−c, k)/C(n, k), at k = 1, 8, 64. The curve is
  given up to k = 128.
- Uncertainty: a bootstrap over items, 10,000 resamples, seed "ct-z12-rlvr:boot".
- Correct = s2_score.semantic (20 fact sets). This is the guess check: an answer set over 12 entities is hard to hit by chance, and a
  program that is right only on the item does not count.
- **Solvable-set table** (Yue Table 2): for each checkpoint against S0, the items solved by both, only S0, only the checkpoint, and
  neither, within n = 128.
- **Temperature check** (Yue §4.5, Fig. 17–18): pass@k also at T = 1.0 for S0 and V-final. If the order of S0 and V at k = 64 flips
  between T = 0.6 and T = 1.0, that is reported, and no expansion claim is made.

## 7. Hypotheses and decisions (stated now)

Holm over RL-H1a and RL-H1b. α = 0.05. Exact two-sided McNemar, paired by item, testD7F4, final checkpoint, seed 0. Each holds only if
seeds 1 and 2 point the same way.
- **RL-H1a:** V first-try semantic > S0 first-try semantic.
- **RL-H1b (the control):** V first-try semantic > R first-try semantic.
- **The claim "the clingo reward teaches the unseen phrasing"** needs RL-H1a AND RL-H1b. RL-H1a alone (R also improves) is reported as
  "moves under any reward". That is the spurious-reward pattern.
- **Sharpening versus expansion,** descriptive and with the rule stated now, for V-final against S0 on the 200-item subsample:
  - **expansion** if pass@64 rises and the bootstrap 95 % interval of the difference lies above 0, and the "only V" items exceed the
    "only S0" items;
  - **sharpening** if it is not expansion and pass@1 rises (its bootstrap 95 % interval lies above 0);
  - otherwise **no change**.
  - The three classes exclude each other and cover every case.
  - **Correction, draft of 12:00Z:** sharpening first read "pass@1 rises while pass@64 does not rise". On synthetic counts
    (test_ct_rlvr.test_solvable_table_and_classify) that rule left a gap. When pass@1 rises strongly on items that were already
    solvable, pass@64 rises slightly near the ceiling, so the case was neither expansion nor sharpening. It is sharpening, because
    the solvable set did not grow. Found before any data.
  - The same classification is reported for R and F. Expansion in V that R does not show is the strong result.
- **Z12:** C1 on testD5F4 ∪ testD7F4 for V-final is reported against the Z12 criterion. The prose-arm comparison would need an RL'd
  prose arm, which is not in this pilot, so the pilot cannot complete Z12. That is said in the result.
- **Falsifier (stated now):** the pilot counts as negative if RL-H1b does not hold in seed 0, or if V collapses by the §5 rule in two
  of three seeds.

## 8. Compute, host and order

- **Smoke test first** (20 steps each of V and R, seed 90, not scored):
  - measures seconds per step, peak memory, the clip fraction and the trainer choice (§5);
  - fixes B and the step count by the rule below;
  - checks that R's reward draw is independent of the content (correlation with V's reward on the same samples, |r| < 0.05).
- **Step-count rule:** steps = min(500, floor(0.8 × window seconds / measured seconds per step)). One RL run must fit one window.
  - 500 steps is the ceiling. Yue's crossover moved between 150 and 450 steps (Tables 3/4), and Shao et al. used 300.
  - The same step count is used for every arm and seed.
- **Runs:** 3 arms (V, R, F) × 3 seeds = 9 RL runs, plus evaluation of S0 and of the mid and final checkpoints. Without F: 6 runs.
- **Evaluation cost (Schätzung):** 200 × 128 = 25,600 samples per checkpoint, plus the greedy Z12 files. Measured in the smoke test
  before the freeze. If it does not fit, n drops to 64 (pass@64 then becomes a per-item 0/1 indicator: still unbiased, but with more
  variance) and that is recorded before any RL run.
- **Host: the RTX 3070 (8 GB).** With β = 0 no reference model is loaded.
  - User answers of 06.12.2026, about 20:02Z, verbatim, asked directly by the coordinator:
    - "Nein das Bild Modell wird nicht gebraucht. Die 3070 ist frei"
    - "Das Bild Modell soll gestoppt. Die 3070 ist zu 100% frei und wird nicht gebraucht"
  - Correction: a STOP relayed a few minutes earlier read "Nein nicht das Bild Modell" as "do not stop the vision server". The
    coordinator withdrew that reading. The cancellation that followed (19:57Z, nothing had started) is superseded, and the smoke test
    started at 20:00:48Z.
  - No RunPod (user decision 06.12.2026, about 20:00Z): the smoke test and every run use our own GPU.
  - Confirmed by the user in the af session window (AskUserQuestion, answered between 2026-12-06 20:08Z and 2026-12-07 09:38Z):
    - the vision server stays off for good ("Dauerhaft aus");
    - "die 3070 darf 24h benutzt werden."
    The coordinator relayed the same at about 20:10Z: "Nein die 3070 ist nur ein Testsystem und kann immer genutzt werden".
    So RL jobs neither stop nor restart the vision server, and no night booking applies.
  - Step-count rule window: 24 h = 86,400 s. With the smoke test's 9.8 s per step:
    steps = min(500, floor(0.8 × 86,400 / 9.8)) = min(500, 7,053) = 500.
    500 steps take about 82 min per run (Schätzung from the smoke rate), so 9 runs need about 12.3 h of training.
  - Smoke test, measured 2026-12-06 20:00:48–20:07:35Z on the 3070. Seed 90, GR s0 start adapter, 20 steps per arm, 2 prompts × 8
    samples per generation, training prompts only, not scored. Source: ct-z12-rlvr-smoke/out/{V,R}/log.jsonl and done.json.
    - Speed: V 9.80 s/step, R 9.91 s/step. Steps alternate between about 13 s (generation + update) and about 5 s (the second pass,
      μ = 2).
    - Peak GPU memory: 4.59 GB of 8 GB in both arms.
    - Truncation rate: 0 in every step. Mean length 118–145 tokens against the cap of 384.
    - Clip ratio: > 0 in R, region mean up to 0.0063, non-zero only on the second-pass steps (as expected with μ = 2). So clipping
      acts, and the trainer choice holds.
    - Mixed-group share, V arm: 6 of 20 groups = 0.30, exactly at the §3 threshold (≥ 0.30). Mean V reward per generation 0.50–1.00:
      the start adapter solves most depth-1–3 training items at T = 1.0. The pool holds only depths 1–3 (10,000 items, 3,333–3,334
      each), while the primary test is depth 7.
    - Hack monitor (V = 1 but not semantic on 20 fact sets): 0 to 0.50 of the samples per generation, in both arms. The two arms
      share their first generations (same seed, model unchanged until the first non-zero update).
    - R's reward against V's verdict (|r| < 0.05): NOT measured in this smoke test, because per-sample V verdicts were not logged in
      R. ct_rlvr_train.py now writes r_v_pairs.jsonl in the R arm (test added). The check is repeated before the freeze.
  - The Z12 L1 full run (W3 GR:2, D:0) and the A2 eval go first on the 3070.
  - The 3060 (busy with other strands) and the AMD host (production Mon–Fri 08:00–17:00 local) are not planned for this pilot.
- **Start adapters:** CT-S2 GR seeds 0–2, located on 06.12.2026 on the 3070 host under ct-s2-main/runs/GR_s{0,1,2}/adapter.
  - Their eval.json files are byte-identical to the local copies in ~/Dev/data/ct/s2main_results: sha 250aa3a3…, a7d2e1b8…, 22759bdf….
  - The weight files are root-owned (0600). They were hashed read-only in a container without GPU at 13:14Z:

    | seed | adapter_model.safetensors sha256 |
    |---|---|
    | 0 | 542e764e2ce8d0c0ce46f96312cadb399c455951d819cd9ad8118c5c408ea783 |
    | 1 | a476b5f52631e0825525f9ffcb730b65926df0ad3aa53d18a8d3910221ad46ea |
    | 2 | d8d19b37eaf9166df24b79a56ee1612f57e9f58d620395f3d346eed4d5dfe520 |

  - The RL runner checks these hashes before it loads a start adapter.
- **1.7B (lever 3):** not in this pilot. If the pilot shows RL-H1b on 0.6B, the same design with Qwen3-1.7B needs a GR-1.7B start
  adapter first, so it is a separate prereg.

## 9. Limits and named risks

- **No result yet for these models or sizes:** none of the four sources tests Qwen3, LoRA RL, or a model under 1.5B with RL (Shao et
  al.: no Qwen3, no LoRA, smallest 1.5B; Yue: none ≤ 2B; ProRL: 1.5B distilled). A null R arm at 0.6B therefore says little about
  whether the setup is immune to spurious reward (Shao et al. §3: smaller models benefit less).
- **Small, synthetic domain:** items are generated after the model's cutoff, which helps against contamination. But the domain is
  narrow, and expansion found here may not transfer.
- **Unverified mechanism:** Pennino's KL attribution is untested (see §5). The β = 0 choice rests on three sources, none of which
  isolates it for LoRA.
- **Draw and thresholds:** N_RL, the 30 % signal threshold, the learning rate and the stop rule are judgements, stated before any data.
- **Spot check:** done for the design-carrying quotes (§0); the other numbers are as the subagents reported them.

## 10. Code versus LLM (project rule of 06.12.2026)

The rule (user, relayed by the coordinator; VI insight:b42bbc75, GOALS.md a4d7e6ad): "everything that can be written as a program in
Python or clingo exists as code; the AI only evaluates, everything else is code."

**Steps that are code:**

| step | code |
|---|---|
| item generation, facts, gold program, gold answer | s2_data.py |
| reward V (clingo solve + answer comparison) | ct_rlvr.py, calling s2_score.solve |
| reward R (seeded Bernoulli) | ct_rlvr.py |
| reward F (parse + answer/1 defined) | ct_rlvr.py |
| scoring: semantic, 20 fact sets | s2_score.semantic |
| repair reports (C1) | s2_score.report |
| prompt draw, signal check, collapse monitor and stop rule | ct_rlvr.py |
| pass@k estimator, bootstrap, solvable-set table, McNemar, Holm | ct_rlvr.py / the analyze step |

The model under training is the only LLM in the loop. It translates the problem text into a clingo program; clingo derives and
checks.

**Steps that still rely on an LLM:**
1. **The training wordings.** The RL prompts use the Z12 L1 pool wordings. A teacher LLM wrote them (Amendment 1: Qwen4-35B-A3B);
   code kept each one only if z12_pool.equivalent confirmed its meaning on 20 fact sets.
   - The meaning check is code; the authorship is not.
   - A code alternative exists: a grammar that composes wordings from fixed parts. It would make the RL prompts fully code-made, but
     probably less varied (Hypothese).
   - **Decision (coordinator, 06.12.2026):** keep the pool for this pilot. It is data made earlier by an LLM author, kept for
     comparability: it already exists, code checked its meaning, and switching would confound the comparison with GR-P.
   - **Future work:** any NEW wording data after the pilot goes the code route first. The wordings come from a grammar in clingo,
     ideally Z17's grammar (vi-mcp z17), and an LLM serves only as an evaluator.
2. **The A2 wordings** (testD7F4W, used here only if the pilot also reports A2). A Claude author wrote them; code filtered them, and
   a blind Claude verifier plus z12_pool.equivalent checked them.
   - The blind verifier is an LLM judgement on top of the code check. Its only extra job is to read the English sentence against the
     rule, which the code check cannot do without parsing English. It stays as an evaluation step, and it is named.
3. **Reading the sources** (§0). Subagents read the papers; my spot check against the PDFs is open. This is evaluation, not a step of
   the experiment.

Nothing else in the design calls an LLM.
