# RESULT Z2 W2N amendment 2: stored B and P rerun under the solve fix: case A again, H not falsified

**Status: result, 2026-12-13 (date -u).** Author: strand 72. Written for the coordinating session, the user and the paper
(DIVISION_OF_LABOUR_PAPER, §2.16).
- Preregistration: docs/PREREG_Z2_W2N_WINDOW.md (freeze 87d58527).
- Amendment 1, the solve fix: freeze e20fed81.
- Amendment 2: docs/PREREG_Z2_W2N_WINDOW_amendment_bp.md (freeze 9eb9c39f, sha256 928fcc83…, pin file 73eb7888…).
- The window result it extends: docs/RESULT_Z2_W2N_WINDOW.md (21f1053e).

**Verdict: valid, case A; H not falsified.**
- **Validity holds on every check:**
  - all 1,175 ok runs went through the pinned fix;
  - M1 holds on 518 of 518 rows, with 0 exceptions, in both the check and the report.
- **C2–C5 with every arm fixed give case A (prune)**, as in 21f1053e.
  - This case is now the window test's reading of record.
  - It does not differ from 21f1053e, so the note "stored arms unfixed" is not needed.
  - Every gate, coverage, gained task, harm count, faster:slower count and median ratio equals 21f1053e. Only side measures moved
    (see "What changed").
- **The stage 1 gate on seeds 0–4 with fixed arms (C3) passes, as stored:** gains on all three sets, and harm 1 / 0 / 1.
- **H**, that stage 1's gain on blind_z2 bonsai_queued is a window effect, is **not falsified**:
  - B_fix does not cover bonsai_queued (median 15,100);
  - P_fix covers it (median 938).
  - "Not falsified" is not "confirmed" (amendment 2, §5).

## How the run went, and who counted first

- **The run.** `w2n_fix_bp.py run OUT PY 6 11`, 1,200 jobs (repro_b and repro_p, 3 sets × 40 tasks × seeds 0–4).
  - Driver stamps: start 2026-12-13T09:26:13Z, end 2026-12-13T16:49:45Z, left_in_queue=0. The 11 h deadline did not bite.
  - Snapshot at the start: load 0.82, MemAvailable 53 GB.
- **Exits:**
  - repro_b: ok 587, sig15 10, wall 3.
  - repro_p: ok 588, sig15 10, wall 2.
  - Total: 1,175 ok, 20 sig15, 5 wall.
- **Exit labels from the journal** (`w2n_exit_labels.py OUT "2026-12-13 10:26"`, host local time):
  - **memory 20:** every scope failed with result `oom-kill`. These are g8e translation_pivot and g8e plumbing_dry_taps, both arms, every
    seed 0–4. They are the gate's two excluded g8e tasks, which also failed in the window run.
  - **wall 5:**
    - g8e newsroom_publishable s1 (both arms);
    - g8h standards_citations s2 (both arms);
    - blind_z2 scriptorium_chosen s2 (**repro_b only**).
  - `exits_labels.txt` (6ed1468e…) was written into OUT **after** `SHA256SUMS`, so `SHA256SUMS` does not list it.
- **Counting order.**
  - `SHA256SUMS` of OUT has 4,754 entries; its own sha256 is 1975f0a9…. It went to the coordinating session unread, together with
    `exits.txt` (46270ab3…) and `driver_stamps.txt` (09eb08a7…).
  - The coordinating session counted first. `sha256sum -c` gave rc 0. It gave the GO at 16:51:28Z, before strand 72 read any result.
  - Strand 72 ran the frozen read-out and sent the shas of every output before writing any reading.
  - The coordinating session then reran the frozen chain on its own copy, at 16:53:48–16:53:49Z:
    - `report/exits.txt`, `report.stdout`, `report.stderr` (empty) and `htest.stdout` are byte-identical;
    - `check.json`, `window.json` and `htest.json` differ only in the `written` stamp (key-sorted JSON diff: one line per file).
  - It recounted H from the raw run files with score_portfolio's rule and got the same values.

**Operational note, the driver interpreter.**
- The driver `w2n_fix_bp.py` ran under `/usr/bin/python3 -I`, not under the research venv.
- The cause: the research venv lacks scipy. The first start failed at the wrapper's `from score_portfolio import CENSOR` with
  `ModuleNotFoundError`, before any job or file was written.
