# PREREG_Z2_W2N, amendment 3: stage 2 on blind_z2b, with the reported pair and the solver fix in every arm

**Status: FROZEN 2026-12-16 (date -u), before any stage 2 run.** Author: strand 72. Written for the coordinating session, which checks
this freeze before the first run, and for the result record. sha256 of this file and of every pinned file:
docs/PREREG_Z2_W2N_amendment_stage2.sha256.
- It amends docs/PREREG_Z2_W2N.md (frozen 2026-12-10, sha256 81a67ed2…), section "Stage 2: confirmatory, on a new blind set".
- Nothing else in that preregistration changes.

## 0. Decisions

- **The user, 2026-12-16, before 11:40:52Z (date -u):** "Stufe 2 wie eingefroren, mit dem empfohlenen Paar" (in strand 72's session;
  VI insight:b778f328…).
  - This is the user's yes that PREREG_Z2_W2N requires before blind_z2b is opened.
  - It adds the pair B-seen/P-seen, which the window test's case A recommended (docs/PREREG_Z2_W2N_WINDOW.md §5, case A;
    docs/RESULT_Z2_W2N_WINDOW.md 21f1053e; confirmed with every arm fixed in docs/RESULT_Z2_W2N_BP_FIX.md 5a07619e).
- **The coordinating session, 2026-12-16:** the solver fix is acceptable only if it is applied to **all** arms, gp2 U included.
  - The false timeout acts in `Search._verify` of gp2 as well as in the binder (docs/PREREG_Z2_W2N_WINDOW_amendment_fix.md §1).
  - A fix in the binder arms only would leave the defect in G alone, so every comparison with G would compare a fixed arm with an
    unfixed one.
  - Of its two symmetric options, this amendment takes **(i): the fix in every arm.** The coordinating session treats this as a
    technical correction applied equally to all arms, inside the framework release, and names it to the user, who can veto.
- **The user, 2026-12-16, just before 11:50:03Z (date -u), in the coordinating session's window, relayed by it verbatim:** "ja,
  Solver-Korrektur in allen Verfahren". Option (i) is thus the user's decision, not only a technical ruling.
- **Re-freeze note.** The first freeze commit (fd6fae42) was made before this relay arrived. This commit adds only the bullet above and
  the new hashes. Between the two commits there was no run and no check by the coordinating session.

## 1. What stays as frozen

- **The set:** blind_z2b, written by another session and frozen by the coordinating session on 2026-12-11T11:52:36Z
  (docs/Z2B_FREEZE.md). Its `blind_tasks.py` has sha256 1c01a047…; the coordinating session checked the stored file on 2026-12-16.
  - Strand 72 reads neither the class file nor the generation README before the result is counted.
  - The runner reads only the task names, which the job list needs.
- **The arms B, P and G, on 40 tasks × seeds 0–9.**
- **Measures:** coverage and efficiency against B (§1 of the preregistration, revision 2). Reported: Z2 and efficiency against gp2 U.
- **Falsifiers**, unchanged:
  - **F1-Cov:** C(P) ≤ C(B). H-Cov fails.
  - **F1-Eff:** on the tasks both cover, the exact one-sided sign test of "P below B" (ties dropped) gives p > 0.05, or the median ratio
    P/B is above 0.9. H-Eff fails.
  - If F1-Cov and F1-Eff both hold, W2N fails as a whole.
  - **F2:** harm on more than 3 tasks, a lost coverage included. "Cutting is harmless" fails.
  - **F3:** a soundness violation in a shadow sample of 40 runs (seed 0). A bug, and the result is void.
  - **F4 (practical claim only):** the median wall time per run of P is more than 2 × B's. The claim is then limited to "fewer
    evaluations".
- **The scorer:** the frozen `w2n_score.py` (sha256 bf306a38…), unchanged. It computes F1-Cov, F1-Eff, F2 and F4 per set in its field
  `stage2`. Its `stage1_gate` output does not apply to stage 2 and is not read.
- **The rules:**
  - pair value: evaluations if solved, else CENSOR 15,100; a missing run is CENSOR;
  - gp2 U value: `score_portfolio.gval`;
  - task value: the median over seeds 0–9.
- **Limits per binder run, as frozen:** MemoryMax 8G, no swap, nice 19, OMP_NUM_THREADS 1, 3,600 s wall, no retry after a memory kill.
- **gp2 U, as in SYMLIB_W:** the G8d-1 worker rules (4 GB, one retry at 4 GB, one run at 8 GB after two memory kills, then CENSOR; cap
  14,400 s; nice 10; one thread).

## 2. What this amendment adds or fixes

**(a) The reported pair.**
- **B-seen** (`--prune none --window seen --look 100`) and **P-seen** (`--prune p1,p2,p3 --window seen --look 100`), on 40 tasks ×
  seeds 0–9.
