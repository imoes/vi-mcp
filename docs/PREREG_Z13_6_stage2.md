# PREREG Z13-6 stage-2 pin

Under PREREG_Z13_6 §3.4 (frozen at 65db9b64, sha 4628fd33…) this file records only shas, counts and commits. It changes nothing in §2
or §4–§5. The questions and labels stay in `~/Dev/data/z13-6*` (internal, never committed). All times are from `date -u` on
04.12.2026.

## Part 1 — assignments, writers, fixed checks (committed before the labeller runs)

### Assignments (§3.1)

- **Run:** 23:32:38Z, `scripts/z13_6_assign.py` (4be9221f…) over kb 0dd7f508… and needs 7b7396f3….
- **Output:** `assignments.jsonl` 68b6d440876ca2ed46814e99988f5b5c4c100476e222c8ac1d423d32072a52ba.
- **Contents:** 600 rows (7 types × 60, 9 near-miss kinds × 20). Every class is half de and half en. 6 writers × 100. At most 2 per
  entity per type. 0 unfilled placeholders.

### Writers (§3.2)

- Six fresh general-purpose subagents, started from 23:33Z.
- Each had its own directory with one read-only `input.txt`: the frozen brief (1d7ba635…) followed by its 100 lines.
- Each was told to read only that file and write only its `out.jsonl`.
- **Tool-call audit, read from the transcripts:**
  - every writer read only its own `input.txt` and wrote only its own files;
  - w5 also edited its own `out.jsonl` before handing back;
  - no writer opened any other file.

| writer | input sha256 | first output (kept as out_v1.jsonl where a redo followed) | final output |
|---|---|---|---|
| 1 | 2835ad8c31b65d478d92b1453e716f8abda52f35056512906d30c74c28613b3a | ed264617c048b4e28a9f41fd24ab5b12bda27990f001df7b6f31eee7a966f544 | 328843263c9f6826f7f6da077c5c1e1d6052ebc78ebc7a8d4a7433cce7f45d3d |
| 2 | d288eca97191748b5417b4ad22abbfa7fd966de983747d93e8e9d6a721ec8c1d | b490d00a46a2d36dbb59d504d79105df3a7a11569f7d8afb0205b3efd495a4cc | 79163702546f2bc69bf02578c763808f4f4a15dc5420ce24b6f344f23d7e7ab2 |
| 3 | 64ab1700fd4ca1004bc783da63754bb783d77902ee8a86b1696dfcee5175c157 | 0489ec168ca189b8a6d6b542e1c1b753ff0c15fcd1b2d35df8846bbfa81686d3 | c6c3848d1a86ea428fba3fbf47f3c18f799a2b86f3758a61fac55348322afe88 |
| 4 | 8b92ebb3385b86d879e44d2466e06a4b7611ab8fb7b0cb826668118c71c9959a | aa2c62f8ccb8afbf56f678430f1e6ccfd7f413083cec117ef115482fc701f198 | (no redo) |
| 5 | 9e163d4b18e324a01667a199e9acf0af3d05b61e7d82df1e70d79b1376d715fe | ee00579234927c8c657e7c0d8d1db0f1ce3eaee91bbb128eae9f9eef5687a848 | a9217982c2ae156ca58d7809f57cc44f28021b5fc03a485df2f4425f8ca99e36 |
| 6 | b00ed5933b9d8a64cc7d57d3d4867b77c691982bc078d094bf8b467dcb25ab71 | c2f0947f913e9a6025e407955bc8e8fe5d6d4d13a15032301fd02fa7847da47b | 3226f1688afcc30b92f57faaeb86513937e5c022b090cd139a51e8008d816360 |

### Fixed checks (§3.2)

The checks ran with `scripts/z13_6_prepare.py check DATA WRITERS d1 scripts/z13_6_writer_brief.txt ~/Dev/data/z13-4/questions.jsonl`
(script 921958cd…; Z13-4 questions 0ed78e98…).

**Round 1:** 590 of 600 passed.

| check | failures | items |
|---|---|---|
| equals_a_z13_4_question | 8 | w6 q072, q354, q582; w2 q164, q170; w3 q429, q567; w5 q557 |
| copy_6gram (rule d1) | 2 | w1 q109; w5 q515 |
| brief_copy_6gram | 0 | |
| word count, line break, empty, missing or duplicate, foreign ids | 0 | |

