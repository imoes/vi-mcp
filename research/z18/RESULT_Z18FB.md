# Z18 step 2 RESULT (Z18FB): the inconsistency fallback beats the baseline on ProverQA medium — SUPPORTED

Status: **counted; recounted by the coordinator on 2026-12-21, finished at 09:28:34Z (`date -u`).** The coordinator
wrote its own script and reused only the frozen solver `z18_fol.decide`. The coordinator accepted this RESULT (b9dc74d7) after
09:31:13Z and asked for the comparator framing in §4 and §8, which was added afterwards.

The recount covers these numbers, and only these carry the label "recounted by the coordinator":
- the baseline per seed and its deciding seed;
- the V vocabulary line format, and the W item counts;
- W as scored, with its failure classes inconsistent, unparsed and writer_unparsed;
- for the fallback, per seed:
  - the items routed to the comparator, and how many of them the comparator gets right;
  - the fallback's correct count;
  - the fallback-only : baseline-only counts;
  - p;
  - the oracle upper bound;
- the deciding seed and the verdict row;
- the W-other control: correct, inconsistent, fallback, fallback-only : baseline-only, p, oracle, and its runaway and too_big
  counts;
- the gate's OOM rows.

- the gold label distribution of medium (True 147, False 154, Uncertain 199), and so the constant-answer reference of 199.

**My count only, not recounted:**
- the per-label table in §4;
- the comparison with the prereg's expectations in §5;
- the cost figures in §6.

All three are descriptive.

**Scope** (PREREG_Z18FB §1, repeated as promised there). This result confirms, on a **new difficulty level (ProverQA medium)**, a
routing rule that was **chosen post hoc on ProverQA-hard**:
- The rule: take W's answer, unless W's theory is inconsistent; then take the baseline's answer.
- It is **not** a replication on hard.
- **SUPPORTED says nothing about hard.** The step-1 hard numbers (197 / 186 / 152 against 156) stay exploratory.

Prereg: `PREREG_Z18FB.md`.
- Frozen in 982146b3, with a count correction in 41f1d89c, at sha256 ebfdfc50….
- **Amendment 1** (§12) followed in 854b3f2a, approved by the coordinator after the unseal and before any verdict data (§0).

## 0. Before the verdict: a scorer defect, the first gate output, amendment 1, and the timeline

- **The first gate run with the frozen scorer** (`z18fb_score.py` 04ae3685…) returned **NOT TESTABLE**.
  - Its reasons were "seed 1/2/3: vocab V output is partial".
  - Its output is kept as the record: `score/gate.json`, sha256 `f82088f46be0b0c70007f7c75ea2db4bf9909de2a548368f5552082f2d08b7a9`.
- **The cause is a defect in my scorer, not in the data.**
  - Each vocab V file has 500 rows. The gate counted 500 keys missing and 500 unexpected.
  - The medium item ids are integers (0..499), and the vocab rows carry the same integers as their keys.
  - `completeness` compared `str(key)` with a set of integer ids, so the two sets never met.
  - The same mismatch silenced the infrastructure-OOM check. `z18v_gate_a1.touched` derives the item id with `item_of`, which
    returns a string, and skipped every row. As a result `gate_infra_items` was 0 by construction.
  - My tests missed both, because their synthetic ids were strings ("m0").
  - The coordinator confirmed the defect independently. It read keys only: every vocab key is an integer, and
    `{str(key)} == {"0".."499"}` exactly.
- **Amendment 1** (`PREREG_Z18FB` §12, commit 854b3f2a):
  - **The fix.** One line in `gate()`: `testable = {str(i) for i in testable}`. Nothing else changed: no gate condition, no threshold,
    no `MAX_INFRA`, no verdict rule, no routing.
  - **Tests.** Every scorer test now runs with string ids and with integer ids. Before the fix, 9 integer-id variants failed; one of
    them was the infra boundary (5 → TESTABLE, 6 → NOT TESTABLE). After the fix, the scorer tests pass 37/37 and the Z18 suite
    337/337.
  - **Scorer hash:** 04ae3685… → `b959e5bb15f99d116a2b7f967a2338360870ee966a92e7ebfc36e8faadfb4d19`.
