# Pre-registration Z2-W2N-WINDOW: does the stage 1 gain come from the prunes or from the wider look-ahead window?

**Status: FROZEN 2026-12-11 (date -u 11:43:36Z), after the pre-freeze check (§3 result) and before any main-run job** (sha256 in
docs/PREREG_Z2_W2N_WINDOW.sha256). Drafted 2026-12-11 11:13Z. Author: strand 72. Spent sets only. It runs on CPU on the research host within the user's
framework release (decision sheet 11.12., item 6). It starts only after the coordinating session has checked this draft, the code
and the pre-freeze check, has written "verified", and the document is frozen with a sha256 file. Changes after the freeze are new commits
with a visible note. The frozen W2N preregistration (docs/PREREG_Z2_W2N.md, sha256 81a67ed2…) and its stage 2 stay unchanged by this
test. If this test changes what stage 2 should measure, that goes to the user first.

## 1. Question and why

W2N stage 1 passed its gate by one task per set (docs/RESULT_Z2_W2N_STAGE1.md). Diagnostic 3 showed a confound: the look-ahead window
of binder-G2 is counted in evaluations (binder_g2_w2n.py :840, :885–886). A candidate that P skips costs no window, so P looks further down
the same ranking than B and can accept a different clause. In 11 of the 12 rows where P's path differed from its full-path shadow,
counting the window as P does reproduced P's path.

So the stage 1 gain has two possible sources:
- **the budget:** a skipped candidate costs no evaluation. This is the effect the prunes are meant to have.
- **the window:** P's window reaches further. This is a side effect of how the window is counted, and plain B could get it by widening
  its window.

Popper's guarantee that pruning loses no optimal solution (Cropper & Morel 2021, Lemma 2 and Theorem 4.1) holds for a search by increasing
size with no such window. In binder-G2, a sound prune can change the path through the window. This test separates the two effects.

## 2. Arms

All arms use the frozen budget 15,000, the frozen rank and the frozen prunes. Only the window changes.

| Arm | Source | Prunes | Window counted per | Window length |
|---|---|---|---|---|
| **B** | stored runs, as in stage 1 | none | evaluation | 100 |
| **P** | stored stage 1 runs | p1, p2, p3 | evaluation | 100 |
| **B-seen** | new | none | ranked candidate reached | 100 |
| **P-seen** | new | p1, p2, p3 | ranked candidate reached | 100 |
| **B-wide** | new | none | evaluation | 200 |

- **"Ranked candidate reached"** means: after a partial clause exists, the window grows by one for every candidate that passes the two
  ranking stops (`look >= LOOK_EVALS`, and the "ranked at least as well" check). It does not matter whether the candidate is evaluated,
  a cache hit, unsafe, or skipped by a prune.
  - So B-seen and P-seen walk the same ranked positions. A prune can then act only through the budget.
- **B-wide's length of 200 is a dose, not a match for P.**
  - In the stage 1 P files, the share of candidates skipped is 0.186 per run (median over 1,175 run files). Pooled over all evaluations
    it is 0.778, because long runs skip much more.
  - Per 100 evaluations, P's window therefore reaches about 123 ranked positions in a median run and about 450 when pooled
    (Schätzung: 100 / (1 − share)).
  - 200 lies between these two. It answers "does doubling B's window give a gain of the stage 1 kind?". It does not answer "is B with
    exactly P's window as good as P?"; diagnostic 3 already answers that on 12 rows.
- **Code:** binder_g/binder_g2_w2n_window.py is a copy of the frozen binder_g2_w2n.py (sha256 73b0f4cc…). Its diff against the frozen file
  is fixed at the freeze and adds only:
  - `--window evals|seen`, where the default `evals` is the frozen behaviour;
  - `--look N`, default 100;
  - a counter `budget_stops`: how often a budget check or a pass-1 cap check stopped a covering round. It is instrumentation only.
  - The output file also records `window`, `look` and `budget_stops`.
- **Runner and read-out:** binder_g/w2n_window.py. Scoring uses the frozen binder_g/w2n_score.py unchanged. Only its seed range is
  set from outside (§4).

## 3. Pre-freeze check (no counted run; spent data)

This check runs on the 39 reproduction rows of W2N stage 0 (binder_g/w2n_stage0_selection.json, sha256 fd9ff45d…). Each row runs in four
modes, 156 runs in all:
1. **Reproduction B:** `--prune none --window evals --look 100` equals the stored B run in evals, program, solved, accepted, candidates,
   cex, restarts and value. **Must be 39 of 39.**
