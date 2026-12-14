# qread3 stage 5, Amendment 2: stop on unreachable floors (FROZEN)

**FROZEN 2026-12-13 (time in the freeze commit, from `date -u`).** Pins: `PREREG_qread3_stage5_AMEND2.sha256`.

History:
- Draft 2f8b75e7 (sha256 `2b41cd3a…`).
- At 18:20:43Z the coordinator checked the draft, reran `unreach_s5.py` on both pools (stop True), and approved it with one addition: the
  sampling uncertainty of the increment, with throughput as the second, decisive ground. That addition is below.
- Until the freeze, the night driver ran as Amendment 1 froze it.

**Status.** It amends `PREREG_qread3_stage5.md` (frozen in 813e12e5, pins `PREREG_qread3_stage5.sha256` 1038018d…). It also amends
`PREREG_qread3_stage5_AMEND1.md` (frozen in 61e42c87, pins `PREREG_qread3_stage5_AMEND1.sha256` 1c452a85…).
- It is drafted on the coordinator's decision of 2026-12-13 at 18:18:32Z ("option (B), Amendment 2. (A) keeps running until it is frozen").
- It uses only writer and pool data: Q and Q3 texts and their counts. No test data has been looked at, and no model has been trained.

## What is already known (data before this amendment)

All counts come from the files below. The coordinator recounted them at 17:55:05Z (L40 probe) and at 18:18:32Z (Q3 probe) and found them equal.

**Pool files:**
- `run_q/pool_q_l40probe.json`, sha256 `da2105886c972552413026fff5beed02766c43215526c965748e8ec4845b573d`. This is the pool right before the Q3 probe.
- `run_q/pool_q3probe.json`, sha256 `bbbc0457741dfb56931cd1eefb957481e208aa69ee50daa5c2230799f0e3ec9d`. This is the pool right after the Q3 probe.

**The two probes of Amendment 1 (3 parallel):**

| Probe | Time (UTC) | Rung | Decided | Kept | Failed | Yield |
|---|---|---|---|---|---|---|
| L40 (Q) | 17:23:31–17:54:15 | L40 | 60 | 0 | 60 | 0 % |
| Q3 | 17:54:16–18:17:33 | L10 | 20 | 11 | 9 | 55 % |
| | | L20 | 27 | 1 | 26 | 3.7 % |
| | | L40 | 13 | 0 | 13 | 0 % |

**Fail reasons at the last attempt.** These are stage 2's code checks.
- L40 probe: 54 of 60 "not every fact exactly once".
- Q3 probe: 40 of 48 "not every fact exactly once".

**Q in total.**
- L10: 550 kept, 450 failed.
- L20: 52 kept, 248 failed; this rung stopped at 300 decided, by Amendment 1 item 1.
- L40: 0 kept, 60 failed.
- That makes 1,360 decided Q worlds.

**The pool (deduplicated, pre-audit), counted by `pool_s5.py`.**

Counts are sentences with 1 / 2 / 3 facts. The floors are 87.2 % for two or three facts (2,374 of 2,722) and 19.5 % for three facts (532 of 2,722).

| Arm | Before the Q3 probe | After the Q3 probe | Two or three facts after | Three facts after |
|---|---|---|---|---|
| Tq | 1,646 / 4,003 / 469 | 1,656 / 4,047 / 474 | 73.19 % | 7.67 % |
| Tw | 2,131 / 8,103 / 1,834 | 2,141 / 8,147 / 1,839 | 82.35 % | 15.16 % |

**The bound.**
- The Q3 probe's deduplicated increment is +10 / +44 / +5 = 59 sentences in both arms: 83.05 % with two or three facts and 8.47 % with three.
- A pooled share is a weighted average of the old pool and the increment. So, whatever amount is added, it can only move toward the increment's share and never past it.
- Both increment shares are below both floors. Both pool shares also miss both floors.
- Therefore no amount of Q3 writing with this composition reaches either floor, in either arm, tonight or in a later window.
- Throughput points the same way. About 6 three-fact sentences came per 23 minutes, which projects to about 190 by 06:25Z. Tq alone needs at least 1,897 (Amendment 1, estimate section).
- A likely cause (hypothesis, not tested): the frozen Q3 prompt asks only "Put two or three of the facts into most sentences" (`s5_common.Q3_LINE`). The check admits one to three facts per sentence. Qwen4 writes mostly two-fact sentences, and almost only L10 worlds pass.

`unreach_s5.py pool_q_l40probe.json pool_q3probe.json` (below) gives `"stop": true`, with every floor unreachable in both arms.

