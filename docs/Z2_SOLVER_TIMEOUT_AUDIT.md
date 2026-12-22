# Exposure audit: false solver timeouts in earlier runs (read-only, 2026-12-12)

Written for the coordinating session and the user. This is item 2c of the user's decision, 12.12., between 08:27Z and 11:58Z (not
measured): a read-only exposure audit, with no reruns. Author: strand 72. Scan run at 2026-12-12T12:11:11Z (date -u, written.txt in the output directory).

**Question:** which stored runs went through `clingo_object/notation._solve` with a timeout, and how many solver calls in them returned
"timeout" far below the limit? The defect is described in docs/Z2_W2N_WINDOW_M1_DIAGNOSTIC.md.

## Method

- **Code:** `research/symbolic_regression/binder_g/posthoc/timeout_audit_scan.py`, which only reads files. Its output is in the data
  directory `timeout_audit/`, outside the repository: `evaluator.jsonl` (sha256 b6502d9a…) and `g8b.jsonl` (bbea4c14…).
- **No run file stores the elapsed time of each solver call.** "Far below the limit" therefore cannot be read directly. Two recorders
  exist:
  - **symlib/eval_guard.py** writes "evaluator" into a run file. It counts every None of `g8_eval.answers` by cause.
    - Its "timeout" counts every timeout flag, real or false. It sees every caller: fitness, `_verify`, and the gold of a world.
    - A real timeout costs at least 10 s of the run's wall time (gp2's `E.TIMEOUT` = 10.0). So **at least
      `timeouts − floor(seconds / 10)` of a run's flags are provably false.**
    - The L-DEV and W runners rerun a flagged run once and keep the first file as `*.evaltimeout-try1`.
  - **g8b/arms2.py** (G8b1) writes `none_evals` and `timeouts`.
    - `timeouts` counts only Nones in `Search.cases` that took ≥ 9 s, i.e. real timeouts.
    - A false timeout lands in `none_evals` together with invalid programs, so the two cannot be separated.
    - `_verify` and the gold of a world are not counted.
- **Everything else records nothing.** Those rows read "not measurable from logs".

## Table

The counts come from the scan output. "Final" means the files the scoring used; "try1" means the kept first attempts of rerun runs.

