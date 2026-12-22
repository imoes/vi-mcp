# P3 update, round 9: the learned rule library, CORE3 and the end of goal Z2 (for docs/DIVISION_OF_LABOUR_PAPER.md)

Written 2026-12-08 for the paper's writer, who integrates it. Nothing here changes a frozen document.

**Before you start, three things:**
1. **Base copy.** The Z2-HY and Z2-TR results (26 and 27 of 40) are in the copies on symbolic-regression (6eb844a3) and z1-levers (4149bce0),
   in §0 item 2, §0.1, §2.0 and §2.10. **The copy on clingo-think (454126bf) has neither.** z1-levers contains symbolic-regression's
   version plus Z1's end, so it is the better base; clingo-think's own sections (§2.11, §2.13) then have to come in.
2. **Rounds 7 and 8 were never merged.** docs/P3_ROUND7_STEP3_L1S3.md (626f41fd) and docs/P3_ROUND8_STEP3_TIMECAP.md (6b80794a) are complete
   texts for step 3, L1S3 and TIMECAP. No copy of the paper has them, and the paper still calls L1S3 "running". Please apply them first,
   7 then 8. They create §2.14.
3. Then this round. It adds §2.15 and changes the places in A to G.

---

## A. Header, "Added after the cutoff" list: add

the end of goal Z2 (§2.15, state 08.12.2026)

## B. §0 item 2: add after the Z2-HY bullets, before "Externally unverified"

   - Giving the binder a library of rules learned from other tasks made its search worse (pre-registered; recounted within the project,
     not yet in the examiner artifact; §2.15, state 08.12.2026).
     - On g8h the count of tasks below gp2 U falls from 18 to 15 of 40, and the median gets worse on 25 tasks. A learned library still
       beats a random one of equal size (311 against 299 solved runs of 400).
     - On a fresh set, two changes meant to stop the harm both fail: 23 without a library, 14 and 20 with the changed ones.
     - One added clause shape does little harm, but solves 9 of the 40 runs it was made for, and 20 were required.
   - **Goal Z2 was not met, and work on it was stopped on 08.12.2026 by the user.**

## C. §0.1 evidence map: add three rows

| claim group | sections | package | verification level |
|---|---|---|---|
| L-DEV: a learned rule library in binder-G2, on g8h | §2.15, §0 item 2 | — (not yet in the artifact) | **recounted by the coordinating session** with its own script: solved runs, Z2 counts, missing files, the harm count and the gains (score_ldev.json 6ebacc8d…; result 6c08a947). Not recounted: falsifier F5 and the Wilcoxon test, neither of which decides |
| W: two library changes on the fresh set blind_z2 | §2.15, §0 item 2 | — (not yet in the artifact) | **recounted by the coordinating session**: the frozen scorer rerun byte-identically, and Z2 counts, harm and solved runs with its own code (score_w.json 5825d6e1…; result 26b653d3) |
| CORE3: one added core shape, on two spent sets | §2.15, §0 item 2 | — (not yet in the artifact) | **development, recounted by the coordinating session**: the scorer rerun byte-identically, and Z2 counts, harm, solved runs and gained runs with its own script (score_core3.json 7e353047…; result 2558f54a) |

## D. §2.0, RQ2

**Results:** add at the end

  A learned rule library lowers the count on g8h (18 to 15 of 40) and, in three variants, on a fresh set (23 to 16, 14 and 20); one
  added clause shape misses its own bar (§2.15, recounted within the project). Goal Z2 ended unmet on 08.12.2026.

**Answer:** replace the second sentence ("Whether a learned proposer …") with

  Whether a learned proposer finds rules more reliably than the binder is **not answered by the A evidence**. The project's own later
  tests of one 4.8 M from-scratch model do not favour it: used as a search prior it was neutral or harmful in three registered tests
  (§2.10, §2.14; U for an outside reader).

## E. §2.10

**E1. Replace the bullet "Two development runs were running at this section's cutoff (no numbers here): …" and its sub-bullets with**

  - **Two development runs on g8h** (post hoc, not tests; docs/DEV_Z2_2026-12-04.md, sr-binder 8bed2d15).
    - Helper predicates from the teacher's failed samples, given to binder-G2 as inputs: a post hoc count of 30 against TB's 28. Of the
      fallback pairs, 12 are solved only with the helpers and 6 only without them; those 6 ran out of memory.
    - Failure feedback on the 35B, with one repair after each fresh sample: on the 64 pairs that were completed, 15 verified programs
      against 8 from fresh samples at the same 8 calls. The run stopped at its time limit after seeds 0–5, so there are no task medians.

**E2. Replace the bullet "Answer for Z2 at this cutoff: …" with**

