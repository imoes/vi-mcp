# PREREG CT S2 — formalize instead of transliterate; validity instead of answers (revised Z12 stage)

Status: FROZEN 2026-11-28 13:32:23 UTC (date -u), the Qwen part; its sha256 is in PREREG_CT_S2.sha256. Coordinator's OK and recount of the
calibration (c2 149/300) on 28.11.2026. Code: CODE_S2.sha256 (s2.py, s2_score.py, s2_data.py, z3q.py, s1a_common.py, ct_s0.py,
clingo_run_portable.py, run_ct_s2_3070.sh); data: DATA_S2.sha256. The runner checks both before any training.
(Rule of the draft:) It becomes FROZEN when its sha256 is in PREREG_CT_S2.sha256 and committed. Freezing happens before any
scored S2 run and after the calibration pilot has fixed the difficulty setting (section "Calibration pilot").
- S* = c2 is fixed (28.11.2026).
- This text freezes the Qwen part (arms D, D-iter, G, GR; H1–H4).
- Part A2 is frozen separately (PREREG_CT_S2_A2.md) after its step calibration.
User decisions 27.11.2026, relayed verbatim by the coordinator:
- scope "Voller Vorschlag (Empfohlen)";
- order "Ja, so (Empfohlen)";
- GPU "3070 ist ein Test System also kann der ganze Tag da etwas laufen" (the day window; the user's night booking 21:30–06:00
  UTC stands; bookings go through the coordinator; no RunPod; the 3060 only if assigned).
Basis: RESULT_CT_S1B.txt (part B and its exploratory addendum), DIARY.md "Research after part B" (+ correction bc1f691),
PROPOSAL_CT_S2.md.

## Question
When the rules are given only in varied English and depth lives only in the facts, does Qwen3-0.6B + LoRA (part B recipe) reach
the right answer by a VALID route more often when it formalizes into clingo (solver derives) than when it writes the derivation?
Does a step-by-step derivation, checked after every step (solver in the loop), beat an all-at-once derivation? Does informative
solver feedback help repair more than feedback from another item?

