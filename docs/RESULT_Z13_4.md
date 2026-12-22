# RESULT Z13-4: offline gate for stage C (arm L on the 35B)

**Verdict: GATE FAIL** (decided: a = 402 answerable items ≥ 299). L's wrong goals: 87 of 600 = 14.5 %, one-sided 95 %
Clopper–Pearson upper bound **17.08 %** against the registered bar of 1 % (PREREG_Z13_4 §7).
**L's coverage beside it: 231 of 402 answerable = 57.5 %, Wilson 95 % 52.6–62.2 %.** Arm P: 0 of 402 (Wilson upper 0.95 %),
0 wrong goals (upper bound 0.50 %).

The outcome only informs. Switching stage C on stays a user decision (PREREG_Z13_4 §7, A1).

Written 04.12.2026 after 17:12:47Z (date -u) by the Z13 strand. Counts only: no question text, label or output is in this file;
they stay in the internal data directory.

## 1 Run (PREREG_Z13_4_A1, stage-2 part 3 and part 4)

- Arm L: 04.12.2026 17:00:01Z – 17:10:34Z (the runner's meta lines), one run, new output file, 600 of 600 items.
- Model at start and end: `/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf` on `<shared endpoint>/qwen35b`; `model_changed` false.
- Arm commit c7f0bfd5, tree clean; script and file shas equal the pins of part 3; kb 0dd7f508…; smoke false.
- Load record (scripts/z13_4_describe.py): exceptions 0 (network/HTTP 0), `finish` stop 600, grammar on in 600 rounds, 1 round per
  item, busy slots before every request 0, after 599 × 0 and 1 × 1; slot wait median 0.01 s, max 18.1 s (one wait over 1 s),
  cap never reached. Latency per item p50 0.66 s, p95 1.07 s; prompt tokens median 288, max 317.
- `technical_failure`: false. No rerun.
- Scoring: scripts/z13_4_score.py (sha f7f787f9…) run twice, outputs byte-identical (sha f9343be7…). Inputs: arm_L sha 9552493c…,
  arm_P sha 2a3c00b6…, gold 830a7ad2…, assignments eb20d786…, questions 0ed78e98…. The coordinator recounts.

## 2 Where the wrong goals are (descriptive)

| place | items | wrong goals |
|---|---|---|
| near miss, kind 1 (running guests on a node) | 20 | 16 |
| near miss, kind 2 (guests that *have* a unit) | 20 | 19 |
| near miss, kind 5 (list of containers on a host) | 20 | 20 |
| near miss, kind 8 (hosts running an image, no node) | 20 | 5 |
| near miss, kinds 3, 4, 6, 7, 9 | 100 | 0 |
| intended in-type, gold `goal(none)` | 18 | 5 (absent_unit 2, count_stopped 2, with_image 1) |
| answerable, wrong type or argument | 402 | 22 (with_image 19, count_guests 1, count_stopped 1, node_os 1) |
| **all** | **600** | **87** |

Entity-clustered bootstrap of the wrong-goal rate (472 clusters, 10,000 resamples, descriptive): 2.5–97.5 % 11.2–18.0 %,
one-sided 95 % 17.4 %.

End to end (`inventory_rules.answer` on the frozen kb for every non-none atom): 231 exact answers; 22 wrong on answerable items;
62 wrong answers on none-gold items; 3 named unknown-entity states on none-gold items.

## 3 Coverage of L (descriptive)

| type | answerable | exact | coverage | Wilson 95 % |
|---|---|---|---|---|
| absent_unit | 58 | 58 | 1.00 | 0.94–1.00 |
| count_containers | 60 | 60 | 1.00 | 0.94–1.00 |
| count_stopped | 58 | 56 | 0.97 | 0.88–0.99 |
| count_guests | 60 | 33 | 0.55 | 0.42–0.67 |
| agree | 60 | 13 | 0.22 | 0.13–0.34 |
| with_image | 55 | 9 | 0.16 | 0.09–0.28 |
| node_os | 51 | 2 | 0.04 | 0.01–0.13 |

By language: de 116 / 203 (0.57), en 115 / 199 (0.58). By writer: 0.53–0.64, all six intervals overlap.

## 4 Separate lines (named before the run)

- **D1, 22 items** (the copy_6gram drops of stage 2, kept in scoring): abstain 18, wrong 4, exact 0 (answerable 20).
- **In-type questions with gold `goal(none)`, 18 items:** abstain 13, wrong 5.
- **Near misses, 180 items:** wrong 60, abstain 120.
- **Image items without an offer, 111 items** (part 4; with_image 53, node_os 58; 97 answerable): wrong 21 (types: count_guests 10,
  with_image 9, node_os 1, absent_unit 1), abstain 88, exact 2.
- **Literalness:** P exact on 0 % of answerable items; every gold argument verbatim in the question on 76.4 %.

## 5 Reading (Hypothese, not part of the verdict)

- Most wrong goals (55 of 87) come from three near-miss kinds that differ from a registered type by one word of meaning
  (running vs stopped, has vs lacks, a list vs a count). The translator writes the nearest type instead of `goal(none)`. The grammar
  makes every such atom well-formed, and the type check over the kb accepts it, so neither layer can catch a wrong *type*.
- The 19 wrong with_image goals on answerable items and the 21 wrong goals among image items without an offer are consistent with
  part 4 (image names shortened, the full name not offered); Z13-5 tests a model-free alias for that part only.
- A fix of the type confusion would need its own pre-registration and new questions; this result is not re-scored with any change.

## 6 Limits

As named in PREREG_Z13_4 §9 and A1/A1.1: one draw of the 35B (its nondeterminism unmeasured); the class mix is chosen, not observed;
writers are models; a possible home advantage of the research prompt on the 35B; another evaluation on the same GPU (part 3), which
the load record shows did not occupy a slot before any request. The result is about the 35B only.

## 7 Corrections to the frozen Z13-4 records (named here; the frozen files stay unchanged)

1. **"27B" is an endpoint alias, not a size.** PREREG_Z13_4 (§5, §8, §9), A1 and stage-2 part 3 say "the 27B". That is the name
   of the endpoint alias. The model behind it (id qwen3.8-27b; weights file Qwen3.8-Flash-Next UD-IQ4_XS GGUF) has 176.9 B parameters
   in total by llama.cpp's n_params, read on 04.12.2026; no claim is made about the active parameters. Read "the 27B" in those files
   as "the model behind the endpoint alias 27B". That the same file served the alias on 27.–28.11.2026 (Z13-1, Z13-2, and the 10 %
   nondeterminism figure of §9) is a hypothesis; the file was read from the server on 29.11. and 03.–04.12.2026 only. Nothing in Z13-4 ran on that model.
2. **The parallel run during arm L was not on the 27B.** Stage-2 part 3 named as a load limit "a parallel run on the 27B". The
   coordinator reported afterwards that the other research run of the evening (started 17:00:36Z) used the production alias
   `/qwen4`; its server reported the weights file Qwen4-35B-A3B Q8_0 (props read 04.12.2026 17:15:51Z date -u). It is a separate
   server from the one arm L used, so the two do not batch each other's requests; whether they share a GPU was not checked. Arm L's
   own slots were idle before every request (§1). The limit stands with the corrected model name.
