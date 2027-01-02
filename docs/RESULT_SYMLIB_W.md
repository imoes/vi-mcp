# RESULT SYMLIB W: neither library change stops the library from hurting binder-G2 on a fresh set

**Verdict: H-W and H-N both fail stage 1** under the frozen rule (docs/PREREG_SYMLIB_W.md §2, freeze 1854edf9).

| Arm | Z2 (of 40 tasks) | Harm: tasks with a median above B's (bound 10) | Solved pairs (of 400) |
|---|---|---|---|
| B, no library | **23** | – | **331** |
| B+L, the unchanged library | 16 | 29 | 289 |
| B+L-w, weighted price (H-W) | 14 | 31 | 255 |
| B+L-noNS, no helpers in NEGSUB cores (H-N) | 20 | 23 | 320 |

- **H-W fails on all three falsifiers:** FW1 (Z2 14 < 23), FW2 (harm 31 > 10), FW3 (harm 31 ≥ B+L's 29).
- **H-N fails on two:** FN1 (Z2 20 < 23) and FN2 (harm 23 > 10). FN3 does not hold (23 < 29).
- **The reference B+L fails stage 1 too**, so the fresh set repeats L-DEV's harm and the "not distinguishable" rule does not apply.
- **Stage 2 (descriptive):** no library arm has Z2 above B's.

**A limit of the H-W test, found after scoring:** the registered weights made library helpers cheaper in clause bodies, or left them
equal, and never dearer. The result says nothing about a library whose helpers cost more there. See "Why H-W failed".

## What ran

- **Runs:** 1,600 binder runs (4 arms × 40 tasks of blind_z2 × seeds 0–9) and 400 gp2 U reference runs.
  - Workers started from 2026-12-06 16:26Z. gp2 U ended 2026-12-07 10:21:39Z, the last binder run 12:01:13Z.
  - Limits as registered: 8G, no swap, 3,600 s wall, no retry after a memory kill or a wall hit.
- **Deviation, pre-stated in the run log before any counted run:** one gp2 U worker instead of two while binder runs were active, to
  keep the sum of memory caps at or below 60 GB. It changes no measure.
- **Scoring:** 2026-12-07 12:03:35Z with the frozen symlib/score_w.py. The freeze list was 31/31 OK just before.
  - score_w.json sha256 5825d6e188f004347676550ee917552e343e23ea00f6aa261e13acbb295f8f0b.
- **Recount by the coordinating session:** the frozen scorer gave a byte-identical file, and its own code (no import of score_w or
  score_portfolio) gave the same Z2, harm and solved pairs. It did not recount the journal match or the collision subset.

| Final status | B | B+L | B+L-w | B+L-noNS |
|---|---|---|---|---|
| ok | 399 | 366 | 292 | 398 |
| memory kill | 0 | 12 | 107 | 0 |
| wall hit | 1 | 22 | 1 | 2 |

- The 145 runs without a result file are exactly the memory kills and wall hits, CENSOR by the frozen rule.
- All 400 gp2 U jobs finished; one needed the registered retry at 8G.
- **Memory labels checked:** all 119 are kernel OOM kills of that run's scope in the journal, and no other binder scope was
  OOM-killed. symlib/oom_from_journal.py knows only L-DEV's arms, so symlib/oom_from_journal_w.py does this check.

## Predictions against results

| Prediction (Hypothese, §2 and §4) | Result |
|---|---|
| H-W passes | **Wrong.** |
| B+L repeats L-DEV's harm | Right: 29 tasks (L-DEV: 25). |
| H-N lowers harm more than H-W | Right: 23 against 31. |
| H-N loses the nested-negation wins | Not testable: B+L solves no pair that B does not, so there were no wins to lose. |
| B+L-w lowers evaluations per solution against B+L | **Wrong, the opposite:** more on 208 of the 253 pairs both solve (median ratio 1.40). |
| B+L-w keeps names hashed near B+L's | Median 14,864 against 17,942. B+L-w's is a lower bound: 108 of its runs were stopped early. |
| B+L-noNS brings names hashed near B's | Right: median 3,209 against 2,855. |

## Why H-W failed (post hoc; symlib/w_price_check.py)

**The registered weights were a discount in clause bodies.** binder-G2 charges a helper literal 1 plus its extra price. B+L's "rules"
price is that extra alone, so a helper costs 1 + rules. In B+L-w the extra is w − 1, so it costs w. §4 listed "(rules price, w)"
pairs side by side, as if both were total costs. They are not; that comparison was a mistake in the prereg.

| Where | Cheaper in B+L-w | Equal | Dearer |
|---|---|---|---|
| Clause body (2,070 instances) | 1,240 (60 %) | 830 (40 %) | 0 |
| Inside a NEGSUB core (2,070 instances) | 0 | 470 (23 %) | 1,600 (77 %) |

- The code does what §4 registers ("the most reused schema costs 1, like a primitive literal"), so the verdict stands.
- **Consistent with the discount:** B+L-w generates more candidates than B+L up to the same clause size. At size 2 that holds on 166
  of 203 comparable entries (median ratio 2.55), at size 4 on 38 of 38 (3.49). An entry is one answer predicate in a pair where both
  arms finished without a counterexample.
- **Hypothese:** the discount causes the extra evaluations and the memory kills. No run isolates it from the dearer cores.

## Where the harm comes from (post hoc; symlib/w_describe.py, symlib/w_price_check.py)

| Against B | B+L | B+L-w | B+L-noNS |
|---|---|---|---|
| Tasks with a lower median (the library helps) | 1 | 2 | 1 |
| Tasks with an equal median | 10 | 7 | 16 |
| Tasks with a higher median (harm) | 29 | 31 | 23 |
| – of these, the arm still solves by the median | 24 | 23 | 22 |
| – of these, more than 10 % higher | 25 | 31 | 12 |
| – of these, more than twice as high | 13 | 17 | 5 |
| Pairs only the arm solves | 0 | 2 | 0 |
| Pairs only B solves | 42 | 78 | 11 |
| Median evaluation ratio to B, pairs both solve | 1.23 | 1.69 | 1.07 |
| Solved pairs whose program uses a library helper | 64 | 54 | 45 |

- **The library almost never helps on this set.** The gains are apiary_listed in every arm (95 → 26, 74 and 24 evaluations) and
  cheesecave_flagged in B+L-w (3,404 → 19).
- **Most harm is a longer search, not a failed one.** This repeats L-DEV.
- **The NEGSUB cores explain part of the harm, not all of it.** Without helpers in them, the median evaluation ratio falls from
  1.23 to 1.07 and 31 fewer pairs are lost, but 23 tasks still get worse.
- **The harm count ignores size:** 11 of B+L-noNS's 23 harmed tasks are at most 10 % higher. It still loses three tasks to gp2 U that
  B wins: bakery_listed, brewery_tagged and teaestate_picked.

## Sensitivity (descriptive, never deciding)

- **Registered: without pairs that have a different-arity NEGSUB collision in any arm** (35 tasks left): Z2 B 22, B+L 15, B+L-w 14,
  B+L-noNS 19; harm 27, 29 and 22. Every verdict and falsifier is unchanged.
- **Post hoc: can the stopped runs explain the verdict?** symlib/w_bestcase.py counts every stopped library-arm run as solved at once
  (an upper bound): Z2 B 23, B+L 19, B+L-w 25, B+L-noNS 20; harm 27, 25 and 22.
  - H-W then fails on FW2 alone. FW1 (25 ≥ 23) and FW3 (25 < 27) both turn false, so those two depend on the resource limits.
  - H-N still fails on FN1 and FN2.

## Per class (descriptive; added after unsealing)

The sealed class file (sha256 ae8e7145…) was first read after the primary result was committed (26b653d3). Table:
symlib/w_classes.py. Values are B / B+L / B+L-w / B+L-noNS, or the three library arms.

| Class | Tasks | Z2 (4 arms) | Harmed tasks (3 arms) | Solved pairs (4 arms) |
|---|---|---|---|---|
| 1, positive joins only | 4 | 1 / 1 / 1 / 1 | 3 / 4 / 2 | 40 / 40 / 40 / 40 |
| 2, a negated literal | 4 | 1 / 1 / 1 / 1 | 3 / 3 / 2 | 36 / 23 / 20 / 36 |
| 3, a negated sub-conjunction | 4 | 4 / 3 / 2 / 4 | 4 / 4 / 3 | 36 / 30 / 20 / 36 |
| 4, nested negation through a derived predicate | 4 | 0 / 0 / 0 / 0 | 0 / 0 / 0 | **0 / 0 / 0 / 0** |
| 5, transitive closure or reachability | 4 | 3 / 2 / 3 / 3 | 3 / 3 / 3 | 38 / 38 / 29 / 38 |
| 6, an inequality | 4 | 3 / 1 / 1 / 2 | 4 / 4 / 4 | 39 / 30 / 30 / 30 |
| free | 16 | 11 / 8 / 6 / 9 | 12 / 13 / 9 | 142 / 128 / 116 / 140 |

- **Harm is in every class where anything is solved**, so it is not one task shape.
- **Class 4 is the shape of L-DEV's only real gain (grant_fundable), and here no arm solves a single pair.** gp2 U's median is CENSOR
  on all four tasks too. So the library's one L-DEV success did not repeat on this set.
- Class 6 stays harmed in all 4 tasks in every library arm, including B+L-noNS, so there the NEGSUB cores are not the only cause.

**Why class 4 stays unsolved (Hypothese, from reading the code):** its reference needs a negated sub-conjunction of three literals over
one new variable, two positive and one negated, for example `~(vents_into(Y, M) & preheated(M) & ~fuel(M, gas))`. binder-G2's
`_negsub_cores` (binder_g2.py:376–398) builds no such core. Its three-literal cores always use a second new variable and no negation.
A library helper that joins the first two literals would close the gap, and that is how L-DEV's grant_fundable was solved.

## Upper bounds for choosing between B and a library arm (post hoc; symlib/w_oracle.py, stored runs only)

| Rule | Z2 | Solved pairs |
|---|---|---|
| B | 23 | 331 |
| Perfect choice per pair, B or B+L | 23 | 331 |
| Perfect choice per pair, B or B+L-w | 24 | 333 |
| Perfect choice per pair, B or B+L-noNS | 23 | 331 |
| Perfect choice per pair over all four arms | 24 | 333 |

- **So no rule that chooses among these arms can gain more than one task or two pairs on this set**, even at no cost.
- Running B first for N evaluations and then a library arm with the rest (N from 100 to 10,000) never exceeds B's Z2.
- The bound covers these arms only. It does not cover a smaller library or helpers that cost more.

## Two pre-stated follow-up checks (docs/PRESTATED_W_FOLLOWUP.md, d851f3b7; run 2026-12-07 12:16:00–12:17:15Z, no search)

**Check 1: dropping the library is premature by the pre-stated rule (Z2 ≥ 21).** Perfect choice per pair on the stored L-DEV runs:

| Rule on g8h | Z2 | Solved pairs |
|---|---|---|
| B | 18 | 328 |
| B or B+L | **21** | 339 |
| B or B+L1 (flat price) | **23** | 355 |
| B or B+Lm | 19 | 330 |
| B or B+R, the random control (does not decide) | 18 | 328 |

- The random control gains nothing, so the gain is not an effect of taking the better of two arms.
- **Correction to PREREG_SYMLIB_W §1:** "the library's gain is essentially one task" described B+L only. B+L1 solved 27 pairs that B did
  not. It had no arm in W.
- It is an upper bound for a selector that does not exist. On blind_z2 the same bound is 24 against 23, without B+L1.
- **Correction to the section above:** "B first, then a library arm" never exceeds B's Z2 on blind_z2. On g8h it can: B for 2,500
  evaluations, then B+L1, gives Z2 19 against 18, harm 0 and 355 solved pairs (post hoc, stored runs).

**Check 2: falsifier A does not hold; the added core shape closes the gap in the grammar.**
- On all four class 4 tasks and all 10 seeds, the unfolded reference clause gives the reference's answers on the training worlds. The
  generator produces it with the added shape (size 5 or 6) and never without it. The hypothesis on class 4 above is confirmed for
  the grammar. Whether the search then finds it within the budget is open.
- The library never held the inner join the reference uses (0 of 40 pairs).
- **The price:** over the 40 tasks the shape multiplies the number of cores by a median 2.71 (1.00 to 10.02), so harm is a real risk.