2. **Reproduction P:** `--prune p1,p2,p3 --window evals --look 100` equals the stored stage 1 P run in the same fields. **Must be 39 of 39.**
3. **M1, path identity.** This is a consequence of the code that I derived; the check tests it.
   - **Condition:** the B-seen run has `budget_stops == 0` and evals < budget.
   - **Prediction:** the P-seen run then has the same solved, program, accepted and cex as B-seen, and evals ≤ B-seen's.
   - **Reason:**
     - A prune skips only a candidate that cannot become the best clause of its round: p1 and p3 skip candidates with no new
       coverage, p2 skips inconsistent ones.
     - With the window counted per ranked position, the best clause and the end of the window are therefore the same in both arms.
     - Only a budget or cap stop can make them differ. P-seen reaches every such stop later, or not at all.
   - **Must hold with 0 exceptions on every row where the condition holds.**
4. **Descriptive:** how many rows of B-seen differ from B in evals or program. This shows that the switch actually changes something.

**If check 1, 2 or 3 fails, stop and report.** That is a bug in the copy or in my derivation. Nothing is frozen or run until it is
understood.

**If M1 has exceptions** (added after the coordinating session's check, 2026-12-11), each row is reported first with its first diverging
field, before any explanation.
- **One possible cause is named now:** a candidate that P-seen skips is never evaluated, so it never enters the evaluator's cache. A
  later candidate with the same rendered program may then be evaluated in P-seen but be a cache hit in B-seen, or be flagged differently.
  A side effect of evaluation could likewise touch the counterexample state.
- If the row log shows such a cause, the reading is **"my derivation of M1 was wrong"**, not "code bug". M1 is then restated and checked
  again before any freeze.

### Pre-freeze check result (written 2026-12-11T11:43:36Z, date -u; before the freeze, no main-run job exists)

- **Runs:** 156 runs from 11:17:24Z to 11:40:57Z with 6 workers, all with exit label ok. Code: w2n_window.py 47ccc9c8…, binder copy
  b58b09c6….
- **The report** is binder_g/w2n_window_check.json, a copy of the run's check.json (sha256 163662b8…). The coordinating session
  recomputed the hashes and recounted the file by code before strand 72 read it (11:43:02Z).
- **Check 1, reproduction of B:** 39 of 39 runs are equal in every compared field.
- **Check 2, reproduction of P:** 39 of 39 runs are equal to the stored stage 1 P runs.
- **Check 3, M1:** it applies on 31 rows and holds on all 31, so there are 0 exceptions.
  - The 8 rows where it does not apply are exactly the rows whose B-seen run has budget_stops > 0.
- **Check 4, descriptive:** B-seen differs from B in evals or program on only 3 of 39 rows. They are scorelibrary_tagged at seed 0 and
  vineyard_queued at seeds 0 and 1, all on blind_z2.
  - **Named expectation (asked by the coordinating session):** on these rows, changing the window count changes the path in about
    8 %. C1 and C2 may therefore have little room to differ from C3.
  - No threshold is changed because of this.
- **Verdict: the check passes.** The coordinating session wrote "verified" for it at 11:43:02Z.

## 4. Main run

- **Runs:** B-seen, P-seen and B-wide on g8e, g8h and blind_z2, 40 tasks each, seeds 0–4, so 1,800 runs.
  - The job order is by seed first, then set, task and arm. Every seed block is therefore complete before the next one starts.
- **Time limit (framework release ≤ 12 h):** no run starts more than 11 h after the driver starts, so the last run ends by 12 h at the
  latest.
  - **Estimate (Schätzung), from the stage 1 run files:** about 29 CPU hours per arm for seeds 0–4. That is 1,175 run files with
    31.6 h in all, plus up to 1 h for each of the 25 runs without a file.
  - With 6 workers, seeds 0–2 should finish and seed 3 may finish. **Seeds 0–4 will very likely not all finish.**
  - **The command is fixed:** `w2n_window.py jobs OUT`, then the host snapshot (§4, host limits), then
    `w2n_window.py run OUT PY 6 11`. The last argument is the 11 h deadline.
- **The seeds read out are fixed by rule, not by result.** They are seeds 0 to k, where k is the largest seed for which every run of all
  three arms has an exit line (ok, wall or memory) when the driver ends.
  - **k must be at least 2.** Otherwise there are no readings; the runs are reported only descriptively and the coordinating session decides.
  - B and P are read on the same seeds 0 to k, from the stored files.
  - Runs of later, incomplete seeds are kept but not read out.
- **Limits per run, as in stage 1:**
  - its own scope with MemoryMax 8G, no swap, nice 19 and OMP 1;
  - a 3,600 s wall; no retry after a wall hit or a memory kill.
- **Host limits:**
  - 6 workers, so 6 × 8 GB = 48 GB, below the 60 GB sum.
  - Before every start the gate checks MemAvailable ≥ 16 GB and load < 28.
  - The host total stays at most 8 heavy processes. If other strands run heavy processes, the driver starts with fewer workers, and
    the number is written to driver_stamps.txt.
  - Right before the driver starts, the launch command writes a snapshot into driver_stamps.txt: the date -u, load, MemAvailable, and
    the 11 processes with the highest CPU share (pid, user, %CPU, RSS, elapsed time, command name). So the other heavy processes are
    named, not only counted. This is done in the launch command, not in w2n_window.py.
- **Data:** the stored B and G directories and the stage 1 P files are the same as in the stage 1 scoring call. Host paths stay out of
  the repository.

## 5. Measures and readings (fixed now)

- **Task value:** the median over seeds 0 to k. A missing file is CENSOR. This is the same definition as in §1 of the W2N preregistration.
- **Contrasts:** each one is scored per set with the frozen `w2n_score.score_set`. The base arm takes the "B" slot and the compared arm
  takes the "P" slot. Coverage, efficiency, harm, the stage 1 gain rule and the harm rule then apply unchanged.

| Contrast | Base → compared | What it isolates |
|---|---|---|
| **C1 (primary)** | B-seen → P-seen | the prunes, acting through the budget only, with a neutral window |
| **C2** | B → B-wide | a wider window alone, without prunes |
| **C3 (check)** | B → P | the stage 1 contrast, restricted to seeds 0 to k |
| C4 | B → B-seen | the change of counting itself |
| C5 | B-wide → P | whether P beats a B with a doubled window |

- **Gate per contrast:** the frozen stage 1 rule.
  - It passes if there is a gain on at least 2 of the 3 sets, where a gain is C(compared) ≥ C(base) + 1 or a median ratio of at most 0.8.
  - In addition, harm must be at most 3 on every set.
  - Soundness is not part of it, because no shadow is run. The prunes are the frozen ones, and their stage 0 shadow result stands.
  - The report names for each set whether the gain came from coverage or from the ratio.
- **Multiplicity (added after the coordinating session's check):**
  - C1 is the only primary contrast. Only C1 can support a claim about the prunes.
  - C2 to C5 are secondary, and no multiplicity correction is applied to them.
  - C2 supports a claim about the window only together with C3 passing on the same seeds.
- **Validity:** M1 must hold over all finished B-seen/P-seen pairs. If there is an exception, no reading is given. The rows are listed
  and investigated first.
- **C3:** if C3 does not pass on seeds 0 to k, the readings are still given. They carry the note that the stage 1 verdict does not
  reproduce on fewer seeds, so a fail in C1 or C2 is weaker evidence.
- **Readings:**

| Case | C1 (prune) | C2 (window) | Reading | Consequence for stage 2 (a recommendation; the user decides any change) |
|---|---|---|---|---|
| **A** | passes | fails | The prunes help through the budget; the window is not needed for the gain. | Stage 2 as frozen stays meaningful. Recommend adding B-seen and P-seen on blind_z2b as a reported pair (a change that needs the user). |
| **B** | fails | passes | The stage 1 gain is the window effect. | Stage 2 as frozen would mainly measure the window. Before blind_z2b is opened, ask the user whether stage 2 should compare P with B-wide, or P-seen with B-seen, instead of P with B. |
| **C** | passes | passes | Both effects exist. | Stage 2 as frozen measures both together. Recommend adding P-seen and B-seen as a reported pair (a change that needs the user). |
| **D** | fails | fails | Neither effect alone carries a gain of the stage 1 kind on these seeds. Stage 1's pass rested on the combination, or on seeds 5–9. | Report to the user before stage 2 opens. |

- **Descriptive:** pairs solved per arm and set; the skipped share per prune in P-seen; `budget_stops` per arm; the number of
  B-seen/P-seen pairs where M1 applies; the median wall time per arm.

## 6. What this cannot show

- **B-wide has one dose (200).** A fail in C2 does not exclude a gain at another length.
  - The pooled skip share of 0.778 means that in long runs P's effective window can be far wider than 200. Those are the runs that
    decide coverage.
  - So case B (C2 passes) understates the window effect.
  - And case A (C2 fails) does not show that the window is irrelevant for long runs.
- **Seeds 0 to k, k ≥ 2, are fewer than stage 1's ten.** A median over 3 to 5 seeds is noisier.
- **Pass 1 of a task with two answers shares the budget by evaluations** (solve(), the cap). P-seen can therefore still take another
  path through that cap. M1 excludes such rows through `budget_stops > 0`, and they count normally in C1.
- **It decides nothing about blind_z2b.** That is stage 2, under the frozen W2N preregistration.

## 7. Order

1. The coordinating session checks this draft, the diff of binder_g2_w2n_window.py and w2n_window.py, and writes "verified" for the
   pre-freeze check.
2. The pre-freeze check (§3) runs, and its check.json goes with its sha256 to the coordinating session.
3. If it passes: freeze (the file drops "_draft"; commit plus sha256 file of this document, the binder copy, the runner and
   the check.json), then the coordinating session's "verified" for the main run.
4. The main run, then w2n_window.py report. The sha256 list of the output goes first; the coordinating session counts first; I read
   the numbers only after its GO.
5. The result note goes to the user, together with the stage 2 consequence of §5.
