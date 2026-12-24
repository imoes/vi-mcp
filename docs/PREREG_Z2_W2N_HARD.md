# PREREG_Z2_W2N_HARD: H-Eff on a hard stratum, on a new blind set

**Status: FREEZE CANDIDATE, revision 4, 2026-12-22 (date -u).** Author: strand 72. Written for the coordinating session, which rereads
it before the freeze, and for the user, who decided on the freeze and on opening a new blind set (§0).
- **This text binds from the commit that adds `docs/PREREG_Z2_W2N_HARD.sha256`.** That file names this file's sha256 and the sha256 of
  every script the run uses. This text is not edited in the freeze commit. Before that commit it binds nothing and nothing runs.
- No run starts before the new blind set is written, frozen and sealed (§3).
- **Revision 5 (2026-12-22)** makes the one fix the coordinating session required in its reread of revision 4 (§3): the new set
  `blind_z2h` is written by a new author with a new generator, from the pinned brief docs/Z2H_AUTHOR_BRIEF.md, by the route
  docs/Z2H_CODEX_RUNBOOK.md. §9 item 4 names that route.
- **Revision 4 (2026-12-22)** writes the user's decision of 2026-12-22 (§0) and N = 390 (§2.3) into the text. It fixes the set size at
  60 (§3), adds one path rule to the resume rule (§4.4), and turns §9 into the state at the freeze. The file is renamed from
  `PREREG_Z2_W2N_HARD_draft.md`; the docstrings of `w2n_hard.py` and `w2n_stage3_budget.py` still name the old file. They are left
  unchanged so that both scripts keep the sha256 of the smoke test (§9).
- **Revision 3 (2026-12-17)** adds the driver `w2n_hard.py` with its resume rule and smoke tests (§4.4, §9).
- **Revision 2 (2026-12-17)** makes the four changes the coordinating session required in its review of 985c77c8:
  1. pool comparability (§2.1);
  2. five seeds for N, as for classification (§2.2);
  3. coverage loss inside the stratum, C6 (§5);
  4. the P := B check in both membership paths (§9).
  It also adds the sizing wording (§3). Both scripts of §9 are now written.
- Every number below comes from spent data (blind_z2b, stage 2). Numbers marked *Schätzung* are projections, not measurements.

## 0. Decision and basis

- **The user, 2026-12-17, relayed by the coordinating session (read 11:21:15Z):** a preregistration *draft* for H-Eff on a hard
  stratum is approved. Draft only: no run, no new blind set.
- **The user, 2026-12-22, relayed by the coordinating session (decision before the date -u stamp 10:33:39Z):** yes to
  freezing this preregistration, with threshold N = 390, 60 new tasks and about 23.5 h CPU (§4.5, *Schätzung*). The condition is the
  coordinating session's reread of this text. The new blind set is written, frozen and sealed as in §3.
- **Basis:**
  - docs/RESULT_Z2_W2N_STAGE2.md (c6a46f72, correction 3a469373): H-Eff failed narrowly, median P/B 0.9162 > 0.9, sign p 2.86·10⁻⁶.
  - docs/NOTE_Z2_W2N_STAGE2_SKIPS.md (cd2a64e7, exploratory, post hoc). Each skip saves exactly one evaluation: the median
    (P.evals + P.skipped)/B.evals over the 192 co-solved pairs is 1.0. By B.evals tercile:

    | Tercile | B.evals | Skip fraction | P/B |
    |---|---|---|---|
    | 1 | 3–117 | 0.024 | 1.000 |
    | 2 | 118–791 | 0.106 | 0.948 |
    | 3 | 862–14,324 | 0.174 | 0.833 |

  - The VI status object status:z2 (2026-12-17 04:53Z) records the same.
- **What this draft does with that basis.** The note's pattern is post hoc and was seen on the set it is drawn from. This draft turns it
  into one prospective claim, tested on a set nobody has seen, with the stratum fixed before that set exists.

## 1. Hypothesis

**H-Eff-hard.** On tasks that are hard for B, P needs fewer evaluations than B:
- **Hard** means a classification value of B of at least **N** evaluations (§2). N is fixed from development data before any new blind
  set is opened.
