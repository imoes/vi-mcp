<!-- Merge text for DIVISION_OF_LABOUR_PAPER.md §2.16 (state on clingo-think d564074d, file sha256 4f71c712…), written by strand 72
     for a byte-exact merge. Edits 1–4 are the section; edits 5–8 are optional and keep §0, §0.1, §2.0 and §4 consistent with it.
     Apply in this order.

     EDIT 1, a replacement. The status paragraph of §2.16 (five lines, from "*Status: registered before every counted run" to
     "so §3 does not use them.*") is replaced by the block between BEGIN NEW 1 and END NEW 1.

     EDIT 2, an insertion. Place: directly before the line "**What this does not show.**" in §2.16. The text is the block between
     BEGIN INSERT 2 and END INSERT 2, followed by one empty line.

     EDIT 3, a replacement. The last bullet of "What this does not show" (from "- **The prunes barely reach class 4**" to "B and P each
     cover 1 and solve 5 pairs.") is replaced by the block between BEGIN NEW 3 and END NEW 3.

     EDIT 4, an insertion into the References. Place: directly after the entry that ends "(verified via arxiv.org/abs/2005.02259)."
     (Cropper & Morel 2021). The text is the block between BEGIN INSERT 4 and END INSERT 4.

     EDITS 5–8 (optional, for session 94): four places outside §2.16 still say the confirmatory stage is not opened. Each OLD block is
     the exact current text; each NEW block replaces it.

     Sources, every number below:
     - docs/RESULT_Z2_W2N_HARD.md (source commit 6d3bb915; public export 66e3bd61);
     - docs/RESULT_Z2_W2N_MEM.md and docs/RESULT_Z2_W2N_HARD_TIME.md (source commit b0ec7c46; public export b4462f62);
     - design facts from docs/PREREG_Z2_W2N_HARD.md (frozen 67f0e067), docs/PREREG_Z2_W2N_MEM.md and
       docs/PREREG_Z2_W2N_HARD_TIME.md (frozen 7ddafca9).
     All three results were recounted first by the coordinating session. Items the RESULT marks "not recounted by the coordinator"
     are marked so below. -->

BEGIN OLD 1
*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81; amendment 3 for stage 2, frozen 4f9adee9). Stage 1 and the window test are development: all three sets
were already spent. The confirmatory test is stage 2 on the new blind set blind_z2b; it has run and is reported below. The coordinating
session counted each result first, with its own run of the frozen scorer. The run outputs are not in the examiner artifact, so §3 does
not use them.*
END OLD 1

BEGIN NEW 1
*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81; amendment 3 for stage 2, frozen 4f9adee9; PREREG_Z2_W2N_HARD, frozen 67f0e067; the follow-ups
PREREG_Z2_W2N_MEM and PREREG_Z2_W2N_HARD_TIME, frozen 7ddafca9). Stage 1 and the window test are development: all three sets were already
spent. The confirmatory tests are stage 2 on the blind set blind_z2b and the hard-stratum test on the blind set blind_z2h; both have run
and are reported below. The two follow-ups only read existing runs; the time follow-up is exploratory. The coordinating session counted
each result first, with its own code. The run outputs are not in the examiner artifact, so §3 does not use them.*
END NEW 1

BEGIN INSERT 2
**The hard stratum, a new confirmatory test on blind_z2h** (PREREG_Z2_W2N_HARD, frozen 67f0e067; docs/RESULT_Z2_W2N_HARD.md, 6d3bb915;
60 new tasks; test seeds 0–9, classification seeds 10–14).
- **Why.** Stage 2 failed H-Eff narrowly, at a median ratio of 0.916. A post hoc note on stage 2 found that the saving grows with B's
  search length: by tercile of B's evaluations, P/B was 1.000, 0.948 and 0.833. The preregistration turns that pattern into one
  prospective claim, tested on a set nobody had seen.
