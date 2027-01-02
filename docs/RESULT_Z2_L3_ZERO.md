# RESULT Z2 L3-0: the kill test for lever L3 passes; the stored runs then show L3 cannot carry Z2

**Status: result, 2026-12-31 (date -u).** Author: strand 72. Written for the coordinating session and the paper session.
- Plan: docs/PLAN_Z2_L3_ZERO.md (355327da, sha256 a7ade09f…), script `research/symbolic_regression/binder_g/w2n_l3zero.py`
  (355327da, sha256 7ce11a5b…).
- Amendment 1: docs/PLAN_Z2_L3_ZERO_amendment_1.md (8b4bc33e, sha256 87e55c03…). It was written at 13:21:48Z and committed at 13:22:04Z.
  At that time no output of part A and no output of part B seeds 6–9 had been read.
- Data: research host, run directory `l3zero_20261231` (jobs.txt 80c50854…, run_a.sh 9691c4d5…, run_b.sh 67030f8e…).
- Both blind sets used here are spent. Nothing in this note is evidence on a fresh set.

**Verdict under the frozen rule: PASS on all three parts.** The coordinating session recounted it from the raw files first
(13:27:42Z) and got the same numbers. Amendment 1 changed nothing: no sum fell into the undetermined band.

**What the pass shows and what it does not.** The reference clauses are reachable inside the budget. It does not show that a combine
step would choose them: P reaches such ranks today and still fails. The cause analysis in §3, asked for by the coordinating session
before any gate plan, ends the lever.

> **Correction (2026-12-31, after ca9b0903; found by the coordinating session).** The plan's own next step after a pass was the
> gate plan: "If all three pass: strand 72 writes the L3 step-3 gate plan" (PLAN_Z2_L3_ZERO.md, Decision, 355327da). The cause
> analysis of §3 was asked for after the pass. Ending the lever on its result is a judgement made after seeing the results, a
> departure from the frozen plan, not the outcome of its rule. The best cases of §4 are estimates from traces, with the gains
> assumed; only the ranks of §1 are measured.

## 1. Part A: ranks of the reference clauses (thistle, kelp; seeds 0–9)

Rank = number of bodies with score > 0 ranked ahead of the reference clause under B's sort key. Sum = round-1 rank of clause 1 +
round-2 rank of clause 2 after clause 1 is accepted. Reached = sum ≤ 15,000, not cut. Every job exited 0.

| Task | Reached | Sums of reached seeds | left_after (seeds 0–9) | Not reached |
|---|---|---|---|---|
| z2b_kelp | 10 of 10 | 3,772 – 6,298 | 9, 15, 12, 10, 8, 6, 8, 12, 10, 8 | none |
| z2b_thistle | 8 of 10 | 3,847 – 5,265 | 1, 1, 1, 1, 2, 3, 4, 1, 0, 0 | seeds 8, 9: clause 1 covers every positive, clause 2 has score 0 |

- Per-seed sums:
  - kelp 4,244 / 4,590 / 4,576 / 5,615 / 6,298 / 3,772 / 3,808 / 4,903 / 4,410 / 3,903;
  - thistle 4,381 / 5,127 / 5,265 / 4,636 / 4,627 / 3,847 / 4,008 / 4,587 / – / –.
- The reference's first clause is consistent on the training worlds in all 20 jobs.
- **Limit of the measure.** A rank counts every scored body ahead of the reference, whether or not that body is consistent. It is an
  upper bound on reaching the clause, not a prediction that the learner accepts it.

## 2. Part B: saffron, P arm, all ten seeds

| Seed | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Solved | yes | yes | no | yes | yes | no | yes | no | no | yes |
| Evals | 5,718 | 4,894 | 15,000 | 5,704 | 11,294 | 15,000 | 4,844 | 15,000 | 15,000 | 9,093 |
| Source | stage 2 | stage 2 | stage 2 | stage 2 | stage 2 | stage 2 | today | today | today | today |