## Items (s2_data.py, tests in test_s2.py)
- 12 entities; binary base predicates p1–p6, unary q1–q3.
- Two link relations L1 and L2, each of one form: plain, join, filter, inv, union (two clauses) or neg (negation as failure).
- A recursive target T: T(X,Y) :- L1(X,Y). T(X,Y) :- T(X,Z), L2(Z,Y).
- The question asks for the Y with T(eA,Y) and qK(Y).
- Distractor relations; 2–4 decoy entities with qK, none of them reachable through T.
- The program has the same shape at every depth. Depth d (number of T steps of the unique answer's shortest derivation) lives
  only in the facts. Uniqueness and depth are checked in Python and with clingo.
- English only. Every rule form, the target and the question have four templates. Templates 0–2 are used in training and in the
  in-template test files; template 3 only in the held-out-template test files.
- Setting S* = c2 (fixed by the calibration pilot, section "Calibration pilot"): every rule is variable-free prose
  (s2_data.py T_FORM_P), in four phrasing families ("link", "one thing … another", "connects a start to an end", and the
  held-out family 3, "arrow").
  - The target appears only as reachability (T_TARGET_P "reach": "one L1 link followed by any number of L2 links"), never as
    base and step clauses.
  - The question is variable-free (T_QUESTION_P).
  - One fixed reading line states the notation convention, identical in every item: R(a,b) is an R link from a to b, and q(a)
    means a is q.
  - Rule forms are those of mid and hard, with 2–4 distractor relations.
- Data seeds (random.Random strings, s2.py gen_items): training "ct-s2:s2:train" (10,000 items, depths 1–3, templates 0–2, setting S*, distribution main).
- Test files (600 items each, setting S*):

  | file   | depth | templates | distribution | role                                   |
  |--------|-------|-----------|--------------|----------------------------------------|
  | testI  | 1–3   | 0–2       | main         | in distribution                        |
  | testD5 | 5     | 3         | main         | held-out templates                     |
  | testD7 | 7     | 3         | main         | held-out templates (primary)           |
  | testT7 | 7     | 0–2       | main         | depth without template shift           |
  | testA5 | 5     | 0–2       | alt          | another sampling distribution (Paradox)|

  Item seeds are "ct-s2:s2:<file>"; the training rows (D-iter prefixes, rejection and repair rows) use "ct-s2:rows:main". Pilot
  items use "ct-s2:s2-pilot:*" and A2-cal items "ct-s2:s2-a2cal:*"; neither ever enters training or testing. (The draft named
  "ct-s2:train", "ct-s2:<file>" and "ct-s2-pilot:*"; corrected to the strings the code uses before freezing.)
- S* is the difficulty setting fixed by the calibration pilot.

## Arms (Qwen3-0.6B + LoRA, part B recipe: fp32, r 16 / α 32, lr 2e-4, 1 epoch, effective batch 16, activation checkpointing,
## Amendment 3 OOM handling)
- **D**: target = the gold derivation (lines "use <rule>: <premises> ⇒ <conclusion>", then "answer: eN").
- **D-iter**: one step per model call. Input: problem + "Steps:" + the accepted steps so far. Target: the next line.
  - Training rows: one random prefix per training item (10,000 rows), plus 2,000 rejection rows. In a rejection row the prefix
    is followed by a corrupted step and "Rejected: <s2_score.check_step reason>", and the target is the correct step.
  - At test, s2_score.check_step validates each step. A valid step is appended. An invalid step is not appended: the model gets
    "Rejected: <reason>" and calls again.
  - The item fails on the 3rd rejection (2 rejections are tolerated), after 40 calls, or when "answer: …" names an entity no
    accepted step derived.
  - Named asymmetry: D-iter's checker knows the formal rules (the gold clauses of the rules stated in the problem). This is the
    solver-in-the-loop design under test, the model deriving and a formal verifier checking each step. D gets no checker; G
    gets the solver only after it has formalized.
- **G**: target = the gold program.
- **GR**: G's rows plus 2,000 repair rows. A repair row has the problem, a masked wrong program (mutations: swapped arguments,
  dropped clause, wrong unary in the question, wrong relation name; mask as part B) and "Report: <s2_score.report of that wrong
  program>"; the target is the gold program.
  - GR is evaluated in three conditions on the SAME first try: "none" (first try only); "info" (up to 2 repair rounds with the
    real report of the item's current program); "perm" (up to 2 repair rounds with the report of another item's program, drawn
    from the same test file by a fixed seed, as in part B).
- G is also evaluated with "info", without repair training; this is descriptive.
- Seeds 0, 1, 2 per arm: 4 arms × 3 seeds = 12 scored runs. (The proposal listed GR-info and GR-perm as separate arms, 15 runs. They are evaluation conditions of ONE trained GR
  model, as GR rep/perm were in part B, so there are 12 runs; agreed by the user on 27.11.2026.)
- Greedy decoding. The token budget per call is 2 × the longest gold target of that arm over the training and test files
  (D-iter: the longest gold line). A budget hit counts as a failure.

## Scoring (s2_score.py)
- D and D-iter: **trace-valid** = every step is an instance of a gold clause from facts or earlier conclusions ("not q(e)" holds
  iff q(e) is not a fact), answer(a) is derived, and the final "answer: a" equals a and the gold answer.
- G and GR: **semantic** = the program gives exactly the gold answer on the item's facts AND agrees with the gold program's
  answer/1 set on K = 20 random fact sets (differential testing, seeded per item).
- Secondary (all arms): answer-only, reported raw and chance-corrected per item as (hit − 1/n_cand) / (1 − 1/n_cand), where
  n_cand is the number of entities with the asked property.

## Hypotheses (Holm over H1–H4, α 0.05; primary analysis on seed 0, replication = same direction in seeds 1 and 2)
- **H1 (primary)**: testD7, G "none" semantic > D trace-valid. Paired by item, exact two-sided McNemar.
- **H2**: testD7, D-iter trace-valid > D trace-valid. McNemar.
- **H3**: testD5 ∪ testD7, on the items whose first try is FLAGGED by the gold-free report (s2.flagged: anything but exactly one
  answer without remarks; only on these does a repair round happen): GR "info" semantic > GR "perm" semantic. McNemar; the items
  are fixed by the first try.
  - First tries that are wrong but unflagged (one wrong answer, no remark) cannot be repaired by gold-free feedback in either
    condition. They are counted descriptively.