- **Answer for Z2:** missed in both registered teacher tests (TH 26, TR 27; 35 needed). No reordering of these components reaches 35
  (oracle 29). On 06.12.2026 the user replaced the target of 35 with "a rule library must not hurt the search". That was not met
  either, and Z2 was stopped on 08.12.2026 (§2.15).

## F. New subsection after §2.14

### 2.15 A learned rule library for the binder, one added clause shape, and the end of goal Z2 (added 08.12.2026)

*Status: all three tests were registered before their counted runs. CORE3 is development, because both its sets were already spent; L-DEV's
set g8h was development material too. The coordinating session recounted each result with its own code. The run outputs are not in the examiner
artifact, so §3 does not use them.*

**The question.** binder-G2 starts every task from the same templates. Does it search better with rules that solved other tasks?

**What is counted.** Each set has 40 tasks and 10 seeds; a task with one seed is a run (400 per arm). A run's value is the number of
evaluations until a verified program, or 15,100 if there is none within 15,000.
- **Z2 count:** tasks whose median over the seeds is below that of gp2 U.
- **Harm:** tasks whose median is above B's. B is binder-G2 without a library.
- The sets differ in difficulty, so counts compare only within one table.

**L-DEV: the library as it is** (PREREG_SYMLIB_LDEV, frozen 9e1b6a5d, amendment 7dc1c3cd before any counted run; docs/RESULT_SYMLIB_LDEV.md,
6c08a947; set g8h; 2,000 runs). A library entry is a rule schema found in verified programs of at least two other tasks.

| arm | library | solved runs of 400 | Z2 count of 40 |
|---|---|---|---|
| B | none | 328 | 18 |
| B+L | learned, at most 6 helpers per run, each priced by its number of rules | 320 | 15 |
| B+L1 | the same, at a flat price of one | 336 | 17 |
| B+Lm | learned, cut to the size of B+R | 311 | 15 |
| B+R | random, the same size as B+Lm | 299 | 13 |

- **It fails:** B+L does not raise the Z2 count, and it harms 25 tasks (bound 10).
- **The learned library is better than a random one of equal size** (311 against 299), as registered. Both are worse than none.
- **How it harms** (descriptive): on 23 of the 25 tasks both arms solve, and B+L needs more evaluations.
- **Why (supported by a check whose rule was fixed beforehand, not proven):** the binder builds every helper into its negated
  sub-conjunctions. B+L generates a median 18.7 times as many of them as B (20 runs), and the price of a helper does not reach them.

**W: two changes against the harm, on a fresh set** (PREREG_SYMLIB_W, frozen 1854edf9; docs/RESULT_SYMLIB_W.md, 26b653d3; set blind_z2; 1,600
binder runs and 400 gp2 U runs). Another session wrote the set's task grammar and generator without seeing any engine output, and the
tasks' classes stayed sealed until the result was committed.

| arm | Z2 count of 40 | harmed tasks (bound 10) | solved runs of 400 |
|---|---|---|---|
| B | **23** | – | **331** |
| B+L, unchanged | 16 | 29 | 289 |
| B+L-w, helpers priced by how often they were reused (H-W) | 14 | 31 | 255 |
| B+L-noNS, no helpers inside negated sub-conjunctions (H-N) | 20 | 23 | 320 |

- **Both fail,** on the Z2 count and on the harm bound. The fresh set repeats L-DEV's harm for the unchanged library.
- **A mistake in the registration limits H-W.** A helper in a clause body costs 1 plus its extra price in B+L, but only its weight in B+L-w.
  The registration compared the two as if both were total costs. So in clause bodies the weights made helpers cheaper (60 % of 2,070)
  or left them equal (40 %), never dearer. The result says nothing about helpers that cost more there. The registration had also called
  H-W a weak intervention in advance, because the weights took only two values.
- **Resource limits carry part of H-W's failure:** 108 of its 400 runs were stopped by memory or time. If every stopped library run had been
  solved at once, B+L-w would reach 25, but it would still harm 25 tasks. H-N's verdict does not depend on this.
- **A choice between B and the library** (upper bound, stored runs, a perfect choice per run): 24 against B's 23 on blind_z2. On g8h it
  is 21 with B+L and 23 with B+L1, against 18. By a rule fixed beforehand (at least 21), the idea was therefore not dropped on the
  evidence. The selector it would need does not exist.

**CORE3: one added clause shape** (PREREG_CORE3, frozen 4633384b; docs/RESULT_CORE3.md, 2558f54a, follow-up 71f5d97d; 800 runs). In W no arm
solves any of the 40 runs of class 4, nested negation through a derived predicate. The binder's grammar lacked the needed shape, a negated
sub-conjunction `l1 & l2 & ~l3` over one new variable. C3 is B with that shape. Class 4 is in the set because W's registration asked for it.

