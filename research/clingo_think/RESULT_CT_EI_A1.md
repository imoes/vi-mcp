# Result of EI-A1 (stage-A rerun, Amendments 1 and 2): valid; H1 holds at the minimum seed count; H1c does not hold; more steps on gold data give far more (reported only)

**In short:**
- **Valid.** The frozen audit2 (PREREG_CT_EI_A_AMEND1.md §1.3) checked all 17,050 kept self-generated programs of b and c′. It
  refused 0, against a limit of max(5, 0.5 %) = 85.25.
- **H1 (b against a) holds.**
  - The pooled difference is **+2.263 points**: b alone is right on 595 items, a alone on 414, of 8,000. The exact sign test
    gives p = 1e-8 at α = 0.025.
  - b is strictly ahead in **5 of 8 seeds**, which is exactly the frozen minimum for S = 8.
  - No falsifier holds. Falsifier 1 needs the difference to reach X = 1.6 points, and it does. Falsifier 3 does not trigger:
    b's confident-wrong rate is +0.412 points above a's, against Y = 2.
- **H1c (c′ against b) does not hold.** The pooled difference is +1.975 points (578 against 420, p = 6.4e-7), but c′ is ahead in
  only **4 of 8 seeds**, so falsifier 2 holds.
- **Reported only, and the main limitation.** Arm a2 is trained on the same gold rows as a, for as many total steps as b1 + b2.
  - a2 beats a by **+24.488 points** (2,171 against 212, ahead in 6 of 8 seeds).
  - a2 beats b by **22.225 points** (b against a2: 220 against 1,998; b ahead in 2 of 8).
  - By the reading fixed in Amendment 1 §3 before the data, this is read as **"steps matter", not "gold matters"**, and the
    report says: **EI beats SFT at equal final steps, not at equal total steps.**
  - The gain of expert iteration over gold SFT is about a tenth of what more steps on the gold data give. This comparison was
    not a decision test.

**Pre-registration:**
- PREREG_CT_EI_A.md (9bee361f…);
- PREREG_CT_EI_A_AMEND1.md (5b4db49d…) and PREREG_CT_EI_A_AMEND2.md (2a6d7a76…), both frozen at 0fd39c16 (2026-12-11);
- code pins in CODE_CT_EI_A1.sha256: run_ei_a1_3060.py 5e189301…, ei_a1_score.py 571c89af…, ei_verifier.py 33ab5f1f….

## Counting

- **The coordinating session counted first** with the frozen ei_a1_score.py. Its output, ei_a1_coord.json, has sha256
  33b10a41cc8eff6f8379ed7f22bec7cdca84d8d3b466771cccefe523d25180b7.
- **The CT session then recounted** with the same command and inputs, from 2026-12-13 11:07:14Z to 12:31:04Z (date -u). The
  run had a memory cap of 8 GB, 4 threads and nice 10, and ended with exit 0 and an empty stderr.
  - Its output, ei_a1_94.json (6,943 bytes), has the **same sha256**. The CT session sent that hash before reading any number,
    and the coordinator confirmed the two files byte-identical with cmp at 12:31:16Z.
  - Correction: the CT session first reported the start as "about 12:07Z", read from the local clock of `uptime`. The
    coordinator corrected it, and the session's own date -u line confirms 11:07:14Z.
- **Inputs:**
  - blind2_A13.jsonl 8eaff68c…, train_A13.jsonl 7cc3912f…;
  - results: vi-ft-kits, results/ct-ei-a1-3060 (run outputs 018fe00, README 27f5db0). Its SHA256SUMS (e7308bd6…) checks
    148 of 148 OK, verified by both sessions; SHA256SUMS_WEIGHTS is 63b4daeb….
- **Pre-check E:** precheck_e.json de4accb1…; seeds_a2.json (the pins of G_s10 … G_s19) 7b69fe7c….

## Hand check (PREREG_CT_EI_A §4)

- **The rule**, unchanged by both amendments: every blind item that a final model solves although its start checkpoint solved
  nothing at that depth is inspected by hand before any report.
- **The frozen scorer does not do this,** so the CT session ran it as a separate tool before any report:
  - ei_a1_handcheck.py (8e44588d…), run 12:34:07–12:36:30Z;
  - output results_ei/ei_a1_handcheck.json (4742cbd0…);
  - it uses the scorer's own classification: verify_informative through PersistentVerifier, and a budget hit is never
    correct.
- **Outcome: the set is empty.** On every eligible seed, the start model solves at least one blind item at every depth.
  - The smallest count is 29 of 333 (s1, depth 3). blind2 has depths 1–3, with 334, 333 and 333 items.
  - So no item falls under the rule, and nothing had to be inspected.
- **Positive control:** the tool's per-depth start counts add up to the scorer's start accuracy on all 8 seeds (for example
  s0 134 + 138 + 146 = 418 → 0.418).
