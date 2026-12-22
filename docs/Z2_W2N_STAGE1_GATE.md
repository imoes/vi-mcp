# Z2 W2N, stage 1 gate report

Written 2026-12-11T05:27Z (date -u) by strand 72, after the coordinating session counted first and gave its go (05:25Z).
Prereg: docs/PREREG_Z2_W2N.md, frozen at 55c0ef84 (sha256 81a67ed2…; docs/PREREG_Z2_W2N.sha256 12/12 OK at 0536907b).

## Runs and files

- **P:** binder_g2_w2n.py with `--prune p1,p2,p3` on g8e, g8h and blind_z2, 40 tasks × seeds 0–9 each, so 1,200 runs.
  - One host, 6 workers. Each run had its own scope: MemoryMax 8G, no swap, nice 19, OMP 1, a 3,600 s wall.
  - Start 2026-12-10T21:32:54Z, end 2026-12-11T05:24:08Z (7 h 51 min). The hard stop, 09:32:54Z, was not reached.
- **B and G:** the stored values, exactly as the prereg names them.
- **Run list:** jobs.txt, sha256 77b33111…
- **Exits:** 1,200, recorded in exits.txt (sha256 d6790b98…). There are 1,175 result files.
- **Non-ok exits:** 25, listed in exits_labels.txt (sha256 655a06c1…).
  - 5 hit the 3,600 s wall: g8e newsroom_publishable s1 and phone_part_substitutes s9; g8h standards_citations s2, s8 and s9.
  - 20 were memory kills: all ten seeds of g8e plumbing_dry_taps and of translation_pivot. For each one, the journal of its scope reads
    "Failed with result 'oom-kill'" at an 8G peak.
  - There is no retry after a memory kill (prereg §4), and a missing file counts as CENSOR.
- **Scorer:** w2n_score.py --stage0, frozen. Its output is score_stage1.json, sha256 468088d2…, with stdout sha256 2e51e884….
  - Copies of the score, the exit labels and the stdout are in binder_g/w2n_stage1_*.
  - **Independent count:** the coordinating session ran the same scorer itself with the paths the prereg names. Its output was
    byte-identical to both files above. Its count and its go came before strand 72 read any number.

## Gate (frozen rule, prereg §Stage 1): PASSED, by the smallest possible margin

| set | C(B) | C(P) | gain task (B CENSOR → P solves) | co-covered | P < B | P > B | tie | median ratio P/B | sign p | harm (task: B → P) |
|---|---|---|---|---|---|---|---|---|---|---|
| g8e | 30 | 31 | webshop_coupon_scope (15,100 → 5,285) | 30 | 14 | 1 | 15 | 1.000 | 4.9e-4 | 1: locksmith_master_keys 105 → 207 |
| g8h | 33 | 34 | matchmaking_pairs (15,100 → 1,284) | 33 | 25 | 2 | 6 | 0.938 | 2.8e-6 | 2: calibration_traceability 843.5 → 862; circus_load_paths 138 → 139.5 |
| blind_z2 | 34 | 35 | bonsai_queued (15,100 → 6,288) | 34 | 26 | 0 | 8 | 0.901 | 1.5e-8 | 0 |

- **Gain:** all three sets gain, each by exactly C(P) = C(B) + 1, and each through one single task (named in the table). No set reaches
  the alternative criterion, a median ratio ≤ 0.8.
- **Harm:** 1, 2 and 0. All are ≤ 3. No coverage was lost on any set.
- **Soundness:**
  - The P counters show 0 violations. By construction they cannot show any, because a real run skips the flagged candidates.
  - Stage 0: **0 violations on 119 of 120 shadow runs; 1 run censored at the wall in both arms** (blind_z2 scriptorium_chosen s2).
  - The coordinating session accepted that exception on 2026-12-10 at 21:32Z.
- **The pair without shadow evidence, listed on its own** (a condition of the coordinating session):
  - P's run on blind_z2 scriptorium_chosen seed 2 **solved**: 3,156 evaluations, 2,107.6 s. B was censored at the wall there, and so
    was the shadow run.
  - Its counters: skipped p1 212, p2 748, p3 128; flagged p1 218, p2 748, p3 128; violations 0/0/0 (no shadow, so no evidence).
  - **This is the one task/seed whose solution has no shadow soundness evidence.** It counts by the frozen rule.
  - It is one seed of ten. It is not a gain task: the task value is the median over seeds, and scriptorium_chosen is covered by both B
    and P.
- **The 20 memory kills are symmetric between the arms.** B has no file on exactly the same 20 task×seed pairs: g8e plumbing_dry_taps
  and translation_pivot, all seeds. Both arms are CENSOR there.
- **Also checked:**
  - g8h standards_citations: P has 3 wall hits (s2, s8, s9), and B has 1 missing file on that task. Its task value is CENSOR in both
    arms (median 15,100 in each), so it is neither a gain nor harm.
  - g8e: P misses 2 more files than B (the two wall hits).

## Reported, not deciding

- **Z2 (arm below gp2 U):** g8e B 14 → P 16; g8h B 18 → P 22; blind_z2 B 23 → P 24.
- **Efficiency against gp2 U (P), on co-covered tasks:**

  | set | co-covered | P below G | median ratio P/G |
  |---|---|---|---|
  | g8e | 29 | 14 | 1.00 |
  | g8h | 29 | 17 | 0.52 |
  | blind_z2 | 28 | 17 | 0.72 |

- **Skipped share of the evaluations, skipped / (evals + skipped):**

  | set | p1 | p2 | p3 |
  |---|---|---|---|
  | g8e | 76.6 % | 3.9 % | 3.8 % |
  | g8h | 78.8 % | 2.9 % | 2.9 % |
  | blind_z2 | 23.8 % | 13.1 % | 2.9 % |

- **Median wall time per run, B and P:** g8e 1.8/1.8 s, g8h 1.9/1.9 s, blind_z2 2.1/2.0 s. F4 is not touched.
- **Pairs solved, B → P:** g8e 295 → 301, g8h 328 → 336, blind_z2 331 → 343.

## What this means for stage 2 (a forecast, labelled as such)

- If these were stage 2 numbers, **F1-Eff would hold on all three sets** (the score file's `stage2` block). The reason is not the sign
  test, which is very small on every set (P is faster far more often than slower). The reason is that the median ratio is above 0.9:
  1.00, 0.94 and 0.90.
  - On blind_z2 it misses the bar by 0.0014.
  - The faster runs are faster by little; on g8e most co-covered tasks are exact ties.
- So stage 2 will most likely rest on **H-Cov alone**, and its bar is **+1 task**. **This is a forecast (Hypothese), not a change.** The
  frozen falsifiers F1-Cov, F1-Eff, F2, F3 and F4 stay exactly as written.
- The stage 1 coverage gain is one task per set. On a new set it may as easily be 0 as 1 or 2. Schätzung: the chance is near even;
  there is no model behind this number.
- **Description, not a test:** the large p1 share on g8e and g8h (~77–79 %) did not move the median ratio there. Most of the cut budget
  lies in runs that end unsolved either way.
- **Still missing** (for a future runner, not for this result): the runner's label map does not handle a negative return code
  (subprocess gives −15 when the scope is OOM-killed). The labels here were corrected only from the journal (w2n_exit_labels.py).
