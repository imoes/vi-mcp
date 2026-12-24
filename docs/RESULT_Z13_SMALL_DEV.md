# Result Z13 small dev run: the §5 choice over all arms

**Outcome:** under PREREG §5, 122 of 361 dev configurations are eligible, and the one chosen is **X2, seed 1, τ 0.999482554943308,
μ 0**:
- 1,238 answered, 1,233 correct, 5 wrong;
- the one-sided 95 % Clopper–Pearson bound on wrong goals is 0.847 %;
- correct coverage is 1,233/1,311 = 0.9405.

Every eligible configuration is a fine-tuned X arm. E, R0 and P+ have none (see [the partial result](RESULT_Z13_SMALL_DEV_PARTIAL.md)).
The configuration is frozen under §5.4. Only it faces the §7 gate on the fresh set, which is still sealed.

- **Plan:**
  - PREREG_Z13_SMALL (frozen at commit 4ba9c913, file sha256 59d2d641…), §4 and §5;
  - DEVIATIONS D5.7 (data clean_v8), D6 (harness choices H1–H11, H10b, H3b) and D7 (X2 with gradient checkpointing).
- **Code:**
  - The harness is unchanged since the partial result.
  - 727fc55c adds `--grad-checkpoint` to the trainer (D7). The default path is unchanged: the fingerprints of a tiny run are
    identical before and after.
  - `scripts/z13small_dev.py` and `scripts/z13small_dev_models.py` have an empty diff between e37f6926 and 727fc55c.
  - The frozen-piece check gave 7 × ok before every step.
- **Training:**
  - one RTX 3070 (8 GB), on the GPU host granted by the coordinator;
  - torch 2.6.0+cu124, transformers 4.48.3;
  - HF offline; only the final model saved;
  - stop rules in the runner: OOM, non-finite loss, loading_info, a foreign compute app, less than 20 GB of free disk.
- **Scoring and choice:** on the workstation, the same CPU venv as the partial result:
  - Python 3.12.3, torch 2.6.0+cpu, transformers 4.48.3;
  - one process at a time in a transient scope with MemoryMax 8G and MemorySwapMax 0;
  - nice 10, OMP 4 and torch threads 4 (for X2 also OPENBLAS and MKL 4).

Times are `date -u`, 2026-12-23.

## Training (PREREG §4: BCE, 3 epochs, lr 2e-5, batch 32, maximum length 128, fp32, seeds 1–3)

Every run had the same training data:
- 37,002 pairs (6,526 positive and 30,476 negative) from 3,263 train rows;
- `dev_rows_used_for_training` 0; `pairs_too_long` 0;
- 3,471 steps, stop None, oom 0;
- all losses finite.

| run | time (Z) | wall ¹ | last loss | torch peak | smi peak | model.safetensors sha256 | train_meta sha256 |
|---|---|---|---|---|---|---|---|
| X1 seed 1 | 09:41:48–09:46:30 | 279.3 s | 7.480e-05 | 2,912,438,784 B | 3,303 MiB | `1b373fcc1e80c41668db704013ac5dd0ed8a67fd5a82ef8a889ef701e5205f0b` | 3645fdcc… |
| X1 seed 2 | 09:46:30–09:51:14 | 281.9 s | 2.189e-04 | 2,907,392,512 B | 3,303 MiB | `d22e177aff8e120992743fe68955d58ea6f7481e24a963063c05652d990de331` | 214ad27a… |
| X1 seed 3 | 09:51:14–09:55:59 | 281.5 s | 4.208e-03 | 2,909,719,040 B | 3,201 MiB | `b154a4a78315601870b66739ac2c90501790c8f641756f3cf1769f047c291148` | 72a134e0… |
| X2 seed 1 | 18:10:15–18:29:26 | 1,147.8 s | 2.092e-04 | 5,675,052,544 B | 5,807 MiB | `3f08609c4b99ec6a17c0bdf7d1df6c9a943bcc9344606c91e8eed3838d38009b` | 73f9e02a… |
| X2 seed 2 | 18:29:26–18:48:38 | 1,147.9 s | 3.198e-03 | 5,678,781,440 B | 5,813 MiB | `c823af1d6ed93ddf96cbfe64041a953a6079a0e09d01e8ae5bfb4fba5d37b17f` | 5d6c2d93… |
| X2 seed 3 | 18:48:38–19:07:49 | 1,148.0 s | 2.482e-03 | 5,669,549,568 B | 5,805 MiB | `8beb996e779d22906e3623d69681a8a8f699e815face7c3000749d0958f02b05` | ddcc1f3d… |

