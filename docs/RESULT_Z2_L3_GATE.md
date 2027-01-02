# RESULT Z2 L3: development gate passed; the chance stated before the fresh set

Plan: docs/PLAN_Z2_L3_GATE.md (frozen on commit 805ca077, sha256 5347ef1f…). This file is committed after the gate was counted and
recounted, and **before any task of the fresh set blind_z2f exists** (plan §4, last part).

**The goal.** The old goal (wins over gp2 U) stays recorded as **not met, 21 of 40** (blind_z2b). On 2026-12-31 the user changed the
goal to coverage: L3 must solve at least 35 of 40 tasks of one fresh blind set, by the frozen scorer's coverage. A pass on the fresh
set will read "met under the goal changed on 2026-12-31". Nothing in this file is evidence for that goal: blind_z2b and blind_z2h are
spent sets (plan §4, §5).

## 1. Gate result

- **V0 passed** (attempt 1, 2026-12-31 15:10–16:07Z): 58 + 58 jobs, all 11 fields equal, 0 shadow violations.
- **Development run:** 1,141 jobs, driver w2n_l3_dev.py 7ab8abac, restart 2026-12-31T16:21:57Z, end line
  `end 2027-01-01T23:19:41Z halted=False`. Every job has an exit label; none is a crash.
- **Scoring:** w2n_l3_score.py d7e26217 over w2n_score.py bf306a38, run once at 2027-01-01T23:21:56Z. l3_gate.json sha256
  b12b31de0233159e6b569870a0481435d54b87c319846e249e7d21984f90c7b9.
- **Recount:** the coordinating session recounted from the raw files with its own code (scorer not imported) at 23:22–23:23Z and
  reproduced every part and every sha.

| Code | Condition | Threshold | Value | |
|---|---|---|---|---|
| G1 | targets covered by L3 and not by P | ≥ 2 | 3 (z2b_kelp, z2h_fishery_picked, z2h_signalbox_listed) | pass |
| G2 | C(L3) − C(P), both sets | ≥ +3 | +5 (34 − 33, 45 − 41) | pass |
| H | tasks covered by P and not by L3 | ≤ 2 | 0 | pass |
| W1 | jobs P solved that L3 stops at wall or memory | ≤ 5 | 0 | pass |
| W2 | median wall per run, L3 ≤ 2 × P, per set | both sets | z2b 5.0 s vs 5.4 s; z2h 23.2 s vs 30.3 s | pass |

**Gate passed** (V0, G1, G2, H, W1, W2).

## 2. Reported, not in the gate

**Coverage and gp2 U** (frozen scorer; P with all seeds launched, its count of record on blind_z2b stays 31):

| Set | C(L3) | C(P) | C(gp2 U) | L3 vs gp2 U, W/L/T |
|---|---|---|---|---|
| blind_z2b (40) | 34 | 33 | 21 | 23 / 14 / 3 |
| blind_z2h (60) | 45 | 41 | 40 | 27 / 24 / 9 |

- Pairs (task, seed) solved: L3 336 vs P 317 on blind_z2b, 436 vs 410 on blind_z2h (recount: +19/−0 and +26/−0).
- **Stops:**
  - L3: 39 wall, 61 memory, 0 missing twice.
  - P: 31 wall, 60 memory, 0 other.
  - No CENSOR job has a result file.
  - Every memory stop is on blind_z2h. All 61 L3 memory stops are jobs that P also stopped.
- **Evaluations on co-solved runs:** L3/P median 0.963 over 727 runs. carry_skips 3,322,565 in total; the skipped candidates ran no
  program, as with P's prunes, so the budget goes further than in P and gp2 U.
- **Where L3's program came from:** l3_source greedy 940, combine 50.
- **Combine:** 430 triggers (215 of kind a, 215 of kind c), 84 found a candidate, 2 bound solutions, 1,453 search nodes, 0.1 s of
  search in total.
- **thistle:** L3 solved 9 of 10 seeds (evals 3,626–7,585; seed 2 unsolved at 14,982). P solved 5 of 10 (4,968–14,556).

**Side facts** (w2n_l3_dev_side.py, side_facts.json):
- **W2 with every wall stop counted as 3,600 s**, memory stops out as in the gate:
  - blind_z2b: L3 10.6 s vs P 10.4 s (ratio 1.02).
  - blind_z2h: L3 30.8 s vs P 31.9 s (0.97).
- **The recount's variant, with wall and memory stops both at 3,600 s:**
  - blind_z2b: 10.6 s vs 10.45 s.
  - blind_z2h: 46.85 s vs 42.9 s.
  - W2 holds in every variant.
- **Host reruns after the driver restart:**
  - dapple 8, xanthic 6 and conservatory_listed 1 agree with their first try in all 11 fields (the recount also checked the l3 block).
  - indigo 2 and bindery_queued 9 were killed before a first result and have nothing to compare.

