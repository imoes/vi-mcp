# Z7R-S amendment 2 · Recovery of missing vector fingerprints

## Decision before sampling

On 2026-12-16 the user requested fingerprints for the public Q&A import. The
coordinator withdrew the unused prepare grant. The initial census and immutable
backup already existed. A read-only archive comparison had stopped at the first
text mismatch. No study assignment, question generation, model judgment, fit or
outcome was available. Preserve the original backup, manifest and census.
Freeze this amendment before creating the derivative or drawing any sources.

This supplements the provenance check in section 2 of `PREREG_Z7RS_DRAFT.md`
for **NULL** `vector.text_sha` only. It applies within the original active,
shared/internal knowledge scope with the stored embed model and dimension 1024.
Keep all non-NULL fingerprints, including stale ones, untouched. A stale
fingerprint still excludes the object.

## Archive evidence and acceptance rule

The original embedding job consumed UTF-8 JSON lines in order. It wrote one ID
and one float32 vector per input, in shards of 100,000 rows. The first shard
supplied the imported rows. The three release assets are fixed by SHA-256.

| Release | Asset | SHA-256 |
|---|---|---|
| se-embed-2026-11-19 | texts_all.jsonl.gz | e09fc01b74aa7b2d0c81e6d16b67d32181011402d47fe6209e7ce0d50cb65a8c |
| se-vectors-2026-11-19 | ids_000.txt | 8d69ef8f557fdb8934cfdf132506d96db555af04d843e9006e119dac3b0d49a4 |
| se-vectors-2026-11-19 | vectors_000.npy | e067f5e83072bade37d8625e21963ea24d3ffd3acadda1ed102110940d912cef |

Stop on an asset digest mismatch, malformed shard, duplicate shard ID or
disagreement between the ordered IDs and the corresponding original text rows.
For each candidate require all three conditions.

1. Its exact ID occurs in the verified shard.
2. SHA-256 of UTF-8 `object.text` equals SHA-256 of the original UTF-8 text
   at that ID. Do not normalize, trim or regenerate either string.
3. SHA-256 of the stored `vector.raw` bytes equals SHA-256 of the corresponding
   contiguous little-endian float32 row. Do not normalize or compare by cosine.

Count missing release IDs, text mismatches and vector mismatches separately.
Count both mismatches if both fail, and also report disjoint first reasons in
the order above. Failed candidates remain NULL and excluded. An exact match
proves correspondence to these archived inputs and outputs, subject to the
integrity of the releases and original embedding job.

## Derivative and review

Use a separate coordinator CPU slot, one process, one thread, 8 GiB, no model
calls. Run the following from the reviewed checkout with the private paths,
expected original manifest digest and resource controls supplied by the coordinator.

```sh
"$P" -B -m research.z7r.derive_fingerprints "$ORIGINAL_ROOT" "$ARCHIVE" "$NEW_DB" --manifest-sha "$ORIGINAL_MANIFEST_SHA"
```

The archive holds `texts/texts_all.jsonl.gz`, `vectors/ids_000.txt` and
`vectors/vectors_000.npy`. The output is a new file in an existing private
directory. Use the SQLite backup API from the verified original opened with
`mode=ro&immutable=1`. Only on the new database set the missing fingerprint of
each accepted row. Keep journal mode DELETE and leave no sidecars. The private
`fingerprints.json` beside the derivative records input/output digests, counts
and the SHA-256 of the accepted mapping. Hash each UTF-8 compact JSON array
`[id,text_sha,raw_sha]` with literal Unicode and a final LF, in binary ID order.

The coordinator independently checks all changes and matches against the
archives before issuing a new census, clearance list, manifest and prepare
grant. Include the derivative provenance and original manifest hash. The
eligible background and source assignment can change relative to the first
manifest. All other exclusions, the minimum of 1,800 unique sources, masking,
deduplication, sampling, scoring, timing, slots and decision rules stay fixed.
No change to the original database, production, reader or training driver.
