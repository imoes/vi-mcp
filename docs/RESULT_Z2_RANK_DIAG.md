# Z2 rank diagnostic (step 2 of RESEARCH_Z2_2026-12-31): where the reference clauses rank

**Status: descriptive diagnostic, 2026-12-31 (date -u).** Author: strand 72. Run under the coordinating session's GO for step 2.

**What these numbers are for, and what they are not.**
- blind_z2b and blind_z2h are **spent**: their results are published (RESULT_Z2_W2N_STAGE2, RESULT_Z2_W2N_HARD, 6d3bb915).
- So these counts are a diagnostic for designing the levers of the research note. They are **not evidence for a lever**.
- Any lever claim still has to pass step 3 (a committed gate plan) and step 4 (a preregistration and a fresh, Codex-authored blind
  set).
- They can, however, show that a lever cannot reach the tasks it was aimed at. §3 uses them that way, and corrects the note.

## How it ran

- **Code:**
  - `binder_g/w2n_rank_diag.py` (commit 4ac6403a, sha256 7a90afbf…);
  - report script `binder_g/w2n_rank_diag_report.py` (commit 59dfde66).
  - Both were committed before their output was used.
- **What the script does.**
  - It streams binder-G2's covering-round-1 candidates size by size and never lists them. All positives count as uncovered, and no
    prunes are on.
  - For every reference clause the grammar can express, it counts the bodies ranked ahead of that clause:
    - every body of a smaller size with score > 0;
    - plus the bodies of its own size with a smaller sort key.
  - The sort key is B's own; variant L2 is counted too.
  - Reference clauses with an invented helper predicate cannot be expressed. They are skipped, with the reason named.
- **Validity check:** on the smoke task (blind_z2b saffron, seed 0), the per-size counts equal the stored B run: 5 / 68 / 2,822 /
  44,134.
- **Jobs:** 31 at seed 0. They are the 9 uncovered tasks of blind_z2b and the 19 of blind_z2h, plus the controls clover, cooperage
  and station (covered tasks of the same feature set).
- **Limits:**
  - 6 jobs in parallel;
  - one scope each, with MemoryMax=8G, MemorySwapMax=0, nice 10, OMP_NUM_THREADS=4;
  - a 3,600 s timeout, and the script stops itself at 3,300 s.
- **Times:** started 2026-12-31T11:47:21Z, ended 13:14:51Z.
- **Exits:** 26 with code 0 and 5 with code 137 (killed at the memory cap): aviary, bindery, cannery, harbour and weavery, all in
  blind_z2h.
  - Those five left a progress snapshot (`.part`). Their ranks are **lower bounds** and are marked **partial**.
  - Two exit-0 jobs, indigo and myrtle, stopped at 3,300 s inside size 5. They are **partial** too.
- **Output:** `report.json` sha256 527f3cea…, `jobs.txt` b0d9a2ae…, on the research host.

**What a rank means.**
- It is the number of candidates B would evaluate before this clause in round 1, if no clause were accepted earlier.
- It is an upper bound on the evaluations before that clause in round 1:
  - unsafe and cached candidates cost nothing;
  - an earlier accepted partial clause changes the path.
- For the **second clause** of a union or a recursive definition, the round-1 rank is **not meaningful**: in round 2 the uncovered
  positives, and so the shares, are different. Those rows are reported but not read.
- The budget is 15,000 evaluations per run.

## 1. Single-clause references (the rows that can be read)

| Task | Features | Ref. size | Bodies with score > 0 at smaller sizes | Rank B | Rank L2 | Exit / state |
|---|---|---|---|---|---|---|
| z2b_saffron | inequality, negated_input | 4 | 2,277 | 3,574 | 2,343 | finished |
| z2b_indigo | inequality, negated_input | 5 | 59,112 | ≥ 253,010 | ≥ 207,683 | partial (3,300 s in size 5) |
| z2b_myrtle | inequality, negated_input | 5 | 127,594 | ≥ 206,917 | ≥ 166,629 | partial (3,300 s in size 5) |
| z2h_signalbox_listed | inequality, negated_input | 4 | 2,557 | 2,600 | 2,618 | finished |
| z2h_wheelhouse_marked | inequality, negated_input | 5 | 25,601 | 27,399 | 26,399 | finished |
| z2h_bindery_queued | inequality, negated_input | 4 | 14,618 | ≥ 20,482 | ≥ 20,578 | partial (memory, size 4) |
| z2h_weavery_marked | inequality, negated_input | 4 | 15,383 | ≥ 30,153 | ≥ 22,895 | partial (memory, size 4) |
| z2h_archive_marked | inequality, positive_only | 4 | 4,405 | 6,891 | 7,071 | finished |
| z2h_cannery_tagged | inequality, positive_only | 4 | 17,540 | ≥ 23,676 | ≥ 17,583 | partial (memory, size 4) |
| z2h_aviary_queued | negated_input | 4 | 12,526 | ≥ 19,885 | ≥ 19,967 | partial (memory, size 4) |
| z2h_harbour_marked | negated_input | 4 | 19,222 | ≥ 54,701 | ≥ 55,038 | partial (memory, size 4) |
| control z2b_clover | inequality, negated_input | 4 | 1,065 | 1,119 | 1,066 | finished |
| control z2h_cooperage_tagged | inequality, negated_input | 4 | 4,092 | 9,024 | 9,140 | finished |
| control z2h_station_listed | inequality, negated_input | 4 | 3,673 | 7,848 | 6,198 | finished |

