# qread3 stage 3: results — Qwen3-4B reaches the bar when it reads one sentence at a time; Qwen3-1.7B does not, because of the other family's text

Prereg: `docs/PREREG_qread3_stage3.md`, frozen 2026-12-12 (be54a443), with amendment 1 (29bb3fbe). Run record of texts, audit and calls:
`RECORD_qread3s3_texts.md` (2d21a271).

All counts below come from the scorer's output, sha256 61db115cb37969cfd7570d1a379da581f2089a7fe9efd8dd75d02031011f2aa5 (46,872 bytes).
- **The coordinator scored first**, 2026-12-13 03:17–03:20Z, twice, with cmp-identical output, and then sent GO.
- **The author scored after the GO,** twice (the second run ended 03:22:10Z, `date -u`). Both runs were byte-identical to the coordinator's output.
- **Nobody opened a reader's files for scoring before the GO.**

## Decisions

| | Qwen3-4B | Qwen3-1.7B |
|---|---|---|
| **E1** S against A (exact McNemar, Holm over three) | **helps** (468 vs 341 of 478; p_holm 2.2e-34) | **helps** (318 vs 150; p_holm 4.6e-36) |
| **E1** V against A | **helps** (464 vs 341; 3.6e-31) | **helps** (295 vs 150; 3.6e-29) |
| **E1** C against A | **helps** (470 vs 341; 3.3e-34) | **helps** (323 vs 150; 3.2e-38) |
| **E2** A | does not read | does not read |
| **E2** S | **reads** | does not read |
| **E2** V | does not read (W L40 67/79, bar 68: "partly") | does not read |
| **E2** C | **reads** | does not read |
| E3 the vote (C vs S) | undetermined (4 discordant pairs) | not shown (11 pairs, p 0.227) |
| E3 the window (V vs C) | not shown (18 pairs, p 0.238) | **V below C** (54 pairs, p 1.8e-4) |
| Harmful vote (more right→wrong than wrong→right flips against S) | V yes (11 vs 9), C no (2 vs 5) | V yes (167 vs 116), C no (32 vs 81) |

**By the prereg's E2 table:**
- **4B reads with S and with C** (all four cells). Then "the stage 2 gap for 4B was the reading unit, not the model". F22's distance sentence is
  rewritten. What follows, for example a trained 0.6B reader per sentence, is the user's decision.
- **1.7B: some arm helps, but no arm reads.** The prereg asks for the per-sentence rate each arm reached, against the needed ≈ 0.996 (below). No
  new run without a new prereg.

## Cells per reader and arm (exact items; bars from the prereg)

| Reader | Arm | T L10 + L20 (bar 136 of 160) | T L40 (bar 68 of 80) | W L10 + L20 (bar 136 of 159) | W L40 (bar 68 of 79) |
|---|---|---|---|---|---|
| 4B | A | 141 reads | 31 fails | 138 reads | 31 fails |
| 4B | **S** | **160 reads** | **80 reads** | **157 reads** | **71 reads** |
| 4B | V | 159 reads | 80 reads | 158 reads | 67 partly |
| 4B | **C** | **160 reads** | **80 reads** | **158 reads** | **72 reads** |
| 1.7B | A | 93 partly | 1 fails | 56 fails | 0 fails |
| 1.7B | S | 160 reads | 80 reads | 76 fails | 2 fails |
| 1.7B | V | 155 reads | 77 reads | 62 fails | 1 fails |
| 1.7B | C | 160 reads | 80 reads | 79 fails | 4 fails |

- **Validity:**
  - 0 void answers in every block of both readers.
  - The repeat check gave 40 of 40 byte-identical answers for each reader.
- **W exclusions:** 2 of 240 W worlds failed the audit (L10 1, L40 1). That is far below the 20 % limit, so every rung is measurable.
  - The excluded worlds were read and are reported apart.
  - 4B read both of them exactly with S, V and C, and one of the two with A.
  - 1.7B read one of the two exactly in every arm.

## Per-sentence rate each arm reached (the prereg's report for "helps, but no arm reads")

Sentences exact, all rungs, deciding items. The arms V and C are scored after the vote.

