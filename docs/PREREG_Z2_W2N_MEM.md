# PREREG Z2 W2N MEM: where binder memory kills come from, on development data only

**Status: FREEZE CANDIDATE, revision 2, 2026-12-24 (date -u). It binds only from the commit that adds docs/PREREG_Z2_W2N_MEM.sha256, and nothing runs before the coordinating session's GO.** Revision 2 folds in the coordinating session's review of the first draft (a8e086d0). Author: strand 72. Written for the
coordinating session, which checks it before anything runs.
- Basis: the user's yes of 2026-12-24, relayed by the coordinating session: "one prereg each for proposals (a) and (b), drafts only".
- Proposal: docs/PROPOSAL_Z2_W2N_HARD_FOLLOWUP.md (9b2467ec), proposal (a).
- **Binding limits from that yes:**
  - only development and earlier sets, **never blind_z2h** (its task file, class file, outputs and journal lines included);
  - the frozen 8G cap;
  - no run before the coordinating session's check of this draft.

## 0. Why

- On blind_z2h, 149 of 1,560 binder jobs were killed at MemoryMax 8G and 30 stopped at the 3,600 s wall
  (RESULT_Z2_W2N_HARD, exits table).
  - Stage 2 on blind_z2b had 0 memory kills and 41 wall stops.
  - The development pool of PREREG_Z2_W2N_HARD §2.1 had 19 launched jobs without a result, memory kills and wall stops together.
  - So on the new set memory, not time, is the main reason a job yields no result. Memory kills count CENSOR, and nobody has measured
    what drives them.
- Class 4 (nested negation) was uncovered by both binder arms on blind_z2h. On blind_z2b one task of 4 was covered in each arm.
  Whether such tasks fail by memory, by the evaluation budget or by the wall is not known.
- Neither paper read for the proposal reports memory kills. Moito ran with an 8 GiB cap and counts none; Merlin never mentions memory.
  So there is nothing in that literature to lean on.

## 1. Questions (descriptive; no hypothesis is tested for a verdict)

- **Q1, the drivers of peak memory.** How does a job's peak memory relate to:
  - its task size, measured from the task file only (§3.2);
  - its evaluation count at stop;
  - the arm (B or P)?
- **Q2, how hard tasks fail.** For each failed job, the class is one of:
  - memory: a memory kill;
  - budget: unsolved at 15,000 evaluations;
  - wall: stopped at the 3,600 s wall.
  Q2 reports these classes per class of blind_z2b, where a class file exists, and per set.
- **Q3, P against B on memory.** For the same (task, seed): does P's peak memory differ from B's, and by how much?
  - *Hypothese* behind Q3: P keeps learned constraints (p1, p2), so it may hold more state.

**Pre-stated readings.** They are descriptive, and the thresholds are fixed now so they cannot be chosen after the numbers.
- **R1, task size drives memory:** the Spearman ρ between task size and the task's median peak memory over its B runs is ≥ 0.5.
  ρ < 0.3 is read as "task size does not drive memory". Between the two, "weak".
- **R2, P costs memory:** the median over (task, seed) pairs with both runs ok of (P peak / B peak) is ≥ 1.10.
  At ≤ 1.05 the reading is "no extra memory". Between the two, "small".
  - **R2 holds only conditional on both runs being ok** (review point 1, survivor bias). A P run killed by memory while B is ok would
    hide exactly the effect R2 looks for.
  - So beside R2 the report gives, per set, the discordant counts over (task, seed) pairs with both arms launched:
    - P memory-killed and B ok;
    - B memory-killed and P ok;
    - both memory-killed.
  - R2 is read only together with these counts. If "P killed, B ok" exceeds "B killed, P ok" by 5 or more on a set, the report says
    that R2 on that set understates P's memory cost.
- **Every cell reports its n.** A reading on fewer than 10 tasks (R1) or 10 pairs (R2) is labelled "too few" and supports nothing.
- **R3, near-cap share:** the share of ok runs whose peak is ≥ 6 GiB (75 % of the cap), per set. It shows how close the development
  sets come to the cap that blind_z2h hit.