## 3. A task covered with 5 of 10 seeds

The frozen scorer covers a task when the median over seeds 0–9 is below CENSOR (15,100). With ten values the median is the mean of the
5th and 6th. A task with exactly 5 solved seeds is therefore covered when the 5th-smallest value lies below 15,100.

- **z2h_signalbox_listed (L3):** 5 of 10 seeds solved, median (14,982 + 15,100) / 2 = 15,041 < 15,100. It is covered and counts in
  G1 and G2.
- **z2b_thistle (P):** 5 of 10 seeds solved, median (14,556 + 15,100) / 2 = 14,828 < 15,100. It is covered for P, so under the frozen
  rule thistle is not a G1 gain.

This follows the frozen scorer, and the gate stands as counted.

**The same gate with "at least 6 of 10 seeds", reported only.**
- **Main reading, the rule applied to both arms alike:** signalbox drops from L3 and thistle from P.
  - Coverage: L3 34 and 44, P 32 and 41.
  - G1 3 (kelp, thistle, fishery_picked), G2 +5, H 0.
  - The coordinating session recounted this reading and agrees.
- **One-sided variant, the rule applied to L3 alone** (signalbox out, P unchanged): G1 2, G2 +4.

The gate passes in every reading. For blind_z2f the count with at least 6 of 10 seeds is reported beside the criterion. The criterion
itself stays C(L3) ≥ 35 by the frozen scorer.

## 4. The chance, stated before the fresh set

Method (plan §4):
- P(X ≥ 35) with X ~ Binomial(40, rate), exact.
- The rate is L3's coverage on the spent sets.
- The values are **point estimates under independence at a fixed rate**.
- The rate is probably optimistic, because L3 was developed on these sets.
- Dependence between tasks and uncertainty of the rate could shift the value either way. So a value is **not a strict upper bound**.

**Correction (2027-01-01T23:26:14Z, date -u).** Commit 4ec2cc41 said here: "Both assumptions favour L3, so each value is an upper
estimate", and below "about 87 in 100 against, at best". Both statements were wrong.
- Independence does not in general favour L3. 35 of 40 lies above the expected count at every rate used. Positive dependence between
  tasks widens the distribution, and that can raise this tail; uncertainty of the rate does the same.
- What does favour L3 is that it was designed with knowledge of the spent sets.

The frozen plan (docs/PLAN_Z2_L3_GATE.md §4) contains the same phrase ("the result is an upper estimate"). The plan is not edited; this
correction applies to it as well. The coordinating session found the error. No number changes.

| Rate | From | P(≥ 35 of 40) |
|---|---|---|
| **79/100** | L3 pooled, blind_z2b + blind_z2h (required) | **0.127** |
| **34/40** | L3 on blind_z2b (required) | **0.433** |
| 45/60 | L3 on blind_z2h (reported) | 0.043 |
| 78/100 | L3 pooled, at least 6 of 10 seeds (reported) | 0.099 |

**In plain words:**
- At the pooled rate, the likelier outcome on blind_z2f is "not met under the goal changed on 2026-12-31": about 87 in 100 against.
- Even at the blind_z2b rate, the rate of the set written from the same brief as blind_z2f, the chance is below one half.
- The spent-set coverage is no evidence for the goal. It only sets these expectations.

## 5. Next

1. Z2F_CODEX_RUNBOOK.md: a copy of Z2H_CODEX_RUNBOOK.md in which only the names, the paths and the brief sha change. It also carries
   the job list. It is committed and sent to the coordinating session, and the author run waits for its OK.
2. After the OK:
   - one Codex author and two strict reviewers, as in the runbook;
   - the output is sealed with its sha256, and only the sha and counts go to the coordinating session, which freezes the set by hash;
   - nobody reads a task before the measurement is counted.
3. One draw on blind_z2f (plan §6):
   - arms L3, P and gp2 U, seeds 0–9, budget 15,000, wall 3,600 s;
   - criterion C(L3) ≥ 35.

## 6. Files

| File | sha256 |
|---|---|
| research/symbolic_regression/binder_g/w2n_l3_dev_side.py | in the commit |
| l3_gate.json (research host, score directory) | b12b31de0233159e6b569870a0481435d54b87c319846e249e7d21984f90c7b9 |
| side_facts.json (score directory, written by the script above) | 611e4c847b0372a653d4b185a9a82879323ca781d086cf7121a6114ecf62b1f3 |
| scorer printout (.out) | ff4f5832d0483f7a208552a5dbec57a44f304f40ef99bc4845e21be1661c91d2 |
| SHA256SUMS over the development directory (4,372 files) | f422020fe9c70f03689e18f47316d9721c9acfbd7a7262a1342fa0681073fd92 |

The development directory and the stored P and gp2 U files are kept.
