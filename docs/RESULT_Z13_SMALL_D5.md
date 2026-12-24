# Result Z13 small D5: new contrasts → clean_v8, with the D2c read

**Outcome:** the D5 gate passes. The D2c read gives a union of **1 of 100** in-scope (Wilson 95 % 0.18–5.45 %). Both blind readers
marked the same single row and agreed on all 100. By D5.7 the dev run of the frozen prereg goes ahead on `clean_v8` instead of
`clean_v6`:
- PREREG_Z13_SMALL 4ba9c913, with §4, §5 and §9;
- AMEND_Z13_SMALL_1 0d443130.

Arms that need a GPU or a model download still need their own §9 approvals. The dev-run harness is not written yet (see the end).

- **Plan:** D5 in [DEVIATIONS_Z13_SMALL.md](DEVIATIONS_Z13_SMALL.md) (D5.1–D5.8), committed 3da3e48e before any call. The coordinator
  accepted it.
- **Code at 3da3e48e:** every stage of the run first checked these sha256 values and a clean worktree.

  | file | sha256 |
  |---|---|
  | `docs/DEVIATIONS_Z13_SMALL.md` | `0fec89fc…` |
  | `scripts/z13small_teacher_v3.py` | `aeebb1d0…` |
  | `scripts/z13small_teacher.py` | `365b4fac…` |
  | `scripts/z13small_filter.py` | `fc68a6fd…` |
  | `scripts/z13small_contrast_check_v2.py` | `9d25b80e…` |
  | `scripts/z13small_contrast_check.py` | `2316bb23…` |
  | `scripts/z13small_dupcheck.py` | `538d3722…` |

  The input `clean_v6/rows_clean.jsonl` was `686fa25c…`.
- **Model:** qwen4-35b-a3b on the research model server.
  - Every stage checked that the server lists the model id. It also recorded `build_info` b12977-1579b0254.
  - The coordinator re-checked the id before the grant.
  - Thinking was off and there was no token cap. Concurrency was 2, as frozen in D5.8.
- **Placement:** one process on the workstation, `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0`, nice 10,
  `OMP_NUM_THREADS=4`, system `python3` 3.14.4.
- **Approval:** the coordinator granted the window about 16:14Z – 20:00Z. Every stage finished by 17:31Z.

Times are `date -u`, 2026-12-22.

## Steps

| step | time (Z) | result | output sha256 |
|---|---|---|---|
| teacher v3 (contrast mode) | 16:14:21–16:33:01 | 202 calls, 0 failed, stop null. 200 of 200 families: 198 needed one call, 2 needed two. `below_min_keep` []. **999 contrasts.** Dropped in the teacher: surplus 583, brace 16, k_yes_no 12, no_letter 4, l_count_over_list 2. | `rows_contrasts.jsonl` da9e61e2…, `raw.jsonl` 3f583563…, `report.json` 5997bfd1… |
| merge → `rows_v5.jsonl` | 16:33:2x | 3,980 phrasings of v6 kept, 666 old contrasts left out, 999 new contrasts: 4,979 rows | `rows_v5.jsonl` f9941e50… |
| filter a–l (`--rules-kl --families-json`) → `clean_v7` | 16:33:2x | 4,979 in, **0 dropped**. The teacher had already applied the string rules and k/l. 200 of 200 planned families. | `rows_clean.jsonl` 1ba4b901…, `filter_report.json` 735da1d2… |
| labeller A2/B2 on the 999 contrasts | 16:33:27–17:26:16 | 1,998 calls, 0 failed, stop null | `labels.jsonl` 01dfc84b…, `run_report.json` 45a834c9… |
| apply → `clean_v8` | 17:26:2x | 999 contrasts, **170 dropped**. By prompt: A2 only 34, B2 only 59, both 77. By split: dev 52, train 118. `kinds_below_half` [], so no exit 7. **4,809 rows.** | `rows_clean.jsonl` 26eea225…, `contrast_report.json` 5fc72609… |
| §3.1 duplicate check on v8 | 17:26:38–17:26:43 | Normalised and raw: 0 duplicate rows, max similarity 0.75. Internal exact groups 0. Test-set shas are the same as for v5/v6. | `dupcheck_3_1.json` c48e455b… |
| the holder's fresh check (coordinator) | 17:28:23–17:28:26 | all 4,809 rows checked: 0 duplicates, max 0.7895 (the same maximum as the v5 check), 9 rows in [0.7, 0.8). The holder's report is private. | (holder) |
| D2c sample, seed 20261222 | 17:28:38 | population 829 contrasts (dev 268, train 561), quota train 68 / dev 32 | `sample.jsonl` 007e27c7…, blind file 8a33ce62… |
| D2c read | 17:29:5x / 17:30:59 | Coordinator first, then session-86, each blind. The shas were exchanged before either file was opened. **Union 1 of 100.** | coordinator 86c5cd21…, session-86 bcf78b9d… |

### clean_v8

| | phrasings | contrasts |
|---|---|---|
| train | 2,702 | 561 |
| dev | 1,278 | 268 |

Contrasts per family kind, after the labeller and before it: absent_unit 89/120, agree 102/120, count_containers 102/120,
count_guests 104/120, count_stopped 97/119, node_os 102/120, none 139/160, with_image 94/120.

### The D2c read

- Both readers marked row 4239 in-scope as absent_unit: "Which containers running on the host pve-96 do NOT have the nginx systemd
  unit enabled?"
  - It has the same form as row 1294 of D2b: containers of a Proxmox node read as its guests.
  - No fixed rule catches it. The labeller kept it under both prompts.
- 99 rows are none for both readers. The coordinator also flagged 8 rows as borderline (7 of them none). D5.1 has no borderline class,
  so the flag does not enter the union. It is reported as information.
- The union is 1 of 100, below 5, so the gate passes.

## Named limits

- **The interval.** The Wilson upper bound (5.45 %) is above 5 %. D5.7 fixes the rule on the count (< 5 of 100 passes), not on the
  interval. With n = 100 the read cannot exclude a true in-scope rate near 5 %.
- **The readers.** session-86 wrote the label guide D5.1 and the teacher and labeller prompts. The coordinator co-authored and
  approved D5.1. Neither reader is independent of the pipeline.
- **The server changed between D4 and D5.** The user decided this; it was done at 14:55:25Z, before the run.
  - Changed: 4 parallel slots × 262,144 tokens, KV cache not unified.
  - Unchanged: `build_info` and the model id.
  - The protocol pins only the id and records the build. This is a fact, not a deviation.
  - The teacher's calls carry seeds, but bit-identical reproduction is not claimed. Concurrency 2 already rules it out.
- **The labeller's rate dipped, cause unexplained.**
  - Rate: about 48 labels/min until about 16:54Z, about 17/min around 16:58–17:03Z, then about 40/min. Total 52 min 49 s, against
    52 min for 1,988 calls in D4.
  - The coordinator's look at the server log (10 min to 17:03:52Z) found only 7 requests from another client. Other load is
    therefore not established as the cause. The cause was not measured.
- **The interpreter.** The run used system `python3` 3.14.4. The interpreter of D4 was not recorded.

## What is missing: the dev-run harness

The prereg's dev run (§2 candidates and decision, §4 arms, §5 choice) has no code in the repository yet.
- Next: a harness, committed with tests on fake data before any dev row is scored. It then goes to the coordinator for review.
- The CPU arms (P+, E, R0) need the coordinator's slot.
- The X arms need the GPU approval under §9.