- The workers, the runs themselves, still ran under the pinned venv interpreter, through `w2n_fix_launch.py`.
- The driver only schedules the jobs and writes the exit lines and stamps.
- The coordinating session ruled this not a deviation. It is recorded here with its cause.

## Validity (amendment 2, §3)

- **Seed prefix:** `prepare` gave `bp_seeds_complete` [0, 1, 2, 3, 4], so k = 4.
  - k = 4, so the k < 4 clause of §4 does not apply.
  - C1 and htest's window context use the same seeds as 21f1053e.
- **(a) The pinned fix.** 1,175 `solve.json` files exist for 1,175 ok runs. Each names `notation_fixsolve_sha256` cbfa5582… and
  `binder_sha256` b58b09c6…; 0 deviate.
- **(b) checkreport** (frozen `w2n_window.py`, 47ccc9c8…, with the stored B roots in W2N_B_*):
  - n_rows 600;
  - **M1 applies on 518 rows and holds on 518, 0 exceptions.**
- **(c) The report's M1:** applies 518, holds 518, exceptions [].
- Both M1 checks read the same B-seen and P-seen files as 21f1053e, which also had 518 of 518.

## Contrasts with every arm fixed (seeds 0–4; frozen `w2n_score.score_set`)

C1 reads only B-seen and P-seen, so it cannot change. It is shown for completeness. "B" now means repro_b and "P" means repro_p.

| Contrast | Set | Coverage base → compared | Gained | Harm | Faster : slower | Median ratio | Gate |
|---|---|---|---|---|---|---|---|
| **C1** B-seen → P-seen | g8e | 30 → 31 | webshop_coupon_scope | 0 | 17 : 0 | 0.970 | **passes** |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 27 : 0 | 0.871 | |
| | blind_z2 | 34 → 34 | – | 0 | 29 : 0 | 0.852 | |
| C2 B_fix → B-wide | g8e | 30 → 30 | – | 6 | 0 : 6 | 1.000 | fails |
| | g8h | 33 → 33 | – | 10 | 0 : 10 | 1.000 | |
| | blind_z2 | 34 → 35 | bonsai_queued | 10 | 2 : 10 | 1.000 | |
| C3 B_fix → P_fix | g8e | 30 → 31 | webshop_coupon_scope | 1 | 14 : 1 | 1.000 | passes |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 26 : 0 | 0.923 | |
| | blind_z2 | 34 → 35 | bonsai_queued | 1 | 25 : 1 | 0.900 | |
| C4 B_fix → B-seen | all three | equal | – | 0 | 0 : 0 | 1.000 | fails (no difference) |
| C5 B-wide → P_fix | g8e | 30 → 31 | webshop_coupon_scope | 0 | 17 : 0 | 0.970 | passes |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 27 : 0 | 0.672 | |
| | blind_z2 | 35 → 35 | – | 1 | 30 : 1 | 0.752 | |

- **The harmed tasks** are the same as in 21f1053e:
  - C3: g8e locksmith_master_keys and blind_z2 brewery_tagged;
  - C5: blind_z2 puppets_marked.
- **Readings** (`window.json`): valid true, C3_reproduces_stage1_gate true, prune_effect_under_neutral_window true,
  window_effect_alone false, **case "A prune"**.
- **The stage 1 gate on seeds 0–4, fixed beside stored** (§4): C3 under the fix equals the stored C3 of 21f1053e in every gate number.

**What changed against 21f1053e.** A field-by-field diff of the two `window.json` files gives these differences, and no others:
- **`written`**, the time the report ran.
- **Median wall time per run** moved by 0.05–0.2 s in some cells, for example C3 blind_z2 B 2.2 → 2.0 s.
- **`missing_files`:** B (C2–C4, g8e) gains newsroom_publishable s1, a wall in repro_b. Stored B had this file, but unsolved: 12,695
  evaluations, value 15,100. So its value is 15,100 either way.
- **C3 and C5, P side:**
  - pairs solved g8h 168 → 169 and blind_z2 173 → 174;
  - skipped shares on g8h (p1 0.783 → 0.770) and blind_z2 (p1 0.213 → 0.217);
  - g8h p_unsolved_stop_evals_median 3,857 → 3,686.5.
  - These come from the two P rows in "Exposure" below.

