# Z18c PREREG addendum 1: the empty-repair consistency check stops on the deciding run

Status: frozen before step 0. Asked for by the coordinator in its check of freeze 74b9f6f0 (2026-12-15), which accepted the freeze
otherwise. Nothing has been counted and step 0 has not run.

## Change to §5 (consistency count)

The repair with L empty reproduces the step-0 result by construction; a mismatch is a code fault, not a property of the item.
Leaving such items out would silently select the population the verdict rests on. Therefore:

- **Deciding run (R1.7 s3), either benchmark:** any item whose empty repair does not give the frozen scorer's result → **stop**,
  as for step 0. The code processes R1.7 s3 of both benchmarks first, writes `stop.json` (benchmark, run, number of mismatches)
  and no counts, and exits 1.
- **The other five runs:** mismatches are counted (`none_inconsistent`) and reported. Those items leave that run's repair counts;
  they decide nothing.

## Record of the interpreter

`step0.json` records `sys.executable`, `sys.version` and `clingo.__version__` (the file lives in the data directory, not in the
repository).

## Code

Implemented in `z18c_breaks.py` (functions `count` and `step0`), with three new tests in `test_z18c.py`:
- a mismatch on the deciding run stops before anything is written;
- a mismatch on another run is counted and does not stop;
- step 0 records the interpreter.
49 tests pass. The new hashes are in `PREREG_Z18C.sha256`, which this addendum's commit re-pins.
