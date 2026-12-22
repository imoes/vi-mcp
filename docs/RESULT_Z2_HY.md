# Result of PREREG_Z2_HY: a teacher in front of the binder, with the teacher's samples as an ordering (TH) or as a filter (TF)

**Correction (2026-12-04, after 09:05Z):** the teacher called "the 27B" in this document is the 177B model Qwen3.8-Flash-Next (UD-IQ4_XS, 176.9 B parameters), served under an alias named 27B. No number changes. Evidence and scope: docs/CORRECTION_Z2_TEACHER_SIZE.md.

**Status:** confirmatory, as registered: PREREG_Z2_HY (frozen 4b82cb1e) with amendment 1 (window), amendment 2 (plumbing gate,
6b3c2776) and amendment 3 (35B teacher, 24634e63). Written 2026-12-04 by strand 72.

**Recount:** the coordinating session recounted at 06:06Z (date -u) and every number agrees:
- it reran score_z2hy.py into its own directory and got byte-identical output;
- it recounted independently with its own code from the raw files: Z2 counts, solved seeds, both Wilcoxon calls, the tasks where TH
  is worse, the unsolved tasks and the missing pairs.

**Verdict: Z2 NOT MET.** TH has fewer evaluations than gp2 U on **26 of 40** tasks; 35 were needed. **H-HY does not hold:** TH is
never below TF and is above it on 4 tasks (p = 0.966).

## 1. Decision numbers (z2/score_z2hy.py)

- **Run:** 2026-12-04 06:05:20Z with /usr/bin/python3 (scipy 1.16.3), after `sha256sum -c` of the prereg, its 19 files and amendments 2
  and 3 (all OK).
  - Command: `score_z2hy.py binder_g/blind_g8h/blind_tasks.py T35.jsonl TB TH TF gp2U`. Exit 0, empty stderr.
  - Output: z2hy_result.json, sha256 93c75a6b84c6aa241b0c3e859f27f2b4bdebce648d0caf65946a0b898ad45b50 (local data directory, not
    committed).

| measure | value |
|---|---|
| **Z2: tasks with TH median < G median** | **26 of 40 (needed ≥ 35) → not met** |
| H-HY: TH < TF, wilcoxon(less, zero_method wilcox) over 40 task medians | fewer 0, more 4, tie 36; W = 10, p = 0.966 → does not hold |
| Z2 count, descriptive: T / TB / TF | 20 / 28 / 28 |
| TH vs TB, descriptive (the same call) | fewer 0, more 4, tie 36; W = 10, p = 0.966 |
| teacher-verified (task, seed) pairs | 204 of 400 |
| solved seeds (of 400): G / T / TB / TH / TF | 312 / 204 / 350 / 350 / 347 |

- **Prediction** (PREREG §1, Hypothese before data): about 30 of 40, Z2 probably missed, TH ≤ TF.
  - Z2 was missed, as predicted, but 4 tasks below the predicted 30.
  - TH ≤ TF held on every task. That is the opposite of the direction H-HY tests.
- **Missing results**, each counted as CENSOR and listed by the scorer:
  - G bookbinding_leather seeds 2 and 8;
  - TB, TH and TF standards_citations seed 2.
  - §4 gives the reasons.

## 2. Task medians (evaluations; C = CENSOR 15,100)

The medians are copied from the two scorer outputs by z2/describe_z2_result.py (§5). TR is PREREG_Z2_TR's arm (RESULT_Z2_TR.md),
shown here for comparison.

