# RESULT Z2 W2N stage 2 (blind_z2b): F1-Eff holds narrowly, so H-Eff fails; H-Cov is not falsified

**Status: result draft, 2026-12-17 (date -u).** Author: strand 72. Written for the coordinating session, the user and the paper
(DIVISION_OF_LABOUR_PAPER; session 94 merges any paper text).
- Preregistration: docs/PREREG_Z2_W2N.md, stage 2 (falsifiers F1–F4, the descriptive items).
- Amendment 3, stage 2 as run: docs/PREREG_Z2_W2N_amendment_stage2.md.
  - Freeze fd6fae42; re-freeze 4f9adee9, which adds the user's decision on the solver fix and changes nothing else.
  - sha256 bca1e901…; pin file b28e4c3d….
- Blind set: blind_z2b (docs/Z2B_FREEZE.md), 40 tasks. The class file was sealed until after the recount (sha256 1b0a131b…, checked
  at unsealing).

**Verdict: valid. F1-Cov false, F1-Eff true, F2 false, F4 false, F3 clean.**
- **Validity holds:**
  - The solve fix ran in every arm, gp2 U included. `bad_total` is 0.
  - The shadow sample shows 0 soundness violations. F3 does not hold, so the result is not void.
- **Under the frozen readings (amendment 3, §4), exactly one sub-claim fails.**
  - **H-Eff fails.**
    - P is below B on 22 of the 29 tasks both cover and above B on 1.
    - The sign test gives p = 2.86·10⁻⁶, well below 0.05.
    - The median ratio P/B is **0.9162**, above the frozen bound of 0.9.
    - F1-Eff therefore holds through its ratio clause alone.
  - **H-Cov is not falsified:** P covers 31 tasks, B 29.
- **"Cutting is harmless" is not falsified (F2):** harm is 1 task (z2b_iris), within the bound of 3.
- **The practical claim stands (F4):** P's median wall time per run is 4.9 s, against 5.2 s for B.
- **The reported pair is not a verdict (§2 a).**
  - B-seen/P-seen have a median ratio of 0.8956 and harm 0. Coverage is 28 against 27.
  - M1 holds on 206 of 206 rows.

## How the run went, and who counted first

- **The runs.**
  - **Binder:** `w2n_stage2.py run OUT PY 5 16`, 1,640 jobs.
    - Order: the 40 shadow runs (seed 0) first, then seed-major × task × arm (b, p, bseen, pseen).
    - Snapshot at the start: load 1.78, MemAvailable 52 GB.
    - Driver stamps: start 2026-12-16T11:52:05Z, **end 2026-12-17T04:12:53Z, left_in_queue=579**.
  - **gp2 U:** `w2n_stage2_gp2_run.sh` with 2 workers and the cutoff 2026-12-17T03:52.
    - Started at 11:52:53Z. A first attempt at 11:52Z failed before any worker started: an empty path in the launch shell.
      driver_stamps.txt records this, and the coordinating session accepted it as an operational deviation. The cutoff is one
      minute shorter.
    - The workers ended at 01:02:38Z and 01:03:23Z.
- **The binder deadline bit.** 579 jobs were never launched. They are exactly the queue tail from index 1,061, (p, z2b_heather,
  seed 6), onward.
  - Seeds 0–5 are complete in every binder arm: 240 lines each.
  - Seed 6 is partial: 16 lines in b, and 15 each in p, bseen and pseen.
  - Seeds 7–9 are missing in every binder arm.
  - Under §4.2 every missing result is CENSOR. Under §3 the jobs are reported as stopped by the deadline. Nothing was restarted.
  - The Schätzung in amendment 3 §3 was wrong. It gave the binder about 12 h; 16 h covered 1,061 of 1,640 jobs.
- **Exits:**
  - Binder: 1,061 lines with 1,061 unique keys, all in jobs.txt, no duplicates. **ok 1,020, wall 41.**

    | Arm | ok | wall |
    |---|---|---|
    | shadow | 39 | 1 |
    | b | 249 | 7 |
    | p | 242 | 13 |
    | bseen | 248 | 7 |
    | pseen | 242 | 13 |

    - Every ok line has its result file.
    - `w2n_exit_labels.py OUT "2026-12-16 12:50"` (host local time) labels all 41 non-ok exits wall (`exits_labels.txt` 9e2970c7…).
      It was written into OUT after `SHA256SUMS`.
  - gp2 U: 400 job lines cover the 400 jobs exactly, all exit 0.
    - `exits.txt` has 402 lines. The 2 extra lines are the workers' `WORKER DONE <pid> <time>` end markers, not jobs.
