# PLAN Z1 error count: what the 0.6B system's wrong answers on fresh6 are lost to (08.12.2026, no GPU)

Written 09:21 UTC (date -u) and committed before the count runs on fresh6. Mandate: the coordinator's go of 08.12.2026 for an offline analysis
of spent data, with its additions (one class per question, the class "unclear", three outcomes). No model runs and nothing is trained.

## Question
PREF with the levers L1s+Bw+C+D answers 289 of 400 fresh6 questions; 80 % needs 320. **Could code alone gain the missing 31 of the 111 wrong
questions?**

## What was seen before
- The outcome and the post hoc tables of RESULT_Z1_levers.md. They list PREF-right questions and four lever losses of T-FIRST by name; the
  111 were not read one by one.
- error_count.py was written and tested on the spent fresh5. Code only, all form candidates counted: 106 wrong = form 22, conversion 29,
  not read 55.

## Classes: the first match wins, exactly one per question
1. **form**: the prediction names the right entity in another form.
   - Candidate by code: not empty, not yes/no; its name tokens contain or are contained in those of an accepted answer, or
     difflib ratio ≥ 0.8.
   - Every candidate is confirmed or rejected by hand. A rejected one takes its next class.
2. **conversion**: every gold fact is in the reads of R3r or base, so the loss comes after reading.
   - The match is generous on purpose: same relation, a shared name token in the subject or the paragraph title, and an object with contained tokens,
     the same date or the same lexicon meaning. Inverse kin relations count. This bounds code from above.
3. **not_in_text**: a missing gold fact's object string occurs in no paragraph whose title shares a name token with its subject.
   On fresh5 this was 0 by code; a string that occurs may still not state the relation, which only the hand read sees.
4. **not_read**: a gold fact is missing from both readers' reads.
5. **unclear**: by hand only, when the sheet does not settle the class.

**Hand read** (one reader, this session, not blind): all 111. A label may move a question to another class, with a written reason; every
move is marked. The totals are given before and after the hand read.

## Outcomes (fixed now)
| condition | outcome | recommendation |
|---|---|---|
| form + conversion + unclear < 31 | BELOW | code alone cannot reach 80 %; park Z1 |
| form + conversion ≥ 31 | REACHABLE | draft an answer-form / conversion rule for a new prereg |
| between | UNDECIDED | park Z1 |

If the totals before and after the hand read fall into different rows, the outcome is UNDECIDED.

**Reaching 31 is necessary, not sufficient.** It assumes that every fix works and breaks none of the 289 right answers. The last
development estimate (81.28 %) became 72.5 % on fresh questions.

## The estimate reported beside the outcome (marked as an estimate)
How many of the fixes would a rule written without seeing fresh6 catch?
- Estimate = 9/41 of (form + conversion). On fresh5, RESULT_Z1_diag.md counted about 41 conversion losses in the 177B arm, and the best lever
  set then gained 9 there, although it was developed on those questions.
- By this estimate even all 111 would give about 24, so it can never reach 31. It therefore does not decide the outcome; it only
  says how much weight REACHABLE carries.
- For form, the script also counts whether the accepted answer is shorter or longer than the prediction. One shortening or lengthening rule
  can gain at most one side.

## Prediction
- REACHABLE. fresh5's code-only total was 51 of 106. This withdraws the "below 31" I told the coordinator at 09:17 UTC: that
  estimate rested on two small classes from another arm.
- Form splits into both directions, as on fresh5 (13 shorter, 8 longer, 1 other).

## Limits
- Spent set; development only. The gold facts are 2Wiki's; a question can be answerable by other facts.
- The hand reader knows the decision rule.

## Run
- `error_count.py code W6 RT fresh6 OUT SHEET`, the hand labels, then `error_count.py final OUT HAND`.
- error_count.py sha256 569b7daa5cfc5c413eb18470a0703c1a88b1f312f2bcd920348dbcc8e5214af5.
- z1_levers.py sha256 54169975…, unchanged.
