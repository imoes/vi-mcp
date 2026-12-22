# Result of Amendment 2: GR-P on independently written wordings

**In short:** on 80 new wordings by an author who saw no training sentence, GR-P (the program arm) solves 71–77 % of the items, against 94 %
on family 4. The rule for "generalises to independently written wordings" is **not met in any seed**. The Z12 claim stays **"two held-out
wording families"**; Z12 itself is still met, because A2 was never part of its criterion.

Seven of the 80 wordings cause 65 % of all misread sentences.

Checks: the coordinator recounted before any output was read here (reported 2026-12-07, after 17:54Z). The frozen z12_l1_a2.py
(sha 36d27998…) and z12_l1b_slot_rule.py (0747b15a…) give the same counts.

## 1. The rule (Amendment 2, §8)

Same 600 fact sets as testD7F4 (depth 7), new sentences (testD7F4W). Counts are of 600.

| GR-P | seed 0 | seed 1 | seed 2 | holds |
|---|---|---|---|---|
| C1 on testD7F4W | 428 = 0.713 | 433 = 0.722 | 464 = 0.773 | |
| C1 on testD7F4 | 566 | 566 | 564 | |
| C1 ≥ 0.70 | yes | yes | yes | yes |
| at most 0.10 below testD7F4 | no (0.230) | no (0.222) | no (0.167) | **no** |
| in every slot, ≥ 8 of 10 wordings at C1 ≥ 0.70 | no | no | no | **no** |

Wordings at ≥ 0.70, per slot (of 10):

| | plain | join | filter | inv | union | neg | target | question |
|---|---|---|---|---|---|---|---|---|
| seed 0 | 7 | 4 | 7 | 6 | 5 | 7 | 6 | 3 |
| seed 1 | 9 | 6 | 8 | 6 | 6 | 7 | 7 | 8 |
| seed 2 | 10 | 8 | 8 | 8 | 9 | 7 | 8 | 9 |

This table says little about single wordings: an item holds several new sentences, so one bad sentence pulls down the good ones next to it.
§3 counts by sentence instead.

## 2. Beside the rule

| | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| D-P trace-valid on testD7F4W (testD7F4) | 100 (176) | 170 (244) | 96 (220) |
| items only GR-P : only D-P solves | 351 : 23 | 289 : 26 | 374 : 6 |
| GR-P first try | 422 | 426 | 454 |
| repair: fixes / breaks | 26 / 20 | 17 / 10 | 21 / 11 |
| C1 with another item's report ("perm") | 423 | 434 | 465 |
| budget hits, GR-P / D-P | 0 / 3 | 0 / 33 | 0 / 3 |

- GR-P stays far ahead of the prose arm.
- The repair loop is again not shown to help: another item's report works as well as the item's own.
- D-P seed 1 took 48 min against 24 and 21. It has 33 budget hits and 21 out-of-memory batch splits, against 3 hits and 6 or 3 splits;
  that probably explains it.

## 3. Which sentences are misread (post hoc, first try)

Each rule sentence is one use of its wording, distractors included. It is right if clingo gives the generated clauses the gold clauses' extension
on 20 random fact sets, with every other relation given (z12_l1_a2_wordings.py). Wrong: 1,020 of 12,558 uses (8.1 %). In 66 of the 80 wordings
at most 10 % of the uses are wrong.

These seven are misread in at least 10 % of their uses in **all three** seeds, and make up 663 of the 1,020:

| wording | wrong, seeds pooled | usually written as |
|---|---|---|
| inv:7 "Something that receives an {A} arrow from a given node sends an {R} arrow to that node." | 162/162 | plain, not swapped |
| inv:2 "Whatever an item is {A}-linked to is {R}-linked back to that item." | 121/177 | plain, not swapped |
| join:0 "{R} is the composition of {A} followed by {B}." | 108/165 | plain or union |
| target:6 "Whatever is {L1}-linked from an item is {T}-linked from it. Further, …" | 77/165 | base clause lost, or a wrong relation |
| target:1 "Each {L1} connection counts as {T}. Extending a {T} connection by one {L2} step …" | 94/210 | base clause lost |
| join:3 "Something {A}-linked to anything that is in turn {B}-linked to a target …" | 65/147 | a filter, B used as a property |
| target:9 "Should {L1} connect a source to a target, {T} connects them. Should …" | 36/180 | base clause lost |

- **Inverse sentences are learned except for these two.** In the links, the other eight inverse wordings are right in 186, 190 and 192 of 192.
- **Part of the rest is seed noise:** 13 wordings are weak in one seed only (148 of the 1,020).
- **Union is not a weak slot here.** The slot rule counts 1.8, 4.4 and 4.8 % wrong, against 11.0 % on family 4 (RESULT_Z12_L1.md §3). That weakness
  belonged to family 4's one sentence.
- **Being far from the training sentences does not explain it.** Over the 80 wordings, word similarity (TF-IDF cosine) to the nearest training
  sentence of the slot is unrelated to the failure rate: Spearman −0.08, p = 0.48. Word similarity misses sentence structure, so this does not rule out a
  structural explanation.
- **Without the items that use one of the five worst wordings in a relation that matters,** C1 is 0.840, 0.868 and 0.880 (425 items).

## 4. Consequence for lever 1b

The frozen slot rule lets in **plain, join, inv, neg and target**; filter, union and question stay out. Wrong uses in failed items, seeds 0 / 1 / 2:

| plain | join | inv | neg | target | filter | union | question |
|---|---|---|---|---|---|---|---|
| 6.3 / 0.5 / 5.4 % | 12.4 / 19.3 / 6.9 % | 15.4 / 13.2 / 14.0 % | 1.1 / 5.9 / 7.0 % | 14.5 / 15.0 / 7.3 % | 4.2 / 1.7 / 1.7 % | 1.8 / 4.4 / 4.8 % | 2.7 / 0.3 / 0.3 % |

So lever 1b may run. Whether it does is the user's decision (PREREG_CT_Z12_L1B.md).

## 5. Limits

- Author and verifier are Claude models, like the authors of families 0–4. A2 tests other wordings, not another author family.
- Ten wordings per slot, one depth (7), one model size.
- "info" after a repair could not be recounted: the frozen eval does not store repaired programs.
- §3 was planned after the recount. Nothing in it is a test.

## 6. Reproduce

`z12_l1_a2.py analyze dataW W=BASE…` → results_z12/analysis_z12_l1_a2.json; z12_l1b_slot_rule.py → z12_l1b_slots.json; z12_l1_a2_wordings.py →
z12_l1_a2_wordings.json; z12_l1b_planning.py (similarity) → z12_l1b_planning.json.

| file | sha256 |
|---|---|
| GRP_s0.json | 3f8a25043e49b1d7613d354e1ca16c927416ebf900e48b3bb810bbfe6c4a95af |
| GRP_s1.json | e0fb18fb6e78841ca4bc7b3fbf6237e255430dc0cdc9eab9c908016da6caba6d |
| GRP_s2.json | b36ae2abea3c10f611d10c375ed777b90525e55515d076ee7432b80ec9ac5595 |
| DP_s0.json | 17a3c706aacb184fd26721637edf8f1a0926ed2f2bab7ce7860f99e039d42f4b |
| DP_s1.json | d23090c80e908cb4d242a9071dbd81969f82002e56bc15065377b7c6642992e0 |
| DP_s2.json | b696117d2f08ef5fa38b15f911a0607da475db7a1b592dcb8a961a1e6a4eca35 |
