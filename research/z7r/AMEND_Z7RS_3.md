# Z7R-S amendment 3 · E-DL1 · replacement snapshot before sampling

On 2026-12-21 at 09:56:20 UTC the coordinator checked both study roots. Neither
had slots, receipts, interruptions, a design, pool or sources. No assignment,
generation, grading, fit or outcome was available. Stop for review on contrary
evidence. The original freeze, its correction and amendments 1 and 2 remain in
force except for the replacement of the study copy described here.

## Incident and choice of copy

On 2026-12-21, after relocation of the data directory, the original 16 December
backup was short. The derivative and several control files were empty. Separately,
the new parent symlink would fail the launcher's canonical path check and the
new volume would fail its device check. No driver ran. The coordinator revoked
the unused prepare slot and stopped the timers. Preserve surviving files, old
manifests, seals, hashes, census evidence and revocations separately. The original
manifest remains the record of the lost state. Mark absent or empty evidence
unavailable and retain its recorded digest where known. Never reconstruct a
historical manifest from current observations. Old grants cannot be reused.

The coordinator's journal review places damaged file modification times near
the end of an initial cross-filesystem move. A volume expansion, further moves,
an rsync with update mode and deletion of the source followed. A plausible
explanation is that a space shortage interrupted the first copy and update mode
skipped incomplete destinations with newer timestamps. No direct out-of-space
error or per-file rsync results establish this cause. After interruption, avoid
rsync update mode. Verify the complete inventory and source and destination
checksums before any source removal.

The user reported deletion of the source and no backup. The coordinator found
no recoverable historical chain on the study or production host. On 2026-12-21
the coordinator relayed the user's approval of a replacement read-only copy.
Receipt was recorded at 10:21:31 UTC. The once-only decision is **REPLACE**,
recorded before any new census or sampling. Later recovery of older files is
for audit only. Never choose between snapshots by yield or outcomes.

## Time and inference

Z7R-S section 2 uses one post-freeze state. It has no event-time TRAIN/TEST
boundary. T in the parked field draft is its future TEST start after DEV lock.
It stays unset here. Any earlier operational cutoff or the old capture time
T_old is historical context only. For the replacement, the cutoff is the
consistent database state captured by the first completed authorized SQLite
backup after the user's decision of 2026-12-21. Keep the copy sealed until this
amendment is frozen and checked. Only capture metadata, byte size and SHA-256
may be recorded before then. Record UTC start and completion. Stop for review
on failure or integrity mismatch. No automatic retry.
Do not infer an exact commit timestamp from wall time or file mtime.

Admit the revisions visible in that snapshot under the same rules, including
otherwise eligible objects added or changed since T_old. Deleted objects are
absent. A creation-time filter cannot recover prior edits, deletions, visibility
or vectors. No historical replay, mixing of snapshots, follow-up refresh or
selection by old feedback. Retain all exclusions, including evaluation archives,
stored questions, study and coordination records including E-DL1 and study
instances. No logs, old judgments or field data enter the experiment. Report the
change of population and potential shift in sources, background and difficulty.
Inference remains blinded synthetic Hit@4 agreement on this snapshot only.

## Pins and handoff

Carry forward and reverify the freeze and amendments, unchanged reviewed code
and prompts, archive digests, fit environment and solver, teacher, rater and
encoder identity requirements, dimension, pooling and normalization. Independently
re-observe actual weights, API IDs, parameter counts where applicable, builds,
tokenizers, templates, props, transport and encoder compatibility. Stop on
mismatch or uncertainty for a separate ruling. No silent substitution.

Only the coordinator may arrange the separately authorized read-only backup.
The production read must start after 16:00 UTC on 2026-12-21 or in a later
approved window, outside weekday production hours (08:00–17:00 local time).
Use the SQLite backup API with the live source opened read-only. Never run
migrations or change production. Transfer the closed standalone file to a fresh
0700 root on the study data volume and a second fresh 0700 root on the home
filesystem outside the relocated tree, both outside Git. Keep each copy at
0400. Require identical sizes and SHA-256 at all three locations, no sidecars
and an offline integrity check after unsealing and before census. Both target
filesystems are separate logical volumes on one physical disk. The second copy
protects against a repeat of the move failure. Disk failure can destroy both.
Regenerate the original census, clearance and manifest with a new lineage.
Repeat amendment 2 unchanged in a separate CPU slot on the verified copy,
including all three asset checks and exact ID, text and raw-vector matches for
NULL fingerprints only. Independently verify the full diff and accepted mapping.
Recompute the derivative digest, report, exclusions by reason, census, clearance
and manifest. Bind new seals to the new original, amendment and incident record.
No prepare slot until the coordinator verifies the repeated amendment 2 checks.

Recheck space and output bounds for the new census. Require a reviewed new
handoff, launcher pins, slot and receipt chain. No old timer, approval or
artifact authorizes execution. The 1,800 unique-source minimum, 750/150/900 split,
case floors, hashing, seed rules, masking, blinding, fit, alpha grid, stop rules,
decision thresholds, resource limits, scheduling and independent recount are
unchanged. A failed minimum stops the study. No alternate snapshot or resampling.
