# Z1 pre-check: STOP (09.12.2026)

Plan: PLAN_Z1_precheck.md, frozen in 18bf5b2e before any read. Condition 1 counted first by the coordinator, on the unread output; same numbers. The hand check's 17 recounted by the coordinator with its own code, no difference.

## Result
| condition | needed | found | |
|---|---|---|---|
| lists that need a correction, of 2,000 | at least 100 | **103** | holds, narrowly |
| judged corrections that are wrong, of 100 | at most 10 | **17** | **fails: STOP** |

**R3r is not trained further on this material.** Steps 2 to 4 of the proposal fall away.

- **How sure:** there are 106 corrections in all, 100 were judged. Whatever the other 6 are, 17 to 23 of the 106 are wrong (16 to 22 %), so for these paragraphs 10 % is out of reach. For further paragraphs of the same kind: 10.2 to 25.8 % (exact
  95 % interval).
- **The check itself looks sound:** all 50 control facts were backed, one of them only by the second judge, who rejected none of the 20 backed corrections mixed in. I read the text of all 17 and agree.
  The coordinator finds two of them debatable (Strut-Harald's father, Mafalda's marriage); with both counted as right it is 15, still STOP.
- **A cleaner rule does not save it:** of the corrections that the untrained second reader gives too, 4 of 74 judged are wrong, but they cover only 76 lists. Kinship alone has 4 wrong of 47 judged, but only 49 corrections. Both post hoc readings
  therefore fail condition 1.

## Why
**The rule makes few mistakes, but they pile up in the corrections.** R3r gives 2,297 of 2,405 checked values right (95.5 %). Where a TRAIN fact and R3r disagree, the fact's value often stands in the paragraph in
another role: "Archbishop of Dublin" became a place of death, "National Formosa University" a nationality, a film's producer its director. R3r was right to leave these out. Plan B's hand check found 6 wrong labels among 186 "stated" ones;
among disagreements the share is five times that.

**And most corrections are not the errors that cost answers.**

| what R3r's list has for the relation | corrections | lists | judged wrong |
|---|---|---|---|
| nothing | 72 | 70 | 11 of 70 |
| another value | 34 | 34 | 6 of 30 |

One list has both. S1 already asks its second reader where the list has nothing. In 59 of fresh7's 67 read errors, the list holds another value. The coordinator had declared before the run that with fewer than 100 such lists it would advise against training even after a GO.

**Names cut at "and":** none here; only 3 checked values contain "and".

## Source
Northcutt et al. 2021 (arXiv 2103.14749, abstract; read through a web reader): of the test labels that an algorithm flags as doubtful, "51% … are indeed erroneously labeled". So where a good model and a label disagree, the label is often the one at
fault; here in 17 %.

## Forecast against outcome
Condition 1 "85 %": held, with 103 where about 115 were expected. Condition 2 "20 %": failed. "Roughly one in six corrections looked wrong" in the dry run; here 17 of 100.

## What follows
**Recommendation: close Z1 as not reached. Best confirmed system: S1, 604 of 800 = 75.5 %.** The four code rules of RESULT_Z1_miss.md (about 77.7 %, post hoc) could still be tested on new questions, but they do not reach 80 %. The user decides.

## Limits
One sample, balanced by question type; the rates hold for that mix, not for TRAIN as a whole. Reader and second judge are one model family and count as one opinion. The check says nothing about training on other corrections, such as a strong model's.

## Files
~/Dev/data/z1/precheck: run/read_pre_r3r.jsonl 796bd92e…, run/count.json a9a46af9…, run/confirm.json b55e886c…, judge/key.json c0eb7758…, judge/result.json 89683292…. R3r read the 2,000 paragraphs in 42.6 minutes.

## Correction (09.12.2026, found by the coordinator)
The first version (34d12bf6) said the reader had backed all 50 controls. It backed 49; the second judge accepted the last one.
