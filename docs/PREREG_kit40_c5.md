# kit40 C5 (EXPLORATORY, IN-SAMPLE): does a mechanical clause splitter before reading remove the F2 loss? — pre-registration

**The whole result of C5 is exploratory and in-sample.**
- The splitter was designed after F2 and F4 were seen (RESULTS_kit40, RESULTS_kit40_posthoc C2).
- So on F2 and F4 this test only shows whether the split works *where it was aimed*.
- A test on a multi-fact construction the splitter was not designed for needs a new, blindly sampled family. That belongs to
  candidate 7, not here.

**Approval and design.**
- The user approved the candidate on 02.12.2026 (~10:37 UTC), as RESEARCH_kit40_after §5 item 5.
- The coordinator reviewed and accepted the design in DRAFT_kit40_c4_c5 (9492d4e8): reader mode only, C5 runs before C4.
- This prereg is frozen before any answer to a split prompt exists.

## Items (built and hashed before this freeze; gold only, no model answer read)

**Builder.** `research/philosophy/kit40/c5/build_c5.py`, sha256 d48343a8…, run twice with the same output.
- Input: `eval_kit40.jsonl`, 4dedd298….
- Output: `eval_c5.jsonl`, **94b6ab1a8840f99194e01ffac863c6fb169d1afd69542387ac89de155937900b**, 106 items.

**Splitter.**
- It splits a situation sentence at "; " and at ", and ".
- Each piece is trimmed, its first letter upper-cased, and a "." added if missing.
- A topic header stays on the first piece.
- The situation is renumbered over the pieces. System text, question line and gold are unchanged.
- The builder asserts that the prompt's old sentences equal `meta.sentences` and stores, for each piece, the sentence it came
  from (`meta.pieces[].orig`).

**Changed and unchanged items** (the same for every adapter, because they depend only on the items):

| Family | H items | changed (answered anew) | unchanged (kit40 reader answer reused) |
|---|---|---|---|
| F1 | 40 | 14 | 26 |
| F2 | 40 | 36 | 4 |
| F3 | 40 | 17 | 23 |
| F4 | 40 | 39 | 1 |
| all | 160 | 106 | **54 per adapter** |

There are 352 more pieces than sentences in total.

**Named before any answer.** In F1 22 sentences and in F3 26 sentences contain ", and" but state **one** fact. Example: "Statement
s1 was checked against doc_b, and the passage stating s1 was found in doc_b."
- The mechanical splitter cuts these into two pieces, of which the second states no full fact.
- That is why F1 and F3 change at all, and it is what the no-harm check below can catch.

## Answers to produce (RTX 3060, after the adapter upload task)

- `phil_answers_k40.py reader <adapter> eval_c5.jsonl answers_c5_reader_<name>.jsonl`. This is the kit40 answer script, unchanged,
  with its kit40 `run.json` (base model).
- 5 adapters (run35, run35s43, s44, s45, s46; the adapter shas as in RESULTS_kit40) × 106 items = 530 reader answers.
- Estimate: the kit40 reader passes took 5.8–7.0 s per item, model loading included (RESULTS_kit40 times table). That gives
  about 1 h for all 530 answers.
- The TASK goes into vi-ft-kits only after the coordinator has this file's sha.

## Scoring (frozen code)

**Scorer.** `research/philosophy/kit40/c5/score_c5.py`, sha256 7572375b…, run from the vi-mcp-sr root with /usr/bin/python3.12 and
clingo 5.8.3:
`score_c5.py kollektiv120.py eval_kit40.jsonl eval_c5.jsonl NAME=answers_reader_NAME.jsonl,answers_c5_reader_NAME.jsonl …`
- Unsplit arm: the stored kit40 reader answers (pinned in PREREG_kit40_posthoc).
- Refusals:
  - exit 2 if clingo cannot be imported;
  - exit 3 if every item of one arm of one adapter is a solver error.
- The output has no timings. It is run twice and must be byte-identical; the coordinator recounts.

**Arm 2** = `score_k40.arm2`, unchanged: the reader block's atoms solved by the seed solver, a budget answer is wrong.
- Unchanged items are scored from their kit40 reader answer in both arms.

**Per adapter and family:**
- arm 2 right unsplit and split;
- discordant pairs (unsplit_only, split_only) and the exact McNemar p;
- facts_exact (the atoms as a multiset; numbering ignored);
- omissions by the facts per *original* sentence. The atoms on a sentence's piece lines are pooled back to that sentence.

**H1 (F2): splitting makes reader+solver better on F2.** Per adapter:
- "holds": split_only > unsplit_only and McNemar p < 0.05;
- "worse": the reverse, significant;
- "no effect": otherwise;
- **"not decided" if fewer than 10 discordant pairs.** It never counts as "holds".

Over the five adapters:
- "holds": ≥ 4 hold;
- "seed-dependent": 2–3 hold;
- "does not hold": ≤ 1 holds and ≥ 4 are decided;
- otherwise "not decided".

**No-harm (F1, F3, F4).**
- Per adapter, McNemar per family, Holm over the three families.
- Harm = split worse and Holm p < 0.05.
- "No-harm holds" if no adapter shows harm in any of the three families.

## Smoke tests (synthetic reader answers from gold, `c5/smoke/make_c5_synthetic.py` 76709bdf…; no model answer)

| Case | Result |
|---|---|
| perfect | every family 40/40 in both arms; omissions 0; H1 "not decided" (0 discordant) in all 5; overall "not decided"; no-harm holds; unchanged 54 |
| planted loss (split arm keeps only the first fact of each F2 sentence) | F2 split 8/40 against unsplit 40/40; per adapter "worse"; overall "does not hold"; split omissions 67 (k = 2) and 78 (k = 3), equal to 67 two-fact sentences and 2 × 39 three-fact sentences |
| without clingo | "refused: clingo cannot be imported", exit 2 |

## Limits

- In-sample, as stated in the title.
- Reader mode only: the full answer (arm 1) on split prompts is not measured.
- Five adapters of one recipe, one frame, synthetic worlds.
- A blind sample check of the split items is done after this freeze and reported with the results. If it finds a construction
  error, the items are rebuilt under a named amendment before any answer exists.
