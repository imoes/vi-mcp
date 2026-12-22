# PREREG Z2-TR — frozen

**Status:** frozen at the commit that adds docs/PREREG_Z2_TR.sha256 and docs/PREREG_Z2_TR_files.sha256. No repair run on g8h, and
no score_z2hy.py / score_z2tr.py run, before that commit.

**The registered design is docs/PREREG_Z2_TR_draft.md, unchanged as smoked** (sha256
872b31f6d1fd58444c81ccb017e986a8f67a0b332e85dc731a20ee84004f074b, commit 3a399a4d). This file adds only the decisions, the runner
and the order below.

## Decisions (the user's, relayed by the coordinator; received 2026-12-03 16:56:46Z, date -u)

- **(1) PREREG_Z2_TR: yes.**
  - Freeze as smoked: draft 872b31f6, scorer 3c9d32db, smoke output d8d4e254.
  - The freeze comes before score_z2hy.py runs and before any g8h teacher row is read beyond what the frozen T arm needs.
  - CPU only, on the CPU research host: at most 4 workers, nice 19, OMP 1, MemoryMax 4G. Not the 3070 host while its F3 run is
    active. No new 27B call.
- **(2) D1 (the domain sentence):** only as a separate, separately labelled goal. Z2 stays "rules from data". A later prereg may test
  the sentence arm under its own name. Nothing runs now.
- **(3) D2 (goal wording): no change.** Z2 stays at ≥ 35 of 40 tasks with fewer evaluations than gp2, and ties do not count.
  - W1 ("unsolved by both" outside the denominator) may appear as one descriptive line only, never as the verdict.
  - It is computed in the result report from score_z2tr.py's own task medians: a task whose TR and G medians are both CENSOR is
    "unsolved by both". The scorer is not changed for it.

## Runner and order

- **Runner:** z2/run_repair_tr.sh (frozen with this commit). It runs z2/repair_tr.py --cap 600 for every pair with 8 teacher rows
  and none verified. Each run gets its own scope (MemoryMax 4G, no swap, nice 19, OMP 1, 3600 s), with one retry. The interpreter is
  a Python with clingo 5.8.3.
- **Runner dev test** (before the freeze; g8e, seed 0, T1's arm-N rows; no g8h data):
  - `bash -n` OK; 1 worker; 7 pairs from 16:57Z to 16:58:54Z, all exit 0, try 1.
  - The results are identical to the direct repair_tr.py runs of the draft's dev check: carpentry 195, pottery 590, the other 5
    unsolved at 600.
  - It ran as a 5th process for under 2 minutes beside the 4 exploratory LFF workers.
- **Order:**
  1. This freeze. The commit and shas go to the coordinator before the run starts.
  2. After night 2 has written all 400 pairs: TH/TF as in PREREG_Z2_HY, and TR's repair runs (≤ 4 workers in total).
  3. Then score_z2hy.py, then score_z2tr.py with score_z2hy's output, both with the interpreter of the smoke (python3 with scipy).
- **Reused, not rerun:** binder-G2's TB runs (PREREG_Z2_HY), as the draft §3 registers.

## Frozen files

docs/PREREG_Z2_TR_files.sha256 (paths relative to research/symbolic_regression/): z2/repair_tr.py, z2/explore_teacher_repair.py,
z2/score_z2tr.py, z2/smoke_score_z2tr.py, z2/run_repair_tr.sh. The dependencies stay as frozen in docs/PREREG_Z2_HY_files.sha256,
and that file is checked before every step.
