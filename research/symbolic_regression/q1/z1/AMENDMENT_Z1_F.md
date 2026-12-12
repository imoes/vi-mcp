# AMENDMENT 1 to PREREG_Z1_F.md (11.12.2026, written after 20:11:50Z by date -u)

**Change (one line in fz1_slot2.sh):** `W=/data1/claude-wikt/z1fresh8` → `W=$HOME/z1fresh8`. Nothing else changes: R3R, A1, HF,
CK, pins, commands and bands are as frozen.

**Reason: a permission boundary, not a design change.** `/data1/claude-wikt` belongs to another account (drwxr-xr-x), so the
slot's kit directory cannot be created there. A login under that account was refused by the permission system and was not
worked around.
- The kit's inputs are unchanged and verified: `sha256sum -c expected_fz1_slot2.sha256`, 11 of 11 OK.
- The models are read from the same places: the HF cache is world-readable, A1's adapter is mode 666, and the R3r adapter is read
  inside the container as in z1_slot_7.sh.

**Release:** the coordinator's message of 11.12.2026 released exactly this line. Its own time stamp says "20:16Z", but it reached
this session before 20:11:50Z (date -u, the first command after it was received). So the stamp is not a measured time, and the
release time is recorded as "before 20:11:50Z".

PREREG_Z1_F.sha256: the line for fz1_slot2.sh is updated to the new sha256. No other line changes.
