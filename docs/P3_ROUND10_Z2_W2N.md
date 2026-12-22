# P3 update, round 10: Z2 is not closed; W2N stage 1 (for docs/DIVISION_OF_LABOUR_PAPER.md)

Written 2026-12-11 for the paper's writer, who integrates it. Nothing here changes a frozen document.

**Before you start:**
1. Apply round 9 (docs/P3_ROUND9_Z2_END.md, 3a222a1b) first, after rounds 7 and 8 as it says. This round **corrects** round 9 in several
   places and adds §2.16.
2. **The correction.** Round 9 says that Z2 ended on 08.12.2026. That is wrong. On 10.12.2026 the user corrected it: Z2 is **not**
   closed, and the decision of 04.12.2026, "research and keep trying", stands. The rule "two failed tries end an approach" ended two
   *approaches* on 08.12. (binder-G as the Z2 winner, and the hashed learned library L-DEV), not the goal. Source:
   docs/RESEARCH_Z2_2026-12-10.md, context paragraph; docs/Z2_CLOSED.md carries a correction note at its top.

---

## A. Header, "Added after the cutoff" list

Replace "the end of goal Z2 (§2.15, state 08.12.2026)" with

the learned rule library and CORE3 (§2.15, state 08.12.2026); goal Z2 reopened, and W2N stage 1, a pruned search (§2.16, state 11.12.2026)

## B. §0 item 2

**B1. Replace** the bullet "**Goal Z2 was not met, and work on it was stopped on 08.12.2026 by the user.**" **with**

   - Goal Z2 is not met. Two approaches ended on 08.12.2026; the goal itself stays open (user, 10.12.2026).

**B2. Add after it**

   - A pruned binder, which skips candidates that failed checks show cannot help, passes a development gate on three spent sets by one
     task per set (pre-registered; recounted within the project; §2.16, state 11.12.2026).
     - The gain cannot be credited to the prunes alone. The binder counts its look-ahead window in evaluations, so skipped candidates
       widen the window. In 11 of 30 runs on the gained tasks, that wider window is the only difference from the unpruned search.
     - The confirmatory test on a new blind set has not run.

## C. §0.1 evidence map: add one row

| claim group | sections | package | verification level |
|---|---|---|---|
| W2N stage 1: three prunes in binder-G2, on three spent sets | §2.16, §0 item 2 | — (not yet in the artifact) | **development, recounted by the coordinating session**: the frozen scorer rerun byte-identically (score_stage1.json 468088d2…; gate 26fd12d6). The three diagnostics after the gate were counted by it first, from sha256 lists, before strand 72 read a number (result 5e579471) |

## D. §2.0, RQ2, Results

Replace the last sentence, "Goal Z2 ended unmet on 08.12.2026.", with

  Z2 is unmet and open. A pruned binder gains one task on each of three spent sets, but part of that gain comes from a wider look-ahead
  window, not from the prunes (§2.16, development).

## E. §2.10, "Answer for Z2" (round 9, E2)

Replace the last sentence, "That was not met either, and Z2 was stopped on 08.12.2026 (§2.15).", with

  That was not met either (§2.15). Two approaches ended on 08.12.2026; the goal stays open, and a third approach is in development
  (§2.16).

## F. §2.15 (from round 9)

**F1. Title:** replace "… and the end of goal Z2 (added 08.12.2026)" with "… (added 08.12.2026, corrected 11.12.2026)".

**F2. Replace the paragraph "The end of Z2. …" with**

**Two approaches end, the goal does not.** On 08.12.2026, on our proposal, the user stopped the library approaches: three attempts in a row
had missed bars fixed beforehand, and both sets are spent. binder-G2 without a library stays the default (docs/Z2_CLOSED.md, cfb00b28). A
first version of this section said that goal Z2 ended there. That was wrong: on 10.12.2026 the user corrected it, and the goal stays open
(§2.16).

## G. New subsection after §2.15

### 2.16 W2N: cutting where failures show there is nothing to find (development, added 11.12.2026)

**Question.** Published learners from failures (Popper, Hempel, Disco, NOPI) prune their hypothesis space with constraints learned from
failed candidates. Does a pruned binder-G2 solve more tasks within the same budget?

**Design.** Pre-registered and frozen before any stage 1 run (docs/PREREG_Z2_W2N.md, 55c0ef84). Three prunes, all of them pure code:
- p1 skips a body that specialises a body which covered nothing in the current round (learning from failures);
- p2 skips a body that generalises an inconsistent one, including NOPI's flipped case for negated sub-conjunctions;
- p3 skips bodies whose positive literals cannot hold together on any training world (Disco-style property bans).

Stage 0 checked soundness in a shadow mode, which evaluates every flagged candidate and counts a violation when a skip would have lost
coverage or a consistent clause. The result was 0 violations in 119 of 120 runs; one run hit the wall in both arms. Stage 1 compared P
(pruned) with B (binder-G2) on the 40 tasks × 10 seeds of each of three **spent** sets. The gate needed a gain on at least two sets, harm on
at most 3 tasks per set, and no violation.

**Result: the gate passes by the smallest margin** (docs/Z2_W2N_STAGE1_GATE.md, 26fd12d6; recounted by the coordinating session).

