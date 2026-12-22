# RESULT Z2 W2N, stage 1 (development): the pruned search passes the gate by one task per set, but the gain is not the prunes' alone

**Status: DRAFT, 2026-12-11 (date -u).** Stage 1 is a development gate on three spent sets, not a confirmatory result. The confirmatory
test is stage 2, on a new blind set (blind_z2b). That set is not written yet, and opening it needs the user's yes.

**Verdict:** the stage 1 gate **passes** under the frozen rule (docs/PREREG_Z2_W2N.md, freeze 55c0ef84), by the smallest possible
margin. The full table is in docs/Z2_W2N_STAGE1_GATE.md (26fd12d6).

**What the gate does not show:** that the prunes caused the gain. binder-G2 counts its look-ahead window in evaluations, and a
skipped candidate costs no window. So P looks further down the ranking than B, apart from any budget the prunes free. Diagnostic 3
below shows that, in 11 of the 30 runs on the three gain tasks, this window is the only difference between P and the unpruned search.
Part of the stage 1 gain may therefore be a window effect. Separating the two needs B with a larger window, a new question with its own
prereg. Stage 2 as frozen would test P against B with this confound included.

| Set | Coverage, B → P | Gained task | Harm | Median ratio P/B | P faster : slower : tie |
|---|---|---|---|---|---|
| g8e | 30 → 31 | webshop_coupon_scope | 1 | 1.000 | 14 : 1 : 15 |
| g8h | 33 → 34 | matchmaking_pairs | 2 | 0.938 | 25 : 2 : 6 |
| blind_z2 | 34 → 35 | bonsai_queued | 0 | 0.901 | 26 : 0 : 8 |

- **Counted first by the coordinating session.** Its own run of the frozen scorer gave byte-identical output (sha256 468088d2…). Its
  go came before strand 72 read any number.
- **Soundness, and its limit:** 0 violations on 119 of 120 shadow runs; 1 run was censored at the wall in both arms (stage 0).
  - P solved that one pair, blind_z2 scriptorium_chosen seed 2, in 3,156 evaluations.
  - It is the only solved task/seed without shadow evidence. It counts by the frozen rule, and it is not a gain task.
  - **What this shows is narrower than it sounds.** A shadow run evaluates every candidate, so it walks B's path (stage 0: shadow ==
    B in every run). The soundness of stage 0 is therefore shown on **B's** path. P's own path can differ, and for the three gain tasks
    it does (diagnostic 2 below).
  - On P's whole path, soundness is shown for 29 of the 30 runs on the three gain tasks (diagnostics 2 and 3). The exception is
    matchmaking_pairs seed 0, a run that P does not solve.

## What the prunes do, and what they do not (descriptive)

- **They free budget, mostly through p1, the specialisation ban.**
  - On g8e and g8h, p1 skipped about 77–79 % of the evaluations that would otherwise have been spent. On blind_z2 it skipped 24 %,
    and p2, the generalisation ban, skipped 13 %.
  - Most of that budget lies in runs that end unsolved either way. That is why the median ratio barely moves: 1.00, 0.94, 0.90.
- **The three gains are tasks whose B run exhausts its budget, and whose P run finds the clause within it.** How much of that is freed
  budget and how much is the wider window is open (diagnostic 3).
  - webshop_coupon_scope: P solves 7 of 10 seeds (2,398–7,844 evaluations). p1 skipped 329,820 candidates over the 10 runs, against
    44,592 evaluated.
  - matchmaking_pairs: P solves 9 of 10 seeds, 8 of them at 1,284–1,290 evaluations. p1 skipped 306,080 candidates.
  - bonsai_queued: P solves 6 of 10 seeds, 5 of them below 3,000 evaluations. Here all three prunes contribute: p1 22,891, p2 18,843,
    p3 7,076.
- **They do not reach class 4.** On blind_z2's four class 4 tasks, P solves 0 of 40 pairs. The clause shape is not generated
  (RESULT_CORE3), and cutting other candidates cannot produce it.
  - How the 40 runs stop, counted from the stage 1 P files: 30 reach the budget of 15,000 (cavesurvey_noted 10, pottery_queued 9,
    scorelibrary_tagged 8, vineyard_queued 3). 10 stop earlier because the last attempt used all MAX_CLAUSES = 4 rounds without
    covering every positive ("clause limit", :73 and :812): pottery_queued 1, scorelibrary_tagged 2, vineyard_queued 7.
  - 36 of the 40 runs made at least one counterexample restart: P found programs that fit the training worlds but failed
    verification.