**Sampling uncertainty of the increment, and the second ground (added on the coordinator's check).**
- The increment is only 59 deduplicated sentences from 12 kept worlds.
- Clopper–Pearson 95 % intervals (two-sided, from `scipy.stats.beta`), computed by the coordinator and recomputed here:
  - two or three facts, 49 of 59: 71.0 %–91.6 %. The upper end is **above** the 87.2 % floor, so statistically this floor is not excluded.
  - three facts, 5 of 59: 2.8 %–18.7 %. The upper end is just below the 19.5 % floor.
- Sentences cluster within worlds, so the true intervals are wider still. The bound above therefore holds at the *measured* composition.
  It is not a proof of impossibility for the writer's true composition.
- **The second, decisive ground is throughput.** The numbers come from the current Tq pool (6,177 sentences, 4,521 with two or three facts,
  474 with three) and the probe's measured rate. The probe wrote 59 deduplicated sentences in 23 min 17 s (17:54:16–18:17:33Z), about
  152 sentences per hour.
  - **Most optimistic case.** Suppose every added sentence had two or three facts. Lifting Tq to 87.2 % would still take at least 6,776 added
    sentences, about 44.6 h at the measured rate. Within those, at least 2,058 would have to carry three facts.
  - **At the measured three-fact rate.** The rate is 5 deduplicated three-fact sentences per 23 min 17 s, about 12.9 per hour. At that rate
    the 2,058 take about 160 h.
  - **The coordinator's figure.** Using source rows and Amendment 1's 1,897, the coordinator gave about 6 per 23 min and about 121 h. That
    figure is of the same order, and its conclusion is the same.
  - **Time available.** Tonight's window ends at 06:25Z, about 12 h after this freeze, and the Monday window is 14.5 h. Together that is
    about 26.5 h, below even the most optimistic case.
- The stop therefore rests on two grounds:
  - the floors are **unreachable at the measured composition**;
  - they are **infeasible at any plausible composition within the available windows**.
- Both grounds are fixed here, before any training and without test data.

## The changes

1. **The stop rule.** Writing ends when the unreachability test holds. It is evaluated once, on the probe data.
   - The program is `qread3s5/unreach_s5.py POOL_BEFORE POOL_NOW`, pinned below.
   - For each arm, the increment is POOL_NOW's deduplicated counts by facts minus POOL_BEFORE's, as `pool_s5.py` computes them.
   - A floor is unreachable in an arm when the current pool misses it and the increment's share is below it. The comparison uses integers.
   - An arm is unreachable when at least one floor it misses is unreachable. The stop holds when both arms are unreachable.
   - The program refuses when an increment is empty or negative in total.
   - **The decisive evaluation:** POOL_BEFORE = `pool_q_l40probe.json` and POOL_NOW = `pool_q3probe.json` (shas above). Its result is
     `"stop": true`. That output is copied into the run record at the freeze.
   - Pools of later blocks (b1_q3, and b2_q3 if it starts before the stop) are counted and recorded. They do not decide.
2. **The stop itself.** After the freeze commit, in this order. In-flight calls are **killed, not finished**, so the server is free at once.
   1. Send SIGTERM to the driver `night_s5.sh` by its PID, so it starts no new block.
   2. Send SIGTERM to the running `write_q_s5.py` by its PID. Its exit is 143, as in the earlier stop of 15:58Z.
      - Rows of calls already answered stay in `replies_Q3`, `texts_Q3` and `failed_Q3`.
      - Calls in flight are lost. That is at most 3, and they are counted from the writer's last log lines.
   3. The running `block_s5.sh` then writes its own `end exit 143` line and its end snapshot (/health, /props, /slots).
   4. Check that no writer, block or driver process is left.
   5. Count a last pool (`pool_stop.json`) and run `unreach_s5.py` on it against `pool_q_l40probe.json`. Both are recorded; they do not decide.
   6. Tell the coordinator that the server is released, with the time from `date -u`.
3. **The consequences, fixed.**
   - Q3 writing ends.
   - Stage 5 step (a) ends with **"no kit under the frozen floors"**: `build_kit_s5.py` is not run.
   - The floors are **not** lowered (Amendment 1 item 9).
   - The Monday window booked for qread3 (2026-12-14 16:00Z – 2026-12-15 06:30Z) is released.
4. **Amendment 1 item 6 still runs.**
   - `q_set/worlds_train.jsonl` holds the frozen lines of the 1,360 decided Q worlds, in frozen order. Its line count must equal kept + failed in Q, and its sha256 goes into the record. This keeps the record complete.
   - **The Claude sample is not drawn**, and its command is not logged. Without a kit no audit follows, so the sample would serve nothing.
   - The run record goes into the repository as `docs/RECORD_qread3_stage5_q.md`, without host names. It also names this limit for any later W5 L40 rung: the training sources hold no L40 Q text and almost no L40 Q3 text.
5. **What comes next is not decided here.** The user decides at the Monday 09:00 sheet. Each option below is a new step with its own prereg.
   - **(C) Writer prompt or checker that demands the target mix.** For example, every sentence states two or three facts, and a set share of the sentences states three.
     - Cost: a small code change, a new freeze, a 60-world probe (about 25 minutes) and then writing nights.
     - Risk: "exactly once" already causes 83–90 % of the failures. A stricter mix will likely lower the yield further, so the pool stays at L10 with few worlds per night.
   - **A mechanical joiner by code** (the project rule "Code statt KI"). It joins checked one- and two-fact sentences of the same world into two- and three-fact sentences with fixed connectives, until the target shares hold exactly.
     - Cost: a few hours of code and tests, CPU only, no LLM server.
     - Risk: the joined sentences are templated. The reader may learn the joiner's patterns instead of reading, so a control against the test texts is needed. It also changes what the training source is: it is no longer "written by Qwen4".
   - **End the strand at stage 5 (a).**
     - Cost: none. It frees the 3060 and the LLM nights.
     - Risk: the stage 5 question stays open. Stages 2–4 stand as reported, and the RESULT states "floors unreachable with the frozen writer".

## Pins

`PREREG_qread3_stage5_AMEND2.sha256` will hold, at the freeze:
- this file;
- `qread3s5/unreach_s5.py`, sha256 `6a74a343bdaf12d675b79fc4d12646866d7ae97bacd61d168b8012b0e91b211d`;
- `<DATA>/qread3s5/run_q/pool_q_l40probe.json`, sha256 `da2105886c972552…`;
- `<DATA>/qread3s5/run_q/pool_q3probe.json`, sha256 `bbbc0457741dfb56…`.
