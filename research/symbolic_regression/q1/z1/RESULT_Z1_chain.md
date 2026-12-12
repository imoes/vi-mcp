# Z1: what is left of the chain questions once S is in (08.12.2026, CPU)

Plan: PLAN_Z1_chain.md, frozen in 4dea656d before the count on fresh4 to fresh6. Spent sets, counted by code (chain_errors.py, chain_table.py).

## Result: 257 chain questions wrong or empty (150 compositional, 107 inference)
| the coordinator's question | class | questions | of which compositional / inference |
|---|---|---|---|
| **wrong second hop** | hop2 wrong (another value) | 62 | 42 / 20 |
| | hop2 none (nothing read) | 20 | 15 / 5 |
| **wrong first hop** | hop1 wrong | 20 | 10 / 10 |
| | hop1 none | 2 | 2 / 0 |
| **a name that does not join** | join | 16 | 6 / 10 |
| **unsupported gold** (SAFE's list) | unsupported | 47 | 40 / 7 |
| right entity, other form | form | 65 | 21 / 44 |
| no goal, or another rule | goal | 14 | 7 / 7 |
| both facts read, a second value competes | several | 11 | 7 / 4 |

- **About a third rests on text that does not give the answer.** SAFE's list says 47 of 257. On fresh6, the hand read adds 18 to its 16: 8 of the 9 "hop2 none", 7 of the 22 "hop2 wrong", 2
  form, 1 goal. Counting the hand read alone, 32 of fresh6's 92.
- **With the 65 form cases, well over half is out of reach** for a faithful reader with the code we have (RESULT_Z1_form.md).
- Wrong second hops are mostly places and parents: place of birth 18, place of death 11, father 10, spouse 8.
- In 16 of the 20 wrong first hops, the second fact is read right. These and "join" are where the bridge rule works: it repairs 22 of these 36.

## Is there a next idea of at least 2 points?
The plan's test: a class with at least 25 questions that the text supports and a reader that is not ours already gets right.
- **hop2 wrong passes it only on paper.** Plan B's answer names the right thing in 31 of the 57 it was asked, but loosely: only 15 become right answers when it is asked everywhere (A), and A pays for them with 36
  lost answers elsewhere. No other class comes near.
- **Even a perfect choice, per question, among every line we have** (S, A, with and without the bridge rule or country questions) gives **965 of 1,200 = 80.4 %.** Post hoc.

So: **no single further idea without training is worth 2 points, and 80 % would need a near-perfect judge on top of everything.** Only a better reader moves that bound.

## A small idea that answers the objection to the bridge rule (post hoc, mention_count.py)
The bridge rule leans on getting only the matching paragraphs. Each question comes with ten. Which other paragraph's title does the start paragraph mention?

| all 600 chain questions, ten paragraphs | count |
|---|---|
| exactly one title, the right one | 477 (79.5 %) |
| exactly one, a wrong one | 4 |
| several, the right one among them | 75 |
| none, or several wrong | 44 |

- **So the link in the text finds the second paragraph without being handed it.** For real documents that is the more useful finding.
- For the score it is worth less: of the 26 chain questions the bridge rule wins over S, the mention finds 12 to 14, because the rest fail on the very name that differs. It would also keep about half of
  the 19 new wrong answers. About +1 point (estimate).

## Predictions against outcome
Of 257: second hop "90", 82; form "55", 65; first hop "45", 22; unsupported "45", 47; join "10", 16; several "8", 11; goal "4", 14. The first hop fails half as often as I thought: S already
repairs many.

## Files
~/Dev/data/z1/askpipe: chain_fresh4.json 33ddbe55…, chain_fresh5.json 2b98f40e…, chain_fresh6.json 621a7891….