- **A first start at 12:33:45Z crashed** before writing anything: the spawn start of PersistentVerifier needs a
  `__main__` guard, which the tool lacked. Fixed and rerun.

## Pre-check E and the seed cap (Amendment 2 §2–§3)

E ran on 2026-12-11 from 15:50:17Z to 15:56:09Z. Every G_sN answered the 200 questions of elig_A13 greedily; eligible means an
accuracy of at most 0.90.

| seed | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| correct of 200 | **83** | **22** | 199 | 200 | 187 | 200 | 200 | 200 | 199 | **27** |

| seed | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
|---|---|---|---|---|---|---|---|---|---|---|
| correct of 200 | **25** | **128** | 196 | **29** | 196 | 200 | 192 | **24** | 192 | **156** |

- **Eligible:** 0, 1, 9, 10, 11, 13, 17 and 19, so **S = 8**. That is 3 eligible of the old ten and 5 of the new ten.
  - The cap (more than 10 eligible → the 10 lowest seed numbers) did not apply, and all 8 ran.
  - The expectation was S ≈ 6 (Schätzung, Amendment 2 §3), and the Hypothese "s0, s1, s9" for the old seeds held.
- **Frozen values at S = 8** (Amendment 2 §4): X = 1.6 points, b ahead in at least 5 seeds, Y = 2 points.

## Greedy accuracy on blind2_A13 (1,000 items per seed; the primary metric)

| seed | start | a (gold SFT, equal final steps) | a2 (gold SFT, equal total steps; reported only) | b (EI, 2 rounds) | c′ (EI + variants) | b only / a only | c′ only / b only |
|---|---|---|---|---|---|---|---|
| s0 | 0.418 | 0.874 | 0.998 | **0.986** | 0.998 | 124 / 12 | 13 / 1 |
| s1 | 0.107 | 0.116 | 0.115 | **0.117** | 0.116 | 67 / 66 | 80 / 81 |
| s9 | 0.117 | 0.168 | 0.750 | 0.137 | 0.157 | 85 / 116 | 92 / 72 |
| s10 | 0.127 | 0.126 | 0.990 | **0.130** | 0.129 | 49 / 45 | 105 / 106 |
| s11 | 0.605 | 1.000 | 1.000 | 1.000 | 0.999 | 0 / 0 | 0 / 1 |
| s13 | 0.150 | 0.650 | 1.000 | **0.758** | 0.867 | 142 / 34 | 137 / 28 |
| s17 | 0.125 | 0.129 | 0.130 | **0.139** | 0.132 | 102 / 92 | 97 / 104 |
| s19 | 0.833 | 0.892 | 0.931 | 0.869 | 0.896 | 26 / 49 | 54 / 27 |

**Bold** marks the five seeds where b is strictly ahead of a. A tie is not ahead (s11).

## Decision rows

| hypothesis | falsifier 1: difference ≥ X and p < α | falsifier 2: seeds ahead ≥ 5 | falsifier 3: confident-wrong difference ≤ Y | verdict |
|---|---|---|---|---|
| H1, b − a (α 0.025) | +2.263 ≥ 1.6, p 1e-8: not triggered | 5 of 8: not triggered | +0.412 ≤ 2: not triggered | **holds** |
| H1c, c′ − b (α 0.05) | +1.975 ≥ 1.6, p 6.4e-7: not triggered | 4 of 8: **triggered** | −0.25 ≤ 2: not triggered | **does not hold** |

- **Per-seed McNemar for H1** (reported): s0 and s13 favour b (p printed as 0.0 by the scorer); s9 (p 0.034) and s19 (p 0.011) favour a.
  - s1 (67 / 66), s10 (49 / 45) and s17 (102 / 92) count as ahead under the frozen rule, but their own tests are far from
    significant (p 1.0, 0.76 and 0.52).
  - H1 therefore holds at the minimum seed count, and three of its five seeds lead by 1, 4 and 10 items. This is a description,
    not a new rule.
- **H1c per seed:** c′ is ahead in s0, s9, s13 and s19, and behind in s1, s10, s11 and s17.

## Reported only

- **Steps** (Amendment 1 §3). a2 and a differ only in the step count (about 2,000 against about 1,000), the token target and the
  length of the cosine schedule; their first batches are equal.
  - a2 − a = +24.488 points (p printed as 0.0 by the scorer), ahead in 6 of 8 seeds.
  - The gain sits in s9 (0.168 → 0.750), s10 (0.126 → 0.990), s13 (0.650 → 1.000) and s0 (0.874 → 0.998).
  - On s1 and s17 no arm moves far from its start (0.107–0.139).
  - b − a2 = −22.225 points; b is ahead of a2 only in s1 and s17.