- **What I had seen before the amendment:** only the first gate's counts. That is:
  - row and key counts;
  - L\* = 37928;
  - the W item counts 493 / 498 / 497;
  - the OOM classes, which were 0 only as an artefact of the defect.

  I had seen no accuracy, no reader line and no verdict. `score` was not run before the approval.
- **The coordinator's reasons for approving:**
  - The fix is a type alignment, chosen before any verdict data.
  - It can only make the infrastructure check stricter, because the zeros were artefacts.
  - The recount also shows that TESTABLE does not hinge on the long/infra classification. Every vocab V OOM row ends as a runaway,
    and there are at most 2 per seed. Even if all were infrastructure, that is below `MAX_INFRA` = 5.
- **Who coordinated.** The coordinator changed between the slot and the unseal. The slot ran under the previous coordinator session. From 2026-12-21, a new coordinator session
  took over (status object of the coordination strand, 09:23Z), because the previous session had stopped working.
- **Timeline** (`date -u`; commit times are UTC committer dates):

  | time | event |
  |---|---|
  | 2026-12-19 19:47:20Z | slot start on the RTX 3070, pins ok |
  | 2026-12-20 14:51:15Z | ALL DONE, container exit 0 |
  | 2026-12-20 ~14:59Z | 29 output hashes recomputed independently and sent to the coordinator (previous session) |
  | 2026-12-21 09:22Z | unseal by the coordinator (new session), after its own `sha256sum -c`: 29/29 |
  | 2026-12-21 09:22:53Z | first gate, frozen scorer: NOT TESTABLE (defect) → `gate.json` f82088f4… |
  | 2026-12-21 09:24:57Z | output hash list committed (d35df108) |
  | 2026-12-21 09:25:14Z | amendment 1 proposed and committed, not run on slot data (854b3f2a) |
  | shortly before 09:26:43Z | coordinator's approval (see the correction below) |
  | 2026-12-21 09:26:43Z | gate, amended scorer: TESTABLE → `gate_a1.json` 64feb785… |
  | 2026-12-21 09:26:59Z | both gate hashes committed before score (f8fea0bc) |
  | 2026-12-21 09:27:03Z | score → `score_a1.json` 172a8c9c… |
  | 2026-12-21 09:27:19Z | score hash committed (170e0eea) |
  | 2026-12-21 09:28:34Z | coordinator's recount done: every number matches |

- **Correction of the approval time.** The coordinator's approval message said "~09:31Z". That was an unmeasured estimate, and it
  was wrong. The coordinator's own measured bracket puts the approval after its test run and before its next `date -u` reading
  of 09:26:51Z. My rerun began at 09:26:43Z, after the message had arrived. So the approval came before the rerun.

## 1. Verdict

**SUPPORTED** (prereg §5, row 4), with the label **stable over seeds**. Recounted by the coordinator.

The baseline is Z18 R1.7, frozen and pinned. It gets 193 / 195 / 199 of 500 right; its deciding run is seed 2, with 195.

| seed | W correct | W inconsistent (routed) | comparator right on routed | fallback correct | fallback-only : baseline-only | one-sided McNemar p | oracle upper bound |
|---|---|---|---|---|---|---|---|
| 1 | 270 | 42 | 13 | 283 | 115 : 27 | 1.97·10⁻¹⁴ | 310 |
| **2 (deciding)** | 251 | 54 | 21 | **272** | **103 : 26** | **2.43·10⁻¹²** | 298 |
| 3 | 240 | 63 | 23 | 263 | 98 : 30 | 6.45·10⁻¹⁰ | 293 |

- **Deciding seed.** It is the median of the fallback accuracies 283 / 272 / 263, which is seed 2.
- **Verdict row.** On seed 2, 272 against 195 is a gain of +77 items (+15.4 points). The test gives p = 2.427993892545966·10⁻¹² < 0.05,
  so row 4 holds: SUPPORTED.
