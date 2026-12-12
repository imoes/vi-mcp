# PLAN Z1: plan B's untrained reader through the whole pipeline (08.12.2026, CPU)

Committed before the run on fresh4 to fresh6. Mandate: the user's yes to this step and to a second small model beside the 0.6B one ("2 ja, 3 ja", relayed by the
coordinator, after 12:03 UTC). **Training is not approved; this step informs that decision.** All sets are spent; every number is development.

## Configurations (ask_pipeline.py)
| | what |
|---|---|
| L | today's reader: PREF with the levers, no asking |
| S | asked only where the derivation stops at a missing fact |
| **A (decides)** | asked at every hop of the question's path; "no answer" keeps the list's value; an asked value that means the same keeps the list's form |
| L+b, A+b | description: L and A with the bridge rule on top |

A decides because only asking everywhere can reach the silent errors. Reader and questions as in PREREG_Z1_ask_planb.md (probe_qa.py), its own
no-answer threshold, nothing tuned.

## Sets
fresh4, fresh5, fresh6: 1,200 questions. fresh3 was used to write and test the code and is left out. The levers were tuned on fresh5, and the asked items came from all three.

## Reported
- Right, wrong and no answer apart; gained and lost against L, how many of the lost became wrong answers; by set and by question type.
- The same without SAFE's noisy questions, as a second line.

## What it would mean for training (fixed now)
A trained reader is **assumed** to win a quarter more and lose half as much as the untrained one. Then its expected result is
L + 1.25 × gained − 0.5 × lost, for A on the 1,200:

| expected result | advice |
|---|---|
| ≥ 80 % (960) | propose training |
| 77 % (924) to 80 % | training would probably help but miss 80 %; the user decides knowing that |
| below 77 % | advise against training for Z1 |

Beside it, whatever the row: if A gives more wrong answers than L, it must be said first. The two factors are a judgement; the advice with 1.5 and 0.25
is reported too.

## Seen before
fresh3 (400): L 301; S 306 (+5 −0); A 307 (+15 −9), wrong answers 52 → 55; L+b 319, A+b 321; by the formula 78.8 %. The nine losses were traced: all are real misreadings or ambiguous gold,
so nothing was changed after seeing them. L on fresh4 to fresh6: 306, 294, 289 = 889 (74.1 %).

## Prediction (estimate)
A: about 40 gained and 25 lost, 904 of 1,200 (75.3 %); formula about 77 %, at the edge between "against" and "middle". S: about +14 −1. More wrong answers
than L in both.

## Limits
One untrained model, one phrasing per relation. A question is asked only where a paragraph's title fits the entity. The pipeline gets only gold paragraphs.
