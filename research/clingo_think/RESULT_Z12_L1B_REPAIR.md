# Result of lever 1b's repair (second and last try): FAIL on one guard, so lever 1b ends

**In short:** GR-P2, seed 0, **fails** the registered rule of PREREG_CT_Z12_L1BR.md §5, on condition 4 only.
- It keeps stage 1's gain and breaks no slot or wording. It also clears the old failure on testD7F4.
- But its C1 on testD7 is **579 of 600**. The bar is 586 (GR-P seed 0: 598, at most 0.02 below).
- By §6 anything but a pass ends lever 1b: no third pool, no changed limit, and seeds 1 and 2 are not asked for. This was the second failed try.
- The sentence fixed in advance applies: **varied wordings help where they are added; we found no version without harm.**

**Checks:**
- The coordinator recounted first, with its own code (`coord/p2_recount.py`, rescored with `s2_score.semantic`; 0 differences to the file flags), date -u
  2026-12-09T08:13:57Z.
- No output was read here before that. Then the frozen `z12_l1br.py verdict` (b9da9571…, at 72b04fa7) gave the same numbers:
  results_z12/l1br_verdict.json (67f01324…).
- Prereg: PREREG_CT_Z12_L1BR.md 8153869f… (d8d79caa), Amendments 1–3 (0384308e…, 3c4dd482…, 0805336c…).

**Run:**
- RTX 3070. Queue log: train, evaluation and probe 2026-12-09T05:31:27–08:06:36Z, exit 0; stress set 08:07:06–08:10:54Z, exit 0.
- Training: 750 steps, 12,000 rows, 7.83 M tokens, 5,228 s (train_done.json).
- Outputs (sha256, checked against the host's SHA256SUMS):
  - eval.json 2d680202…, probe.json fbcc4496…, train.log 7366a1e9…, train_done.json 58bbb46d…;
  - stress_P2.json 0f6820bf…; adapter 3746bbd9… (stays on the host).

## The registered rule (§5)

| condition | GR-P2 | bar | |
|---|---|---|---|
| 1 gain on testL1B against GR-Pr | first-try failures 22 vs 114 over 100 wordings; 0.807 removed; sign-flip p 0.00003 | p < 0.05, ≥ 1/3 removed | holds |
| 2 no slot broken (testL1B + testL1BR) | none; see the next table | no slot > 10 points worse | holds |
| 3 broken wordings | 0 of 140 | ≤ 2 | holds |
| 4a testT7 first try | 600 / 600 | ≥ 570 | holds |
| 4b testD7F4 C1 | 555 / 600 | ≥ 554 (GR-P s0 566) | holds by one item |
| **4c testD7 C1** | **579 / 600** | **≥ 586 (GR-P s0 598)** | **fails, 7 items short** |

First-try failures per slot, GR-P2 against GR-Pr, of 200 each (testL1B and testL1BR together):

| plain | join | inv | neg | target | filter | union |
|---|---|---|---|---|---|---|
| 0 / 7 | 0 / 2 | 21 / 25 | 1 / 41 | 0 / 39 | 1 / 9 | 18 / 27 |

The verdict's JSON labels the gain's pair "GR-P+ / GR-Pr" (a name reused from stage 1's function). The numbers are GR-P2's: the eval file passed is P2's.

## Reported only (not decisive)

**Stress set (Amendment 2):** 400 items of independently written filter and union sentences. First-try failures:

| | GR-Pr | GR-P+ | GR-P s0 | GR-P2 |
|---|---|---|---|---|
| filter | 45 | 2 | 49 | **0** |
| union | 34 | 3 | 37 | **3** |
| broken wordings | – | 0 | – | 0 |

- GR-P2's three union failures: two in one wording (union:13, where GR-P+ also fails twice) and one in union:17.
- GR-P2 is right in all ten items of each of the six wordings that carried 55 of GR-Pr's 79 failures.

**Probe (PREREG_CT_Z12_L1B_PROBE's set, GR-P2 against GR-Pr):** results_z12/l1br_probe_P2.json (5067b03c…).
- The probe's own reading is "void: the failure is not reproduced". On the unchanged union sentence GR-P2 writes a chain in 3 of 20 items, GR-Pr in 1.
- Phrase effect A: +0.025 (p 0.63). For GR-P+ it was +0.300 (p 0.016).
- So with GR-P2 the "wherever … leads" chain is mostly gone, matching testD7F4's recovery (555 against GR-P+'s 397).
- By the note frozen before training (diary, 72b04fa7), that shows the wrong cue is gone, not that the right one is taught.

## Post hoc, not registered: what GR-P2 lost on testD7

This does not change the verdict. Code: z12_l1br_d7.py; output: results_z12/l1br_d7_posthoc.json (bed9a7f2…).

- **Lost and gained:**
  - GR-P2 lost C1 on **19 items** that GR-P s0 solved and gained none. Both are wrong on 2.
  - None of the 19 hit the budget. In 17 the first try was already wrong.
- **All 19 items need an inverse rule** (L1 or L2 of form inv; 188 of the 600 items need one).
  - In the 17 items whose first try was wrong, at least one inverse rule of the first-try program is wrong. The other 2 (testD7-96, -308) were right
    at the first try and lost C1 later; they are not inspected further.
  - 25 inverse rules are wrong in all (needed or distractor), and **all 25 have the same error:** the swap is dropped.
    - Reference: `s80(X,Y) :- p1(Y,X).`
    - GR-P2 writes: `s80(X,Y) :- p1(X,Y).`
  - No other rule form is wrong in these items.
- **The wording:**
  - testD7 states every inverse rule with one held-out sentence: "Turning an {A} arrow around gives an {R} arrow."
  - Neither GR-P2's nor GR-Pr's training data contains "around" (0 of 12,000 rows each).
- **Needed inverse rules written as plain copies** (first try, 207 needed inverse rules in testD7):

  | GR-P+ | GR-Pr | GR-P s0 | GR-P2 |
  |---|---|---|---|
  | 0 | 9 | 6 | **29** |

  - So the harm is on one form, inverse, under one wording the arms never trained on.
  - GR-P+ also had new inverse sentences (stage 1's pool, another teacher) and shows none of it.
  - On testL1B + testL1BR's inverse slot GR-P2 fails 21 times against GR-Pr's 25 (condition 2). The harm does not show on the wordings tested there.
- *Hypothese, untested:* the repair's pool (Qwen4, 46 inverse sentences) states the swap by renaming positions in several sentences. For example: "For every pair
  where {A} connects the second item to the first, also assert that {R} connects the first item to the second." Read word by word, its order looks the
  same on both sides. Training on half such sentences may weaken the reading of "turn around" as a swap. This is not tested, and no test is planned:
  lever 1b is closed.

## What it means

- **Shown:** replacing half of each training sentence with new wordings in all seven slots kept the gain on new wordings (stage 1's rule). It removed
  the union failure, and broke nothing on the two wording tests or the stress set.
- **Also shown:** it cost 19 items on the held-out deep test testD7. All 19 need an inverse rule, and in the 17 inspected the error is a dropped swap.
- **Not shown:** that any version without harm exists; that the harm is the pool's sentences rather than chance (one seed; the guard's 0.02 margin was
  fixed in advance, and the 19-to-0 split is one-sided); that independently written wordings are read in general (A2).
- **Ends:** lever 1b (the second failed try; GOALS rule). Z12 stays met by its criterion (lever 1). A2's wider claim stays not met. Nothing new runs without a
  prereg and the user's yes.
