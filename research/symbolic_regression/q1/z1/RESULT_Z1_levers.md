# Z1 levers on fresh6: **FAIL** (07.12.2026)

**Status 08.12.2026, 09:17 UTC (date -u): the 8B teacher route is closed; the code levers stay.** User decision "ja zu allem", about 09:14 UTC,
relayed by the coordinator. Details: "Decision" below.

Prereg: PREREG_Z1_levers.md (sha256 68e0e893…), frozen in b1ffcf8d before any fresh6 data. Written from 15:22 UTC (date -u).
The coordinator reran `score` on the same files and got a byte-identical score6.json. That is a rerun of this scorer, not an
independent implementation.

## Result by the frozen rule
| measure | value | gate |
|---|---|---|
| levered 8-P0 T-FIRST, official alias EM | **290 / 400 = 72.50 %** | ≥ 80.0 % → **fails** |
| lever harm (T-FIRST) | 4 of 286 = 1.40 per 100 | ≤ 3 per 100 → holds |

Outcome **FAIL** in mode "measured". By the rule, the next Z1 step is the user's decision. fresh6 is now spent.

| arm | no levers | levers L1s+Bw+C+D | lever effect | McNemar, one-sided (descriptive) |
|---|---|---|---|---|
| PREF (the 0.6B readers alone) | 283 (70.75 %) | 289 (72.25 %) | +7 −1 | p 0.035 |
| T-FIRST (8B teacher first) | 286 (71.50 %) | 290 (72.50 %) | +8 −4 | p 0.194 |

Right answers per type, of 100 each, levered:

| arm | bridge_comparison | comparison | compositional | inference |
|---|---|---|---|---|
| PREF | 98 | 91 | 45 | 55 |
| T-FIRST | 97 | 89 | 47 | 57 |

## Run
- Slot 13:10:52–15:16:19 UTC: 0.6B reads to 14:33:36, 8B teacher reads from 14:34:23. HARD_END (17:10:52) was not reached.
- Every pin checked by the slot script matched: inputs, both images, adapter, GGUF.
- Completeness: R3r 400/400, base 400/400, teacher 400/400.
- sha256:
  - score6.json 69c562fb…
  - dev_fresh6_400.json 2840f210…
  - read_fresh6_r3r.jsonl 5c0b247f…, read_fresh6_base.jsonl 2b88fd39…
  - teacher8_P0.jsonl 9108249a…
  - groups6.json 4f951d99…, teacher_order.json 7d1563a6…
  - slot_6.log 422d3c6d…

## Predictions against outcome (prereg §6)
- "Levered T-FIRST at 78–82 %": **wrong**, 72.50 %. "About even to reach 80 %" was far too optimistic.
- "Lever effect +4 to +8 gained, at most 2 lost": the gain holds (+8), the loss does not (4). Harm stays below 3 per 100, as predicted.
- "Levered PREF below 76 %": holds (72.25 %).

## Post hoc (after the outcome; it changes nothing above)
Script: harm_fresh6.py; output sha256 cdac2c0c…. Numbers marked (coordinator) are the coordinator's and were not recomputed here.

### The teacher gains and loses the same number of questions
Levered, T-FIRST against PREF: it gains 29 of the 111 PREF-wrong and loses 28 of the 289 PREF-right. Net +1.
- The gain matches the earlier sets. Unlevered: 29 of 98 (fresh4), 33 of 113 (fresh5).
- The harm does not match fresh5. Unlevered, on PREF-right questions:

| set | lost | rate |
|---|---|---|
| fresh4 (step 0b, sample) | 5 of 100 | 5.0 % |
| fresh5 (step 1, sample) | 1 of 100 | 1.0 % |
| fresh6 (all) | 27 of 283 | 9.5 % |

- **Step 1's estimate for fresh5 (79.28 %, and 81.28 % with levers) was too optimistic.** It scaled one lost question of 100 to all 287
  PREF-right questions.
- On fresh6, the same estimator on S gives 74.44 % against 72.50 % measured: S-right loses 7 of 100, the other 189 lose 21.

### Is the fresh5 / fresh6 difference a fault in the setup? None found
Fisher two-sided, 1/100 against 27/283: p = 0.003. fresh4 against fresh6: p = 0.21. The check, from files only:
- **Sample:** redrawing step 1's 100 right questions with its seed from its 287 PREF-right questions gives exactly the stored list.
- **Prompt and reader:** q1_read_teacher1.py has the same sha256 (64eab692…) in both freezes; both runs use P0.
- **Server flags:** z1_slot_1.sh and z1_slot_6.sh differ in the pinning, the paths and the vision-server handling, not in the flags.
- **GGUF:** PLAN_Z1_step1.md §2 names the same sha256 prefix, d98cdcbd….
- **Image:** the local tag was last set on 2026-10-06, before step 1, so step 1 very likely ran the pinned image id. Step 1 logged no id.
- **Merge and scorer:** the freeze self-test reproduced every step-1 prediction. The question order changes no T-FIRST prediction.
- **Not checkable from files:** the GPU driver version during step 1.

