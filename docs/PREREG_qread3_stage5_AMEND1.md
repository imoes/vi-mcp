# qread3 stage 5, Amendment 1: per-rung cap on Q, an L40 probe, a Q3 probe, and a fixed rule for the rest of the Qwen4 window (FROZEN)

**FROZEN 2026-12-13 (time in the freeze commit, from `date -u`), before any L40 or Q3 text exists.** Pins: `PREREG_qread3_stage5_AMEND1.sha256`.
History: draft a9a88204 (sha256 `985f2adf…`). The coordinator checked it and approved it with four edits:
- the estimate of the three-fact need is corrected;
- the probe order is fixed, and everything runs at 3 parallel;
- the pins are added;
- two checks of the Q set are added.

The coordinator confirmed open points 4 and 5 as drafted, and accepted the named limit of the pre-audit early stop.

**Status.** Written 2026-12-13 after 15:57Z. It amends `PREREG_qread3_stage5.md` (frozen in 813e12e5, pins
`PREREG_qread3_stage5.sha256` 1038018d…).
- It is drafted on the coordinator's decision of 2026-12-13 after 15:57:07Z ("option B plus a Q3 probe, by Amendment 1 frozen before anything
  changes").
- It is written **before any L40 or Q3 text exists**. Of Q, only L10 and the first L20 worlds are written.
- Nothing in it changes until it is frozen, apart from item 1, which needs no amendment (below).

## What is already known (data before this amendment)

Counts from `texts_Q`, `failed_Q` and `replies_Q`. The coordinator recounted them at 15:57:07Z and found them equal.

| Rung | Decided | Kept | Failed | Yield | Calls per world | s per call | Completion tokens per call |
|---|---|---|---|---|---|---|---|
| L10 | 1,000 | 550 | 450 | 55 % | 2.32 | 12.5 | 242 |
| L20 (first 64) | 64 | 10 | 54 | 16 % | 2.87 | 21.3 | 450 |

- The main fail reason is stage 2's code check "not every fact exactly once": 212 at L10, 42 of 53 at L20 by 15:56:15Z. Next is "a name
  of the facts is missing": 196 at L10.
- The pre-audit pool at 15:59Z, counted by `pool_s5.py` (below):
  - arm Tq: 5,700 sentences after deduplication, 73.2 % with two or three facts, 7.7 % with three;
  - arm Tw: 11,652 sentences, 82.7 % and 15.5 %.
  - The floors are 87.2 % and 19.5 %, so neither arm holds them.
  - Deduplication removed 925 of 6,629 Tq rows as identical (sentence, gold) pairs.

## The changes

1. **Q at L20 stops at exactly 300 worlds decided.**
   - This needs no amendment, because the prereg's 1,000 per rung holds only "as the writer budget allows" (line 91).
   - It is done with the frozen writer's own LIMIT: `write Q … 3 1300` takes the first 1,300 prompts of `prompts_Q.jsonl`, that is
     L10's 1,000 and L20's first 300. It started at 15:58Z.
   - Stopping the earlier run lost only the calls in flight. The writer resumes per world and attempt, and the seed depends on world,
     tag and attempt, so such a call is redrawn with the same seed.
2. **L40 probe: the first 60 L40 worlds of the seeded order, decided.**
   - The frozen writer takes prompts from the top of its file, and the file must be named `prompts_Q.jsonl`. The probe therefore
     reads `<DATA>/qread3s5/q_l40/prompts_Q.jsonl`: lines 2,001–3,000 of the frozen `train/prompts_Q.jsonl`, byte-identical, all L40,
     sha256 `73fc12f9e55f7cb32c0a24b128b4cd6b7b6a170675c69c5622aaa65465923279`.
   - Command: `write Q <that file> … 3 60`. The writer, its code check, its pins and the output files are unchanged.
3. **Q3 probe: the first 60 worlds of the frozen Q3 order**, across rungs, as §133 writes it: `write Q3 <DATA>/qread3s5/train/prompts_Q3.jsonl …
   3 60`.
   - The first 60 are 20 L10, 27 L20 and 13 L40 worlds.
   - **Order and parallelism.** The L40 probe runs first and the Q3 probe second, each as its own block with `block_s5.sh`. Every
     block of this amendment, the probes included, runs at **3 parallel**. The number is fixed so that it needs no judgment about
     foreign tasks.
4. **The rest of the window, fixed now.** T0 is the end of the Q3 probe; the window ends at 2026-12-14T06:30Z.
   - **(a)** If the L40 probe kept at least 6 of its 60 worlds (≥ 10 %), the time from T0 runs as a repeating cycle of three 30-minute
     blocks: Q L40, Q3, Q3. That is a 1 : 2 split of wall time. The last block is cut at 06:30Z.
   - **(b)** Otherwise all blocks from T0 are Q3, 30 minutes each.
   - L40 blocks continue the L40 file after its first 60 worlds; Q3 blocks continue the Q3 order. Each block runs with no LIMIT; its
     end is the writer's own UNTIL_UTC. A world interrupted by a block end keeps its attempts and resumes in its next block.
   - **Early stop of Q3.** At every block end, `pool_s5.py` computes both arms' counts with build_kit_s5's own functions in the build's
     order. If both arms meet both floors (`shares_hold`), Q3 stops:
     - in case (a), the remaining blocks go to Q L40;
     - in case (b), the writing ends, the server is released, and the coordinator is told.
   - **Named limit of the early stop.** Q and Q3 have no Qwen4 audit yet, so the pool counts their code-checked texts before the audit.
     The audit can only remove texts, so a pool that holds the floors before the audit can miss them after it. The kit build stays the
     deciding check (point 8).
   - The coordinator does not decide again after the probes; this rule decides, and I report.
