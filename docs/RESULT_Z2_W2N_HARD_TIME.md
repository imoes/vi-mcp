# RESULT Z2 W2N HARD TIME (exploratory): on solved stratum runs P pays about 10 % more per evaluation but no more time; E2 cannot be read

**Status: result note, EXPLORATORY and post hoc, 2026-12-24 (date -u).** Author: strand 72. Written for the coordinating session, the
user and the paper (session 94 merges any paper text).
- Preregistration: docs/PREREG_Z2_W2N_HARD_TIME.md, revision 2, frozen at 7ddafca9 (2026-12-24T10:13:29Z).
  - sha256 d813f900…; pin file docs/PREREG_Z2_W2N_HARD_TIME.sha256 5b716835….
- Data: the closed outputs of RESULT_Z2_W2N_HARD (blind_z2h, arms b and p, test seeds 0–9). The SUMS list (99d98af8…) and hard.json
  (1829f139…) were checked by the script before reading.
- **Nothing here changes, confirms or weakens RESULT_Z2_W2N_HARD or its verdict** (prereg §0). Every statement describes one set. Every
  explanation is a *Hypothese* for a later confirmatory test on a new blind set.

## Readings

| Group | Tasks | Solved pairs | P/B seconds, solved pairs | c_eval P/B, solved pairs (E1) | Unsolved pairs | E2 |
|---|---|---|---|---|---|---|
| S | 15 | 137 | 0.9922 | **1.1045 → E1 supported** | 5 | too few |
| H\S | 22 | 9 | 1.0074 | 1.2841 (no reading) | 113 | too few |
| E | 23 | 229 | 1.0000 | 1.0202 (no reading) | 1 | too few |

- **E1 is supported on S, narrowly.** On the 137 solved pairs, P's seconds per evaluation are 1.1045 times B's. The bound is 1.10, so
  the margin is 0.0045. On the same pairs P's seconds are 0.992 times B's: P pays more per evaluation, needs fewer evaluations, and
  takes the same time per solved run.
- **E2 is "too few" in every group**, so no E2 reading is drawn (prereg §3: a cell under 10 pairs supports nothing, and E2 needs all
  three conditions).
  - S has 5 unsolved pairs.
  - H\S has 113 unsolved pairs but only 9 solved pairs, so condition 3 cannot be read.
  - E has 1 unsolved pair.
- **Described, not read:** on the 113 unsolved pairs of H\S, P/B seconds is 1.074, under the 1.10 of condition 1. c_cand(P) /
  c_eval(B) is 0.871, outside the [0.95, 1.05] of condition 2. The median P skipped count is 6,038. So the numbers that exist do not
  look like E2. Without a reading, that is a description only.
- The slowdown is therefore **not explained by E2 on these data**, and E1 explains it only on solved stratum runs, where there is
  no net slowdown.

## Cells (median per run; n = runs)

| Group, arm, state | n | seconds | evals | c_eval | skipped (P) | c_cand (P) |
|---|---|---|---|---|---|---|
| S, B solved | 137 | 39.0 | 1,803 | 0.0189 | | |
| S, B unsolved | 10 | 126.35 | 15,000 | 0.0084 | | |
| S, P solved | 142 | 38.9 | 1,463 | 0.0256 | 253.5 | 0.0192 |
| S, P unsolved | 5 | 234.8 | 15,000 | 0.0157 | 16,925 | 0.0074 |
| H\S, B solved | 9 | 210.2 | 7,388 | 0.0182 | | |
| H\S, B unsolved | 145 | 194.3 | 15,000 | 0.0164 | | |
| H\S, P solved | 39 | 334.6 | 2,268 | 0.1863 | 4,726 | 0.047 |
| H\S, P unsolved | 113 | 317.2 | 15,000 | 0.032 | 6,038 | 0.0178 |
| E, B solved | 229 | 2.0 | 109 | 0.0299 | | |
| E, B unsolved | 1 | 147.7 | 15,000 | 0.0098 | | |
| E, P solved | 229 | 2.0 | 86 | 0.0406 | 3 | 0.0394 |
| E, P unsolved | 1 | 152.5 | 15,000 | 0.0102 | 9,782 | 0.0062 |

- Cells with n < 10 (S P unsolved, H\S B solved, both E unsolved cells) are "too few" and carry no reading.
- Runs without a result file (memory kill or wall) have no seconds and enter no median. B / P: S 3 / 3, H\S 66 / 68, E 0 / 0.

## Where the all-run slowdown comes from (description)

- RESULT_Z2_W2N_HARD reported P's median wall at 30.3 s against B's 24.2 s over all runs with a result file.
- In S and in E the paired seconds are 0.99 and 1.00, so the slowdown does not sit there.
- In H\S, P solves 39 runs against B's 9, and P's solved runs there have a median of 334.6 s. Its unsolved runs (317.2 s) are also
  slower than B's (194.3 s, unpaired medians).
- The all-run median mixes these groups and states. *Hypothese:* the all-run slowdown comes mainly from H\S, where P runs longer on
  tasks B gives up on, and not from a higher cost per run on tasks both solve. Testing that needs a new blind set.

## Limits

- No verdict and no test: one set, a post hoc grouping, and the all-run medians were known before the freeze (prereg §3, §4).
- Wall seconds include host load (7 heavy processes, nice 19, load gated below 28 but not constant).
- Memory-killed and wall-stopped runs carry no seconds, so the unsolved medians cover only runs that stopped at the budget. In H\S
  this removes 66 B and 68 P runs.

## How it ran, and who counted first

- **GO and start:** the coordinating session's GO was delivered in this session at 2026-12-24T10:14:30.559Z (transcript).
  `w2n_hard_time.py` was logged in OUT/starts.txt at 10:14:57Z, after the GO. It ran once, as one read-only process under a systemd
  scope (MemoryMax 8G, swap 0, nice 19, OMP_NUM_THREADS 4), with no retry.
- **Output:** time.json, sha256 bf01afde….
- **The coordinating session recounted independently first** and passed it (record sha256 0a0ed6ee…). It found E1 1.1045 on 137
  pairs, P/B 0.9922, H\S unsolved n 113 with P/B 1.0744 and c 0.8713, and E1 in E 1.0202.
  - *Its disclosure:* its first pass defined S as "any seed solved" and got 18 tasks. It corrected this to the frozen rule
    (test medians < CENSOR), which gives 15.
