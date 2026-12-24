# PREREG Z2 W2N HARD TIME: evaluations and wall time per stratum, exploratory over the closed w2n_hard outputs

**Status: FREEZE CANDIDATE, revision 2, 2026-12-24 (date -u). It binds only from the commit that adds docs/PREREG_Z2_W2N_HARD_TIME.sha256, and nothing runs before the coordinating session's GO.** Revision 2 folds in the coordinating session's review of the first draft (a8e086d0). Author: strand 72. Written for the coordinating session, which checks
it before anything runs.
- Basis: the user's yes of 2026-12-24, relayed by the coordinating session ("drafts only"), for proposal (b) in
  docs/PROPOSAL_Z2_W2N_HARD_FOLLOWUP.md (9b2467ec).
- **Exploratory and post hoc.** The data are the closed outputs of RESULT_Z2_W2N_HARD. Strand 72 has already seen their summary numbers
  (medians of evaluations and wall time over all tasks, the stratum ratios).
  - Nothing here can change, confirm or weaken that RESULT or its verdict.
  - Every statement this produces is a description of one set. Where it explains something, it is a **Hypothese** for a later
    confirmatory test on a new blind set.

## 0. Why

- On blind_z2h, P needs fewer evaluations than B on the stratum (median P/B 0.890), but is slower per run: median wall 30.3 s against
  24.2 s over all runs with a result file (F4 false, 1.25×).
- There are two explanations, and they predict different things:
  - **E1, the check costs time.** Moito names this cause for its slowdowns: "computing an abstract semantics and checking whether every
    partial program can be pruned can be more expensive than simply exploring the search space, especially if few programs are pruned"
    (arXiv 2408.15822, text lines 1053–1055). It predicts a higher cost per evaluation for P on all runs, solved ones included.
  - **E2, unsolved runs see more candidates.** This is the *Hypothese* of PREREG_Z2_W2N_HARD §4.5: the budget counts only evaluated
    candidates, so an unsolved P run that skips candidates goes on longer before it stops. It predicts that the slowdown sits in
    unsolved runs, with seconds per (evaluated + skipped) candidate about equal.
- Both papers read for the proposal report candidate counts beside time, and in both the two savings are of very different size. This
  design puts the two measures side by side per stratum.

## 1. Data

- **Data:**
  - OUT = the w2n_hard run directory, arms b and p, set z2h, **test seeds 0–9 only**;
  - stratum membership from `hard.json` (sha256 1829f139…), field `primary_class_membership`, exactly as frozen;
  - nothing else.
  - The class seeds 10–14 and the shadow runs are not used.
  - Every input file is checked against the SHA256SUMS list of 2026-12-24 (99d98af8…) before it is read.
- **Groups:**
  - **S**, the 15 stratum tasks both arms cover;
  - **H\S**, the 22 stratum tasks not in S;
  - **E**, the 23 tasks outside the stratum.
  - Within each group, runs are split into solved and unsolved per arm. A run without a result file (memory kill or wall) is counted
    and listed but has no seconds; it enters no median.

## 2. Measures, per group × arm × solved/unsolved

- n runs; the median wall seconds (`seconds` in the result file, as in the frozen `w2n_score.py`);
- the median evaluations (`evals`);
- **c_eval** = median over runs of seconds / evals;
- for P only:
  - skipped (p1 + p2 + p3) and
  - **c_cand** = median over runs of seconds / (evals + skipped);
- paired form on (task, seed) pairs where both arms have a result file and the same solved state: the median of P.seconds / B.seconds.

## 3. Pre-stated readings (descriptive)

- **E1 is supported** if, on **solved** runs in S, the paired median of (P.seconds/P.evals) / (B.seconds/B.evals) is ≥ 1.10. That means P
  pays at least 10 % more per evaluation even where both solve.
- **E2 is supported** if all of these hold, each computed **separately in S, in H\S and in E** (review point 4). E2 is reported per
  group, and "supported" is read per group:
  1. **The slowdown sits in the unsolved runs** (review point 5): on unsolved pairs (both arms unsolved, both with a result file), the
     paired median P.seconds / B.seconds is ≥ 1.10;
  2. **the per-candidate cost is about equal:** on the same unsolved pairs, the median of c_cand(P) / c_eval(B) lies in [0.95, 1.05];
  3. **solved runs are not slower:** on solved pairs (both solved), the paired median P.seconds / B.seconds is ≤ 1.05.
- **The first draft's condition on evaluations is dropped, and the reason is stated** (review point 5). Every unsolved run stops at the
  budget of 15,000 evaluations, so "P's evaluations plus skipped exceed B's by ≥ 10 %" would only mean that P's skipped count is
  ≥ 1,500. That is a fact about P's counters, not a test of E2. The skipped count on unsolved runs is reported beside condition 2
  without a threshold.
- Both, one or neither may be supported; each is reported. If neither, the slowdown is "unexplained by E1 and E2".
- **Every cell reports its n** (review point 6). A cell with fewer than 10 pairs (or runs, for unpaired medians) is labelled
  "too few" and supports nothing: no E1 or E2 reading is drawn from it. E1 is computed on S only. Its value in H\S and E is reported
  beside it, without a reading.
- These thresholds are fixed now. The author has not computed any per-group cost yet. The all-run medians (30.3 s, 24.2 s) are known,
  and that is stated here.

## 4. What this cannot show

- No verdict and no test: one set, a post hoc grouping and known summary numbers.
- Wall seconds include host load. The run had 7 heavy processes on 32 cores with nice 19. Load was gated (< 28) but not constant, so
  seconds are noisier than evaluations.
- Memory-killed and wall-stopped runs carry no seconds, so the unsolved medians cover only runs that stopped at the budget. P had more
  memory kills (60) than B (55) on the test seeds.

## 5. Order and files

1. The coordinating session checked the first draft (review points 4–6, folded in above).
2. Freeze with a sha file over this document and the new script `w2n_hard_time.py`.
   - The script reads only §1. It refuses to run unless:
     - the checksum list's own sha256 is 99d98af80ea8a5b4c17f7db59278fb4cbf9c805ff1dfc80a2e1e36af0d0e2716;
     - hard.json's sha256 is 1829f1399243156465a0f890d83fd70534040cc0557847a249bfd733b143e6f7;
     - every run file it reads matches its line in the checksum list;
     - its recomputed stratum and S counts equal hard.json's (37 and 15).
   - It writes `time.json`.
   - The synthetic self-test `w2n_memtime_selftest.py` covers it: E2 supported on a constructed case, E1 not, "too few" on a small
     group, refusal on a changed file.
3. After the coordinating session's GO, run under the usual scope (MemoryMax 8G, swap 0, nice 19, OMP ≤ 4). It is one short read-only
   process.
4. The coordinating session recounts, then a short result note, labelled exploratory.
