# PREREG CT EI A, Amendment 1 (FROZEN): an informative verifier, eligible seeds, and step matching for a rerun of stage A

**Status:**
- **Frozen** after the coordinator's check and the user's yes. The user's decision (decision sheet of 11.12., relayed by the
  coordinator at 11:04:51Z): Amendment 1, with Amendment 2 (ten more seed models) on top. The freeze commit carries the date.
- Draft v1: 2de559f5. The coordinator's check of v1 asked for: (1) a structurally different check, i.e. a mutation score plus
  per-rule sensitivity sets; (2) pre-check E inside the frozen protocol; (3) what arm a2 can show; and a disjointness table.
  Draft v2 (2b36a3f2) answered all four. The frozen text is v2 plus one sentence in §1.2 (the limit the coordinator named in
  the check of v2) and this status block.
- It amends PREREG_CT_EI_A.md (9bee361f…) for a rerun of stage A. What it does not change stays as frozen there.
- **Amendment 2** (PREREG_CT_EI_A_AMEND2.md) adds the seeds G_s10 … G_s19 and changes §2's seed set and §5's cost. Read both.
- All measurements below are post hoc on existing files or made by code; no model was trained or sampled for this amendment.

## 1. Verifier and audit (finding D1 of RESULT_CT_EI_A.md, 875b0b24)

**1.1 The verifier in the loop and in the primary metric: `verify_informative(item, program, n=40)`.**
- It checks the item's own facts plus 40 dense fact sets (dense_facts, tag "ct-ei:v2", at most 400 draws) on which the gold
  program answers something.
- An item with fewer than 40 such sets is refused as "uninformative item" and never accepted.
- Screens, comparison and refusal classes are those of verify().

**Calibration** (results_ei/ei_v2_calib.json 0f093682…, post hoc on all 23,070 kept stage-A programs):

| informative sets | audit failures refused | audit passes refused |
|---|---|---|
| 10 | 466 of 471 | 0 of 22,599 |
| 20 | 470 of 471 | 0 of 22,599 |
| **40** | **471 of 471** | **0 of 22,599** |

- 40 is the smallest tested value that catches every program the frozen audit refused and refuses none it accepted.
- Every training, blind2 and eligibility question reaches 40 informative sets within 400 draws (1,000, 1,000 and 200 of them).

**1.2 Precondition: mutation score, structurally independent of stage A's programs** (ei_mutants.py; results_ei/ei_mutants_amend1.json, bc69ad08…).
- **The mutants:** for every gold program of the 1,000 training questions and the 1,000 blind2 questions, one seeded mutant per
  observed error kind:
  - head_swap: an answer-relevant rule under another relation name;
  - filter_swap: q_k to q_j in one rule;
  - rule_drop: an answer-relevant rule deleted;
  - rule_extra: a copy of a rule under another name;
  - answer_edit: one relation of the answer rule replaced.
- **Semantically different** means the mutant differs from gold on the item facts or on some audit2 set (§1.3). The **escape
  rate** is the share of semantically different mutants that verify_informative accepts.
- **Registered ceiling: escape rate ≤ 1 %, overall and per kind.** It is a precondition of the run: above it, no run, and the
  verifier is revised.
- **Measured (2026-12-10 22:33–22:38Z): 0 escapes of 7,597 semantically different mutants.**

  | kind | head_swap | filter_swap | rule_drop | rule_extra | answer_edit |
  |---|---|---|---|---|---|
  | different / escaped | 1,999 / 0 | 762 / 0 | 1,999 / 0 | 878 / 0 | 1,959 / 0 |
  | no difference found (counted apart) | 1 | 689 | 1 | 1,122 | 41 |

- **The test's own power:** the same mutants judged by stage A's old verify() on 300 training questions
  (results_ei/ei_mutants_oldverify.json, cb1bcbba…): **98 of 1,136 different mutants escape (8.6 %)**. So the mutation test
  separates the old verifier from the new one.
- "No difference found" covers mutants of rules the answer never uses, or filters with no effect. They are counted, not hidden.
- **Limit:** "semantically different" is decided on audit2's sets, which come from the same family of random worlds as
  verify_informative's. A mutant that differs from gold only outside that family stays invisible to both, so the escape rate
  says nothing about such mutants.

**1.3 The audit (invalidity rule): audit2.**
- It uses 200 informative dense sets (its own tag, "ct-ei:audit2") plus **per-rule sensitivity sets**: for each answer-relevant
  gold rule, a dense set on which deleting that rule changes gold's answer, found by a seeded search of at most 300 draws.
- **Feasibility:** on the 2,000 questions above, 7,092 sensitivity sets were found. 3 answer-relevant rules got none within 300
  draws; they are counted, and their programs are still checked on the 200 informative sets.
- Rules that the answer does not depend on (static dependency from answer/1) get no sensitivity set by definition: deleting them
  never changes an answer.
- **Invalidity rule:** more than max(5, 0.5 %) failures among the kept self-generated programs make the run invalid.
- **Named limit:** verifier and audit use the same family of random worlds. The mutation score (§1.2) is the structurally
  different check, but its error kinds were taken from stage A's failures.

## 2. Pre-check E is part of the protocol (finding D2)

- **Order:** after the freeze and the coordinator's go, run_ei_a1_3060.py first runs **E**. Every pinned G_sN answers the 200
  questions of **elig_A13.jsonl** (47e630aa…) greedily, and verify_informative decides.
  - The result is written as precheck_e.json. Its sha256 goes into the run log, and the coordinator gets it with the results.
- **The rule:** eligible iff greedy accuracy ≤ 0.90. **Fewer than 3 eligible seeds: no run.** With 3 or more, the run goes on with
  exactly the eligible seeds, as frozen.
