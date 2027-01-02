# RESULT Z2 W2N hard stratum (blind_z2h): H-Eff-hard is not falsified, with no lost stratum task; the ratio clause is met narrowly

**Status: result draft, 2026-12-24 (date -u).** Author: strand 72. Written for the coordinating session, the user and the paper
(DIVISION_OF_LABOUR_PAPER; session 94 merges any paper text).
- Preregistration: docs/PREREG_Z2_W2N_HARD.md, revision 5, frozen at 67f0e067 (2026-12-22T10:45:41Z).
  - sha256 ea3297bd…; pin file docs/PREREG_Z2_W2N_HARD.sha256 9331647e… (26 pinned files).
  - `sha256sum -c` of the pin file from the repository root gave 26/26 OK before the read-out (2026-12-24).
- Blind set: blind_z2h, 60 tasks, written by a fresh author under docs/Z2H_AUTHOR_BRIEF.md and docs/Z2H_CODEX_RUNBOOK.md.
  - Frozen by the coordinating session at 2026-12-22T11:12:03Z. Task file sha256 c4b471f7…, class file sha256 6c507f30….
  - The class file stayed sealed until after the recount. At unsealing its sha256 was checked against the seal.
- N = 390 (§2.3), test seeds 0–9, classification seeds 10–14.

**Verdict: valid. F1-Hard false, so H-Eff-hard is not falsified on blind_z2h. C6: no stratum task lost. F2 false, F3 clean, F4 false.**
- **The primary test is decided.** n_S = 15, at or above the floor of 10, so the state is not "undecided".
- **Both clauses of "fewer" hold on S (§1, §5):**
  - P is below B on 14 of the 15 tasks in S and above B on none. One tie, z2h_silversmithy_chosen (570 = 570).
  - The exact one-sided sign test gives p = 6.10·10⁻⁵ (14 of 14, the tie dropped), far below 0.05.
  - The median ratio P/B over S is **0.8904**, at or below the frozen bound of 0.9.
- **C6, named beside the reading as §5 requires:**
  - No stratum task is covered by B and lost by P.
  - P covers 3 stratum tasks B does not: z2h_bakery_queued, z2h_granary_listed, z2h_theatre_tagged.
  - So this is "not falsified, with 0 lost stratum tasks". "Not falsified" is not "confirmed".
- **The margin of the ratio clause is narrow.** The sorted ratios over S run …, 0.8784, **0.8904** (8th of 15), 0.9015 (9th), 0.911, ….
  - If one task moved from below 0.9 to above it, the median would be 0.9015 and F1-Hard would hold.
  - The sign clause is far from its bound.
- **The all-task ratio (C4) stays above 0.9:** 0.937 over the 38 tasks both arms cover. It is reported, not tested, and does not
  change the verdict (§1). The gain is concentrated in the stratum; see "The all-task numbers" below.

## How the run went, and who counted first

- **The runs.**
  - **Binder:** `w2n_hard.py run OUT PY 5`, 1,560 jobs (60 shadow + 600 b test + 600 p test + 300 b class), no deadline.
    - Every start command was appended with its date -u stamp to OUT/starts.txt before it ran (§4.4). The output directory was given
      by its real path.
    - Driver stamps: start 2026-12-22T11:13:45Z, workers 5, deadline none, queue 1,560, recovered 0, relaunch 0, stopped_twice 0.
      **End 2026-12-24T05:36:00Z, left_in_queue 0.**
    - Wall time 42.37 h, against the Schätzung of 23.5 h in §4.5. **Correction on the record:** the Schätzung was low by a factor of
      about 1.8. It used stage 2's mean cost per job; this set's jobs were more expensive. It bound no rule, because there was no
      deadline.
  - **gp2 U:** `w2n_stage2_gp2_run.sh` with 2 workers and the cutoff 2099-12-31T00:00, which is never reached. Every job's cap was
    therefore the frozen 14,400 s.
    - Started about 2026-12-22T11:14Z. The workers ended at 2026-12-23T03:02:52Z and 03:03:02Z (their end markers), about 15.8 h.
      The Schätzung was about 20 h.
  - The host limits of §4.6 held throughout: 7 heavy processes (5 binder + 2 gp2), MemoryMax 8G per job, no swap, nice 19,
    OMP_NUM_THREADS 1.