- **The cost is nil.** The median wall time per run is the same (1.8/1.8, 1.9/1.9 and 2.1/2.0 s for B/P), so F4 is not touched.

## Diagnostics after the gate (descriptive, not preregistered)

The gate stands as counted. These runs ask why the three gain tasks were gained. Each was announced to the coordinating session with its
read-out before any output, and counted by it first.

1. **Shadow at the stage budget (15,000) on the three gain tasks, 30 runs.** 30 of 30 equal to B, 0 violations. As expected, this only
   repeats stage 0 on B's path: a shadow run with B's budget stops where B stops.
2. **Shadow over P's whole path** (w2n_diag_fullpath.py, e6836817): budget = ceil(1.05 × (P.evals + P.skipped)) + 1,000, so the shadow
   can walk as far as P did on B's scale. 30 runs.
   - 0 violations (p1, p2, p3).
   - 18 of 30 runs end with the same solved flag and the same program as P. For those 18, no flagged candidate on P's path was a
     wrongly flagged one. That is the only place where soundness is shown on P's path.
   - webshop_coupon_scope seeds 1, 5, 9: P does not solve them, and neither does the shadow with the larger budget. The space is
     exhausted; the prunes did not cut the answer away.
   - 12 runs differ from P: webshop_coupon_scope seeds 0, 2, 3, 4, 6, 7; matchmaking_pairs seed 0; bonsai_queued seeds 0, 1, 2, 3, 8.
3. **Why skipping changes the path: the look-ahead window** (binder_g2_w2n_lookdiag.py and w2n_diag_lookdiag.py, eb24a40d).
   - The mechanism in the code: binder_g2_w2n.py counts the look-ahead window in **evaluations**. After the first consistent clause,
     the search goes on for LOOK_EVALS = 100 evaluations (:74, the end at :840) and keeps the consistent clause that covers most
     (:889). The counter grows only for evaluated candidates (:885–886). In P, a flagged candidate is skipped before that (:868–870),
     so it costs no window. P's window of 100 therefore reaches further down the same ranking than B's, and P can accept a different
     first clause. Example: on bonsai_queued seeds 0 and 3, P accepts `… & ~inv_ns_3df6b4a9(A)` and the diagnostic 2 shadow
     `~inv_ns_08b5b695(A)`.
   - The check: a copy of the frozen binder with one line changed (:885), so that in shadow mode the window grows only for unflagged
     candidates, as in P. The frozen file is untouched. Rerun on the 12 differing runs of diagnostic 2, with its budgets (run list
     sha256 70324c5b…). Read-out and two named residual sources fixed before output: R1, the shadow records evaluated flagged
     candidates as dead or inconsistent and P does not; R2, :853 flags only candidates not yet in the evaluator's cache.
   - **Result** (12 of 12 runs ended normally, 2026-12-11 06:32–06:42Z; counted first by the coordinating session):
     - 0 violations (p1, p2, p3).
     - 11 of 12 runs now end with the same solved flag and the same program as P: webshop_coupon_scope seeds 0, 2, 3, 4, 6, 7 and
       bonsai_queued seeds 0, 1, 2, 3, 8. In 10 of them the shadow evaluated exactly P.evals + P.skipped candidates, so it walked P's
       path. In bonsai_queued seed 3 it evaluated 14,837 against 15,013 (Hypothese, not counted: candidates whose rendered program
       repeats one that P skipped are cache hits in the shadow and counted again in P; the path still held).
     - **So the window mechanism is shown for these 11 runs:** with the window counted as in P, the unpruned search does exactly
       what P does.
     - One run is left, matchmaking_pairs seed 0, and it is **unexplained**. P makes 11 counterexample restarts, exactly 1,284
       evaluations apart, and runs out of budget. Both shadows solve on the first attempt at 16,548 evaluations. gp2's verification
       uses fixed worlds (g8b/gp2.py:395–403), so P's 11 rejected programs were different programs, and P's first attempt diverged
       before 1,284 evaluations. Where is not visible: the run file keeps only the last attempt's accepted clauses (:902) and no
       per-attempt counts. Both residual sources can do it in the code: R1 through p2 (a p1- or p3-flagged candidate that the shadow
       records as inconsistent gives its generalisations a p2 flag that P does not give them), and R2 within an attempt (a candidate
       with the same rendered program as a skipped one is evaluated in P and a cache hit in the shadow). Neither is shown.
   - **Consequence:** in 11 runs, P differs from the unpruned search only by the wider effective window. Part of P's gain may come
     from that window and not from budget freed by sound cuts. B with a larger LOOK_EVALS might gain the same tasks without any prune.
     That is a separate research question (research note), not part of W2N.

