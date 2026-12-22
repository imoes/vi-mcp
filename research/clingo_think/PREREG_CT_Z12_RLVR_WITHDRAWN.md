# PREREG_CT_Z12_RLVR withdrawn before freeze

**Written:** 2026-12-07 13:33:53 UTC (date -u). **Withdraws:** PREREG_CT_Z12_RLVR.md (last draft sha
cc1532da3f71b4ebac71e280251cf1ecc120b48f1cd33e0ba42194ae6593963f, commit a27d55c2). It was never frozen.

- **Decision:** the user dropped the pilot on 07.12.2026, in the coordinator's window; relayed verbatim: "ja, streichen".
- **State at withdrawal:** no RL run of the pilot was made and no test item was scored. Only unscored 20-step checks ran (06. and
  07.12.2026), on training prompts. No hypothesis (RL-H1a, RL-H1b) was tested, so this says nothing about whether they are true.

## Why

1. **Its question is answered more cheaply.** The pilot asked whether a clingo reward teaches an unseen wording. Lever 1 (supervised
   training on many solver-checked wordings) reaches C1 0.943 / 0.939 / 0.946 on unseen wordings (RESULT_Z12_L1.md), with about 1.4 h of
   training per seed.
2. **No prompt pool passes the draft's own signal check** (§3: at least 30 % of the groups mixed). Arm V with the semantic reward, seed
   90, start adapter CT-S2 GR s0, 20 groups of 8 samples per pool, 07.12.2026 12:55–13:06Z. The coordinator recounted the mixed groups.

   | pool | mixed groups | Wilson 95 % | all 8 right | all 8 wrong | mean semantic reward | log.jsonl sha256 |
   |---|---|---|---|---|---|---|
   | P0: depths 1–3 | 3/20 = 0.15 | 0.05–0.36 | 13 | 4 | 0.725 | ae75bf35… |
   | P1: depth 3 | 2/20 = 0.10 | 0.03–0.30 | 16 | 2 | 0.869 | 2d4696ab… |
   | P2: fresh, depths 4–5 | 5/20 = 0.25 | 0.11–0.47 | 9 | 6 | 0.631 | a4ea9951… |

   Sampling at T = 1 is nearly deterministic (mean token entropy 0.004–0.007): where the model is wrong, all 8 samples usually are.
   Limit: 20 groups are few, and the intervals reach 0.30. The check alone would not have refuted a signal.
3. **Cost (Schätzung):** about 12 h of training plus 38 h (n = 64) to 77 h (n = 128) of pass@k evaluation, from the measured 1.94 samples/s
   at batch 24 on the 8 GB GPU (batch 32 runs out of memory).

## What falls away and what stays

- Fall away: the pool choice, n, and the meaning of "fits" in §8. No new run.
- Kept: the draft, the code and tests (ct_rlvr.py, ct_rlvr_train.py, ct_rlvr_genbench.py, z12_rlvr_fresh.py, rlvr_*.py,
  test_ct_rlvr.py, the runners), the fresh depth-4/5 items and every measured output.
- Corrections to the draft, which was not edited beyond its status line:
  - The check |corr(R, V)| < 0.05 (§8) gave -0.030 over 160 samples, but an independent fair coin passes it only 46.6 % of the time. R's
    independence follows from the code instead: reward_r never sees the completion.
  - The V and R arms of the 06.12 smoke test are one measurement only through generation 4. That they have equal hack rates later
    is unexplained (Hypothese).
