# kit40 post-hoc analyses C1–C3: pre-registration (written before any of these counts were computed)

The user approved candidates 1–3 of `RESEARCH_kit40_after.md` §5 on 02.12.2026 (~10:37 UTC, coordinator window, "ja"). Their
order is 1–3 first, with a prereg before computing, two runs, a sha comparison, and a recount by the coordinator.

**Status of these analyses: exploratory.**
- They read only stored kit40 answers.
- They decide nothing about kit40: the frozen decisions in RESULTS_kit40 stand.
- Each reading below only decides whether a candidate is worth proposing as a **confirmatory** test in a later, separately
  pre-registered kit.

## What was known before this prereg (stated so the reader can judge)

- All aggregate kit40 numbers in RESULTS_kit40 (bbb28d0f) and RESEARCH_kit40_after (2d092e71) were known. That covers:
  - world_exact and facts_exact per adapter and rendering;
  - the F2 discordances 19:4, 15:0, 19:0, 11:4 and 6:0;
  - s45's literal 119 and 87;
  - pooled arm discordances L 1:11, H 44:25.
- While learning the record format I saw:
  - the first 700 characters of one model answer (s45 full, `kit40:H:0`);
  - the metadata of `kit40:H:1` and `kit40:L:1` (gold sentences, facts, verdict).
- No other answer was read item by item.
- The analysis script was tested only on **synthetic** answers built from gold (see "Smoke tests"). It was not run on any model
  answer before this file was committed.

## Inputs (pinned)

| File | sha256 |
|---|---|
| `eval_kit40.jsonl` | 4dedd2985f879d6df1e4124f05c14b9f7cde93cd7af30a54399f8bdca9022c08 |
| seed `kollektiv120.py` | e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9 |
| `answers_full_run35.jsonl` | 57b94643d8d2b66ce21deef2bfafcde3df1367fb7e150e4fa8dc20d37bf87c9e |
| `answers_full_run35s43.jsonl` | 6f753afbfa7bf478544a090bb7758745fd558db3026ad92a7aeadb37aaa3dcc3 |
| `answers_full_s44.jsonl` | ef187344a77da1aa648e3d49c3f1cc973af81834cac30f8c59ba301b416761b0 |
| `answers_full_s45.jsonl` | df59aa5bdc56c826f4f8ae3a1c71724b3e6c70e68dfc65dc08f1aa247ef57f9f |
| `answers_full_s46.jsonl` | d9cd654a3e78d6eb96cf7570ea71735419f1ed4529cb07f97115cc8b13c52e5a |
| `answers_reader_run35.jsonl` | 4073e54dad4cb9e501085ffe0be416bfbfb2f4da5425f4ec54dcfff54b570811 |
| `answers_reader_run35s43.jsonl` | 24b62c1a367e8d8d803cc2148cdb1326c3b3809146b1be8492f5f4ab0481b99c |
| `answers_reader_s44.jsonl` | bba72d0fcc9df1dd6afdb3f0b89fcf943ae5ee2bb6a63432bcfed1bba3dadb47 |
| `answers_reader_s45.jsonl` | b73737c2ecc155d1abbd28b519c68b31dc2066d44f8388b20943fc176fb7d054 |
| `answers_reader_s46.jsonl` | 80d5292d73a9a2add5dc70df96efa6288594477880382e839289d9be2d053a07 |

The answers are those of vi-ft-kits dc9e5404, whose SHA256SUMS is 4a91b06a… (23/23 OK, RESULTS_kit40).

## Code (pinned)

| File | sha256 |
|---|---|
| `research/philosophy/kit40/posthoc_k40.py` (new; the analysis) | 2527add733c84f59156b1d831b71151b119915345ba2f173bc8c705c3f2af206 |
| `research/philosophy/kit40/score_k40.py` (frozen scorer, imported, unchanged) | 4573f6ccd8699c3080b831fe1423072dd05c9525f2954a7c1ff19742a90215f6 |
| `research/philosophy/kit37/score_k37.py` (imported, unchanged) | 4586d6ac924b0e7e4b93c32282ce760ef49965af06a8be8759839ed30acaabdf |
| `clingo_object/philosophy_train.py` (imported, unchanged) | 1cf9382a881c9274133d3bdd97a9861a857bb27d46a66d6eb93cc347c60e0681 |
| `research/philosophy/kit40/posthoc_smoke/make_perfect.py` | d001d4b6f6af136d4abce7e082be85419e3b4b00eccc3d4e5bf01d194e3ab901 |
| `research/philosophy/kit40/posthoc_smoke/make_mutant.py` | 0c520f8a45142e0ba7cba9b1d2293c52c5a78841e54e368b9ef0e4cd14780a32 |