- **Fewer** means the same two clauses as the frozen F1-Eff (PREREG_Z2_W2N, revision 2): on the stratum tasks both arms cover, the exact
  one-sided sign test of "P below B" (ties dropped) gives p ≤ 0.05, **and** the median ratio P/B is ≤ 0.9.
- The bound 0.9 is kept from the frozen preregistration on purpose. Moving it after seeing 0.9162 would move the goalposts.

**Reported beside it, not tested:** the all-task ratio, i.e. the frozen F1-Eff numbers (sign test, median P/B, faster : slower) over
all tasks both arms cover, computed by the frozen `w2n_score.py` exactly as in stage 2. No outcome of it changes the verdict on
H-Eff-hard.

## 2. The stratum: how N is chosen and frozen

**2.1 Development pool.** Only spent sets, whose results are already known, and only B runs made exactly like the planned B arm.
- **g8e, g8h and blind_z2:** the fixed B reruns `repro_b` of amendment 2 (docs/RESULT_Z2_W2N_BP_FIX.md, 5a07619e), seeds 0–4.
- **blind_z2b:** stage 2, arm b, seeds 0–4.
- **Not in the pool: the stage 1 "Stored B" runs.** They come from `binder_g2.py` (de646b44…) without the solver fix. The stored
  evaluation counts are therefore from another implementation.
  - Amendment 2 reproduced them with the fix on seeds 0–4 (587 of 587 rows with both files). But the fixed reruns are the files
    actually made like the planned arm, so the pool uses those.
- **Comparability is checked per file, not assumed (review point 1).** `w2n_hard_n.py` refuses to compute N unless every pool result
  file has:
  - budget 15,000, window `evals`, look 100;
  - its own seed and task;
  - a `solve.json` with binder sha256 b58b09c6… (`binder_g2_w2n_window.py`, as pinned in amendment 3) and fix sha256 cbfa5582…
    (`notation_fixsolve.py`).
  - Run with `--check-only` on 2026-12-17, before the date -u stamp 11:31:20Z: 1,564 files read and 0 refused. All 160 pool tasks have 5 launched seeds,
    and none was left out.
  - 19 launched jobs have no result file (13 in repro_b, 6 in stage 2 b: memory kills and wall stops). They count CENSOR, as in the
    frozen rules.
  - B covers 127 tasks: 97 of the 120 repro_b tasks and 30 of the 40 blind_z2b tasks. The author knows these counts from the check;
    N itself was not shown (§2.3).

**2.2 Rule.** At task level, the unit of the test:
1. The B task value of each pool task is the median of its B evaluations over **seeds 0–4**. An unsolved run, or a launched run
   without a result, counts CENSOR 15,100.
   - **Five seeds, the same count as the classification (review point 2).** Classification uses the median of five seeds (§2.4). A
     median over seven to ten seeds would have a narrower spread, and N would sit on a different scale from the values it is
     compared with.
   - A pool task with fewer than five launched seeds would be left out and listed. None was.
2. Take the tasks whose B task value is below CENSOR (B covers them).
3. **N is the smallest B task value in the top third** of these m tasks, sorted ascending: the value at position m − ⌊m/3⌋ + 1
   (1-based). Ties at the boundary go into the stratum.

**Why this rule and not another.**
- The note's mechanism (§3 of the note, a *Hypothese*: p1 and p2 are learned from failures, so short runs have few constraints to
  apply) predicts the effect grows with run length. It names no threshold.
- The top third is the coarsest cut that matches the evidence: tercile 3 is where the effect shows. A finer search for the "best" N
  would tune N to known results.
- It is a fixed rule written down before the number is computed. The number it gives on the pool is not known to the author of this
  draft at the time of writing.
- With 127 covered pool tasks, the rule puts the value at position 127 − 42 + 1 = 86, so 42 pool tasks or more lie in the stratum (ties
  included). That is a count, not N.

**2.3 Freezing N.**
1. `w2n_hard_n.py` reads only the pool files, applies 2.1–2.2, and writes N with every pool task value and the sha256 of every file it
   read.
   - Run on 2026-12-17 into `n_output.json`, finished before the date -u stamp 11:31:20Z (sha256 3d186f43…).
   - The author did not open that file before the user's yes. The script prints only "written".
   - Full sha256 of `n_output.json`: 3d186f43f7a5c7f66f477f8eddaa9aa6cd8d31913fb5c13864cb29af56339231, unchanged after the data
     directory moved on 2026-12-21 (checked 2026-12-21T10:17Z and 2026-12-22).
