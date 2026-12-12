# Z1 error count on fresh6: **REACHABLE** by the rule, but 80 % is unlikely (08.12.2026, no GPU)

Plan: PLAN_Z1_error_count.md, frozen in cbdf2b9f before the count. Written 09:23 UTC (date -u). Development on a spent set.
The coordinator reran the script (09:24 UTC): ec6.json byte-identical, totals and outcome equal. It also read the form and conversion questions
and agrees with their labels; it did not recheck the 36 moves to not_in_text.

## Result
The 111 fresh6 questions that the 0.6B system (PREF with L1s+Bw+C+D) gets wrong:

| class | by code | after the hand read | could code fix it? |
|---|---|---|---|
| form: right entity, other form | 24 | 23 | perhaps |
| conversion: facts read, answer wrong | 30 | 30 | perhaps |
| unclear | 0 | 1 | open |
| not_read: the text states it, neither reader wrote it | 57 | 21 | no |
| not_in_text: the text does not state a needed fact | 0 | 36 | no |

**Form + conversion is 53 (54 by code alone), above 31 in both counts: outcome REACHABLE.** The plan's recommendation is to draft a rule.

## How much weight this carries: little
- **Necessary, not sufficient.** 80 % needs 31 of these 53 fixed with no right answer broken.
- **Estimate (fixed in the plan): about 12 of the 53** would be caught by a rule written without seeing fresh6 (9/41). That gives about
  301 of 400 = 75 %. The last development estimate fell from 81.28 to 72.5 % on fresh questions.
- **The bar was low.** fresh5's code-only total (51) was known before the freeze, so REACHABLE was expected.
- **Form alone cannot reach 80 %** (post hoc, the coordinator's bound): if all 23 form cases counted as right, the system would have 312 of
  400 = 78.0 %. At least 8 conversion fixes without harm would still be needed.
- **Form pulls both ways.** Of the 24 candidates, the accepted answer is shorter in 11, longer in 9, both in 3, neither in 1. One
  shortening or lengthening rule gains only one side.
- **Harm risk (post hoc, error_count_exposure.py):** of the 100 right compositional and inference answers, 26 contain a comma, "of",
  "in" or a leading title, the parts such a rule would cut.
- **Conversion is generous.** For 13 of the 30, the program fails even on the gold facts. Some need knowledge that the reads lack: Charles
  Louis is Karl Ludwig; Charles VII of Naples is Charles III of Spain.

## Retraining the reader would not reach 80 % alone either
After the hand read only 21 questions are true reading misses, fewer than the 31 needed. 36 of the 111 rest on a fact the text does not
state (a birthplace inferred from "Blanche of Naples"). This split is one reader's judgement.

## Recommendation
- By the plan: draft the rule.
- My own judgement, given the estimate: **park Z1.** If the user wants one more cheap attempt, then a form rule tuned on 2Wiki TRAIN only,
  and no fresh set spent unless it clearly gains on fresh5. By the bound above, a form rule alone misses the target.

## Hand read
- All 111, one reader (this session), not blind, who knew the rule. 39 moved: 33 not_read, 2 form and 1 conversion → not_in_text; 1 not_read each →
  form, conversion and unclear. Reasons: error_count_hand6.json.
- One label was corrected before this file was written: question 25391804 went from not_read to not_in_text, because both texts give only
  the year 2010.

## Files
- ~/Dev/data/z1/error_count: ec6.json 0f279939…, sheet6.txt b29e2e16…, final6.txt b84e9c5d….
- error_count_hand6.json 6ccabc86… (in the repository).
