# qread3 stage 5 (a): record of the Qwen4 writing window of 2026-12-13

Written 2026-12-13 after 18:23Z. Times are UTC from `date -u`. The local record is copied verbatim below. It contains no host names: the
server address was only ever in the environment (`QWEN4_BASE`). `<DATA>` stands for the local data directory.

## Outcome

**Stage 5 step (a) ends with "no kit under the frozen floors".** Writing stopped under
[Amendment 2](PREREG_qread3_stage5_AMEND2.md) (frozen in 023c6e06), and the server was released at 18:23:01Z.
- The floors stay as frozen in [the prereg](PREREG_qread3_stage5.md): 2,374 of 2,722 sentences with two or three facts (87.2 %) and 532 of
  2,722 with three (19.5 %).
- No kit was built and no audit was run. The Claude sample was not drawn.

| Writer | Rung | Decided | Kept | Failed | Yield |
|---|---|---|---|---|---|
| Q (one to three facts per sentence) | L10 | 1,000 | 550 | 450 | 55 % |
| | L20 (capped at 300, Amendment 1 item 1) | 300 | 52 | 248 | 17.3 % |
| | L40 (probe) | 60 | 0 | 60 | 0 % |
| Q3 ("two or three facts into most sentences") | L10 | 28 | 13 | 15 | 46 % |
| | L20 | 31 | 1 | 30 | 3.2 % |
| | L40 | 16 | 0 | 16 | 0 % |

The main fail reason at every rung is stage 2's code check "not every fact exactly once".

**The pool before the audit** (`pool_stop.json`, deduplicated). Counts are sentences with 1 / 2 / 3 facts.

| Arm | Sentences 1 / 2 / 3 facts | Two or three facts | Three facts | Floors hold |
|---|---|---|---|---|
| Tq | 1,657 / 4,055 / 475 | 73.2 % | 7.7 % | no |
| Tw | 2,142 / 8,155 / 1,840 | 82.4 % | 15.2 % | no |

**Why it stopped** (Amendment 2):
- **Composition.** The Q3 probe added +10 / +44 / +5 sentences: 83.1 % with two or three facts and 8.5 % with three. Both are below both floors.
  - Sampling uncertainty: the Clopper–Pearson 95 % interval for two or three facts is 71.0–91.6 %, so that floor is not excluded statistically. For three facts it is 2.8–18.7 %.
- **Throughput.** Even if every added sentence had two or three facts, Tq would need at least 6,776 more sentences. At the measured 152 deduplicated sentences per hour that is about 44.6 h, against about 26.5 h of booked windows.

## Limits to carry into any later RESULT

- **No L40 single-fact text, and no L40 multi-fact text, is in the training sources.** Any W5 L40 rung measures a reader that has seen no
  writer text at that length. This is a property of the sources, not a reason to change a rule (coordinator, 17:55:05Z).
- **L20 is thin:** 52 Q texts and 1 Q3 text.
- **The pool is counted before the audit.** An audit can only remove texts.
- **The temperature-0 audit is not reproducible across days** (see the record). No audit was run here.
- **`draft_n` is not kept** by the frozen writer.
- **A deviation from Amendment 2 item 2.2.** The calls in flight at the stop could not be counted from the writer's log, because the frozen
  writer logs no call starts. They are bounded by the parallelism: at most 3.

## Files (sha256)

```
a2393ec5ac6934fda7fe2a098b34dae7059dbf84480245bc7d588bbb2e09d349  <DATA>/qread3s5/q_set/worlds_train.jsonl   (1,360 decided Q worlds, frozen order)
7d65eb98475be961f4b23291b00fa80ca359db26cec1ee971d99afb75ac56ab2  <DATA>/qread3s5/run_q/replies_Q.jsonl   (3,344 replies)
ea4304450dcaf2f5e5bed8e98df28f30f9a23f7b0150302875c0a5c0c624724c  <DATA>/qread3s5/run_q/texts_Q.jsonl     (602)
8f5ec867cd1874c678e345f8a300b9d2f38b9a8625962f907187bb368a69fb1d  <DATA>/qread3s5/run_q/failed_Q.jsonl    (758)
879731bafb7b11b770b101c427163addf7de2ae513e22c0a935e75b46d74941a  <DATA>/qread3s5/run_q/replies_Q3.jsonl  (209 replies)
7618e0330435a09da9f827239bedd467b16b8523cdc971dac4e9bea311fe8adc  <DATA>/qread3s5/run_q/texts_Q3.jsonl    (14)
785a58db867260862ddeac9099c284d57a3e388a2c295a0e77abb510fa8d6b31  <DATA>/qread3s5/run_q/failed_Q3.jsonl   (61)
da2105886c972552413026fff5beed02766c43215526c965748e8ec4845b573d  <DATA>/qread3s5/run_q/pool_q_l40probe.json
bbbc0457741dfb56931cd1eefb957481e208aa69ee50daa5c2230799f0e3ec9d  <DATA>/qread3s5/run_q/pool_q3probe.json
54cf1990ee5c6bd3c142f11c9ff4f3e0bca4372a6f7a7705360ca0d015226b92  <DATA>/qread3s5/run_q/pool_stop.json
70b98026215a2db525e69a0ccada6710d3b1e76c26e20e13c0f06c4b16c246f6  <DATA>/qread3s5/run_q/unreach_decisive.json   (stop true, deciding)
a7b49a383d926ec15f544f4c0f7fad1fb78dce79b6ce23f875fd028ad88fefcc  <DATA>/qread3s5/run_q/unreach_stop.json       (stop true, not deciding)
```