2. The coordinating session read N first and recounted it independently, with its own code: the coordinator of 2026-12-17 found the
   same N. The coordinating session of 2026-12-22 relayed the same number with the user's decision.
3. **N = 390 evaluations.** The author read this value from `n_output.json` (key `N`) on 2026-12-22, after the user's yes, only to write
   it here; it equals the relayed number. The script's sha256 is in the freeze's sha file. N is never recomputed after the new set
   exists.

**2.4 Classification on separate seeds (control against regression to the mean).**
- If a task were classified by the same B runs that enter the ratio, tasks with unluckily long B runs would fall into the stratum,
  and P/B there would drop below 1 even if P did nothing. The selection would produce part of the effect.
- Therefore B runs on **classification seeds 10–14**, which are used for nothing but stratum membership. The classification value is
  the median of B over seeds 10–14 (unsolved = CENSOR). A task is in the stratum when that value is ≥ N, CENSOR included.
- The test uses **seeds 0–9** for B and P. Their noise is independent of the classification seeds, so B and P on seeds 0–9 regress
  alike, and the ratio is not biased by the selection.
- Control C1 (§5) measures how large the regression would have been.

## 3. The new blind set

- **The set is `blind_z2h`. A new author writes a new generator** (reading (a) of the coordinating session's review of revision 4):
  - The author is a fresh Codex CLI run, by docs/Z2H_CODEX_RUNBOOK.md (a copy of the blind_z2b route with the same isolation, egress
    relay, pinned model and sealing), followed by two fresh strict reviews.
  - The author's only input is **docs/Z2H_AUTHOR_BRIEF.md**. The author writes its own `gen_tasks.py`; blind_z2b's generator is not
    used, and nobody on the analysis side chooses grammar parameters.
  - *Correction in revision 5:* revision 4 said "by the recipe of docs/Z2B_AUTHOR_BRIEF.md, with the generator unchanged". That brief
    fixes 40 tasks and a 35,000-world cap, so it cannot produce 60 tasks, and "generator unchanged" had two readings. Both are replaced
    by the two points above.
- **Z2H_AUTHOR_BRIEF.md is Z2B_AUTHOR_BRIEF.md with only these changes** (16 lines; `git diff --no-index` of the two files):
  - the set name: `blind_z2b` → `blind_z2h` (title, and the class file name in §1 and §5);
  - the task count: 40 → 60 (title, opening paragraph, §1, §2 twice, §6);
  - the world cap: fewer than 35,000 → fewer than **52,500** verification worlds over all tasks (§4.5, §6). The cap is scaled
    linearly, so the bound on the mean verification domain per task stays 875 worlds, as for blind_z2b;
  - **beyond the coordinating session's list, because the brief would otherwise contradict itself:** the split of the 60 tasks.
    Blind_z2b's 40 were six pure classes × 4 = 24 plus 16 free. Scaled by the same factor 1.5: six pure classes × **6** = 36 plus
    **24** free (§4.2, §4.3 twice, acceptance in §4.5). The cap on ternary inputs is scaled the same way, from at most 4 to at most
    **6** tasks (§4.5, §6). Unchanged are the per-task gates (sizes, 64–4,096 worlds per task, answer share 0.30–0.88) and "use at
    least four of the features in §5", which is a variety floor, not a task count.
  - The sha256 of Z2H_AUTHOR_BRIEF.md is in the freeze's sha file, and `run_codex.sh` refuses any other brief.
- **The 23.5 h CPU of §4.5** is a *Schätzung* for 60 tasks: 1,560 jobs at stage 2's mean cost per job and utilisation. It does not use
  the world cap directly. The linear cap keeps the mean verification domain per task at blind_z2b's bound, so the per-job cost
  assumption is the same one as for blind_z2b. A harder or easier set still changes it (§4.5).
- **Size: 60 tasks**, decided by the user on 2026-12-22 (§0).
  - Sizing only, post hoc on blind_z2b, seeds as run (`w2n_stage3_budget.py OUT 40 10 5 5 862`): 30 tasks co-covered, 11 of them
    with a B task median ≥ 862, P below B on all 11, median ratio 0.835. (The frozen scorer counts the unlaunched seeds 7–9 as CENSOR
    and finds 29 co-covered tasks; this sizing leaves them out.) These 11 are classified in-sample, on the same runs, so they carry
    exactly the bias §2.4 removes.
  - The 11 of 30 is in-sample. The size of the stratum follows mainly from the rule: the top third fixes about a third of the covered
    pool tasks by construction.
    - B covered 127 of 160 pool tasks (0.79), so 60 tasks × about 0.75 covered × about 1/3 gives about 15 stratum tasks
      (*Schätzung*). Scaling the in-sample 11 of 40 gives 16, which agrees.
    - Not every stratum task is covered by both arms on the test seeds, so n_S can be smaller.
    - At 40 tasks the stratum would hold about 10–11 (*Schätzung*), right at the floor of §5. That is why 60 is recommended.
  - With 11 tasks the sign test needs at least 9 of 11 below B (p 0.033); with 16 it needs 12 of 16 (p 0.038). Exact binomial,
    one-sided, no ties.
- **The author learns nothing of N, the stratum or this hypothesis** beyond the existing brief. A brief that asked for "hard" tasks
  would let the author shape the stratum.
- **Frozen and sealed** by the coordinating session as with blind_z2b (docs/Z2B_FREEZE.md): task file sha256, class file sealed.
  Strand 72 reads neither the class file nor the generation README before the result is counted.
- **Opened only with the user's yes**, after this preregistration is frozen.

## 4. Arms, seeds and the budget the deadline cannot cut

**4.1 Arms.** As frozen in amendment 3, with the solver fix in every arm:
- **B** and **P** through `w2n_fix_launch.py` and `binder_g2_w2n_window.py` with `--window evals --look 100`;
- **G** (gp2 U) through `w2n_fix_gp2.py`, reported, not tested;
- **the F3 shadow sample:** one run per task at seed 0.
- **Dropped: the pair B-seen/P-seen.** It was reported twice (window test, stage 2: M1 206 of 206 rows) and never a falsifier. It
  doubled the binder work in stage 2. It is not needed for H-Eff-hard.

**4.2 Equal seeds per arm.**
- B, P and G all run seeds 0–9 on every task. B also runs the classification seeds 10–14.
- In stage 2 the binder arms ended with seeds 0–5 plus a partial seed 6, while G had 10. That cannot recur here, for two reasons:
  - there is no deadline (4.4);
  - the job order interleaves the arms (4.3).

**4.3 Order.**
1. The shadow runs (seed 0, every task).
2. Seeds 0–9, seed-major, then task, with **b and p adjacent** for each (task, seed). So at any moment the two arms differ by at most
   one job.
3. The classification runs: arm b, seeds 10–14, seed-major, then task.

**4.4 No deadline.**
- The binder driver and the gp2 workers have no deadline and no cutoff. The run ends when the job list is done.
- What bounds it is the frozen per-job limits: 3,600 s wall per binder job; gp2's cap of 14,400 s. A job that hits its limit counts
  CENSOR, as before.
- **gp2 U runs with the cutoff 2099-12-31T00:00**, which is never reached. The frozen worker then caps every job at 14,400 s, and there
  is no deadline. The worker script itself is unchanged.
- **If the host must stop** (reboot, or the user stops it). The rule is implemented in `w2n_hard.py run`, which applies it every time
  it starts:
  - `w2n_hard.py run` refuses to start while any `w2n_fix_launch.py` process for the output directory is alive. A stopped driver's
    jobs can outlive it.
  - A job with an exit line is never launched again, whatever its label (ok, wall, memory, sig9, …), exactly as in stage 2.
  - A job that was launched but has no exit line:
    - if its result file parses, it had finished when the driver stopped. It gets the exit line "ok" and is listed as "recovered";
    - otherwise it is launched once more, from the start. It is listed as "relaunch", and its old log is kept as `.log.stop1`;
    - a job without an exit line after two launches is not launched again. It gets the exit line "stopped-twice" and counts CENSOR.
  - Every start writes these lists into `driver_stamps.txt`. `w2n_hard.py plan` shows them without launching anything.
  - **A deliberate stop ends the driver first, then its jobs.** A job killed while its driver still runs gets an exit label (sig9)
    and counts CENSOR like any other failed job. The smoke test met this case (§9).
  - **gp2:** `w2n_hard.py gp2resume` releases the claim of every job that has neither a result file nor a terminal exit line.
    Terminal means an exit=0 line, two lines not both 137, or three lines. The worker then reruns such a job from the start, with its
    full retry sequence. This can give a job interrupted after two memory kills more tries than the frozen sequence; such jobs are
    listed in `resume_stamps.txt`.
  - Nothing reads a result before the end, so a resume cannot be steered by results.
  - **One spelling of the output path (revision 4).** The aliveness check matches the output directory as a string in each process's
    command line. Since 2026-12-21 the data directory is reached through a symbolic link as well as by its real path, and a launcher
    started under one spelling is not seen under the other. Every start of `w2n_hard.py run`, `plan` and `gp2resume`, and every gp2
    worker, therefore gives the output directory as its real path (`realpath`), never through the link. `driver_stamps.txt` does not
    record the path. So the author appends each start command line, with its date -u stamp, to `starts.txt` in the output directory
    before running it, and a deviation is visible there.

**4.5 Size, measured on stage 2** (`w2n_stage3_budget.py`, over the stage 2 binder run; one job = one line of `exits.txt`; an ok job
costs its recorded `seconds`, a wall job 3,600 s):

| Arm (stage 2) | Jobs | of which wall | Mean s/job | Median s/job | Sum (h) |
|---|---|---|---|---|---|
| b | 256 | 7 | 224.0 | 5.4 | 15.93 |
| p | 255 | 13 | 339.7 | 6.5 | 24.06 |
| bseen | 255 | 7 | 202.4 | 5.4 | 14.34 |
| pseen | 255 | 13 | 342.4 | 5.3 | 24.25 |
| shadow | 40 | 1 | 196.8 | 7.8 | 2.19 |

- **Throughput.** The driver ran 2026-12-16T11:52:05Z to 2026-12-17T04:12:53Z, 16.35 h, and launched 1,061 jobs.
  - That is **1,038 jobs per 16 h**. The status object's "1,061 jobs per 16 h" rounds the span to 16 h; corrected here.
  - The job seconds sum to 80.77 h against 81.73 worker-hours (5 workers): utilisation 0.988.
- **P costs more seconds per job than B** (mean 340 s against 224 s), although its median is close. *Hypothese:* the budget counts
  only evaluated candidates, so a P run that does not solve sees more candidates before it stops. The note found 428,862 of 809,167
  skips in unsolved P runs.
- **The projection for this design**, at stage 2's mean cost per job and utilisation (*Schätzung*: a harder or easier set changes it):

  | Tasks | Jobs (shadow + b test + p test + b class) | Expected wall, 5 workers | Worst case, every job at 3,600 s |
  |---|---|---|---|
  | 40 | 40 + 400 + 400 + 200 = 1,040 | 15.6 h | 208 h |
  | 60 | 60 + 600 + 600 + 300 = 1,560 | 23.5 h | 312 h |

- **gp2 U** (*Schätzung*): in stage 2, 400 jobs took 11:52:53Z to 01:03:23Z, about 13.2 h, with 2 workers. 600 jobs would take about
  20 h.

**4.6 Host limits, as in amendment 3.**
- 5 binder workers and 2 gp2 workers: 7 heavy processes, within the 8 allowed.
- MemoryMax 8G per job, so memory caps sum to at most 56 GB. OMP_NUM_THREADS 1.
- Start only with MemAvailable ≥ 16 GB and load < 28. The driver checks this before every job.

## 5. Falsifiers, test, α and controls

**Values.** As frozen:
- the pair value is evaluations if solved, else CENSOR 15,100, and a missing run is CENSOR;
- the task value is the median over seeds 0–9;
- G uses `score_portfolio.gval`.

**Primary test (one, so no multiplicity correction).**
- Let S be the stratum tasks (§2.4) that both B and P cover on seeds 0–9 (both task values below CENSOR). n_S is their number.
- **F1-Hard:** on S, the exact one-sided sign test of "P below B" (ties dropped) gives p > 0.05, **or** the median of P/B over S is
  above 0.9. If F1-Hard holds, H-Eff-hard fails.
- α = 0.05, one-sided.

**A named third state: undecided.**
- If n_S < 10, there is no verdict on H-Eff-hard. The numbers are reported, and the state is called "undecided (stratum too small)".
- It is neither a pass nor a failure. The floor of 10 is a judgment, not a computed power: at 10 tasks the sign test already needs 9
  of 10 (p 0.011), and at 9 it needs 8 of 9 (p 0.020), so one or two tasks would decide the verdict.

**Unchanged from stage 2, over all tasks:**
- **F2:** harm on more than 3 tasks, a lost coverage included. "Cutting is harmless" fails.
- **F3:** a soundness violation in the shadow sample. A bug, and the result is void.
- **F4:** P's median wall time per run is more than 2 × B's. The claim is then limited to "fewer evaluations".
- **Validity:** the solve counters (`solvestats`) must give `bad_total` 0 in every arm, G included; otherwise there is no reading until
  the coordinating session rules.

**Controls, reported, none a falsifier.**
- **C1, size of the selection effect:** the median over S of B(seeds 0–9) / B(seeds 10–14). Below 1, it shows how much a stratum
  chosen on the test seeds would have flattered P. It does not touch the primary test, which uses seeds 0–9 for both arms.
- **C2, in-sample stratification:** the same test with membership from B on seeds 0–9. A gap between C2 and the primary test shows the
  bias that §2.4 removes.
- **C3, the mechanism:** on the co-solved pairs in S, the median (P.evals + P.skipped)/B.evals and the share of pairs with the same
  accepted clauses. In stage 2 these were 1.0 and 185 of 192. A clear deviation would mean the skips do something other than saving
  one evaluation each, and it is reported.
- **C4, the all-task ratio** (§1).
- **C5, the stratum's share of all skips** on seeds 0–9, against the 8.9 % of stage 2 in co-solved pairs.
- **C6, coverage loss inside the stratum (review point 3).** S keeps only tasks both arms cover, so a stratum task that P loses would
  drop out of the test unseen. Otherwise only F2 would see it, and only over all tasks. C6 reports, among all stratum tasks (class
  value ≥ N):
  - the tasks B covers on seeds 0–9 and P does not;
  - the reverse;
  - both as lists. This is the same for the C2 membership.

**Readings.**
- F3 holds: the result is void.
- Otherwise:
  - undecided: reported as such;
  - F1-Hard false: H-Eff-hard is not falsified on this set;
  - F1-Hard true: H-Eff-hard fails.
- **Every reading of F1-Hard names C6 next to it.** A pass with one or more stratum tasks that B covers and P loses is reported as
  "not falsified, with k lost stratum tasks", never as a plain pass.
- F2 and F4 are read independently.

## 6. Stage 2 is not judged again

- **The cut at 862 is post hoc.** So is every stratum number drawn from blind_z2b, including the sizing in §3. They are used only to size
  the new set and are **never** used to judge stage 2.
- **The stage 2 verdict stands as frozen:** H-Eff failed (F1-Eff true through the ratio clause), H-Cov not falsified, F2 and F4 false,
  F3 clean.
- **Whatever this preregistration finds is a claim about a hard stratum on a new set.** It does not revise the stage 2 result, and the
  result note will say so.

## 7. Counting order (as in amendment 3 §4)

1. When the binder driver and the gp2 workers are done, `SHA256SUMS` over the output directories, together with `exits.txt` and
   `driver_stamps.txt`, go to the coordinating session **unread**. It counts first; strand 72 reads only after its GO.
2. Exit labels, then validity (solvestats, F3), then the frozen `w2n_score.py` over all tasks (F2, F4, C4), then the stratum test
   (F1-Hard, C1–C3, C5, C6) with the frozen N: `w2n_hard_score.py TASKS_PY OUT/b OUT/p OUT/b N 0-9 10-14 OUT/hard.json`.
3. The coordinating session recounts independently. Then the class file is unsealed for the descriptive items.
4. The result note goes to the user through the coordinating session. Nothing is pushed without the user.

## 8. Primary sources read for the design

| Source | Read | What it gives this design |
|---|---|---|
| Cropper & Morel, *Learning programs by learning from failures* (Popper), arXiv:2005.02259 | Abstract and §§1–3.5.2 verbatim (arxiv.org/html/2005.02259v3); §5 only through a summary | Constraints come from failed hypotheses. §3.3: "the hypothesis space is huge for non-trivial inputs", so the gain is argued from large spaces. The gain is not split by problem size, hence no threshold to borrow |
| Cropper & Hocquette, *Learning logic programs by discovering where not to search* (Disco), arXiv:2202.09806 | Abstract, text to §5.3, Tables 2 and 4 verbatim (arxiv.org/html/2202.09806v2); Table 6 and the appendix only through a summary | Table 2: the gain is 0 % on tasks solved in 1–2 s and large on long ones. The Table 6 summary shows it growing with rule size on one task. This is the basis for a stratum by search length rather than a lower ratio bound |
| Odena et al., *BUSTLE*, arXiv:2007.14381 | Abstract and text to the start of §4 verbatim; the Figure 3 discussion only through a summary | Reports candidates and wall time apart. The reason F4 stays beside the evaluation count |
| Barke, Peleg & Polikarpova, *Probe* (OOPSLA 2020), arXiv:2010.08663 | Abstract and §§1–3.3 verbatim; §6 only through a summary | No pruning ablation, no binning by size. It gives the design nothing beyond reporting conventions |
| Alur, Radhakrishna & Udupa, *EUSolver* (TACAS 2017) | **Not read** (the PDF text did not extract; the publisher page needs a login) | Nothing here rests on it |

- **The regression-to-the-mean argument in §2.4 cites no source.** It rests on its own arithmetic: selection on a noisy B value
  biases B/P on the same runs. No methods text was read for it in this round.
- No source was read anew for this draft. The reading status is the note's (cd2a64e7).

## 9. State at the freeze (revision 4; before revision 4: "Open before a freeze")

Items 1–3 and 5 are closed. Item 4 is open, and no run starts before it is closed.

1. **`w2n_hard_n.py`: written** (draft revision 2).
   - Checked on a synthetic pool. Six tasks with known values gave the expected N. A task with four seeds was left out, and a run
     without a result counted CENSOR. A file with the wrong budget made the script refuse.
   - Run on the real pool (§2.1, §2.3); N is in `n_output.json`. The author did not read it before the user's yes.
   - Closed: the coordinating session read and recounted N on 2026-12-17. N = 390 (§2.3).
2. **`w2n_hard_score.py`: written.** It covers F1-Hard, the undecided state, and C1–C3, C5 and C6, for both memberships. It imports
   the frozen `w2n_score` rules (CENSOR, bval, load, sign_p, EFF_P, EFF_RATIO) and changes none. It refuses overlapping test and
   classification seeds.
   - **P := B check on spent sets (review point 4), 2026-12-17, before the date -u stamp 11:31:20Z.** P_DIR = B_DIR, so P is B.
     - **blind_z2b** (stage 2 arm b): test seeds 0–4, classification seed 5, at N = 100, 862 and 3,000.
     - **blind_z2** (repro_b): test seeds 0–2, classification seeds 3 and 4, at N = 862.
   - **Result, in both the primary path (classification seeds) and the C2 path (test seeds), in every run:**
     - 0 tasks with P below B and 0 above, median ratio 1.0, sign p 1.0;
     - C6 empty;
     - C3 seen/B 1.0 with equal accepted clauses on every pair;
     - the undecided state fired where n_S < 10 (z2b at N = 3,000: n_S 7 and 6; blind_z2: n_S 7).
   - No effect, as required.
   - Outputs: `pb_check/`, listed in `w2n_hard_draft/SHA256SUMS` (correction in revision 4: earlier text said "with SHA256SUMS", but
     the list is in the parent directory). The thresholds are placeholders for plumbing only; 862 is not N.
   - Closed: the coordinating session checked the scripts and the smoke results with its own code on 2026-12-17 and accepted
     revision 3.
3. **Driver: written, `w2n_hard.py`** (draft revision 3). It covers no deadline, the order of §4.3, the classification seeds and the
   resume rule of §4.4.
   - It changes no frozen file. It reuses `w2n_window_fix.gate`, `w2n_stage2.ARGS`, `shadow`, `solvestats` and `gp2prep`, with the
     set and task file set from the environment.
   - Each job runs the same command line, with the same limits, as in stage 2.
   - **Smoke test on blind_z2b (spent), 2026-12-17, 11:36:03Z–11:38:12Z (driver stamps):**
     - `jobs` on all 40 tasks wrote 1,040 jobs (40 shadow + 800 test + 200 classification), in the order of §4.3. The list was cut to
       3 tasks (z2b_gorse, z2b_alder, z2b_ochre), 78 jobs, run with 3 workers.
     - **Crash test:** the driver and its running jobs were killed with SIGKILL during the run.
       - `plan` then showed 3 jobs to relaunch (p z2b_ochre seeds 2–4) and 48 not launched.
       - Two jobs had been killed while the driver still ran. They got exit lines "sig9" and stay CENSOR; this is the case behind the
         stop order above.
     - **Resume:** the driver ran to the end (left_in_queue 0, 78 exit lines). The 3 relaunches are listed in `driver_stamps.txt`, and
       their old logs are kept as `.stop1`.
     - **Equality with stage 2** (`w2n_hard.py compare`): 41 of 41 results that have a stage 2 file are equal in every field of
       `w2n_window_fix.COMPARE`, the 3 relaunched runs included. 35 have no stage 2 file (seeds 6–14); 2 are the sig9 jobs.
     - **F3:** `shadow` over the 3 shadow runs gives 0 violations. The 15 classification runs (seeds 10–14) are present.
   - **The two rare resume paths, on a synthetic directory:**
     - a launched job with a result file and no exit line became "recovered" with exit "ok";
     - a job launched twice without an exit line became "stopped-twice";
     - no job was launched.
   - **gp2resume on synthetic claims:** it released exactly the three non-terminal jobs (codes [137, 137], [] and [1]) and kept the
     four terminal or finished ones.
   - **gp2:** `gp2prep` on blind_z2b writes a job list byte-identical to stage 2's (sha256 ed3aa78a…).
     - Cut to 2 jobs (z2b_ochre 0, z2b_gorse 0). Run with 2 frozen workers and the cutoff 2099-12-31T00:00; both ended exit=0 at
       11:42:18Z and 11:45:37Z.
     - The worker's hash checks passed.
     - Both results equal the stage 2 G runs in every field except `seconds` and `seconds_total`: ochre solved at 7,116 evals, gorse
       unsolved at 15,007.
   - **solvestats over the smoke runs:** `bad_total` 0. Ok runs: shadow 3, b 45 (3 tasks × 15 seeds), p 28 (30 minus the 2 sig9
     jobs), G 2. 0 runs had a real timeout.
   - Smoke outputs: Dev/data `w2n_hard_draft/smoke` and `smoke_g`, 339 files in `SHA256SUMS_smoke`, 1.8 MB in all.
4. **The new set: open.** `blind_z2h` is written by a fresh Codex author run by docs/Z2H_CODEX_RUNBOOK.md after the coordinating
   session has checked that runbook, then reviewed twice and sealed; the coordinating session freezes it with hashes only (§3). Its
   task file's sha256 is recorded in that freeze, not in this text. The run's `W2N_HARD_TASKS` must point to a file with that sha256,
   and `W2N_HARD_SET` is `z2h`.
5. **The user's yes: closed.** It was given on 2026-12-22 and relayed by the coordinating session (§0).
6. **Data after the move of 2026-12-21:** all 13 checksum files of strand 72's data were checked (22,937 entries). One diagnostic
   file was lost in the move, `w2n_window_fix_main/bwide/z2/mountainrescue_queued_2.json.time`. No score reads it, and it is not in
   the pool of §2.1. Everything this text relies on matches its pins: the pool, `n_output.json`, `pb_check/` and the smoke outputs.

## 10. What this cannot show

- **One new set, ten test seeds.** A pass would confirm the effect on a hard stratum of this set, not a law.
- **The stratum is defined by B's search length, not by a task property known in advance.** A user who wants to know beforehand
  whether P will pay off on a task gets no rule from this; that would need a predictor of B's length.
- **N comes from four sets whose results are known**, among them the set where the pattern was seen. The rule in §2.2 was written
  before the number was computed, and the new set is independent of all four, so the test stays valid. The choice of the rule's form
  (top third) was still made with knowledge of stage 2's terciles; that is named, not hidden.
- **gp2 U's 4 GB cap is not the binder's 8 GB cap**, unchanged from every earlier comparison.
