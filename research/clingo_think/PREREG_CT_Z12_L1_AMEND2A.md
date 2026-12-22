# PREREG_CT_Z12_L1 — Amendment 2a: the bigram checks strip placeholders before lower-casing

**Status:** frozen before the corrected filter has run on any author output, and before any verification, build or scoring.
- Base: Amendment 2 (PREREG_CT_Z12_L1_AMEND2.md, sha a04d3c4b…, commit e18bb86e). Everything not named here stays as frozen
  there.
- Approved by the coordinator on 04.12.2026 (message of 19:03:43Z date -u). The coordinator reproduced the quirk independently on
  z12_pool at e18bb86e.

## 1. The defect

- z12_pool.words lower-cases first and removes the placeholders after. The placeholder pattern only matches upper case, so it then
  matches nothing.
  - "{R}-linked" therefore becomes the words "r linked", and the bigram checks compare placeholder letters.
  - Coordinator's reproduction: words("Every {A} arrow that is {R}-linked …") contains 'r', 'linked' and 't'.
- Measured on the Claude author output (a2/author_raw.json, sha 0d8dbcde…; DIARY 18:59Z, commit 93a018ab):
  - only 36 of 160 sentences pass the frozen filters;
  - 93 of the 123 bigram drops come only from bigrams that contain a placeholder letter (e.g. "r linked" 27, "r link" 11,
    "t linked" 9).
  - The filter was meant to catch near-copies of training and held-out wordings. It caught the shared placeholder vocabulary.
- Amendment 2 §4 called this quirk harmless without measuring it. That was wrong (DIARY 18:59Z).

## 2. The change (fix the cause)

- z12_l1_a2.words_a2 removes the placeholders first, then lower-cases, then takes the word regex. content_a2 applies the frozen
  stop list z12_pool.STOP, and bigrams_a2 takes consecutive pairs.
- Both bigram checks of Amendment 2 §4 use bigrams_a2:
  - training bigram (same slot);
  - family-3/4 bigram (z12_l1_a2.heldout_family_bigrams, now over bigrams_a2).
- Nothing else changes: the script, placeholder and duplicate filters, the verification and the recursion rule for target, K, the
  seeds, the scoring and the claim-wording rule of §8.
- z12_pool.py is NOT edited. It built the L1 data, and its quirk stays part of that record (§4).
- Test test_a2a_strips_placeholders_before_lower_casing checks both orders on the coordinator's example.

## 3. Bias note

- This filter was changed after its outcome on the author's wordings had been seen. The outcome is a property of the wordings, not
  of any model result. No adapter has seen these wordings, and nothing is verified, built or scored.
- A different fix was also measured, but descriptively only, and it is NOT adopted: dropping bigrams that contain any of the
  letters a, b, c, r, t, l. On the same 160 sentences it passed 14/13/17/16/17/16/16/18 per slot, in the order plain, join,
  filter, inv, union, neg, target, question.
  - The coordinator chose the order fix instead, because a letter list would also hit real one-letter words. Its outcome on the
    wordings had not been seen when it was chosen.
- The corrected filter runs once, after this freeze. Its per-slot counts go to the coordinator before verification.

## 4. Note for the L1 result (the pool had the same quirk)

The frozen pool filters (z12_pool.lexicon, z12_pool.bigrams) have the same order. Recounted on pool.json (sha 33cdd2f8…) with
words_a2 on 04.12.2026:
- **Held-out lexicon:** 31 words in both orders, the same set. The lexicon filter is unaffected.
- **Family-3/4 bigrams:** 78 under the frozen order, 57 under the corrected one. The extra 21 contain a placeholder letter.
- **Pool candidates dropped by the bigram filter:** 68. Under the corrected order, 51 of them would not have been dropped by it
  (question 41, filter 4, neg 3, target 3). They would still have needed verification.
- **Reading:** the quirk made the pool filtering stricter, not looser, so it is no leakage risk (the coordinator's assessment).
  Hypothesis: it also explains part of the question slot's shortfall, which led to its one regeneration (10 kept before it).
- This goes into the L1 result as a named observation.

## 5. Code

- In the CODE_Z12_L1_A2A.sha256 file: z12_l1_a2.py (with words_a2, content_a2 and bigrams_a2; the author-set switch of 2b is
  prepared and inert for set "claude"), test_z12_l1_a2.py and run_z12_l1_a2_3070.sh.
  - The runner now scores every test*.jsonl in dataW (the Claude set and, after 2b, the GPT set) instead of `--files testD7F4W`.
- Tests: 34/34 with test_z12_pool_a1.py and test_z12_pool.py on 04.12.2026.
