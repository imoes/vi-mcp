# Z1: what S1's 196 missed questions are lost to, and one proposal (08.12.2026, exploratory, no GPU)

Plan: PLAN_Z1_miss.md, frozen in d4b1f039 before anyone read a question of fresh7. fresh7 is spent; everything after the count is post hoc.

## Result
| class | questions | by type: compositional / inference / comparison / bridge_comparison | blind reader right |
|---|---|---|---|
| **read:** a fact is wrong or missing in the list | **67** | 28 / 31 / 2 / 6 | 55 |
| **gold:** the answer is right in another form (46) or at another level (9), or the text gives another value (9) | 64 | 25 / 35 / 1 / 3 | 25 |
| **text:** a gold fact is not in the paragraphs | 41 | 31 / 10 / 0 / 0 | 1 |
| **derivation:** every gold fact is there | 24 | 9 / 10 / 3 / 2 | 15 |

- **In the read class, the list usually holds another value** (59 of 67; in 2 of these a second fact is missing altogether), seldom only nothing (8). The missing facts are mostly kinship (38 of 75). In 18 questions the other list reader had every fact.
- **More than half of S1's 107 wrong answers name the right thing** (55: another form or level).

## The ceiling: the paragraphs allow 80 %
| if these questions were won and none lost | right of 800 |
|---|---|
| C1: what a blind strong reader answered right | 700 (87.5 %) |
| C2: every gold fact stated or inferable | 750 |
| C2s: every gold fact stated | 736 |
| C3: C2, and today's program is right on the gold facts | 726 |

So **any reader could still win at most about 146 of the 196; a strong one won 96; 36 are needed.** None of these is a forecast. The strong reader would lose others: it missed 5 of the 40 controls that S1 has right. If
that rate holds for S1's 221 right chain questions, it would end near 670, 84 % (estimate).

## What code rules would gain: about two points (confirm_count.py, post hoc)
Each on top of S1; the trained reader is asked at every hop, and a rule decides when its value replaces a listed one.

| rule | 1,200 older questions (S1: 920) | fresh7 (S1: 604) |
|---|---|---|
| G: drop a listed value that is not in its paragraph | 919 (+4 −5) | 605 (+2 −1) |
| V: replace if the base reader had read the same value | 930 (+14 −4) | 613 (+12 −3) |
| T: replace if the new name leads to another given paragraph | 924 (+4 −0) | 611 (+7 −0) |
| M: replace at the margin τ (this is A1) | 929 (+17 −8) | 617 (+14 −1) |
| **all four** | **934 = 77.8 %** (+26 −12) | **621 = 77.6 %** (+21 −4) |

- **No combination reaches 80 %.** The ideas came from reading fresh7, so its column flatters them.
- S1 and M reproduce every known number (920, 929, 604, 617).
- G was the surprise: 8,958 of the base reader's 24,923 values on fresh7 are not in their paragraph (R3r: 79 of 8,990), yet dropping them gains nothing. The merge already sets most of them aside.
- **The second reader is nearly used up:** it knows every unread fact in only 17 of the 67 read questions, and the four rules already win 17 of that class.

## Sources (read in the original, the named parts only)
- **Knowledge Vault** (Dong et al., KDD 2014, §3.5, Fig. 2): the more extractors agree on a triple, the more likely it is true. That is rule V, and it is the best single rule without a threshold here.
- **ReAgent** (arXiv 2503.06951v2, §5.3): without backtracking, an early wrong hop cannot be corrected and the score falls (HotpotQA, GPT-4o and DeepSeek-V3). Rule T is a small version. Their models are far larger.
- **Learning from Mistakes** (arXiv 2310.20689, Table 1): fine-tuning also on a model's own corrected errors gains 0.7 to 1.9 points on LLaMA-2-7B. "A stronger backbone model can be more effective at
  learning from mistakes"; at equal data size, 7B was the one that gained nothing. **This speaks against a large gain at 0.6B.**