- **Exits** (`exits.txt`: 1,560 lines, 1,560 unique (arm, set, task, seed) keys; field 5 has the values ok 1,381, sig15 149,
  wall 30).
  - `w2n_exit_labels.py OUT "2026-12-22 12:00"` (host local time) maps every non-ok line to a named class. `exits_labels.txt`
    sha256 1638eba3….
    - **All 149 sig15 lines are memory kills.** The journal names their scope with result `oom-kill`.
    - **All 30 wall lines stay wall** (the runner's timeout).
    - No line is "other".

    | Arm | ok | memory | wall | Jobs |
    |---|---|---|---|---|
    | shadow (seed 0) | 54 | 5 | 1 | 60 |
    | b, test seeds 0–9 | 531 | 55 | 14 | 600 |
    | p, test seeds 0–9 | 529 | 60 | 11 | 600 |
    | b, class seeds 10–14 | 267 | 29 | 4 | 300 |
    | **Sum** | **1,381** | **149** | **30** | **1,560** |

    - Every non-ok job has no result file and counts CENSOR (§4.4).
  - gp2 U: `runs/exits.txt` has 602 lines. 600 job lines cover the 600 jobs exactly: all exit 0, no duplicate (task, seed) key,
    60 tasks. The 2 extra lines are the workers' `WORKER DONE <pid> <time>` end markers, as in stage 2.
- **Counting order (§7).**
  - At 2026-12-24T05:46:03Z strand 72 wrote a checksum list over OUT and GDIR without reading any output. The list has 7,697 files and
    its own sha256 is 99d98af8…. Strand 72 sent it unread to the coordinating session, together with `exits.txt` (8fd24ab1…),
    `driver_stamps.txt` (8b7bbe33…) and the gp2 `exits.txt` (e8ce47ca…).
    - Strand 72 had counted only lines, not contents (1,560 and 602).
  - The coordinating session counted first:
    - `sha256sum -c` gave rc 0, with 7,697 OK, 0 failed and 0 missing;
    - it checked the shape of exits.txt and the arms and seeds;
    - it classified the 2 extra gp2 lines as end markers.
    - **Correction on the record:** its first count gave "61 distinct task ids" in the gp2 lines, because it took "WORKER" from the
      marker lines as a task. The result files have 60. The coordinating session accepted the correction.
    - Then it gave GO.
  - Strand 72 ran §7.2 from 2026-12-24T09:36:54Z to 09:38:02Z. Each step was one process under a systemd user scope with
    MemoryMax 8G, swap 0, nice 19 and OMP 4.
    - **Deviation:** `shadow` and `solvestats` ran twice. The second run captured their console output in files. The scripts only
      read, so the second run overwrote `shadow.json` and `solvestats.json` with the same content. The printed lines of both runs
      are equal; only the second files were hashed.
  - The coordinating session recounted the deciding part independently, with its own code and no import from the study. Its task list
    came from exits.txt, not from running the task file. It finished at 09:39:47Z and gave **PASS**:
    - missing files, coverage, the primary stratum, n_S, the sign test and the median ratio;
    - C6, C2, C1 and F4.
    - All of these equal `hard.json`.
  - Only then was the class file unsealed, at 2026-12-24T09:40:26Z. Its sha256 6c507f30… equals the seal.

## Validity (§5, as in stage 2)

*Scorer output, not recounted by the coordinator.*

- **(a) The solve fix in every arm** (`w2n_hard.py solvestats OUT GDIR`, `solvestats.json` sha256 00a9e211…): bad 0 in every arm.

  | Arm | ok runs | solve calls | early_false | runs with timeouts | bad |
  |---|---|---|---|---|---|
  | shadow | 54 | 56,841 | 0 | 0 | 0 |
  | b (test and class seeds) | 798 | 824,154 | 0 | 0 | 0 |
  | p | 529 | 573,234 | 0 | 0 | 0 |
  | G | 600 | 122,640,627 | 157 | 0 | 0 |

  - The fix absorbed 157 early returns, all in gp2 U (stage 2: 141). No solver call hit a real timeout.
  - All 1,327 binder solve files name notation_fixsolve cbfa5582… and binder b58b09c6….
  - All 600 G solve files name notation_fixsolve cbfa5582…, gp2_arms_d1 76ac5a72… and the gp2 code's own clingo_object copy.
  - The gp2 code hash checks in GDIR/runs (`hashcheck_code.txt`, `hashcheck_g8f.txt`) are all OK.
- **(b) F3** (`w2n_hard.py shadow OUT`, `shadow.json` sha256 620d7d37…): violations p1 0, p2 0, p3 0.
  - 54 runs of 60 planned. **The 6 missing shadow runs**, all seed 0:
    - z2h_archive_marked, z2h_aviary_queued, z2h_bindery_queued, z2h_harbour_marked and z2h_orchard_listed: memory kills (5);
    - z2h_weavery_marked: wall (1).
  - P's own files carry 0 violations too (`score_all.json`, `violations_in_P_files`).
  - F3 does not hold, so the result is not void.

## The primary test (`w2n_hard_score.py`, `hard.json` sha256 1829f139…)

Command: `w2n_hard_score.py TASKS OUT/b/z2h OUT/p/z2h OUT/b/z2h 390 0-9 10-14 OUT/hard.json`. Recounted by the coordinating session.

- Missing result files: B 69 and P 71 on seeds 0–9, and 33 on the class seeds. These are exactly the non-ok jobs in the exits table.
- **The stratum (§2.4):** 37 of 60 tasks have a B median over seeds 10–14 of at least 390, CENSOR included.
- **S, the stratum tasks both arms cover on seeds 0–9:** 15.

  | Task | Class value (B, seeds 10–14) | B median (0–9) | P median (0–9) | P/B |
  |---|---|---|---|---|
  | z2h_library_picked | 9,411 | 4,145.0 | 852.0 | 0.2055 |
  | z2h_station_listed | CENSOR | 7,911.0 | 1,781.5 | 0.2252 |
  | z2h_cooperage_tagged | 9,257 | 9,318.0 | 2,487.0 | 0.2669 |
  | z2h_mill_noted | 881 | 711.0 | 294.5 | 0.4142 |
  | z2h_tollhouse_marked | 5,287 | 4,297.0 | 2,971.5 | 0.6915 |
  | z2h_dyeworks_flagged | 2,180 | 1,936.0 | 1,676.0 | 0.8657 |
  | z2h_distillery_noted | 901 | 896.5 | 787.5 | 0.8784 |
  | z2h_pottery_flagged | 13,462 | 2,961.5 | 2,637.0 | **0.8904** |
  | z2h_museum_chosen | 2,586 | 2,512.0 | 2,264.5 | 0.9015 |
  | z2h_seedbank_picked | 6,477 | 6,755.5 | 6,154.5 | 0.9110 |
  | z2h_aquarium_picked | 1,190 | 1,372.5 | 1,284.0 | 0.9355 |
  | z2h_brewery_flagged | 1,511 | 1,032.5 | 970.0 | 0.9395 |
  | z2h_conservatory_listed | CENSOR | 2,369.5 | 2,228.5 | 0.9405 |
  | z2h_icehouse_noted | 459 | 506.0 | 504.5 | 0.9970 |
  | z2h_silversmithy_chosen | 556 | 570.0 | 570.0 | 1.0000 (tie) |

- **F1-Hard** (sign p > 0.05 or median P/B > 0.9 on S):
  - p = 6.10·10⁻⁵, median 0.8904. Neither clause holds, so **F1-Hard is false**.
  - The tie stays in the median and is dropped from the sign test, as the frozen code does.
- **C6:** B_covers_P_not = [] and P_covers_B_not = [z2h_bakery_queued, z2h_granary_listed, z2h_theatre_tagged].
- **Controls (§5)**

  | Control | Value | Recounted |
  |---|---|---|
  | C1, B(seeds 0–9) / B(seeds 10–14) over S | median 0.9714 over 13 tasks; 2 left out (class value CENSOR) | yes |
  | C2, membership from B on seeds 0–9 | stratum 38, n_S 16, P<B 15, P>B 0, 1 tie, p = 3.05·10⁻⁵, median 0.8960, F1-Hard false; C6 the same 3 tasks gained, none lost | yes |
  | C3, the mechanism, co-solved pairs in S | 137 pairs, median (P.evals + P.skipped)/B.evals 1.0046, same accepted clauses 135 of 137 | no: scorer output, not recounted by the coordinator |
  | C5, the stratum's share of all skips (seeds 0–9) | 0.9878 | no: scorer output, not recounted by the coordinator |

  - C1 below 1 is a small selection effect: a stratum chosen on the test seeds would have flattered P by about 3 %. The primary test
    does not use test-seed membership.
  - C2 and the primary test agree. The gap that §2.4 removes is small on this set.
  - C3 is close to stage 2 (1.0 and 185 of 192). The skips save about one evaluation each and rarely change the accepted clauses.
  - C5: almost all skips fall on stratum tasks (stage 2, co-solved pairs: 8.9 %). The measure differs from stage 2's: C5 counts all
    skips on seeds 0–9, stage 2's 8.9 % only those in co-solved pairs. So the two numbers are not directly comparable
    (**Hypothese**: most skips happen in long runs, and long runs are what the stratum selects).

## The all-task numbers (`w2n_score.py`, `score_all.json` sha256 39ba9365…)

Command: `w2n_score.py --set z2h TASKS OUT/b/z2h OUT/p/z2h GDIR/runs --out OUT/score_all.json` (seeds 0–9 only).

| | B | P | G |
|---|---|---|---|
| Coverage (task median < 15,100) | 38 | 41 | 40 |
| Pairs solved (of 600) | 375 | 410 | 398 |
| Result files (of 600) | 531 | 529 | 600 |
| Median wall per run | 24.2 s | 30.3 s | — |

| Item | Rule | Value | Holds? | Recounted |
|---|---|---|---|---|
| F2 | harm > 3 | 1 (z2h_papermill_chosen) | no | no: scorer output, not recounted by the coordinator |
| F4 | median wall P > 2 × B | 30.3 s vs 24.2 s (1.25×) | no | yes |
| C4 | all-task ratio, reported | 38 co-covered, P<B 27, P>B 1, 10 ties, sign p = 1.08·10⁻⁷, median P/B 0.937 | — | no: scorer output, not recounted by the coordinator |

- **Coverage** was recounted: B 38, P 41, 38 co-covered.
- **C4 in the frozen stage-2 form** would read F1-Eff true (ratio 0.937 > 0.9), as on blind_z2b (0.9162). The scorer's `stage2` field says
  so. Here it is only reported (§1).
  - Together with the primary test this is the pattern the stratum was designed to test: over all tasks the saving is too small for
    the 0.9 bound, and on the hard tasks it reaches it.
- **F4 does not hold**, but P is slower per run than B (30.3 s against 24.2 s), unlike stage 2 (4.9 s against 5.2 s).
  - *Hypothese:* as in §4.5, a P run that does not solve sees more candidates within the same evaluation budget. The median evaluation
    count of unsolved P runs at their stop is 15,000.
- **Against gp2 U (reported only):**
  - B: 29 co-covered, below G on 14, median ratio 1.108, Z2 23.
  - P: 32 co-covered, below G on 14, median ratio 1.445, Z2 23.
- **Skipped share in P:** p1 0.2842, p2 0.1317, p3 0.0109.
- The scorer's `stage1_gate` line printed `passed: false`. That is the stage 1 gate over at least 2 sets and does not apply here.

## Descriptive items per class (after unsealing; decides nothing)

*Not recounted by the coordinator.*

`w2n_hard_classes.py OUT/score_all.json OUT/hard.json CLASSES OUT GDIR z2h OUT/classes.json` was written after the recount PASS.
- It is `w2n_stage2_classes.py` with the set name as an argument, plus the stratum per class from `hard.json`.
- Script sha256 f11fc7aa…; `classes.json` sha256 48fb5caf….

| Class | Tasks | Coverage B / P / G | Pairs solved B / P / G | Co-covered | P<B / P>B | Median P/B | Skipped p1 / p2 / p3 | Stratum | In S | P<B in S | Gained by P in stratum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 6 | 6 / 6 / 5 | 59 / 59 / 52 | 6 | 6 / 0 | 0.585 | 0.329 / 0.073 / 0.000 | 1 | 1 | 1 | — |
| 2 | 6 | 3 / 4 / 4 | 30 / 40 / 40 | 3 | 2 / 0 | 0.692 | 0.417 / 0.085 / 0.000 | 4 | 1 | 1 | granary_listed |
| 3 | 6 | 4 / 4 / 1 | 41 / 47 / 17 | 4 | 3 / 0 | 0.819 | 0.181 / 0.170 / 0.003 | 3 | 1 | 1 | — |
| 4 | 6 | 0 / 0 / 0 | 0 / 0 / 9 | 0 | 0 / 0 | — | 0.173 / 0.149 / 0.009 | 6 | 0 | 0 | — |
| 5 | 6 | 6 / 6 / 6 | 60 / 60 / 52 | 6 | 3 / 1 | 0.999 | 0.077 / 0.056 / 0.002 | 3 | 3 | 3 | — |
| 6 | 6 | 2 / 4 / 4 | 23 / 36 / 40 | 2 | 2 / 0 | 0.968 | 0.632 / 0.016 / 0.000 | 5 | 1 | 1 | bakery_queued, theatre_tagged |
| free | 24 | 17 / 17 / 20 | 162 / 168 / 188 | 17 | 11 / 0 | 0.940 | 0.273 / 0.155 / 0.020 | 15 | 8 | 7 (1 tie) | — |

- The columns sum to the totals:
  - coverage 38 / 41 / 40;
  - pairs solved 375 / 410 / 398;
  - result files B 531, P 529;
  - stratum 37, S 15, P<B in S 14;
  - harm 1.
- The class feature sets, as the class file states them (the features the REFERENCE contains, brief §5):
  - 1: positive_only;
  - 2: negated_input;
  - 3: helper, negated_helper;
  - 4: helper, negated_helper, negated_input, nested_negation;
  - 5: positive_only, recursion, union on 5 tasks; z2h_foundry_noted has helper in addition. Class 5 (brief §4.2) excludes only
    negation, so this is within the class;
  - 6: inequality, positive_only;
  - free (24): 6 each of {positive_only, two_answers}, {inequality, negated_input}, {positive_only, union} and
    {negated_input, recursion, union}.
- Class 4 (nested negation) is not covered by either binder arm: all 6 tasks are in the stratum and none in S. G solves 9 of its 60
  pairs but covers no task.
- Class 5 holds the only harm task, z2h_papermill_chosen. It also holds 3 of the stratum ratios near the bound: aquarium 0.9355,
  icehouse 0.9970 and museum 0.9015, the 9th in the sorted list.
- The large savings in S (ratio below 0.5) are in classes 1 and 3 (mill, library) and in the free class (cooperage, station).
- P's 3 gained stratum tasks are in classes 2 and 6. Class 6 is also where P covers 4 tasks and B 2 over all tasks.
- **Same as B:** on the 524 (task, seed) pairs where both B and P have a result file, P accepted the same clauses as B on 425 (0.811)
  and returned the same program on 483.

## Named limits and deviations

From OUT/deviations_for_result.txt (collected 2026-12-22, 6 items), then the run's own:
1. **Reviews of blind_z2h.** Both strict reviews were short: about 4 min, with 2,909 and 2,724 reasoning tokens. Their review.md files
   are byte-identical: 300 CHECK lines, all OK. This shows complete coverage, not independent depth. The coordinating session accepted
   them without a third review (2026-12-22).
2. **Disclosure.** A listing of the gp2 runs directory at about 2026-12-22T11:15Z showed strand 72 three task names: file names only,
   no content.
3. **Name check.** It showed four distinct-name counts (task 60, input 156, answer 66, helper 19), as on blind_z2b.
4. **Codex container memory.** The memory limit was set with `docker update` to 8g, 1–4 s after each start, not in the pinned
   run_codex.sh.
5. **Codex relay.** It denied 7 connections per run (blind_z2b: 6). Only the counts are recorded; the hosts are not named.
6. **Data move.** One diagnostic .time file of w2n_window_fix_main was lost in the data move of 2026-12-21. It is not in the N pool,
   and no score reads it.
7. **Memory kills.** 149 jobs were killed at the 8 GB cap and 30 stopped at the 3,600 s wall. On this set memory, not time, is the
   main reason a binder job yields no result (stage 2: 0 memory, 41 wall).
   - They count CENSOR as frozen. Their share is about equal in the two arms: b test 55 + 14, p test 60 + 11.
   - What the 8 GB cap does to the stratum test is unknown (**Hypothese**: a task killed in both arms leaves S, so it can neither help
     nor hurt the sign test).
8. **Docstrings.** w2n_hard.py and w2n_stage3_budget.py still name the old file name PREREG_Z2_W2N_HARD_draft.md. This is deliberate,
   because they are pinned (§9).
9. **Shadow and solvestats ran twice** in the read-out (see Counting order).
10. **Narrow margin.** The ratio clause is met by 0.0096, and one task crossing 0.9 would flip it. The result is reported as it is. The
    frozen bound is not reinterpreted in either direction.
11. **One blind set.** A pass here is a pass on this set under these conditions, not a law.
12. **gp2 U's 4 GB cap is not the binder's 8 GB cap**, as in every earlier comparison with gp2 U.

## Files

- Outside the repository (research host):
  - OUT:
    - `exits.txt`, `exits_labels.txt`, `driver_stamps.txt`, `starts.txt`;
    - `shadow.json`, `solvestats.json`, `score_all.json`, `hard.json`, `classes.json`;
    - `deviations_for_result.txt`.
  - GDIR/runs: `exits.txt`, the result and solve files, and the hash checks.
  - The checksum list over both directories (99d98af8…), written before any read.
- In the repository:
  - `research/symbolic_regression/binder_g/w2n_hard_classes.py` (new, descriptive only).
  - Everything else that ran is pinned at 67f0e067.
