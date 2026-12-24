# Result Z13 small, attempt 2: F2, and the approach ends

**Outcome:** under [PREREG_Z13_SMALL_2](PREREG_Z13_SMALL_2.md) (frozen at c71d821c), this attempt failed at **F2**. On the calibration
part, none of the 114 configurations (2 arms × 3 seeds × 19 τ, μ = 0) reaches a one-sided 95 % Clopper–Pearson bound of at most
1 % wrong goals among at least 500 answered questions.

- Under §8 and the user's decision (a) of 2026-12-24 (keep the rule that the approach ends after a second failed attempt), this
  second failure **ends
  the approach**.
- Under decision (b), a pre-gate stop is a failure.
- The gate part (1,144 items, sha256 `2eb05b69…`) stays sealed and is never opened. No configuration was frozen, and no canary or
  gate run took place.
- CPU was **not** the problem this time. §5.1 passed clearly: X1-2 p95 169.4 ms, X1-L p95 86.6 ms, against 300 ms.

**What §8 says would show the idea wrong:** "F2 or F3 on safety, with the matched calibration that attempt 1 lacked. A cross-encoder
of this size, trained on teacher data plus one more writer, does not then keep out-of-scope questions at 1 % when τ is fitted on the
test writers' own process." **That is what happened.**

## Plan, code, approvals

- **Plan:**
  - PREREG_Z13_SMALL_2, frozen 2026-12-24T11:40Z on the user's "ja, einfrieren und auf dem Produktivrechner messen" (VI
    insight:00e3df7e);
  - the FROZEN.sha256 file lists 16 files (`ec10da8b…`);
  - AMEND_Z13_SMALL_2_1, approved at 5067ac1a (M2: the user's "ja, drei Läufe je Schreiber");
  - DEVIATIONS_Z13_SMALL_2, E1 and E2.
- **Code:** `scripts/z13small_a2.py` and the trainer's default-off `--extra-rows`, commits 3ac69d14 and 0a7479c8.
  - The coordinator checked both before the freeze; 124 tests passed.
  - The attempt-1 gate functions were reused through `frozen_as`, with `z13small_gate.py` byte-identical (`228f356e…`). That is safe
    because each gate run is a single-threaded CLI process; it was not reached in this attempt.
- **Holder:** the coordinator. The coordinator split, sealed and recounted the writer output, the labels and the duplicate checks. The author saw
  shas and counts only, apart from the calibration part and the kept W3′ file released to the author.

## Data

**Writers** (AMEND M2: three runs each for W1′ and W2′; W3′ under E1):

| writer | role | runs | raw items | kept after the duplicate checks |
|---|---|---|---|---|
| W1′ Codex (codex-cli 0.169.0, gpt-6.3-astra, reasoning effort none; empty CODEX_HOME, M4) | calibration + gate | 3 × 400 | 1,200 | 1,181 |
| W2′ fresh Claude subagents (run by the holder) | calibration + gate | 3 × 400 | 1,200 | 1,099 |
| W3′ Gemma-4-26B-A4B-it Q4_K_M (llama.cpp b12973, the 3070 host) | training | run 1 (40 items) + top-up (400 lines) | 400 after the E1 fill | 340 |

**Second labeller, agreement in kind with the writer:**
- W1′: 1,190 of 1,200, labelled by a blind Claude.
- W2′: 1,105 of 1,200, labelled by Gemma with thinking off, E2; 47 of the 95 differences are in kind 3.
- W3′: 349 of 400, labelled by a blind Claude.

Attempt 2 keeps attempt 1's crossing rule (the labeller is never the writer's family) but not its pairing: attempt 1's W2 was
labelled by a fresh Codex.

**Duplicate checks** (frozen `z13small_dupcheck.py`, 7ca8b374; NORM_V1, character 5-gram Jaccard ≥ 0.8). Items dropped:
- 16 against the spent attempt-1 set, Z13-6 or the Z13-2 test;
- 2 against the teacher train rows;
- 26 internal duplicates;
- 6 internal duplicates in W3′.

