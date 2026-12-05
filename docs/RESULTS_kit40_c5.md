# kit40 C5 (EXPLORATORY, IN-SAMPLE): clause splitter before reading — results

**The whole result is exploratory and in-sample, as the prereg's title says.**
- The splitter was designed after F2 and F4 were seen.
- On F2 and F4 this shows only that the split works where it was aimed.
- The out-of-sample test is candidate 7 on the blindly sampled multi-fact family M, which stays sealed.

Prereg: `PREREG_kit40_c5.md`, frozen in f7865ef5 (sha256 51f8fb5c…, `PREREG_kit40_c5.sha256`), before any answer to a split
prompt existed. The blind sample check of the split items (`c5/blind/`, 488a0226) found 16 of 16 items correct.

## Runs

**Answers.** The RTX 3060 wrote them: vi-ft-kits a1a19ed (`results/kit40-c5-3060`, STATUS d8e378e).
- Its SHA256SUMS (file sha256 1f04cfff…) checks 7 of 7 files OK.
- There are 5 × 106 lines with the same ids. block_end is 106/106 and 0 answers are empty (the coordinator's count).
- The adapter shas are the kit40 set: run35 1483f832, run35s43 c32395fc, s44 dfca4c27, s45 081513a5, s46 d0d2a1c0.

**Inputs.** Every input matches `PREREG_kit40_c5.sha256` and PREREG_kit40_posthoc:

| File | sha256 |
|---|---|
| `score_c5.py` | 7572375b… |
| `score_k40.py`, unchanged at 6c783467 | 4573f6cc… |
| `eval_c5.jsonl` | 94b6ab1a… |
| `eval_kit40.jsonl` | 4dedd298… |
| `kollektiv120.py` | e5e6a546… |
| kit40 reader answers, used for the 54 unchanged items and the unsplit arm | run35 4073e54d, run35s43 24b62c1a, s44 bba72d0f, s45 b73737c2, s46 80d5292d |

**Command.** The prereg's, run from the vi-mcp-sr root:
- /usr/bin/python3.12 (3.12.3) with clingo 5.8.3;
- under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, with `OMP_NUM_THREADS=4`.

**Outputs.**
- Run 1 finished at 17:00:22 UTC and run 2 at 17:00:25 UTC (file times).
- Both exit 0 with empty stderr.
- Both outputs have sha256 **55496ddd22183273d79fe50801c4c16f7a2505d65674fad592afbe3f91e03189**.

**Recount: PASS.** The coordinator recounted at 17:0x UTC.
- The coordinator reran the scorer in a different environment: the ct312 venv, clingo 5.8.3, and the examiner copy of the seed. The output sha
  was the same.
- They recomputed all 20 McNemar p values from the discordant pairs (exact two-sided binomial). All 20 match.

## Decisions as registered

**H1 (F2): splitting makes reader+solver better. HOLDS, 5 of 5 adapters.**

| Adapter | arm 2 unsplit → split | discordant (unsplit only / split only) | exact McNemar p | per adapter |
|---|---|---|---|---|
| run35 | 21 → 40 | 0 / 19 | 3.8e-6 | holds |
| run35s43 | 21 → 40 | 0 / 19 | 3.8e-6 | holds |
| s44 | 12 → 40 | 0 / 28 | 7.5e-9 | holds |
| s45 | 17 → 40 | 0 / 23 | 2.4e-7 | holds |
| s46 | 28 → 40 | 0 / 12 | 4.9e-4 | holds |

F2 omissions by the facts, pooled per original sentence (k = 1 + 2 + 3), unsplit → split:
- run35 43 → 0, run35s43 42 → 0, s44 88 → 0, s45 75 → 0, s46 32 → 0.

**No-harm (F1, F3, F4; McNemar per family, Holm over 3): HOLDS.** No adapter is significantly worse in any family.

| Adapter | F1 arm 2 (u/s only, Holm p) | F3 arm 2 (u/s only, Holm p) | F4 arm 2 (u/s only, Holm p) |
|---|---|---|---|
| run35 | 40 → 40 (0/0, 1.0) | 40 → 40 (0/0, 1.0) | 34 → 40 (0/6, 0.094) |
| run35s43 | 34 → 38 (0/4, 0.375) | **37 → 35** (3/1, 0.625) | 36 → 40 (0/4, 0.375) |
| s44 | 40 → 40 (0/0, 1.0) | 33 → 36 (1/4, 0.75) | 35 → 40 (0/5, 0.1875) |
| s45 | 40 → 40 (0/0, 1.0) | 38 → 40 (0/2, 1.0) | 38 → 40 (0/2, 1.0) |
| s46 | 40 → 40 (0/0, 1.0) | 39 → 40 (0/1, 1.0) | 37 → 40 (0/3, 0.75) |

- Solver errors: 0 in both arms of every adapter.
- Unchanged items: 54 per adapter, as registered.

## Descriptive, post hoc: facts_exact drops on F1 and F3, the verdict does not

**What the scorer output shows.** facts_exact (the atoms as a multiset, against the world's gold) falls on F1 and F3 with the
splitter:

| Adapter | F1 unsplit → split | F3 unsplit → split | F2 unsplit → split | F4 unsplit → split |
|---|---|---|---|---|
| run35 | 40 → 26 | 36 → 23 | 17 → 40 | 34 → 40 |
| run35s43 | 26 → 25 | 24 → 23 | 15 → 40 | 33 → 40 |
| s44 | 38 → 26 | 27 → 23 | 7 → 40 | 34 → 40 |
| s45 | 31 → 26 | 28 → 23 | 9 → 40 | 36 → 40 |
| s46 | 35 → 26 | 32 → 23 | 24 → 40 | 36 → 40 |

- The split value equals the number of unchanged items (F1 26, F3 23) in every adapter except run35s43 F1, which has 25.
- In run35s43 F1 one unchanged item's kit40 answer had already missed (its F1 omissions are 1 → 1).
- **So every changed F1 and F3 item (14 and 17 per adapter) misses facts_exact on the split prompt.**
- Correction: my first message to the coordinator said "F1 26/40 in all 5 adapters". That was wrong for run35s43 (25/40). The
  coordinator found it.

**Cause: duplicate atoms.** `c5/posthoc/diag_dup.py` (f790c17e…) checks every changed F1/F3 item.
- The prereg named the cause in advance: 22 F1 and 26 F3 sentences contain ", and" but state one fact. Example: "Statement s1 was
  checked against doc_b, and the passage stating s1 was found in doc_b."
- The splitter cuts each into two pieces, and the second piece states no full fact.
- The model then writes the same atom again on the second piece line. In kit40c5:H:0, `verified(doc_b, s1)` stands on line [6] and
  again on line [7].
- The multiset then has an extra copy.
- The solver reads a set, so arm 2, the verdict, is unaffected.

| Adapter | F1 dup-only | F1 other | F3 dup-only | F3 other |
|---|---|---|---|---|
| run35 | 14 | 0 | 17 | 0 |
| run35s43 | 11 | 3 | 9 | 8 |
| s44 | 14 | 0 | 10 | 7 |
| s45 | 14 | 0 | 17 | 0 |
| s46 | 14 | 0 | 17 | 0 |

"dup-only" means no gold atom is missing and every extra atom is a copy of a gold atom. The definition ignores where a copy
stands.

**Addendum (02.12.2026, 17:1x UTC).** The within-sentence rule of DRAFT_PREREG_kit41_c7 (39b43152, `c7/replay_c5_dedupe.py`)
locates each copy. Of the 137 dup-only items:
- **135** have every copy among the pieces of the **same** original sentence. These are the piece duplicates described above.
- **2** have a copy under a **different** original sentence:
  - kit40c5:H:53 (run35s43): `author(s2, z)` on lines 12 and 14 (sentences 10 and 12);
  - kit40c5:H:40 (s44): `source(s1, neg, doc_a, web)` on lines 5 and 9 (sentences 5 and 9).
- So the duplicate-piece cause covers 135 of the 155 changed F1/F3 answers, not 137.

**The 18 "other" misses.** `c5/posthoc/diag_other.py` (cf8f23d3…) compares each with the same H item's unsplit kit40 answer.
- The H item is found by facts + family. The coordinator checked that this key is unique: 320 base items, 0 duplicate keys.
- **17 of 18:** the unsplit answer was already wrong.
- **1 of 18 is a real error introduced by the split.** In run35s43 F3 the unsplit answer was exact, and the split answer's atom set
  differs from gold.
- That fits run35s43's F3 arm-2 count of 37 → 35, which is not significant (Holm p 0.625).
- Correction: my first message called all 18 pre-existing, as a hypothesis. I checked it before writing this file and corrected it
  explicitly to the coordinator.
- The coordinator ran both diagnostic scripts in their own run and got the same tallies.

## Reading

- **On F2 and F4, a mechanical clause split before reading removes the omissions entirely**, for all five adapters. The reader
  handles one fact per line. It does not handle several facts packed into one sentence.
- This is the same F2 anatomy as RESULTS_kit40_posthoc C2: the omission rate rises with facts per sentence.
- **Cost of the splitter, on sentences that are one fact with ", and":**
  - the model writes duplicate lines, which hurt facts_exact but not the verdict;
  - in one item of 5 × 31 changed F1/F3 items, the split caused a real reading error.
- **Not shown here:**
  - that the effect holds on multi-fact constructions the splitter was not designed for (candidate 7, family M);
  - the full answer (arm 1) on split prompts, because C5 measured reader mode only.
