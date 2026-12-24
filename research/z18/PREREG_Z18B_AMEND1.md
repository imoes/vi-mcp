# PREREG Z18b, Amendment 1: the generator call (14.12.2026)

**Status: DRAFT, for the coordinator's check.** Written after 11:02:42Z (date -u). Nothing has been rerun.

## 1. What happened

- **Freeze:** commit 1b344e6e at 11:01:19Z.
- **11:01:26Z: step 2 (generate) ran once**, as frozen.
  - The generator exited 1 with 4 lines on stderr, and no `5hop_seed181214.json` was written.
  - The frozen wrapper still returned exit 0. `main()` did not turn the report's `"error"` into a failed exit.
  - Step 3 (items) then failed with FileNotFoundError on `generated.json` (traceback read only down to frames and the exception
    class), and step 4 (gate) failed on the missing items.
- **Nothing was generated, and no item exists.** The attempt directory holds the 10 copied generator files, `generate_report.json`
  (exit 1, `"error": "generator failed"`) and the logs. Of these I read only the report's fields `exit`, `error`, `stderr_lines`,
  `seed` and `started`, plus the frames of the items traceback. sha256:

  | file | sha256 |
  |---|---|
  | `generate_report.json` | 8e928a86… |
  | `logs/generate.stdout` | 7a6f0252… |
  | `logs/items.stderr` | 9e5f1859… |
  | `logs/gate.stderr` | 1f940511… |

  The attempt directory stays as it is, as the record.

## 2. Cause (checked, no generation)

- The wrapper ran the generator as `python -I …`. Isolated mode also drops the script's own directory from `sys.path`, so the
  generator's first line `from theory import *` fails.
- Check, 11:02Z, on the pinned generator copy, with `--help`, which stops before any item is made:
  - `-I` gives `ModuleNotFoundError: No module named 'theory'`;
  - `-E -s` prints the usage.
- The development run of 10:43:15Z had been started by hand without `-I`, so it did not show the problem.
- No test called `generate()` end to end; only its pin refusal was tested. That gap let it through.

## 3. Changes (code only; the design, seed, flags, thresholds and readings are unchanged)

1. `z18b_fresh.generate`: `-E -s` instead of `-I`. The `PYTHON*` environment variables and the user site are still ignored; the
   generator's own directory stays importable. The generator's stderr is saved as `generate.stderr` beside the report.
2. `z18b_fresh.main`: a report with `"error"` gives exit 1, so the step chain stops there.
3. Two new tests in `test_z18b.py`:
   - `test_generate_reproduces_the_dev_run` calls `generate()` itself with the development seed 7. The run has 600 trials, and its
     first 30 test examples must equal the disclosed 30-trial development run (`dev_seed7.json`, fae8eacc…). This tests the call
     end to end and also tests reproducibility.
   - `test_main_fails_on_a_failed_generation`.

**Determinism, checked before this amendment** (11:02Z, seed 7 only): three fresh runs of the generator with `-E -s` and 30
trials gave three times the sha256 of `dev_seed7.json` (fae8eacc…), which had been made without `-E -s`. Python's string-hash
randomisation does not reach the output.

**Tests:** 62 pass (60 frozen plus 2 new), with the same interpreter (Python 3.12.3 venv).

## 4. Rerun

- After the coordinator accepts this amendment: steps 2–4 run once more, **with the same seed 181214**, into a new directory
  (`main_a1`).
- The seed is unchanged on purpose. The failed attempt produced no item, so nothing about seed 181214 is known to anyone.
- The rest of PREREG_Z18B stands as frozen.