- **What would show the proposal's premise wrong:** if no development job came within 25 % of the cap, then the development data
  cannot say where blind_z2h's kills come from.
  - "Within 25 %" means an ok run with a peak ≥ 6 GiB, or a memory kill, which is at the cap.
  - That case is reported as "not answerable on development data", and no new runs are added to force an answer.
  - *Disclosure:* the exit-label counts printed before the freeze (§2.1) already show 20 memory kills in w2n_bp_fix_main. So the
    premise check will pass. That is known before the freeze and is stated here.

## 2. Data, in two steps

**2.1 Step 0, feasibility (counts only, no values read). DONE on 2026-12-24 after the coordinating session's GO.**
- **The journal line.** systemd writes one line per job scope when the scope stops:
  `run-….scope: Consumed … CPU time over … wall clock time, <X> memory peak.`
  - Smoke test 2026-12-24T10:01:04Z, systemd 259, a 200 MiB test allocation that is not study data: the line read
    "203.7M memory peak".
- **systemd writes it only above a logging threshold.** Smoke test 2026-12-24T10:06:10Z, test scopes only:
  - a scope with no allocation or with 40 MiB got no line;
  - one with 80 MiB got a line, and so did one with 2 s of CPU time.
- So every job falls in exactly one named class (`w2n_mem_journal.py`):
  - **matched:** a peak line exists;
  - **below_threshold:** the job ended ok and its scope has a Started line but no Consumed line. It was small and short, far below the
    8G cap;
  - **unrecoverable:** a non-ok job without a peak line, or a job without a Started line.
  - A directory is **recoverable** when it has 0 unrecoverable jobs.
- **Guard against the blind set.** The journal is read only from 2026-12-12 00:00 to 2026-12-18 00:00, host local time. Every listed
  run ended before 2026-12-17T04:13Z, and blind_z2h started on 2026-12-22, so no blind_z2h line can enter. A directory named like
  the blind run is refused.
- **Result** (`step0_counts.json`, sha256 1b484921…; script `w2n_mem_journal.py count` under a systemd scope with 8G, swap 0,
  nice 19):

  | Directory | Jobs | matched | below_threshold | unrecoverable | several scopes | recoverable |
  |---|---|---|---|---|---|---|
  | w2n_bp_fix_main | 1,200 | 916 | 284 | 0 | 0 | yes |
  | w2n_stage2 | 1,061 | 1,007 | 54 | 0 | 0 | yes |

  - Disclosures:
    - A first version of the count used a 95 % matched share as "recoverable". It reported both directories "no" (916/1,200 and
      1,007/1,061) and is kept as `step0_counts_v1.json`.
    - A count-only diagnostic then showed that all 338 jobs without a peak line had ended ok and had no Consumed line at all. That
      led to the threshold test and the named class below_threshold.
    - While writing the scripts the author also printed the exit-label counts of the two directories (repro_b: 10 memory, 3 wall;
      repro_p: 10 memory, 2 wall; stage 2: wall only). These are counts, not peak values. No peak value has been read.
- **Consequence:** both directories are recoverable, so **Step 2 (new runs) is not needed and is dropped.**

**2.2 Step 1, the main data: existing runs, no new jobs.** Only these directories, all spent and all made with the fixed solver
(binder b58b09c6…, fix cbfa5582…):

| Set | Arms | Seeds | Directory (outside the repository) |
|---|---|---|---|
| g8e, g8h, blind_z2 | B = repro_b, P = repro_p | 0–4 | `w2n_bp_fix_main` (amendment 2, 5a07619e) |
| blind_z2b | B = b, P = p | 0–6 as launched | `w2n_stage2` (amendment 3) |

- bseen, pseen and shadow are counted in Step 0 but are not used in the readings.
- Per job, the inputs are:
  - the peak from the journal line (`w2n_mem_journal.py extract`);
  - from the result file: solved;
  - from `exits_labels.txt`: the final label of a non-ok job (memory, wall);
  - for blind_z2b, the class from its unsealed class file `classes_blind_z2b.json`. The script refuses it unless its sha256 equals the
    seal, 1b0a131b2173e060d90e547e5ecfb3d630560cd78282d78798ace8f606b32f81 (docs/Z2B_FREEZE.md).
