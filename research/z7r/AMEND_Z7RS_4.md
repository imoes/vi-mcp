# Z7R-S amendment 4 · Named deviation: DEV and TEST start before the research window on 2026-12-23

Frozen by the coordinator on 2026-12-23 at about 10:47 UTC, before any DEV stage ran. No DEV or TEST output exists at
this point (`dev/`, `test/` and their receipts are absent in the derived root; checked by the runner's `clean`).

## Decision

The user decided directly in the coordinator session on 2026-12-23 at about 10:45 UTC. Asked whether to wait for the
frozen window at 16:00 UTC (recommended) or to start at once as a named deviation, they chose "Abweichung, sofort
starten". The question named the cost: the frozen timing rule is broken, the inference host carries load during its
weekday production hours, and the study loses evidentiary weight.

## What deviates

1. Timing. `PREREG_Z7RS_DRAFT.md` line 70 and `RUN_Z7RS.md` lines 40–41 allow runs only 16:00–07:00 UTC outside weekday
   production reservations. DEV and TEST stages may now also run in the interval **2026-12-23 10:45 UTC to 2026-12-23
   16:00 UTC**. That interval lies inside the inference host's weekday production hours (08:00–17:00 Europe/Berlin).
2. Mechanism. The frozen `research/z7r/blind_client.py` (sha e26015b0…) is not changed; `check_code` still passes on
   commit 59859dd9 and the input manifest (98ffa6ff…) and the TRAIN receipt chain stay valid. The new runner files
   replace the module attribute `blind_client.window` at runtime with a function that returns without error for times in
   the interval above and otherwise calls the frozen `window` unchanged. All callers reach the check through that
   attribute (`run.deadline`, `blind_client.post`, the runners' grant gate); no stage starts a subprocess.
   - DEV runner `dev7a.py`, TEST runner `test8a.py` (copies of the reviewed `dev7.py` / `test8.py` with this override).
   - Grader container entry `amend4_entry.py`: imports the frozen client from the image, installs the same override and
     then performs exactly the client's own `__main__` steps.
3. Grant flag. The flag `outside_reservations` would be false for a slot in the interval. It is replaced by
   `amend4_user_decision`, and every grant carries `amend_sha`, the sha256 of this file.

## What does not change

Data, inputs, code bytes, roles (teacher, encoder, rater Qwen3.6-35B-A3B), prompts, the DEV decision rule, alpha grid, analysis
and recount; one process, one outstanding request at a time, one thread per BLAS library, MemoryMax 8 GiB, swap 0;
grants per stage; the drain rule and the 07:00 UTC end of the window from 16:00 UTC on; no rerun of a completed item.
An interruption is recorded as a further named deviation and resumes only with a new slot after review.

## Effect on interpretation

The deviation concerns when requests are sent, not which cases, which model or which rule decides. It is reported as a
named deviation in every result. A reader who holds the timing rule as part of the design may discount DEV and TEST
accordingly. Load effects on the inference host are possible (latency, timeouts); a request that fails follows the frozen
error handling and is never silently retried.

## Afterwards

This file is committed to the repository as `research/z7r/AMEND_Z7RS_4.md` after the study (a commit before the run
would change the pinned checkout).

## Repository copy

The frozen private file has sha256 f2e7360467aa23a3cbefea421943845eb68cada7e506412c54817d836da5c28f (the value every DEV grant
pins as `amend_sha`). This repository copy differs from it in two places only: in "What does not change" the rater's service alias
is replaced by its model name, because service names stay out of Git, and this section is added.
