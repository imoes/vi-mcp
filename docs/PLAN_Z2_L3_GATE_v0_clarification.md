# Z2 L3 gate: clarification on the launcher (before any V0 output)

This note is separate from the frozen plan. `docs/PLAN_Z2_L3_GATE.md` (sha256 5347ef1f…, frozen by the coordinating session on
commit 805ca077, checked 2026-12-31T15:02:53Z) is not changed.

## What the plan left open

Plan section 3 says V0 runs `--combine off --carry off` "with the stored argv".
- Every stored P run on blind_z2b and blind_z2h ran through `w2n_fix_launch.py` (sha256 0c07cfd5…). Sources:
  - `w2n_hard.py`, the worker argv;
  - `w2n_stage2.py`, its docstring;
  - the `.solve.json` written beside each result.
- That launcher installs the pinned research copy `notation_fixsolve.py` (sha256 cbfa5582…) as `clingo_object.notation`. The copy adds
  a deadline loop around clasp's timed wait. The launcher then loads a fixed binder file, `binder_g2_w2n_window.py`.
- Run directly, `binder_g2_w2n_l3.py` would use the plain notation module.
- So the stored argv cannot be used for L3 as it stands, and the plan did not name the launcher.

## The clarification

Decided by the coordinating session on 2026-12-31, after the question was asked at about 15:07Z and before any V0 job ran.
- V0 runs L3 through `w2n_l3_launch.py`, and so does the development run.
  - `w2n_l3_launch.py` is `w2n_fix_launch.py` with BINDER set to `binder_g2_w2n_l3.py`.
  - The diff, read by the coordinating session, touches only BINDER, the module label, the error text and the docstring.
  - From now on this launcher is part of the freeze.
- The 141 P completion jobs keep `w2n_fix_launch.py`. On the fresh set, L3 uses `w2n_l3_launch.py` and P uses `w2n_fix_launch.py`.
- Reason: "stored argv" was meant to make L3 run on the same solver module as the stored P runs. This launcher does that.

## Why it does not move the stored comparison

The coordinating session recounted the stored seed-0 P runs:

| Set | Runs | Solver calls | early_false | rewaits | timeouts | Binder sha256 |
|---|---|---|---|---|---|---|
| blind_z2b | 38 | 45,850 | 0 | 0 | 0 | b58b09c6… |
| blind_z2h | 53 | 57,301 | 0 | 0 | 0 | b58b09c6… |

On these runs the deadline loop never acted.

## V0 driver

`research/symbolic_regression/binder_g/w2n_l3_v0.py`. Paths come from the environment, and the task files are checked against their
sha256. The coordinating session reviewed the first version and fixed three points before the start.

1. **Pass rule.**
   - Each stop at the wall or by memory, and each job with no result file, gets one rerun, and the rerun's result counts.
   - V0 passes only if all 58 + 58 jobs end with a final ok, all 11 fields are equal, and there are 0 shadow violations.
   - A "stopped-twice" job has no final ok.
   - Jobs that stopped once are listed apart, as `first_stops`.
2. **No silent crash rerun.** Only the labels wall, memory and nofile are rerun. Any other exit is a crash. It stays, V0 has failed,
   and the case goes to the coordinating session.
3. **Process gate.** The count of heavy processes now matches only the interpreter's command line, `^[^ ]*python[0-9.]* …`, so the
   `timeout` and `/usr/bin/time` wrappers are not counted. Checked before the start: it counted 2 for the 2 running jobs; the old pattern
   gave 4.

The start record (`stamps.txt` in the V0 output directory) holds the full sha256 of:
- the driver, the launcher and the binder;
- `notation_fixsolve.py`;
- both task files.
