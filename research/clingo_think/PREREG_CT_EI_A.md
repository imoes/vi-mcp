# PREREG CT EI, stage A (FROZEN): verifier-filtered expert iteration on the from-scratch CT S1A model

**Freeze:**
- **The user's decision:** "Ja, so starten" on the freeze candidate (PREREG_CT_EI_DRAFT.md at commit 7080257b, §11). The user
  gave it in the coordinator's window, and the coordinator (session d3) relayed it on 2026-12-10, arriving at date -u 08:58:20Z.
- **The decisions it contains:**
  - the control (a) gets the code's gold program G for the same EI training questions, token-matched to (b)'s two rounds;
  - falsifier 2 stays strict (at least 6 of 10 seeds strictly ahead).
- **Stage B** ("Erst nach Stufe A") is NOT frozen. It stays a marked draft in PREREG_CT_EI_DRAFT.md §11 and is decided only
  after stage A's recounted result.
- **Freezing:** this file and its sha256 (PREREG_CT_EI_A.sha256) are committed before any training step. No EI model has been
  trained or sampled. The P3/P7 pre-checks are done and recounted (draft §11.1).
- **Background:** the background, sources and pre-checks are in PREREG_CT_EI_DRAFT.md (§0–§11). Where this file and the draft
  differ, this file holds for stage A.

## 1. Hypotheses

- **H1:** two rounds of expert iteration (arm b) give higher greedy first-try accuracy on blind_A13 than equally costly SFT on
  the code's gold programs for the same questions (arm a).
- **H1c** (only tested if H1 holds): adding code-made equivalent variants of G for questions without an accepted program
  (arm c′) beats (b).

## 2. Material (all pinned)

| what | file | sha256 |
|---|---|---|
| start checkpoints G_s0 … G_s9 | ct-s1a/runs/G_sN/G_sN.final.pt (3060 host) | s0 61562163db840693311c7f65de204c22c6dc1d44255dde4d35902f146b29f69f · s1 58af9662e67b7badeb3f4ee66bf1066ec32d7b5ef8d0a49206f6f302fe3a3c5d · s2 3517ece602516c9655a7930c219268cf444d2db397c1a3638561f6dce0db2896 · s3 90bff114043d30e0f6fbae2fc9794862463b86bee96c416700d9a97f68e9775d · s4 928896b3891cf35fd04839cba300c3932408426f981f57a9211f5201a4f5627b · s5 0ad60c33efd568950a77fd79c48b81d9645aa1623697fcb09413248da13ceac1 · s6 5c5532b2935df7977e1feaf161cfb37bb4baeb558589d5d4ec17262a4ffb5748 · s7 13bcf0f059b75ee4701e3fbe09c44c845ea385a54c5b697e4b4986e6f805d248 · s8 ed1d655437c9e1d7220d8472f0c5f68d59ebd197ee8bcbd121a7b4355226c226 · s9 41b9c2c262c508ff2f212b83bc72589f9a4dec0516277ee534302e825738cf77 |
| EI training questions (band A13, 1,000) | train_A13.jsonl | 7cc3912f7f96ec96bb8960ae34cc4f9728c6d97f07c088bb8ff818aa9b547a39 |
| blind set (band A13, 1,000; sealed, unread) | blind_A13.jsonl | 58a5a18ad6a8034b5da85732437bc800535bf5c5ddc0a3579ffe10c67e9e8e64 |
| original training rows | ct-s1a/data/train_G.jsonl.gz (S1A data, DATA_S1A.sha256: train_G.jsonl b97e2eee…) | as published |
| runner | run_ei_a_3060.py | 1ad70c46d44e17d867544cc4c2c98032f06878766ec8026d6ff9c032540cdcdd |
| training | ei_train_a.py | 2e2227b71cdb0b265cdc7ec1699643cff45dc5cc7f0a5f1d83622d83b345d13e |
| sampling | ei_sample.py | bf3d86758d2a7b00cbadc0b0b93f2af575f4dfb7370ce06ccf74495f12c32ec6 |
| verifier | ei_verifier.py (CLINGO_PIN 5.8.3) | 55322ffddf57de8a004c4c476bca442782914dff33d1ef6718b9ba076a0eaa4d |
| variants (arm c′) | ei_variants.py | b31f8bad2cad5e4d7b28b98eee3f4074083fa355c3ed5aceea447ea76dfc2fd5 |
| fact-set generator | s2_score.py | 2383addd0c0f215288b1fd5ccba18f5a86e8c643a68ff8f8d9fc10de8bd80580 |
| analysis (CPU host) | ei_a_score.py | 4210e8ad3f3cc4c12a882f04ed81e73c91af214bbde92ad83500961206d5bb83 |

**Checks before the freeze:**
- **P7, the start checkpoints:** the start checkpoints reproduce the published CT S1A evaluation exactly (900 of 900 programs
  per seed).
- **Tests:** 53 tests pass on the CPU host under clingo 5.8.3 (last run ending 2026-12-10T09:25:36Z):
  - test_ei_verifier.py ff361d17…, test_ei_train_a.py 0a12bc30…, test_ei_a_score.py e9518fc2…;
  - test_ei_variants.py 5a787173…, test_ei_sample.py ba7c9418…, test_ei_p3.py.
