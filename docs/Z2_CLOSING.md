# Z2 closing text: not met

> **2026-12-31 (date -u, about 13:50Z): this closure is LIFTED.** The user reopened Z2. The coordinating session asked "Soll der
> letzte Z2-Ansatz doch noch gebaut und getestet werden?" and the user answered "ja mache das mit z2", knowing the estimated best
> case (34 of 40) and the coordinating session's advice against it. The work returns to the frozen L3-0 plan (355327da): after the
> pass, the L3 gate plan. This text stays as the record of the closure as it stood at 8dc3bf42; it is not the current state of Z2.
>
> **Correction (2026-12-31, strand 72, after reopening).** Two statements below are wrong:
> 1. "P has at most 31 such wins" is a true bound, but the text dropped the count of record on the goal's own measure, saying it had
>    no source. It does: RESULT_Z2_W2N_STAGE2.md line 131, "P: 15 co-covered, below G on 5, median ratio 1.462, Z2 21". The frozen
>    scorer computes it (w2n_score.py, "Z2" = tasks with the arm's median below gp2 U's), and score.json holds it. **On the goal's
>    measure P has 21 of 40 on blind_z2b and 23 of 60 on blind_z2h** (score_all.json).
> 2. "Best case 34 of 40", "at most 45 of 60" and the chances 0.43 / 0.04 / 0.13 count COVERAGE, the sub-goal measure, not wins over
>    gp2 U. gp2 U's task medians of the L3 targets are:
>    - saffron 134, kelp 461 and signalbox 159: P needs thousands of evaluations on these, so no win is possible;
>    - nettle 3,993, fishery 3,097, roastery 4,695.5 and printshop 5,660.5: winnable only if L3's median is lower.
>
>    The best case on the goal's measure, granting every target, is 22 of 40 (blind_z2b) and 26 of 60 (blind_z2h). The binomial
>    chance of at least 35 of 40 at a rate of 22/40 is 1.2·10⁻⁵. The coverage error started in RESEARCH_Z2_2026-12-31.md §4.

**Status: closing text for review, 2026-12-31 (date -u).** Author: strand 72. Written for the coordinating session, which records the
closure, and for the paper session (session 94, sole writer of DIVISION_OF_LABOUR_PAPER). This file records nothing by itself.

> **Correction (2026-12-31, after acceptance of fa2204b0; found by the coordinating session).** The version of fa2204b0 said the
> closure "also follows the rule frozen in docs/PLAN_Z2_L3_ZERO.md (355327da) before any output". **That was false.** The frozen
> decision reads "If all three pass: strand 72 writes the L3 step-3 gate plan" (PLAN_Z2_L3_ZERO.md, Decision). All three parts
> passed, so the frozen rule pointed to a gate plan, not to closing. The sentence is replaced below under "The decision", and the
> departure is named in the L3 section. The verdict "not met" and the count of record (31 of 40) do not change.

## Verdict

**Z2 is not met.** The goal is at least 35 of 40 blind tasks with fewer evaluations than gp2 (GOALS.md, Z2 row, last version
796c81fb). The user restated it on 10.12 as the long-term target, measured by two sub-goals: coverage and efficiency. No arm came
near 35 of 40.