| set | Z2 count, B → C3 | solved runs, B → C3 | harmed tasks |
|---|---|---|---|
| g8h | 18 → 18 | 328 → 328 | 2 |
| blind_z2 | 23 → 24 | 331 → 340 | 6 |

- **It fails on one of three bars:** C3 solves 9 of the 40 class 4 runs, and 20 were required. It stays within the harm bound (each harm at
  most 2.2 %), and no solved run is lost. All nine gains are in one task.
- **Why the rest stays unsolved (H, no run isolates it):** the binder covers the examples greedily. It accepts short clauses that explain
  some of them and then has no room for the one long clause that explains all. Of 30 runs on the three unsolved tasks, 16 ended at the
  limit of four clauses, 11 of them with evaluations left.
- **Two ways around it, counted without a search, missed read-outs fixed beforehand.** Without partial clauses, more than 55,000 candidates
  stand before the reference (budget 15,000). Among candidates that could cover every example, it stands within the first
  18,594–20,884, ties counted against it.

**The end of Z2.** On 08.12.2026 the user stopped the work, on our proposal: three attempts in a row had missed bars fixed beforehand, and both
sets are spent. No stage of the goal was met. binder-G2 without a library stays the default (docs/Z2_CLOSED.md, cfb00b28).

**Against the literature (B).** Other work reports the same tension: DreamCoder says "Library learning decreases depth at the expense of
breadth", and LILO that "inclusion of extraneous primitives can make search intractable" (§2). Both, and EC2 and Probe, weight every
helper in the enumeration order. binder-G2 does not, and W did not test it in clause bodies, so our results do not contradict theirs. None of
the sources we read uses a random library of equal size as a control. How much of each was read is in docs/RESULT_SYMLIB_LDEV.md.

**What this does not show.** Not that libraries hurt rule search in general: it is one engine, one way of building the library and two sets of
synthetic tasks.

## G. §4

**Threats to validity:** add

- Z2 (§2.15): g8h was already development material for L-DEV, and CORE3 ran on two spent sets. W's H-W did not test what it was meant to
  (named there). Memory and time limits stopped many library runs. blind_z2 has class 4 because our registration asked for it, and the
  binder names its negated sub-conjunctions by a short hash that can collide; the registered sensitivity for W without the affected runs
  changes no verdict.

**Reproduction limits, "… are not yet in the examiner artifact":** add L-DEV, W and CORE3 (§2.15) to the list.

## H. Where each number is (branch sr-binder; score files are in the data store, identified by sha256)

| numbers | document | commit | score file, sha256 |
|---|---|---|---|
| L-DEV: 328/320/336/311/299; 18/15/17/15/13; 25; 23 of 25; 18.7 | docs/RESULT_SYMLIB_LDEV.md | 6c08a947 | score_ldev.json 6ebacc8d…; harm_breakdown.json f4db89ec…; expansion_check.json f3a7f007… |
| W: Z2 23/16/14/20; harm 29/31/23; solved 331/289/255/320; 108 stopped; best case 25 and 25; 60 % / 40 % of 2,070 | docs/RESULT_SYMLIB_W.md | 26b653d3 | score_w.json 5825d6e1… |
| W, per class: class 4, 0 of 40 in every arm | docs/RESULT_SYMLIB_W.md | 3645be99 | sealed class file ae8e7145… |
| W, perfect choice on blind_z2: 24 | docs/RESULT_SYMLIB_W.md | 8dcd876e | from the stored runs (symlib/w_oracle.py) |
| W, perfect choice on g8h: 21 and 23; its rule | docs/RESULT_SYMLIB_W.md; docs/PRESTATED_W_FOLLOWUP.md | 318b80aa; d851f3b7 | from the stored runs |
| CORE3: 18/18, 23/24, 328/328, 331/340, harm 2 and 6, 9 of 40, 2.2 %, 16 and 11 of 30 | docs/RESULT_CORE3.md | 2558f54a | score_core3.json 7e353047… |
| CORE3 diagnoses: 55,000; 18,594–20,884 | docs/RESULT_CORE3.md | 71f5d97d | counted without search |
| TH 26, TR 27 (already in the paper) | docs/RESULT_Z2_HY.md; docs/RESULT_Z2_TR.md | 32b8ce4f, 6e027751 | z2hy_result.json 93c75a6b…; z2tr_result.json f0c13ef6… |
| Development runs: 30 vs 28, 12 and 6; 15 vs 8 of 64 | docs/DEV_Z2_2026-12-04.md | 8bed2d15 | 40e7e07f…; 54d6054c… |