- **Robustness.** Every seed beats 195 with p < 0.05, so the label is "stable over seeds".
- **W failures** besides inconsistent, s1 / s2 / s3:
  - unparsed: 18 / 12 / 18
  - writer_unparsed: 7 / 2 / 3. Here V's line does not parse; it counts as wrong and is never routed.
- **Arithmetic checks:**
  - W plus the comparator's right answers on routed items gives the fallback: 270 + 13 = 283, 251 + 21 = 272, 240 + 23 = 263.
  - Fallback minus 195 equals fallback-only minus baseline-only: 88 = 115 − 27, 77 = 103 − 26, 68 = 98 − 30.

## 2. Gate (amended scorer, `gate_a1.json`)

The gate passed with no reasons.
- All three baseline pins match.
- L\* = 37928, so the long threshold 0.9·L\* is 34135.2.
- `MAX_INFRA` = 5.

| seed | vocab V | W item file (items with an inventory) | W reader rows | infra items | vocab V long-OOM | runaway without OOM | W reader OOM classes |
|---|---|---|---|---|---|---|---|
| 1 | 500/500 | 493 | 5351/5351 | 0 | 2 | 0 | 0 |
| 2 | 500/500 | 498 | 5412/5412 | 0 | 1 | 0 | 0 |
| 3 | 500/500 | 497 | 5405/5405 | 0 | 2 | 0 | 0 |

- The vocab V OOM rows (2 / 1 / 2) are the same rows as the slot log's `oom_rows` 2 / 1 / 2.
- Each is a genuine runaway (`end` = runaway, at or above 0.9·L\*). Under the prereg it counts as wrong and never gates.

## 3. Control: W-other, the partner's vocabulary with the same fallback (never gated)

All three W-other files are complete: 5354 / 5415 / 5393 rows. All three are used.

| seed | W-other correct | inconsistent | fallback correct | fallback-only : baseline-only | p | oracle |
|---|---|---|---|---|---|---|
| 1 | 117 | 112 | 158 | 33 : 70 | 0.99992 | 228 |
| 2 | 143 | 104 | 181 | 55 : 69 | 0.911 | 250 |
| 3 | 134 | 133 | 176 | 55 : 74 | 0.961 | 250 |

- Other W-other failures, s1 / s2 / s3:
  - runaway: 2 / 3 / 8
  - too_big: 0 / 9 / 0
  - partner_unparsed: 7 / 2 / 3 (my count; not part of the recount)
- **With the partner item's vocabulary, the same routing stays below the baseline on every seed.** So the gain comes from the item's
  own vocabulary, not from the routing alone. This was prereg §6's question.

## 4. Answers by gold label (my count only, descriptive, post hoc)

The scorer's `by_gold_label` counts give how many items carry each gold label (summed over right and wrong in any arm): True 147,
False 154, Uncertain 199. **This gold distribution is recounted by the coordinator,** read independently from `gold_medium.jsonl`;
the per-label table below stays my count.

| arm (seed) | True right | False right | Uncertain right | total |
|---|---|---|---|---|
| baseline R1.7 s1 / s2 / s3 | 4 / 1 / 1 | 1 / 4 / 8 | 188 / 190 / 190 | 193 / 195 / 199 |
| W s1 / s2 / s3 | 55 / 51 / 45 | 57 / 48 / 49 | 158 / 152 / 146 | 270 / 251 / 240 |

- **The baseline answers almost only "Uncertain" correctly.** A constant answer "Uncertain" would score 199 of 500. That is the
  baseline's s3 count, and 4 more than its deciding run (195).
- **W gains on True and False and loses some Uncertain items**, each compared with the baseline of the same seed, s1 / s2 / s3:
  - True or False right: W 112 / 99 / 94, baseline 5 / 5 / 9;
  - Uncertain right: W 30 / 38 / 44 items fewer than the baseline.
- **This changes how the gain reads.** The frozen comparator is close to a majority-class answer, and its deciding run (195) is even
  below it (199). The fallback beats the constant answer too, 272 against 199, but that is descriptive and not the preregistered
  test (§8).
- The prereg named no constant-answer reference. This paragraph is added after the verdict and gates nothing.

## 5. Against the prereg's expectations (§7, Schätzung; my count)

