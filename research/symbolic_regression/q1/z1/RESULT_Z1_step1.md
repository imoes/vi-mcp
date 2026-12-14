# Z1 step 1 result — two teacher sizes × two prompts read the same 213 fresh5 questions (01.–02.12.2026)

Plan: PLAN_Z1_step1.md, frozen with addendum 1 at 11:47:36 UTC on 01.12.2026 (605d9940, PLAN_Z1_step1.sha256), before any fresh5
data. Written 02.12.2026 from 01:44 UTC (date -u).

## Run
- **Reference reads and PREF** (3070 slot, 01.12): fresh5 PREF = 287 of 400 = 71.75 % (fresh4: 75.5 %). S = 113 PREF-wrong + 100
  PREF-right (seeded sample) = 213 questions.
- **8B cells** (Qwen3-8B Q4_K_M, 3070 slot, 01.12, scored 13:56 UTC; interim log entry d374974b): 213 of 213 read per cell.
- **L cells** (the large reader model on the shared inference server; addendum 1 names it: 176.9 B parameters reported, build
  b1-81ff0ca, 4 slots; `/props` was the same at every cell start and end):
  - Started 23:02:34 UTC on 01.12, after the vi-bench F3 test had reported STOP at 23:01:56 UTC, before the 01:00 UTC limit.
  - L-P0 23:02:35 – 00:55:58 UTC; L-P1 00:55:58 – 01:39:10 UTC (runL log). Both "complete", 213 of 213 questions, 494 paragraph
    reads each, 0 skipped for prompt size, 0 closed by the repetition guard.
  - The server's `/slots` was read before every request: 1,323 checks for L-P0, 829 of them found a production slot busy and waited;
    513 checks for L-P1, 19 busy. 0 errors. No request was sent while another slot was processing.
  - teacherL_P0.jsonl sha256 298649b9…, teacherL_P1.jsonl 7fff8c74….
- **Analysis:** the frozen eval_step1.py `cell` per L cell, then `decide` over all four cells, 01:40–01:41 UTC. Result files
  (sha256): 8-P0 11efe5bd…, 8-P1 17546279…, L-P0 a67746ed…, L-P1 9081f1f9….

## Result by the frozen rule: **NO-GO — "reading gap not closed by size or prompt"** (outcome 4)

| cell | coverage (unread stated gold facts) | best merge | gain / 113 wrong | kept / 100 right | harm / 100 | estimated EM / 400 | gate |
|---|---|---|---|---|---|---|---|
| 8-P0 | 19 / 58 = 32.8 % | T-FIRST | 33 | 99 | 1 | 79.28 % | FAIL |
| 8-P1 | 18 / 58 = 31.0 % | T-FIRST-F | 27 | 98 | 2 | 77.06 % | FAIL |
| L-P0 | 19 / 58 = 32.8 % | T-FIRST | 34 | 98 | 2 | 78.82 % | FAIL |
| L-P1 | 19 / 58 = 32.8 % | T-FIRST-F | 30 | 97 | 3 | 77.10 % | FAIL |

- Every cell has coverage below 50 %, so the rule gives outcome 4. No cell would pass on the other two conditions either: the best
  estimated EM is 79.28 % (8-P0), below 80 %. By the plan, "Z1 by a better reader ends at this design; report to the user."
- The estimated EM is an extrapolation from S to 400 (plan §3), not a measured EM on 400.

**Descriptive** (plan §3):

| cell | T-FIRST-F gain / kept | T-ALONE gain / kept | teacher triples: in gold / stated, not gold / not stated | read seconds (sum) |
|---|---|---|---|---|
| 8-P0 | 31 / 99 | 33 / 87 | 422 / 4,105 / 570 | 1,302 |
| 8-P1 | 27 / 98 | 29 / 85 | 419 / 3,565 / 451 | 1,103 |
| L-P0 | 33 / 98 | 38 / 85 | 418 / 2,224 / 131 | 2,633 |
| L-P1 | 30 / 97 | 34 / 86 | 429 / 2,246 / 48 | 2,494 |

- The large model writes far fewer facts whose object is not in the paragraph (131 and 48 against 570 and 451) and fewer stated
  facts outside gold, at the same number of gold facts (418–429). Size made the teacher more precise, not more complete.
- The DIAGNOSIS classes per cell, named in plan §3 as descriptive, were not computed: eval_step1.py has no step for them. A gap.

## Predictions against outcome (written in plan §4 before the data)
- **"The prompt effect on coverage is at least as large as the size effect, at each prompt": not supported.** Both effects are
  within one fact of 58: prompt (P1 − P0) −1 fact at 8B and 0 at L; size (L − 8B) 0 at P0 and +1 at P1. Neither lever moved
  coverage.
- **"8-P0 lands near step 0b's 38 %":** 32.8 %, 5 points lower, on a different draw (fresh5, base set 58 against 42).
- **"T-FIRST-F has less harm than T-FIRST in every cell": wrong.** Harm is equal in all four cells (1/1, 2/2, 2/2, 3/3 per 100).

