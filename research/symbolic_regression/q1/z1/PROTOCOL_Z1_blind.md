# PROTOCOL Z1 — blind second annotation of the coverage base sets (step 1: 58 facts, step 0b: 42 facts)

Written 02.12.2026, finished 10:42 UTC (date -u; file times by stat). Mandate: user decision 02.12.2026 ~10:37 UTC, relayed by the coordinator ("Z1: all three
proposals approved … first the blind second annotation … write a short protocol first … freeze its sha, then annotate; report
agreement (Cohen's kappa) with your labels"). Frozen by commit together with blind_items.py and labels_A_session.json **before the
second annotator sees any item**; the sha256 of this file goes to the coordinator before the annotator starts.

## Why
RESULT_Z1_step1.md (post hoc section) found that step 0's coverage base set counts a gold fact as "stated" when its object string
occurs in the subject's paragraph, and that about half of the 58 step-1 facts are not stated as a relation. That audit had one
annotator (this session) who knew the outcome. Step 0b's 16 / 42 used the same definition and was never audited.

## Items
- `blind_items.py build` rebuilds both base sets with the frozen definitions (step 1: audit_coverage_step1.facts; step 0b: the loop of
  eval_step0b.py over its result files t/r3r/base.jsonl and dev_fresh4_400.json). It asserts n = 58 and 42 and step 0b's 16 teacher
  hits.
- 100 items, shuffled together (seed 20261202), named F001–F100. The annotator file `annotator/items.json` holds per item only:
  subject, relation, object, the subject's paragraph. Not in it: the set, the question id, which teacher covered it, any label.
  The key (`key.json`) stays outside the annotator's directory.
- Built 02.12.2026 10:41:03 UTC (stat): items.json sha256 aa893a5a8e97fc19…, key.json sha256 2b60491254dfc571….

## Label guideline (identical text for both annotators)
For each item decide whether **the paragraph** says that `relation(subject, object)` holds.
- **Y — stated.** The paragraph says it, in any wording: "the son of X" for father/mother, "her son X" for child, "directed by X",
  "where he rests" for place of burial, "her future husband X" for spouse. The object may appear as a name variant of the same entity
  ("Caliph Abd al-Malik" for "Abd al-Malik ibn Marwan").
- **I — light inference.** Not said as the relation, but a careful reader would accept it as near-certain from the paragraph and
  ordinary language alone: a nationality adjective describing the subject for citizenship ("an American singer" → citizenship
  America); "X's four sons" for child; "died while staying near Marbella" for place of death Marbella.
- **N — not stated.** The object string occurs, but the paragraph does not say this relation: it is part of another name ("University
  of Helsinki" for place of birth Helsinki, "London Films" for place of death London), part of the subject's own name, attached to
  another entity, or follows only with outside world knowledge (naming conventions, geography, history).
- Judge only from the paragraph. Do not use what you know about the subject. When unsure between two labels, take the less
  confident one (Y → I → N).

## Annotators
- **A (session):** this session. Step 1: the 58 labels of coverage_labels_step1.json, made 02.12.2026 01:41–01:44 UTC from the
  sentences containing the object, after the outcome was known. Step 0b: 42 labels made 10:41–10:42 UTC (labels_A_session.json written 10:42:18, stat) by the same guideline,
  from the object sentences and, where those were unclear, the whole paragraph. Also after step 0b's outcome was known. File:
  labels_A_session.json (100 items, keyed by F-number).
- **B (blind):** a fresh subagent (opus; no Fable, by user rule). Its prompt contains only this guideline and the path of
  annotator/items.json. It is told not to open any other file. It sees no cell, outcome, teacher read or label of A. It writes
  annotator/labels_B.json: one {item, label, reason} per item. Run once; no re-run after seeing agreement.
- Limit: B is the same model family as A. Its blindness is to the outcome and to A's labels, not to the model's own tendencies.

## Measures (blind_items.py score)
- Cohen's kappa A vs B, unweighted, on Y/I/N and on the binary split "stated or inferable (Y, I)" vs N. Per set (step 1, step 0b)
  and pooled. Confusion tables. The binary kappa is the main measure, because the corrected coverage definition needs only that
  split.
- Coverage of the Y+I facts per cell (step 1: 8-P0, 8-P1, L-P0, L-P1; step 0b: the 8B teacher), under A's labels, under B's labels,
  and on the facts both call Y or I.

## Reading, fixed before B runs
- **Audit confirmed:** binary kappa pooled ≥ 0.61 (Landis & Koch 1977's "substantial"; a convention, named as such) **and** B labels
  at least a quarter of the step-1 facts N (≥ 15 of 58). Then the corrected coverage definition (proposal 2) is built on the facts
  both annotators call Y or I, and the disagreements are listed.
- **Audit not confirmed:** binary kappa < 0.41, or B labels fewer than 15 of 58 step-1 facts N. Then the session's audit is withdrawn
  as a reading. The frozen outcomes stand anyway: step 1 outcome 4, step 0b "teacher path closed".
- **In between** (0.41 ≤ kappa < 0.61 with ≥ 15 N): reported as partial agreement. Proposal 2 goes ahead only on items both call Y
  or I, and the disagreement goes to the user.
- No result here changes a frozen outcome; it changes how the outcomes are read and what later steps measure.