| quantity | expected | measured | reading |
|---|---|---|---|
| routed share | 20–35 % | 8.4 / 10.8 / 12.6 % (42 / 54 / 63 of 500) | far fewer inconsistent theories than on hard (34–37 %) |
| fallback − 195 on the deciding seed | +10 to +40 | +77 | well above the range |
| W-other with fallback | near or below the comparator | below on every seed (158 / 181 / 176) | as expected |

- **Most of the gain is W itself, not the routing.**
  - On medium, W alone already gets 270 / 251 / 240 against 195.
  - The routing adds 13 / 21 / 23 items.
  - On hard, W alone lost to the baseline (Z18V: 135 against 156), and the routing carried the step-1 gain.
- So the tested rule holds on medium. But on medium it is mostly the vocabulary-conditioned reader that wins.
- **That W alone beats the baseline is descriptive here.** The prereg's test is the fallback against the baseline, not W against the
  baseline.

## 6. Cost (my count, slot log)

- **Slot:** RTX 3070, 2026-12-19T19:47:20Z to 2026-12-20T14:51:15Z, 68,633 s = 19.1 h. The prereg's estimate was 23–55 h.
- **Peak GPU memory:** 7839 MiB.

| step | s1 | s2 | s3 |
|---|---|---|---|
| L\* preflight | 4199 s | | |
| vocab V | 6483 s | 3512 s | 5718 s |
| W reader | 565 s | 561 s | 756 s |
| W-other reader | 11665 s | 9425 s | 25749 s |

- Batch OOM retries per file, s1 / s2 / s3:
  - vocab V: 11 / 7 / 8
  - W reader: 0 / 0 / 1
  - W-other: 16 / 14 / 39
- inv_Wother_s3 took 7.2 h, about 2.5 times its siblings, with the most retries. That is a cost of the control only.

## 7. Files and hashes

**Slot outputs.** These are the 29 files of `OUT_Z18FB.sha256` (d35df108).
- They were checked on the GPU host by me and by the coordinator.
- They were checked again after the copy to the research host: `sha256sum -c` gives 29/29.

**Score outputs** (`SCORE_Z18FB.sha256`, f8fea0bc and 170e0eea):

| file | sha256 | what |
|---|---|---|
| `score/gate.json` | f82088f46be0b0c70007f7c75ea2db4bf9909de2a548368f5552082f2d08b7a9 | frozen scorer, defect, the record |
| `score/gate_a1.json` | 64feb78503512ed6ebdea2b9087661ec7fa6a968ec3b81ef8f12ed5900c2a4d5 | amended scorer, TESTABLE |
| `score/score_a1.json` | 172a8c9cbfe686c8fad72cd639dbc8e712e3453b5020b74132ef6f9f84cae501 | amended scorer, SUPPORTED |

**Code:** branch z18 at 170e0eea, under `research/z18`.
- `z18fb_score.py`, amended: b959e5bb…
- `test_z18fb_score.py`, amended: 5f0c96f9…
- `z18fb_slot.py`: c05aac4e…
- `z18fb_data.py`: a5125d3a…

## 8. What this does not show, and what is next

- **Hard is not covered.** It says nothing about ProverQA-hard (scope above). Whether the rule holds on hard needs fresh hard items,
  or a hard split that has not been looked at.
- **Medium only.** It is one benchmark level with 500 items and one model recipe (Qwen3-1.7B LoRA for V and B).
- **The frozen comparator is below a constant answer.**
  - R1.7's deciding run (195) scores 4 items fewer than answering "Uncertain" to every item (199; gold distribution recounted by the
    coordinator).
  - So SUPPORTED is a verdict against the **preregistered comparator** only.
  - The stronger claim, that the fallback also beats a trivial baseline (272 against 199), holds as well. But it was **not the
    preregistered test**; it is descriptive.
  - A comparison against a stronger reader is open.
- **No mechanism is tested.** Why W's theories are so much less often inconsistent on medium than on hard (8–13 % against 34–37 %)
  is not tested here. Shorter chains and shorter V prompts are a **hypothesis**.
- **Next:** research on this result, per the standing rule, before any further prereg.

