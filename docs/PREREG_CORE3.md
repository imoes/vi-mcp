# PREREG CORE3: does one added NEGSUB core shape let binder-G2 solve nested negation without hurting the rest?

**Development on two spent sets (g8h and blind_z2), not a confirmation.** A pass needs a fresh set to confirm, and that run needs the
user. Written 2026-12-07 by strand 72 after docs/RESULT_SYMLIB_W.md. The user approved this test on 2026-12-07 through the coordinating
session, with an estimate of 13–20 CPU-h.

**Frozen with it** (docs/PREREG_CORE3.sha256; check with `sha256sum -c` from the repository root): this text, the code, the job list, and
the manifests of every reused run. The coordinating session checks the freeze before the first counted run.

## 1. Why

- On blind_z2, B solves none of the 40 pairs of class 4 (nested negation through a derived predicate). These are 40 of its 69 unsolved
  pairs.
- A code-only check found the reason: the class 4 reference needs a negated core `l1 & l2 & ~l3` over one new variable, and binder-G2's
  generator never builds it (PRESTATED_W_FOLLOWUP.md, check 2).
- **This set has class 4 because PREREG_SYMLIB_W §3 asked for it.** A gain there is partly of our own making. So the result is also
  reported without class 4.

## 2. The arms

| Arm | What | Runs |
|---|---|---|
| **B** | binder-G2 without a library | the stored runs: L-DEV's on g8h, W's on blind_z2 |
| **C3** | B plus the added shape (binder_g/binder_g2_core3.py, version 2) | 800 new runs |

- **The shape:** cores `l1 & l2 & ~l3`, where l1 introduces the one new variable M, l2 and l3 are over M and existing variables, all
  three use **input predicates only**, l2 ≠ l1, and l3's atom differs from both. Each set of literals is built once.
- **Nothing else changes:** prices, sizes, the budget of 15,000 evaluations and CENSOR 15,100 are binder-G2's.
- **Narrowed before the freeze:** version 1 also built the shape from binder-G2's derived templates and was too slow (§5). Version 2 still
  generates all four class 4 reference clauses on all 10 seeds. It multiplies the cores on blind_z2 by a median of 1.07 (at most 2.33),
  against 2.71 (at most 10.02) for version 1.

**Why B's stored runs may be reused:**
- Same binder_g2.py, evaluator and task files: their sha256 are in PREREG_SYMLIB_LDEV.sha256 and PREREG_SYMLIB_W.sha256, unchanged.
- Same interpreter (ct312, clingo 5.8.3, isolated mode) and limits (8G, no swap, 3,600 s wall, OMP 1, nice 19, one scope per run).
- **Smoke:** C3's runner with the shape switched off equals the stored B on 6 of 6 pairs, three per set, in solved, evals, program,
  candidates and cex.
- **Differences, all against C3:** C3 also runs the NEGSUB recorder on g8h, where B did not, and that costs time and memory. Host load may
  differ; it can move a wall hit, not an evaluation count.

## 3. Measures and decision

- **Measures** as in PREREG_SYMLIB_W: a pair's value is its evaluations if solved, else CENSOR. A task's value is the median over seeds
  0–9. Z2 counts tasks whose median is below gp2 U's. Harm counts tasks whose median is above B's.
- **Stops count the same in both arms:** a memory kill, a wall hit or a final crash leaves no result file and is CENSOR. B's stored runs
  have one such pair per set. They are listed by arm and reason.
- **C3 fails iff any of these holds** (falsifier B, as sent to the coordinating session before the user's approval):
  - **FB1:** harm > 10 tasks on g8h or on blind_z2.
  - **FB2:** Z2 on blind_z2 is not above B's (B has 23).
  - **FB3:** fewer than 20 of the 40 class 4 pairs solved.
- **Beside it, not deciding:**
  - blind_z2 without class 4 (36 tasks): Z2 and harm. B has Z2 23 there too.
  - Z2 on g8h (B has 18); solved pairs; tasks with a lower median; pairs only one arm solves; NEGSUB collisions.
  - The perfect choice per pair between B and C3, and "B for 2,500 evaluations, then C3".
- **Prediction (Hypothese):** C3 passes, with a gain in Z2 from class 4 only.
- **Scorer:** symlib/score_core3.py. Dry run with the stored B+L runs in C3's place: it reproduces the known values (Z2 15 and 16, harm 25
  and 29).

