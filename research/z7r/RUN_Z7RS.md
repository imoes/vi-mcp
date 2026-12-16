# Z7R-S private execution guide

Read the frozen protocol in `PREREG_Z7RS_DRAFT.md` and `PREREG_Z7RS.FROZEN` first.
The coordinator controls admission and independent review. This code has only synthetic test coverage.
No service, product configuration, cache, live database or deployment is part of the driver.

## Handoff before any sampling

1. The coordinator makes the post-freeze SQLite backup through the backup API, verifies it,
   closes it without sidecars and places it read-only at `$R/copy/vi.db`. Use a new private
   absolute directory outside the checkout, mode 0700, without symlinks. No production mounts.
   Provide `$R/cleared.txt`, UTF-8, one exact ID per line, no header or duplicates. Admit only
   records cleared for both models. Exclude evaluation archives, study and coordination objects,
   stored question sets and study instances before this handoff. Preserve every rule and count.
2. Keep the original freeze, the older feasibility estimate of 109,006, actual census, exclusion
   counts and model observations private. Write a new immutable `$R/input-manifest.json`.
   Use lowercase SHA-256 of exact file bytes for every file pin. Required fields follow.
   - `freeze_sha` hashes PREREG_Z7RS.FROZEN at commit `03f24de0`. Include `db_sha`, `clear_sha`,
     `census`, `exclusion_rules`, the implementation commit and the fit pins from section 5.
   - `code` maps each basename from the following command to its digest.
   - `teacher`, `rater`, `encoder` each contain `verified` (true), `api_id`, `weights`, `build`,
     `tokenizer`, `template_sha`, `props_sha`. Keep actual observations from /v1/models and /props,
     prompt hashes and build evidence. Record any encoder template inapplicability explicitly.
     The two chat models also require numeric `parameters` as frozen. Match the exact identifiers
     in teacher.TEACHER and blind_client.RATER. No substitution by alias. The coordinator verifies
     identity and transport before each slot. The driver checks required fields, pinned IDs,
     parameter counts and reported response identity when present. It cannot attest remote weights.
   - `teacher.url` ends in /v1/chat/completions. `encoder.url` ends in /v1/embeddings.
     Use verified HTTPS, no redirect, proxy, inline credentials or authentication headers.
     Confirm reachability and certificate trust separately before scheduling. Stop if incompatible.
     `encoder` also requires `dimension` 1024, `pooling` and `request_model` (actual request value
     or JSON null for omission). Verify stored model embed uses the same encoder and normalization.
     Only a one-element query list and the optional model field go to the encoder.

```sh
sha256sum research/z7r/{offline,blind_client,stages,run}.py vi_mcp/anonymize.py
```

3. Use the private launcher with one process, one outstanding request and MemoryMax at most 8 GiB.
   Assign a fresh slot for **each** row and resumption. Only 16:00–07:00 UTC outside production
   reservations, earliest 2026-12-16 16:00 UTC. Enforce slot end and drain externally too,
   especially for the isolated container. The client reserves 180 seconds before closing and
   conservatively ends at 06:00 UTC in March–October. Allow five minutes for a two-attempt call.
   Synthetic software tests under one minute are exempt.
4. For a private driver step, provide a new coordinator-controlled JSON file `$G` outside the
   checkout. Required fields are `stage` (table argument), `approved` (true), `start` and `until`
   (ISO 8601 UTC with offset), `manifest_sha` and `previous`. For prepare, previous equals
   manifest_sha. Subsequently use the SHA-256 printed on successful completion of the preceding
   driver step, also calculable from `$R/receipts/<stage>.json`. Keep detached hashes and
   independently enforced read permissions. A JSON flag alone cannot authorize an operator.
   The blind container receives no grant file.

## Commands and scheduling estimates

Run private steps from the pinned checkout inside the assigned resource limits.
Set R and G privately. Use a fresh grant for every command in the table.

```sh
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
P="$HOME/.cache/vi-audit-20261209/env/bin/python"
private_step() {
    "$P" -B -m research.z7r.run "$R" "$1" "$G"
}
fit_once() {
    "$P" -I -B -m pip freeze > "$R/packages.txt" && private_step train.fit
}
```