## The local run record, verbatim

```
# qread3 stage 5 — Qwen4 writing record (local; host names stay out of the repo copy)

- Coordinator rules for this record (13.12., relayed): /props at start and end of every block; the audit at temperature 0 is not
  reproducible across days (Z17's finding: same build and model file, different temperature-0 outputs on 13.12 vs 06.12; hypothesis: MTP/draft
  setting changed 07.12); verdicts are fixed by sha256 once written; no audit is ever re-run to check a verdict.
- 12:54:10Z health ok, props_start.json 1bdb8747…, speculative.types none; one slot busy with a foreign task.
- 12:54:31–12:54:42Z real training draw = frozen dry2 bytes.
- Smoke 12:54:50–13:03:08Z, 4 parallel, 50 L10 worlds: 33 kept / 17 failed; replies_Q 04812832…, texts_Q 791e8445…, failed_Q c3c791c6…;
  props end 1bdb8747… (same).
- Coordinator OK 13:04:17Z for full Q, no limit, UNTIL 2026-12-14T06:30Z; report at L10→L20.
- 13:04:46Z a foreign task again busy in one slot (second sighting); no queue metric exposed (/metrics empty) → full Q runs with
  **3 parallel**, leaving the 4th slot to others (coordinator's rule).
- 2026-12-13T13:04:58Z full Q start; props_full_start.json 1bdb8747…
- Correction (coordinator 13:0xZ, insight:4f16e785): /props "speculative.types none" is only the per-request default; the server drafts
  (MTP) on every reply today. My smoke report's "the server currently reports no speculative decoding" was wrong as a statement about
  the server and is withdrawn.
- /slots: slots_start.json (12:54:10Z) 295e61c5…; slots_full_running.json (13:06:00Z, full Q already running) a61fa72f… — every slot
  "speculative": true. No /slots snapshot exactly at 13:04:58Z; the 13:06Z one stands in for the block start. /slots also at the block end.
- draft_n / draft_n_accepted are NOT kept: the frozen write_q_s5.py stores only id, attempt, utc, seed, reply, usage (completion/prompt/
  total tokens), wall_s. Not changed (frozen code).
- 2026-12-13T15:58:15Z full Q ended, exit 143
  props_full_end.json 1bdb87471e106d14
  slots_full_end.json 2026-12-13T15:58:18Z 39e67152ea355004 "speculative.types":"none,draft-mtp" 
- block q_l20to300: write Q train/prompts_Q.jsonl until 2026-12-14T06:30:00Z parallel 3 limit 1300
  start 2026-12-13T15:58:34Z health {"status":"ok"} props 1bdb87471e106d14 slots a1e388321b43221e "speculative.types":"none,draft-mtp" busy 1
- 2026-12-13T16:04:13Z Amendment 1 FROZEN 61e42c87 (sha file 1c452a85…); driver night_s5.sh 3171c094 (3ad61e2b…) started, LAST_UNTIL 2026-12-14T06:25:00Z (5 min before the hard end, so calls in flight and the end snapshot finish in the window)
- 2026-12-13T16:09:18Z booking (coordinator): Mon 2026-12-14 16:00–17:30Z Z17 MTP test; 17:30Z–2026-12-15T06:30Z qread3 Q3 continuation if Amendment 1 point 9 applies (same block rule)
- 2026-12-13T16:13:34Z booking change (coordinator): Z17's MTP slot on Mon released; qread3 has Mon 2026-12-14 16:00Z – 2026-12-15T06:30Z if Amendment 1 point 9 applies; tonight unchanged
  end exit 0
  end 2026-12-13T17:23:13Z health {"status":"ok"} props 1bdb87471e106d14 slots 1721de7a1cebf683 "speculative.types":"none,draft-mtp" busy 0
- 2026-12-13T17:23:30Z night: the Q block with LIMIT 1300 has ended; L20 decided: 300
- 2026-12-13T17:23:31Z night: pool after q_l20to300 exit 0 sha 4253618fc786ee2e Tq {'1': 1646, '2': 4003, '3': 469} 0.731 0.0767 Tw {'1': 2131, '2': 8103, '3': 1834} 0.8234 0.152 hold False
- block q_l40probe: write Q q_l40/prompts_Q.jsonl until 2026-12-14T06:25:00Z parallel 3 limit 60
  start 2026-12-13T17:23:31Z health {"status":"ok"} props 1bdb87471e106d14 slots 1721de7a1cebf683 "speculative.types":"none,draft-mtp"  busy 0
  end exit 0
  end 2026-12-13T17:54:15Z health {"status":"ok"} props 1bdb87471e106d14 slots fed4ada25905b616 "speculative.types":"none,draft-mtp"  busy 0
- 2026-12-13T17:54:16Z night: pool after q_l40probe exit 0 sha da2105886c972552 Tq {'1': 1646, '2': 4003, '3': 469} 0.731 0.0767 Tw {'1': 2131, '2': 8103, '3': 1834} 0.8234 0.152 hold False
- 2026-12-13T17:54:16Z night: L40 probe: kept 0 failed 60
- block q3probe: write Q3 train/prompts_Q3.jsonl until 2026-12-14T06:25:00Z parallel 3 limit 60
  start 2026-12-13T17:54:16Z health {"status":"ok"} props 1bdb87471e106d14 slots 9bf4e797d45b33c0 "speculative.types":"none,draft-mtp"  busy 1
- 2026-12-13T17:55:29Z coordinator counted the L40 probe (17:55:05Z): equal to my report; case (b) confirmed. LIMIT for the RESULT: the training data will have no L40 Q text and probably few or no L40 Q3 texts; name it as a limit for the W5 L40 rung (a property of the training sources, not a reason to change the rule). busy=1 at 17:54:16Z: staying at 3 parallel confirmed.
  end exit 0
  end 2026-12-13T18:17:33Z health {"status":"ok"} props 1bdb87471e106d14 slots c1d1d6592b34d81a "speculative.types":"none,draft-mtp"  busy 0
- 2026-12-13T18:17:33Z night: pool after q3probe exit 0 sha bbbc0457741dfb56 Tq {'1': 1656, '2': 4047, '3': 474} 0.7319 0.0767 Tw {'1': 2141, '2': 8147, '3': 1839} 0.8235 0.1516 hold False
- 2026-12-13T18:17:33Z night: case (b): L40 probe kept 0 of 60; cycle [Q3]
- block b1_q3: write Q3 train/prompts_Q3.jsonl until 2026-12-13T18:47:33Z parallel 3 limit none
  start 2026-12-13T18:17:33Z health {"status":"ok"} props 1bdb87471e106d14 slots c1d1d6592b34d81a "speculative.types":"none,draft-mtp"  busy 0
- 2026-12-13T18:18:18Z Q3 probe report sent: L10 11/20, L20 1/27, L40 0/13 kept; Q3 adds 76-83 % multi and ~8 % three-fact sentences, below both floors, so floors unreachable by Q3 at this composition (hypothesis from 12 kept worlds); asked the coordinator for A (run as frozen) / B (Amendment 2 early stop) / C (new Q3 prompt or checker); A runs meanwhile
- 2026-12-13T18:22:18Z Amendment 2 FROZEN 023c6e06 (AMEND2.md a748106d…, sha file 689c9472…); decisive unreach_s5.py pool_q_l40probe vs pool_q3probe: stop true (all four cells); stopping now: SIGTERM driver, then writer (killed, not finished)
  2026-12-13T18:22:29Z SIGTERM driver: pgrep -f also matched the launching wrapper shell 3619729 and my own tool shell (exit 144, VI erkenntnis:df5bc3e5); driver pid 3619732 is gone; the writer kill had not run
  2026-12-13T18:22:29Z SIGTERM writer pid 3948085
  end exit 143
  end 2026-12-13T18:22:29Z health {"status":"ok"} props 1bdb87471e106d14 slots a02742ae22031a74 "speculative.types":"none,draft-mtp"  busy 4
  release 2026-12-13T18:23:01Z health {"status":"ok"} props 1bdb87471e106d14 slots fe759e3e5672202b busy 0
- 2026-12-13T18:23:01Z stop done: no driver/block/writer process left (ps 18:22:32Z); b1_q3 decided 15 worlds (Q3 total 75 = 60 probe + 15), 45 replies in b1_q3; in-flight calls lost: at most 3 (parallel 3), not exactly countable because the frozen writer logs no call starts; pool_stop.json 54cf1990… unreach_stop.json a7b49a38… (stop true, inc 11/52/6, 84.1 % / 8.7 %, not deciding); unreach_decisive.json 70b98026… (stop true); server released to the coordinator
- 2026-12-13T18:23:31Z q_set built (Amendment 1 item 6, Amendment 2 item 4): q_set/worlds_train.jsonl = frozen lines of the 1,360 decided Q worlds (texts_Q 602 + failed_Q 758; L10 1000, L20 300, L40 60) in frozen order; line count check 1360 = 602 + 758 OK; sha256 a2393ec5ac6934fda7fe2a098b34dae7059dbf84480245bc7d588bbb2e09d349. The Claude sample is NOT drawn (no kit, no audit).
```
