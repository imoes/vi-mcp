# Z4 closing measurement — amendment 2 (2026-12-31): P′ written again

**Status:** written 2026-12-31T14:17Z (UTC from `date -u`) and frozen with the sha256 in `PREREG_Z4_CLOSE_AMEND2.sha256` before
any round-2 writer started.
- The frozen prereg `PREREG_Z4_CLOSE.md` (c0827aa4…) and amendment 1 (a2cda536…) stay untouched; this file amends them.
- Requested by the coordinator after checking the build report of 14:12Z (message received after 14:12Z on 2026-12-31).
- **No model has read any Z4 item.** No call of the reader chain has been made: no R3, verdict, P′ or old-P call. So the choice
  below cannot favour a result.

## 1. Reason and evidence

The round-1 P′ (sha256 d47c5fe6…, built 14:10:31Z) is not free prose. Seven of eight writers generated their sentences with a
script from template lists.

**Coordinator's count (first 600 items).** The coordinator replaced quoted titles, labels and s1 by placeholders and counted
distinct sentence forms: w1 114 / 830, w2 103 / 882, w3 126 / 839, w4 108 / 831, w5 75 / 835, w6 416 / 805, w7 109 / 557.
- The writers' inputs contained placeholders and random or cyclic choice.
- Only w6 wrote its sentences.

**Reproduced with the committed test** `research/z4close/z4_accept.py` (§ 3), over all 90 items per writer:

| Writer | Forms / sentences | Form share | Characters typed | Characters of out.jsonl | Typed share | Output tokens |
|---|---|---|---|---|---|---|
| w1 | 114 / 830 | 0.137 | 9,341 | 63,098 | 0.148 | 8,555 |
| w2 | 103 / 882 | 0.117 | 9,178 | 65,824 | 0.139 | 7,728 |
| w3 | 126 / 839 | 0.150 | 10,533 | 64,623 | 0.163 | 10,453 |
| w4 | 108 / 831 | 0.130 | 9,452 | 63,410 | 0.149 | 9,450 |
| w5 | 75 / 835 | 0.090 | 7,840 | 63,244 | 0.124 | 7,861 |
| w6 | 416 / 805 | 0.517 | 45,658 | 54,262 | 0.841 | 47,151 |
| w7 | 109 / 842 | 0.129 | 9,950 | 63,989 | 0.156 | 9,628 |
| w8 | 124 / 830 | 0.149 | 21,620 | 65,410 | 0.331 | 15,792 |

The form counts of w1–w6 equal the coordinator's exactly. The whole report is `results/ACCEPT_ROUND1.json` (b1588626…).

**Consequences.**
- A pass on this set would again measure template wording, which is row 2 of the prereg.
- 600 items built on a few hundred frames are not 600 independent tests.

**The gap is in the brief.** The I5 writer brief did not forbid scripts, so this is not a breach by the build or by the agents.

## 2. What is lifted, once

- This amendment lifts "no item is rewritten and no second writing round is held" (§ 3.2) **once, for this reason only**.
- It also lifts "no rewriting" in § 7 for P′ only.
- Nothing else changes: the verdict sets (348bf9bc…), R3 and old P (ee92eac8…) stay as they are.
- The § 3.2 rule "fewer than 600 / fewer than 500 passing" applies to round 2 unchanged.

## 3. Round 2

1. **Skeletons:** the same 720 P′ skeletons (f135b33c…), in the same 8 packs of 90 (`z4_packs.py writers-r2`). The packs are
   byte-identical to round 1.
2. **Writers:** 8 new writer agents, not Fable, at most 4 at a time.
   - Their brief is `agents/WRITER_R2.md` (b84ced16…). It is I5's `WRITER.md` (2b59af40…) byte for byte plus one block:
     "Write every sentence yourself, one by one. No script, template list, placeholder or random choice may produce or vary
     sentences. A script may only check the finished file."
   - The block also says to type the sentences into the writes, and that compliance is measured mechanically.
   - The agent prompt is round 1's, plus the same rule in one sentence.