## 2. The other rows

**Union and recursion: the first clause ranks early.** The second clause's round-1 rank cannot be read (see above).

| Task | First clause: size, rank B | Second clause: size, round-1 rank B (not read) |
|---|---|---|
| z2b_kelp | 3, 1,395 | 4, 34,976 |
| z2b_nettle | 3, 587 | 3, 1,532 |
| z2b_thistle | 2, 6 | 4, 54,893 |
| z2h_fishery_picked | 2, 6 | 4, 42,660 |
| z2h_printshop_chosen | 2, 6 | 5, 693,982 |
| z2h_roastery_noted | 2, 4 | 5, score 0 in round 1 |

nettle is the exception: both of its clauses are size 3 and non-recursive, so both ranks can be read. They are 587 and 1,532, far
inside the budget. Its P runs end at the clause limit, not the budget.

**Skipped, because the reference uses an invented helper predicate:**
- the three class 4 tasks of blind_z2b: hazel, nectar, xanthic;
- six of blind_z2h: boathouse, garden, laboratory, nursery, orchard, ropewalk;
- and saltworks and smokehouse.
- The grammar reaches them only through a NEGSUB core. RESULT_CORE3 measured that route.

**Memory.**
- Five blind_z2h jobs were killed at 8G inside size 4, although this script never lists a size.
- Those tasks have peaks of about 1.95 GiB already after size 3.
- So the growth is not only the listing in `learn_target`: the ranking caches grow as well.
  - Part of the growth is this script's own. Its literal caches live across sizes, and its L2 cache is keyed by the body's positive
    part.
  - So the peaks here are **not** B's peaks.
- Size-4 bodies generated on those tasks: 372,667 to 972,667 (snapshot counts).

## 3. What this says about the levers of RESEARCH_Z2_2026-12-31 (correction)

**The note's §4 counted indigo and myrtle as reachable through L1 + L2. That was wrong.**
- Their references are size 5.
- B ranks 59,112 (indigo) and 127,594 (myrtle) bodies with score > 0 **at smaller sizes alone** ahead of them. That is 4 to 8 times
  the budget, before size 5 starts.
- L2 changes only the order inside a size, and L1 changes no order at all, so neither reaches them.
- The same holds on blind_z2h for wheelhouse (27,399), bindery, weavery, cannery, aviary and harbour. All are at or beyond the budget
  on lower bounds; the lowest, aviary, is ≥ 19,885.
- G solves six of these tasks (indigo, myrtle, wheelhouse, bindery, weavery, aviary) at medians of 195–721.5. The gap is the size-first order itself, which no lever of the note
  changes.

**L2 (code finding only, no literature source) is weak.**
- It moves ranks by at most about a third: saffron 3,574 → 2,343; station 7,848 → 6,198; clover 1,119 → 1,066.
- It makes some ranks worse: archive 6,891 → 7,071; cooperage 9,024 → 9,140.
- It brings no task from beyond the budget to inside it.

**L1 (on-demand generation) has no target left among the tasks it was meant for.**
- Its targets were the runs stopped at the wall or the memory cap. Their references rank beyond the budget anyway, so L1 would turn a
  wall stop into a budget stop.
- The one exception is z2h_archive_marked: rank 6,891, but 7 of its 10 P runs stopped at the wall.
- And the memory result above says that not listing a size would not, by itself, bound the memory.

**Inside the budget, but uncovered:**
- saffron (3,574), signalbox (2,600) and archive (6,891);
- nettle (587 / 1,532);
- the first clauses of the union and recursive tasks (4–1,395).

Their failures in the stored P runs were budget, clause limit, wall and missing seeds, not round-1 rank. That points to:
- the greedy covering path, which is L3's target;
- counterexample restarts;
- for saffron, the 4 unlaunched seeds (4 of its 6 launched runs solved).

**Revised arithmetic for blind_z2b (Hypothese).**
- 31 + saffron (all seeds) + nettle, thistle, kelp (L3, if the combine step finds their unions) gives at most 35.
- That needs **all four** to succeed and no task to be lost.
- indigo and myrtle are out of reach for every lever of the note.
- On blind_z2h the ceiling with L3 is lower still; RESEARCH §4 already showed that class 4 would be needed there.

## 4. Recommendation to the coordinating session

1. **Do not build L1 now.** Its gate (a byte-identical reproduction) would cost work, and the diagnostic shows no task where it could
   change coverage except archive.
2. **Drop L2** as a coverage lever. It has no literature source and no task brought inside the budget.
3. **L3 is the only lever left with targets.** nettle, thistle and kelp on blind_z2b, and signalbox, fishery, printshop and roastery
   on blind_z2h, all rank early in round 1. It reaches 35 on blind_z2b only if all four of saffron, nettle, thistle and kelp succeed.
4. So, under the user's rule ("Z2 may close as not met if the new levers fail"), the remaining question is whether L3 is worth a
   step-3 gate plan, given a best case of exactly 35 on one spent set. That is the coordinating session's and the user's decision.
   Strand 72 would write the gate plan if asked, and otherwise the closing text of RESEARCH §5.
