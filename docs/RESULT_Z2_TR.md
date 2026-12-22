# Result of PREREG_Z2_TR: the teacher's samples, then a model-free repair, then the binder

**Correction (2026-12-04, after 09:05Z):** the teacher called "the 27B" in this document is the 177B model Qwen3.8-Flash-Next (UD-IQ4_XS, 176.9 B parameters), served under an alias named 27B. No number changes. Evidence and scope: docs/CORRECTION_Z2_TEACHER_SIZE.md.

**Status:** confirmatory, as registered: PREREG_Z2_TR (frozen 9cca99e7; design = docs/PREREG_Z2_TR_draft.md 872b31f6 as smoked).
Its teacher input is T35.jsonl, by PREREG_Z2_HY amendment 3 §4 (an input path, not a design change). Written 2026-12-04 by
strand 72.

**Recount:** the coordinating session recounted at 06:06Z (date -u) and every number agrees:
- it reran score_z2tr.py and got byte-identical output;
- its own recount from the raw files gives TR 27 and 352 solved seeds, and TR vs TH 9 / 5 / 26 with p 0.136.

**Verdict: Z2 NOT MET.** TR has fewer evaluations than gp2 U on **27 of 40** tasks; 35 were needed. **H-TR does not hold** (TR < TH:
p = 0.136).

## 1. Decision numbers (z2/score_z2tr.py)

- **Run:** 2026-12-04 06:05:21Z with /usr/bin/python3 (scipy 1.16.3), right after score_z2hy.py. Before it, `sha256sum -c` of
  PREREG_Z2_TR and its 5 files and of PREREG_Z2_HY's 19 files: all OK.
  - Command: `score_z2tr.py binder_g/blind_g8h/blind_tasks.py T35.jsonl TR TB gp2U z2hy_result.json`. Exit 0, empty stderr.
  - Output: z2tr_result.json, sha256 f0c13ef6284f70a18384ae15cfd14a0bbf14c4c0c4b845e0b2a0b0876694935b (local, not committed). Its
    input z2hy_result.json has sha256 93c75a6b…5b50 (RESULT_Z2_HY.md).

| measure | value |
|---|---|
| **Z2: tasks with TR median < G median** | **27 of 40 (needed ≥ 35) → not met** |
| H-TR: TR < TH, wilcoxon(less, zero_method wilcox) over 40 task medians | fewer 9, more 5, tie 26; W = 35, p = 0.136 → does not hold |
| TR against G | fewer 27, tie 4 (the 4 tasks no arm solves), more 9 |
| repair pairs / solves / counted evaluations | 196 / 67 / 83,903 |
| repair CPU seconds (repair_tr.py's own "seconds", summed) | 7,741.3 |
| solved seeds TR (of 400; describe_z2_result.py, by the scorer's definition) | 352 (G 312, TH 350) |

- **The task medians of all arms** are in RESULT_Z2_HY.md §2.
- **TR < TH** on 9 tasks (TR, TH):
  - amusement_ride_access (735, 7619); calibration_traceability (1344, 7864.5); procurement_release (1264.5, 8092); toy_safety_labels
    (1129, 7842). TR's binder is TB, not TH's staged binder, so TH's stage penalty (RESULT_Z2_HY §3) does not apply.
  - encyclopedia_mutual_links (9, 90); ice_sculpture_rivals (11, 791); magic_props_hidden (11, 51); smart_home_inverters (10, 203);
    soap_allergen_labels (16, 89.5). Here the repair solved the median seed within a few evaluations.
- **TR > TH** on 5 tasks:
  - bookbinding_leather (749, 149); handmade_paper_grades (920.5, 322); hvac_filter_warnings (969, 369); kite_flying_days (337, 13);
    microscopy_induction (616, 16).
  - On these the repair fails on the median seeds and adds its cap of 600 before the binder. The difference is exactly +600 on
    bookbinding_leather, hvac_filter_warnings and microscopy_induction. It is +598.5 and +324 on the other two, whose median mixes
    seeds.
- **TR > G** on 9 tasks:
  - amusement_ride_access (735, 123); consent_data_flows (C, 1514.5); encyclopedia_mutual_links (9, 7.5); handmade_paper_grades
    (920.5, 881.5); kite_flying_days (337, 3); magazine_missed_issues (C, 1056.5); origami_easy_folds (5, 4); procurement_release
    (1264.5, 915); soap_allergen_labels (16, 12.5).
- **Missing**, each counted as CENSOR and listed by the scorer:
  - G bookbinding_leather seeds 2 and 8;
  - TB standards_citations seed 2.
  - RESULT_Z2_HY §4 gives the reasons.

## 2. Prediction against outcome (PREREG_Z2_TR_draft §1, Hypothese before any g8h teacher data)

| stated | outcome |
|---|---|
| TR − TH between −2 and +2 tasks | +1 (27 − 26) |
| Z2 met only if TH reaches about 33; probably missed | TH 26; missed |
| H-TR probably fails, at most a few tasks differ | fails; 14 tasks differ (9 / 5) |
| would show the reasoning wrong: TR − TH ≥ 3, ≤ −3, or no repair solve on g8h | none: +1, and 67 repair solves |

- "At most a few tasks differ" was too low: 14 tasks differ. The count difference stays small because gains and losses nearly cancel
  against G.
- The near-miss class does transfer to g8h: 67 of 196 fallback pairs were repaired. That is 34 %, against 2 of 7 (29 %) on g8e
  seed 0.

## 3. Deviations and limits, named

- **The teacher deviations of PREREG_Z2_HY apply unchanged** (RESULT_Z2_HY §4):
  - night 2's gate stop at 17:03:24Z and amendment 2;
  - the external 27B stop at 17:44:28Z;
  - amendment 3 (35B, T35.jsonl);
  - the 8 proxy-cut samples (HTTP 504 after 900 s). All 5 affected pairs entered the repair as unverified pairs.
  - The 27B rows (T.jsonl) are descriptive only.
- **CENSORs:**
  - the 2 gp2 jobs killed by memory (bookbinding_leather s2, s8; CENSOR as pre-stated);
  - TB's wall-limit CENSOR on standards_citations s2. TR inherits it, because TR reuses TB's runs.
- **Repair runs:**
  - 196 runs on 2 of the 4 workers, from 01:48:22Z to 02:54:08Z.
  - All on try 1 with exit 0; 196 result files.
  - The coordinating session checked that their names equal the unverified pairs of T35.jsonl (0 missing, 0 extra).
- **A leftover line in a frozen file.** z2/score_z2tr.py's docstring still begins "DRAFT for PREREG_Z2_TR … NOT frozen". The file is
  the frozen one: sha256 3c9d32db…, as listed in docs/PREREG_Z2_TR_files.sha256. The line is stale text from before the freeze; the
  file was not changed.
- **W1** (descriptive line only, never the verdict): with the 4 tasks unsolved by both TR and G outside the denominator, TR would
  count 27 of 36. The 4 tasks are dye_workshop_orders, grant_fundable, space_station_escape and standards_citations.
- **Cost accounting** (BUSTLE §3: beside the measure, not in it):
  - repair 7,741.3 CPU s;
  - the teacher's latency, 19,523.8 s, and its tokens are in RESULT_Z2_HY §3.

## 4. Decision (PREREG_Z2_TR_draft §4)

Missed. The result goes to the user with the D1/D2 question unchanged. Nothing further starts on its own.
