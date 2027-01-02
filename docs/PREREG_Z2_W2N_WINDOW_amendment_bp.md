# Amendment 2 to PREREG_Z2_W2N_WINDOW: rerun the stored arms B and P under the solver fix

**Status: DRAFT 2026-12-13 (date -u), not frozen.** Author: strand 72. Written for the coordinating session, which checks it before the
freeze, and for the user. Base documents:
- the preregistration docs/PREREG_Z2_W2N_WINDOW.md (freeze 87d58527);
- amendment 1 docs/PREREG_Z2_W2N_WINDOW_amendment_fix.md (freeze e20fed81, sha256 935da321…);
- the result docs/RESULT_Z2_W2N_WINDOW.md (21f1053e).

Changes after the freeze are new commits with a visible note.

## 1. Decision and why

- **The user's decision:** "4ja", item 4 of the decision sheet. The coordinating session relayed it; it was received just before
  2026-12-13T09:19:44Z (date -u, coordinating session).
- **The decision is to rerun the stored arms B and P under the solver fix.**
- **Why:**
  - In the valid window run, only C1 (B-seen → P-seen) ran entirely under the fix.
  - C2 (B → B-wide), C4 (B → B-seen) and C5 (B-wide → P) compared a fixed arm with a stored arm that ran without the fix. C3 (B → P)
    compared two unfixed stored arms.
  - For the stored g8e B runs and all stored P runs, the exposure audit (docs/Z2_SOLVER_TIMEOUT_AUDIT.md) could not measure from logs
    whether a false timeout hit them.
- **What this rerun gives:**
  - C2–C5 under the fix;
  - a direct measurement of that exposure: does a fixed rerun reproduce each stored run?
  - a pre-stated test of hypothesis H from the result (§5).

## 2. What runs

- **Arms.** Two arms reproduce the stored ones through the frozen binder copy. They are the modes of the pre-freeze check, now as main
  arms.

  | Arm | Reproduces | Binder options |
  |---|---|---|
  | **repro_b** | stored B | `--prune none --window evals --look 100` |
  | **repro_p** | stored P | `--prune p1,p2,p3 --window evals --look 100` |

  - Both modes already reproduced the stored runs field by field: 39 of 39 rows each, in the pre-freeze check (unfixed) and again in
    T3 through the fix launcher (amendment 1, §3a).
  - Compared fields: evals, program, solved, accepted, candidates, cex, restarts, value.
- **Code, pinned by sha256:**

  | File | sha256 | Role |
  |---|---|---|
  | `binder_g/w2n_fix_bp.py` | 3718cb7b… | new; reuses the fix runner unchanged, sets only its arm list to (repro_b, repro_p); adds `prepare` and `htest` |
  | `binder_g/w2n_window_fix.py` | 3ac1bb2f… | the fix runner of amendment 1 |
  | `binder_g/w2n_fix_launch.py` | 0c07cfd5… | installs the fix, then runs the frozen binder |
  | `binder_g/notation_fixsolve.py` | **cbfa5582…** | the fixed solver wrapper |
  | `binder_g/binder_g2_w2n_window.py` | **b58b09c6…** | the frozen binder copy |
  | `binder_g/w2n_window.py` | 47ccc9c8… | the frozen read-out (`checkreport`, `report`) |
  | `binder_g/w2n_score.py` | bf306a38… | the frozen scorer |
  | `binder_g/score_portfolio.py` | 4966039d… | the frozen scorer's CENSOR and gp2 values |

  Each of these files is unchanged after the freeze.
- **Runs:**
  - Sets g8e, g8h and blind_z2, 40 tasks each, seeds 0–4, both arms: **1,200 runs**.
  - The job order is seed first, then set, then task, then arm (repro_b, repro_p). Every seed block of both arms is therefore complete
    before the next one starts.
  - The 10 g8e jobs per arm on plumbing_dry_taps and translation_pivot are kept in the job list as in the window run. In both window
    runs they ended by signal 15, and the stored arms have no files for them either. They count as CENSOR, as before.