| Reader | Arm | T | W | W L40 |
|---|---|---|---|---|
| 4B | A | 5462/5575 (0.9797) | 2569/2728 (0.9417) | 1306/1429 (0.9139) |
| 4B | S | 5575/5575 (1.0000) | 2716/2728 (0.9956) | 1419/1429 (0.9930) |
| 4B | V | 5574/5575 (0.9998) | 2715/2728 (0.9952) | 1417/1429 (0.9916) |
| 4B | C | 5575/5575 (1.0000) | 2719/2728 (0.9967) | 1421/1429 (0.9944) |
| 1.7B | A | 4952/5575 (0.8883) | 1973/2728 (0.7232) | 893/1429 (0.6249) |
| 1.7B | S | 5575/5575 (1.0000) | 2287/2728 (0.8383) | 1121/1429 (0.7845) |
| 1.7B | V | 5567/5575 (0.9986) | 2244/2728 (0.8226) | 1105/1429 (0.7733) |
| 1.7B | C | 5575/5575 (1.0000) | 2336/2728 (0.8563) | 1153/1429 (0.8069) |

- **The prereg's ≈ 0.996 is for T L40**: an item of about 39 one-fact sentences, with independent errors.
- **W L40 items are shorter in sentences:** 1,429 sentences in 79 items, about 18.1 per item. Under the same independence assumption, 68 of 79 would
  need about 0.992 per sentence, and W L10 + L20 (about 8.2 sentences per item) about 0.981. These are **estimates**, not prereg bars.
- **4B with S and C is at or above these rates.**
- **1.7B is far below them on W** (0.82–0.86) and at 1.0000 on T with S and C.

## Finding: 1.7B reads one sentence at a time perfectly on code-rendered text and collapses on the other family's text

This is a finding, not an explanation.

**1.7B with S (one sentence per call), W sentences exact by the number of facts in the sentence:**

| Rung | 1 fact | 2 facts | 3 facts | All | Facts left out / too many |
|---|---|---|---|---|---|
| L10 | 142/142 | 289/310 (93.2 %) | 13/20 (65 %) | 444/472 (94.1 %) | 34 / 6 |
| L20 | 146/147 | 525/595 (88.2 %) | 51/85 (60.0 %) | 722/827 (87.3 %) | 120 / 12 |
| L40 | 111/112 | 801/951 (84.2 %) | 209/366 (57.1 %) | 1121/1429 (78.4 %) | 335 / 33 |

For comparison, 4B with S on the same sentences: 2 facts 310/310, 593/595, 948/951; 3 facts 20/20, 85/85, 360/366.

- **One-fact sentences are near perfect for 1.7B, on either writer's text.** T, all one-fact, is 5575/5575 with S. W's one-fact sentences are 399 of 401.
- **The errors sit in the sentences with two or three facts.** Facts left out far outnumber facts too many (L40: 335 against 33).
- **The rate falls from L10 to L40 within the same class of sentence** (two facts: 93.2 → 88.2 → 84.2 %), although with S every call holds one
  sentence and the same prompt head.
  - So the fall is not the call's input length.
  - What else differs between the rungs' W sentences was not measured. These data cannot separate it.
- **Voting does not close the gap.**
  - C reaches 2336 of 2728 W sentences, against 2287 with S.
  - In 228 sentences, all three C readings are the same wrong line ("unanimous wrong"), which no vote can fix.
- **The item-level collapse follows from the per-sentence rate:** W L40, S 2/79; W L10 + L20, 76/159.

## E3 and the masking counts (reported, deciding nothing)

Pooled over all deciding sentences of a reader (8,303). The members of C are the orders o0 (= S), o1 and o2; those of V are window positions 1–3.

| Reader | Vote | Members right | Coverage | Voted right | Wrong→right vs S | Right→wrong vs S | Unanimous wrong | Vote wrong, a member right | Rescued by the fallback |
|---|---|---|---|---|---|---|---|---|---|
| 4B | C | 8291 / 8284 / 8299 | 8301 | 8294 | 5 | 2 | 1 | 7 | 0 |
| 4B | V | 8231 / 8254 / 8242 | 8301 | 8289 | 9 | 11 | 2 | 12 | 1 |
| 1.7B | C | 7862 / 7917 / 7824 | 8011 | 7911 | 81 | 32 | 228 | 100 | 7 |
| 1.7B | V | 7717 / 7684 / 7612 | 8048 | 7811 | 116 | 167 | 138 | 237 | 30 |

