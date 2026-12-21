# Z7R-S amendment 3a · E-DL1 · early capture of the sealed replacement

## Decision before opening the copy

Accept the first completed authorized SQLite backup after the user's
2026-12-21 decision as the sole replacement under amendment 3, lines 42–49.
The coordinator reports an explicit instruction to take the copy immediately.
The read took place during production hours, 10:22:45–10:22:54 UTC on
2026-12-21. This one capture supersedes the timing restriction in amendment 3,
lines 70–71. Record the nine seconds of production read activity as a deviation.
This exception does not extend to another read, census, derivation or study slot.

The capture preceded the 10:24:13 UTC freeze of amendment 3. This addendum is
retrospective for capture and prospective for use. The coordinator reports that
only metadata, file comparisons and hashes were inspected. No integrity check,
census, counts, source selection or outcomes were available for the decision.
Stop for review if that premise fails. The later planned capture is unnecessary.
No second snapshot, selection by yield or mixing of snapshots is permitted.

## Private identity and checks

Bind the exact database SHA-256, size and capture interval recorded in the
original private SEALED.txt by the SHA-256 of that file's exact bytes:

    b832c2b6db0eb0c0742a49546586c84175215de5f5e4dd5bad8f41da838848b4

Keep the record unchanged. Include both digests in the private manifest.
The coordinator reports equal sizes and hashes at staging and both destinations,
a byte comparison of the retained copies and a final staging hash check before
documented removal at 10:25:28 UTC. This satisfies the three-location comparison
at transfer. Both retained copies remain subject to amendment 3.

## Reading the snapshot

The coordinator used a single SQLite backup API call from a read-only source
opened with mode=ro. The separate stepped example with a query-only guard and
journal conversion was not used. The destination closed with header bytes
18 and 19 equal to 2 and 2 (WAL format). Neither the header nor the absence of
a WAL file proves completeness by itself. Acceptance relies on the completed
backup API operation, closed standalone output and the following checks.

Keep both originals sealed until independent coordinator verification of this
addendum and the private record. Before access, verify both retained sizes and
hashes against the record, permissions, canonical paths, absence of writers and
absence of -wal, -shm and -journal sidecars. Do not remove sidecars to pass.
Use the unchanged offline.snapshot reader on the fixed study copy with
mode=ro&immutable=1, never on a live file. Require PRAGMA integrity_check to
return exactly one row containing ok before census. Recheck the file digest
and absence of sidecars after closing. Stop on any mismatch or read failure.
Never checkpoint, convert or rewrite the originals. Only amendment 2's new
derivative uses journal_mode=DELETE and receives a separate digest.

The original freeze and all other amendment rules stand. This document grants
no execution slot. Independent review, a new census and manifest, the full
amendment 2 verification and new grants remain required.
