# Result Z13 small D4: contrast check on clean_v5 → clean_v6, with the D2b read

**Outcome:** v6 has 4,646 rows. 328 of 994 contrasts were dropped. Every family kind kept more than half of its contrasts, and the
§3.1 duplicate check is clean.

The D2b read passes under the coordinator's adjudication: 2 of 100 in-scope. session-86's own blind reading gives 5, which would
stop. The frozen stop rule does not say which reading counts. **No dev run starts on v6 until the user has answered** (coordinator
decision, 2026-12-16).

**Addendum 2026-12-22: the user chose the strict reading, so the stop holds and there is no dev run on v6.** See
[the addendum at the end](#addendum-2026-12-22-the-users-decision-on-the-d2b-stop).

- **Plan:** D4 in [DEVIATIONS_Z13_SMALL.md](DEVIATIONS_Z13_SMALL.md) and [D4_DRAFT_Z13_SMALL.md](D4_DRAFT_Z13_SMALL.md), committed
  db650603 before any call. Further documents:
  - [AMEND_Z13_SMALL_1](AMEND_Z13_SMALL_1.md), frozen 0d443130;
  - D2 in DEVIATIONS §D2, for the D2b label scheme and stop.
- **Code, unchanged since db650603:**
  - `scripts/z13small_contrast_check.py`, sha256 `2316bb23…`, `CONCURRENCY = 2`;
  - `scripts/z13small_dupcheck.py`, at 7ca8b374, sha256 `538d3722…`;
  - `scripts/z13small_filter.py`, sha256 `b6905727…`.
- **Labeller:** qwen4-35b-a3b on the research model server, `--expect qwen4-35b-a3b`, build b12977-1579b0254. Each step's report
  checked the pin. Temperature 0, thinking off, no token cap, JSON-schema label.
- **Placement:** one process on the workstation, `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0`, `OMP_NUM_THREADS=4`,
  in the weekday research window. The hard end was 2026-12-17T06:45:00Z; everything finished by 17:05Z.
- **Approval:** the coordinator approved every step. Each step after the gate waited for its recount of the previous step's
  shas. Every recount agreed.

Times are `date -u`, 2026-12-16.

## Steps

| step | time (Z) | result | output sha256 |
|---|---|---|---|
| a. gate on `d2/labels_v2.jsonl` (9c43ab51…) | 16:04:36–16:08:53 | 200 calls, 0 failed. clear: A 5, B 6, union **6 of 6**. borderline: union 6 of 7. none rows dropped: A 7, B 11, union **14 of 87**. Decision **go**. | `gate_report.json` 01bb9531…, `labels.jsonl` 708ab3ee… |
| b. run on `clean_v5/rows_clean.jsonl` (f5060a77…) | 16:09:10–17:01:21 | 994 contrasts, 1,988 calls, 0 failed, 0 second attempts, stop null | `run/labels.jsonl` d7104aa6…, `run_report.json` 1c503876… |
| c. apply → `clean_v6` | 17:02:22 | 4,974 rows in, 328 dropped, 4,646 out. `kinds_below_half` [], so no exit 7. | `clean_v6/rows_clean.jsonl` 686fa25c…, `contrast_report.json` 27d9228f… |
| d. §3.1 duplicate check on v6 | 17:03:14–17:03:20 | normalised and raw both 0 duplicate rows, max similarity 0.75. Internal exact groups 0. | `clean_v6/dupcheck_3_1.json` 06741195… |
| e. D2b sample, seed 20261216, `--exclude d2/sample.jsonl` | 17:04:30 | population 600 (666 v6 contrasts − 66 D2 rows still in v6), quota dev 30 / train 70, 0 overlap with D2 | `d2b/sample.jsonl` f65f0056…, blind file `d2b/blind_for_coordinator.jsonl` 1ceeb915… |

### Step c details: what was dropped

- **By prompt:** A and B both 142, B only 122, A only 64.
- **By split:** train 211, dev 117.
- **By type:** absent_unit 90, with_image 72, agree 49, node_os 45, count_containers 28, count_stopped 25, count_guests 19.

Contrasts per family kind, before → after:

| family kind | before → after | kept |
|---|---|---|
| absent_unit | 119 → 74 | 62 % |
| agree | 117 → 70 | 60 % |
| count_containers | 120 → 77 | 64 % |
| count_guests | 120 → 85 | 71 % |
| count_stopped | 119 → 91 | 76 % |
| node_os | 120 → 70 | 58 % |
| none | 159 → 122 | 77 % |
| with_image | 120 → 77 | 64 % |

## D2b: the blind read of v6

Two readers labelled the blind file, which holds `{row, question}` only, each without seeing the other's labels. Neither saw the
family, the teacher labels or the run labels.

- session-86: `d2b/labels_86.jsonl`, sha256 `f5d5c272…`, written 17:06:12Z.
- The coordinator: `d2b/coordinator_labels.jsonl`, sha256 `88c00de5…`, written 17:06:29Z, mode 0444.

Both raw files stay unchanged.

| reading | in-scope of 100 | Wilson 95 % | against the stop (≥ 5) |
|---|---|---|---|
| coordinator | 1 | 0.18–5.45 % | passes |
| session-86 | 5 | 2.15–11.18 % | would stop |
| union | 5 | 2.15–11.18 % | would stop |
| **adjudicated (coordinator)** | **2** | **0.55–7.0 %** | **passes** |

The two readers disagree on the label of 5 rows. The adjudication rules on each:
- **496:** with_image for both readers; session-86 marked it clear, the coordinator borderline. Adjudicated **with_image**. The yes/no
  question "no debian:11 containers on kx-15a" is settled by the with_image answer.
- **1522:** count_containers (session-86) against none (coordinator). Adjudicated **count_containers**. "Not all containers down" is
  decided by the count of running containers.
- **4910 and 1771:** absent_unit (session-86) against none (coordinator). Adjudicated **none**. The prompts' own rule says that a number
  asked where the type gives a list is none.
- **1294:** absent_unit (session-86) against none (coordinator). Adjudicated **none**. The question asks about containers on a host,
  with a running-only condition; the type is about guests of a Proxmox node.

On 6 more rows (1769, 1819, 2068, 2093, 2520, 4407), both readers say none and only the coordinator's borderline flag differs. Most
of these ask for guests that DO have a named unit or image, the complement of the type.

**The stop rule is underspecified.** Frozen D2 labels each row with one of 8 classes and stops at "5 or more of the 100 in-scope".
It has no borderline class and no rule for combining two labellers.
- The D4 draft's phrase "on clear cases alone" described the D2 result. It did not define the stop. session-86 first read it as a
  rule, and the coordinator corrected that.
- The coordinator chose the adjudicated reading and reported it to the user, who may overrule it toward the union reading.

## Named limits

- **The labeller is not deterministic at temperature 0 under concurrency 2.**
  - The gate (16:04–16:08Z) and the run (16:09–17:01Z) both labelled the 100 D2 rows, with the same rendered prompts (0 of 200
    prompt shas differ) on the same pin.
  - 15 of 200 labels differ: A 8, B 7.
  - The drop decision differs on 10 of 100 rows. Of these, 9 were dropped by the run only and 1 by the gate only; both dropped
    25 and neither dropped 65.
  - By the person's class (n, gate drop, run drop):
    - clear 6, 6, 6;
    - borderline 7, 6, 7;
    - none 87, 14, 21.
- **The cost the run actually applied:**
  - 21 of 87 person-none rows dropped, which is **24 %**. The gate measured 16 %.
  - This fits the 23 % loss of family kind "none" in step c (37 of 159).
  - The go rule still holds under the run's labels: clear 6 of 6.
  - Batching on the server is a **hypothesis** for the cause and is not tested.
  - A determinism test is on the user's decision sheet at low priority. It would label the 100 D2 rows × 2 prompts three times, at
    concurrency 1 and 2 (1,200 calls).
- **v6 can be reproduced only from the stored labels.** Re-running the filter would not give the same rows.
- **The gate is optimistic by construction.** Both prompts were written after the 100 D2 rows had been read (D4 draft).
- **D2b measures the kept rows only.** It samples v6 and cannot say how many of the 328 dropped contrasts were real leaks and how
  many were false drops. A sample of the dropped rows is on the user's decision sheet as a possible recorded addition.

## What comes next

- The user answers the reading of the D2b stop: adjudicated 2, or union 5.
- With "adjudicated", v6 goes on to the dev run under the frozen plan.
- With "union", regeneration (option b) comes back to the coordinator and the user.

## Addendum 2026-12-22: the user's decision on the D2b stop

The user answered the question in "What comes next". The answer came in the coordinator's session before 2026-12-22T10:33:39Z
(`date -u`), and the coordinator session relayed it to session-86.

- **Decision: the strict reading.** session-86's blind read and the union both give 5 of 100 in-scope (Wilson 95 % 2.15–11.18 %).
  5 is at or above the stop (≥ 5), so **the D2b stop holds**.
- **This overrules** the adjudicated reading (2 of 100) that the coordinator chose on 2026-12-16. The text above, lines 6–8 and the
  section "The stop rule is underspecified", is left as written. It records what was decided then.
- **Reason, as relayed:** otherwise the reading would be chosen after the counts were known. The rule exists as a leak guard.
- **Consequences:**
  - There is no dev run on `clean_v6/rows_clean.jsonl` (686fa25c…).
  - Regeneration (option b) goes back to the coordinator and the user. A proposal goes to the coordinator first, and nothing runs
    before the coordinator's check. A run that needs models or hosts also needs a slot from the coordinator.
  - All data stays unchanged. v6 and the D2b files keep their shas above.
- **For any later read:** a stop rule that two readers apply needs a combination rule fixed before the read. The user's choice here
  is the union of the readers' in-scope labels.
