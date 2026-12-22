# PREREG CT S1 part A — Amendment 1: generation budget from the longest GOLD target (written 25.11.2026 09:10 UTC)

Status: frozen with its own sha256 (PREREG_CT_S1_AMEND1.sha256) and commit BEFORE any scored data: no part-A training run has
started (the kit repository had no results/ct-s1a-3060/ and no peer status entry when this was found, 09:08 UTC). Found by the
author while building part B; the coordinator stopped the hand-over of the 3060 start until this amendment is pushed.

## The error
PREREG_CT_S1 (Evaluation) set the budget per call to 2 × the arm's longest TRAINING target. Training has depths 1–3 only, but a
correct answer at depth 7 is longer. Measured on the frozen data (tokens of s1a_train.tokens, +1 for <eos>):

| arm | longest training target | longest gold target over dev/testI/testD5/testD7 | old budget | new budget |
|---|---|---|---|---|
| D | 76 | 170 (testD7) | 152 | 340 |
| F | 743 | 773 | 1,486 | 1,546 |
| G, GR | 169 | 283 | 338 | 566 |

With the old rule a CORRECT depth-7 derivation (up to 170 tokens) could not fit D's budget of 152: D would have failed testD7 by
construction, and S1-H1 (G > D on testD7) would have held for a reason unrelated to the question.

## The change
Budget per call = 2 × max(longest training target, longest gold target of the arm over the eval files dev, testI, testD5, testD7)
(s1a_eval.py; the gold target of GR is its G program). Computed from the data, never from model outputs. Everything else unchanged.

## Is the rule fair across arms?
Each arm gets the same RELATIVE headroom: exactly 2.0 × its own longest correct answer (for every arm the maximum is a testD7
item). Absolute budgets differ because the correct outputs differ in length (F must copy the facts), which is part of what the arms
compare and is reported. No arm is favoured in H1/H2 (D and G "none" are one call each at 2.0 × their own longest correct answer).
GR "rep" may use up to 3 calls and so more total tokens than "none"; that is the subject of H3, within one arm, and H4 holds the
calls constant ("rep" vs "perm").

## Part B
The same rule is used from the start in part B (s1b.py audit: max_test_gold_tokens), written before PREREG_CT_S1B is frozen.
