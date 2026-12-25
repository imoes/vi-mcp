# Result of EI stage B (Qwen3-0.6B): reading R2, SFT on gold at equal total trained tokens beats expert iteration; §6 hand check complete, 0 false positives

**In short:**
- **Reading R2:** "SFT on gold at equal total trained tokens beats EI". H1 is refuted, and the opposite is significant.
  - Pooled over 3 seeds, b − a_tot is **−7.373 points**. b alone is right on 1 item and a_tot alone on 218, of 2,943.
    The exact two-sided sign test gives p = 5.2e-64, against α = 0.025.
  - b is ahead of a_tot in **0 of 3 seeds**.
  - **All three falsifiers fire:** the difference is negative; 0 < 3 seeds ahead; b's confident-wrong rate is +7.204 points
    above a_tot's, against Y = 2.
- **H1c is not tested.** By the fixed sequence it is tested only if H1 holds (row H1c-3).
- **Valid.** G1: all seeds complete. G2: audit2 refuses **0 of 10,105** kept self-generated programs of b and c′, against a limit of
  50.525. Gate T: 0 greedy time-outs in all 15 arm–seed cells.
- **§6 hand check complete:** **0 false positives**, so no G3.
  - Code-side counter-example search: 90 programs, 0 counter-examples, 0 search time-outs.
  - Train side: 60 of 60 kept programs have the same answer cone as gold.
  - Blind side: 30 of 30 entries agree, read by hand on 2026-12-25 and cross-checked by code afterwards.
- **Status wording, approved by the coordinator on 2026-12-25:** "R2, recounted, §6 complete (hand check: 0 false positives)".

**Pre-registration:**
- PREREG_CT_EI_B.md, FROZEN 14.12.2026 at commit 2a01c081 (branch clingo-think); sha256 e67d8655… (PREREG_CT_EI_B.sha256).
- Code pins in CODE_CT_EI_B.sha256, and all match the files at this commit:
  - run_ei_b.py 170c549c…;
  - ei_b_verify.py 1e33df42…;
  - ei_b_score.py 94564957…;
  - ei_b_handcheck.py 274e2644….
- Engine: clingo 5.8.3.

## Run

- **Host:** the RTX 3070 host ran all three seeds in sequence, by the user's decision of 14.12.2026 (prereg §7).
- **Time:** 2026-12-14T12:35:54Z → 2026-12-17T04:03:51Z, 63.47 h, 3 seeds DONE.
- **Run outputs:** each seed has its own SHA256SUMS (s0 37b44820…, s1 1491eec4…, s2 73f84160…).
  - The coordinator recounted each seed's outputs.
  - On 2026-12-17 at 06:08:43Z, just before its independent recount, the coordinator checked every file of each seed against
    these sums with `sha256sum -c`. All were OK.
  - Correction, made before export: the first version of this file (98605b42) said the scorer recount itself checked the sums.
    The coordinator's transcript shows the check ran just before it.
  - On 2026-12-21, after the data directory moved, the pin check was run again: 14 of 14 OK for each seed.

## Counting

- **Scorer:** the CT session ran the frozen ei_b_score.py on the CPU host, 2026-12-17T04:07:41Z → 06:07:20Z (date -u). It ended
  with exit 0 and an empty stderr.
  - Output: ei_b_score.json, sha256 c5f9e9621707338be28706964fa730d649ed42da0590a7810f120f514523281b (4,286 bytes).
  - The CT session sent the sha and the verdict fields verbatim to the coordinator and kept the verdict out of the paper and the
    VI.
- **The coordinator's independent recount** (session d3, script eib_recount.py b51213be…, 06:09:57Z → 06:36:49Z, output
  recount.json 6f2a2604…) is identical on every decision field.
  - It used the frozen verifier only as the measuring instrument. Exclusion, uninformative removal, classes, G1, gate T, G2,
    the exact sign tests in Fraction arithmetic, the falsifiers and the reading were its own code.
  - pass@8 and entropy were not recounted, because they are reported only.
- **Blind items:** 1,000 in the file. Item ei-blind-BF4-D5-0 is excluded as seen (prereg §4, decided before any result), and 18
  are removed as uninformative. So **981 are scored per seed**, 2,943 pooled. X = 2.6 points holds at this n (prereg §4).

## Decision rows (prereg §5)

| Gate / row | Finding | Applies? |
|---|---|---|
| G1 | all 3 seeds finished; every arm has every scored item; the outputs pass the coordinator's hash recount | no |
| G2 | 0 of 10,105 audit failures (0 time-outs), limit max(5, 0.5 %) = 50.525; no forbidden construct | no |
| G3 | §6 hand check: 0 false positives (below) | no |
| R1 | falsifiers 1, 2 and 3 all fire | no |
| **R2** | pooled b − a_tot = −7.373 points < 0, and two-sided p = 5.2e-64 < 0.025 | **yes** |
| H1c-3 | R2 holds, so H1c is not tested | yes |

