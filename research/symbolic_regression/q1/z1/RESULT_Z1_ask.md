# Z1 ask probe (step 0): **STOP**, 19 of 52 found (08.12.2026)

Preregs: PREREG_Z1_ask.md (cb54b566, checked by the coordinator before the run) and PREREG_Z1_ask_planb.md (b6c9279c). Written 11:50 UTC (date -u).
No training. All items are spent development material; the annotators were two Claude instances.

The coordinator recounted it with its own program (11:49:55–11:50:16 UTC): its counts for R3r and for plan B are the same. For the base reader it
gets 16 lost instead of 17 and 13 / 7 instead of 14 / 6, a difference in normalisation that decides nothing.

## Result by the frozen rule
| R3r, asked by a forced beginning | value | bar |
|---|---|---|
| plumbing: identical to its own list | 20 of 20 | ≥ 19, holds |
| **missed facts found** | **19 of 52** | ≥ 21, **fails → STOP** |
| of these, also found with the wrong paragraph | 0 | – |
| known facts lost | 0 of 200 | ≤ 6, holds |

Asking does not bring up enough of the missed facts. Two short of the bar: the exact 95 % interval of 19 of 52 is 24 to 51 %, so the bar itself (40 %) lies inside it.

**What a STOP does not show** (coordinator): R3r was trained to list. This says what today's reader knows when asked, not what a reader trained for
asking would learn. The user decides between plan B and training.

## Why: asked, R3r says what it lists
| | found |
|---|---|
| its list had nothing (27) | **18** |
| its list had another value (25) | **1**; in 23 it repeats that value |
| known facts (200) | 198 are the listed value letter for letter |

- **Where the list is silent, listing is the weakness:** two thirds of those facts come up when asked.
- **Where the list is wrong, reading is the weakness:** asking changes nothing.
- So asking today's R3r at every hop is little more than filling silent slots. RESULT_Z1_research.md bounds that at 302 of 400 (inference, not measured).
- **It cannot stay silent.** On the 44 unstated facts it always writes a value, 12 times the unstated gold value itself. It is less sure there, but
  not by enough: AUC 0.68 for missed against unstated, 0.89 for known against unstated.
- The base reader finds 20, loses 17 of 200, and answers "unknown" on 4 of 44. R3r or base: 25 of 52.
- Exact or alias match would count 21 for R3r. That is not the rule, and up to 4 of those are alias forms the list already had.

## Plan B's reader on the same items (decides nothing)
An extractive model trained on SQuAD 2.0, not by us (deberta-v3-base):

| | plan B | R3r asked |
|---|---|---|
| found of 52 | **29** (31 if forced to answer) | 19 |
| – where R3r's list had nothing (27) | 21 | 18 |
| – where it had another value (25) | 8 | 1 |
| known facts lost of 200 | **15** (8 of them by "no answer"; 8 if forced) | 0 |
| unstated answered of 44 | **14** | 44 |
| answered with the wrong paragraph, of 52 | 3 | 52 |
| AUC, missed / known against unstated | 0.92 / 0.94 | 0.68 / 0.89 |

- **A small reader that was trained to be asked finds more and knows far better when to stay silent.** This is the question step 1 rests on, but for
  another kind of model with other training data; it does not show that the 0.6B model would learn it.
- It misses the report's bars for a trained reader: 29 of 52 (31 needed) and 14 of 44 answered (4 allowed). **As a replacement for the list it
  would lose known facts** (15 of 200). If the list's value stayed whenever plan B says "no answer", it would be 7 of 200 (post hoc).
- Where R3r asked and plan B give the same value (coordinator, post hoc): 185 of the 200 known facts, all right; 29 of the missed, 18 right; 9 unstated.
- **R3r's 0 of 200 does not show that asking is safe in general.** It loses nothing because it repeats its list. A reader that reads afresh, as
  plan B does, can also read worse.
- Together, R3r asked or plan B: 30 of 52. Plan B covers 18 of R3r's 19.

**The "unstated" bar is not clean** (post hoc, one reader): "unstated" means the gold value is not in the text. In about 7 of plan B's 14 answers, the text
gives another value and plan B read that one (Gordon Wiles, "born in St. Louis"; gold: Jerseyville). About 7 are real mistakes. A bar on these 44
should count only those.

## SAFE's noise labels (safe_count.py; a count)
A public list of 901 DEV questions its automatic check calls noisy (arXiv 2604.01993, v1 table 2; the list is in the authors' repository).
- fresh6: 27 of 400 are on it, 22 among our 111 wrong and 5 among the 289 right. 17 of the 22 are questions we had called "not in the text".
- Ask items from listed questions: **32 of the 44 unstated**, 2 of the 52 missed, 7 of the 200 known. An outside check agrees largely with our labels.
- Without the 27, fresh6 would be 284 of 373 = 76.1 %. Description only; the goal stays at all 400.

## Predictions against outcome
- "Found 18 of 52 (13 to 24)": holds, 19. "About 15 of the 27, about 3 of the 25": 18 and 1.
- "About 8 of 200 lost": **wrong**, 0. I underrated how strictly R3r repeats its list.
- "Wrong paragraph at most 3 found": holds, 0. "AUC known against unstated above 0.7": holds, 0.89.
- Plan B, "28 found, 12 answered, 16 lost; forced 33": 29, 14, 15; forced 31. All inside the ranges given.

## What I would propose (the user decides; nothing is started)
- **Do not ask today's R3r as it is.**
- The cheapest next check, without training: R3r's list stays, plan B answers only where the list is silent, on spent questions through the whole pipeline.
  It risks few known facts, but RESULT_Z1_research.md bounds it at 302 of 400, so **it cannot reach 80 % alone**.
- Reaching 80 % needs the 25-fact case too, where the list is wrong. Only training could address that; plan B's 8 of 25 says some of it is readable.

## Files
~/Dev/data/z1/ask: ask_r3r.jsonl 63aad6fa…, ask_base.jsonl 18d55ab9…, qa_planb.jsonl c4c42209…, slot_ask.log 3fd4bb24…, score_ask.json 2ee3537f…,
score_planb.json 07a496d8…. GPU 11:44:36–11:49:18 UTC, one run, all pins ok.