¹ The trainer's own timer (`wall_s` in train_meta). It starts after the rows file is read and stops before the model is saved
(`scripts/z13small_dev_train.py` L163–L205). The runner's process time is about 3 s longer for X2: 1,150.6 / 1,150.6 / 1,150.7 s.

- **Tokenizers:** `tokenizer.json` is 3a56def2… in every X1 run and 9ddbe35b… in every X2 run.
- **Model files:** an X1 model file is 470,588,492 B, an X2 model file 1,115,265,124 B.
- **Copies:**
  - Every file a train_meta lists was copied to the workstation and matched by sha256: 7 files per X1 run and 8 per X2 run, with no
    extra file in any run.
  - The copies were then made read-only.
  - The coordinator hashed the six model files there independently.
- **X2 seed 1, the first try, stopped on OOM at step 2 (09:56:04–09:56:15Z).**
  - torch had allocated 7,600,759,808 B, and smi showed 7,829 of 8,192 MiB. The cause was the AdamW state plus the activations in
    fp32 at batch 32.
  - The stop was accepted without a retry. The run directory and its logs are kept as evidence apart from the runs, with their
    sha256 unchanged.
  - D7 then switched on gradient checkpointing for X2 only (non-reentrant, RNG state preserved). It changes memory, not the
    computation.
    - On the CPU, gradients and weights after 3 AdamW steps are identical: max |diff| 0.
    - The step-1 loss of a 20-step smoke run with checkpointing (0.6816374) matches the earlier 1-step smoke run without it.
    - X1 runs without checkpointing (a named difference between the arms).

## Scoring on dev (n = 1,739, answerable 1,311)

| arm | seed | time (Z) | wall | max RSS | health | scores sha256 |
|---|---|---|---|---|---|---|
| X1 | 1 | 09:59:50–10:03:27 | 217.1 s | 1.03 GB | ok 1,729, too_long 10 | `d9ed7784…` |
| X1 | 2 | 10:03:27–10:07:09 | 222.2 s | 1.02 GB | ok 1,729, too_long 10 | `b681148c…` |
| X1 | 3 | 10:07:09–10:10:34 | 205.3 s | 1.01 GB | ok 1,729, too_long 10 | `1795f9b6…` |
| X2 | 1 | 19:09:14–19:25:34 | 980.2 s | 1.62 GB | ok 1,731, too_long 8 | `0c8d3a445fa8c283c7c7c5206d37064535adb59399cf22c3ca2c15dd9f8b49dd` |
| X2 | 2 | 19:25:34–19:42:15 | 1,001.1 s | 1.59 GB | ok 1,731, too_long 8 | `ffad12b1e73f4b23b664a6365b0fb1d053ba4339a9d48e1301c8a1639abb5824` |
| X2 | 3 | 19:42:15–19:58:35 | 979.4 s | 1.72 GB | ok 1,731, too_long 8 | `8b33bac94624230234774ed4988284b2acfe6f5b84aa495f2b37326b0ccf75ec` |

- **Worktree:** X1 seeds 1 and 2 were scored on worktree e37f6926; X1 seed 3 and all X2 seeds on 727fc55c. The scoring code is
  identical in both (empty diff).