No task median, coverage count, harm list, faster:slower count or median ratio changed.

## The test of H (amendment 2, §5)

Values on bonsai_queued (blind_z2): evals if solved, else CENSOR 15,100. "Covered" means a median below CENSOR.

| Arm | s0 | s1 | s2 | s3 | s4 | Median | Covered |
|---|---|---|---|---|---|---|---|
| B_fix (repro_b) | 10,209 | 15,100 | 15,100 | 15,100 | 4,461 | 15,100 | no |
| P_fix (repro_p) | 921 | 928 | 938 | 9,845 | 2,731 | 938 | yes |
| stored B | 10,209 | 15,100 | 15,100 | 15,100 | 4,461 | 15,100 | no |
| stored P | 921 | 928 | 938 | 9,845 | 2,731 | 938 | yes |

- **F1** (B_fix covers): false. **F2** (P_fix does not cover): false. Window context (P-seen not covered, B-wide covered): holds.
- **`htest.json`:** B_fix 15,100, P_fix 938, B-seen 15,100, P-seen 15,100, B-wide 1,291, **verdict "not falsified"**.
- **The coordinating session's recount** from the raw run files gave the same values per seed and the same medians.
- **What "not falsified" means.**
  - H survived a test that could have ruled out two alternatives: a defect artifact (F1) and non-reproduction under the fix (F2).
  - It does not confirm the mechanism. The window part of H rests on P-seen and B-wide, which were already seen before this test.
  - A mechanism test would compare paths per run. It is not part of this plan.
- **B_fix is not a near miss by its median, but it is close by seeds.** It solves bonsai_queued in 2 of 5 seeds (s0 and s4), below the
  three needed for a median below CENSOR. One more solved seed would have made F1 true. The test has five seeds, and this margin is part
  of its result.
- The fixed reruns reproduce stored B and P on this task exactly, seed by seed.

## Exposure (amendment 2, §4, descriptive)

`checkreport` compares each new run with the stored run of the same arm, task and seed, over all 600 rows of seeds 0–4.

| Arm | Rows | Equal to stored | Differing | No new file |
|---|---|---|---|---|
| repro_b | 600 | **587** | 0 | 13 (10 memory, 3 wall) |
| repro_p | 600 | **586** | 2 | 12 (10 memory, 2 wall) |

**The two differing repro_p rows:**

| Row | Stored P | Fixed rerun (repro_p) | early_false in the fixed run | Differing fields |
|---|---|---|---|---|
| g8h matchmaking_pairs s0 | unsolved, evals 15,000, cex 11, 11 restarts every 1,284 evals | solved at 1,284 evals, cex 0, no restart | 0 | evals, program, solved, cex, restarts, value |
| blind_z2 sheepfarm_listed s4 | unsolved, evals 15,000, cex 82, 82 restarts | solved at 187 evals, cex 0, no restart | 0 | evals, program, solved, accepted, cex, restarts, value |

- **In both rows, the stored run had already accepted the same first clause** as the fixed run.
- **Neither row moves a task median:** P's median on matchmaking_pairs is 1,284 and on sheepfarm_listed 152, as stored.
- **These are the only two stored runs, of 1,175 rows with both files present, that a fixed rerun does not reproduce.** The reference point is
  the fix test's T3: 39 of 39 reproduced.
- ***Hypothese:* the stored runs were hit by the defect.** An early `False` read as a timeout would make a correct candidate look
  refuted. That would fit the restart pattern, with counterexamples piling up after the right clause.
  - The fixed reruns show early_false 0 in these rows. But an early return depends on timing, so its absence in the rerun says nothing
    about the stored run.
  - The stored P runs recorded no solver counters. The exposure audit (docs/Z2_SOLVER_TIMEOUT_AUDIT.md, cfef0de9) could not measure hits
    for them.
  - Another source of nondeterminism is not ruled out. These are not counted as defect hits.

**Rows without a new file**, listed separately:
- the 20 memory kills (both arms);
- newsroom_publishable s1 and standards_citations s2 in both arms;
- scriptorium_chosen s2 in repro_b only.