- **H4 (equivalence; depth goes to the solver)**: G "none" semantic share on testT7 is at least the testI share minus 0.05. Holds
  if the lower bound of the 95 % Newcombe interval of (p_T7 − p_I) is above −0.05 in seed 0, and the point estimate is above
  −0.05 in seeds 1 and 2. Not Holm-adjusted; equivalence logic, stated separately.
- A hypothesis HOLDS only if its Holm-adjusted p is < 0.05 in seed 0 AND the direction is the same in seeds 1 and 2.
- Undertraining guard: an arm with a seed-0 testI share (its primary score) below 0.5 is "not learned in one epoch"; a failed
  hypothesis involving it is not read as an inability.
- Descriptive:
  - every arm, test file and condition;
  - template shift (testD7 vs testT7);
  - distribution shift (testA5 vs testD5 surface-matched);
  - answer-only raw and chance-corrected;
  - first invalid step position (D, D-iter);
  - rejection count (D-iter);
  - report classes (GR);
  - every arm's score by rule form of the links (inv, join, filter, neg, union, plain): the named risk of the calibration;
  - training seconds and tokens; oom_splits.
- Prediction stated before data: H1 holds; H2 open; H3 open; H4 holds.

## Calibration pilot (unscored; fixes S*, BEFORE freezing)
- Part B showed G at the ceiling, which made the repair test powerless. The pilot chooses the setting at which G's first try is
  semantic on 40–70 % of the held-out-template depth-5 items.
- Procedure:
  - Train arm G (recipe as above, seed 90) on 10,000 pilot items of setting "mid".
  - Evaluate the first try ("none") on 300 pilot items (depth 5, template 3).
  - If the share p is in [0.40, 0.70], S* = mid.
  - If p > 0.70, repeat with "hard". If p < 0.40, repeat with "easy".
  - S* is the setting whose p is closest to 0.55 among those run (at most 3 runs).
- If even "hard" gives p > 0.70, S* = hard, and the ceiling risk for H3 is named in the frozen text.
- The pilot's numbers go into the frozen text. The pilot model and data are never reused.

### Calibration outcome and amendment (28.11.2026; amendment draft in DIARY.md 16caa4c, literature corrected f7999a2)
- **Part 1** (run_ct_s2_pilot_3070.sh):
  - Numbers: mid p = 0.9833 (295/300), hard p = 0.97 (291/300), both above 0.70; "easy" not run. Recounted by the
    coordinating session: identical.
  - Failures:
    - mid: 5/5 in the recursive target clause.
    - hard: 7/9 in that clause, plus 2 relation mix-ups among the rules. By distractor count: 2 → 1/96, 3 → 5/107, 4 → 3/97.
  - Cause (s2_data.py, lines 34–80 at fb2094b):
    - The settings differ only in rule forms (mid = hard) and distractor count.
    - Every template, the held-out one included, reads the clause aloud with explicit variables X, Y, Z. Formalisation was
      transliteration, and no setting of these knobs could leave the ceiling.
- **Amendment** (user decision 28.11.2026, relayed verbatim: "C2 zuerst (Empfohlen)"): three new settings, built and tested
  before any of them ran (test_s2.py; mid, hard and A2-cal data regenerate byte-identically).
  - c2: variable-free prose, the target as reachability only.
  - c3: c2 plus near-copy distractors (the same base predicate as L1 or L2 with one change, never the same meaning).
  - c1: prose with the target in steps.
  - Order: c2 first; if p > 0.70, c3; if p < 0.40, c1; at most 2 runs.
  - S* = the setting whose p is closest to 0.55 among all pilot runs.
- **Part 2** (run_ct_s2_pilot2_3070.sh):
  - c2: p = 0.4967 (149/300, answer_ok 167, budget hits 0). It is in the band, so S* = c2 and c3/c1 were not run.
  - sha256: c2 eval.json af722fdf…; pilot2_result.json fc87c82f…; data/c2/pilotD5.jsonl 8ba74204….
