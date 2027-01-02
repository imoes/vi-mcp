# RESULT Z2 L3 on the fresh blind set blind_z2f: met under the goal changed on 2026-12-31, exactly at the bar

Plan: docs/PLAN_Z2_L3_GATE.md §6 (frozen on commit 805ca077). Gate before it: docs/RESULT_Z2_L3_GATE.md. Set: docs/Z2F_CODEX_RUNBOOK.md.
Author: strand 72. Written 2027-01-02 (date -u; committed first at 05:33Z in 2d8615ac, whose header wrongly said "after 05:40Z"; corrected here). The coordinating session had recounted the measurement from the raw files
before this text was written.

## 1. Verdict

**Met under the goal changed on 2026-12-31: C(L3) = 35 of 40, threshold ≥ 35 — exactly at the bar.**

- The old goal (wins over gp2 U) stays recorded as **not met, 21 of 40** (blind_z2b). This result does not change it.
- Scoring: w2n_l3_fresh_score.py 0956e8f1 over the frozen w2n_score.py bf306a38, run once at 2027-01-02T05:30:09Z–05:30:10Z, rc 0.
  l3_fresh.json sha256 3105d9709971aad80406aead6760839efa736eb8054ed60c927ad2c009d2d103.
- Recount: the coordinating session recounted from the raw files with its own code (recount.py ddbf785a, fixed at 05:08Z, before the
  wrapper ran; it does not import the scorer). It agrees on every compared value.
- Under L3 all 35 covered tasks are solved by 10 of 10 seeds. So the verdict does not depend on the median rule of the scorer.

## 2. L3 is not the reason for the pass

**P alone would also have met the goal.** L3 brought no extra task over P on this set.

| | L3 | P | gp2 U |
|---|---|---|---|
| C (frozen scorer, task median over seeds 0–9) | **35** | 35 | 34 |
| tasks with at least 6 of 10 seeds solved | 35 | 35 | 34 |
| tasks with 10 of 10 seeds solved | 35 | 34 | — |
| pairs (task, seed) solved, of 400 | 353 | 349 | 337 |

- L3 and P cover the same 35 tasks: 0 gained by L3, 0 lost.
- The measured difference between L3 and P is the **number of evaluations**. W/L/T by task median, L3 against P: **10 / 0 / 30**. L3
  needs fewer evaluations on 10 tasks and more on none. The 10 tasks (task median evaluations L3 vs P):
  atelier 47 vs 48, depot 6 vs 9, museum 27 vs 40.5, station 121 vs 128, mill 955.5 vs 1530.5, nursery 25 vs 27.5,
  aviary 189.5 vs 228, granary 240 vs 314.5, bindery 179 vs 371.5, cannery 598.5 vs 620.5.
- Wall time per run: median 1.5 s for both L3 and P (399 resp. 400 result files; with the one L3 wall stop counted as 3,600 s the
  median stays 1.5 s).
- One task, quarry, is solved by 3 of 10 seeds under L3 (seeds 4, 5, 6) and by 0 under P. That is below the 6 needed for coverage and
  does not count. It is a sign, not a result.

The gate (RESULT_Z2_L3_GATE.md §1) measured L3 ahead of P in coverage on the spent sets (+5). On this fresh set that lead did not
appear. **This file does not credit L3 with the result.**

## 3. gp2 U

- gp2 U covers 34 here, against 21 on blind_z2b. **This set is easier for gp2 U** than blind_z2b, which was written from the same brief.
  The fresh set is therefore no evidence that L3 is ahead of gp2 U by a wide margin.
- L3 against gp2 U, W/L/T by task median: **22 / 13 / 5**. One task more in coverage (35 vs 34; gp2 U also misses granary).
- **Sign test, not preregistered** (computed afterwards by strand 72, scipy binomtest): 22 vs 13 of 35 untied tasks gives
  two-sided p = 0.176 (one-sided p = 0.088). **No claim of superiority over gp2 U.**
- gp2 U gaps: 1 job without a result file (greenhouse, seed 4). After 4G, 4G and 8G it exited 137 each time, so it counts CENSOR under
  the frozen rule of w2n_stage2_gp2_run.sh. Greenhouse is uncovered by every arm, so the gap does not touch any count above.

**Uncovered by L3 and P:** orchard, quarry, greenhouse, pottery, theatre. **gp2 U misses these and granary.**

## 4. One draw of 40

- This is one draw of 40 tasks. **95 % interval for 35 of 40** (exact Clopper–Pearson): **0.732 – 0.958** (Wilson 0.739 – 0.945).
  The bar 35/40 = 0.875 lies inside; so does the pooled spent-set rate 0.79.