- Seeds 0–5 are the stored stage-2 P runs.
- The validity control reran seed 0 today with the pinned argv. It equals the stored file in all 8 compared fields (5,718 evals).
- **6 of 10 seeds solved, so saffron passes** (the bar is 5). Seed 8 ended at 13:42:01Z unsolved (15,000 evaluations, 1,034 s) and changed nothing. All 25 jobs of the run (1 control, 20 part A, 4 part B) exited 0.
- **The count of record does not change.** P covers 31 of 40 on blind_z2b, as stage 2 recorded it. The four late seeds were run
  today, on a spent set. Descriptively: at least 32 of 40 with all saffron seeds launched. kelp, nettle and thistle also have four
  unlaunched P seeds each, so the full-seed count is not known.

## 3. Why P fails on nettle, kelp and thistle: traced from the stored stage-2 runs

The source is the stored P runs, seeds 0–5 (6–9 were never launched in stage 2).

**Limit of the source:** a run file keeps only the accepted clauses of its LAST counterexample episode (`log["accepted"]` is
rewritten every round, binder_g2_w2n_window.py:906), plus the evaluation count at each restart (:957). The programs of earlier
episodes are not stored.

**Constants in force** (:73–74): at most 4 clauses; look-ahead of 2 sizes or 100 evaluations. The first consistent clause is not
taken at once (LOOK_HALF False). Within the window, the consistent clause that covers the most positives is accepted. Each
counterexample adds a world and restarts the search from scratch, and the evaluation count carries over (:916–959).

### nettle: greedy commitment

- **Reference:** `shade(X, amber) & ~record(X)` and `route(X, Y) & tagged(Y) & record(X)`.
- **Failing seeds 0–3** all end at the clause limit, at 2,348 / 3,652 / 4,411 / 2,865 evaluations, after 1–2 counterexamples.
  The budget is not the constraint.
- In every one of them the first accepted clause is an invented-negation clause `shade(A, N0) & ~inv_ns_…(…)`, not the reference
  clause. Three patch clauses then fill the limit.
- Seed 1 even accepts the exact reference clause 2, as its fourth clause.
- **Solved seeds 4 and 5** accept exactly the reference pair.

### kelp: greedy commitment, plus wall time

- **Reference:** `route(Z, Y) & shade(Z, teal)` and `shade(Y, amber) & route(Z, Y) & route(X, Z)`.
- **Seeds 3, 4 and 5** accept the correct clause 1 in their last episode. Then they accept a wrong recursive clause 2 of the same size,
  `route(B, A) & shade(A, N0) & noted(A, N1)`.
- That pair stays incomplete:
  - seeds 3 and 4 stop at the budget in round 3;
  - seed 5 stops at the clause limit, with 4 clauses, at 13,860 evaluations.
- **Seeds 1 and 2** wrote no result file: they hit the wall of 3,600 s (exit label "wall").
- **Run times:** seeds 3, 4 and 5 ran 1,803 / 3,316 / 3,086 s.
  - The time goes into the look-ahead: it runs to size 5.
  - learn_target lists and scores every size-5 body before it evaluates any (:824–834). For kelp that is 2,889,450 bodies.
- **Solved seed 0** accepts the reference pair at 3,812 evaluations.
- **The evidence is there.** Part A leaves 6–15 positives for clause 2, so this is not a lack of data. The wrong clause wins on coverage
  and order.

### thistle: under-determined training worlds and costly restarts, not greedy commitment

- **Reference:** `shade(X, amber)` and `route(X, Y) & listed(Y) & ~stamp(X) & record(X)`. Clause 2 has size 4.
- **Training worlds:** they leave a median of 1 positive for clause 2, and none in 2 of 10 seeds (§1).
- **Failing seeds 1–5** all stop at the budget, after 5 / 3 / 3 / 7 / 5 counterexamples.
- **Episode costs** (evaluations between restarts; the last figure is the final, cut episode):

| Seed | Episode costs |
|---|---|
| 1 | 145 / 205 / 4,441 / 4,829 / 4,896 / +484 |
| 2 | 4,216 / 5,894 / 3,464 / +1,426 |
| 3 | 3,704 / 3,633 / 3,762 / +3,901 |
| 4 | 174 / 204 / 230 / 4,392 / 2,881 / 3,586 / 2,768 / +765 |
| 5 | 196 / 215 / 4,932 / 4,965 / 2,829 / +1,863 |
| 0 (solved) | 226 / 1,000 / 2,795 / +2,799 |

- **Small wrong programs are consistent.** Episodes of 145–230 evaluations end with a complete program that has no size-4 clause.
  So on those worlds, small wrong programs fit the 1–3 leftover positives.