## 4. Running

- symlib/run_core3.sh, 6 workers on symlib/frozen_core3/jobs_core3.txt (800 jobs, order random.Random("core3-order")). Start gate before
  every run: MemAvailable ≥ 16 GB and load < 28. The sum of the memory caps is 48 GB.
- A wall hit or a memory kill is final. A crash is retried once. A run with an evaluator timeout is rerun once.
- Jobs are claimed with an exclusive file creation, because `mkdir` on this host (uutils 0.10.0) can let two workers claim one job. W used
  `mkdir`; one of its 1,600 jobs ran twice, both times ok.
- **Blinding:** until all 800 jobs have settled, only status labels and times are read.

## 5. Calibration (12 pairs of the two sets, before the freeze)

The pairs: the six tasks with the most cores under version 1 (seed 0), and six random pairs (symlib/core3_jobs.py calib). **No outcome was
seen:** the runner deletes each run file unread and keeps only status, time and peak memory.

| Pair | B, stored: seconds, peak GiB | Version 1 | Version 2 (frozen) |
|---|---|---|---|
| g8h calibration_traceability/0 | 124 s, 0.71 | wall hit (3,600 s) | 136 s, 0.75 |
| z2 vineyard_queued/0 | 609 s, 0.69 | wall hit (3,600 s) | 656 s, 0.78 |
| z2 scorelibrary_tagged/0 | 122 s, 0.69 | 1,960 s, 5.42 | 136 s, 0.77 |
| z2 pottery_queued/0 | 201 s, 0.74 | 2,878 s, 5.46 | 211 s, 0.82 |
| z2 skischool_marked/0 | 118 s, 0.37 | 2,285 s, 2.86 | 118 s, 0.39 |
| z2 sheepfarm_listed/0 | 10 s, 0.08 | 19 s, 0.32 | 10 s, 0.08 |
| z2 cheesecave_flagged/1 | 40 s, 0.09 | 71 s, 0.21 | 39 s, 0.09 |
| z2 wetland_queued/2 | 40 s, 0.33 | 234 s, 1.50 | 40 s, 0.38 |
| g8h dye_workshop_orders/6 | 24 s, 0.16 | 25 s, 0.17 | 25 s, 0.17 |
| z2 glacierlab_chosen/3 | 1 s, 0.03 | 1 s, 0.03 | 1 s, 0.03 |
| z2 tramway_picked/4 | 20 s, 0.33 | 111 s, 1.48 | 22 s, 0.39 |
| z2 avalanche_listed/7 | 2 s, 0.06 | 3 s, 0.13 | 2 s, 0.06 |

- **No memory kill.** Version 1 hit the wall on 2 of 12 pairs and was up to 19 times slower than B where it finished. Version 2 stays within
  about 13 % of B's time, and its largest peak is 0.82 GiB.
- **Limits stay** at 3,600 s and 8G, as in B's stored runs.
- **The times hint at an outcome, so it is stated here:** version 2 took a little longer than B's unsolved runs on the three class 4 pairs. So
  those pairs were probably not solved early (Hypothese). The falsifiers and the prediction were fixed before and are unchanged.
- **Cost (Schätzung):** B's 800 stored runs took 13.7 CPU-h, so about 14–15.5 CPU-h for C3, or about 2.5–3 h wall with 6 workers. That is
  inside the 13–20 CPU-h the user approved.

## 6. Order

1. The coordinating session checks this freeze.
2. The 800 runs, then symlib/score_core3.py, then the coordinating session's recount, then docs/RESULT_CORE3.md.

```
score_core3.py --g8h binder_g/blind_g8h/blind_tasks.py <L-DEV B> <C3 g8h> <g8h gp2U>
  --z2 binder_g/blind_z2/blind_tasks.py <W B> <C3 z2> <blind_z2 gp2U> --classes <class file ae8e7145…> --out score_core3.json
```
