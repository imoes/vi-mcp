# PREREG CT EI A, Amendment 2 (FROZEN): ten more start checkpoints before pre-check E

**Status:**
- **Frozen** together with Amendment 1, after the coordinator's check of draft v1 (a1c2f16b…, clingo-think 92e9364c; GO at
  11:25:56Z). The frozen text is draft v1 with only the title and this status line changed. Nothing runs before the
  coordinator's go for a 3060 slot.
- **The user's decision** (decision sheet of 11.12., relayed by the coordinator at 11:04:51Z): train ten more seed models first.
  The coordinator gave the expectation with it: about 6 instead of 3 weak seeds, and an MDE of about 1.8 instead of 2.6 points.
- It amends PREREG_CT_EI_A.md (9bee361f…) as already amended by PREREG_CT_EI_A_AMEND1.md. What it does not change stays as
  frozen there.
- **Why.** Stage A's diagnosis D2 (RESULT_CT_EI_A.md, 875b0b24) found the ceiling: most of G_s0 … G_s9 already answer almost
  every question, so EI has nothing to improve on them. Amendment 1 runs only eligible seeds; its expectation is 3 of 10 (s0, s1,
  s9; Hypothese). Three seeds give an MDE of 2.6 points, and stage A's weak seeds disagreed on far more items than the 0.20 of
  the power model (Amendment 1 §2). More seeds are the only lever that does not change the method.

## 1. The ten new seed models G_s10 … G_s19

- **Recipe, identical to G_s0 … G_s9** (PREREG_CT_S1.md with its Amendment 2; record G_sN.train.json of the S1A run):
  - s1a_train.py, arm G, the same S1A data (train_G, DATA_S1A.sha256: b97e2eee…), the same closed vocabulary of all eight data
    files;
  - from scratch, 4,838,912 parameters (d 256, 6 layers, 8 heads, RoPE);
  - AdamW lr 1e-3, weight decay 0.01, 5 % warm-up then cosine to 0 over 5,000 steps, batch 32, clip 1.0, fp32, 4 threads;
  - **only --seed differs: 10, 11, …, 19.** The seed sets torch's generator and the batch-order generator, so the initial
    weights and the batch order are new draws.
- **Runner:** run_ei_a2_seeds_3060.py, on the 3060 with the same venv as Amendment 1. In this order:
  1. **Code and data pins:** s1a_train.py (56ad2647…) and gpt.py (76e53aaa…), as in the S1A run, and the eight S1A data files
     against DATA_S1A.sha256 (uncompressed content). One mismatch: no training.
  2. **Stack check:** G_s0 is retrained from scratch to step 201 in a scratch directory, never in runs/G_s0. Its logged losses at
     steps 0, 100 and 200 are compared with the stored record of G_s0 (5.18505, 0.73937, 0.42650). **Any |difference| > 0.05
     ends the run before any new seed is trained**, and the coordinator decides.
     - Why a tolerance and not bitwise equality: a different torch or CUDA build may reorder floating-point sums. The check is
       meant to catch a changed recipe, data or vocabulary, not rounding. 0.05 is well below the loss drop it watches (5.19 to
       0.74 by step 100). The value is a judgement, not a measurement (Hypothese).
     - The CPU dry run (§5) shows how far a different stack lands.
  3. **G_s10 … G_s19**, one at a time, into ct-s1a/runs/G_sN/, the path the rerun reads. A seed counts only if its record says
     complete at step 5,000.
  4. **out/seeds_a2.json:** per seed the sha256 of G_sN.final.pt, its steps and training seconds, plus the stack check. Its
     sha256 goes into the log.
- **Pins of the new seeds.** Their hashes cannot exist before training. The pins are the hashes in seeds_a2.json, written by
  the runner right after each seed's training. Pre-check E writes the same file's sha256 into precheck_e.json and the log. A
  checkpoint whose hash differs from its pin, or a seed without a pin, is not eligible.
- **No look at the new seeds before E.** The runner evaluates nothing. Pre-check E is the first and only look, and its rule is
  fixed (§2).
- **Cost:** the ten G seeds of the S1A run took 1,386–1,426 s of training each on the 3060 (G_s0 … G_s9 .train.json). Ten new
  seeds: about 3.9 h, plus about 1 min for the stack check.

## 2. Pre-check E on all 20 seeds

- E runs as frozen in Amendment 1 §2, on **G_s0 … G_s19**: greedy answers to the 200 questions of elig_A13.jsonl (47e630aa…),
  judged by verify_informative. **Eligible iff greedy accuracy ≤ 0.90.**
- precheck_e.json now holds `eligible_all` (every eligible seed), `eligible` (the seeds that run, §3) and `seeds_a2_sha256`.
- Seeds 0–9 keep their frozen pins (PREREG_CT_EI_A §2). The file seeds_a2.json can never override them.

## 3. How many seeds run

- **Fewer than 3 eligible: no run**, as in Amendment 1 §2. The coordinator reports it with precheck_e.json. Nothing is trained
  in the EI loop. No further seeds are added under this amendment.