- **PersistentVerifier:** the verifier that runs between rounds on Windows gives the same verdict as verify() on all 5,400
  programs of the P3 stage A outputs (results_ei/verifier_equiv_p3a.json 2968510a…). The P3 scores are unchanged under the
  final verifier.
- **Dry run:** the whole pipeline ran once on CPU (seed 0 with the unscored 200-step smoke checkpoint; 12 questions, 6 P3
  questions in place of the blind set, 20 steps). It was plumbing only, not a result. The token match of arm a: 656,298
  against 651,218 tokens (+0.78 %).
- **Changes found by the dry run before the freeze:**
  - programs with a non-ASCII character are refused by the text screen before clingo runs. clingo's message callback crashed on
    such a program from the smoke model; no gold program contains one;
  - the solver's own messages are silenced;
  - a sampling-seed overflow was fixed.

## 3. Procedure (per seed N = 0..9, on the RTX 3060; run_ei_a_3060.py)

1. **Pin:** the sha256 of G_sN must match §2, else the seed is skipped and reported.
2. **Round 1:** sample K = 8 programs at T = 1.0 per training question from G_sN. A sample that hit the token budget is never
   accepted. The verifier decides; at most 2 distinct accepted programs per question are kept, shortest first.
3. **b1:** train FROM G_sN on train_G plus the kept programs: 1,000 steps, batch 32, lr 3e-4, AdamW (weight decay 0.01), 5 %
   warm-up then cosine, clip 1.0, the closed vocabulary of G_sN.
4. **c′1:** like b1, plus 2 code variants of G (ei_variants, S1A variable names) for every question with no accepted program in
   round 1.
5. **Round 2 of b:** sample from b1, verify, keep at most 2 per question over rounds 1–2 (shortest first). Then train **b**
   FROM G_sN (reset).
6. **Round 2 of c′:** sample from c′1, verify, keep likewise. Add variants for questions with no accepted program in either
   round, and train **c′** FROM G_sN.
7. **a:** train FROM G_sN on train_G plus G of all 1,000 training questions. Its step count is the smallest whose batches
   (same seeded order rule) hold at least b1's plus b's trained tokens (target ±2 %, logged).
8. **Evaluation:** start, a, b, c′ on blind_A13 (1,000) greedy, and 8 samples at T = 1.0 on a seeded 200-item subsample.
9. **Outputs:** all outputs except weights go to results/ct-ei-a-3060 with SHA256SUMS, and the weight hashes to
   SHA256SUMS_WEIGHTS. They go to the coordinator unread, and the coordinator recounts with ei_a_score.py before anyone reads
   them.

## 4. Metric, tests, falsifiers, invalidity (ei_a_score.py)

- **The one primary metric:** per blind item, the greedy program did not hit the budget and verify() accepts it.
- **Tests:**
  - per seed, the exact two-sided McNemar test (reported);
  - pooled, the exact two-sided sign test on all discordant pairs of all ten seeds.
- **H1** at α = 0.025. **H1c** at 0.05, and only if H1 holds.
- **Falsifiers:** H1 is refuted if any of these holds:
  1. the pooled difference b − a is below **X = 1.4 points**, or p ≥ 0.025;
  2. b is strictly ahead of a in **fewer than 6 of 10 seeds** (a tie is not ahead);
  3. b's pooled confident-wrong rate (one answer set, a wrong answer) exceeds a's by more than **Y = 2 points**.

  H1c has the same form.
- **Reported only:**
  - the strata weak {s0, s1, s9} and strong (the rest), fixed from the published testI counts below 200 of 300;
  - the start model; pass@8; the sample entropy; per-seed tables.
- **Invalidity rule:** audit() (200 denser fact sets) on every kept self-generated program of b and c′. More than
  max(5, 0.5 %) failures make the run **invalid**. It is then reported as a verifier-gap case, and the verifier is fixed by an
  amendment before any rerun.
- **Hand check:** every blind item that a final model solves although its start checkpoint solved nothing at that depth is
  inspected by hand before any report.
- **Named risk (stated before the data):** the seven strong seeds have little room. P3: s4 has a learnable share of 0.07. So H1
  can fail falsifier 2 even if the weak seeds gain. That outcome is reported as "EI helps only where the start model is weak",
  not as a pass.
- **What a pass would show:** a gain in distribution (depths 1–3). It shows nothing about depth 4 or more, where P3 found almost
  no hits.

## 5. Resources and stops

- **Card:** RTX 3060, synthetic CT data and code only.
- **Kit:** built by af and pushed to vi-ft-kits by the coordinator after the coordinator's name scan.
- **Cost (Schätzung from the measured P3/P7 runs):** about 1.2 h per seed, about 12 GPU-h in all.
- **Stopping:** STOP-EI-A.md ends the run between steps. A step whose output exists is skipped on restart.
- **GRPO reopening rule:** the rule of the draft (§8) applies after round 2. Its pools for stage A are the three depth bands
  A13, A4 and A5, measured on seed 0's final b model in a separate, later step that needs the user's yes.
