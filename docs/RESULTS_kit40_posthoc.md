# kit40 post-hoc analyses C1–C3: results (exploratory; kit40's frozen decisions are unchanged)

Prereg: `PREREG_kit40_posthoc.md`, frozen in 885aa05f (2026-12-02 10:47:57 UTC), before any run on model answers.

## Runs

- **Command.** The command of the prereg, from the vi-mcp-sr root, with /usr/bin/python3.12 (3.12.3) and clingo 5.8.3.
- **Script.** posthoc_k40.py, sha256 2527add7…, unchanged since the freeze.
- **Outputs.** Runs 1 and 2 (10:48:04–10:48:14 UTC) and runs 3 and 4 (10:48:28 and 10:48:33 UTC) all exit 0 with empty stderr.
  All four outputs have the sha256 **1a944e24a0932920c7b27c0cbcdb3a87fce51ab2763b2522b73608a743290568**.
- **Deviation, named.** Runs 1 and 2 had an extra, non-existent directory at the front of PYTHONPATH (a typing error). Runs 3 and
  4 use the prereg command exactly. Their output is byte-identical, so the record is run 3.
- **Validity checks.**
  - `prompt_sentence_mismatch_items` is 0.
  - C1's `agree` is 135–159 in every cell, not 0, so clingo was imported.
- The coordinator's recount is pending.

## C1: arm agreement

| Adapter | L agree | L selective accuracy (CP 95 %) | L agree but wrong | L arm 1 | H agree | H selective accuracy (CP 95 %) | H agree but wrong | H arm 1 | H arm 1 right on disagree |
|---|---|---|---|---|---|---|---|---|---|
| run35 | 157 (0.981) | 139/157 = 0.885 (0.825–0.931) | 18 | 139 | 135 (0.844) | 122/135 = 0.904 (0.841–0.948) | 13 | 128 | 6 of 25 |
| run35s43 | 157 (0.981) | 157/157 = 1.000 (0.977–1) | 0 | 158 | 135 (0.844) | 125/135 = 0.926 (0.868–0.964) | 10 | 140 | 15 of 25 |
| s44 | 159 (0.994) | 159/159 = 1.000 (0.977–1) | 0 | 159 | 137 (0.856) | 118/137 = 0.861 (0.792–0.914) | 19 | 127 | 9 of 23 |
| s45 | 156 (0.975) | 119/156 = 0.763 (0.688–0.827) | 37 | 119 | 140 (0.875) | 129/140 = 0.921 (0.864–0.960) | 11 | 136 | 7 of 20 |
| s46 | 159 (0.994) | 159/159 = 1.000 (0.977–1) | 0 | 159 | 143 (0.894) | 141/143 = 0.986 (0.950–0.998) | 2 | 148 | 7 of 17 |

**Readings as registered:**
- **L.** The signal is high-precision in 3 of 5 adapters, not 5 of 5: run35 0.885, s45 0.763. Coverage is useful in 5 of 5
  (0.975–0.994).
- **H.** The signal is high-precision in 1 of 5 adapters, not 5 of 5: only s46 is ≥ 0.95. Coverage is useful in 5 of 5
  (0.844–0.894).
- **C1 is not proposed as a confirmatory test.**
- Selective accuracy exceeds arm 1 accuracy in 5 of 5 adapters on L and on H.
  - Pooled (descriptive): on H 635/690 = 0.920 against 679/800 = 0.849; on L 733/788 = 0.930 against 734/800 = 0.918.

**What the table shows (post hoc):**
- On L almost every error is an *agreeing* error: run35 18 of 21, s45 37 of 41 wrong items.
- Both arms read nearly the same block, so a misread fact sends both to the same wrong verdict. Agreement between the arms
  cannot see reading errors. It can only see where the model's verdict departs from its own block.

## C2: F2 error anatomy

Sentence-level omission rate by facts per sentence k (full answers). The rate is omitted ÷ gold facts.

| Adapter | k = 1 | k = 2 | k = 3 |
|---|---|---|---|
| run35 | 1/101 | 7/134 | 35/117 |
| run35s43 | 0/101 | 8/134 | 34/117 |
| s44 | 0/101 | 40/134 | 48/117 |
| s45 | 0/101 | 25/134 | 50/117 |
| s46 | 4/101 | 9/134 | 19/117 |
| pooled | 5/505 = 0.010 | 89/670 = 0.133 | 186/585 = 0.318 |

Block totals over the 40 F2 items. Block-level counts exclude misplaced atoms; stray-line atoms count as invented, as registered.

| Adapter | block omitted | block invented | misplaced | of the invented: on stray lines |
|---|---|---|---|---|
| run35 | 43 | 12 | 0 | 4 |
| run35s43 | 40 | 735 | 2 | 735 |
| s44 | 88 | 18 | 0 | 15 |
| s45 | 70 | 414 | 5 | 410 |
| s46 | 26 | 12 | 6 | 9 |

The "on stray lines" column is the registered sentence-level invented count (block plus misplaced) minus the inventions on
sentence lines, which are in the by-k output.

