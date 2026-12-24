# Z18c addendum 2: union repairs of the universal classes (EXPLORATORY, post-result, decides nothing)

Status: written **after** the Z18c result and the read-check, at the coordinator's request (2026-12-15). It changes neither the
frozen decision (§6) nor any count of `counts.json`. Its numbers are labelled exploratory wherever they are reported.

## Why

The read-check (RESULT_Z18C §3 b) found the frozen verb rule's grammatical number wrong on 5 of 16 sampled universal lines
(plurals with a lexical verb go to `univ-unmarked`; "If someone …, then they are …" goes to `univ-plural`). The RESULT draft's
"≤ 2 + 1 / 5 + 6" was **not a bound**: a union repair can recover items that neither single repair recovers, namely items with
broken lines in both classes, and such mixed items are the common case (283 of 333 W items on ProverQA-hard, 96 of 108 on FOLIO).

## What is counted

On R1.7 s3 of both benchmarks, over the same W items as `counts.json` (eligible, wrong before repair):
- **E1**: the repair of all not-`clean` lines in `univ-plural` ∪ `univ-unmarked`;
- **E2**: the repair of all not-`clean` lines in `univ-plural` ∪ `univ-singular` ∪ `univ-unmarked` (all universal sentences,
  robust to the number misassignment);
- both compared with the fact repair (104 and 15 in `counts.json`).

Consistency check, reported: the script recomputes W and the single-class recoveries (fact, univ-plural, univ-singular,
univ-unmarked) and they must equal `counts.json`; exit 1 otherwise.

## Code and run

`z18c_union.py` uses the frozen `z18c_breaks.py` unchanged. `test_z18c_union.py` (synthetic only) checks that a union recovers an
item no single class recovers, and that singular lines enter E2 only. Hashes in `PREREG_Z18C_ADD2.sha256`, from the same directory
as `PREREG_Z18C.sha256`. Run: `OMP_NUM_THREADS=4 systemd-run --user --scope -q -p MemoryMax=8G PY -I z18c_union.py DATA_DIR
DATA_DIR/z18c/out` → `z18c/out/union.json`. Outputs go to the coordinator first.
