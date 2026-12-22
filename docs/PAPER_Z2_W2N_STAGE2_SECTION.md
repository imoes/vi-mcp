<!-- Merge text for DIVISION_OF_LABOUR_PAPER.md §2.16 (state after vi-mcp-sr-ct c3675f06), written by strand 72 for a byte-exact
     merge. Three edits, applied in this order.

     EDIT 1, a replacement. The status paragraph of §2.16 (four lines, from "*Status: registered before every counted run" to
     "so §3 does not use them.*") is replaced by the block between BEGIN NEW 1 and END NEW 1.

     EDIT 2, an insertion. Place: directly before the line "**What this does not show.**" in §2.16. The text is the block between
     BEGIN INSERT and END INSERT, followed by one empty line.

     EDIT 3, a replacement. The two last bullets of "What this does not show" (from "- **The sets are spent.**" to "P solves 0 of 40
     pairs in stage 1.") are replaced by the block between BEGIN NEW 3 and END NEW 3.

     Source: docs/RESULT_Z2_W2N_STAGE2.md (c6a46f72), accepted by the coordinating session. -->

BEGIN OLD 1
*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81). Stage 1 and the window test are development: all three sets were already spent. The confirmatory test
is stage 2 on a new blind set, which is not opened. The coordinating session counted each result first, with its own run of the frozen
scorer. The run outputs are not in the examiner artifact, so §3 does not use them.*
END OLD 1

BEGIN NEW 1
*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81; amendment 3 for stage 2, frozen 4f9adee9). Stage 1 and the window test are development: all three sets
were already spent. The confirmatory test is stage 2 on the new blind set blind_z2b; it has run and is reported below. The coordinating
session counted each result first, with its own run of the frozen scorer. The run outputs are not in the examiner artifact, so §3 does
not use them.*
END NEW 1

BEGIN INSERT
**Stage 2, the confirmatory test on blind_z2b** (amendment 3, frozen 4f9adee9; docs/RESULT_Z2_W2N_STAGE2.md; 40 new tasks; seeds 0–9).
- **Who wrote the set.** Another session wrote blind_z2b from a task grammar and sealed its class file. Strand 72 saw only task names
  until the coordinating session had recounted the result.
- **The arms.**
  - B, P and gp2 U (G) were run, all with the solver fix.
  - The pair B-seen/P-seen was added as a reported measure, not a verdict.
  - The 40 shadow runs on seed 0 test soundness.
- **Validity holds.**
  - Every ok run of every arm went through the fix, G included, and no solver call hit a real timeout (the fix's counters). The 41
    job-level wall stops below are a different thing.
  - The shadow runs show 0 soundness violations (F3), on 39 of 40; the 40th hit the wall.

| | B | P | G |
|---|---|---|---|
| coverage (task median < 15,100) | 29 | 31 | 21 |
| pairs solved (of 400) | 193 | 203 | 214 |
| median wall per run | 5.2 s | 4.9 s | — |

| falsifier | rule | value | holds? |
|---|---|---|---|
| F1-Cov | C(P) ≤ C(B) | 31 vs 29 | no |
| F1-Eff | sign p > 0.05 or median P/B > 0.9 on co-covered tasks | 29 co-covered, P faster on 22, slower on 1, p = 2.9·10⁻⁶, ratio 0.916 | **yes** |
| F2 | harm > 3 | 1 | no |
| F4 | median wall P > 2 × B | 4.9 vs 5.2 s | no |

- **H-Eff fails; H-Cov is not falsified.**
  - The efficiency claim fails through its ratio clause alone. P is faster than B on 22 of 29 co-covered tasks and slower on one, but
    its median ratio, 0.916, lies above the frozen bound of 0.9.
  - The coverage claim stands. P covers 31 tasks and B 29, and B covers no task that P does not.
  - "Cutting is harmless" stands: harm is 1 task, z2b_iris, where both arms solve, B at median 114.5 and P at 216.0.
  - "Not falsified" is not "confirmed".
- **The deadline cut the binder runs short.** 579 of the 1,640 binder jobs were never launched before the 16 h deadline.
  - The binder arms have seeds 0–5 complete, seed 6 partial and seeds 7–9 missing; G has all 10 seeds.
  - Every missing run, and each of the 41 runs stopped at the wall, counts as CENSOR, as registered. Nothing was restarted.
  - *Hypothese:* the unequal seeds move the ratio and the comparison with G. How far is not known, and the frozen reading is not
    reinterpreted.
- **The pair, reported only.**
  - B-seen → P-seen: coverage 27 → 28, harm 0, median ratio 0.896.
  - M1 held on 206 of 206 rows.
- **Per class, after unsealing** (descriptive):

  | class | coverage B / P / G | median P/B |
  |---|---|---|
  | 1 positive only | 4 / 4 / 1 | 0.960 |
  | 2 negated input | 4 / 4 / 3 | 0.873 |
  | 3 negated helper | 4 / 4 / 0 | 0.875 |
  | 4 nested negation | 1 / 1 / 0 | 0.922 |
  | 5 recursion, union | 4 / 4 / 2 | 1.000 |
  | 6 inequality | 4 / 4 / 4 | 0.800 |
  | free (16 tasks) | 8 / 10 / 11 | 0.884 |

  - P's two extra tasks, z2b_acorn and z2b_lupin, are both in the free class.
  - On z2b_acorn, B had two wall stops (seeds 2 and 5) that P did not.
  - P accepted the same clauses as B on 200 of 240 pairs where both have a result.
- **Two corrections on the record.**
  - Strand 72 first reported 154 and 163 missing result files for B and P. The coordinating session caught the miscount; the scorer's
    file gives 151 and 158.
  - The coordinating session first gave its check window as an estimate. Its tool log shows that the GO preceded every reading.

END INSERT

BEGIN OLD 3
- **The sets are spent.** Nothing here is about the blind stage 2 set.
- **The prunes do not reach class 4** (§2.15): on blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1.
END OLD 3

BEGIN NEW 3
- **Stage 2 is one blind set** with unequal seeds between the binder arms and G (above). A failure of H-Eff there is a failure on that
  set under those conditions, not a law.
- **The prunes barely reach class 4** (§2.15): on blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1. On blind_z2b's four,
  B and P each cover 1 and solve 5 pairs.
END NEW 3
