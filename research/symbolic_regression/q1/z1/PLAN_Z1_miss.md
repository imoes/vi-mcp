# PLAN Z1: what S1's 196 missed questions on fresh7 are lost to (08.12.2026, exploratory, no GPU)

Written 17:52 UTC (date -u) and committed before anyone reads a question of fresh7. Asked for by the coordinator. fresh7 is spent; nothing is trained, and nothing here is a test.

## Question
S1 misses 196 of 800 (107 wrong, 89 without an answer); the goal is 36 right answers away. Where do the 196 break, and **how many of them could any reader of these paragraphs still win?**

## Labels
Two separate labellers, opus agents in their own directories. Items under neutral numbers, shuffled, with 40 chain questions that S1 gets right as controls (seeded; the labellers do not know which).

| labeller | sees | gives |
|---|---|---|
| blind answerer (miss_instr_answer.md) | question, matching paragraphs | an answer from the text, or none |
| judge (miss_instr_judge.md) | also the gold answer, the gold facts, S1's answer | per gold fact: stated, inferable, other, not_stated; S1's answer against gold: same, part, different, none |

By code (miss_count.py): is each gold fact in the facts the program ended with? The match is error_count.py's, generous on purpose.

## Classes: exactly one per question, the first that applies
| class | rule | the coordinator's name |
|---|---|---|
| unclear | a label is missing or invalid | – |
| text | a gold fact is not_stated | paragraph does not state the fact |
| gold | the text gives another value for a gold fact; or S1's answer is the gold one in another form or at another level | gold or alias doubtful |
| derivation | every gold fact is in the program's facts | derivation or relation mapping |
| read | otherwise | list read wrong or missing |

Text comes first because no reader wins such a question by reading.

## Ceilings (right of 800, if every such question were won and none lost)
- **C1:** 604 + questions that the blind answerer gets right by the official alias EM: what one strong reader does.
- **C2:** 604 + questions whose gold facts are all stated or inferable. **C2s:** all stated.
- **C3:** C2, and today's program answers right when given the gold facts: what a better reader alone could reach.

All four can be too high: no reader wins all and loses none. If C3 < 640, a better reader alone cannot reach the goal, and I say so.

## What follows
Primary sources and one proposal for the largest class among read and derivation, the two that a system can win. If text or gold is larger, that is said first.

## Prediction (estimate, of 196)
text 60, gold 45, read 55, derivation 36. C1 about 675, C2 about 715, C3 about 685.

## Limits
- One model family labels both sheets; the answerer may know Wikipedia despite the instruction. The controls show how often a label goes wrong where S1 is right.
- The gold facts are 2Wiki's. A question can be answered by other facts.

## Run
- Tested before this plan on the spent fresh6 with made-up labels; fresh7's items are built after the commit.
- `miss_count.py prep`, labels, `miss_count.py final`. Pins: PLAN_Z1_miss.sha256.