Estimates are planning assumptions for serial requests, before retries. Allow 2–10 s per generation,
1–6 s per TRAIN list, 2–15 s per blind list, 0.1–1 s per embedding. Re-estimate from the first
approved slot without generating extra cases. Add time for hashing the entire backup twice and
checking earlier receipts on each driver step. At 200 MiB/s each 10 GiB adds roughly 102 s for
the two backup reads. CPU estimates depend on storage and corpus size.

| Order | Command or coordinator task | Maximum input | Estimated time |
|---|---|---:|---:|
| 1 | Backup, census, manifest and identity review | one copy | 30–90 min |
| 2 | `private_step prepare` | full cleared list | 5–30 min |
| 3 | `private_step train.generate` | 750 | 25–125 min |
| 4 | `private_step train.embed` | 750 | 2–13 min |
| 5 | `private_step train.supervise` | 1,500 calls | 25–150 min |
| 6 | `fit_once` | 500 agreed cases | 1–10 min |
| 7 | `private_step dev.generate` | 150 | 5–25 min |
| 8 | `private_step dev.embed` | 100 | 1–2 min |
| 9 | `private_step dev.blind` | 100 × 5 full scans | 1–10 min |
| 10 | Isolated command below, DEV | 100 lists | 4–25 min |
| 11 | `private_step dev.join` | 100 | 1–5 min |
| 12 | Independent DEV recount, then `private_step dev.lock` | one lock | 10–30 min |
| 13 | `private_step test.generate` only with a positive lock | 900 | 30–150 min |
| 14 | `private_step test.embed` | 600 | 1–10 min |
| 15 | `private_step test.blind` | 600 × 2 full scans | 2–20 min |
| 16 | Isolated command below, TEST | 600 lists | 20–150 min |
| 17 | `private_step test.join` | 600 | 1–5 min |
| 18 | Independent TEST recount and review | one report | 15–45 min |

The fit pins include raw pip stdout with final newline, the resolved interpreter and the loaded
liblinear binary. The fit-start seal prevents any refit. A temporary Python return-event observer
captures only the fitted adapter coefficients from the frozen fit_direction call. The private
driver checks that they reproduce the exact direction. No language-model weights change.

## Isolated grading and review

The coordinator builds a separate image with Python and the pinned standalone blind_client.py.
Grant read-only access to the single phase file `blind/tasks.jsonl`, an empty writable directory
and network access only to the independently verified rater. No private root, key, seed, ranks,
other mounts or inherited model history. Record this boundary externally. Inside that image run

```sh
python3 -I -B blind_client.py "$TASKS" "$EMPTY_OUTPUT" "$RATER_HTTPS_CHAT_URL"
```

The client opens the input and creates grades.jsonl exclusively. It sends no ticket or hash
to the model. An opaque ticket and the hash of each task line including its newline bind replies.
Return the complete ordered grades.jsonl to the private phase's `blind/` directory and include
its `grades_sha` in the join grant. If every case is unrenderable the coordinator verifies the
empty task file and supplies an empty grade file without model traffic. Keep such cases unknown.

The join seals the returned rows before interpreting the private key. Preserve the grade lock,
private paired rows, all journals, decision and receipts. Recount independently from sealed inputs
without a second fit and record `recount.json` in each phase. For dev.lock supply `decision_sha`,
`recount_sha`, `recount_agrees` (true) and the independently verified numeric `alpha`. Zero stops
the study. Test results remain provisional until independent recount and review. Report agreement
on Qwen4-generated searches only. No claims about real search utility or tokens saved.

## Interruptions

Record the deviation and seal outstanding source indices or tickets before review. No automatic
transport retries. Only malformed responses and oversized blind lists get one identical retry.
Private network stages use exclusive intent and response files. Resume under a fresh reviewed grant
only after verifying the journal and outstanding inputs. A stranded intent, expired seal, partial
stage publication, changed input or ambiguous attempt requires a manual review before recovery.
Never erase an intent or rerun a completed fit. For interrupted isolated jobs preserve the original
output, verify the completed prefix by ticket and task digest, and hand off only proven unsent lines
in their original order under a new slot. Reassemble and verify the full ordered file privately.
Unresolved attempts block resumption. A failed minimum or zero direction ends the experiment.
No private artifacts, grants, package listings or service addresses belong in Git or VI.
