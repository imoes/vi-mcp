# PREREG CT Z12 lever 1b, repair, Amendment 3: the stress set's union prompt

**Status: FROZEN** by PREREG_CT_Z12_L1BR_AMEND3.sha256, before any call under it and before any adapter has seen a stress sentence. Agreed with the coordinator. It is the last
change to the stress set, which is reported only.

**What happened:** under Amendment 2's prompt union got 0 usable wordings of 40 in each of rounds 1 and 2. Without "or", Gemma writes one sentence per branch of the
rule, so a placeholder is missing. (Round 3 of that prompt was run as well; the result note reports all three.)

**Change (z12_l1br_a3.py), for union only:** the author prompt ends with

> The two rules belong together. Every line states both of them, so every line contains {A}, {B} and {R}: one sentence, or two short ones.

A new work directory, the seed tag "stress3", three rounds. Filters, banned words, checker, counts and reading stay. Filter's wordings are those of Amendment 2. If union
still has fewer than 10 wordings, it is left out.