- **Counting order.**
  - `SHA256SUMS` went to the coordinating session unread, at 04:40:01Z, together with `exits.txt` and `driver_stamps.txt`:
    - OUT: 4,166 entries, own sha256 b88f73ca…; `exits.txt` 066ef873…; `driver_stamps.txt` 1e94cb7a….
    - GDIR/runs: 1,203 entries, f59da542…; `exits.txt` be6e683c….
  - The coordinating session counted first. `sha256sum -c` gave rc 0 for both. Its GO went out at 04:40:55.8Z.
  - Strand 72's first read-out file is `exits_labels.txt`, at 04:41:09Z. The last is `pair.json`, at 04:41:50Z.
  - **Correction on the record:** the coordinating session first gave its check window as "04:40–04:43Z". That was an estimate, and
    its end lay in the future. The real window, from its tool-call log, is 04:40:22Z–04:40:55.8Z. The order GO → reading is
    correct.
  - Strand 72 sent the shas of every output before writing any reading:
    - `score.json` 9645a5b1…;
    - `pair.json` 3ff54844…;
    - `solvestats.json` b1cf33f2…;
    - `shadow.json` bf46c29c….
  - **The coordinating session recounted independently (§4.6).**
    - It checked all hashes as equal.
    - The scorer, the stage-2 driver and the exit-label script are unchanged since 4f9adee9: git diff empty, clean tree.
    - Its own code read the raw run files. Task names came from jobs.txt. Only score_portfolio's frozen gval/CENSOR was reused for
      G.
    - Every number equals `score.json`, and the pin check was repeated.
  - Only then was the class file unsealed (04:44:01Z, sha256 checked against the seal).

## Validity (amendment 3, §4.3)

- **(a) The solve fix in every arm** (`w2n_stage2.py solvestats OUT GDIR`, `bad_total` 0):

  | Arm | ok runs | solve calls | early_false (runs) | rewaits | runs with timeouts |
  |---|---|---|---|---|---|
  | shadow | 39 | 45,179 | 0 | 0 | 0 |
  | b | 249 | 293,818 | 0 | 0 | 0 |
  | p | 242 | 295,970 | 0 | 0 | 0 |
  | bseen | 248 | 286,612 | 1 (1) | 1 | 0 |
  | pseen | 242 | 289,584 | 0 | 0 | 0 |
  | G | 400 | 100,030,724 | 141 (99) | 141 | 0 |

  - The fix absorbed 142 early returns, 141 of them in gp2 U. No run hit a real timeout.
    - *Correction, 2026-12-17, at the coordinating session's request:* this means that no solver call hit a real timeout (the fix's
      `runs_timeouts` counter is 0 in every arm). It does not concern the 41 job-level wall stops, which are counted above under Exits.
  - All 400 G `solve.json` files name one `clingo_object_package` (the gp2 code's `clingo_copy/clingo_object`):
    - `notation_fixsolve_sha256` cbfa5582… on all 400;
    - `gp2_arms_d1_sha256` 76ac5a72… on all 400.
- **(b) F3** (`w2n_stage2.py shadow OUT`): violations p1 0, p2 0, p3 0.
  - 39 runs of 40 planned. The missing run is (z2b_myrtle, 0), a wall exit.
  - P's own files carry 0 violations too.

## The falsifiers (`w2n_score.py`, field `sets[0].stage2`)

| | B | P | G |
|---|---|---|---|
| Coverage (task median < 15,100) | 29 | 31 | 21 |
| Pairs solved (of 400) | 193 | 203 | 214 |
| Result files (of 400) | 249 | 242 | 400 |
| Median wall per run | 5.2 s | 4.9 s | — |

| Falsifier | Rule | Value | Holds? |
|---|---|---|---|
| F1-Cov | C(P) ≤ C(B) | 31 vs 29 | no |
| F1-Eff | sign p > 0.05 or median P/B > 0.9 on co-covered tasks | 29 co-covered, P<B 22, P>B 1, p = 2.86·10⁻⁶, ratio 0.9162 | **yes** (ratio clause) |
| F2 | harm > 3 | 1 (z2b_iris) | no |
| F4 | median wall P > 2 × B | 4.9 s vs 5.2 s | no |

- **Readings (§4):**
  - Exactly one of F1-Cov and F1-Eff holds, so **that sub-claim, H-Eff, fails**.
  - H-Cov is not falsified, and "not falsified" is not "confirmed".
  - F2 and F4 are read on their own: neither holds.
- **Against gp2 U (reported only):**
  - B: 15 co-covered, below G on 4, median ratio 1.495, Z2 18.
  - P: 15 co-covered, below G on 5, median ratio 1.462, Z2 21.
- **Skipped share in P:** p1 0.4159, p2 0.0806, p3 0.0007. The median eval count of unsolved P runs at their stop is 15,000.
- **The scorer's `stage1_gate` line** printed `passed: false`. That is the stage 1 gate over sets; it is not a stage 2 verdict.
- **Missing result files in `score.json`:** B 151, P 158, G 0.
  - B: 144 not launched plus 7 wall. P: 145 not launched plus 13 wall.
  - **Correction:** strand 72's read-out message to the coordinating session said 154 and 163. That was a miscount, and the
    coordinating session caught it. The file and both recounts give 151 and 158.

## The pair B-seen / P-seen (§2 a, reported, not a verdict)

- **M1:** 206 rows apply, 206 hold, 0 exceptions. `valid` is true.
- Coverage B-seen 27, P-seen 28, G 21; 27 co-covered.
- P-seen is above B-seen on 0 tasks, and harm is 0.
- Median ratio 0.8956; sign p = 2.38·10⁻⁷.
- Pairs solved: B-seen 189, P-seen 193.
- Against G: B-seen 14 / 4 / 1.478, Z2 17; P-seen 15 / 6 / 1.462, Z2 19.
- The stage2-shaped field of the pair is all false. Under §2 (a) that describes the pair; it cannot falsify or rescue H.

## Descriptive items per class (after unsealing)

`w2n_stage2_classes.py SCORE CLASSES OUT GDIR OUT/classes.json` was written after the recount and decides nothing. Medians are those
of `score.json`; a missing file is CENSOR.

| Class | Tasks | Coverage B / P / G | Pairs solved B / P / G | Co-covered | P<B / P>B | Median P/B | Skipped p1 / p2 / p3 |
|---|---|---|---|---|---|---|---|
| 1 | 4 | 4 / 4 / 1 | 26 / 26 / 10 | 4 | 2 / 0 | 0.960 | 0.201 / 0.000 / 0.000 |
| 2 | 4 | 4 / 4 / 3 | 26 / 26 / 27 | 4 | 4 / 0 | 0.873 | 0.087 / 0.016 / 0.000 |
| 3 | 4 | 4 / 4 / 0 | 25 / 25 / 9 | 4 | 3 / 0 | 0.875 | 0.048 / 0.173 / 0.006 |
| 4 | 4 | 1 / 1 / 0 | 5 / 5 / 4 | 1 | 1 / 0 | 0.922 | 0.320 / 0.107 / 0.000 |
| 5 | 4 | 4 / 4 / 2 | 25 / 25 / 18 | 4 | 1 / 1 | 1.000 | 0.107 / 0.061 / 0.007 |
| 6 | 4 | 4 / 4 / 4 | 25 / 25 / 40 | 4 | 4 / 0 | 0.800 | 0.129 / 0.061 / 0.000 |
| free | 16 | 8 / 10 / 11 | 61 / 71 / 106 | 8 | 7 / 0 | 0.884 | 0.513 / 0.059 / 0.001 |

- The class feature sets, as the class file states them:
  - 1: positive_only;
  - 2: negated_input;
  - 3: helper, negated_helper;
  - 4: helper, negated_helper, negated_input, nested_negation;
  - 5: positive_only, recursion, union;
  - 6: inequality, positive_only;
  - free: mixed.
- P's 2 extra covered tasks are both in the free class: z2b_acorn (positive_only, union) and z2b_lupin (positive_only,
  two_answers). B covers no task that P does not.
  - On z2b_acorn, B has 2 wall exits (seeds 2 and 5) that P does not have. Together with the unlaunched seeds 7–9, that gives B 5
    CENSOR values of 10, and P 3.
  - On z2b_lupin, both arms miss the same seeds 6–9.