- The chances stated before the set existed (RESULT_Z2_L3_GATE.md §4, point estimates under independence at a fixed rate, not strict
  bounds): **0.127** at the pooled rate 79/100 (required), **0.433** at the blind_z2b rate 34/40 (required). The outcome sits at the bar.
  It is consistent with the blind_z2b rate and was the less likely outcome at the pooled rate.
- The margin is zero: one covered task fewer and the verdict would read "not met". Within this draw no covered task is borderline
  (all 35 at 10 of 10 seeds under L3), so the fragility lies in the draw of tasks, not in the seeds.

**Additional check by the coordinating session** (semantic.py, its own translation to clingo; not part of the plan, reported as its
check): the programs of all 353 L3 and 349 P solved runs agree with the reference on up to 600 sampled small worlds plus 150 fresh big
worlds per task, 0 wrong. A control with one literal dropped was detected on 50 of 50 worlds.

**Structure overlap with the spent sets (post hoc, no effect on the verdict).** "Fresh" means new task files, not necessarily new
structures.
- Method: research/symbolic_regression/z2_structure_overlap.py (strand 72) compares the REFERENCE programs of blind_z2f (b7a82bb0)
  with blind_z2b (1c01a047) and blind_z2h (c4b471f7). Equal means identical up to:
  - renaming of predicates (arity and role kept: answer, helper, input), variables and constants;
  - the order of rules and of body literals;
  - the argument order of != and ==.
- It agrees with the coordinating session's independent check (semantic.py, its own canonical form) on every pair.
- Controls (`z2_structure_overlap.py Z2F Z2B Z2H --controls`, 2027-01-02):
  - every task of blind_z2b and blind_z2h equals itself (40 of 40, 60 of 60);
  - 40 of 40 blind_z2f references with renamed predicates and variables and reversed literal order match their original;
  - 40 of 40 copies with one body literal dropped do not match.

Results:
- **Inside blind_z2f: 40 distinct structures.**
- **6 of 40 tasks equal a task of a spent set:**

| blind_z2f | equal to | L3 covers |
|---|---|---|
| library | z2h laundry_flagged | yes |
| orchard | z2b nectar | no |
| observatory | z2b yarrow, z2h papermill_chosen | yes |
| museum | z2b gorse, z2h stable_chosen | yes |
| laboratory | z2b vervain | yes |
| theatre | z2h smokehouse_listed | no |

- That is 4 equal to a blind_z2b task and 4 equal to a blind_z2h task (observatory and museum are in both). L3 covers 4 of these 6 and
  31 of the other 34.
- **The overlap does not carry the result.** L3 covers 31 of the 34 new structures (0.91) and 4 of the 6 known ones (0.67). The
  verdict is defined over all 40 tasks and stands as preregistered. Still, these 6 structures were not new to a solver developed on
  the spent sets.
- The comparison is syntactic. Programs that differ in form but mean the same are not found, so 6 is a lower bound on the overlap.

## 5. The measurement

- **Frozen files:** equal to 805ca077 at the pre-start check (2027-01-02T00:34:16Z): PLAN_Z2_L3_GATE.md, w2n_fix_launch.py,
  binder_g2_w2n_l3.py, binder_g2_w2n_window.py, notation_fixsolve.py, w2n_score.py, score_portfolio.py, w2n_hard.py,
  w2n_stage2_gp2_run.sh, w2n_fix_gp2.py. Driver w2n_l3_fresh.py 9c2901da, wrapper 0956e8f1, HEAD 7ef3798d, no tracked change.
