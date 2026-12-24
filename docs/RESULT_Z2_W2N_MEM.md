# RESULT Z2 W2N MEM: on development data, P costs no extra memory, and task size drives peak memory only weakly

**Status: result note, 2026-12-24 (date -u).** Author: strand 72. Written for the coordinating session, the user and the paper
(session 94 merges any paper text).
- Preregistration: docs/PREREG_Z2_W2N_MEM.md, revision 2, frozen at 7ddafca9 (2026-12-24T10:13:29Z).
  - sha256 8c7921d7…; pin file docs/PREREG_Z2_W2N_MEM.sha256 85dbf067… (9 pinned files).
- Descriptive study: no hypothesis is tested for a verdict (§1). The readings below are the pre-stated ones, with their thresholds.
- Data: development and earlier sets only (g8e, g8h, blind_z2, blind_z2b). **blind_z2h was not used in any form.**

## Readings

| Reading | g8e | g8h | blind_z2 | blind_z2b | pooled |
|---|---|---|---|---|---|
| R1 Spearman ρ, task size vs median B peak (n tasks) | 0.160 (40) | 0.462 (40) | 0.508 (40) | 0.398 (40) | 0.392 (160) |
| R1 reading | does not | weak | task size drives memory | weak | weak |
| R2 median P peak / B peak (n pairs) | 1.000 (134) | 0.9997 (158) | 0.9955 (149) | 0.9976 (227) | — |
| R2 reading | no extra memory | no extra memory | no extra memory | no extra memory | — |
| R3 ok runs with peak ≥ 6 GiB | 0 / 378 | 0 / 398 | 0 / 399 | 12 / 491 (0.024) | — |

- **R1, task size:** task size is held_atoms (§3.2), computed from the task files before any peak was read. Only blind_z2 reaches the
  bound of 0.5, and only narrowly; g8e is below 0.3. Pooled over 160 tasks the reading is "weak".
- **R2, P against B:** "no extra memory" on every set. R2 is conditional on both runs being ok with both peaks logged. The discordant
  counts it must be read with (§1):

  | Set | P memory-killed, B ok | B memory-killed, P ok | both memory-killed | both ok, one below threshold |
  |---|---|---|---|---|
  | g8e | 0 | 0 | 10 | 55 |
  | g8h | 0 | 0 | 0 | 41 |
  | blind_z2 | 0 | 0 | 0 | 50 |
  | blind_z2b | 0 | 0 | 0 | 13 |

  - "P killed, B ok" never exceeds "B killed, P ok", so on no set does R2 understate P's memory cost (flag `understates_P` false
    everywhere).
  - All 20 memory kills in the B and P arms fall on the same 10 g8e (task, seed) pairs, where both arms were killed.
- **R3, near the cap:** only blind_z2b has ok runs within 25 % of the 8G cap.
- **Premise check:** answerable. There are 20 memory kills, and blind_z2b has 12 near-cap runs. As disclosed in the prereg (§1), the
  memory kills were known from the exit-label counts before the freeze.

## Q2, how failed jobs fail

| Set | B solved / budget / memory / wall | P solved / budget / memory / wall |
|---|---|---|
| g8e | 149 / 40 / 10 / 1 | 153 / 36 / 10 / 1 |
| g8h | 164 / 35 / 0 / 1 | 169 / 30 / 0 / 1 |
| blind_z2 | 166 / 33 / 0 / 1 | 174 / 26 / 0 / 0 |
| blind_z2b | 193 / 56 / 0 / 7 | 203 / 39 / 0 / 13 |

blind_z2b by class (class file sha256 checked against the seal 1b0a131b…):
- classes 1, 2, 5 and 6: every run solved in both arms;
- class 3: one budget failure in each arm;
- **class 4 (nested negation): B and P each solved 5 and failed 21 by the evaluation budget, with 0 memory kills and 0 wall stops.**
  So on blind_z2b, class 4 fails by the budget, not by memory;
- free tasks: B 61 solved, 34 budget, 7 wall; P 71 solved, 17 budget, 13 wall.

## Named limit: the logging threshold is not memory alone

This limit was raised by the coordinating session in its recount; the frozen document stays as it is.
- The prereg (§2.1, §3.1) gives below_threshold jobs the value 0, a tie below every logged value, because the smoke test logged
  80 MiB and not 40 MiB.
- But 920 of the 1,923 logged jobs have a peak under 80 MiB (703 of the 1,401 in the B and P arms). 876 are under 64 MiB, and the
  smallest logged peak is 19.1 MiB (peaks.json).
- So systemd also logs a scope for its CPU time, as the smoke test's 2 s CPU scope already showed. A below_threshold job is small, but
  it is **not guaranteed** to lie below every logged job.
- What this touches:
  - **R1:** the bottom ranks are uncertain. A task whose B median falls among the below_threshold runs gets 0 where its true peak may
    lie above some logged small peaks. The size of the effect on ρ is not measured.
  - **R2:** unaffected. Its ratio uses only pairs with both peaks logged.
  - **R3:** unaffected, because it concerns peaks ≥ 6 GiB.

## Other limits

- **Q1 is answered for task size and arm only.** Q1 also names the evaluation count at stop as a possible driver. It has no pre-stated
  reading, and the frozen report script does not compute it, so it is **not reported**. Computing it now would be a post hoc analysis.
- **The peak is the scope cgroup's memory.peak** (§4). It includes page cache charged to the scope, not only the heap.
- **Nothing here explains blind_z2h's 149 memory kills.** blind_z2h was excluded by the user's limit. *Hypothese*, for a later study:
  task size as measured here explains little of the peak on development data (pooled ρ 0.39), and P adds no memory, so the kills on
  blind_z2h are more likely a property of particular tasks than of the P arm. That is not tested here.

## How it ran, and who counted first

- **GO and start, from this session's transcript** (asked by the coordinating session for the record):
  - The coordinating session's GO was queued in this session at 2026-12-24T10:14:28.024Z and delivered at 10:14:30.559Z.
  - The pre-run check (HEAD 7ddafca9, clean tree, pins) was issued at 10:14:37.568Z.
  - The first Step 1 command was issued at 10:14:44.249Z and logged in OUT/starts.txt at 10:14:46Z.
  - So Step 1 started after the GO.
- **The commands**, each run once as one process under a systemd scope (MemoryMax 8G, swap 0, nice 19, OMP_NUM_THREADS 4), with no
  retry:
  - `w2n_mem_journal.py extract` at 10:14:46Z. It gave the same class counts as Step 0: 916 / 284 / 0 and 1,007 / 54 / 0.
  - `w2n_mem_size.py` at 10:14:46Z (4 sets × 40 tasks).
  - `w2n_mem_report.py` at 10:14:57Z.
- **Outputs (sha256):**
  - peaks.json 5ef3feb3…
  - sizes.json 6213ed48…
  - mem_report.json d5917096…
  - OUT/starts.txt e6393d63…
- **The coordinating session recounted independently first** and passed it. Its record has sha256 0a0ed6ee…. It found R1 .160 / .462
  / .508 / .398, R2 ≈ 1.0 on every set, and R3 0 / 0 / 0 / 12 of 491.