| task | G | T | TB | TH | TF | TR |
|---|---|---|---|---|---|---|
| accessibility_audit | 5036 | 5 | 5 | 5 | 5 | 5 |
| air_quality_alerts | 3 | 1 | 1 | 1 | 1 | 1 |
| amusement_ride_access | 123 | C | 136 | 7619 | 136 | 735 |
| bookbinding_leather | C | C | 149 | 149 | 149 | 749 |
| calibration_traceability | C | C | 744 | 7864.5 | 744 | 1344 |
| census_followups | 10 | 1 | 1 | 1 | 1 | 1 |
| circus_load_paths | 359 | 2.5 | 2.5 | 2.5 | 2.5 | 2.5 |
| coin_valuables | 19.5 | 1 | 1 | 1 | 1 | 1 |
| comic_grails | 22 | 2 | 2 | 2 | 2 | 2 |
| consent_data_flows | 1514.5 | C | C | C | C | C |
| crowdfunding_settlement | 288 | 6 | 6 | 6 | 6 | 6 |
| dye_workshop_orders | C | C | C | C | C | C |
| encyclopedia_mutual_links | 7.5 | C | 90 | 90 | 90 | 9 |
| ev_charger_match | 6 | 1 | 1 | 1 | 1 | 1 |
| fireworks_finale | 1062.5 | 2 | 2 | 2 | 2 | 2 |
| grant_fundable | C | C | C | C | C | C |
| handmade_paper_grades | 881.5 | C | 322 | 322 | 322 | 920.5 |
| hvac_filter_warnings | 2932.5 | C | 369 | 369 | 369 | 969 |
| ice_sculpture_rivals | 363.5 | C | 791 | 791 | 791 | 11 |
| kite_flying_days | 3 | C | 13 | 13 | 13 | 337 |
| lighthouse_relief | 16.5 | 4 | 4 | 4 | 4 | 4 |
| magazine_missed_issues | 1056.5 | C | C | C | C | C |
| magic_props_hidden | 76.5 | C | 51 | 51 | 51 | 11 |
| matchmaking_pairs | 9882.5 | 1 | 1 | 1 | 1 | 1 |
| microscopy_induction | C | C | 16 | 16 | 16 | 616 |
| optician_pickups | 3.5 | 1 | 1 | 1 | 1 | 1 |
| origami_easy_folds | 4 | 5 | 5 | 5 | 5 | 5 |
| parade_theme_changes | 828.5 | 1 | 1 | 1 | 1 | 1 |
| playground_inspection | 255 | 2 | 2 | 2 | 2 | 2 |
| procurement_release | 915 | C | 681 | 8092 | 681 | 1264.5 |
| recruitment_interviews | C | 1 | 1 | 1 | 1 | 1 |
| relief_shelter_supplies | 292 | 1 | 1 | 1 | 1 | 1 |
| river_pollution | 427.5 | 1 | 1 | 1 | 1 | 1 |
| scuba_dive_permission | 333.5 | 1 | 1 | 1 | 1 | 1 |
| smart_home_inverters | C | 7552 | 203 | 203 | 203 | 10 |
| soap_allergen_labels | 12.5 | C | 89.5 | 89.5 | 89.5 | 16 |
| space_station_escape | C | C | C | C | C | C |
| spreadsheet_cycles | 1649 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 |
| standards_citations | C | C | C | C | C | C |
| toy_safety_labels | 2134 | C | 529 | 7842 | 529 | 1129 |