**Gate T:** 0 greedy time-outs in every arm and seed, so no named limit arises from it.

## Accuracy (greedy first try, stage-B verifier, n = 200; 981 items per seed)

| seed | start | a_tot | a_fin | b | c′ |
|---|---|---|---|---|---|
| s0 | 0.4597 (451) | 1.0000 (981) | 0.9990 (980) | 0.9837 (965) | 0.9806 (962) |
| s1 | 0.3955 (388) | 0.9990 (980) | 1.0000 (981) | 0.8665 (850) | 0.9980 (979) |
| s2 | 0.4597 (451) | 1.0000 (981) | 1.0000 (981) | 0.9276 (910) | 0.9439 (926) |

- The counts in brackets are accuracy × 981.
- The start counts equal the hand-check tool's per-depth start counts (s0 218 + 233, s1 181 + 207, s2 217 + 234). That is a
  positive control between the two tools.
- c′ is listed because §4 reports accuracy per seed and arm. **No c′-against-b comparison is made or read** (H1c-3).

**H1, b against a_tot, per seed** (exact two-sided McNemar test, reported):

| seed | b only | a_tot only | p | b ahead |
|---|---|---|---|---|
| s0 | 0 | 16 | 3.1e-5 | no |
| s1 | 1 | 131 | < 1e-6 | no |
| s2 | 0 | 71 | < 1e-6 | no |
| pooled | 1 | 218 | 5.2e-64 | 0 of 3 |

The scorer prints the per-seed p of s1 and s2 as 0.0, which means the value is below its printing precision.

## Reported only (readings fixed in prereg §5)

- **b against a_fin (equal final steps):** b only 1, a_fin only 218, −7.373 points, p 5.2e-64, 0 of 3 seeds ahead.
  - b does not beat a_fin, so the report gives the numbers only.
  - These are the same pooled counts as b against a_tot, by a different split. This was checked by arithmetic before the recount,
    not as a copy error:
    - b's 218 misses (16 + 131 + 71) are right in both controls;
    - the single "b only" item is a_tot's one miss (s1) in one comparison and a_fin's one miss (s0) in the other.
- **a_tot against a_fin (steps on the same gold data):** 1 against 1, 0.0 points, p 1.0. So "steps matter" is not read. Both
  controls are at the ceiling.
- **Against start:**
  - b − start = +48.760 points (1,439 against 4);
  - a_tot − start = +56.133 points (1,652 against 0).
- **Depth strata, b against a_tot:**
  - depth 5: −7.604 points (1 against 113 of 1,473), p 1.1e-32;
  - depth 7: −7.143 points (0 against 105 of 1,470), p 4.9e-32.
- **pass@8** on the seeded 200-item subsample per seed (199 items if the seen item fell into it; prereg §4):

  | seed | start | a_tot | a_fin | b | c′ |
  |---|---|---|---|---|---|
  | s0 | 0.5333 | 1.0 | 1.0 | 1.0 | 1.0 |
  | s1 | 0.5838 | 1.0 | 1.0 | 0.9797 | 1.0 |
  | s2 | 0.5279 | 1.0 | 1.0 | 0.9949 | 1.0 |

- **Mean sample token entropy:**
  - start 0.0063–0.0101;
  - a_tot and a_fin ≤ 0.0001;
  - b 0.0122–0.0177;
  - c′ 0.193–0.199.

## §6 hand check

- **Tool:** frozen ei_b_handcheck.py (274e2644…), run on the CPU host after the coordinator's recount message (from about
  06:40Z on 2026-12-17).
  - Output: ei_b_handcheck.json, sha256 e4907e60e786a11854766a010ee5ec44c614f20f46e66da851cf4bb0b15aebd2.
  - Contents: 90 items, counter_examples_found 0, search_timeouts 0. The coordinator confirmed these counts.
- **Set 1 is empty.** The start adapter solves blind items at both depths on every seed:
  - s0: 218 of 491 at depth 5, 233 of 490 at depth 7;
  - s1: 181 and 207;
  - s2: 217 and 234.
- **Set 2, per seed s0 / s1 / s2:**
  - b right, a_tot not: 0 / 1 / 0;
  - c′ right, b not: 9 / 10 / 10;
  - kept b: 10 / 10 / 10;
  - kept c′: 10 / 10 / 10.
  - So 30 blind entries and 60 train entries.
- **Code-side counter-example search:** 2,000 dense fact sets per program under tag "ct-ei:B:hand". It found 0 counter-examples and
  0 search time-outs.
- **Train side (60 kept programs):**
  - Read with cone.py (65eab9d8…; committed as research/clingo_think/ei_b_cone.py in the commit after this result). cone.py canonicalises rules and compares the dependency cone of
    answer/1 with gold's.
  - **60 of 60 have the same answer cone as gold.** So there is no false positive on the train side.
  - Entries 0, 17 and 36 were also read in full by eye.
  - The coordinator's semantic recount agrees:
    - script offcone_recount.py ce69a4bc…, output offcone_recount.json a2930da4…;
    - 200 dense fact sets per entry from the frozen generator under its own tag "coord:offcone";
    - 0 cone differences.