- **Unlabeled entities** (Li et al., ICLR 2021, arXiv 2012.05426, §1): training on incomplete labels, with the rest counted as absent, can cut F1 by about 20 %. 2Wiki's TRAIN facts are incomplete per paragraph, so
  they must not be used as complete lists.

## Proposal: teach the 0.6B reader its own corrected errors, with a cheap check first
R3r saw about 8 % of TRAIN's supporting paragraphs. It reads new ones (none from DEV or TEST); where its list contradicts a checked TRAIN fact that stands in the paragraph, code corrects that one value and keeps the
rest of its list. So the labels stay complete. R3r is then trained further on corrected and unchanged lists, half each.

| step | cost | what refutes it |
|---|---|---|
| 1. R3r reads 2,000 unseen TRAIN paragraphs | about 70 minutes on the RTX 3070 (estimate from fresh7's speed) | fewer than 100 of the 2,000 lists need a correction, or a hand check finds more than 10 % of the corrections wrong: **stop** |
| 2. more reads, then training | one night (estimate) | – |
| 3. the spent questions read again, all four code rules on | a few hours | fewer than 1,590 of 2,000 right (79.5 %; today 1,555): **stop, no new questions are used** |
| 4. a fresh test with its own prereg | about 3 hours | – |

**Expected: 78 to 79.5 %; about 1 in 8 for 80 %** (estimate). The basis: training plan B's reader on TRAIN facts found 7 of the 23 facts it had missed before (30 %). Applied to the 67, that is about 20 questions
won and perhaps 5 lost; the code rules win partly the same ones.

**If the user would rather not spend that, Z1 ends here:** goal not reached, S1 at 75.5 % as the best confirmed system, with the count above as the reason.

## Predictions against outcome
text "60", 41; gold "45", 64; read "55", 67; derivation "36", 24. C1 "675", 700; C2 "715", 750; C3 "685", 726. I thought the paragraphs give less than they do.

## Limits
- One model family gave all labels. The labellers named open cases: hedged statements, double nationalities, several right values. The judge called 1 of 40 right controls "not in the text".
- fresh6's hand read put more into "not in the text" (36 of 111); this judge also accepts what is inferable.
- The blind reader may know Wikipedia despite the instruction. The gold class counts as winnable only by luck of the form: a form rule learned from TRAIN gained nothing (RESULT_Z1_form.md).

## Files
~/Dev/data/z1/miss: fresh7/miss.json 56d3d0e1…, answers.json 6436cb68…, judge.json b2fcffdd…, key.json ecb42e75…; confirm/fresh4.json to fresh7.json. miss_sheet.py prints the questions with what each reader gave.

## Correction (08.12.2026, found by the session that keeps the paper, which also recounted the classes)
The first version (517992e8) said "another value 57 of 67, nothing 10". Of those 10, 2 have both.

## Added after the coordinator's recount (08.12.2026; every number above holds)
**R3r cuts names at "and"** ("Prince Andrew of Greece"). The coordinator found it: 5 of R3r's 8,990 values on fresh7 contain " and ", and in 5 of S1's 107 wrong answers gold is the answer plus " and …". Its hypothesis, that
the training values were split at "and", does **not** hold:
- build_r3r.py splits nothing, and 125 of the 60,519 training values contain " and " ("Rock and Roll Hall of Fame").
- What the rows do show: of the 2,208 kinship values (each paragraph once), **5 contain "and"**, while in 36 a name with "of" is followed in the text by "and" and nearly always the next person ("Philip III of Spain and Margaret of
  Austria"). So R3r may have learned that a parent's name ends at "and" (hypothesis; not tested).
- **More TRAIN facts may not cure it:** plan B's training rows have 7 such kinship names among 2,962. A correction step must keep these names whole, but there are few to learn from.

Worth about 5 of 800 questions, so the odds above stay. For a next prereg the coordinator asks for a second, reported-only measure: is the right thing named, judged blind to which system answered, for L and the new line
alike. It decides nothing; the goal stays the official alias EM.
