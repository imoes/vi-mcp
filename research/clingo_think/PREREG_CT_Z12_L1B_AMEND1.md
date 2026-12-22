# PREREG CT Z12 lever 1b, Amendment 1: one paragraph added to the test author's prompt

Written 2026-12-08 09:31 UTC, frozen by PREREG_CT_Z12_L1B_AMEND1.sha256. No adapter has seen any sentence, and no sentence has reached the checker.

**What happened.** Gemma loaded (14 s) and wrote round 1 under the frozen prompt: 200 sentences. The filters dropped all of them as "placeholders or
syntax": Gemma names the things X, Y and Z although the prompt forbids it. Rounds 2 and 3 use the same prompt, so the lever would
most likely have stopped for a reason that has nothing to do with its question. They were not run.

**Change.** The author prompt gets this paragraph at its end (z12_l1b_test_a1.py):

> Important: X, Y and Z are only the notation of the rule above. A sentence in which X, Y or Z appears is thrown away. Refer to the things in ordinary
> English words of your own choice.

It suggests no words. The seeds get the tag "a1", and the three rounds start again in a new work directory. Round 1 of the frozen prompt stays stored
(author_r1.json, sha256 dcb19d60…) and is not used; the RESULT reports it. Filters, checker, minimum counts and everything else stay frozen.

**Pilot,** on filter and union, which are not slots of this lever (80 sentences, one call each): 80 of 80 pass the placeholder rule; 33 and 18 of 40 pass
all filters. The checker was not asked.

**Limit seen in the pilot:** some sentences leave the direction open ("between two points"). They stay only if the checker reads them as the rule.