| Set | Tasks solved, B → P | Gained task | Harm | Median ratio P/B | Z2 count, B → P |
|---|---|---|---|---|---|
| g8e | 30 → 31 | webshop_coupon_scope | 1 | 1.000 | 14 → 16 |
| g8h | 33 → 34 | matchmaking_pairs | 2 | 0.938 | 18 → 22 |
| blind_z2 | 34 → 35 | bonsai_queued | 0 | 0.901 | 23 → 24 |

- p1 skips most: about 77–79 % of the would-be evaluations on g8e and g8h, 24 % on blind_z2. Most of that saving lies in runs that stay
  unsolved, so the median effort barely moves.
- The class with nested negation (class 4) stays at 0 of 40 pairs. Cutting cannot create a clause shape the binder does not generate.
- Wall time per run is unchanged.

**Why the gain is not the prunes' alone (three descriptive diagnostics, not pre-registered; result 5e579471).**
- The shadow of stage 0 evaluates every candidate, so it walks the unpruned path. Its soundness result therefore holds for **B's** path,
  not automatically for P's.
- A shadow run with P's whole path as its budget reproduced P in 18 of the 30 runs on the gained tasks, with 0 violations.
- In the other 12, the cause is in the code: binder-G2 keeps looking for a better clause for 100 *evaluations* after its first consistent
  one, and a skipped candidate costs none of them. So P's look-ahead reaches further down the ranking than B's.
- A diagnostic copy of the binder, with one line changed so that the shadow counts its window as P does, reproduced P in 11 of those 12
  runs, again with 0 violations. One run stays unexplained.
- So soundness on P's own path is shown for 29 of 30 runs. And in 11 runs the wider window is the **only** difference between P and the
  unpruned search.
- The stage 1 gain therefore mixes two effects, freed budget and a wider window. Telling them apart needs B with a larger window, which
  is a new question with its own registration.

**Against the literature.** Popper searches programs "of increasing size" and returns an optimal, that is smallest, solution if one
exists. Its constraints learned from failures are proven never to prune an optimal solution (Cropper and Morel, Machine Learning 2021,
arXiv 2005.02259v3: §4, "To learn optimal solutions (Definition 14), Popper searches for programs of increasing size."; §4.5, Lemma 2 "Popper never prunes optimal solutions" and
Theorem 4.1 "Popper returns an optimal solution if one exists"). The guarantee holds under a termination assumption, stated in §4.5 as "the results in this section only hold when every hypothesis in the hypothesis space is guaranteed to terminate", with footnote 12: "In practice, such as in our experiments on learning list transformation programs, we enforce a timeout when testing programs, i.e. we assume that every solution terminates before the timeout."
Hocquette and Cropper (arXiv 2503.07554v1, §1 and §4) rely on the same guarantee: Popper "is guaranteed to find an optimal hypothesis",
and without a timeout it learns "a hypothesis minimising the cost function within the search space" (§5.3). In such a search, pruning
changes how much is searched, not which answer comes back. binder-G2 is greedy: it accepts the best clause inside a window counted in
evaluations, so pruning also changes *which* clause it accepts. That interaction cannot arise in Popper's design. We found no source
that measures it for greedy covering learners (Hypothese; one targeted search, 11.12.2026).

Reading status (11.12.2026): in 2005.02259v3, §1, §2.1, the start of §4 and §4.5 (Lemma 2, Theorem 4.1, footnote 12) were read in the
paper's own text; the rest was not. In 2503.07554v1, §1, §4 and the quoted sentence of §5.3 were read in the paper's own text; the rest
was not.

**What this does not show.** It does not show that the prunes improve rule search. Stage 1 is development on spent sets, and the
confirmatory stage 2 on a new blind set has not run. As frozen, stage 2 would compare P with B including the window confound.

## H. §4, Threats to validity: add

- W2N (§2.16): stage 1 ran on three spent sets. The gain is confounded with the look-ahead window. The three diagnostics were not
  pre-registered (their read-outs were fixed before their output). One run, matchmaking_pairs seed 0, is unexplained, and the run files
  keep only the last attempt after counterexample restarts.

**Reproduction limits, "… are not yet in the examiner artifact":** add W2N stage 1 and its diagnostics (§2.16).

## I. Where each number is (branch sr-z2-w2n; data files identified by sha256)

| numbers | document | commit | file, sha256 |
|---|---|---|---|
| prereg, frozen file list | docs/PREREG_Z2_W2N.md | 55c0ef84 | docs/PREREG_Z2_W2N.sha256 3197f844… |
| stage 0: 0 violations in 119/120 | docs/PREREG_Z2_W2N.md, "Stage 0 result" | 55c0ef84 | w2n_stage0_report.json (copy in binder_g) |
| stage 1: coverage, harm, ratios, Z2 counts | docs/Z2_W2N_STAGE1_GATE.md | 26fd12d6 | score_stage1.json 468088d2… |
| diagnostics: 30/30, 18/30, 11/12, 29 of 30, 0 violations | docs/RESULT_Z2_W2N_STAGE1.md | 5e579471 | w2n_diag_fullpath_report.json 63d4c1e0…, w2n_diag_lookdiag_report.json 362ea4e6… |
| the window mechanism | research/symbolic_regression/binder_g/binder_g2_w2n.py :74, :840, :868–870, :885–886 | 55c0ef84 | — |