- **Examples from the last episodes:**
  - seed 1 accepted the overgeneral `shade(A, N0)`;
  - seed 3 accepted the wrong size-3 clause `route(A, A) & shade(A, N0) & record(A)`.
- **The budget is the binding limit.** A complete episode costs about 2,800–5,900 evaluations, so the budget holds about three of them.
  thistle needed 3–7 counterexamples.
- **A combine step does not change this.** A combine step in the style of Combo returns the smallest consistent program that covers
  all positives (arXiv 2206.01614v3, Algorithm 3). With 1–3 positives left, the same small wrong programs beat the size-4 reference.
  So the counterexample loop stays.
- **Hypothese, no source:** cheaper restarts, or more informative counterexamples, might help.

## 4. Consequence for lever L3

> **Correction (2026-12-31, strand 72, after the user reopened Z2).** Every count in this section is COVERAGE (a task solved at
> all), the sub-goal measure. The goal's own measure is wins over gp2 U (task median below gp2 U's). On that measure:
> - P has 21 of 40 on blind_z2b (RESULT_Z2_W2N_STAGE2.md line 131; score.json vs_G.P.Z2) and 23 of 60 on blind_z2h (score_all.json).
> - **No win possible:** gp2 U's medians for saffron (134), kelp (461) and signalbox (159) are far below what P needs.
> - **Winnable only if L3's median is lower:** nettle (3,993), fishery (3,097), roastery (4,695.5) and printshop (5,660.5).
> - **Best case, granting every target:** 22 of 40 and 26 of 60.
> - **Chance of at least 35 of 40** (binomial, goal measure, tasks independent, every target granted):

| Rate assumed | P(≥ 35 of 40) |
|---|---|
| P's 21/40 | 3.0·10⁻⁶ |
| best case 22/40 | 1.2·10⁻⁵ |
| best case 26/60 | 8.3·10⁻⁹ |
| pooled 48/100 | 2.0·10⁻⁷ |

> The coordinating session recounted wins, losses and ties: 21 / 16 / 3 on blind_z2b and 23 / 26 / 11 on blind_z2h.
>
> The same coverage reading is in the frozen PLAN_Z2_L3_ZERO.md ("Why this test": "reaches 35 of 40 on blind_z2b only if…"). That file
> is frozen and is not edited; this note records the error. It started in RESEARCH_Z2_2026-12-31.md §4.

- **blind_z2b.** The best case with L3 is 31 + nettle + kelp = 33, plus saffron through its late seeds: 34 of 40. That is below 35.
  thistle was one of the four tasks needed. indigo and myrtle stay out (RESULT_Z2_RANK_DIAG.md).
- **blind_z2h.** The best case is at most 45 of 60: 41 + signalbox, fishery, printshop and roastery.
  - These four are the L3 targets named in RESULT_Z2_RANK_DIAG.md §3.
  - Their causes were not traced the way §3 traces blind_z2b. The 45 grants all four.
- **Both sets are draws from the goal's own definition.** docs/Z2B_AUTHOR_BRIEF.md and docs/Z2H_AUTHOR_BRIEF.md differ only in
  numbers and names: 40/60 tasks, 4/6 per pure class, "Sixteen"/"Twenty-four" free tasks, the world cap and the ternary limit.
  PREREG_Z2_W2N_HARD §2 kept any notion of hardness from the z2h author. So blind_z2h is not hard by construction.
- **This does not prove 35 of 40 impossible.** A new lever could solve tasks neither P nor G solves, and a rate below the bar can
  still give 35 of 40 by luck.
- **Chance on a fresh 40-task set.** The coordinating session's figures, checked here with the exact binomial: P(at least 35 of 40),
  with tasks independent and every assumed L3 gain granted.

| Rate assumed | From | P(≥ 35 of 40) |
|---|---|---|
| 34/40 = 0.85 | blind_z2b | 0.4325 |
| 45/60 = 0.75 | blind_z2h | 0.0433 |
| 79/100 = 0.79 | both pooled | 0.1271 |

- **These figures are optimistic:** the gains are assumed, not measured. A pass would more likely be luck than a reached target.
  That is the reason for stopping.

## 5. What this note does not decide

The closing of Z2 is recorded only by the coordinating session, under the user's decision of 2026-12-31. The text is in
docs/Z2_CLOSING.md.