- **H-Eff-hard.** On tasks that are hard for B, P needs fewer evaluations than B. "Fewer" keeps both clauses of F1-Eff: on the stratum
  tasks both arms cover, the exact one-sided sign test gives p ≤ 0.05 **and** the median P/B is ≤ 0.9. The bound 0.9 was kept on purpose,
  so the goalposts did not move after 0.916.
- **The stratum was fixed before the set existed.**
  - A task is hard when B's classification value is at least N evaluations.
  - N is the smallest B task value in the top third of the B-covered tasks of four spent sets (seeds 0–4). It came out at
    **N = 390**. The coordinating session read and recounted N before the author saw it.
  - Membership uses classification seeds 10–14 that enter nothing else. So a task cannot enter the stratum because of an unlucky B
    run that is also in the test, and selection cannot produce the effect.
  - Fewer than 10 tasks in the test would have given the named third state "undecided".
- **The set and the run.**
  - A fresh author run wrote blind_z2h from a pinned brief. Two strict reviews followed, and the coordinating session froze the
    set and sealed its class file.
  - B, P, G (gp2 U) and a shadow sample ran with the solver fix and with no deadline: 1,560 binder jobs in 42.37 h.
  - The coordinating session counted first, starting from a checksum list over 7,697 output files that was written before any
    output was read. The class file was unsealed only after its recount, and its sha256 equalled the seal.

| primary test (stratum from seeds 10–14, N = 390) | value |
|---|---|
| stratum tasks (of 60) | 37 |
| S: stratum tasks both arms cover on seeds 0–9 (n_S) | 15 |
| P below B / above B / tie | 14 / 0 / 1 |
| exact one-sided sign test (tie dropped) | p = 6.10·10⁻⁵ |
| median P/B over S | **0.8904** |
| F1-Hard (p > 0.05 or median > 0.9) | **false** |
| C6: stratum tasks B covers and P loses / P covers and B does not | 0 / 3 |

- **H-Eff-hard is not falsified on blind_z2h, with 0 lost stratum tasks.**
  - P gains three stratum tasks: z2h_bakery_queued, z2h_granary_listed and z2h_theatre_tagged.
  - "Not falsified" is not "confirmed".
- **The ratio clause holds by a narrow margin.**
  - The median is the 8th of 15 sorted ratios, 0.8904; the 9th is 0.9015.
  - If one task moved from below 0.9 to above it, the median would be 0.9015 and F1-Hard would hold.
  - The sign clause is far from its bound.
- **The controls.**
  - **C1, selection:** B on seeds 0–9 over B on seeds 10–14 has a median of 0.9714 over 13 tasks. A stratum chosen on the test
    seeds would have flattered P by about 3 %.
  - **C2, membership from seeds 0–9:** 38 stratum tasks, n_S 16, P below B on 15, above on 0, 1 tie, p = 3.05·10⁻⁵, median 0.8960.
    That is the same verdict.
  - **C3, mechanism** (scorer output, not recounted by the coordinator): on the 137 co-solved pairs in S, the median of
    (P.evals + P.skipped)/B.evals is 1.0046, and the accepted clauses are the same on 135. Each skip still saves about one
    evaluation, as in stage 2.
- **Over all tasks** (reported, not tested; seeds 0–9).
  - **Coverage** is B 38, P 41 and G 40.
  - **C4** (scorer output, not recounted): median P/B 0.937 over the 38 co-covered tasks, P below B on 27 and above on 1, with 10 ties.
    It would fail the 0.9 bound, as stage 2 did. The saving reaches the bound on the hard tasks and is too small over all tasks,
    which is the pattern the stratum was built to test.
  - **F2** is false: harm on 1 task, z2h_papermill_chosen (not recounted).
  - **F3** is clean: 0 violations on 54 of 60 shadow runs. Of the 6 missing runs, 5 were memory kills and 1 hit the wall.
  - **Validity:** bad 0 in every arm. 157 early solver returns were absorbed, all in G, and no call hit a real timeout.