- **TH against G:**
  - fewer on 26 tasks, tie on 4, more on 10 (from score_z2hy's task medians);
  - the 4 ties are the 4 tasks no arm solves (§3).
  - The 10 "more" tasks, as (TH, G):
    - amusement_ride_access (7619, 123); procurement_release (8092, 915); toy_safety_labels (7842, 2134);
    - consent_data_flows (C, 1514.5); magazine_missed_issues (C, 1056.5);
    - encyclopedia_mutual_links (90, 7.5); ice_sculpture_rivals (791, 363.5); kite_flying_days (13, 3);
      origami_easy_folds (5, 4); soap_allergen_labels (89.5, 12.5).
  - procurement_release and toy_safety_labels are fewer in TB (681, 529) and lost in TH only through the stage penalty of §3.
    That is TB's 28 against TH's 26.

## 3. Descriptive findings

- **The filter TF is the binder TB on this set.**
  - TB's and TF's task medians are equal on all 40 tasks.
  - Per pair: 192 of 195 TF result files have exactly TB's (solved, evals).
  - The 3 that differ are calibration_traceability seeds 1, 2 and 5. TF did not solve them (3,044 / 14,295 / 2,596 evaluations);
    TB did (855 / 1,246 / 1,004).
  - Reason (from the prior files): on the fallback pairs the teacher's 8 samples mention nearly every input predicate, so TF's
    active set, the predicates with non-zero share, is the whole vocabulary. On calibration_traceability one needed predicate,
    expired, has share 0 in some seeds.
- **Where TH is worse (4 tasks), the cost is one fixed stage budget.**
  - z2/describe_z2_result.py lists per seed T, TH and TB.
  - On all 39 fallback pairs of these 4 tasks, TH's first stage fails; it is the top k0 = 3 inputs by prior share.
    - On 34 pairs it fails at its cap: STAGE_SHARE 0.5 × 15,000 = 7,500 evaluations (binder_g3_prior.py:75).
    - On 5 pairs it exhausts its restricted space earlier, at 821 to 3,782 evaluations: amusement s3 and s5, calibration s0, s1
      and s9.
    - **Correction** (2026-12-04, the coordinating session's recount): the first version of this file (32b8ce4f) said 33 and 6.
      The right counts are 34 and 5; the 5 pairs listed were already the right ones.
    - The next stage, the full vocabulary, then solves the pair in about TB's own count.
  - Examples: procurement_release seed 0 has TH 8,083 = 7,500 + 583 against TB 661; toy_safety_labels seed 0 has 7,834 against
    526.
  - In all four tasks the excluded predicate is needed. It either ties at share 1.0 and loses the tie by declaration order
    (director_signed, labelled), or has a low share (ride_kind 0.625, expired 0.125).
  - Over all 195 TH runs (stages field):
    - 107 were solved in a single stage, and 33 stayed unsolved in a single stage;
    - 55 needed a second stage after a failed first stage: 39 were solved in it, 16 stayed unsolved.
- **TH against TB:** TH equals TB on 145 of 195 pairs (same solved, same evals) and is never lower on a task median.
- **The 4 tasks no arm solves** (median CENSOR in G, T, TB, TH, TF and TR): dye_workshop_orders, grant_fundable,
  space_station_escape, standards_citations. All are kind c (RESEARCH_Z2_2026-12-03 §1).
  - The prereg (§5, "Missed") asks to class them. A class finer than kind would need reading the tasks, and g8h is blind (read by
    scripts only). So the class stays "kind c; unsolved by gp2, binder-G2 and the 35B teacher with K = 8".
  - consent_data_flows and magazine_missed_issues are unsolved by every teacher arm but solved by gp2 (medians 1,514.5 and 1,056.5).
- **W1** (descriptive line only, never the verdict): with the 4 tasks no arm solves outside the denominator, TH would count 26 of 36.
- **Teacher accounting (35B, T35.jsonl; BUSTLE §3: beside the measure, not in it):**
  - 2,003 rows over 400 pairs; rows from 17:51:42Z to 01:46:17Z. The unit ended with Result=success, exit 0.
  - Stages: train 1,244, does_not_translate_or_solve 421, solved 204, stress 125, request_failed 8, verify 1.
  - finish_reason: stop for 1,995 rows, none for the 8 failed requests.
  - Latency of the 1,995 answered requests: sum 19,523.8 s, median 1.11 s, max 792.86 s.
  - Tokens: prompt 4,461,179, completion 1,190,735.

## 4. Deviations and limits, named

1. **Night 2's gate stop (17:03:24Z) and amendment 2.**
   - The frozen plumbing gate counted does_not_translate_or_solve as a failure and stopped the resumed run at 8 of 10.
   - The user decided (option a) that the gate is one gate per run; a resume checks plumbing only (teacher_z2_resume.py, one line).
     See docs/PREREG_Z2_HY_amendment_gate.md.
2. **The external stop of the 27B (2026-12-03 17:44:28Z).** The 27B was taken down for another test. T.jsonl then had 991 rows,
   sha256 e2b631fe…, with 256 of 400 pairs complete.
3. **Amendment 3: the teacher is the 35B** (Qwen3.6-35B-A3B-UD-Q4_K_XL), by the user's decision because it is faster. It ran as a
   complete new run into T35.jsonl (sha256 4aa814f77f3773ab515cefb183dbd51d52f00ab18349f0429101ad42d9827222). All arms are computed
   from it. The prediction (about 30) was kept as written for the 27B.
4. **The 27B rows, descriptive only** (never scored): T.jsonl's 256 complete pairs cover seeds 0–5 and 16 pairs of seed 6.
   - On exactly those pairs the 27B verified 169 and the 35B 128; both verified 116, the 27B alone 53, the 35B alone 12
     (describe_z2_result.py with T.jsonl).
   - Hypothese, not tested: with the 27B as teacher the T count, and through it TH's, would have been higher.
   - Every arm uses the same teacher, so the model change does not confound the comparisons between arms. The 27B–35B comparison
     itself is post hoc and covers 256 pairs only.
5. **8 teacher samples cut by the proxy.**
   - 8 requests ended with HTTP 504 Gateway Time-out from the proxy in front of the 35B endpoint. They were scored, as
     teacher_z2.py:101–102 states, as unverified samples.
   - The (task, seed, sample) cuts:
     - amusement_ride_access s1: samples 0, 2;
     - amusement_ride_access s3: samples 5, 7;
     - amusement_ride_access s4: sample 3;
     - amusement_ride_access s6: samples 3, 4;
     - smart_home_inverters s3: sample 1.
   - The first two took exactly 900 s each (teacher log). The client's own timeout is 3,600 s (t1/teacher.py:95), so the cut is
     the proxy's.
   - All 5 affected pairs ended unverified. Whether a cut sample would have verified is unknown. Hypothese, not shown: these are
     runaway generations.
6. **2 gp2 jobs killed by memory: CENSOR, as pre-stated (§3).**
   - bookbinding_leather seeds 2 and 8 ended exit 137 on both tries at MemoryMax 4G (gp2U exits.txt, 2026-12-01).
   - This favours the teacher arms on that task. Its G median is CENSOR, so TH's 149 counts as fewer.
7. **3 wall-limit CENSORs:** standards_citations seed 2 ended exit 124 (3,600 s) on both tries in TB, TH and TF. TB's run of
   2026-12-01 did the same. The task is unsolved by every arm anyway.
8. **Placement:**
   - The CPU arms ran on the CPU research host with 4 workers in total (PREREG_Z2_TR's limit, which is stricter than the host's),
     from 01:48:22Z to 06:05:09Z.
   - Before each worker start: ≥ 16 GB available and load < 28.
   - Every run on try 1 had exit 0, except the 3 timeouts above.

## 5. Files

- research/symbolic_regression/z2/describe_z2_result.py (descriptive only; decides nothing; standard library):
  - usage: `describe_z2_result.py T35.jsonl TB TH TF TR z2hy_result.json z2tr_result.json T.jsonl`;
  - run twice at 06:09Z with identical output (sha256 cef902aa…4885).
- Data, local and not committed:
  - ~/Dev/data/z2/teacher/T35.jsonl and T.jsonl;
  - ~/Dev/data/z2cpu/{TB, TH, TF, TR, gp2U};
  - ~/Dev/data/z2/score/{z2hy_result.json, z2tr_result.json, describe_z2.1.json}.

## 6. Decision (PREREG §5)

Missed. Which route continues Z2 is the user's decision. Nothing further starts on its own.