5. **Report at every block end.**
   - From `pool_s5.py`: counts per source and rung (kept, failed, kept by attempt), the fail-reason table, and both arms' counts by facts
     with the two shares and the floor verdict.
   - From `block_s5.sh`: /health, /props and /slots at the block's start and end, their sha256, `speculative.types`, and the number of
     busy slots.
6. **The Q set and Claude's sample.**
   - Q writing ends with this window; there is no Q in later windows.
   - `build_kit_s5.py sample` refuses unless every world of `WORLDS_DIR/worlds_train.jsonl` is decided in Q, and that will not be
     the case under the cap. So after the last Q block, `<DATA>/qread3s5/q_set/worlds_train.jsonl` is written. It holds the frozen
     `worlds_train.jsonl` lines of exactly the worlds decided in Q, byte-identical and in frozen order, and its sha256 goes into the
     record.
   - Worlds that were attempted but not decided at the cut are not in the Q set. Their replies stay in `replies_Q` and are counted.
   - The sample is then drawn with `sample <DATA>/qread3s5/q_set <DATA>/qread3s5/run_q …`. That is still before any audit verdict, with
     seed 51219 and 200 worlds, as frozen.
   - The kit build uses the full `train/` directory, because the Q3 texts span all rungs.
   - The cut is defined by order, not by outcome. A failed world is decided too, so the frame does not select worlds by success.
   - Two checks go into the record:
     - the line count of `q_set/worlds_train.jsonl` equals kept + failed in Q;
     - `q_set` is written, and the sample command logged, before any audit call.
7. **Unchanged:**
   - the share floors and the kit build;
   - the three-attempt limit;
   - the audit order (Claude's 200 sample before any Q audit verdict);
   - Qwen4's audit, verdicts fixed by sha256 and never re-run;
   - W5 and everything after the kit.
8. **Named deviations.**
   - (i) The prereg's cost row guessed 11 s per world. Measured per world: 2.32 calls × 12.5 s at L10, and 2.87 × 21.3 s at L20 so far.
   - (ii) The target of 1,000 worlds per rung is not met at L20 (300 decided) or L40 (the probe plus the blocks of case (a)).
9. **Falsifier of this plan.**
   - If the pool misses a floor at 06:30Z, no kit is built. Q3 continues in the next window the coordinator books (Monday night from
     16:00Z), under the same rule of 30-minute blocks with the early stop, and all of it goes to Q3.
   - The floors are not lowered.
   - If the kit build's check after the audit misses a floor although the pre-audit pool held it, the same applies: more Q3 in the next
     window.

## What the pool already says about Q3 (an estimate, not a rule)

- Arm Tq now has 5,700 sentences: 1,528 with one fact, 3,733 with two and 439 with three.
- To reach 87.2 % with two or three facts, Q3 must add at least 6,252 deduplicated multi-fact sentences, and that is only if it adds no
  one-fact sentence.
- Three-fact sentences, both cases. **Corrected** after the coordinator's check; the draft named only the first case:
  - If Q3 added nothing but three-fact sentences, 840 would meet the 19.5 % floor. But 840 alone does not meet the 87.2 % floor.
  - Together with the 87.2 % floor, Q3 adds at least 6,252 multi-fact sentences, which makes a pool of at least 11,952. 19.5 % of that
    is 2,336 three-fact sentences, so Q3 must bring **at least 1,897 three-fact sentences**.
  - Both values come from the counts above and the test's 2,374 / 532 of 2,722.
- At L10, kept Q texts carry about 6.2 sentences each. Q3's yield and fact mix are unknown until the probe.
- So the floors are unlikely to be met in this window (hypothesis). Point 9 covers that case.

## Programs added (committed with this amendment; the frozen programs are unchanged)

| File | sha256 | What |
|---|---|---|
| `research/philosophy/qread3s5/pool_s5.py` | `f741480c59fa020476ddc71d5f0a7c34ab7389febb39b6d33bcc65da64a8362d` | the running pool report (point 5); reads files, calls no model |
| `research/philosophy/qread3s5/block_s5.sh` | `86a30a8baa49979a15f1769239c43829bc7702fc9e11976e89a35177f7cc18af` | one writing block with the frozen writer, plus /health, /props and /slots at start and end (the server address from the environment) |

The run record (`<DATA>/qread3s5/run_q/record.md`, local) already states:
- the audit at temperature 0 is not reproducible across days;
- verdicts are fixed by sha256 once written, and no audit is re-run;
- the writer keeps no draft counts per reply, because of the frozen code.