- **3 to 10 eligible:** exactly the eligible seeds run.
- **More than 10 eligible:** the **10 with the lowest seed numbers** run. The rule depends only on the seed number, which is
  fixed before E, and not on accuracy, so it selects nothing by outcome. The remaining eligible seeds are listed in the result,
  not run. The cap keeps S inside the frozen power table (S ≤ 10) and the cost inside two 3060 slots (§5).
- **Yield, by a binomial model (Schätzung):** if each seed is eligible with probability p, independently: at p = 0.3 (stage A:
  3 of 10), P(S < 3) = 0.035, P(S > 10) = 0.017 and E[S] = 6; at p = 0.2, P(S < 3) = 0.21; at p = 0.4, P(S > 10) = 0.13. Seeds
  0–9 are not new draws; their eligibility is decided by E like the others, and stage A's blind start (s0, s1, s9) is only a
  Hypothese for it.

## 4. Falsifiers and X by S, restated

Unchanged rule (Amendment 1 §2; ei_power.py, exact, α = 0.025 two-sided, power 0.8, 1,000 items per seed, discordance 0.20):

| S | 3 | 4 | 5 | **6** | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| X (points), falsifier 1 | 2.6 | 2.3 | 2.0 | **1.8** | 1.7 | 1.6 | 1.5 | 1.4 |
| falsifier 2: b ahead in at least ⌈S/2⌉ + 1 seeds | 3 | 3 | 4 | **4** | 5 | 5 | 6 | 6 |

- **At the expected S = 6:**
  - falsifier 1: H1 is refuted if the pooled difference b − a is below 1.8 points, or p ≥ 0.025;
  - falsifier 2: H1 is refuted if b is strictly ahead of a in fewer than 4 of the 6 seeds (a tie is not ahead);
  - falsifier 3 is unchanged: b's pooled confident-wrong rate exceeds a's by more than Y = 2 points.
- The same discordance caveat as in Amendment 1 §2 holds: on stage A's weak seeds a and b disagreed on 13–85 % of the items,
  so X is not cautious for such seeds. It is kept for comparability.
- The scorer (ei_a1_score.py) already reads S from precheck_e.json's `eligible` and takes X and falsifier 2 from S; it needs
  no change.

## 5. Order, slots, code, dry run

- **Order:** freeze (Amendments 1 and 2) → coordinator's go for a slot → run_ei_a2_seeds_3060.py → coordinator's go for a slot
  → run_ei_a1_3060.py (E on 20 seeds, then the rerun).
- **Slots (Schätzung):**
  - slot 1: the ten seeds, about 3.9 h;
  - slot 2: E (about 20 min for 20 seeds) plus about 1.3 h per running seed, from stage A's run. At S = 6 about 8 h; at
    S = 10 about 13.3 h.
  - The rerun resumes from its DONE markers and precheck_e.json. If a slot would go past 12 h, the coordinator places
    STOP-EI-A1.md, which ends the run between seeds, and the rest runs in a further slot. **Nothing is scored before every
    running seed is done.**
- **Code (sha256):** run_ei_a2_seeds_3060.py (new) and run_ei_a1_3060.py (changed: the pins of seeds 10–19 from
  seeds_a2.json, E on 20 seeds by default, the cap). The hashes go into code.sha256 at the freeze. Everything else is unchanged
  from Amendment 1 §5.
- **Tests:** test_ei_a2.py (the cap keeps the lowest seed numbers; seeds_a2.json pins only seeds without a frozen pin; the
  stack-check comparison passes, fails and treats a missing step as a failure; the recipe constants). All EI tests: 66 of 66
  pass.
- **Code (sha256 at this draft):** run_ei_a2_seeds_3060.py 4257b9ab…, run_ei_a1_3060.py 5e189301…, test_ei_a2.py 21fa7319….
- **CPU dry run** (2026-12-11 11:09–11:24Z, torch 2.15.0+cpu, the published S1A data checked against DATA_S1A.sha256;
  plumbing only, not a result):
  - **Stack check on CPU, a different stack from the 3060's:** |loss difference| 0.0 at step 0, 0.0001 at step 100, 0.012 at
    step 200, against the tolerance 0.05: PASS. The drift grows with the steps, as floating-point reordering would; on the
    3060's own stack it should be smaller (Hypothese).
  - The seed path: G_s10 and G_s11 at 20 steps (dry), with hashes in seeds_a2.json; a second start resumed without retraining.
  - **E against the new pins** (`--seeds 0,10,11`, 4 eligibility questions): s0 had no checkpoint in the dry layout and was
    "missing, unpinned or SHA-MISMATCH; not eligible"; s10 and s11 were read through their seeds_a2.json pins. precheck_e.json
    carried `seeds_a2_sha256`, `eligible_all` and `eligible`. With 2 eligible, the run stopped with "fewer than 3 eligible
    seeds; no run", so the no-run path ran as written.
  - Two faults the dry run found and that are fixed: the trainer's flag is `--stop-at`, not `--stop_at`; and the dry layout
    lacked the S1A data that the closed vocabulary needs (on the 3060 it is the S1A run's own directory, which the new data pins
    now check).
