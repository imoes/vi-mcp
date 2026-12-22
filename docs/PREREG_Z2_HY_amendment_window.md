# PREREG_Z2_HY — amendment 1: the teacher's night window (dated 2026-12-03, before night 2; the prereg 4b82cb1e is unchanged)

- **Decision:** the user, 2026-12-03 at about 09:47Z, received through the coordinating session. Verbatim:
  "Das Zeitfenster ist aber von 18:00 - 8:00".
- **Reading:** German local time (CET = UTC+1). That is the coordinating session's reading, and it will be corrected if the user
  means UTC. So the window is **17:00Z–07:00Z**.
- **Change:** the teacher's request window changes from 23:00Z–05:30Z (PREREG §0 coordinator conditions, §4 operating rules) to
  17:00Z–07:00Z, from night 2 (start 2026-12-03 17:00Z) on.
- **How:** z2/teacher_z2.py takes the window as an argument (`--window`). Night 2 runs with `--window 17:00-07:00`. No frozen file
  changes; docs/PREREG_Z2_HY_files.sha256 is checked again before the start.
- **Unchanged:**
  - the code, K = 8, seeds 0–9 and the sampling seeds;
  - exactly 1 request in flight;
  - the /slots rule (wait 30 s while any slot is processing; unreadable counts as busy);
  - the plumbing gate, the model-identity log, the arms, measures, tests and decision (§3–§5).
- **Night 1** (2026-12-03 01:49:16Z–05:30:05Z) ran inside the old window and inside the new one. Its rows are kept as they are:
  T.jsonl at the end of night 1, sha256 49eb4c0dfcc6edf0d6dda20f6517f9941265b9f530341aff5757bc8a9a2d0f9d (791 rows; 204 of 400
  (task, seed) pairs).
- **Effect on the results:** none expected. The window decides when requests are sent, not what is sent. The served model is checked
  against night 1's model_path before the start. Hypothese: other clients' load on the shared endpoint differs by time of day, so latency and /slots waits
  may differ. These are reported descriptively, as for night 1.