**Counts of record (coverage, the sub-goal measure; on the goal's measure P has 21 of 40 and 23 of 60, see the correction above):**
- blind_z2b (stage 2): P covers 31 of 40 and B 29.
- blind_z2h: P covers 41 of 60.

**Why this is an upper bound.** A task that P does not cover cannot count as "fewer evaluations than gp2": either both arms are censored
(a tie) or gp2 U wins. So on blind_z2b P has at most 31 such wins, below 35, before any comparison of evaluations.

**The decision.** The closure follows the user's decision of 2026-12-31, relayed by the coordinating session: "Ja, auch Z2". Z2 may
close as not met if the new levers fail.

**A departure from the frozen plan.** The closure departs from the decision frozen in docs/PLAN_Z2_L3_ZERO.md (355327da):
- all three parts of the kill test passed, and the plan then called for a gate plan;
- the coordinating session asked for a cause analysis after the pass;
- on its result (best case 34 of 40), no gate plan was written.

This is a judgement made after seeing the results, not the outcome of a frozen rule. The plan had named, before the run, the two
idealisations of part A that the cause analysis then found decisive: the look-ahead after the first consistent clause, and the
ignored counterexample restarts ("The limit of A"). Naming them in advance does not make the later judgement pre-registered.

## What was shown, next to "not met" and not instead of it

Both results are claims on one blind set each. "Not falsified" is not "confirmed".

### H-Cov, stage 2 on blind_z2b: not falsified

Pruning does not cost coverage.
- P covers 31 tasks and B 29.
- Harm is 1 task (z2b_iris), within the bound of 3 (F2 false).
- In the same run H-Eff **failed**:
  - P is below B on 22 of the 29 co-covered tasks, with sign-test p = 2.86·10⁻⁶;
  - but the median ratio P/B was 0.9162, above the frozen bound of 0.9.
- Source: docs/RESULT_Z2_W2N_STAGE2.md (c6a46f72; last change 3a469373, sha256 d0bbe8d8…), under docs/PREREG_Z2_W2N.md and
  amendment 3.

### H-Eff-hard on blind_z2h: not falsified, with 0 lost stratum tasks

- **The stratum:** n_S = 15.
- **The sign clause holds:** P is below B on 14 of 15 tasks, with 1 tie; exact one-sided sign test p = 6.10·10⁻⁵.
- **The ratio clause holds narrowly:** the median ratio P/B is 0.8904, against the bound of 0.9. One task moving across 0.9 would
  have made it 0.9015.
- **Coverage inside the stratum (C6):** P loses no stratum task that B covers.
- **Over all co-covered tasks** the ratio was 0.937 (C4, reported, not tested).
- Source: docs/RESULT_Z2_W2N_HARD.md (6d3bb915, sha256 6dcca26d…), under docs/PREREG_Z2_W2N_HARD.md (revision 5, frozen at 67f0e067).

## Why no further lever was tried

The research note docs/RESEARCH_Z2_2026-12-31.md (906fc7a2) named four candidate levers. Each with its primary source:

| Lever | What it is | Source |
|---|---|---|
| L1 | ranked generation on demand | Heap Search, arXiv 2110.12485 |
| L2 | a contrast share for "!=" | code finding only, no literature source |
| L3 | a combine stage | Combo, arXiv 2206.01614 |
| L4 | invention | NOPI, arXiv 2301.07629 |

### L1 and L2: withdrawn after the rank diagnostic

Source: docs/RESULT_Z2_RANK_DIAG.md (98295b46), with an explicit correction in the research note.
- The size-5 references of indigo and myrtle sit behind 59,112 and 127,594 bodies of smaller sizes alone.
- L1 and L2 change no order across sizes.

### L3: never built and never tested; dropped on paper, after the results, as a departure from the plan

- **The kill test passed.** docs/RESULT_Z2_L3_ZERO.md:
  - the reference clauses of kelp (10 of 10 seeds) and thistle (8 of 10) are reachable inside the budget;
  - saffron solved 6 of its 10 P seeds.
- **The plan's own next step was a gate plan.** It was not written. The reasons below come from a cause analysis asked for after
  the pass. The ranks are measured; the best cases below are estimates from traces of the stored runs, with the gains assumed.
- **The reachability is not the problem.** The stored stage-2 runs show:
  - nettle and kelp fail by greedy commitment, which L3 addresses;
  - thistle fails because its training worlds leave a median of 1 positive for the second clause, and each counterexample restarts
    the search from scratch. A smallest-program combine step would pick the same small wrong programs.
- **Best cases with L3:**
  - 34 of 40 on blind_z2b, below the bar;
  - at most 45 of 60 on blind_z2h (41 + signalbox, fishery, printshop, roastery, all four granted).
- **Chance on a fresh 40-task set.** P(at least 35 of 40), tasks treated as independent and every assumed gain granted:

| Rate assumed | P(≥ 35 of 40) |
|---|---|
| blind_z2b rate (34/40) | 0.43 |
| blind_z2h rate (45/60) | 0.04 |
| pooled (79/100) | 0.13 |

- These figures are optimistic. A pass would more likely be luck than a reached target, and that is the reason for stopping.
- It does not prove 35 of 40 impossible. A new lever could solve tasks that neither P nor gp2 U solves.

### L4: untried; set aside in the research note

- **Why it was set aside.** §5 of the research note did not count L4 as credible, because it has no existence proof: no arm, gp2 U
  included, solves any class-4 task on either set. Its reach was a Hypothese of 0–3 tasks on blind_z2b and 0–6 on blind_z2h.
- **Its own source names the gap.** NOPI, arXiv 2301.07629v4, line 504 of the extraction, names as future work to "automatically
  detect when a problem needs negation and PI".
- **It was not built and not tested.** The chance figures above do not include it.

## saffron and the count of record

- **The count of record stays at 31 of 40 for P on blind_z2b.**
- **saffron:** its four late P seeds were run on 2026-12-31, on a spent set. Descriptively: at least 32 of 40 with all saffron seeds
  launched.
- **The full-seed count is not known:** kelp, nettle and thistle also have four unlaunched P seeds each.

## What stays open as research

These are not proposals; nothing is preregistered or running.
- **nettle and kelp:** a combine step over a pool of consistent clauses. It would have to stop before listing all size-5 bodies:
  kelp's wall stops come from listing 2,889,450 of them.
- **thistle:** cheaper restarts after a counterexample, or more informative counterexamples. **Hypothese, no source.**
- **Class-4 tasks (nested negation through a derived predicate):** L4, per-task invention of a negated helper. Untried, with no
  existence proof on these sets.
- **L2** stays "code finding only, no literature source".