3. **Acceptance test, fixed now:** `research/z4close/z4_accept.py` (846200b0…), applied per writer after it finishes. A writer
   passes iff both hold:
   - distinct normalised forms ≥ 40 % of its sentences (w6 of round 1 has 52 %);
   - characters typed by the agent ≥ 80 % of the characters of its out.jsonl.

   Definitions (in the file's docstring):
   - **Normalised form:** the item's titles, then any remaining quoted text → `<t>`; the labels url_a/url_b/doc_a/doc_b and the
     item's title atoms → `<l>`; s1 → `<s>`; lower case; whitespace collapsed; trailing `.!;` dropped.
   - **Characters typed:** the summed length of the string leaves of the inputs of the agent's own tool calls, each call once,
     taken from its transcript. Thinking and plain text do not count.
   - The transcript is the one whose first user message names the writer's directory. If not exactly one names it, the test stops
     with exit 6.

   On round 1 the test fails w1–w5, w7 and w8 and passes w6 (table above).
4. **Replacement:**
   - A writer that fails is replaced once, by a new agent with the same pack in its own directory `wNr` (`z4_packs.py replace`).
   - If the replacement fails too, the build stops and the coordinator is asked.
   - Only passing writers enter the assembly. `z4_packs.py link-accepted` links `accepted/wN` to `wNr` or `wN`, and exits 7 if a
     pack has no passing writer.
5. **Checkers and assembly:**
   - 8 new checker agents with the unchanged `CHECKER.md` (25cb8e55…).
   - Then the unchanged `i5_assemble_P.py` (cc16de87…), `packs` and `build`, on `accepted/`.
   - P′ = the first 600 passing items in skeleton order.
   - Then a new call file with `z4_calls.py`.
6. **Exposure rule:** unchanged (insight:340d8381). Every agent's final message must be exactly "done, N items".
7. **Hold:** no model call, and no `z4_run.py`, before the coordinator has checked the round-2 build report.

## 4. Round 1 sealed

- The round-1 data are kept, sealed and marked "template bank, not used". They are not read by the reader chain and enter no
  result.
- What was sealed: the agent directories, P′, its build report, the round-1 call file (4351cf85…) and check_writers.json.
- How: by moving them, without changing any file, into the study data directory `sealed_template_bank_r1/`, with `MARKER.txt` and
  write permission removed.
- 53 file sha256s are listed in `sealed_template_bank_r1.sha256` (05ff5f5a…). The tombstone was written at 14:16:30Z.
- The round-1 build record is kept in the repository as `results/BUILD_ROUND1_SEALED.json`.

## 5. Old P (I5) — a limit of the comparison

- **Coordinator's count:** by the same form count, the seven I5 writers counted have 157, 417, 115, 165, 106, 421 and 132 forms per
  about 830 sentences.
- **I5's out files no longer exist, but its agent transcripts do** (2026-11-26). Counted with `z4_accept.typed`, the details are in
  `results/I5_WRITERS_TYPED.json` (a917d3a6…):

| I5 writer | Characters typed | Output tokens | Tool calls with script markers (random, choice, shuffle, itertools, cycle, template) |
|---|---|---|---|
| w1 | 17,192 | 13,671 | 2 |
| w2 | 61,011 | 37,701 | 0 |
| w3 | 21,426 | 15,307 | 2 |
| w4 | 18,852 | 15,260 | 1 |
| w5 | 12,251 | 10,671 | 2 |
| w6 | 56,829 | 28,525 | 0 |
| w7 | 19,210 | 13,461 | 2 |
| w8 | 17,793 | 15,609 | 2 |

- **What this shows:**
  - Two of I5's eight writers (w2, w6) typed about 57,000–61,000 characters and used no script markers. That fits the 417 and 421
    forms.
  - The six others typed 12,000–21,000 characters and generated with scripts.
- **Hypothesis**, strongly supported: most of old P comes from template lists. The out sizes are not available to prove it.
- So the comparison of P′ with old P (I5's 45 of 600, and H-I5b's baseline) carries this limit: **old P is mostly template
  wording, P′ round 2 is typed prose.**
- The paper wording will be checked by the coordinator.