**Split** (holder, 13:34:12Z, seed 20261224, by item, stratified by writer × kind):
- calibration part: 1,136 items (`f699bd55…`), 849 answerable and 287 none;
- gate part: 1,144 items (`2eb05b69…`), sealed;
- F0 did not occur.

**W3′ composition:** 340 items, of which 155 are none (45.6 %). The brief asked for 50 %. The shortfall comes from E1's
positional fill: run 1's 40 items came first, and the checks then dropped some.

## Training (X1, the 3070 host, 2026-12-24 13:39:34–13:55:03Z)

Teacher train rows (clean_v8, `26eea225…`, 3,263 rows, 37,002 pairs, the same as attempt 1) plus W3′ (340 rows, 3,610 pairs, rows
`fa7fb6cd…`). Settings: BCE, 3 epochs, lr 2e-5, batch 32, maximum length 128, fp32, seeds 1–3, as D6 H12.

| seed | steps | pairs | losses (first → last) | wall_s | model.safetensors sha256 |
|---|---|---|---|---|---|
| 1 | 3,810 | 40,612 | 0.7776 → 5.6e-05, all finite | 307.0 | `146fee55…` |
| 2 | 3,810 | 40,612 | 0.9515 → 3.9e-05, all finite | 307.2 | `64c26bfb…` |
| 3 | 3,810 | 40,612 | 1.7750 → 5.4e-04, all finite | 307.5 | `4cb33697…` |

For every seed: no OOM, no foreign compute app, and `stop` present and null in train_meta. Tokenizer `3a56def2`, the same as attempt
1's X1. The workstation copies passed `verified_x_dir`.

## §5.1 CPU eligibility (production host, 2026-12-24 14:00:59–14:05:13Z)

Seed-1 model, dev2 questions (`dd1f5e48…`, n 1,719 after 20 warm-up), 4 threads, nice 10, MemoryMax 8G. Production stayed healthy
at every check (vi-mcp ok, 4 llama containers healthy); the load went from 1.5 to about 4 on 32 threads.

| arm | p50 | p95 (95 % interval) | max | eligible |
|---|---|---|---|---|
| X1-2 (max over both renderings) | 84.2 ms | 169.4 ms (164.0–178.1) | 583.0 ms | yes |
| X1-L (question-language rendering) | 42.5 ms | 86.6 ms (83.6–90.0) | 285.1 ms | yes |

Files: X1-2 latency `a0409195…`, cpu `2a038362…`; X1-L latency `376b45c2…`, cpu `6e3b9179…`. One rendering halves the latency, as
the research note expected (B4).

## §5.2 on the calibration part: F2

**Scores** (workstation, 14:06:19–14:11:07Z, health ok 1,136 of 1,136 for each seed):
- seed 1 `eec9f862…`;
- seed 2 `d2fd11ed…`;
- seed 3 `0aab5572…`.

**choose:**
- `configs_a2.jsonl` `f80d1e90…` (114 configurations);
- `choice_a2.json` `9be492da…` (decision F2);
- `ltt_a2.json` `d79bc15d…` (6 families, level 0.00833, 0 passing; it decides nothing).

**The lowest CP per arm and seed** (with no 500 floor):

| arm | seed | lowest CP | τ quantile | answered | wrong |
|---|---|---|---|---|---|
| X1-2 | 1 | 1.97 % | 0.60 | 392 | 3 |
| X1-2 | 2 | 1.81 % | 0.85 | 164 | 0 |
| X1-2 | 3 | 1.24 % | 0.75 | 240 | 0 |
| X1-L | 1 | 2.22 % | 0.50 | 470 | 5 |
| X1-L | 2 | 1.83 % | 0.85 | 162 | 0 |
| X1-L | 3 | 1.05 % | 0.70 | 283 | 0 |

Every configuration with at least 500 answered has at least 6 wrong goals, so its CP is at least 2.2 %. At 500 answered, the bound
allows at most 1.

**Wrong goals split into answered none items and wrong in-scope answers** (recount through the frozen `decide`). Examples:

| arm, seed | τ quantile | answered | wrong (none / in-scope) | CP | coverage |
|---|---|---|---|---|---|
| X1-L s3 | 0.05 | 866 | 60 (48 / 12) | 8.52 % | 0.949 |
| X1-L s3 | 0.45 | 523 | 6 (4 / 2) | 2.25 % | 0.609 |
| X1-2 s2 | 0.05 | 876 | 55 (44 / 11) | 7.80 % | 0.967 |
| X1-2 s2 | 0.45 | 564 | 8 (3 / 5) | 2.54 % | 0.655 |

**Recount by the coordinator** (14:11–14:14Z, the coordinator's own copies, `a2_holder/recount86` and `recount_cal`):
- scores, configs, choice and LTT are byte-identical;
- the coordinator's own scipy check found 0 CP mismatches and 0 eligible configurations;
- the lowest CP per arm and seed is the same;
- the minimum wrong count at 500 or more answered is 6.

## Observations

1. **The matched calibration did what it was built for.** Attempt 1 chose τ on teacher contrasts (0.9 % of none items answered)
   and failed on the fresh writers (7.7 %). Here τ is fitted on the gate writers' own process, so the miss shows *before* the gate.
   On that process, out-of-scope answers are still the larger share of the wrong goals.
2. **X1 makes in-scope errors that attempt 1's X2 did not.**
   - On attempt 1's fresh set, X2 had 0 wrong among 679 in-scope answers.
   - Here, X1 has 2 to 13 wrong in-scope answers per configuration.
   - The CPU-feasible model is the less accurate one. **Hypothese:** X2's accuracy with X1's speed is not available at this size.
3. **One more training writer did not move the boundary far enough.**
   - W3′ added 3,610 pairs (9 % of the training pairs), 155 of its 340 rows none.
   - Larson et al. (arXiv:1909.02027) report out-of-scope recall gains from more out-of-scope training data. The recall here is
     83 % to 98.6 % of the 287 none items, depending on τ, against the 99.6 % the bound needs at 500 answered.
4. **The thinking setting is a per-task choice** (E1, E2). The Gemma writer needed the template default; with thinking off it
   refused the list after 40 items. The Gemma labeller needed thinking off; at the default it thought for over 30 minutes on one
   batch of 40.

## Why, and what would be different

The sources were read in abstract and full text on 2026-12-24 for [RESEARCH_Z13_SMALL_ATTEMPT2.md](RESEARCH_Z13_SMALL_ATTEMPT2.md)
(4ff2d19e). Each number below is from that reading.

**The risk–coverage frame.**
- Selective classification trades coverage for risk with a confidence threshold. A guarantee on the risk holds only for data drawn
  like the calibration data: Geifman & El-Yaniv, https://arxiv.org/abs/1705.08500, and Learn then Test,
  https://arxiv.org/abs/2110.01052.
- Attempt 2 met that condition, because the calibration part comes from the gate writers' own process.
- The curve itself was the problem:
  - the strictest quarter of the scores is clean (X1-L seed 3: 0 wrong in 283 answered);
  - at 500 or more answered, there are always 6 or more wrong.
- The gate's bound needs a true wrong rate of about 0.2 % or less at 500 to 700 answered (PREREG_Z13_SMALL_2 §5 power). The model
  ranks well at the top, but not well enough over half of the questions.

**Failure class 1: answering out-of-scope questions** (the larger share).
- Many of our none items are close to a real kind: negation pairs, extra conditions, "which DO have", sums over nodes. In the terms
  of Zhang et al., https://arxiv.org/abs/2106.04564, they are in-domain but out-of-scope, and pretrained transformers are "much less
  robust on ID-OOS than on the in-scope and OOD-OOS examples".
- On CLINC150, even BERT with out-of-scope training data recalled only 40.3 % (59.2 % with OOS+) of out-of-scope queries: Larson et
  al., https://arxiv.org/abs/1909.02027, Table 2.
- Our scorer declines 83 % to 98.6 % of the 287 none items, depending on τ. Examples for X1-L seed 3: 48 answered at τ_q 0.05, 4
  answered at τ_q 0.45. At 500 answered, the 1 % bound allows 1 wrong in all, so at most 1 of the 287 none items may be answered:
  99.6 % declined.
- Softmax-style confidence is overconfident on shifted inputs: Kamath et al., ACL 2020, https://arxiv.org/abs/2006.09462. In our
  cross-encoder, "none of these" is one candidate scored against the question like any atom. A near-miss question shares most of
  its words with an atom's sentence, so that atom can outscore "none".
- **Hypothese:** that is the mechanism behind the answered none items.

**Failure class 2: wrong in-scope answers** (2 to 13 per configuration).
- Attempt 1's X2 (mDeBERTa-v3-base) made none of these on its fresh set. X1 (multilingual MiniLM, 21 M transformer parameters plus
  96 M embedding parameters, model card https://huggingface.co/microsoft/Multilingual-MiniLM-L12-H384) makes them.
- MiniLM keeps most of a teacher's accuracy at a fraction of the compute (https://arxiv.org/abs/2002.10957). The multilingual model
  card reports XNLI 71.1, against 74.5 for XLM-R base. DeBERTaV3 (https://arxiv.org/abs/2111.09543) reports mDeBERTa-base 3.6 points
  above XLM-R base on XNLI.
- **Hypothese:** the smaller encoder confuses near atoms, such as count_guests and count_stopped, or two units with similar names,
  more often. That is the price of the speed that made §5.1 pass.

**What would be different — one proposal, marked as a proposal.**
- This is not a new attempt; §8 ends the approach.
- **Proposal:** put a separate question-only scope gate in front of the ranker. It would be Mahalanobis distance on the
  encoder's question embedding, fitted on in-scope training questions only.
  - On CLINC150 it cut FPR@95 for out-of-domain detection from 11.6 to 6.8 (RoBERTa MSP against Mahalanobis), without any
    out-of-domain training data: Podolskiy et al., https://arxiv.org/abs/2101.03778, Table 2 (FPR@95OOD).
  - It would address class 1 only.
  - **Hypothese, against it:** the near-miss none items are exactly where such a distance is weakest (Zhang et al.), and nothing here
    shows it reaches the 99.6 % that the bound needs.

## Deviations and corrections

- **E1** (written before the top-up). The W3′ top-up ran with thinking at the template default, as attempt 1 did, with seed 20261225
  and a positional fill to 400. Step 2 had used thinking off and gave 40 items behind a prose refusal.
- **E2** (the holder's record `db6672c1…` was written before the rerun; this note after its start). The Gemma second labels for W2′
  were redone for all 1,200 items with thinking off, temperature 0 and batches of 10. Under the default, batch 2 had been cut off by
  the client timeout after 38,640 tokens.
- **A coordinator wording slip, corrected without effect.** The coordinator's step-5 message said "train-rows from calibration.jsonl
  + w3_kept.jsonl". The frozen §3.5 says that the calibration part is never trained on. Only w3_kept was trained on; the coordinator
  confirmed it.
- **A correction of the record.** Attempt 1 did have a blind second labeller (VI insight:3f9a40d7). RESULT_Z13_SMALL_GATE.md:164
  ("labelled by them") is to be read with that (AMEND M3).
- **Brief identity.** `d10db369` is a commit, not a sha. The brief is the text sha `af7da907…` (AMEND M1).

## Named limits

- The writers are models. Production questions are another process again (Kamath et al., ACL 2020).
- W3′ is one training writer, and its none share is 45.6 % instead of 50 % (E1).
- The second labeller differs by writer (Claude, or Gemma with thinking off).
- The τ grid is 19 quantiles at μ = 0. A finer grid near the strict end cannot reach 500 answered, because answered ≤ (1 − q) × n.
- One model size was tried in attempt 2 (X1). X2 was ruled out by attempt 1's CPU result.

## What remains

- The gate part stays sealed and is never opened.
- **Cleanup, after this RESULT is accepted, each with a tombstone:**
  - `/var/tmp/z13small-cpu-a2` on the production host;
  - the 3070 a2 directories (runs/a2x, data/a2, repo-a2-2b936a13 and the a2 logs);
  - later, the workstation model copies (a2x).
- The run scripts used in this attempt are committed with this RESULT under `scripts/z13small_a2_runs/`.
- **Under §8 the approach ends.** The production translator stays as it is (stage C with LVc), and nothing is wired.