- **F4 is false, but P is slower per run than B:** median wall 30.3 s against 24.2 s (1.25×). In stage 2 it was 4.9 s against 5.2 s.
- **Memory, not time, is now the main reason a job gives no result.**
  - Of 1,560 binder jobs, 1,381 ended ok, 149 were killed at the 8 GB memory cap and 30 stopped at the 3,600 s wall. Stage 2 had 0
    memory kills and 41 wall stops.
  - The two arms are hit about equally: B test seeds 55 memory and 14 wall, P 60 and 11.
  - Every such job counts CENSOR, as frozen.
- **Class 4 (nested negation) stays out of reach.** Neither binder arm covers any of its 6 tasks. All 6 are in the stratum, so none is in
  S. G solves 9 of its 60 pairs and covers none of its tasks. P's three gained stratum tasks are in classes 2 and 6 (descriptive, after
  unsealing; not recounted).
- **One correction on the record.** The coordinating session's first count found 61 distinct task ids among G's exit lines, because it
  read two workers' end-marker lines as a task. The result files have 60.

**Two follow-ups on existing runs** (PREREG_Z2_W2N_MEM and PREREG_Z2_W2N_HARD_TIME, frozen 7ddafca9). Both were written after the hard
result and read only runs that already existed. Each ran once, after the coordinating session's GO; strand 72's session transcript
dates the GO before the first command. The coordinating session recounted both first.

*Memory* (docs/RESULT_Z2_W2N_MEM.md, b0ec7c46). It is descriptive: no hypothesis is tested for a verdict, and the readings have
thresholds fixed in advance.
- **Data.** It uses the development sets g8e, g8h, blind_z2 and blind_z2b only, and never blind_z2h. Each job's peak comes from the
  cgroup memory peak that systemd logs when the job's scope ends.
- **Task size** is held_atoms: the atoms of the verification domain plus the median over seeds of the training and stress worlds.
  It is computed from the task file before any peak was read.

| reading (n) | g8e | g8h | blind_z2 | blind_z2b |
|---|---|---|---|---|
| R1 Spearman ρ, task size vs B's median peak (40 tasks each) | 0.160 | 0.462 | 0.508 | 0.398 |
| R2 median P peak / B peak, pairs with both runs ok and both peaks logged | 1.000 (134) | 0.9997 (158) | 0.9955 (149) | 0.9976 (227) |
| R3 ok runs with a peak ≥ 6 GiB | 0 of 378 | 0 of 398 | 0 of 399 | 12 of 491 |

- **P costs no extra memory.**
  - R2 reads "no extra memory" (≤ 1.05) on every set.
  - No pair has one arm killed by memory and the other ok. All 20 memory kills fall on 10 g8e pairs where both arms were killed.
- **Task size drives peak memory only weakly.** Pooled over 160 tasks, ρ is 0.392, which reads "weak" (0.3–0.5). Only blind_z2 reaches
  the bound of 0.5, at 0.508. On g8e, ρ is below 0.3.
- **On blind_z2b, class 4 fails by the evaluation budget, not by memory.** B and P each solve 5 of its runs and stop 21 at the budget,
  with 0 memory kills and 0 wall stops.
- **A named limit: the logging threshold is not memory alone.**
  - Ok jobs without a logged peak entered as 0, below every logged value; memory-killed jobs entered at the cap.
  - Yet 920 of the 1,923 logged peaks lie under 80 MiB, so systemd also logs short jobs for their CPU time.
  - So R1's lowest ranks are uncertain. R2 and R3 are unaffected.
- **The question "does the evaluation count at stop drive memory" is not answered.** It had no reading fixed in advance, and it was
  not computed afterwards.
- **For comparison only, not as support:** Moito (Johnson et al. 2024) ran under an 8 GiB memory limit and reports that its pruning
  needed "less memory" on benchmarks both configurations solve.