- **Expectation** (Hypothese, from stage A's blind start): s0, s1, s9.
- **The option of 10 more seeds is not part of this amendment.** It goes to the user's decision sheet. If the user wants it, it
  becomes Amendment 2, with its own freeze, before E.
- **Power by the number S of eligible seeds** (ei_power.py, exact, α = 0.025 two-sided, power 0.8, 1,000 items per seed,
  discordance 0.20; frozen as X):

  | S | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
  |---|---|---|---|---|---|---|---|---|
  | X (points) | 2.6 | 2.3 | 2.0 | 1.8 | 1.7 | 1.6 | 1.5 | 1.4 |
  | falsifier 2: b ahead in at least | 3 | 3 | 4 | 4 | 5 | 5 | 6 | 6 |

  - On stage A's weak seeds, a and b disagreed on 13–85 % of the items. At discordance 0.50 the pooled MDE for S = 3 is 4.1
    points, so X = 2.6 is not cautious for such seeds. It is kept, for comparability with stage A's rule, and this is named here.

**New blind set and disjointness** (ei_disjoint.py; results_ei/disjoint_blind2.json, 6b1417b6…). blind2_A13.jsonl has 1,000
questions (8eaff68c…), code-made with tag "blind2" and sealed. Overlap counts on three sha256 keys per question (problem text,
facts + goal, G + facts):

| blind2 against | text | facts + goal | G + facts |
|---|---|---|---|
| train_A13 (7cc3912f…) | 0 | 0 | 0 |
| blind_A13 (58a5a18a…, spent) | 0 | 0 | 0 |
| elig_A13 (47e630aa…) | 0 | 0 | 0 |
| p3a_questions (bbafdcf5…) | 0 | 0 | 0 |
| S1A train_G / dev / testI / testD5 / testD7 | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |

Positive control: blind2 against itself gives 1,000 on each key, and S1A testI against itself 300.

## 3. Step matching (finding D3)

- **Primary control a:** from G_sN, on train_G plus the gold program of every training question, with as many steps as b's final
  model (the plan matches b2's trained tokens, about 1,000 steps, ±2 %).
- **Reported-only arm a2:** the same rows, the same batch-order rule and **the same seed tag** as a, token-matched to b1 + b2
  (about 2,000 steps).
  - a2 and a therefore differ **only** in the number of steps, the token target and the length of the cosine schedule.
  - Their first batches are the same.
- **What a2 can show:** whether more steps on the same gold data change the result. That is finding D3's open question.
- **What a2 cannot show:** anything about gold against self-generated programs. That comparison is H1 (b against a, at equal
  final steps).
- **Reading, fixed now:**
  - If a2 ≫ a (by more than X), it is read as **"steps matter"**, not "gold matters". H1 is still decided by b against a.
  - If b beats a but not a2, the report says "EI beats SFT at equal final steps, not at equal total steps".
- **Why this is a design choice:**
  - H1 compares final weights, so equal final steps is the fair primary match. The summed cost is reported.
  - No primary source we read prescribes either match: STaR (arXiv 2203.14465, Table 2) and ReST/ReST-EM (arXiv 2308.08998,
    2312.06585) match data or samples, and Havrilla et al. match rollouts (arXiv 2403.04642).

## 4. Unchanged from PREREG_CT_EI_A

- K = 8 at T = 1.0; at most 2 kept per question over the rounds, shortest first; c′ with 2 code variants; lr 3e-4; 1,000 steps
  per round; reset to G_sN; the training pool train_A13.
- Exact McNemar per seed; the pooled sign test; Holm order (H1 at 0.025, H1c at 0.05 only if H1 holds).
- Falsifier 1 with X by S; falsifier 3 with Y = 2 points; greedy evaluation plus pass@8 on a seeded 200.
- New seed tags "ct-ei:A1:…": this is a new draw.

## 5. Code, tests, dry run, cost

- **Code** (sha256): run_ei_a1_3060.py e7addcf6…, ei_a1_score.py 571c89af…, ei_verifier.py 33ab5f1f…; unchanged from stage A:
  ei_train_a.py 2e2227b7…, ei_sample.py bf3d8675…, ei_variants.py b31f8bad…, s2_score.py 2383addd….
- **The changes against the frozen stage-A code:**
  - verify_informative through PersistentVerifier in the loop and in E;
  - arms a and a2;
  - E and its eligibility rule;
  - blind2;
  - the scorer's X by S, falsifier 2 by S, audit2 and the a2 comparisons.
- **Tests:** 62 of 62 pass under clingo 5.8.3 (2026-12-10 ~22:58Z), including the new tests:
  - informative sets are non-empty;
  - a rule moved under another name is refused;
  - an uninformative item is refused;
  - audit2 accepts gold and refuses a dropped relevant rule;
  - answer_relevant ignores unused relations.
- **CPU dry run** (22:43–22:53Z; smoke checkpoint for three seeds; 4 questions, 4 steps; P3 questions in place of the sealed
  sets; plumbing only):
  - E, both rounds, a and a2, the five evaluations, SHA256SUMS: done.
  - The scorer ran on the dry outputs: S = 3, falsifier 2 at 3, X = 2.6.
  - Token-match warnings appeared at 4 steps only, from granularity; stage A at real size stayed within 0.05 %.
- **Cost (Schätzung, from stage A's run):** E about 10 min; about 1.3 h per eligible seed. With 3 seeds about 4 h on the
  3060, within its 12-hour frame.
- **3060 slot:** given by the coordinator. No GPU before the freeze and the coordinator's go.
