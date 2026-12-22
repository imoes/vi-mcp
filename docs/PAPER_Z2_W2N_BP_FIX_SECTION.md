<!-- Merge text for DIVISION_OF_LABOUR_PAPER.md §2.16 (docs/PAPER_Z2_W2N_SECTION.md, e8cac1c7), written by strand 72 for a
     byte-exact merge. Two edits, applied in this order.

     EDIT 1, an insertion. Place: directly before the line "**What this does not show.**" in §2.16. The text is the block between
     the markers BEGIN INSERT and END INSERT, followed by one empty line.

     EDIT 2, a replacement. The block between BEGIN OLD and END OLD (four lines, in "What this does not show") is replaced by the block
     between BEGIN NEW and END NEW.

     Source: docs/RESULT_Z2_W2N_BP_FIX.md. -->

BEGIN INSERT
**The stored arms rerun under the fix** (amendment 2, frozen 9eb9c39f; docs/RESULT_Z2_W2N_BP_FIX.md; seeds 0–4; 1,200 runs). Stored B and
P went through the unfixed wrapper, so the user had them rerun with the fix. The plan also stated in advance a test of *H*.
- **Validity:** every ok run went through the fix, and M1 again held on 518 of 518 pairs.
- **Case A again, now with every arm fixed.** Every gate, coverage, gained task, harm count and median ratio of C2–C5 equals the window
  test above. The stage 1 contrast on seeds 0–4 (C3) passes as stored.
- **H is not falsified.** H would have been falsified if fixed B covered bonsai_queued (a defect artifact) or if fixed P did not.
  Neither happened:
  - fixed B solves the task in 2 of 5 seeds, with median 15,100;
  - fixed P solves it in 5 of 5 seeds, with median 938.
  - Both equal the stored runs seed by seed.
  - This is not a confirmation: the window part of H rests on B-wide and P-seen, which were known before the test, and B's margin is one
    seed.
- **The reruns reproduce the stored runs almost exactly.**
  - Of 1,175 rows with both files, 1,173 are identical.
  - The two exceptions are stored P runs: g8h matchmaking_pairs s0 and blind_z2 sheepfarm_listed s4.
    - The stored run accepted the right clause and then restarted until its budget was spent, with 11 and 82 counterexamples.
    - The fixed run solved at once, at 1,284 and 187 evaluations.
  - *Hypothese:* these two stored runs were hit by the defect. The stored P runs recorded no solver counters, so this is not counted as
    a hit.
  - Neither row moves a task median.
- **The solver counters:** 7 early returns in 2.27 M calls, all absorbed, and no real timeout.

END INSERT

BEGIN OLD
- **The stored arms were not rerun.** Stored B and P went through the unfixed wrapper, so C2–C5 compare with them.
  - An exposure audit found 0 timeout flags in the stored B runs of g8h and blind_z2; for g8e B and for all P runs, hits cannot be
    measured from the logs (docs/Z2_SOLVER_TIMEOUT_AUDIT.md, cfef0de9).
  - Stored B and the fixed B-seen agree on every task median of every set.
END OLD

BEGIN NEW
- **Seeds 5–9 of stage 1 stay unfixed.** Only seeds 0–4 of stored B and P were rerun under the fix. The stage 1 gate on seeds 0–9
  stands as counted, and so do the stage 0 shadow runs and the stage 1 diagnostics.
- **Missing runs.** In both reruns, 20 runs of the gate's two excluded g8e tasks were killed at the memory limit, and 5 hit the wall.
  One wall, blind_z2 scriptorium_chosen s2, falls in B only, as it did in the stored runs. A missing run counts as CENSOR.
END NEW