- The harm task z2b_iris has task medians B 114.5 and P 216.0. Both arms cover it.
- Class 4, nested negation, is covered by one task in each binder arm and by none in G.
- The only harm task, z2b_iris, is in class 5.
- `classes.json` sha256 09d7d61c….
- **Same as B:** on the 240 (task, seed) pairs where both B and P have a result file, P accepted the same clauses as B on 200 (0.833)
  and returned the same program on 223.
- The columns sum to the totals of `score.json`:
  - coverage 29 / 31 / 21;
  - pairs solved 193 / 203 / 214;
  - P<B 22, P>B 1;
  - result files B 249, P 242.

## Limits

- **Unequal seeds.** The binder arms have seeds 0–5 complete, seed 6 partial and seeds 7–9 missing, so about 6–7 seeds per task.
  The missing seeds count as CENSOR. G has all 10.
  - What this does to the ratio 0.9162 and to the comparison with G is unknown (**Hypothese**).
  - The frozen reading is not reinterpreted. F1-Eff holds as frozen.
- **Narrow margin.** The ratio clause is crossed by 0.016. The sign clause is far from its bound. The result is reported as it is.
- **One blind set** (amendment 3, §5). A failure of H-Eff here is a failure on this set under these conditions, not a law.
- **gp2 U's 4 GB cap is not the binder's 8 GB cap**, as in every earlier comparison with gp2 U.
- **The fix is a correction of the evaluator in every arm.** Stage 1's stored arms did not have it. Amendment 2 showed that on
  seeds 0–4 this changed no task median there.

## Files

- Outside the repository (research host):
  - OUT: `score.json`, `pair.json`, `solvestats.json`, `shadow.json`, `exits_labels.txt`, `classes.json`, `SHA256SUMS`;
  - GDIR/runs: `SHA256SUMS`.
- In the repository: `research/symbolic_regression/binder_g/w2n_stage2_classes.py` (new, descriptive only). Everything else that
  ran is pinned at 4f9adee9.