**Readings as registered:**
- **P1** (block omitted > block invented, pooled and in ≥ 4 of 5) **does not hold**: pooled 267 against 1,191; per adapter 3 of
  5 (run35, s44, s46).
- **P2** (the omission rate rises strictly with k, and r1 < r3 in ≥ 4 of 5) **holds**: 0.010 < 0.133 < 0.318, and r1 < r3 in 5 of 5.
- **H-F2: "partly".**
- By the registered proposal rule, **candidates 5 (clause splitter) and 7 (multi-fact render rows) are proposed with F2 as
  their target.**
- Secondary reading:
  - F4's two-fact sentences lose 22/1,590 = 0.014, against 1/535 = 0.002 for its one-fact sentences: within +0.02.
  - F2's two-fact sentences lose 0.133, against 0.010: more than +0.02.
  - **Named observation: the number of facts per sentence alone does not explain F2. The construction matters.** F4's
    ", and" pairs are read; F2's semicolon lists, under a topic header, are not.

**Further facts from the registered output:**
- Among the F2 worlds where arm 1 is right on L and wrong on H, the H block has ≥ 1 block-level omission in 15 of 19, 13 of 15,
  19 of 19, 10 of 11 and 5 of 6 (pooled 62 of 70).
- The reader answers give the same F2 counts as the full answers in all five adapters.
- On the literal items of the same 40 worlds, block omissions are 7, 0, 0, 23 and 0.

**Beyond the prereg (X1, `posthoc_k40_extra.py`, written after run 1 was read; descriptive).** Where do the stray inventions
come from?
- **They are runaway answers, not a reading pattern.**
  - run35s43: 733 of its 735 stray atoms are in 2 F2 items that reached the token budget (407 and 326).
  - s45: 394 of 410 are in one budget item. s45's F4 total of 374 is also one budget item.
  - s44: 14 of 15 are in one budget item.
- On sentence lines alone, from the registered by-k output, omissions exceed inventions in 5 of 5 adapters: 43:8, 42:2, 88:3,
  75:9 and 32:9.
- This is a reading made after seeing the data. It does not replace the registered "partly". A future prereg of this question
  should keep runaway (budget) answers out of the anatomy, or count them apart.

## C3: s45's literal errors

| Adapter | errors of 1,474 sentences | classes |
|---|---|---|
| run35 | 36 | substituted 35 (all at argument position 1), extra 1 |
| run35s43 | 2 | omitted 1, substituted 1 |
| s44 | 0 | — |
| s45 | 97 | substituted 97 (all at argument position 1) |
| s46 | 1 | substituted 1 (argument position 3) |

**Excess.**
- Total: E = 97 − (0 + 1)/2 = 96.5.
- Predicates: line 67.5, source 29.0, all others 0, so top2_share = 1.000.
- Templates: 3 of 27 carry all of s45's errors. top2_share = 0.891 and top3_share = 1.005. The value is above 1 because s46's
  one error lies in a template where s45 has none.
- **Reading: "narrow".**

The three templates, with s45's errors / sentences:
- "Instance ⟨I⟩ opposes statement ⟨S⟩ with evidence from origin ⟨O⟩." — 68/68
- "Source ⟨U⟩, of kind rag, opposes statement ⟨S⟩." — 18/18
- "Source ⟨U⟩, of kind web, opposes statement ⟨S⟩." — 11/11

Argument position 1 of `line` and `source` is the polarity.

**Beyond the prereg (X2, written after run 1 was read; descriptive):**
- **Every one of the 97 substitutions reads neg as pos.**
- Every other negative wording on L is read correctly by s45: 0 errors in 201 sentences. The four templates are "provides
  evidence opposing" (85), "gives evidence against" (60), "rag … speaks against" (26) and "web … speaks against" (30).
- run35's 35 errors are the same flip on the first of the three templates (35 of 68). It reads the two "Source … opposes"
  templates correctly.
- The bare verb "opposes" as a kollektiv fact does not occur in the training rows of the kit copy (`kit35/split`).
  - `train.jsonl` (sha256 da1da2af…) has 0 occurrences.
  - All 58 occurrences in `logic.train.jsonl` (863f6970…) are the measurement package's reason line "the measurement eN opposes
    it".
  - Checked by grep and a regex count; see the commit message.
- So s45's literal gap is one unseen verb: it is mapped to the default polarity. That is a **hypothesis** consistent with these
  counts; no intervention tested it.

**What C3 means for candidate 8** (as registered, C3 alone proposes nothing new):
- "narrow" supports the premise only weakly. A literal validation set that covers every wording would catch this seed.
- The post-hoc detail sharpens what such a set needs: **unseen verbs of negation**. A set built only from the training render
  table would not contain "opposes", and it would pass s45.

## Limits

- Everything here is post hoc on data whose aggregates were known. The readings decide only which candidates are proposed.
- X1, X2 and the training-row count were chosen after run 1 was read.
- One author family (Claude) wrote the analysis, ran it and reads it. The coordinator's recount checks the counts, not the
  choice of analyses.
- The analysis classes are block-based. A verdict can be right with a wrong block, and that is C1's subject, not C2's or C3's.