The stored arms show the same pattern of missing files:
- stored B lacks standards_citations s2 and scriptorium_chosen s2;
- stored P lacks newsroom_publishable s1 and standards_citations s2, and has scriptorium_chosen s2.

**The asymmetric wall** (blind_z2 scriptorium_chosen s2, in B only) thus repeats the stored asymmetry. It gives B the value 15,100 in
that cell. B's task median there stays 11,125 and P's 3,156, as stored.

## Descriptive items

**Solver counters from the fix** (per arm and set):

| Arm | Set | ok runs | solver calls | runs with early_false > 0 | sum early_false | rewaits | runs with real timeouts |
|---|---|---|---|---|---|---|---|
| repro_b | g8e | 189 | 291,750 | 0 | 0 | 0 | 0 |
| repro_b | g8h | 199 | 340,361 | 1 | 1 | 1 | 0 |
| repro_b | blind_z2 | 199 | 481,939 | 3 | 3 | 3 | 0 |
| repro_p | g8e | 189 | 299,345 | 0 | 0 | 0 | 0 |
| repro_p | g8h | 199 | 346,593 | 1 | 1 | 1 | 0 |
| repro_p | blind_z2 | 200 | 506,210 | 2 | 2 | 2 | 0 |
| **Total** | | **1,175** | **2,266,198** | **7** | **7** | **7** | **0** |

- **The seven early returns** were absorbed by the deadline loop, one wait each. Their rows:
  - repro_b: g8h kite_flying_days s2; blind_z2 skischool_marked s3, sheepfarm_listed s3 and interloan_selected s0.
  - repro_p: g8h space_station_escape s0; blind_z2 glacierlab_chosen s0 and cheesecave_flagged s0.
  - All seven rows reproduce the stored run.
- **The rate** is 7 in 2.27 M calls. The window run had 3 in 3.36 M, and the unfixed arm of the fix test (T2) had 2 in 3 M.
- **No real timeouts** occurred.

**Exit labels per arm:**
- repro_b: memory 10, wall 3.
- repro_p: memory 10, wall 2.

## Limits

- **Seeds 5–9 stay unfixed.** The stage 1 gate on seeds 0–9 (docs/Z2_W2N_STAGE1_GATE.md) stands as counted. Only its restriction to
  seeds 0–4 was rerun under the fix.
- **Other stored files were not rerun:** the stage 0 shadow runs and the stage 1 diagnostics.
- **The 20 memory kills** are g8e translation_pivot and plumbing_dry_taps in both arms and every seed. The gate excludes these tasks.
  A missing result is CENSOR whatever its label.
- **The asymmetric wall** on blind_z2 scriptorium_chosen s2 is in B only; see "Exposure".
- **The preregistration's own limits stay:** one window dose (200), five seeds, and spent sets. Nothing here is about blind_z2b, which
  stays sealed.
- **H is not falsified, not confirmed.** B_fix's margin is one seed.

## Files

- Code (pinned in 73eb7888…):
  - `research/symbolic_regression/binder_g/w2n_fix_bp.py` (3718cb7b…);
  - `w2n_window_fix.py` (3ac1bb2f…), `w2n_fix_launch.py` (0c07cfd5…) and `notation_fixsolve.py` (cbfa5582…);
  - the frozen `w2n_window.py` (47ccc9c8…), binder (b58b09c6…), `w2n_score.py` (bf306a38…) and `score_portfolio.py` (4966039d…).
  - `w2n_exit_labels.py` labels only; it changes no result.
- Data, outside the repository:
  - Output directory `w2n_bp_fix_main/`:
    - `SHA256SUMS` 1975f0a9…, `exits.txt` 46270ab3…, `driver_stamps.txt` 09eb08a7…;
    - `exits_labels.txt` 6ed1468e…, written after `SHA256SUMS`.
  - Check directory `w2n_bp_check/` (symlinks; `check.json` 59c9a1b5…).
  - Report directory `w2n_bp_report/` (symlinks):
    - `exits.txt` bb912568…, `window.json` 40c32646…;
    - `report.stdout` 055f2d28… (byte-identical to 21f1053e's), `report.stderr` empty;
    - `htest.json` 22f30ecc…, `htest.stdout` c779cbd1….
- The coordinating session's copies of `check.json`, `window.json` and `htest.json` differ from these only in `written`.