The interpreter is /usr/bin/python3.12 (3.12.3) with clingo 5.8.3, the same as for RESULTS_kit40.

**Validity check: the run is valid only if clingo imports.** Without clingo, `PT.verdict` fails, so every arm-2 verdict in C1
would be missing. A run in which C1's `agree` is 0 in all ten cells is therefore invalid and is not reported.

## Common definitions

- **Block.** The text before the first `Statements:` (as in kit 37's `atoms_of`).
- **Block line.** A line of the block matching `^\s*\[(\d+)\]\s*(.*)$`. The atoms on it are the matches of kit 37's `ATOM` regex,
  with whitespace removed.
  - Lines with the same index are merged.
  - Atoms on a line whose index has no sentence are "stray" and count as invented.
- **Sentence gold.** `meta.sentences[i-1].facts`, with whitespace removed. The prompt's `[i]` sentence must equal
  `meta.sentences[i-1].text`. The script counts the items where it does not (`prompt_sentence_mismatch_items`); the smoke test
  found 0.
- **k.** The number of gold facts of a sentence. F2 has k = 1, 2, 3 (101, 67, 39 sentences); F4 has k = 1, 2 (107, 159); L has
  k = 1 (1,474).
- **Sentence-level omitted / invented.** For each sentence, gold − predicted and predicted − gold, as multisets.
- **Misplaced.** The multiset intersection of all sentence-level omissions and all sentence-level inventions of one block: an
  atom that is read, but on another line.
- **Block-level omitted / invented.** The sentence-level counts minus the misplaced ones.
- **arm 1 right.** The frozen `score_k40.exact` on the full answer, with `tuned_finish` "stop".

## C1: arm agreement as a confidence signal

**Per item:**
- v1 = `parse_verdict` of the full answer. It is present only if `tuned_finish` is "stop" and a `Duties:` line follows
  `Statements:`. `speak` always writes that line. An empty parse is a legitimate verdict ("no verdict, Duties: none") only when
  it was spoken.
- v2 = `parse_verdict(speak(verdict(reader block atoms)))`. It is present only if the reader answer exists, is not at budget and
  the solver accepts the atoms.
- **agree** = v1 and v2 are both present and equal (answers and duties).
- When they agree, arm 1 and arm 2 are both right or both wrong, because `exact` reads only the parsed verdict.

**Per adapter × rendering (n = 160):**
- coverage = agree / n;
- selective accuracy = (agree and arm 1 right) / agree, with a Clopper–Pearson 95 % interval;
- agree but wrong;
- arm 1 accuracy over all items;
- arm 1 right among the disagreeing items.

**Reading, separately for L and H:**
- "high-precision signal on R": selective accuracy ≥ 0.95 in all 5 adapters.
- "useful coverage on R": coverage ≥ 0.70 in all 5 adapters.
- **Propose C1 as a confirmatory test** only if both hold on H. On H the arms disagree most (pooled 44:25), so H is where a
  signal would matter.
- Also reported: in how many adapters selective accuracy exceeds arm 1 accuracy.

## C2: F2 error anatomy

**Hypothesis H-F2** (RESEARCH_kit40_after §4): the model maps a sentence to one trained fact template and drops the rest. F2's
errors are then omissions, and they grow with k.

**Primary data.** The full answers (arm 1's block) of the 40 F2 items per adapter.

**Secondary data:**
- the reader answers of the same items;
- the full answers of the literal items of the same 40 worlds;
- the full answers of F4. F4 also has two-fact sentences, coordinated by ", and", and showed no family effect.

**Per adapter:**
- per k: sentences, gold facts, sentence-level omitted, sentence-level invented, unread sentences (no atom on the line), and the
  omission rate = omitted / gold facts;
- block totals: sentence-level and block-level omitted and invented, and misplaced;
- among the F2 worlds where arm 1 is right on L and wrong on H: how many H blocks have ≥ 1 block-level omission.

**Predictions:**
- **P1.** Block-level omitted > block-level invented, pooled over the five adapters and in ≥ 4 of 5 adapters.
- **P2.** The pooled omission rate rises strictly with k (r1 < r2 < r3), and r1 < r3 in ≥ 4 of 5 adapters.

**Reading:**
- "H-F2 supported (descriptively)" if P1 and P2 both hold.
- "not supported" if neither holds.
- "partly" otherwise.

**Secondary reading.**
- If F4's two-fact sentences have an omission rate at most the F4 one-fact rate plus 0.02 (pooled) while F2's r2 is more
  than r1 + 0.02, then the number of facts per sentence alone does not explain F2. The construction matters too.
- That is reported as a named observation; it decides nothing.

**Proposal rule.** Candidates 5 (clause splitter) and 7 (multi-fact render rows) are proposed with F2 as their target only if
H-F2 is "supported" or "partly".

## C3: s45's literal errors

**Data.** The full answers on the 160 L items of all five adapters. There are 1,474 sentences, one gold atom each.

**Class per sentence, in this order:**
- correct (predicted = gold);
- omitted (nothing predicted);
- extra (gold predicted plus more);
- wrong_predicate (one atom, another predicate);
- substituted (one atom, same predicate, other arguments; the differing argument positions are recorded);
- other.

**Counted per adapter:**
- classes;
- errors (everything but correct);
- errors per gold predicate;
- errors per sentence template.

**Template.** The sentence text after these replacements, in order:
- `\bs\d+\b` → `<S>`
- `\bfam_[a-z]+\b` → `<O>`
- `\b(?:url|doc)_[a-z]+\b` → `<U>`
- `\b[v-z]\b` → `<I>`

The smoke test finds 27 templates on L.

**Excess.**
- For every predicate and every template: s45's errors − mean(s44's, s46's errors).
- Total excess E = s45's errors − mean(s44's, s46's errors).
- The keys are sorted by excess, ties by name.
- top2_share and top3_share = the sum of the top 2 (3) excesses ÷ E.

**Reading, at template level, with E > 0:**
- "narrow" if top3_share ≥ 0.80;
- "broad" if top3_share < 0.50;
- "intermediate" otherwise.
- The predicate-level shares are reported beside it.
- If E ≤ 0, the reading is "no excess". That would contradict facts_exact 87 vs 128–160, and the script would then be checked
  before anything is reported.

**Proposal rule.**
- "narrow" supports candidate 8's premise only weakly: a seed can miss a few templates, which a literal validation set covering
  every template would catch.
- "broad" supports it strongly.
- Either way, C3 alone proposes nothing new.

## Procedure

1. Commit this file, `PREREG_kit40_posthoc.sha256`, the script and the smoke scripts before any run on model answers.
2. Run twice from the vi-mcp-sr root:
   `systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<vi-mcp venv site-packages> /usr/bin/python3.12 research/philosophy/kit40/posthoc_k40.py kollektiv120.py eval_kit40.jsonl run35=F,R run35s43=F,R s44=F,R s45=F,R s46=F,R`.
   The output has no timings, so the two runs must be byte-identical (same sha256). A difference is reported and stops the
   write-up.
3. The coordinator recounts with the same command.
4. The results go into `RESULTS_kit40_posthoc.md`. All readings are stated as defined here. Any deviation is named as a deviation.

## Smoke tests (synthetic answers only; already run, before the freeze)

**Perfect answers** (`make_perfect.py`: the block is the gold sentences, the verdict is the solver's own):
- prompt mismatches 0;
- C1 agree 160/160 on L and on H;
- C2 all counts 0;
- C3 1,474 correct;
- E = 0.

**Planted errors** (`make_mutant.py`). F2 sentences with k ≥ 2 move their last fact to line [1]; L items lose sentence 1's atom;
no verdict is written. Result for the mutant adapter:
- C1 agree 0 on L and on H.
  - Before the `Duties:` rule was added, L gave 10. That was a degenerate agreement: an empty parse on both sides.
  - This is why the rule exists. It was added before any model answer was read.
- C2 misplaced 85 = sentence-level omitted 85 = sentence-level invented 85, block-level 0. The literal items of the same worlds
  show block_omitted 40.
- C3 omitted 160.
- E = 160.
