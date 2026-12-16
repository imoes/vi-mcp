# Amendment 1 to PREREG_Z19: the production copy is the shared copy of 2026-12-16 11:04Z

**2026-12-16, after the freeze (0297a006), before the count query and before any outcome is read.** It amends
[PREREG_Z19_DRAFT.md](PREREG_Z19_DRAFT.md) (frozen; sha256 `03d3f024…`, marker `PREREG_Z19.FROZEN`). Nothing else changes: the
cutoff, the window, the count query (`scripts/z19_count.sql`, sha256 `025e2721…`), the estimators and the decision stay as frozen.

## What changes

§ Phase 0 says the read-only copy of the production database is "taken in the evening window". Z19 instead uses the read-only
copy that the coordinator took for Z7 the same day, and takes no copy of its own:

- File: `vi.db` in the shared copy directory `vi-prodcopy-20261216T110448Z` on the analysis host (local, never in a package).
- Size 5,977,260,032 bytes, sha256 `213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69`.
- Taken 2026-12-16 11:04:48–11:05:14Z with the SQLite backup API from the production file opened `mode=ro`, the same method as the
  2026-12-01 copy.
- Size and sha256 re-checked on the analysis host before this amendment was written.

## Why

- The analysis host's `/home` stood at 97 % (9.0 GB free) after the Z7 copy. A second copy of about 6 GB would have left under 3 GB.
- The user chose this option on 2026-12-16, relayed by the coordinator session. Before that the user's own yes in the executing
  session covered a read-only production copy and the count query.

## Why the result should not depend on it

- The evening window was a rule against production load during working hours. This copy was taken anyway, for Z7. Z19 adds no
  load to production.
- The analysis reads only actions with `ts` before the cutoff 2026-12-16T00:00:00Z. A copy taken after the cutoff is the frozen
  plan whatever the hour.
- **Named limit, the same for any copy after the cutoff:** rows of the window that production changed or archived between the
  cutoff and the copy are seen in their state at copy time. A copy from 11:04Z is closer to the cutoff (11 h 05 min) than an
  evening copy would have been, so this drift is no larger.

## How the copy is used

- Opened only with plain sqlite3: `file:…/vi.db?mode=ro&immutable=1`, or `sqlite3 -readonly`. Never `vi_mcp.memory.open_db` or
  `tools.call_tool`: the 0.67.0 name migration would write a full backup next to it.
- Its sha256 is checked before and after every Z19 run. A mismatch stops the run and is reported.
- It is shared with Z7. Neither strand deletes it alone. It is deleted after both are done, with a recorded `KEEP_SHA256`.
- Nothing from it leaves the analysis host except aggregates and hashes, as §8 says.