One visible difference: on fresh5 the teacher changed 8 of 100 right predictions, and the official aliases accepted 7 of them ("Venice,
California", "Goshen, Indiana"). On fresh6 it changed 39 of 283, and 27 were wrong. How often the teacher changes an answer does not
differ clearly (p = 0.16); how often the change is accepted does (1/8 against 27/39 wrong, p = 0.005). Chance in which forms the
alias list accepts is the likeliest reading (Hypothese). Four of these tests were picked after seeing the data.

### What the teacher breaks (28 questions, levered; one reader's sorting, this session)
- 12 are **answer form**: the teacher writes a longer form of the right entity ("King George I of Greece", "Le Fleix in Dordogne").
- 11 give **no single answer** (none, or several).
- 5 are **another answer**.
- By type: inference 15 of 55, compositional 7 of 45, comparison 5 of 91, bridge_comparison 1 of 98.

### Bounds on this pair of readers
- **Perfect choice** between levered PREF and levered T-FIRST, per question: 318 of 400 = **79.5 %**, still below the gate.
- **Override only where PREF gives no single answer:** PREF has none on 50 questions, and T-FIRST is right on 13 of them. That gives
  302 of 400 = 75.5 %, with no harm by construction. It needs the 8B model at answer time.
- **What the 79.5 % does not cover** (added after the coordinator's check): it holds for the answers as written. An answer-form
  normaliser, left out of the prereg, could move it through form errors among the 82 questions both arms get wrong; how many those are is
  not counted. The 12 form losses above cannot move it: PREF is right on them, so the 318 already contain them.
- With the gold evidence as reads, the program answers 375 of 400 (coordinator), so most of the gap is reading.
- Rough recall of gold evidence on PREF-right questions: teacher 90 %, R3r 95 % (coordinator). T-FIRST overrides the better reader there.

### The levers one by one (T-FIRST)
L1s +1 −1, Bw +2 −1, C +5 −2, D 0. The four losses: two from C, one from Bw, one from L1s. None had lost a question on fresh5.

## Literature: when may a second reader override the first?
Read as PDFs from arXiv on 07.12.2026, the named sections only.
- **Ma et al., 2303.08559** (Findings of EMNLP 2023), §4.2–4.3, §5.4: grouped by the small model's confidence, LLMs do better than fine-tuned
  small extractors on hard samples and worse on easy ones. Two causes named: hallucination and span-boundary mismatch. Their LLM
  touches only the 0.5–10 % hard samples and gains 10–25 F1 points on them, 2.4 overall.
- **LinkNER, 2402.10573** (WWW 2024), §5.3: the LLM decides only where the local model's uncertainty exceeds a threshold; in their sweep
  F1 is highest at 0.4, not at 0 (the LLM decides everything).
- **Language Model Cascades, 2404.10136**, §3 and the learned rule: they train the deferral rule on the label "large model right and
  small model wrong". Plain sequence probability as confidence has a length bias.

Reading: T-FIRST is the rule these papers argue against, because it lets the larger model override everywhere. What we measured fits
them: gains where the small reader fails, losses where it was right, partly by longer spans. But a better override rule is bounded by
79.5 % here, so it cannot reach this gate at the answer level.

## Recommendation (the user decides)
**Stop Z1's teacher route: do not distil the 8B P0 reads into R3r.**
- The merge adds one question on 400 over the 0.6B readers, and a perfect per-question choice still misses 80 %.
- Limit of this argument: it bounds these reads. A student trained on selected teacher facts, or a merge per fact, could differ. Nothing
  here tests that.

The levers are a separate question. On the 0.6B system they gave +7 −1 on a fresh set, as code, with no model. That is descriptive
evidence, not a registered test.

## Decision (08.12.2026, by the user, relayed by the coordinator)
- **The 8B teacher route is closed.** No distillation of the teacher's reads into R3r and no further teacher run. Reopening it needs a new
  user decision and a new prereg.
- **The levers L1s+Bw+C+D stay for the 0.6B reader.** The research configuration of the 0.6B system is now PREF with these levers:
  289 of 400 on fresh6 (+7 −1 against PREF without them; descriptive, not a registered test). They are switches in z1_levers.py. The
  frozen runtime is unchanged, and nothing was deployed.
- **Goal Z1 (≥ 80 %) is still not met.**
- **Kept:** all reads, scores, logs and scripts of every step, spent sets included, and this negative result.

## Corrections
- Prereg §3 says "Step 1 recorded no sha" of the GGUF. Its plan did name it (d98cdcbd…, PLAN_Z1_step1.md §2), as a file pin; the step-1
  slot script did not check it at run time.
- Prereg §3 quotes the coordinator's "~11:10 UTC" for its GGUF check. That time was an estimate; the check ran before the freeze at
  10:34 UTC. The frozen text stays as it is.

## Limits
- One draw of 400, one teacher, one quantisation, one merge order.
- Every post hoc number was computed after the outcome on a set that is now spent.
