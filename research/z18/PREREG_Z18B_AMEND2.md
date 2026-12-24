# PREREG Z18b, Amendment 2: the label calls of the slot script (14.12.2026)

**Status: DRAFT, for the coordinator's check.** Written after the slot stopped (11:12:54Z, date -u on the GPU host's slot log).

## 1. What happened

The GPU slot was booked by the coordinator at 11:06Z (1 h, hard end 12:36Z). `z18b_slot.sh` (frozen, e3704dd0…) ran from 11:08:28Z.

| step | exit | seconds |
|---|---|---|
| pins (expected_z18b_slot.sha256, 24 files) and image id | ok | – |
| smoke_fol, smoke_label | 0, 0 | 7, 6 |
| fol_R1.7_s1, s2, s3 | 0, 0, 0 | 48, 48, 47 |
| fol_R0.6_s1, s2, s3 | 0, 0, 0 | 36, 35, 37 |
| **label_E1.7_s1** | **1** | **0** |

The slot script then stopped, as designed: a failed step stops the slot.

- The log of `label_E1.7_s1` (14 lines) is the usage text of `z18_infer.py`. It was raised as `SystemExit(__doc__)` before any model
  was loaded. No label output file exists.
- I read only that log's line count and its last 5 lines, which are usage text, plus the slot log's step lines and the list of file
  names in `out/`. I did not open any output.
- The six reader outputs (`fol_*.jsonl` with their `.meta.json` and `.done`) and the two smoke outputs stay on the host, unread.

## 2. Cause

- `z18_infer.py` (frozen Z18 code, 4ee1d65a…) accepts exactly one item file in label mode. Line 43:
  `mode == "label" and len(items) != 1` → `SystemExit(__doc__)`.
- The frozen `z18b_slot.sh` passed `$ITEMS`, which is three files, to every label call.
- The smoke step called label with one file, so it passed and could not show the problem.
- No test looked at the argument counts of the slot script's calls.

## 3. Change (code only; arms, adapters, items, settings, scoring and readings unchanged)

1. `z18b_slot.sh`: E1.7 is called once per condition, `for c in U W A`, as
   `z18_infer.py label BASE kits/E1.7_s$s/out/sft out/label_E1.7_s$s.jsonl items/items_pfresh$c.jsonl`.
   - All three calls write to the same output file. `z18_infer.py` appends to it (line 133, mode `"a"`) and skips keys already
     written, and the item ids differ by condition (`pfresh_{U,W,A}_…`).
   - So `z18b_score.py` still reads one `label_E1.7_s<seed>.jsonl` over U, W and A, as frozen.
   - `OUT.meta.json` is rewritten by every call, so after each call the script keeps a copy as `label_E1.7_s<seed>.<c>.meta.json`.
   - The step names become `label_E1.7_s<seed>_<c>`.
2. Three tests in `test_z18b.py`:
   - every label call of the slot script has exactly one item file, with `$ITEMS` expanded;
   - the main reader call has all three;
   - the label loop runs U, W and A.
   - Check: the frozen script gives label calls of 4 and 6 arguments, so it fails the first test; the amended script passes.
   - 65 tests pass in total.
3. `expected_z18b_slot.sha256` of the kit is rewritten for the new `z18b_slot.sh`. The other 23 files are unchanged.

## 4. Rerun within the booked slot (after acceptance)

- The same kit directory on the host. The amended script and the new pin file are copied in. Nothing in `out/` is removed or changed.
- The script skips every step that has a `.done` file: smoke and the six reader runs. They are not run again.
- It then runs only E1.7, seeds 1–3 × U, W, A, which is 9 calls.
  - **Schätzung:** about 20–60 s each, from the reader steps. That is well inside the hard end of 12:36Z.
- Outputs go to the coordinator unread, with their sha256, as before.