*Time per evaluation* (docs/RESULT_Z2_W2N_HARD_TIME.md, b0ec7c46). It is **exploratory and post hoc** over the closed blind_z2h
outputs, and it cannot change the result above.
- **The question:** why is P slower per run when it needs fewer evaluations? There are two explanations:
  - **E1, the check costs time.** Moito explains its own slowdowns the same way, citing Guria et al. 2023: "computing an abstract
    semantics and checking whether every partial program can be pruned can be more expensive than simply exploring the search space,
    especially if few programs are pruned".
  - **E2, unsolved P runs see more candidates.** The budget counts only evaluated candidates, so a P run that skips goes on longer
    before it stops.
- **Groups:** S (15 tasks), the other stratum tasks H\S (22) and the tasks outside the stratum E (23). A cell under 10 pairs supports
  no reading.

| group | solved pairs | P/B seconds, solved | P/B seconds per evaluation, solved (E1) | unsolved pairs | E2 |
|---|---|---|---|---|---|
| S | 137 | 0.9922 | **1.1045 → E1 supported** | 5 | too few |
| H\S | 9 | 1.0074 | 1.2841 (no reading) | 113 | too few |
| E | 229 | 1.0000 | 1.0202 (no reading) | 1 | too few |

- **E1 holds on S, narrowly** (bound 1.10). P pays about 10 % more per evaluation but needs fewer evaluations, so a solved run takes
  the same time.
- **E2 cannot be read in any group.** In H\S the unsolved pairs suffice (113), but the solved pairs (9) do not.
  - Described only, on those 113 pairs: P/B seconds is 1.0744, under the 1.10 of E2's first condition. P's seconds per seen
    candidate over B's per evaluation is 0.8713, outside E2's band of [0.95, 1.05].
- **Where the all-run slowdown sits** (description):
  - In S and E the paired seconds are 0.99 and 1.00.
  - In H\S, P solves 39 runs and B 9, and P's solved runs there have a median of 334.6 s.
  - *Hypothese:* the all-run 30.3 s against 24.2 s comes mainly from H\S, where P runs on through tasks B gives up on. Testing it
    needs a new blind set.
- **One correction on the record.** The coordinating session's first recount defined S as "any seed solved" and found 18 tasks. It
  corrected this to the frozen rule (test medians below CENSOR), which gives 15.

END INSERT 2

BEGIN OLD 3
- **The prunes barely reach class 4** (§2.15): on blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1. On blind_z2b's four,
  B and P each cover 1 and solve 5 pairs.
END OLD 3

BEGIN NEW 3
- **The prunes barely reach class 4** (§2.15).
  - On blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1.
  - On blind_z2b's four, B and P each cover 1 and solve 5 pairs, and the other 21 runs stop at the evaluation budget.
  - On blind_z2h's six, neither binder arm covers a task.
- **The hard-stratum pass is one set with a narrow margin.**
  - The ratio clause is met by 0.0096, and one task crossing 0.9 would flip it.
  - The pass holds for this set under these conditions; it is not a law.
  - The stratum is defined by B's search length, not by a task property known beforehand. So it gives no rule for predicting where
    P pays off.
  - The form of N's rule (the top third) was chosen knowing stage 2's terciles. The preregistration names this.
- **149 memory kills on blind_z2h count CENSOR.** What the 8 GB cap does to the stratum test is not known.
  - *Hypothese:* a task killed in both arms leaves S, so it can neither help nor hurt the sign test.
  - The memory follow-up excludes blind_z2h by design, so it cannot explain these kills.
- **gp2 U's 4 GB cap is not the binder's 8 GB cap**, as in every earlier comparison with G.
- **The time follow-up is post hoc on a closed set.** Its E1 reading describes blind_z2h and is not a test.
END NEW 3

BEGIN INSERT 4
- Johnson, Krishnan, Reps, D'Antoni 2024: Automating Pruning in Top-Down Enumeration for Program Synthesis Problems with Monotonic
  Semantics (Moito), arXiv 2408.15822v1 (read in full in the arXiv PDF, 24.12.2026; the quotes in §2.16 rechecked against the PDF
  text, 26.12.2026).