- **In both readers the order vote C ends below its best single member** (4B: 8294 against o2's 8299; 1.7B: 7911 against o1's 7917). It is above
  S, its o0 member.
- **The window vote V is "harmful" by the prereg's rule for both readers:** it flips more of S's right sentences to wrong than the reverse.
  - Its members are each below S; for 1.7B, position 3 is lowest (7612).
  - This is the pattern Chen et al. (2403.02419) describe, a wrong majority locked in.
- **No forged vote:** no voted-right sentence without a right member. The scorer would have refused one (exit 7).

## Per-sentence exactness by position quarter in A (reported, deciding nothing)

| Reader, block | Quarter 1 | Quarter 2 | Quarter 3 | Quarter 4 |
|---|---|---|---|---|
| 1.7B T L40 | 624/816 (76.5 %) | 641/776 (82.6 %) | 684/795 (86.0 %) | 673/762 (88.3 %) |
| 1.7B W L40 | 256/384 (66.7 %) | 210/348 (60.3 %) | 215/369 (58.3 %) | 212/328 (64.6 %) |
| 4B T L40 | 800/816 (98.0 %) | 755/776 (97.3 %) | 756/795 (95.1 %) | 747/762 (98.0 %) |
| 4B W L40 | 362/384 (94.3 %) | 307/348 (88.2 %) | 335/369 (90.8 %) | 302/328 (92.1 %) |

- **On fresh texts, 1.7B's T L40 shows the same shape as the spent stage 2 table:** the first quarter is worst, and the rate rises towards the end
  (stage 2: 75.4 / 85.2 / 88.5 / 91.8 %).
- At L10, 1.7B's first T quarter is 228/229.

## Predictions (frozen) against the results

| Prediction (author, before data) | Result |
|---|---|
| 4B: S helps, 75 % | helps |
| 4B reads with S, 30 % | **reads** |
| 4B reads with V, 35 % | does not read (W L40 67/79, one item below the bar) |
| 4B reads with C, 35 % | **reads** |
| 1.7B: some arm helps, 70 % | all three help |
| 1.7B reads with some arm, 10 % | no |
| 4B C vs S "the vote helps", 20 %; "the vote hurts", 15 % | undetermined (4 discordant pairs); not harmful (flips 5 against 2) |
| V vs C "undetermined", 60 % | 4B "not shown" (18 pairs); 1.7B "V below C" |

**Falsifiers:**
- "If S does not help 4B at T L40": not triggered. S has 80/80 there, against A's 31/80.
- "If C helps but V does not beat C, a window's context adds nothing beyond the vote": **triggered for both readers.**
  - C helps against A in both.
  - V does not beat C in either; for 1.7B V is below C (p 1.8e-4).
  - **A window of three sentences adds nothing beyond the vote here.**

## Run