- **Strata of b − a:**
  - weak {s0, s1, s9}: +2.733 points (276 against 194), ahead in 2 of 3;
  - strong (the other 5): +1.98 points (319 against 220), ahead in 3 of 5.
- **pass@8 on the seeded 200** (start / a / a2 / b / c′):
  - s9: 0.635 / 0.59 / 1.0 / 0.61 / 0.665;
  - s10: 0.69 / 0.665 / 0.99 / 0.67 / 0.61;
  - s13: 0.635 / 0.925 / 1.0 / 0.965 / 0.985.
  - The other seeds are in ei_a1_94.json.
- **Sampling hits per round** (run_ei_a1.log; questions with at least one accepted program, of 1,000; rounds r1 / r2 of b /
  r2 of c′):
  - s0 883 / 995 / 990; s1 423 / 512 / 412; s9 652 / 634 / 608; s10 657 / 643 / 596;
  - s11 869 / 1,000 / 1,000; s13 629 / 1,000 / 933; s17 633 / 632 / 568; s19 789 / 917 / 883.

## Run conditions (named, not decisive)

- **Run time** (run_ei_a1.log, RTX 3060, torch 2.7.1+cu128, clingo 5.8.3):
  - start 2026-12-11 15:49:50Z; E done 15:56:09Z;
  - s0 … s17 done by 23:36:04Z;
  - s19 started 23:36:04Z. Its last line before the interruption is from 2026-12-12 00:25:30Z, as arm a2 began.
- **Process deviation** (results README, 27f5db0):
  - A Windows Update restart at 2026-12-12 00:29:06Z (System event 1074) interrupted the run in seed 19.
  - On the user's decision, the run resumed on 2026-12-13 at 09:18:04Z with the runner unchanged.
    - s19's saved arms b1, c1, b2, c2 and a were reused; a2 was trained and all five evaluations ran.
    - E was reused from precheck_e.json and gave the same list; s19 was done at 09:38:33Z.
  - gpu_log.csv has a gap from 00:28:15Z to the restart.
  - The 12-hour frame was not exceeded: about 8.7 h before the interruption and 0.3 h after. STOP-EI-A1.md was not needed.
- **Token match:** arms a and a2 lie within 0.09 % of their targets in every seed. The frozen tolerance is ±2 %.
- **Seeds are not bit-reproducible from their recipe.**
  - The slot-1 stack check retrained G_s0 on the same RTX 3060 to step 201. Its losses were 5.18505 / 0.73939 / 0.41164 at
    steps 0 / 100 / 200, against the stored 5.18505 / 0.73937 / 0.42650.
  - The difference at step 200 is 0.01486, inside the tolerance of 0.05, so the check passed. But even the same card and recipe
    do not give the same weights.
  - So G_s0 … G_s19 are identified by their sha256 pins, not by their recipe. Every seed of this run passed its pin.
- **External GPU sharing during G_s14** (slot 1; diary 2026-12-11 15:49:11Z):
  - G_s14 took 2,699.8 s against 1,383–1,391 s for the other new seeds. gpu_log.csv shows 11,899–11,901 MiB in use and lower
    power from 13:07Z to 13:46Z. That another process shared the card is a Hypothese.
  - G_s14 was not eligible (196 of 200 in E), so it is in no arm of this run. Its weights enter only through E, which reads
    nothing but the pinned weights.

## Limits

1. **More steps on gold data give far more than expert iteration** (reported only, above). H1 compares at equal final steps, as
   frozen. At equal total steps, EI loses by 22 points. Whether EI would still add anything on top of a2's step count is
   untested.
2. **H1 holds at the margin.**
   - 5 of 8 seeds is the frozen minimum, and three of those five lead by at most 10 items.
   - The pooled effect comes mostly from s0 (+112 net) and s13 (+108 net).
   - Two seeds favour a significantly: s9 and s19.
3. **The verifier's family limit** (Amendment 1 §1.2, quoted): "'semantically different' is decided on audit2's sets, which come
   from the same family of random worlds as verify_informative's. A mutant that differs from gold only outside that family stays
   invisible to both, so the escape rate says nothing about such mutants." The audit's 0 failures carry the same limit.
4. **The power model's discordance is optimistic** (Amendment 1 §2). X = 1.6 assumes discordance 0.20. Here a and b disagree on
   1,009 of 8,000 items (0.13 pooled), but on single weak seeds the disagreement differs widely.
5. **In distribution only:** blind2 has depths 1–3 like the training questions. Nothing here is about depth 4 or more
   (PREREG_CT_EI_A §4).
6. **One draw:** one blind set, one sampling seed per round, 8 start models.

## What follows

- **Stage B** (PREREG_CT_EI_DRAFT.md §11; code 049f4d11) was to be decided only after this recounted result. That decision is
  the user's.
- **The GRPO reopening rule** (draft §8) needs its own measurement and the user's yes (PREREG_CT_EI_A §5).
