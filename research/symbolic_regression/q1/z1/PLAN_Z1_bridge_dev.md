# PLAN Z1: an identity check for the bridge person, by code (exploratory, spent sets, CPU; 10.12.2026)

Frozen by commit before any count. Mandate: the user's "recherchieren, Wissen aufbauen und umsetzen" for Z1, relayed by the coordinator on 10.12.2026. **This plan counts only;** it decides nothing for Z1. A lever that survives it gets a draft prereg, which runs only after the coordinator's check and the user's yes.

## Why
Control (a) of the question-aware reader failed (RESULT_Z1_qread.md §3): in 21 of 32 questions the bridge person had another first name in paragraph 1 and the model still gave the old answer.
- 13 of them wrote fact 2 about the new name with paragraph 2's value.
- 8 wrote the old name from paragraph 2 as fact 1.

Today's code keeps a fact if its object stands in *any* gold paragraph. So both kinds pass: the old name stands in paragraph 2's title, and paragraph 2's value stands in paragraph 2.

## The rule (OWN), fixed before counting
A fact `r(s, o)` written by the reader counts only if:
1. **Binding:** its subject `s` binds to the title `t` of exactly one gold paragraph, by the pipeline's existing rules (`z1_levers.joins(s, t)` or `z1_levers.alias_match(s, t)`). No binding, or two: the fact is dropped.
2. **Own paragraph:** its object `o`, normalised as in `qread_score.facts`, stands in that paragraph's title or text.

Everything else stays as in qread_score.py: today's program on the kept facts alone, and S1's answer where it gives none. There is no other change and no threshold. The program's own join between fact 1's object and fact 2's subject is unchanged.

## What is counted (qread_own.py; inputs are the recounted reads of the Qwen arm, nothing new is read)
| measure | on | today (recounted) |
|---|---|---|
| N with OWN, right | 1,000 spent chain questions of fresh4–7 | N 660 |
| N with OWN without S1, right | the same | 631 |
| gained and lost against N | the same | – |
| facts kept and two kept | the same | 1,947 and 948 |
| control (a): old answer among those right unaltered | 47 | 21 of 32 |
| control (b): right without paragraphs | 100 | 0 |
| control (c): old answer among those right with both | 87 | 22 of 47 |

## Fixed before counting: when the lever is dropped
- **OWN costs more than 20 answers** on the 1,000 (N with OWN under 640): dropped. A check that throws away right answers is not worth a fresh test.
- **Control (a) still above a third:** dropped. The rule does not do what it is for.
- Neither applies: the lever goes into a draft prereg. That draft must test it on **new controls built from other questions**, because these controls motivated the rule and so cannot confirm it.

## Limits
- All sets are spent. The gate questions were not used to design the rule, but control (a) was. Every number here is development.
- Only gold paragraphs. Whether OWN also helps with all ten paragraphs, or with retrieved ones (Z8), is not counted here.
