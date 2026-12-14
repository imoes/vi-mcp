# qread3 stage 4: results — a mechanical clause split helps Qwen3-1.7B on the other family's text, but not enough

Prereg: `docs/PREREG_qread3_stage4.md`, FROZEN at c6b56692 (sha256 2336555d…, pin list 07b5f42a…, splitter `split_s4.py` ef9fe91e…).
Run record of the draw, W, the audit and the calls: `RECORD_qread3s4_texts.md` (984c4f11).

All counts below come from the scorer's output, sha256 8a1c4a02917637bb423110575c84551c960cf0a89d4590b3baefdf167598a4e3 (36,443 bytes).
- **The coordinator scored first**, 2026-12-13 11:51:36–11:51:45Z, with the command line below, rc 0, and sent its sha256 before I ran mine.
- **I scored after that**, 11:52:14–11:52:23Z (`date -u`), rc 0. My output was byte-identical to the coordinator's (same sha256, same size).
- **No answer file was opened before both scores existed.** After the run I counted only record kinds and finish values.

## Decisions

Every decision is the same under both readings of exactness (lenient, the reading of record, and strict, stage 3's): the scorer's list of
strict reversals is empty, and no item and no sentence is exact only under lenient.

| | Result |
|---|---|
| **E1** P against S, exact McNemar, all 240 deciding new W items | **helps:** P 109, S 71 exact; discordant pairs 48 for P only, 10 for S only; p = 4.5 × 10⁻⁷ |
| **E2** P (both W cells must read) | **does not read:** W L10 + L20 97/160 (bar 136, "partly"), W L40 12/80 (bar 68, "fails") |
| **E2** S on the new draw | **does not read:** 70/160 ("fails"), 1/80 ("fails"). So **the stage 3 gap reproduced** on a fresh draw (stage 3: 76/159, 2/79) |
| **Falsifier 2** (mechanism; plain count on the 1,815 "fully split" sentences) | **not falsified:** P 1,652 exact against S 1,444 |
| **Falsifier 3** (reported, decides nothing) | **triggered:** P on fully split two-fact sentences 1,381/1,488 (92.8 %), below 95 %, while one-fact sentences are 347/348 (99.7 %). By the prereg this **points to the wording of the pieces** |

**By the prereg's decision table** (row "helps / does not read"): **"splitting helps, but not enough."** The prereg's next step: report the
per-sentence rate reached against stage 3's estimated needs (below). By the user's decision 5b, **(a), the trained 0.6B reader, comes next,
with its own prereg.**

Exact items per rung (right verdicts in brackets):

| Arm | W L10 | W L20 | W L40 |
|---|---|---|---|
| P | 70/80 (75) | 27/80 (32) | 12/80 (16) |
| S | 51/80 (58) | 19/80 (23) | 1/80 (1) |

No item was unanswered. No world was excluded (the audit passed all 240), so every cell is measurable and none is undetermined.

## Per-sentence rate reached (the prereg's report for "helps, but not enough")

Sentences exact, deciding items, new W:

| Arm | W L10 | W L20 | W L10 + L20 | W L40 | All W |
|---|---|---|---|---|---|
| P | 467/477 (0.979) | 760/824 (0.922) | 1,227/1,301 (0.943) | 1,284/1,421 (0.904) | 2,511/2,722 (0.922) |
| S | 444/477 (0.931) | 719/824 (0.873) | 1,163/1,301 (0.894) | 1,104/1,421 (0.777) | 2,267/2,722 (0.833) |
| Needed (stage 3's estimate) | | | ≈ 0.981 | ≈ 0.992 | |

- **P is far below both needs:** 0.943 against ≈ 0.981, and 0.904 against ≈ 0.992.
- **The item counts follow from these rates.** This is an estimate under the stage 3 assumption of independent sentence errors, not a test:
  - W L10 + L20 has 8.1 sentences per item, and 0.943^8.1 ≈ 0.62, which gives about 99 of 160 items (observed 97);
  - W L40 has 17.8 sentences per item, and 0.904^17.8 ≈ 0.17, which gives about 13 of 80 (observed 12).
- **Facts left out / too many,** all W: P 221 / 36, S 515 / 55. Splitting removes 57 % of the facts S leaves out. Most of P's remaining
  errors are still facts left out.

## Where the split helps and where it does not

Sentences exact by number of facts and splitter class, all three rungs together (lenient; strict is identical except for the "too many"
counts of S). The classes were fixed by code from the gold facts before any call. On "not split" sentences P is S by construction.

| Class | n | P | S |
|---|---|---|---|
| 1 fact | 348 | 347 (99.7 %) | 347 (99.7 %) |
| 2 facts, fully split | 1,488 | **1,381 (92.8 %)** | 1,242 (83.5 %) |
| 2 facts, partly split | 1 | 0 | 1 |
| 2 facts, not split | 353 | 334 (94.6 %) | 334 (94.6 %) |
| 3 facts, fully split | 327 | **271 (82.9 %)** | 202 (61.8 %) |
| 3 facts, partly split | 189 | 165 (87.3 %) | 128 (67.7 %) |
| 3 facts, not split | 13 | 12 | 12 |
| 3 facts, lost | 3 | 1 | 1 |

**The rung gradient remains inside the fully split class.** Two-fact sentences, fully split:

| Rung | P | S | P facts left out |
|---|---|---|---|
| L10 | 265/267 (99.3 %) | 244/267 (91.4 %) | 2 |
| L20 | 436/479 (91.0 %) | 409/479 (85.4 %) | 43 |
| L40 | 680/742 (91.6 %) | 589/742 (79.4 %) | 62 |

- **A fully split two-fact sentence becomes two calls of one fact each.** Yet at L20 and L40 these calls are read at about 91 %, against 99.7 %
  for sentences that W wrote with one fact.
  - So the count of facts per call is not the whole cause: falsifier 3.
  - The fall from L10 to L20 is not the call's length either. Every call holds one piece and the same prompt head.
  - What differs between the pieces of L10 and of L20/L40 was not measured.
- **Three-fact sentences gain most** (61.8 → 82.9 % when fully split), and they still stay furthest from the need.

**Per rule that fired** (sentences where the rule fired, exact; a sentence can fire several rules, so the rows overlap and do not separate the
rules' effects):

| Rule | Sentences | P | S |
|---|---|---|---|
| R1 "; " | 75 | 66 (88.0 %) | 63 (84.0 %) |
| R2 clause connectors and lists | 1,639 | 1,514 (92.4 %) | 1,372 (83.7 %) |
| R3 bare " and " before a verb or determiner | 325 | 264 (81.2 %) | 177 (54.5 %) |
| R4 ", which" after a statement name | 137 | 102 (74.5 %) | 35 (25.5 %) |
| R5 subject copy | 370 | 303 (81.9 %) | 216 (58.4 %) |
| R6 pronoun → statement name | 332 | 299 (90.1 %) | 254 (76.5 %) |

- **P gains most where S is worst:** R4 (25.5 → 74.5 %), R3 and R5.
- **But the sentences whose pieces the rules had to complete are read worst:** "which" replaced by a name (R4), or a subject copied in (R5).
  The plain clause splits (R1, R2) are read best.
- **Hypothesis, not tested:** pieces whose wording the rules build (a copied subject, a name for "which") read worse than clauses W wrote.
  Niklaus et al. (1906.01038, Table 9) found rule splits of relative clauses the least often correct (70.8 %). Their measure is the split's
  correctness, not a reader's exactness, so this is a parallel, not a confirmation.

## The splitter's errors on new data

The splitter is frozen. Nothing below was changed after the freeze; each case is scored as it is, and counts against P.

**Lost sentences** (a fact whose names lie in no single piece) in the new W, all at L40 with three facts. P has 1 of 3 exact; so has S.
1. `s4:L40:41`, sentence 2, and
2. `s4:L40:69`, sentence 16: the **fronted origin** ("From fam_a, y …, while v …"). The prereg names this case from the dev set.
3. **`s4:L40:75`, sentence 1: a splitter defect on new data.**
   - The sentence: "y made s1, and both the evidence for it from y and the evidence against it from z come from fam_a."
   - R2 split it into "y made s1." / "Both the evidence for s1 from y." / "The evidence against s1 from z come from fam_a."
   - That is a coordinated noun phrase ("both … and … come from"), which the frozen guards are meant to leave whole. The pieces are
     fragments.
   - The coordinator required this case to be listed here (GO, 2026-12-13 10:07Z).

**Not lost, but not fully split:**
- 1 two-fact and 189 three-fact sentences are **partly split**: the guards kept two facts in one piece.
- 353 two-fact and 13 three-fact sentences are **not split** at all.
- These are the prereg's named limits (noun-phrase coordination, guards), not errors.

On stage 3's W (replay), the splitter loses 4 sentences (run record).

## Replay on stage 3's W texts and the repeats (reported, deciding nothing)

**Replay:** P on stage 3's W texts, against stage 3's own S answers.
- **S reproduces stage 3's numbers exactly:** 76/159 and 2/79 items; 2,287/2,728 sentences (0.838).
- **P:** 112/159 (bar 136, "partly") and 14/79 ("fails"); 2,545/2,728 sentences (0.933).
- **E1** on the replay: P 126 vs S 78 of 238, discordant pairs 57 vs 9, p = 1.2 × 10⁻⁹.
- **Falsifier 2** on the replay: P 1,657 vs S 1,422 exact on 1,781 fully split sentences.
- **Falsifier 3** on the replay: P 1,409/1,502 (93.8 %) on fully split two-fact sentences, one-fact 399/401.
- **So the old texts tell the same story as the new draw.**

**Repeats:**
- R: 40 new S calls again, 40/40 byte-identical.
- R3: 40 of stage 3's S calls on this run's server, 40/40 byte-identical to stage 3's answers.
- The server reproduces stage 3's reader exactly.

## Predictions (frozen) against the results

| Prediction (author, before data) | Result |
|---|---|
| E1 "splitting helps", 80 % | **helps** (p 4.5 × 10⁻⁷) |
| 1.7B reads W L10 + L20 with P, 30 % | no (97/160, bar 136) |
| 1.7B reads W L40 with P, 5 % | no (12/80, bar 68) |
| 1.7B reads W (both cells), 5 % | no |
| P ≥ 97 % on fully split two-fact sentences, 55 % | no (92.8 %) |
| The rung gradient disappears within fully split sentences (L10 and L40 within 2 points), 40 % | no (99.3 % against 91.6 %) |

## Run

- **Host:** the RTX 3070 host, in the coordinator's slot (2026-12-13 10:30Z–14:30Z).
  - Server as pinned: image `server-cuda-b12973` (image id aeea46f3…), Qwen3-1.7B Q8_0 (061b54da…), `-c 24576 -np 4 --jinja`, all layers
    on the GPU.
  - Nothing else on the host was changed.
- **Pilot:** 14/14 answers with finish=stop, nothing scored. Its per-call times gave the projection sent to the coordinator.
- **Main:** 2026-12-13 10:30:58Z – 11:48:44Z (1.30 h).
  - All 11 blocks complete at attempt 1; no void attempt.
  - 11,396 of 11,396 answers with finish=stop.
  - Every block's start and end rows carry the pins (model `qwen3-1.7b-q8_0`, build b12973-59b716523, 4 slots); all end rows ok.
  - `run_1p7b/SHA256SUMS`: 14 entries, sha256 24d53a9cdb192003c1b0a3a9b73c8033aaeb459322b716b1a7be66aa7088b131. The coordinator
    checked it with `sha256sum -c`, all OK.
- **Server log:** saved before `docker rm` (the rule after stage 3's deviation): 95,262 lines, sha256 6e40704b….
  - Stage 3's 4B pattern (`error|oom|out of memory|fail`, minus "prompt cache") on the saved copy: 0 lines.
  - Then the container was removed. GPU memory in use afterwards: 1 MiB.
- **Wall time per call** (scorer's cost table): S 0.434 s, P pieces 0.383 s (new W) and 0.400 s (replay).
  - Sum over all calls: 1.27 h, against the prereg's upper estimate of about 1.4 h.
- **Calls a split reader needs:** reading the new W with P takes 5,060 calls (4,346 pieces plus 714 unsplit sentences), against 2,722 with
  S: 1.86 times as many.
  - Prompt tokens per call are about equal, because the prompt head dominates.
- **No deviation** from the prereg.
- One auditor's rule break (an attempted shell command, denied) is in the run record and had no effect.

## What this changes

- **Stage 3's 1.7B gap on the other family's text is not a draw effect.** On a fresh draw with the same writer, S again fails both W cells.
- **The number of facts per call is part of the cause, not all of it.**
  - Splitting adds items (109 against 71 of 240) and cuts the facts left out by 57 %.
  - Falsifier 2 holds the hypothesis: fully split sentences are read better split.
  - But one-fact pieces made from two-fact sentences are read at 92.8 %, not at the 99.7 % of sentences W wrote with one fact.
  - Inside them the rate still falls from L10 to L20.
  - Falsifier 3 points to the wording of the pieces. It decides nothing.
- **A mechanical split does not bring 1.7B to the bar.** P reaches 0.943 per sentence on W L10 + L20 (need ≈ 0.981) and 0.904 on W L40
  (need ≈ 0.992).
- **Next, by the user's 5b:** (a), the trained 0.6B reader, with its own prereg. Nothing is run before that prereg is frozen and checked.

## Limits

- **One writer** (`gpt-6.1-sol`): the rules were developed on and tested on the same writer's style.
- **One run, one quantization (Q8_0), temperature 0, no vote.**
- **The audit is Claude's, and it passed all 240 worlds.** This is unusual: stage 3 failed 2 of 240, stage 2 failed 1. It was not re-audited,
  because a second audit chosen after an all-pass would select by outcome (the coordinator agreed). No exclusion carries the result.
- **The per-rule rows overlap** and do not separate the rules.
- **Falsifier 3 and the wording hypothesis are descriptive.** What makes a piece hard (its built wording, the missing sentence around it, or
  something in the L20/L40 texts) was not measured.
- **The closed format** (every fact names its statement; guards G2 and G5 use it). Real text has neither (prereg § What stage 4 cannot show).
- **4B, T, voting and trained readers** are not run in this stage.

## How to reproduce

The command both scorers ran, with DATA the data directory. Paths are relative to the repository's `research/philosophy/`; the scorer finds
its modules from its own path. Use `/usr/bin/python3.12 -B` with the vi-mcp venv's `site-packages` on `PYTHONPATH` (never `-I`), OMP 4,
MemoryMax 8G:

```
qread3s4/score_s4.py DATA/kit41/c7_score/in/kollektiv120.py DATA/qread3s4/texts DATA/qread3s4/calls/calls_s4.jsonl \
  f1706d72b6643458d6785cb5709b6bb0e0cd605a2b91d2d7c1b87e4ba27bd109 DATA/qread3s4/run_1p7b DATA/qread3s3/texts DATA/qread3s3/run_1p7b
```

- `kollektiv120.py` sha256 e5e6a546….
- Program pins are in `PREREG_qread3_stage4.sha256` (07b5f42a…); `score_s4.py` 36cc3111….
- Exit 0, about 9 s, output 8a1c4a02….