- **Seeds 5–9 are not rerun.** The stage 1 gate as counted on seeds 0–9 stands as it is (§6).
- **Per-run limits, unchanged:**
  - own systemd user scope, MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1;
  - 3,600 s wall per run;
  - a gate before every start: MemAvailable ≥ 16 GB and load < 28;
  - wall hits and memory kills are censored, with no retry.
- **Host limits** (framework release, coordinating session's message of 13.12.):
  - at most 8 heavy processes, each MemoryMax ≤ 8G, OMP ≤ 4;
  - **this run uses 6 workers**, as the window run did, so wall times stay comparable and 2 slots stay free.
- **Commands:**
  1. `w2n_fix_bp.py jobs OUT`
  2. the host snapshot (load, MemAvailable, the heavy processes), as before
  3. `w2n_fix_bp.py run OUT PY 6 11` (PY is the same ct312 interpreter as before; 11 is the 11 h deadline)
  - OUT is a new, empty data directory `w2n_bp_fix_main/`, outside the repository.
  - Every per-run log (`.log`, `.time`, `.solve.json`) and `driver.out` stay in OUT. Nothing there is deleted.
- **Estimate (Schätzung).** The window run did 1,800 runs in 10.07 h with 6 workers, so 1,200 runs should take about 6.7 h. The
  deadline is 11 h.

## 3. Read-out procedure (fixed now)

1. **Counting order, unchanged:**
   - `SHA256SUMS` of OUT, `exits.txt` and `driver_stamps.txt` go to the coordinating session.
   - It counts first. I read only after its GO.
2. **Seed prefix.** `w2n_fix_bp.py prepare OUT FIX_MAIN CHECK_DIR REPORT_DIR`, where FIX_MAIN is the valid window run
   `w2n_window_fix_main/`.
   - k is the last seed for which every repro_b and repro_p job has an exit line. If k < 2, there is no reading.
   - `prepare` builds two directories of symlinks, so that the frozen read-out writes neither into OUT nor into FIX_MAIN:
     - CHECK_DIR holds the new arms and B-seen/P-seen;
     - REPORT_DIR holds B-seen, P-seen and B-wide, plus FIX_MAIN's `exits.txt` restricted to seeds 0..k.
3. **Validity, any failure means no reading:**
   - (a) Every ok run of OUT has a `solve.json` naming notation_fixsolve cbfa5582… and binder b58b09c6…. Otherwise the runs are listed.
   - (b) `w2n_window.py checkreport CHECK_DIR P_ROOT` with the stored B roots in W2N_B_*. Its M1 over B-seen/P-seen on these rows must
     have 0 exceptions.
   - (c) The report's M1 (step 4) must have 0 exceptions, as in amendment 1, §4.
   - Both M1 checks read the same B-seen/P-seen files as the valid run, which had 518 of 518.
4. **Report, the same frozen invocation with the stored arms replaced:**
   ```
   W2N_B_G8E=OUT/repro_b/g8e W2N_B_G8H=OUT/repro_b/g8h W2N_B_Z2=OUT/repro_b/z2 \
   /usr/bin/python3 -I w2n_window.py report REPORT_DIR OUT/repro_p G8E_G G8H_G Z2_G
   ```
   The gp2 roots G8E_G, G8H_G and Z2_G are the same as in the first report.
5. `w2n_fix_bp.py htest REPORT_DIR` (§5).

## 4. Readings (fixed now)

- **C1 cannot change.** It reads only the B-seen and P-seen files of the valid run, so its gate and numbers stay as in 21f1053e.
- **If k < 4** (coordinating session's clarification before the freeze), the new report computes C1, and htest's window-context check, on seeds 0..k only; those numbers may differ from 21f1053e, and that is not evidence: the C1 of record stays 21f1053e (seeds 0–4).
- **C2–C5 under the fix.**
  - The new `window.json` gives C2–C5 with every arm fixed, and its case (A–D) by the frozen table.
  - That case becomes the window test's reading of record.
  - If it differs from A:
    - both are reported, and the case of 21f1053e stays as recorded, with the note "stored arms unfixed";
    - the frozen consequence for stage 2 follows the new case, and the user decides any change.
- **The stage 1 gate on seeds 0–k with fixed arms** is C3 of the new report. It is reported beside the stored C3.
- **Exposure, descriptive:**
  - `checkreport` gives repro_b_equal and repro_p_equal over all rows of the seed prefix.
  - Each differing row is listed with its differing fields and with early_false of the fixed run. Rows with a missing stored or new
    file are listed separately.
  - A difference shows that the stored run is not reproduced by a fixed rerun. Its cause stays a Hypothese: the defect, or another
    source of nondeterminism. A difference is not counted as a defect hit without further evidence. The reference point is T3: 39 of 39
    reproduced.
- **Descriptive items, as in amendment 1, §4:**
  - per arm and set, the runs with early_false > 0, the sum of early_false, and the runs with real timeouts;
  - the exit labels per arm.

## 5. The test of hypothesis H (fixed now)

**H** (docs/RESULT_Z2_W2N_WINDOW.md, labelled H there): stage 1's gain on blind_z2 bonsai_queued is a window effect. P covers the task
because its evaluation-counted window reaches further down the ranking, not because the prunes free budget.

**What is already seen, and is not part of the test.** Task values on bonsai_queued, the median over seeds 0–4 (CENSOR = 15,100):

| Arm | Value | Under the fix? |
|---|---|---|
| B-seen | 15,100 (not covered) | yes |
| P-seen | 15,100 (not covered) | yes |
| B-wide | 1,291 (covered) | yes |
| stored B | 15,100 (not covered) | no |
| stored P | 938 (covered) | no |

(read from the valid run's `window.json`, 9feea921…, after the coordinating session's GO of 12.12.)

- **Disclosure.** The function test of `htest` today ran the frozen report on a scratch directory with the stored
  arms, restricted to seeds 0–3. Its scratch files are stamped 2026-12-13 09:22:38Z–09:22:45Z (UTC file times).
  - It printed B 15,100, P 933, B-seen 15,100, P-seen 15,100 and B-wide 1,279.5 for bonsai_queued.
  - These are stored or already-read files, so the test showed nothing new. No value of the new arms exists yet.

**The new evidence** is the task value of repro_b (B_fix) and repro_p (P_fix) on bonsai_queued, over seeds 0–k. It is read by
`htest`, where "covered" means a value below CENSOR, as in the scorer.

| Outcome | Reading |
|---|---|
| **F1:** B_fix covers bonsai_queued | **H falsified.** Stored B's miss was an artifact of the defect, not a window matter. Stage 1's gain on this task then has no window explanation to give. |
| **F2:** P_fix does not cover bonsai_queued | **H falsified as stated.** Under the fix, P does not gain the task on these seeds, so there is no gain to explain. |
| neither F1 nor F2 | **H not falsified.** |

- If F1 and F2 both hold, F1 is reported first. The verdict is "falsified" either way.
- **What "not falsified" means.** It means only that H survived a test which could rule out two alternatives: a defect artifact and
  non-reproduction under the fix. It does not confirm the mechanism.
  - The window part of H rests on P-seen and B-wide, which were already seen.
  - A mechanism test would compare paths per run, like diagnostic 3 of stage 1. It is not part of this plan.
- `htest` also checks that the window context (P-seen not covered, B-wide covered) still holds in the new report. It must, because the
  files are the same. If it does not, this is reported as a defect of the procedure, not as evidence.

## 6. What this cannot show

- **Seeds 5–9 stay unfixed.** The stage 1 gate on seeds 0–9 (docs/Z2_W2N_STAGE1_GATE.md) stands as counted. Only its restriction to
  seeds 0–k is rerun under the fix.
- **Stages 0 and 1 also ran other stored files that are not rerun here:** the shadow runs and the diagnostics.
- **The preregistration's own limits stay:** one window dose (200); five seeds; spent sets.
- **It decides nothing about blind_z2b,** which stays sealed.

## 7. Order

1. The coordinating session checks this draft and `w2n_fix_bp.py`.
2. Freeze: a sha256 file with this amendment and the pinned files of §2, then the coordinating session's "verified".
3. The run (§2), then `SHA256SUMS` to the coordinating session, which counts first.
4. After its GO: the read-out of §3, then the readings of §4 and §5.
5. The result goes to the user through the coordinating session. The paper text follows the same way as for 21f1053e: a byte-exact
   merge by the paper's owner. Nothing is pushed.
