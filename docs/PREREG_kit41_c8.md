# kit41 C8: a pre-registered seed-selection rule on a blind literal validation set — pre-registration

**Approval and design.**
- The user approved candidate 8 on 02.12.2026 (~10:37 UTC; RESEARCH_kit40_after §5).
- The user answered the design questions of DRAFT_kit41_c6_c8 (ab5d55e0) on 02.12.2026 at ~12:00 UTC: C8 first, inference only.
  The same blind sampler run also writes a multi-fact family M (Q3).
- This file is frozen **before the sampler runs**, so before any world, sentence or answer of kit41 exists.

**The question** (Dodge et al. 2002.06305: stop or select seeds early; Mosbach et al. 2006.04884: the same training loss can come
with different generalisation).
- s45 passed training like its siblings: final train_loss sft 0.02838 and logic 0.05579, against 0.02877 / 0.05598 for s44 and
  0.03031 / 0.0494 for s46.
- But it read 97 literal sentences with the verb "opposes" as support (RESULTS_kit40_posthoc C3).
- Can a validation set, frozen before the rule is applied and written by a blind sampler, reject such a seed, and does its verdict
  carry over to a second blind set?

## The blind sampler (protocol, as kit40's)

1. One agent gets a new empty directory. Its prompt is `SPEC_kit41_sampler.md` and nothing else of this project. It is told to read
   nothing outside its directory.
2. It writes these files, from `random.Random(4101)`, and reports their sha256:
   - `gen_kit41.py`;
   - `worlds_kit41.jsonl` (320 worlds, each literal and in its multi-fact family M);
   - `WORDINGS.md`, `FAMILY_M.md`, `REPORT.json`, `README.md`.
3. Checks before use:
   - `gen_kit41.py` is run again on the scoring host and must reproduce `worlds_kit41.jsonl` byte for byte.
   - A grep of its code must find no path outside its directory and no non-standard import.
   - Its tool calls are counted from the stored transcript, and every access outside its directory is listed.
4. `build_c8.py` must pass every spec check. On failure, the agent gets the error list in the same conversation, at most 3 rounds,
   seed unchanged. The rounds are reported.
5. Nobody edits a world, a sentence or a family after the spec check has passed.

**The spec does not name "opposes" or any other wording.**
- It asks for at least 6 wordings per predicate, and at least 5 for and 5 against for `line` and `source`, each with a different
  verb or verb phrase, "including verbs a reader might rarely meet in this sense".
- So the test is whether a varied blind set separates the seeds. It is not whether a known gap is found again.

## Items (`research/philosophy/kit41/build_c8.py`)

- The checker is kit40's (`build_kit40.check_world` / `check_all`, set to 320 worlds and family M), plus the M rule: 2–3 facts per
  sentence, at most one one-fact leftover per world with more than one fact.
- Gold is the seed solver's verdict (kollektiv 1.2.0, `kollektiv120.py` e5e6a546…). The frame is kit40's: its system text
  (taken from `eval_kit40.jsonl` 4dedd298…), "Situation:" with numbered sentences, and kit37's question.
- **V/T split:** `random.Random(4105).shuffle` of the 320 world numbers; the first 160 are V, the other 160 are T. The files are
  `eval_c8_V.jsonl` and `eval_c8_T.jsonl`, with the literal items only.
- **Training overlap:** counted against kit35 stage A (da1da2af…) and stage B (863f6970…). The worlds are kept and listed.
- **M items** (`eval_c8_M.jsonl`, all 320 worlds) are **sealed for C7 and C5**. I (the author of C7's training constructions) do
  not read M sentences, `FAMILY_M.md` or the M blind check before PREREG_kit41_c7 is frozen. Only their sha256 and counts are
  reported before then.
- **Blind check of V/T** (before any answer): `blind_sample.jsonl`, 10 worlds, literal only, seed 4104.
  - A checker agent in its own empty directory gets only the numbered sentences and writes the facts per sentence. The comparison
    is mechanical.
  - Differences go to the coordinator, who classifies each as a sampler error or a reading error.
  - **Pass:** no sampler error. On a sampler error, the protocol of kit40 applies (fix, rebuild, a new sample with seed 4107, then
    stop).

## Answers (RTX 3060)

- `phil_answers_k40.py reader <adapter> eval_c8_V.jsonl …` and the same for `eval_c8_T.jsonl`, for the five kit40 adapters (run35,
  run35s43, s44, s45, s46; shas as in RESULTS_kit40). The script is unchanged (25c7b29e…).
- 5 × 320 = 1,600 reader answers. At the measured 5.8–7.0 s per item (kit40 reader passes), that is about 3 h.
- The TASK goes into vi-ft-kits only after the coordinator has this file's sha and the blind check has passed.

## Rule and test (frozen code `research/philosophy/kit41/score_c8.py`)

**facts_exact**
- Definition: the reader answer's Facts-block atoms equal the world's facts as a multiset. This is kit40's measure
  (`score_k37.atoms_of` / `gold_atoms`).
- A missing answer counts as not exact and is counted.

**Rule.** A seed is **accepted** if facts_exact on V is ≥ **136 of 160** (0.85, the kit40 A1 bar). Nothing else enters the rule:
not the training loss, not T.

**Test.** A seed **passes** T if facts_exact on T is ≥ 136 of 160.

**Prediction.** Every accepted seed passes T, and every rejected seed fails T.
- "confirmed": no seed off the diagonal of the 2 × 2 table.
- "not confirmed": otherwise, with the off-diagonal seeds named.

**Descriptive only.** Per seed:
- facts_exact on V and T with Clopper–Pearson 95 % intervals;
- the C3 sentence classes (correct, omitted, extra, wrong predicate, substituted by argument position, other).

**Pre-stated readings.**
- If all five seeds are accepted, the rule rejects nothing and the result is "confirmed" trivially.
  - It is reported as "**no seed separated on V**".
  - It says the blind set did not hit s45's gap. It does not support the rule.
- If s45 is rejected and the others accepted, and T agrees, the rule did what kit40's training loss could not.

## Smoke test (`research/philosophy/kit41/smoke/make_c8_synthetic.py`)

The stand-in items are kit40's 160 L items as V, and the same items with world numbers + 1000 as T. The reader answers are
synthetic:

| Seed | V | T | Result |
|---|---|---|---|
| A, perfect | 160 | 160 | accepted, passes T |
| B, drops the last fact of every 4th item everywhere | 120 | 120 | rejected, fails T (omitted 40) |
| C, perfect on V and dropping on T | 160 | 120 | accepted, fails T |

Verdict: "not confirmed", off-diagonal ["C"].

## Limits

- Five seeds of one recipe, so this shows whether such a rule can work, not how reliable it is.
- The seeds were trained before the rule. That is the normal order for a selection rule.
- One author family (Claude) wrote the spec and the rule, and runs the sampler and the checker. The sampler is blind to the model
  and its data, not to the project's general vocabulary.
