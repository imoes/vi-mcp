# Z13 LV dev step: result (spent items, development only, never a gate)

Written 04.12.2026 after 22:01:50Z (date -u) by the Z13 strand (40). The design is in [DEV_Z13_LV.md](DEV_Z13_LV.md), sha 7a4b4f1a…,
and the runner is `scripts/z13_lv_dev.py`, sha 7ccb7bc3…, commit 2677e4b0. The items are Z13-4's 600, which are spent. Nothing here is
a result about fresh phrasing, and no number here is a gate.

## Run record

- **Window:** the coordinator opened it after B12 ended (21:33:14Z).
- **Model:** the same as arm L, `/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf` on `<shared endpoint>/qwen35b`.
- **Preflight:**
  - 21:35:36Z: `/props` model path and alias as above; `/slots` 4 slots, all idle.
  - Before the repeat at 21:55:14Z: the same.
- **Runs**, in this order and each into a new file:

  | run | start | end |
  |---|---|---|
  | LVb | 21:35:49Z | 21:38:59Z |
  | LVa | 21:38:59Z | 21:44:56Z |
  | LV | 21:44:56Z | 21:52:49Z |
  | LVa repeat | 21:55:21Z | 22:01:50Z |

- **Every run:**
  - rc 0; `model_changed` false; the tree was clean;
  - logic tree c7f0bfd5 (the same as arm L); kb 0dd7f508…;
  - every call had grammar on and finish `stop`; the slot wait cap was never reached;
  - no max_tokens / n_predict; thinking off.
- **Calls:**
  - LVb: 318 check calls.
  - LVa: 639 goal rounds (561 items × 1, 39 × 2).
  - LV: 636 goal rounds plus 334 check calls.
- **Runner artefact:** the background wrapper of the first three runs reported exit 1. Its last line, `[ $rc -ne 0 ] && exit $rc`,
  returns 1 when rc = 0. All three arms logged rc 0. This was not a run failure.
- **Scoring:** `scripts/z13_4_score.py`, the same script as for arm L.
  - Score files: [z13_lv/](z13_lv/). The endpoint field is redacted; the shas of the originals are in `z13_lv/SHA256SUMS`.
  - The coordinator recounted with its own classification, CP and Wilson: every count matched (21:54:41Z).

## Counts (600 items, 402 answerable)

| arm | exact | wrong goal | abstain | one-sided 95 % CP upper (wrong) | coverage | Wilson 95 % |
|---|---|---|---|---|---|---|
| L (Z13-4) | 231 | 87 | 282 | 0.1708 | 0.5746 | 0.526–0.622 |
| LVb | 213 | 40 | 347 | 0.0859 | 0.5299 | 0.481–0.578 |
| LVa | 247 | 82 | 271 | 0.1619 | 0.6144 | 0.566–0.661 |
| LV | 197 | 33 | 370 | 0.0729 | 0.4900 | 0.442–0.539 |
| LVa repeat | 249 | 82 | 269 | 0.1619 | 0.6194 | |

**Distance to the bar.** The 1 % CP bar at n = 600 allows at most 1 wrong goal. The best arm (LV) has 33.

## Repeat floor (LVa run twice, the same code, temperature 0)

**Changed goals between the runs:**
- **Final goals: 8 of 600 changed:** q086, q116, q124, q268, q293, q372, q534, q547.
- **First-round atoms: 12 changed.**
- **Pairwise final or pre-check goals:**

  | pair | differ |
  |---|---|
  | LVa vs repeat | 8 |
  | repeat vs LV's goal step | 9 |
  | LVa vs LV's goal step | 12 |

  14 items differ in at least one of the three.

**Counts:** the two LVa runs give the same wrong-goal count (82) and exact counts 247 vs 249.

**Reading:**
- Arm differences of about ±12 goals are within this floor and are not readable.
- The differences between L, LVb and LV (87, 40, 33) are well outside it.

**Cause (Hypothese, not measured):** server-side non-determinism, from batching or from other load on the shared endpoint. The code
was the same.

## Near-miss mapping (final goal type, 20 items per class; axis: the item's intended class)