- **Literature** (corrected paragraph, f7999a2): CLUTRR (one model, BiLSTM-Attention, 0.47 vs 0.83; BERT 0.23 vs 0.58) and
  RuleTaker (paraphrased theories, 66.6 % zero-shot vs 98.8 % with paraphrase training) indicate that paraphrase away from
  templates is harder for task-trained reasoners. FLD finds linguistic diversity irrelevant for provers (Table 8). None of them
  measures translation into clauses, so the choice of c2 rests on our failure analysis, not on these sources. FLD's distractor
  result (Table 10) motivated c3.
- **Named risk:** the band is reached mainly through one error class.
  - Failures by form at c2: 144/151 failing items are wrong only in link or distractor rules. Wrong clauses: inv 179/257,
    join 77/266, filter 34/236, neg 12/238, union 5/262, plain 2/242.
  - First-try p is 0.346 with an inverse relation (182 items) vs 0.729 without (118). The typical error keeps the argument
    order under the held-out phrasing "Turning an … arrow around".
  - It is a real formalisation error (argument order), but the repair test H3 and the template-shift comparisons depend
    largely on it. Results are reported by rule form as a required descriptive part.
- User decision 27.11.2026: "Ja, trainierter Pilot (Empfohlen)". The proposal's "pilot without training" could not calibrate the
  first-try share; the inconsistency is named in the diary. Generator and scorers were built and tested without training
  (c6a0865, d29ff4b).

## Part A2 — small model (user decision (b): the small model only for D and D-iter)
- **Not frozen with this text.** The A2 step count is measured first by A2-cal (TASK-CT-S2A-CAL, unscored, setting hard; rule: the
  smallest of 5,000 and 20,000 steps at which D's trace-valid share on calI is ≥ 0.5, mean of seeds 90 and 91, else 20,000 with
  the risk named).
  - Because S* = c2, A2-cal on hard is a lower bound; the count its rule picks is rerun on c2 data (own seeds) before the A2
    part is frozen as PREREG_CT_S2_A2.md.
  - No scored A2 run starts before that freeze. Everything below is the plan that freeze will make binding.
- RTX 3060 (user decision "3060 (Empfohlen)"; kit in the exchange repo, synthetic data only; the push needs the user's OK).
- Arms D and D-iter on the from-scratch model of part A (4.84 M, its recipe and tokenizer approach), 10 seeds each, the same S2
  items.
- Hypothesis A2-H: testT7 D-iter trace-valid > D trace-valid. Exact two-sided Wilcoxon over seeds, as part A.
  - testT7 is used rather than testD7, because part A showed the small model cannot follow unseen English phrasing; testD7 is
    descriptive.
- Separate Holm family. Compute is estimated from part A (about 32 min per job on the RTX 3060): 20 jobs, about 11 h. Slots go
  through the coordinator.

## Compute (part B measured)
- Qwen runs: about 1.6–1.9 h per run on the RTX 3070 for train + eval of 1,800 items. S2 evaluates 3,000 items, and D-iter needs
  up to 2d+2 calls per item, batched across items per call round.
- Estimate: D, G and GR about 2–2.5 h each; D-iter about 3–4 h (measured in the pilot of D-iter's eval speed, 50 items,
  unscored).
- 12 runs, about 30 h, i.e. about 3 day windows on the RTX 3070. Pilot: 1–3 runs, about 1.5 h each.

## Execution
- Main data: `s2.py data OUT --setting c2` (generator fb2094b), built 28.11.2026; the sha256 of every file are in
  DATA_S2.sha256.
  - 0 overlap with the 72,400 pilot and A2-cal problems, with the training items, and between the test files (checked).
  - The runner checks DATA_S2.sha256 before any training.
- s2.py: data, audit, train and eval for all four arms. Runner as run_ct_s1b_3070.sh, with START_BY and deadline per slot, the
  vision llama-server stopped and restarted plus probed, and code.sha256 checked.
- Outputs stay in the GPU host's job directory.
- Results are recounted from eval.json files verified by hash.
- Nothing is pushed to any exchange repo unless the 3060 is assigned.