- **Host:** the RTX 3070 host, in a slot from the coordinator. The server containers were started exactly as pinned (`server-cuda-b12973`, image id
  aeea46f3…, the prereg's flags), and nothing else on the host was changed.
- **Pilot first for each reader** (24 calls; nothing scored). Its per-call times gave the projection sent to the coordinator before each main run.
  The 1.7B pilot answered 24/24 with finish=stop.
- **Qwen3-4B main:** 2026-12-12 13:19:42Z – 22:14:59Z (8.92 h; 8.3 h had been projected from the pilot).
  - All 31 blocks complete at attempt 1.
  - 33,828 of 33,828 answers with finish=stop.
  - `run_4b/SHA256SUMS`: 34 entries, sha256 5c000e068c977a64ab0545795805ad04871f8b194f78707f80f57f085373e3ef, recounted by the coordinator.
- **Qwen3-1.7B main:** 2026-12-12 22:16:27Z – 2026-12-13 03:15:21Z (4.98 h).
  - All 31 blocks complete at attempt 1.
  - 33,828 of 33,828 answers with finish=stop; all 31 end rows ok.
  - `run_1p7b/SHA256SUMS`: 34 entries, sha256 397a910855a88b7f5cd3d66210731bf36b681a48578b19d5d3a8e418329dcce1, recounted by the coordinator.
- **Both runs ended within the slot (UNTIL 2026-12-13 12:00Z).** The coordinator recorded 4B's overrun of the projection as a fact, not a deviation.
- **Wall time per call** (the scorer's cost table; 4B / 1.7B): A 4.29 / 2.24 s, S 0.78 / 0.43 s, V 1.23 / 0.66 s, C1 and C2 0.77 / 0.44–0.45 s.
  - Sum over all calls: 8.83 h and 4.91 h.
  - The prereg estimated 6.4–10.1 h for 4B and ≈ 3.2 h for 1.7B. **1.7B took about 1.5 times its estimate.**

### Deviation (named by the coordinator, 2026-12-13)

**The 1.7B server log was lost before inspection.**
- The check after the run counted 904 lines with a pattern (`error|out of memory|oom|cuda.*fail`) that was not the 4B check's pattern: that one also
  dropped "prompt cache" lines, and found 0.
- The same command then removed the container, and with it the log, before a single line had been read.
- The 904 lines are unexplained. **Hypothesis, not checked:** they are the "prompt cache" lines the 4B filter dropped, or "oom" inside words such as
  "room".

**It does not touch validity** (coordinator):
- every call was answered at attempt 1 with finish=stop;
- the 31 end rows are ok, and they check the pins at the start and end of every block;
- the pins are unchanged.

**Rule from now on:** save the server log into the data directory before any `docker rm`, and grep the copy with the earlier reader's pattern.

## What this changes

- **The 4B gap of stage 2 was the reading unit, by the prereg's rule.**
  - The same untrained Qwen3-4B that got 32/80 at about 40 facts reads 80/80 (T) and 71/79 (W) with one call per sentence.
  - Over both writers it is 468 of 478 items with S, against 341 with A.
  - F22's distance sentence is rewritten.
  - Training a 0.6B reader per sentence is the user's decision. No prereg exists.
- **For 1.7B the unit is not enough on the other family's text.**
  - Its limit sits in sentences with two or three facts, not in the length of the call.
  - On code-rendered one-fact text, 1.7B reads every sentence of every rung with S.
- **Voting at temperature 0 buys little.**
  - The order vote is never above its best member.
  - The window vote is harmful by the prereg's rule in both readers.
  - The cheaper arm S (one call per sentence, no vote) is enough for 4B.

## Limits

- **Format.** Numbered sentences, verbatim identifiers, one to three facts per sentence; no sentence splitter (prereg § What stage 3 cannot show).
- **One run per reader, one quantization (Q8_0), one writer per family**, Claude-written examples, temperature 0. No sampled vote was tested.
- **The audit is Claude's.** Only 2 of 240 W worlds were excluded, so the exclusions cannot carry the result.
- **E3 has little power for 4B,** because S and C are almost always right (4 discordant pairs).
- **The 1.7B W finding is descriptive.** No test of it was preregistered. Its cause (what differs in the W sentences between rungs, beyond the facts
  per sentence) is not measured.
- **The deviation above:** one server log lost before inspection.

## How to reproduce

From `research/philosophy/qread3s3/`, DATA = the data directory. Use `/usr/bin/python3.12 -B` with the vi-mcp venv's `site-packages` on
`PYTHONPATH` (never `-I`), and OMP 4:

```
score_s3.py DATA/kit42/b2in/kollektiv120.py DATA/qread3s3/texts DATA/qread3s3/calls/calls_s3.jsonl \
  a127728117f34c79b8bf332edfbefde91484570064b38fe9e985c1ae3a919b16 4b=DATA/qread3s3/run_4b 1p7b=DATA/qread3s3/run_1p7b
```

- `kollektiv120.py` sha256 e5e6a546….
- Pins:
  - `score_s3.py` 4fb081ca… (prereg);
  - `s3_common.py` 97e739b9…, `make_worlds_s3.py` 744404b3…, `test_s3.py` 414428b7… (amendment 1).
- Exit 0, stderr empty, about 20 s, output 61db115c….