## Post hoc, descriptive (after the outcome; 02.12.2026 01:41–01:44 UTC). It changes the reading, not the outcome
The four cells cover nearly the same facts (any cell 24 of 58, all four 14), and for 32 of the 34 facts no cell covers, the large
model did read the subject's paragraph. That made me look at the base set itself.
- **The coverage base set counts string presence, not stated relations.** Step 0's definition (stated_recall.stated) calls a gold
  fact "stated" when its object string occurs in the subject's paragraph. Examples from the 34 uncovered facts:
  - (NoBody's Perfect, country of origin, German) — the text says "won the German Film Award";
  - (Willi Forst, place of death, Viennese) — "Viennese period musical melodramas";
  - (Arthur Lee, place of death, Memphis, Tennessee) — "Lee was born in Memphis, Tennessee";
  - (Pilar del Río, spouse, José Saramago) — "president of José Saramago Foundation".
- **Manual audit of all 58 facts** (audit_coverage_step1.py, labels in coverage_labels_step1.json; one annotator, this session,
  from the sentences that contain the object, after the outcome was known): 21 stated (Y), 9 need a light inference (I: a
  nationality adjective, "Jahangir's four sons", the star's own production company), **28 not stated (N)**.

| cell | Y covered | Y + I covered | share of Y + I | N covered |
|---|---|---|---|---|
| 8-P0 | 16 / 21 | 18 / 30 | 60.0 % | 1 / 28 |
| 8-P1 | 17 / 21 | 18 / 30 | 60.0 % | 0 / 28 |
| L-P0 | 17 / 21 | 19 / 30 | 63.3 % | 0 / 28 |
| L-P1 | 17 / 21 | 19 / 30 | 63.3 % | 0 / 28 |

- Any cell covers 20 of the 21 stated facts. The uncovered ones are almost all facts the text does not state, which a faithful
  reader should not write.
- **Corrected reading:**
  - The frozen outcome stands: NO-GO, outcome 4.
  - But "the reading gap is not closed" is mostly a measurement artefact. On facts the text states or nearly states, every teacher
    covers 60–63 %, above the 50 % line. Measured that way, the result would be outcome 3, "teacher reads, pipeline does not
    convert" — also NO-GO, because the estimated EM stays below 80 % in every cell.
  - So the binding limit is the conversion, not the reading: the best merge adds 33–34 right answers on 113 PREF-wrong questions,
    and costs 1–2 of 100 right ones.
- **Step 0b shares the definition.** Its 16 of 42 = 38.1 % ("teacher path closed at this size", RESULT_Z1_step0b.md) used the same
  stated_recall.stated base set and is open to the same inflation. That earlier reading needs the same audit before it is cited;
  until then it is marked here as questionable, not as refuted.
- Limits of the audit: one annotator who knew the outcome; labels from the matching sentences only (a relation stated elsewhere in
  the paragraph would be missed); 58 facts. A second, blind annotator would settle it.
- **Settled 02.12.2026 (RESULT_Z1_blind.md).** Under a frozen protocol (7557abd6), a blind annotator labelled the same 58 facts.
  Agreement with these labels on stated-or-inferable vs not stated: κ 0.897 (94.8 %). The blind annotator calls 29 of 58 N. On
  the 28 facts both call Y or I, the cells cover 60.7 / 60.7 / 64.3 / 64.3 %. By the protocol's fixed rule, the audit is confirmed.

## Limits (plan §7, plus what the run showed)
- One draw of 400; S = 213; the estimated EM extrapolates from S.
- One quantisation per model. The large model's server is shared and not bit-identical under load (vi-bench B6; vi-bench F3 on
  01.12 showed the same for its reranker). L-P0 ran while production was active (829 of 1,323 slot checks busy); requests were
  never concurrent with our own, but other traffic was.
- Wikipedia text is almost surely in both teachers' pretraining; the "not stated" class makes it visible, not absent.
- Coverage measures what a teacher reads, not what a 0.6B student would learn.

## Research step after the result
- The literature read for this step (LITERATURE_Z1_part2.md) expected the prompt (relation guidelines) to move extraction more than
  size. Here neither moved coverage, and the audit shows why the measure could not move: about half its base set is unreachable for
  a reader that only writes what the text says. The DocRED-type scores in those notes (§1.6–1.7) are measured against human
  relation labels, not against object-string presence; and the same notes (§1.7, Table 3) report the opposite error of a gold
  set: +52 % true triples missing from DocRED dev. Our base set has the first problem, gold facts the text does not state.
- **Proposal (needs the coordinator and the user; no data has been touched for it):**
  1. a blind second annotation of the 58 facts (and step 0b's 42) under the Y/I/N labels, by an annotator without the outcome;
  2. if it confirms the audit, a corrected coverage definition (human-checked relation mentions) for any later step;
  3. the next lever per outcome 3 is the merge or the answer form, not a bigger reader — for example, why 79–80 of the 113 PREF-wrong
     questions stay wrong with the teacher's reads merged in (best merges gain 33–34), split into "fact read but not used by the
     pipeline" and "fact not stated". That is a diagnosis on the existing reads, with no GPU.