| Run (strand) | Files | Runs read | Timeout flags | Of these provably false | Method |
|---|---|---|---|---|---|
| L-DEV, arm B | `ldev_runs/B` | 399 final + 1 try1 | final 0; try1 1 (smart_home_inverters s2) | 1 (run took 3.5 s) | eval_guard |
| L-DEV, arm BL | `ldev_runs/BL` | 362 | 0 | – | eval_guard |
| L-DEV, arm BL1 | `ldev_runs/BL1` | 368 + 1 try1 | final 0; try1 1 (census_followups s9, 179 s) | 0 provable | eval_guard |
| L-DEV, arm BLm | `ldev_runs/BLm` | 363 + 1 try1 | **final 1** (circus_load_paths s3, 191 s, labelled evaltimeout-final); try1 1 (same task and seed, 92 s) | 0 provable | eval_guard |
| L-DEV, arm BR | `ldev_runs/BR` | 362 | 0 | – | eval_guard |
| W, arm B | `w_runs/B` | 399 + 2 try1 | final 0; try1 2 (cheesecave_flagged s7, 121 s; interloan_selected s3, 91 s) | 0 provable | eval_guard |
| W, arm BL | `w_runs/BL` | 366 | 0 | – | eval_guard |
| W, arm BLn | `w_runs/BLn` | 398 + 1 try1 | final 0; try1 1 (cheesecave_flagged s1, 41.5 s) | 0 provable | eval_guard |
| W, arm BLw | `w_runs/BLw` | 292 | 0 | – | eval_guard |
| core3, g8h | `core3/runs/g8h` | 399 + 1 try1 | final 0; try1 1 (dye_workshop_orders s6, 24 s) | 0 provable | eval_guard |
| core3, z2 | `core3/runs/z2` | 399 + 2 try1 | final 0; try1 2 (canallocks_held s9, 3.6 s; bonsai_queued s2, 161 s) | 1 (run took 3.6 s) | eval_guard |
| symlib calibration | `symlib_calib` | 45 | 0 | – | eval_guard |
| symlib W | `symlib_w` | 421 (20 with recorder) | 0 in 20 | – | eval_guard on 20; 401 not measurable |
| symlib smoke | `symlib_smoke` | 14 (4 with recorder) | 0 in 4 | – | eval_guard on 4; 10 not measurable |
| G8b1 | `g8b/runs1.tar.gz` (in the repository) | 1,320 | real timeouts (≥ 9 s): **0**; 35,318 Nones in 525 runs, not separable | not measurable | arms2 counters |
| W2N stage 0 | `w2n_stage0` | 158 | – | not measurable from logs | no recorder |
| W2N stage 1, arm P | `w2n_stage1` | 1,175 | – | not measurable from logs | no recorder |
| W2N stage 1, stored B of g8e | `binder_g/g8e_runs` (in the repository) | 380 | – | not measurable from logs | no recorder |
| W2N window, pre-freeze check | `w2n_window_check` | 156 | – | not measurable from logs | no recorder |
| W2N window, main run | `w2n_window_main` | 1,762 | – | not measurable from logs. Post hoc: 3 M1 exceptions traced to false timeouts in reruns under trace (m1diag4: 3 of 180 runs, elapsed about 1 ms). | no recorder; diagnostic traces |
| LFF exploration g8e | `explore_lff_g8e` | 381 | – | not measurable from logs | no recorder |
| Z2 CPU arms TB, TF, TH, TR, gp2U | `z2cpu/*` | 1,383 | – | not measurable from logs | no recorder |
| Z2 dev | `z2dev` | 181 | – | not measurable from logs | no recorder |
| L1, binder and gp2 on g8g | `sr-l1/g8g_binder`, `sr-l1/g8g_gp2` | 796 | – | not measurable from logs | no recorder |
| Older strands: G8, G8c, G8d, G9, hp, L1/L1S2 row generation, step3, t1, the Z2 teacher | various | not opened | – | not measurable from logs | code grep: none of these writes a recorder (only `eval_guard.py` and `arms2.py` do) |
| Task generation and checks: `blind_*/check.py`, `blind_z2/gen_tasks.py` | – | – | – | not measurable from logs | they solve through notation when a set is built. blind_z2b was not looked at (sealed). |

## What the table shows

- **Where a recorder exists, the effect is rare but real:**
  - 10 timeout flags in 4,185 runs (L-DEV, W, core3, symlib);
  - 9 of them were in first attempts that were rerun;
  - **1 is in a final file:** L-DEV BLm circus_load_paths s3, named evaltimeout-final at the time.
  - **2 are provably false:** a 3.5 s run and a 3.6 s run cannot contain a 10 s timeout.
  - The other 8 are not decidable from the files. Hypothese: they are false too, because G8b1 has 0 real timeouts (≥ 9 s) in 1,320
    runs.
- **The stored B arms used by W2N:**
  - On g8h (`ldev_runs/B`) and on z2 (`w_runs/B`), the final files have **0 timeout flags**, measured over 399 + 399 runs. The flagged
    first attempts were replaced by clean reruns under the L-DEV/W rule.
  - On g8e (`binder_g/g8e_runs`), and for all of stage 1's P files, it is **not measurable**.
  - For the caveat in §5 of the fix amendment: the unfixed stored B arm is measured clean on two of the three sets.
- **The tasks recur.** cheesecave_flagged and interloan_selected appear here (W: B s7, B s3, BLn s1) and in the window test's M1
  exceptions (s1, s2). circus_load_paths appears here (BLm s3, both attempts) and in the window main run's catastrophic row (bwide s4).
  Hypothese: certain worlds make the early return more likely. This is not tested, and the recurrence alone does not show it.
- **Not measurable** applies to every binder run without eval_guard: W2N stage 0/1 and the window test, the Z2 CPU arms, LFF and L1. It
  also applies to the training-data generation of L1/L1S2/step3 and the Z2 teacher, where a false timeout in a gold would have produced a
  wrong or missing row. That reach is named, not counted.
- **The vi-mcp server's logic engine** is outside this audit (it is the product, not a stored run).

## Not done

- No rerun or replay. Replaying a stored run with the fix would measure exposure directly, but it is not part of 2c.
- Per-call elapsed times do not exist in stored files, so "far below the limit" is proven only through the run-time bound above.