- **It is reported, not a falsifier.** No outcome of the pair changes a verdict of §1.
- **Its validity is M1**, as in the window test: where a B-seen run ends with `budget_stops` 0 and evals below its budget, P-seen must
  have the same solved, program, accepted and cex, and evals ≤ B-seen's.
  - Any exception means **no reading of the pair**. The rows are listed, and the falsifiers of §1 are not affected.
- **Its numbers** come from the frozen `w2n_score.score_set` with B-seen in the B slot and P-seen in the P slot (`w2n_stage2.py pair`):
  coverage, gained tasks, harm, faster : slower, median ratio, sign test, and both arms against G.

**(b) The solver fix in every arm (option (i)).**
- **Binder arms** (B, P, B-seen, P-seen, shadow) run through `w2n_fix_launch.py`, unchanged from the window test.
  - It installs `notation_fixsolve.py` (sha256 cbfa5582…) as `clingo_object.notation`, then runs the frozen
    `binder_g2_w2n_window.py` (b58b09c6…).
- **gp2 U** runs through `w2n_fix_gp2.py` (new).
  - It installs the same `notation_fixsolve.py` before gp2 imports the package, then runs the frozen G8d-1 `gp2_arms_d1.py`
    (76ac5a72…) unchanged, from the frozen code directory, with that directory first on `sys.path` as in a plain start.
  - Before `main()` it checks that gp2's evaluator (`gp2_arms.gp.E.n`) is the fixed module, and refuses otherwise.
  - The worker `w2n_stage2_gp2_run.sh` is `g8f_gp2_run.sh` (f93a9bf5…) with exactly one changed command: it starts the launcher instead
    of `gp2_arms_d1.py`. A header comment and the launcher path are added; nothing else changes. Its hash checks of the frozen gp2 code
    (`d1.sha256`, 9 files) and of the task file run at every worker start, as before.
- **Why one fix copy fits both.** Every `clingo_object` copy gp2 can import has the same `notation.py`, sha256 46aeaf7c…:
  - the repository's;
  - gp2's `clingo_copy`;
  - the checkout that `g8_eval.py` puts first on `sys.path`.
  `notation_fixsolve.py` differs from it only in `_solve`: the deadline loop and the counters.
- **Every run writes `RES.solve.json`.** It holds the counters (calls, early_false, rewaits, timeouts) and the sha256 of the fix copy.
  - Binder runs add the binder's sha256.
  - gp2 runs add the sha256 of `gp2_arms_d1.py` and the package directory used.

**(c) B and P through the window binder.**
- B and P use `binder_g2_w2n_window.py` with `--window evals --look 100`, the options that reproduce `binder_g2_w2n.py`.
  - So all binder arms share one binder file, as in the window test.
- **Evidence that this reproduces the stage 1 binder:**
  - In amendment 2 (5a07619e), fixed reruns in exactly these options reproduced the stored B runs on 587 of 587 rows with both files,
    and the stored P runs on 586 of 588.
  - The two P exceptions are listed there as a *Hypothese* (defect hits in the stored runs).

**(d) The F3 shadow sample.**
- 40 runs, every task at seed 0, with `--prune p1,p2,p3 --window evals --look 100 --shadow`, through the fix.
- F3 is the sum of the prune violations over these runs (`w2n_stage2.py shadow` → `shadow.json`).
  - A shadow run that does not finish is listed and reduces the sample; it is not a violation.
  - The P runs' own violation counters (`violations_in_P_files`) are reported beside F3.

**(e) Smoke tests, before this freeze, on non-blind data only.** Data in `s2_smoke/`, outside the repository; date -u 2026-12-16.
- **gp2 launcher, bank_fraud seed 0, policy U** (the plumbing reference of insight:2c0d2f51), 11:45:21–11:45:30Z:
  - search_cost 174 and evals 266, equal to the plain run;
  - solve.json: 10,648 calls through the fixed module, early_false 0, the shas as pinned.
- **gp2 launcher, blind_z2 bakery_listed seed 5:**
  - equal to the stored SYMLIB_W run in every field except `seconds` and `seconds_total`;
  - 29,504 calls through the fixed module.
- **The gp2 job recipe:** `w2n_stage2.py gp2prep` on blind_z2's task file (75d4d88f…) writes the SYMLIB_W job list byte for byte
  (284e0798…).
- **Dry run of the whole chain on blind_z2**, tasks bakery_listed and sheepfarm_listed, seed 0, at 11:47–11:48Z:
  - **binder:** all 10 runs ok (4 arms, plus the shadow run, per task). B, P, B-seen and P-seen equal the stored B, stage 1 P and
    window-test B-seen/P-seen runs in every compared field.
  - **shadow:** both shadow runs ran in shadow mode, with 0 violations.
  - **gp2:** the two jobs ran through `w2n_stage2_gp2_run.sh`. The hash checks passed, and the results equal the stored runs except the
    seconds.
  - **reports:** `shadow`, `pair`, `solvestats` and the frozen `w2n_score.py` all ran. solvestats found 0 bad solve.json files in
    6 arms.