END INSERT 4

BEGIN OLD 5
     - *Added 12.12.2026:* on 10.12.2026 the user corrected this end: Z2 is not closed. Sound prunes for binder-G2 (W2N) pass stage 1
       and a window test, which finds that the prunes help through the budget, not through the window. Both are development on spent
       sets; the confirmatory stage on a new blind set is not opened (§2.16).
END OLD 5

BEGIN NEW 5
     - *Added 12.12.2026:* on 10.12.2026 the user corrected this end: Z2 is not closed. Sound prunes for binder-G2 (W2N) pass stage 1
       and a window test, which finds that the prunes help through the budget, not through the window. Both are development on spent
       sets.
     - *Added 26.12.2026:* two confirmatory tests on new blind sets followed (§2.16).
       - On blind_z2b (stage 2), the efficiency claim failed narrowly (median P/B 0.916 > 0.9) and the coverage claim was not
         falsified.
       - On a hard stratum of blind_z2h fixed in advance, the efficiency claim was not falsified (14 of 15 tasks faster, p = 6.1·10⁻⁵,
         median 0.890 ≤ 0.9, no task lost), by a narrow margin.
END NEW 5

BEGIN OLD 6
| W2N: sound prunes for binder-G2, stage 1 and the window test, on three spent sets | §2.16, §0 item 2 | — (not yet in the artifact) | **development, counted first by the coordinating session** with its own run of the frozen scorer (results 35d9e967 and 21f1053e). The first window run gave no reading because of a solver defect; it is superseded by the valid rerun, not erased |
END OLD 6

BEGIN NEW 6
| W2N: sound prunes for binder-G2, stage 1 and the window test, on three spent sets | §2.16, §0 item 2 | — (not yet in the artifact) | **development, counted first by the coordinating session** with its own run of the frozen scorer (results 35d9e967 and 21f1053e). The first window run gave no reading because of a solver defect; it is superseded by the valid rerun, not erased |
| W2N: stage 2 on blind_z2b and the hard stratum on blind_z2h; the memory and time follow-ups | §2.16, §0 item 2 | — (not yet in the artifact) | **confirmatory (stage 2, hard stratum) and descriptive or exploratory (follow-ups), counted first by the coordinating session** (results c6a46f72 with correction 3a469373, 6d3bb915, b0ec7c46) |
END NEW 6

BEGIN OLD 7
  the user corrected that end on 10.12.2026; sound prunes (W2N) pass their development gates on spent sets, and the blind confirmatory
  stage is not opened (§2.16).
END OLD 7

BEGIN NEW 7
  the user corrected that end on 10.12.2026; sound prunes (W2N) pass their development gates on spent sets. On blind sets, their
  efficiency claim fails narrowly over all tasks (blind_z2b) and is not falsified, narrowly, on a hard stratum fixed in advance
  (blind_z2h) (§2.16).
END NEW 7

BEGIN OLD 8
  levers (§2.11.4), Z1's second reader, the Z1 levers of 11.12.2026 (§2.12) and W2N's stage 1 and window test (§2.16) are not yet in
  the examiner artifact.
END OLD 8

BEGIN NEW 8
  levers (§2.11.4), Z1's second reader, the Z1 levers of 11.12.2026 (§2.12) and W2N's stage 1, window test, stage 2, hard stratum and
  its two follow-ups (§2.16) are not yet in the examiner artifact.
  - W2N, hard stratum (result 6d3bb915): the checksum list over the run outputs, written before any read, has 7,697 entries and
    sha256 99d98af8…; `sha256sum -c` by the coordinating session was clean. hard.json has sha256 1829f139…. The follow-ups' outputs
    are mem_report.json (d5917096…) and time.json (bf01afde…).
END NEW 8