## 9. Post-hoc descriptive follow-up: constant answer and per-label recall (gates nothing; recounted by the coordinator)

**Recount.** The coordinator recounted every number of this section with its own code on 2026-12-21 and reported before 09:51:14Z that
every cell matches. Its code reused only `z18_fol.decide`; it read `labels.json` (sha256 455ddbce…) and the gold medium file. So the
numbers below carry the label "recounted by the coordinator". The section is still post hoc: it was chosen after the verdict and gates
nothing.

**How this was run.**
- Script `z18fb_labels.py` (sha256 c83033d5…), committed in b3ae0cba before it ran, at the coordinator's request.
- It reuses the frozen per-item functions of `z18fb_score.score`.
- Run at 2026-12-21T09:43:52Z under the research-host limits.
- Output `score/labels.json`, sha256 455ddbcec44eebbef2a9ecc5e9863945cc62bad7b9d1a4148e784eabed7529fe.
- **Note on the run.** The first attempt at 09:41:59Z found no data and stopped with FileNotFoundError: `~/Dev/data` was being moved to
  a new volume at that moment. It is now a link to the new place. The 29 output hashes and the three score hashes were checked again
  there (29/29; all three equal), and the run was repeated with the unchanged script.

**The constant answer "Uncertain"** scores 199 of 500.

| arm, seed | correct | True right / 147 | False right / 154 | Uncertain right / 199 | arm only : constant only | one-sided McNemar p (arm better) |
|---|---|---|---|---|---|---|
| baseline s1 | 193 | 4 | 1 | 188 | 5 : 11 | 0.962 |
| baseline s2 (comparator) | 195 | 1 | 4 | 190 | 5 : 9 | 0.91 |
| baseline s3 | 199 | 1 | 8 | 190 | 9 : 9 | 0.593 |
| W s1 | 270 | 55 | 57 | 158 | 112 : 41 | 4.1·10⁻⁹ |
| W s2 | 251 | 51 | 48 | 152 | 99 : 47 | 1.0·10⁻⁵ |
| W s3 | 240 | 45 | 49 | 146 | 94 : 53 | 4.5·10⁻⁴ |
| fallback s1 | 283 | 55 | 58 | 170 | 113 : 29 | 3.3·10⁻¹³ |
| **fallback s2 (deciding)** | **272** | 51 | 49 | 172 | **100 : 27** | **2.4·10⁻¹¹** |
| fallback s3 | 263 | 45 | 50 | 168 | 95 : 31 | 4.8·10⁻⁹ |
| W-other fallback s1 / s2 / s3 | 158 / 181 / 176 | 20 / 35 / 36 | 9 / 16 / 15 | 129 / 130 / 125 | 29:70 / 51:69 / 51:74 | 1.0 / 0.959 / 0.984 |

**Predicted labels, out of 500.**
- Baseline:
  - Uncertain 467 / 473 / 465
  - True 9 / 1 / 6
  - False 1 / 4 / 8
  - no answer 23 / 22 / 21
- W:
  - Uncertain 273 / 268 / 256
  - True 80 / 88 / 80
  - False 80 / 76 / 80
  - no answer 67 / 68 / 84

**Reading (descriptive, post hoc):**
- **The baseline is a near-constant "Uncertain" predictor.** It says Uncertain on 93–95 % of items. Against the constant answer itself it
  is not better on any seed (p ≥ 0.59).
- **W and the fallback beat the constant answer on every seed** (p ≤ 4.5·10⁻⁴ and ≤ 4.8·10⁻⁹). The preregistered verdict did not test
  this, and this test was chosen after the verdict.
- **The routing gains are almost all Uncertain items.**
  - Fallback minus W, per seed: +12 / +20 / +22 Uncertain, +1 / +1 / +1 False, 0 True.
  - Because the comparator answers Uncertain almost always, "route an inconsistent theory to the baseline" behaves on medium almost
    like "answer Uncertain when the theory is inconsistent".
  - Whether that simpler rule does as well is a **hypothesis**; it was not tested.
- W-other's fallback stays below the constant answer on every seed.