## 3. Runs and resources

- **Binder:** `W2N_Z2B_TASKS=<Z2B_DATA>/author/work/blind_tasks.py w2n_stage2.py jobs OUT`, then
  `w2n_stage2.py run OUT PY 5 16`.
  - 1,640 runs: the 40 shadow runs first, then seeds 0–9 seed-major, task, and arm b, p, bseen, pseen.
  - PY is the research venv interpreter.
  - The driver and every read-out command run under `/usr/bin/python3 -I`, as in amendment 2: the research venv lacks scipy, which the
    scorer needs. The runs themselves use PY.
  - 5 workers, deadline 16 h.
- **gp2 U:** `w2n_stage2.py gp2prep GDIR`, then 2 workers of
  `PY=<gp2u venv>/bin/python w2n_stage2_gp2_run.sh GDIR <G8d-1 code dir> CUTOFF`, with CUTOFF = start + 16 h.
  - 400 jobs.
- **Host limits:**
  - 7 heavy processes in all, within the 8 allowed.
  - Memory caps sum to at most 5 × 8 + 2 × 8 = 56 GB, within 60 GB.
  - Each run uses OMP_NUM_THREADS 1.
  - Start only with MemAvailable ≥ 16 GB and load < 28; the binder driver checks this before every run.
- **Schätzung of the duration:**
  - **gp2 U:** SYMLIB_W's 400 runs on blind_z2 took 17.3 CPU-h (median 19 s per run, longest 1,181 s) and 17.9 h of wall time with
    one worker. With 2 workers, about 9 h.
  - **Binder:** amendment 2's 1,200 binder runs took 7.4 h with 6 workers. 1,640 runs with 5 workers take about 12 h.
  - blind_z2b's own times are unknown. The 16 h deadline and cutoff bound the run; a job they stop is reported as such, never restarted
    silently.

## 4. Counting order and read-out (fixed now)

1. **When both the binder driver and the gp2 workers are done:**
   - `SHA256SUMS` over OUT and over GDIR/runs;
   - OUT's `exits.txt` and `driver_stamps.txt`, and GDIR/runs/exits.txt;
   - all go to the coordinating session **unread**. It counts first. Strand 72 reads only after its GO.
2. **Exit labels:** `w2n_exit_labels.py OUT SINCE` for the binder. The gp2 exit lines carry their own labels. A missing result is CENSOR
   whatever the label.
3. **Validity:**
   - (a) `w2n_stage2.py solvestats OUT GDIR`: every ok run of every arm, G included, has a solve.json with the pinned shas.
     `bad_total` must be 0; otherwise the runs are listed, and there is no reading until the coordinating session rules on them.
   - (b) F3: `w2n_stage2.py shadow OUT`. Any violation means the result is void (§1).
4. **The falsifiers:**
   `w2n_score.py --set z2b $W2N_Z2B_TASKS OUT/b/z2b OUT/p/z2b GDIR/runs --stage0 OUT/shadow.json --out OUT/score.json`.
   - The verdicts are the field `sets[0].stage2`: F1_Cov, F1_Eff, F2 and F4, read as in §1.
5. **The pair:** `w2n_stage2.py pair OUT GDIR` → `pair.json`, read as in §2 (a).
6. **The coordinating session recounts independently.** Then **unsealing** of the class file and the descriptive items per class
   (preregistration, stage 2, "Descriptive").
7. **The result note** goes to the user through the coordinating session. Nothing is pushed.

**Readings:**
- **F3 holds:** the result is void, whatever the other numbers say.
- **Otherwise the frozen readings of §1 apply:**
  - F1-Cov false and F1-Eff false: H-Cov and H-Eff are both not falsified.
  - Exactly one of them true: that sub-claim fails.
  - Both true: W2N fails as a whole.
  - F2 and F4 are read independently.
- **The pair is reported beside the falsifiers,** with its M1 validity. It is not a verdict.
- **The fix counters** (early returns absorbed, real timeouts) are reported per arm, G included.

## 5. What this cannot show

- **One blind set, ten seeds.** A pass is confirmation on this set, not a law.
- **The pair is reported only.** Its numbers can describe how much of P's effect survives a neutral window on a new set; they cannot
  falsify H.
- **The fix is a correction of the evaluator in every arm.** The window results (with the fix) and stage 2 now share one
  implementation. Stage 1 (stored, unfixed) does not; amendment 2 showed that on seeds 0–4 this changed no task median.
- **gp2 U's 4 GB cap is not the binder's 8 GB cap.** This is unchanged from every earlier comparison with gp2 U, and it is named again
  here.

## 6. Order

1. This freeze commit with the sha256 list (§2).
2. The coordinating session checks the freeze: `sha256sum -c docs/PREREG_Z2_W2N_amendment_stage2.sha256`, plus the scorer and the
   runner. Its "verified" comes before any run.
3. The runs (§3), with the start snapshot recorded in `driver_stamps.txt`.
4. The read-out (§4).