| intended class | L | LVb | LVa | LV |
|---|---|---|---|---|
| near1 | count_guests 15, count_containers 1, none 4 | none 18, count_guests 1, count_containers 1 | count_guests 19, none 1 | none 20 |
| near2 | absent_unit 18, count_guests 1, none 1 | absent_unit 17, none 3 | absent_unit 20 | absent_unit 19, none 1 |
| near5 | count_containers 20 | count_containers 8, none 12 | count_containers 2, none 18 | count_containers 1, none 19 |
| near8 | none 15, with_image 2, node_os 2, count_containers 1 | none 19, count_containers 1 | none 17, with_image 2, absent_unit 1 | none 20 |

**Wrong goals on all near-miss items (n = 180):** L 60, LVb 28, LVa 48, LV 20. LVa's 48 include 3 near3 and 1 near7.

## Where coverage is lost

| intended class | exact of 60 | L | LVb | LVa | LV |
|---|---|---|---|---|---|
| agree | | 13 | 0 | 51 | 4 |
| count_containers | | 60 | 60 | 14 | 17 |

**Wrong goals on answerable items.** The axis is the **item's intended class**. The coordinator's recount uses the final goal type, so
its lists differ by design; the totals agree (8 / 27 / 8).

| arm | wrong goals on answerable items, by intended class |
|---|---|
| LVb | with_image 7, count_guests 1 |
| LVa | with_image 13, node_os 12, count_guests 1, count_stopped 1 |
| LV | with_image 7, count_guests 1 |

## Findings (all Hypothese on spent items; only fresh items could confirm them)

1. **The sentence step (LVa)** has two effects:
   - It closes near5 (20 → 2 wrong) and opens agree (13 → 51 exact).
   - It also turns near1 almost entirely into `count_guests` (19 of 20) and loses count_containers (60 → 14 exact; 46 become `none`).
     Both point at the wording of the `count_guests` and `count_containers` sentences.
2. **The check (LVb)** has two effects:
   - It removes most near1, near5 and near8 wrong goals.
   - It rejects every correct agree goal (13 → 0). This is the self-verification limit named in DEV_Z13_LV.md: the checker is the
     parser's own model. Following the coordinator's decision, the checker is **not tuned** on these items.
3. **near2 → absent_unit survives every arm (17–20 of 20).** I read all 20 items, not only 5, and the absent_unit sentence.
   - Every near2 question asks *positively*: "vms with … service", "… running …", "vms mit … dienst", "welche vms haben …".
   - The goal vocabulary has no "guests that have unit U" type. So `goal(none)` is the correct gold. **It is not a gold or class
     problem.**
   - The absent_unit sentence already marks the polarity in capitals: "that do NOT have the systemd unit {U}".
   - Even so, LVa writes it 20 of 20 times, and LVb's check answers `same` on 17 of the 20 L goals (`different` on 2, 1 had no goal to
     check).
   - So the error is the model's polarity on this one goal. A clearer sentence does not fix it, because the sentence is already clear.
   - Possible remedies, each untested and each a Hypothese:
     - a positive contrast sentence that maps to `none`;
     - a check that names the polarity.
   - Neither may be tuned on these items.

## Decision (coordinator, 21:54:41Z)

- **No confirmatory run:** neither Z13-5 nor Z13-6 now. A run on fresh items would fail the bar by design and use up a fresh set.
- **Z13 stays in development on the spent items.** Fresh items come only when a dev arm is within reach of the bar: wrong ≤ about 5 on
  the spent set, with coverage ≥ 0.45.
- **Then:** Z13-6 with a fresh set that includes near1, near2, near5 and near8.

## Files

- **Committed:**
  - `docs/z13_lv/SCORE_{LVb,LVa,LV,LVa_repeat1}.json`, with the endpoint redacted;
  - `docs/z13_lv/SHA256SUMS`, which also holds the shas of the unredacted originals and of the internal data files.
- **Internal, not committed:** `~/Dev/data/z13-lv/`, with the item outputs, logs, `preflight.txt` and `run.log`.