**Redo (once, to the same writer, with the check's name only):**
- No Z13-4 text was shown. A duplicate was described as "identical to a search text that already exists in another set".
- Each writer wrote a separate `redo.jsonl`, which was merged into `out.jsonl`. The first outputs are kept read-only as
  `out_v1.jsonl`.

**Round 2:** 599 passed.
- **q567** (writer 3, class near6) equalled a Z13-4 question again. It was **dropped** under §3.2 and is recorded in `drops.json`
  (526c9e20…) with the reason "equals_a_z13_4_question, second failure after one redo".

**Final files:**
- `questions.jsonl` c497f13a4b2ae2b116983e023e4688f3a4ec61a4a11983f83803ce7c25f9fef4.
- `checks.json` 19f4cd3938724f3535e8ddc5408773d7bcc76899fbffa1190d93ba8425a7a112.

**n = 599:**
- each of the 7 types 60;
- near-miss 179 (near6 19, every other kind 20);
- en 300, de 299.

An independent recount with separate code found 0 questions equal to a Z13-4 question.

## Part 2 — gold labels, adjudication, arm and score pins (committed before any arm runs)

### Labeller (§3.3)

- One fresh general-purpose subagent, started after part 1 (2cdce1dd).
- **Input:** `~/Dev/data/z13-6-label/`, built at 23:36:14Z by `z13_6_prepare.py label`.
  - `brief.txt` cda41b46e3f6e9fdfcef999ee6c1a14a5524d1d8916dd89ee17cc81fed29473e: the frozen Appendix B, extracted verbatim, with
    both boundary lines.
  - `lists.json` fbd9ebc05de12ad030d74cac0fd62fed7f70ca0ceea2962a57ab8c42a3dd548e: names 717, units 485, images 553; the same
    gazetteer as Z13-4.
  - `questions.jsonl` d553c369f15cfe654770e3f57f833a4102e71449abffeaeb13519b6cb06bed02: 599 questions, shuffled with
    `z13-6/label`, ids only.
- **Tool audit:** it read only those three files and wrote and edited only its `out.jsonl`; no other file. The harness counted 12
  tool uses.
- **Output:** 599 lines, 0 malformed; `out.jsonl` dea2f7d089d34aa0306ef3c4ab99c7bfbc62493dbae485df7a4e8fcbce76232c.

### Agreement with the intended atom (fixed rule)

- 582 of 599 agree (97.16 %). Cohen's κ over {intended type, none} = 0.966.
- All 179 near-miss items agree. All 5 count/absent/agree types agree, 60 of 60 each.
- **Disagreements: 17** (node_os 8, with_image 9).

### Adjudicator

- One fresh subagent.
- **Input:** `~/Dev/data/z13-6-adj/`.
  - `brief.txt` 62c46ae58349a0b1316b1b83997647ffdbf3740934baf56c1d2d535101de6541: the frozen Appendix C, the same file as Z13-4's.
  - `rules.txt` = Appendix B, cda41b46….
  - The same lists.
  - `cases.jsonl` 15ed8c4ab08e60000fa366bd93710eca47d45f713c9289003987369a062b5566: the 17 cases, labels in random order
    (`z13-6/adj`).
- **Tool audit:** it read only those four files and wrote only `out.jsonl`. The harness counted 6 tool uses.
- **Output:** 17 lines; `out.jsonl` bfa345109bb4030a628b570933002a98750b34388aa9b479cad4e5d06c7f3aac.
- **Result:** all 17 were adjudicated to the labeller's `goal(none)` (node_os 8, with_image 9). Its stated reason: the image name in
  each question matches more than one list entry, and Appendix B makes such a question unanswerable. This is the family limit of
  PREREG_Z13_6 §8.

### Final gold

- `gold.jsonl` 3f6bf75b1034e50a8ee65ed0637b9f62efb6a3ad47ce4dff1ae032014bd4d659.
- **n = 599, answerable a = 403** (≥ 299).
- **Not answerable: 196** = 179 near misses + 17 in-type items adjudicated to none (node_os 8, with_image 9).

### Within-set duplicate (found by the coordinator's recount; no rule applied after the freeze)

- q318 and q349 (both near6, gold none) have identical text after normalisation.
- The frozen checks have no within-set duplicate rule, so **both are kept**. That leaves 598 distinct texts.
- The RESULT names this as a limit and reports the verdict also with q349 removed, as a sensitivity line. The score script below
  computes it.

### Arms (PREREG_Z13_6 §2, unchanged)

| part | pin |
|---|---|
| logic tree | vi-logic-path 3de7a36b6dbd5abba424b6f97f74449c69c5ebac (clean); inventory_rules.py 6fd3a847…, inventory_translate.py a3364aa7…, inventory_facts.py 43164da9…, inventory_shadow.py d3c6b3fe…, rules/inventory.lp 5930a3f4… |
| primary arm LVc | `scripts/z13_6_run.py --arm LVc` (z13 1a12744a), sha 32d9dba37b55ec1cace5b470f922965efc4f6fa1ac8f39dccd310d8d8f35daa0, lvc_sha256 04fa92a8… |
| descriptive arm L | `scripts/z13_4_arm.py --translator large` in vi-logic-path at 3de7a36b, sha 1210065da4daead34e4ea41c251014e8cd303452719db5c21a2b086421d1a040 |
| model | the 35B on `<shared endpoint>/qwen35b`, read from /props at run start and end |

### Score script (named gap in the frozen text, closed here before any arm runs)

**The gap:** PREREG_Z13_6 §7 says "score twice with the pinned score script" but names none. It is pinned here, before any arm runs
and before any model output exists. It does not change §4–§5.

**The script:** `scripts/z13_6_score.py`, a copy of `scripts/z13_4_score.py` with these changes:
- Z13-6's data pins (the gold, assignment and question shas above);
- `BAR = 0.02`, the user's decision in §5;
- the Z13-4 D1 item list emptied;
- `--L` = the primary arm LVc and `--P` = the descriptive arm L, so the literalness key names the descriptive arm;
- added, descriptive only: the sensitivity line without q349, and LVc's check verdicts and contrast hits by intended class.

**Check:** scored once on a `--dry` (fake-model) LVc output of the fresh questions. It runs end to end; no model was called.

**Sha:**
  `scripts/z13_6_score.py` 17c3fa19b74bf9acceae6378dda3a905aea7fc4511d6e39a8303ee0df7e8145a.

## Corrections (after part 2 was committed at 998e3855, before any arm run)

- **Tool-call counts.** My transcript parse counted repeated transcript entries twice. The files each agent touched are unchanged
  by this correction; only the counts were wrong, and they now follow the harness's own count.
  - Part 1 said w5 "edited its own out.jsonl twice". The harness counted 3 tool uses for that first run (read, write, one edit).
  - Part 2 gave the labeller 15 and the adjudicator 9 tool calls. The harness counted 12 and 6.
