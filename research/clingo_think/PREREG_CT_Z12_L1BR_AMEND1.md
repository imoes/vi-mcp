# PREREG CT Z12 lever 1b, repair, Amendment 1: more sentences before the connector rule may stop the run

**Status: FROZEN** by PREREG_CT_Z12_L1BR_AMEND1.sha256, before any sentence of the new test or pool exists and before any Qwen4 call. It answers the coordinator's check of
d8d79caa: in a simulation with parts of stage 1's pool, 47 of 60 runs would have stopped before training and so ended the lever untested. The cause is
small pools: a sentence that is alone in its frame counts 4.5 %, so one sentence can make a word one-sided.

## Changes (z12_l1br_a1.py replaces `pool` and `final` of z12_l1br.py)

1. **Up to three top-up rounds.** If the connector rule leaves a form below 30 new sentences or 8 frames, Qwen4 writes more for that form **and** the other
   form of its pair: again two calls per frame and up to 5 more sentences per frame, with the same filters and checks.
   - For a form that lacks connectors its partner has, the prompt adds: "Where it fits naturally, use one or more of these words: …". This spreads a connector instead of
     removing it.
   - After each round the rule runs again over **all** candidates, also those dropped before.
   - The loop sees only sentences and their counts, no output of a trained model. So it opens no second try.
2. **One-sided sequences are only reported.** Nothing shows that they matter.
3. **A pool that is too small after three rounds is "not tested".** The lever does not end; the user decides. Failed conditions 1–4 (§5) still end it, and
   so does a test slot with fewer than 10 wordings.

Unchanged: 2 %, the ratio of 10, the exempt words, §4's test, §5's rule, and that each rule sentence of GR-P2 is new with probability 1/2.

## Added limit

A test of 40 Gemma sentences may contain none of the kind that broke. A pass would not exclude other broken sentences.

## Cost

Each round adds up to four slots, 10 min each (Schätzung from stage 1: 49 min for five), so at most 2 h of Qwen4.