- Task files (§3.2), with their sha256:
  - g8e e30e35cd…, g8h 61af06c7… and blind_z2 75d4d88f…, in the repository under binder_g/blind_*/;
  - blind_z2b 1c01a047…, as frozen in docs/Z2B_FREEZE.md.
- **Not used:** blind_z2h in any form, and any set not listed above.

**2.3 Step 2: dropped** (Step 0: both directories recoverable). Any new run would need a new draft and its own check.

## 3. Measures

**3.1 Per job:**
- the outcome: solved, budget (ok, unsolved), memory, wall, or other;
- the memory value used for ranks:
  - matched: the logged peak in MiB;
  - below_threshold: 0, a tie below every logged value, because the logging threshold lies between 40 and 80 MiB;
  - memory-killed: the cap, 8,192 MiB;
  - a wall-stopped job keeps its logged peak.
- How a memory-killed job enters the readings: R1 at the cap value, Q2, the premise check, and the R2 discordant counts. It does
  **not** enter the R2 ratio.

**3.2 Task size, from the task file only, computed before any peak is read** (`w2n_mem_size.py`).
- **The primary measure is changed from the first draft, with its reason.**
  - The binder's task object holds three kinds of world for a (task, seed), and their reference answers:
    - the 30 training worlds;
    - the whole verification domain;
    - 200 big stress worlds (gp2.py, `TRAIN_N`, `STRESS_N`; the evaluator checks every full program on the domain and the stress
      worlds).
  - "Seed worlds" alone would miss the domain.
  - The primary measure is therefore **held_atoms** = verification-domain atoms + the median over seeds 0–4 of (training atoms +
    stress atoms).
  - The worlds are rebuilt with the task file's own `world_text`/`verify_worlds` and the binder's random seeds, without clingo and
    without the reference.
- Reported beside it, with no reading:
  - verification atoms and worlds;
  - training and stress atoms;
  - the number of input predicates;
  - the number of distinct constants.

**3.3 Aggregation:**
- task values are medians over seeds, as in the frozen scorer;
- Spearman ρ with its exact n;
- no p-values are used for any reading.

## 4. What this cannot show

- **It cannot explain blind_z2h's 149 kills directly.** blind_z2h is excluded by the user's limit. A statement such as "the kills on
  blind_z2h came from X" would be an extrapolation, marked **Hypothese**.
- **Peak memory is per scope.** It includes the Python process and clingo together; it cannot say which part grew.
- **It is the cgroup's memory.peak, not the heap** (review point 2). The systemd "memory peak" is the scope cgroup's high-water mark.
  That includes page cache charged to the scope, e.g. files the job reads or writes, not only the process heap. A peak near the cap
  may therefore partly be reclaimable cache. This draft cannot separate the two; it only reports the value systemd logged.
- **No higher cap.** A run above 8G would break the host rule (MemoryMax ≤ 8G per process). It is not proposed and needs the user's
  own decision.
- **The class file exists only for blind_z2b.** For g8e, g8h and blind_z2 only the per-set figures are reported.

## 5. Order and files

1. The coordinating session checked the first draft (six points, all folded in here).
2. Step 0 is done (counts only, §2.1).
3. Freeze with a sha file, then the coordinating session's GO.
4. Step 1:
   - `w2n_mem_journal.py extract` over the two directories;
   - `w2n_mem_size.py` over the four task files;
   - `w2n_mem_report.py`.
   - Each runs as one process under a systemd scope with MemoryMax 8G, swap 0, nice 19 and OMP ≤ 4.
5. The coordinating session counts first. Then the result note.

New scripts, written before the freeze and pinned in its sha file:
- `w2n_mem_journal.py` (Step 0 and the peak extraction);
- `w2n_mem_size.py` (§3.2, task file only);
- `w2n_mem_report.py` (§1 readings).
- `w2n_memtime_selftest.py` (synthetic self-test of the three scripts and of the time script of PREREG_Z2_W2N_HARD_TIME; 14 checks, all pass before the freeze).