- **Blind side (30 entries):**
  - Read by hand on 2026-12-25 after the user's own yes in the CT session's window. Recorded in
    results_ei/ei_b_blind_handread.md (b0bd4142…, commit d0e4cde1).
  - **30 of 30 agree:** the cone rules equal gold's, and gold's cone rules agree with the problem prose. There were 0
    counter-examples and 0 unclear entries.
  - 17 of 30 programs are identical to gold. 13 of 30 differ only outside the cone.
  - Two checks, both named:
    - **mechanical cross-check** ei_b_blind_xcheck.py (360dd465…), run after the hand table was written. Cone rule sets are
      identical 30 of 30; answer/1 is equal on each entry's own facts 30 of 30; the off-cone heads are the same as in the hand
      table;
    - **the coordinator's independent recount** of d0e4cde1, with its own statement split, cone walk and clingo 5.8.3 answers,
      on 2026-12-25. It gives the same counts: 30 entries, cone identical 30/30, answer/1 equal 30/30, whole program identical
      17/30, off-cone differing 13/30.
- **Spent set:** **blind_BF4 was read by hand on 2026-12-25 through these 30 entries, and can never again be used as a blind set
  for the CT strand.** Nothing may be built, calibrated or frozen on it. The note blind_BF4.SPENT.md lies next to the file in the
  data root.

## A descriptive finding on the train side: wrong rules outside the answer cone

- **37 of 60 (61.7 %)** kept self-generated programs, which the verifier and audit2 accepted, derive something different from gold
  for a predicate outside the answer cone.
  - cone.py and the coordinator's semantic recount give the same 37 ids.
  - cone.py was run again on 2026-12-25 on train_side.json (b80f3312…): 60 cone-same, 37 off-cone different.
- **By rule head** (94's count, not recounted by the coordinator), there are 55 differing heads across the 37 programs:
  - 36 are a union written as a conjunction;
  - 18 are a direction flip;
  - 1 is a missing union branch.
- **Why it can happen:** the verifier and audit2 judge answer/1 only. By design they cannot see anything outside the cone. This is
  a limit of the measuring instrument, measured on train data, and not a false positive by §6's definition.
- On the blind side the same kinds occur in 13 of the 30 read entries. That is a descriptive tally only, not an analysis.
- **Hypothese,** not tested: b and c′ learn these wrong translations from their own kept programs, which could contribute to b's
  218 misses.
  - Testing it would need blind content, and blind_BF4 is now spent.
  - So the test would be a new registered analysis on a new blind set, and only with the user's yes.

## Corrections

- **Off-cone count:** the CT session first reported 38 of 60 (63 %). The coordinator corrected it to **37 of 60 (61.7 %)** on
  2026-12-17 around 07:40Z, and the CT session confirmed it from its own cone.py output (`grep -c "off-cone diff"` = 37). The
  error was a hand count of the printed list.
- **Seen blind item:** this deviation is named in prereg §4 and was not caused by the run. Before the freeze, the first ~1,500
  bytes of blind_BF4.jsonl, which hold item ei-blind-BF4-D5-0, were printed while checking the format. That item is excluded from
  every arm and seed.
- **No other number in this result was corrected.**

## Interpretation (Hypothese, not part of the frozen reading)

- **The control is at the ceiling.** a_tot is 0.999–1.000 on every seed. H1 needed b ≥ a_tot + 2.6 points, which was impossible
  once a_tot saturated. The informative part of the result is the **direction** and its size, b 7.4 points below a_tot, not
  the failed H1.
- **This repeats EI-A1's pattern.** There, more steps on gold gave +24.5 points and EI's gain was about a tenth of that
  (RESULT_CT_EI_A1.md). Here, at equal total trained tokens, gold SFT reaches the ceiling and EI does not.
- **b's spread across seeds is large:** 965, 850 and 910 of 981. Its misses are concentrated, not uniform. The hand check
  explains none of them, because it looks only at items b gets right.

## Limits

- **One task family,** family 4 at depths 5 and 7, in distribution. One base model, Qwen3-0.6B, with three start adapters.
- **The ceiling of both controls** makes the size of b's deficit the only measured quantity. Whether EI could ever beat gold SFT
  on harder data is not tested.
- **The instrument judges answer/1 only.** Wrong rules outside the cone are invisible to the verifier, to audit2 and to the
  primary metric. On the train side they are frequent (37 of 60, above).
- **Verifier and audit draw from the same family of random worlds** (named in RESULT_CT_EI_A1.md). The hand check's code search
  uses a third tag of the same generator.
- **blind_BF4 is spent.** Any follow-up needs a new sealed blind set.
- **pass@8 and entropy were not recounted** by the coordinator; they are reported only.
