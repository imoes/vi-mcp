# Z1: plan B's untrained reader through the whole pipeline: **middle** (08.12.2026, CPU)

Plan: PLAN_Z1_askpipe.md, frozen in ed091eba before the run. Run 12:12:30–12:16:33 UTC, committed 12:17:58 UTC (date -u; first written as 12:18, an estimate). fresh4 to fresh6, 1,200 spent
questions: development. No training.

## Result
**Asking everywhere gives more wrong answers than today's reader (182 against 171)** and gains little; asking only where the list is silent is better.

| configuration | right of 1,200 | wrong | no answer | gained | lost |
|---|---|---|---|---|---|
| L, today | 889 (74.1 %) | 171 | 140 | – | – |
| **A, asked at every hop (decides)** | **899 (74.9 %)** | 182 | 119 | 46 | 36 |
| S, asked only where silent | 914 (76.2 %) | 180 | 106 | 25 | 0 |
| L+b, bridge rule, no asking | 927 (77.25 %) | 188 | 85 | 38 | 0 |
| A+b | 937 (78.1 %) | 199 | 64 | 75 | 27 |

- **By the frozen formula:** 889 + 1.25 × 46 − 0.5 × 36 = 928.5 = **77.4 %: the middle row.** Training would probably help but miss 80 %; the user decides.
  With the kinder factors 1.5 and 0.25 it is 79.1 %, the same row. It is 4.5 questions above the line to "advise against" (924).
- A by set: 307, 303, 289 (L: 306, 294, 289). By type: inference +20 −10, compositional +20 −15, comparison +5 −9, bridge_comparison +1 −2.
- Of A's 36 lost answers, 24 became wrong and 12 got no answer. 16 of the 36 questions need a country: the reader marks "English" or "Swedish" where
  the list had "United Kingdom" or "Sweden".
- Without SAFE's noisy questions (1,124): L 874 (77.8 %), S 897 (79.8 %), A 887 (78.9 %), L+b 906 (80.6 %), A+b 920 (81.9 %). A second line only; the goal
  counts all questions.

## Post hoc: the cheapest combination needs no training
Computed after the outcome (ask_pipeline_post.py); spent sets.

| configuration | right of 1,200 | wrong | no answer | gained | lost | by set |
|---|---|---|---|---|---|---|
| **S+b: asked where silent, plus the bridge rule** | **944 (78.7 %)** | 196 | 60 | 55 | 0 | 321, 315, 308 |
| A without country questions, plus the bridge rule | 948 (79.0 %) | 186 | 66 | 71 | 12 | 323, 317, 308 |

- S+b has no loss because it changes hardly anything the solver could already answer. The price: 80 questions fewer without an answer, of which 55 are now right and 25 wrong.
- It is 16 of 1,200 short of 80 %. Answer form, the next error class, is not touched yet: 23 questions of fresh6's 400.
- The bridge rule uses that only the matching paragraphs are given. Whether that may count for Z1 is the user's decision.
- The bridge idea came from fresh6, the levers from fresh5. A fresh set can come out lower; the last development estimate fell by 9 points.

**Follow-up, 12:22 UTC:** the answer-form rule proposed here was tried and dropped (RESULT_Z1_form.md: net +1 on 1,600). So the estimate below is too high; the
current one is in DRAFT_PREREG_Z1_fresh7.md: S+b 77 to 79 %, about 1 in 8 for 80 %. The coordinator's S+b of 941 takes L+b's answer wherever S has none; the 944
here runs the rule again on S's facts.

## What I would do next (the user decides; nothing is started)
**Not train yet.** Training targets configuration A, and even by the kind formula it stays under 80 %. Instead:
1. An answer-form rule, tuned on 2Wiki TRAIN only, no GPU.
2. Then one prereg for S + bridge rule + form rule on 800 fresh questions. It needs the 0.6B reads: about 3 hours on the 3070 (estimate from 400 in 83 minutes).

My estimate for that test: 76 to 79 %, about 1 in 6 that it reaches 80 %. If the bridge rule may not count, about 75 to 77 %, and 80 % is out of reach
without training.

## Predictions against outcome
- A "about 40 gained, 25 lost, 904 right": 46, 36, 899. More lost than expected.
- "Formula about 77 %, at the edge": 77.4 %. "More wrong answers than L": yes.
- S "about +14 −1": +25 −0, better.

## Relabelling of the 44 (PROTOCOL_Z1_relabel44.md, f529c46b)
Two annotators, one blind: agreement 42 of 44, κ 0.861. 34 "none", 8 "stated", 2 split (left out). On the 22 fillers they agree fully; one filler is "none"
for both. By these labels, invented of 42: plan B 7, R3r asked 36, base asked 36. The bar "at most 4" should be read on these 42.

## Files
~/Dev/data/z1/askpipe: fresh4.json 836bf32c…, fresh5.json 2249c4f7…, fresh6.json d164c605…, the reader's answers in cache_fresh*.jsonl, score.txt f498b51c….
ask_pipeline.py got an import guard after the run.