## What it means for Z2 and for stage 2

- **Z2, reported only:** g8e 14 → 16, g8h 18 → 22, blind_z2 23 → 24 of 40. The long-term target, 35 of 40, stays far away. The ceiling
  analysis of the research note (about 29 on blind_z2, docs/RESEARCH_Z2_2026-12-10.md) is not moved by this result.
- **Forecast for stage 2 (Hypothese; the frozen falsifiers stay as written):**
  - H-Eff will most likely fail. The sign test is clearly in P's favour on every set, but the median ratio is above the bar of 0.9
    everywhere; on blind_z2 it misses by 0.0014.
  - So stage 2 will most likely rest on H-Cov, whose bar is +1 task. Stage 1 showed exactly +1 on each set. On a new set, 0 is as
    plausible as 1 or 2. Schätzung, without a model.

## Deviations, named

1. **Reproduction:** 39 runs instead of 40. g8e translation_pivot has no stored B file at any seed; this was written into the prereg
   before the freeze.
2. **Shadow soundness:** 119 of 120 runs. The coordinating session accepted the exception (2026-12-10, 21:32Z).
3. **Exit labels:** the frozen runner mapped only the return codes 124, 137 and 143.
   - Python's subprocess returns −15 when the scope is OOM-killed, so the 20 memory kills on g8e plumbing_dry_taps and translation_pivot
     were labelled "exit-15".
   - The labels were corrected from the journal by a separate script, w2n_exit_labels.py (0536907b; exits_labels.txt sha256 655a06c1…).
     No result changed, because a missing file is CENSOR whatever its label.
   - The 20 kills are symmetric with B's own 20 missing files on the same task×seed pairs.
4. **A running script was edited:** w2n_stage0.py got `jobs1` while the stage 0 driver ran from it (fa82bf61). Python had loaded the file
   at start, and the binder was unchanged, so the runs were not affected.
5. **A checked run started before the check:** diagnostic 3 started at 06:31:29Z, and the coordinating session's verification of
   the diff, the hashes and the run list came at 06:31:43Z. Everything matched, so nothing changed. From now on, a run the
   coordinating session is meant to check starts only after its "verified".

## Still missing

- A runner that labels a negative return code itself, by signal and with the journal.
- The confirmatory stage 2:
  - the author run and the independent review (brief docs/Z2B_AUTHOR_BRIEF.md, 0b157774, accepted by the coordinating session);
  - the user's yes;
  - then B, P and G on blind_z2b, 40 tasks × seeds 0–9.
- The confound check: B with a larger look-ahead window (LOOK_EVALS), no prunes, on the three gain tasks. That is a new question with
  its own prereg; it goes into the research note.
- An explanation of matchmaking_pairs seed 0. It would need a per-attempt trace of P; not planned, because P does not solve that run
  and the gate does not depend on it.
- Run files that keep each attempt's accepted clauses and program; binder-G2 keeps only the last attempt's (:902).
- A lever for class 4. The research note's second candidate, per-task invention of a negated helper, is not started.

Evidence copies of the diagnostics in research/symbolic_regression/binder_g: w2n_diag_fullpath_report.json (sha256 63d4c1e0…),
w2n_diag_fullpath_exits.txt (8d643ec5…), w2n_diag_lookdiag_plan.txt (70324c5b…), w2n_diag_lookdiag_report.json (362ea4e6…),
w2n_diag_lookdiag_exits.txt (5b312e70…).