- **Task file:** blind_tasks.py sha256 b7a82bb021842c81f2b67b0327fb61d28d087baa7c6080cacc2a3ad2089a7969, frozen by the coordinating
  session at 2027-01-02T00:32:21Z. Measured from a clean read-only copy without __pycache__ (the sealed copy held a stale .pyc; the
  coordinating session's condition for the freeze).
- **Binder arms:** 800 jobs (jobs.txt sha256 1aa3d3ffbe32e0254f1c604364cb397d0209c622efb89301951a3ee928015ab4), 5 workers, start
  00:35:19Z, end 04:01:45Z, paused=False. Per job 3,600 s wall, MemoryMax 8G, MemorySwapMax 0, nice 19, OMP 1; budget 15,000;
  argv `--prune p1,p2,p3 --window evals --look 100`; L3 with `--combine on --carry on`.
- **gp2 U:** 400 jobs (jobs_g8f_U.txt sha256 289fadb2c671261b0260af53be475ab848baebd3d5121854b6ed617ed4748104), 2 workers, start 00:34:34Z
  and 00:34:37Z, both ended before 05:29:17Z. exits.txt 404 lines: 399 exit 0, 3 exit 137 (one job, 4G/4G/8G), 2 worker end markers;
  0 hash mismatches, 0 window stops.
- At most 7 heavy processes at a time.

## 6. Stops (planned outcomes, not deviations)

| Arm | Stop | Job | Rule |
|---|---|---|---|
| L3 | wall (3,600 s) | pottery, seed 0 | PLAN_Z2_L3_GATE.md lines 386 and 488 (3,600 s, CENSOR), driver w2n_l3_fresh.py lines 7 and 18 (no retry); pottery is uncovered by every arm |
| P | — | — | — |
| gp2 U | memory (137 at 4G, 4G, 8G) | greenhouse, seed 4 | w2n_stage2_gp2_run.sh: CENSOR after the 8G run; greenhouse is uncovered by every arm |

No code crash, no nofile, no PAUSE, no host ruling.

## 7. Deviations

1. **Author container without the 8g limit** (the Codex author run, 7 min 17 s). z2h's containers got it by docker update; here it was
   missed for the author and applied to every later container (operator notes 2027-01-01T23:53:32Z).
2. **Wrong blind_z2b path in the first names call** (23:53:59Z). run_codex.sh stopped at realpath before any container ran (guard rc 1,
   login unchanged). It was rerun with the right path.
3. **Isolation flag AGENTS.md = 2 in fix 2.** One agent command listed file names by pattern (`rg --files -g 'AGENTS.md'`) and read no
   file. No AGENTS* file was under author/ or in the mounts. Coordinating session's ruling (a): explained, fix 2 not tainted. The flag rule is
   unchanged (operator notes 2027-01-02T00:22:06Z).
4. **Silent first binder start** (00:34:31Z). `n=$(pgrep -fc …)` returned status 1 at count 0 and ended the && chain before the log
   line; no driver and no job ran. Restart at 00:35:19Z, recorded in starts.txt.
5. **Disclosure in a progress check** (00:35:54Z). The first check printed 5 lines of gp2 runs/exits.txt (task name, seed, policy,
   memory, exit 0, time). No result file was opened; from then on progress was read as counts only. Reported to the coordinating session.

**Launcher note.** The L3 arm runs through w2n_l3_launch.py af264075, added in commit 27d8c26b (2026-12-31 15:09:51Z), 8 minutes after
the plan freeze 805ca077 (15:01:43Z). It differs from the frozen w2n_fix_launch.py only in the docstring, the BINDER line, the module
name and an error text; the coordinating session accepted it.

**Log only, no data touched:** at 04:02Z the re-armed gp2 watch used a pattern that expected the exit field at the line end and fired
at once. It was checked by counts only, corrected and re-armed (starts.txt).

## 8. How the set was made

- Codex route z2f-codex:0.169.0, model gpt-6.1-sol, effort high: one author, then review rounds of two strict reviewers each
  (200 CHECK lines = 40 tasks × 5 checks).
- **Fix 1** (after reviews 1 and 2): 2 task definitions and 1 class entry changed, all 3 inside the 3 flagged tasks, 0 outside.
- **Reviews 3 and 4:** 2 problems (class_label), both in tasks flagged in round 1; 0 problems.
- **Fix 2:** 2 task definitions changed, 0 class entries; 2 of 2 inside the flagged tasks.
- **Reviews 5 and 6:** 0 problems each, 200 of 200 checks.
- Name checks after each fix: 0 collisions with earlier sets.
- Seal 2027-01-02T00:29:40Z: SHA256SUMS 5ddd545beff692f9510dfa5860377d51c8e74086c8f79386b8c245e1b6433918 (8 files); classes_blind_z2f.json
  3afc4e361143df5c7b3a07b9f7812cc1ee7b5e5beec6f3678fe15e5269caf4c3.
- Nobody read a task or the class file before the recount.

blind_z2f is now spent, like blind_z2b and blind_z2h.

## 9. Files

| File (research host) | sha256 |
|---|---|
| l3_fresh.json | 3105d9709971aad80406aead6760839efa736eb8054ed60c927ad2c009d2d103 |
| w2n_score.json | 331eac9e2d8e95e8ac82276ff0d52141768755025f02f6ff0df30f6dcf7a8e1f |
| wrapper printout (.log.out) | 4c775995f7abd1bffbbd414efc74e53126ae22c2d52d9672a069be0b0d532048 |
| wrapper stderr (.log.err, empty) | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |

The score directory and both logs are read-only. The run directories of the binder arms and of gp2 U are kept.
