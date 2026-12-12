# Z1 on 800 new questions: **PASS against today's reader, goal 80 % missed** (08.12.2026)

Prereg: PREREG_Z1_fresh7.md, frozen in 1b2f33a8 before any question was drawn. The coordinator recounted every line with its own alias check: no verdict differs on any question.

## Result by the frozen rule
**N = S1 answers 604 of 800 = 75.5 %.** Today's line L answers 589. PASS needs N better than L; the goal needs 640.

| line | right | wrong | no answer | gained / lost against L | new answers, of which right |
|---|---|---|---|---|---|
| L: today | 589 (73.6 %) | 106 | 105 | – | – |
| **S1 = N: trained second reader, asked where the program is stuck** | **604 (75.5 %)** | 107 | 89 | 15 / 0 | 16, 15 |
| S: the same, untrained | 607 (75.9 %) | 109 | 84 | 18 / 0 | 21, 18 |
| A1: trained, asked at every hop | 617 (77.1 %) | 102 | 81 | 29 / 1 | 24, 19 |

- **PASS:** exact one-sided McNemar p = 3.1e-5; 15 of 16 new answers are right, so GUESS does not apply; both list readers read all 800.
- **Goal Z1 is not reached.** 95 % interval of S1 (Wilson): 72.4 to 78.4 %.
- **The frozen rule names S1, and it stays S1.** A1 and the bridge lines do not count for the goal, also where they come close: L+b 622, S+b 633, S1+b 630, A1+b 639.
- fresh7 is now spent.

Right answers of 200 per type:

| line | comparison | bridge_comparison | inference | compositional |
|---|---|---|---|---|
| L | 193 | 189 | 105 | 102 |
| S1 | 194 | 189 | 114 | 107 |
| S | 194 | 189 | 115 | 109 |
| A1 | 194 | 190 | 120 | 113 |

Without SAFE's 50 noisy questions (750 left; this table cannot reach the goal): L 581 (77.5 %), S1 596 (79.5 %), S 599 (79.9 %), A1 609 (81.2 %).

## What it means
- **Where the program is stuck, training the second reader brought nothing:** S1 against S is +0 −3. The gate chose S1 over S on six spent questions, and that lead did not carry over.
- **Asking at every hop gives more than asking only where the program is stuck:** A1 against S1 is +14 −1 (post hoc, one-sided p 0.0005), both with the trained reader. Whether training helps there is open: the
  untrained reader at every hop was not scored on fresh7. A1 had missed one safety bar, so it could not become N. It also misses 640.
- Asking where the list is silent does help, with either reader, and it lost no answer on these 800 questions or on the 1,200 spent ones.

## Predictions against outcome
| line | predicted | measured |
|---|---|---|
| L | 73–75 % | 73.6 % |
| S | 75–77 % | 75.9 % |
| S1 | 75–77.5 % | 75.5 % |
| A1 | 75–78 % | 77.1 % |

All inside. "PASS about 95 %" and "about 1 in 40 for 80 %" fit the outcome.

## The training and the gate (PREREG_Z1_planb.md, 2521ac30)
- **Training:** 14:11:59–14:45:39 UTC on the RTX 3070, 6,138 steps, one run, exit 0. My estimate was one to three hours; it took 34 minutes.
- **Held-out TRAIN rows, before → after:** facts that are not stated but answered anyway 102 → 20 of 304 (hard) and 16 → 3 of 173 (easy); wrong paragraph answered 16 → 0 of 118; stated facts right 544 → 585 of 607.
- **Threshold:** τ = 11.83; 112 of 114 answers above it are right.
- **Gate, 1,200 spent questions:** L 889, S 914, S1 920 (+31 −0), A1 929 (+48 −8).

| safety bar for A1 | allowed | measured |
|---|---|---|
| known facts replaced by a wrong value, of 200 | 2 | 1 |
| invented, of 42 unstated facts | 4 | **7: missed** |
| wrong paragraph answered, of 52 | 3 | 3 |

So N = S1, exactly at its bar of 920. The held-out TRAIN rows show the reader learning to stay silent; on the 42 DEV items it invents as often as before training (7).

## Run
- List reads on the RTX 3070: R3r 14:51:35–15:49:05 UTC, base 15:49:05–17:40:57 UTC, 800 of 800 each, all pins ok. Scoring on the CPU 17:41:58–17:47:58 UTC.
- The coordinator had the sha256 of the reads and of the score before the score was opened.
- ~/Dev/data/z1/fresh7: score7.json 40698bb5…, dev_fresh7_800.json 4e9fe250…, read_fresh7_r3r.jsonl e3821769…, read_fresh7_base.jsonl c31d4e34…, cache_trained.jsonl bbf5dc20…, cache_untrained.jsonl 2fbd637f…,
  slot_7.log 2b6d5640….

## Limits
- One draw of 800, one training seed. All of Z1 gets only the matching paragraphs.
- N uses a second model (184 M parameters) beside the 0.6B one, which the user has allowed for Z1.

## Correction (08.12.2026, found by the session that keeps the paper)
The first version (6514746e) read A1 against S1 as the value of training. Both lines use the trained reader; they differ in where it is asked.