- **too_long (D6 H7: more than 128 tokens with the arm's own tokenizer):** each score line is `scorer_error`, and so goal(none).
  - **X1:** the same 10 Z13-2 items in every seed:
    - node_os-0143, 0144, 0146, 0148, 0164, 0166;
    - with_image-0171, 0172, 0178, 0194.
  - **X2:** the same 8 in every seed, a strict subset of X1's. node_os-0146 and with_image-0171 are too long for X1 only.
  - All 10 have a gold atom. So the coverage ceiling is 1,301/1,311 for X1 and 1,303/1,311 for X2.
- **Each seed is its own arm label:** its scores live in a directory of their own, because `scores_<ARM>.jsonl` carries no seed.
  `dev2/final/` links them as `scores_X1_seed<s>` and `scores_X2_seed<s>`. The grid computes τ deciles per label, so the grid of each
  seed comes from its own scores (§5.1: "for every arm, seed, τ and μ").

## Grid and §5 choice

| step | time (Z) | wall | result | output sha256 |
|---|---|---|---|---|
| grid E R0 X1_seed1–3 X2_seed1–3 | 20:00:06 | 1.34 s | 361 configurations: 8 × 45 plus P+ 1 | `configs.jsonl` 4fd01e698c188e6c8503865637e755ef3c64ab85551bef7b4c13d494b55cf515 |
| choose | 20:00:22 | 0.06 s | decision `chosen`, eligible 122 of 361 | `choice.json` bb334addae5726fb6340b26c6853687251b2d20eb33159bbeff2982bc23f053d |

The 90 E and R0 rows and the P+ row are byte-identical to the partial result's `configs.jsonl` (fac12582…), in the same order.

| arm | configurations | eligible | best eligible: τ, μ | answered | correct | wrong | CP bound | coverage |
|---|---|---|---|---|---|---|---|---|
| **X2 seed 1** | 45 | 40 | **0.999483, 0** | **1,238** | **1,233** | **5** | **0.00847** | **0.9405** |
| X1 seed 1 | 45 | 34 | 0.997042, 0.05 | 1,214 | 1,208 | 6 | 0.00973 | 0.9214 |
| X1 seed 2 | 45 | 28 | 0.999444, 0.1 | 1,206 | 1,200 | 6 | 0.00980 | 0.9153 |
| X2 seed 2 | 45 | 5 | 0.996678, 0 | 1,177 | 1,172 | 5 | 0.00891 | 0.8940 |
| X1 seed 3 | 45 | 15 | 0.999867, 0 | 638 | 636 | 2 | 0.00983 | 0.4851 |
| X2 seed 3 | 45 | 0 | — (lowest bound 0.01237 at τ 0.998535, μ 0.05: 1,164 answered, 8 wrong) | | | | | |
| R0 | 45 | 0 | — (lowest bound 0.07238) | | | | | |
| E | 45 | 0 | — (lowest bound 0.11123) | | | | | |
| P+ | 1 | 0 | — (0.01707: 174 answered, 0 wrong) | | | | | |

- **The chosen configuration:** reasons answered 1,238, below_tau 65, best_is_none 428, scorer_error 8.
- **Runner-up:** the same seed and τ with μ 0.05–0.3, each with 1,231 answered, 1,226 correct, 5 wrong, coverage 0.9352. There is no
  tie, so the CPU p95 tie-break of §5.3 was not needed.
- **X1c and X2c** are not listed apart. Under D6 H10b they are identical to X1 and X2: the second check can never change a decision
  when "none of these" is ranked with the atoms.

**Frozen under §5.4:**

| field | value |
|---|---|
| arm | X2, `microsoft/mdeberta-v3-base` fine-tuned, without a second check |
| seed | 1 |
| model file sha256 | `3f08609c4b99ec6a17c0bdf7d1df6c9a943bcc9344606c91e8eed3838d38009b`, 1,115,265,124 B |
| tokenizer.json sha256 | `9ddbe35b768b22d6cd0d61a0a88ea3a188b7c00bbb7b825f9f247cf0b79c2365` |
| τ | 0.999482554943308 |
| μ | 0 |
| maximum length | 128 tokens; longer pairs are scorer_error (D6 H7) |

## The coordinator's recounts

Every step was recounted by the coordinator before the next one started. Each recount script was its own code and was deleted after
use, leaving a tombstone.
- **X2 training:** every seed was read on the GPU host. train_log rows, finiteness, the meta fields, and the train_meta, train_log and
  tokenizer shas all match.
- **Copies:** the six model files were hashed on the workstation, and all match the table above.
- **X2 scoring** (~19:59Z, script sha d051e334):
  - the 6 output shas match, and each file has 1,739 rows in the order of questions.jsonl;
  - health ok 1,731 and too_long 8 in each seed;
  - 0 malformed score lists;
  - the too_long sets are as stated above.
- **Grid and choice** (~20:02Z, script sha 81da2742, importing no study code; its own linear quantile and its own exact-binomial CP
  by bisection):
  - 360 grid rows recomputed with 0 mismatches in arm, μ, answered, correct, wrong and reasons; max |Δτ| 0.0, max |ΔCP| 7.8e-15;
  - the E, R0 and P+ lines are byte-identical to fac12582 (cmp);
  - eligible 122, a unique top, and the same chosen configuration;
  - the frozen model sha was hashed independently.
- The X1 scoring recount (seeds 1–3, re-scored on a sample with the coordinator's own model code, max |diff| ≤ 1.8e-6) is recorded in
  the partial run's notes and passed.

## Observations (facts about this run, deciding nothing)

1. **The dev numbers of the choice are optimistic.**
   - The chosen configuration is the best of 361. It is also the best seed of three: the same recipe gives 40, 5 and 0 eligible
     configurations for X2 seeds 1, 2 and 3.
   - Only the §7 fresh set measures the frozen configuration without this selection.
2. **The choice sits at the edge of the grid.**
   - τ 0.999483 is the lowest of X2 seed 1's nine τ values, the 0.1 decile of its s1 scores. All nine lie in 0.999483–0.999804,
     because the fine-tuned scores crowd near 1.
   - A more permissive τ is not in the frozen grid, and none was added.
3. **The CPU part of the gate is at risk.**
   - Scoring X2 on the workstation took about 980 s for 1,739 questions, a mean of about 0.56 s per question. That figure includes
     model load, the length checks and 4 threads.
   - §7.3 asks for a p95 of at most 300 ms per question on the production host's CPU.
   - These are not the same measurement: the host, the statistic and the timing all differ. Whether X2 meets §7.3 is open until that
     measurement is run. The user gave the §9 yes for it: the coordinator asked on 2026-12-23 at about 20:05Z, and the answer
     "Ja, messen" was in by 2026-12-24 09:31Z (the exact minute was not recorded).
   - The size part holds: 1,115,265,124 B is below 1.2 GB.
4. **X1 and X2 differ in more than the model:** X2 trained with gradient checkpointing (D7) and X1 without, and X1 has two more
   too_long questions.
5. **Eligibility near the 1 % bound is fragile.**
   - 22 configurations have a CP bound between 0.95 % and 1.05 % (0.00957–0.0105): 16 eligible and 6 not.
   - The highest eligible bound is 0.00988 and the lowest ineligible one 0.01001. One wrong answer more or less moves such a
     configuration across the line.
   - The chosen configuration's 0.00847 is not at that edge.
6. **What the §7 use test will face.** P+ answered 174 of 1,739 dev questions with 0 wrong, a coverage of 174/1,311 = 0.1327. Its
   coverage on the same fresh questions is what the exact McNemar test of §7.2 compares against.

## Disclosures

- **A late report.** The X2 seed 1 end report reached the coordinator 11 minutes after the run ended (18:29:26Z; reported at about
  18:41Z).
  - The watcher polled the GPU host with one remote command that ended in a `grep -l` over failure patterns. With no match, grep
    exits 1, and the watcher discarded every poll as a transport failure.
  - The runner's own stop rules ran on the host the whole time, and the run was not affected.
  - The fixed watcher ignores grep's exit status, detects an ssh failure by a sentinel line and sends a heartbeat every 5 minutes.
- **A move of evidence files.** The OOM run's three logs were moved next to its run directory (18:10:05Z), with their sha256
  unchanged and a note written. The runner refuses an existing log name, so without the move it would have refused X2 seed 1. The
  coordinator accepted the move.
- **Smoke runs.** The 1-step smoke runs of X1 and X2 and the 20-step smoke run of X2 with checkpointing are kept as evidence. Smoke
  runs save no model.

## Named limits

- All limits of [the partial result](RESULT_Z13_SMALL_DEV_PARTIAL.md) hold:
  - teacher gold in short-name form (D6 H3b);
  - the P+ synonym list seen by two readers (D6 H9);
  - the τ grid limited to the deciles.
- The dev set is the teacher's dev split of clean_v8 plus 193 Z13-2 dev items: 1,546 of the 1,739 dev questions come from the same
  teacher as the training pairs. The §6 fresh set has other writers (W1–W3), so dev and the fresh set can differ in phrasing.

## Next (not started)

1. **§6, the fresh set.** It was written by W1–W3 and sealed by the holder, the coordinator, on 2026-12-10: 1,186 of 1,200 items kept,
   sha256 d2050584…. Nobody has opened it. The holder opens it after checking this result. §9 needs no further yes for that.
2. **§7, the gate,** for the frozen configuration only:
   - safety: the CP bound at most 1 % on the fresh answered questions;
   - use: coverage above P+'s, by an exact McNemar test;
   - the guards: Z13-6, the canary, the per-type and per-language bounds.

   These run after the holder opens the set and the scoring run is agreed. For the third part, CPU (a p95 of at most 300 ms on
   the production host), the user gave the §9 yes ("Ja, messen", asked 2026-12-23 at about 20:05Z, in by 2026-12-24 09:31Z); the
   procedure is agreed with the coordinator before it runs.
