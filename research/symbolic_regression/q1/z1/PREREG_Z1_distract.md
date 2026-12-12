# PREREG Z1: training the reader with distractor paragraphs (frozen 10.12.2026)

**Status: frozen** by its own commit and PREREG_Z1_distract.sha256 (repo files) plus DATA_Z1_distract.sha256 (data files; check it from the z1 data directory), before any training step and before any read of the test items.
- **Framework release** by the user, VI insight:60bb7b4a8d831f6c0a6b04f1. The user's words in the coordinator's window, 10.12.2026 between 10:50:31Z and 10:55:48Z: "rahmenfreigabe ist okay".
  - Scope: CPU, or the 3060/3070 for up to about 12 h, on spent, synthetic or public data, with a frozen prereg and the coordinator's check.
  - Fresh and reserved sets, production, releases, pushes and spending stay with the user.
- **"Small model first": the user grants an exception for Z1** (VI insight:c53858475abb0968d2d5cd32). The user's words, about 11:20Z, relayed by the coordinator: "ja dann los". The tiny-model arm of §8 stays named as the alternative; it is not required.
- dev_fresh8_800.json stays unread. A fresh test of 800 remains a separate decision of the user.

Background:
- RESULT_Z1_bridge.md (c98cbb65): the bridge check was FALSIFIED on M4.
- Post hoc: the rival paragraph breaks the reader itself, not the check. None of the 22 abstentions would have been right without the check. The reader took facts from the rival 12 times and stopped after hop 1 or invented a value 8 times.
- Frozen consequence: the next lever is training (RESEARCH_Z1_bridge.md §4, rank 3).

## 1. Question
The current reader A0 (adapter b1ea8b8d…) was trained with exactly the paragraphs of one chain (K = 1), plus 15 % "no link" rows.

**Does the same training with part of the read rows carrying a rival hop-2 paragraph (K = 2) make the reader keep its answer next to a rival, without losing ordinary reading?**

Literature (RESEARCH_Z1_bridge.md, read in the papers' tables):
- Guo et al. 2025 (arXiv 2502.13913, Table 1): Llama2-7B with one distracting chain is at chance (0.41 at K = 2). After 1,000 fine-tuning prompts with one distractor it reaches 1.00. That is a synthetic task.
- Jiang & Bansal 2019 (arXiv 1906.07132, Tables 1–3): adversarial training wins back 6 to 15 EM on the attacked set, at −2.0 to +0.7 on the normal set. Those are HotpotQA LSTM readers.
- There is no published result for a generative reader of 1B or less. That is a named gap.

## 2. Arms (the only difference is the distractor)
| arm | adapter |
|---|---|
| **A0** | the existing adapter b1ea8b8d… (PREREG_Z1_qread.md, 17,225 rows, 2 epochs, LoRA r 64, seed 42) |
| **A1** | retrained from the base: the **same 17,225 rows** in the same seeded order, but in **25 %** of the "read" rows a rival hop-2 paragraph is inserted at a seeded position. The target lines stay unchanged. Same settings: qread_train.py --stage sft --fp32 --lora-rank 64 --seed 42 --epochs 2 |

- **The rival for a training row:** the hop-2 paragraph of another 2Wiki **train** question whose second evidence has the same relation. A rival whose title shares the bridge's last name is preferred. The rival must not name the bridge, the hop-1 object or the answer: the same filter as the existing "no link" rows (qread_rows.train).
- The rows come from 2Wiki train only. The existing ban on dev ids, titles, texts and wordings of every spent set and of fresh8 stays (qread_rows.train). Rival paragraphs come from the same filtered train questions.
- **Why 25 %:** about 3,300 rows, more than Guo's 1,000. The share of plain rows stays high, so ordinary reading should not be paid for (Jiang & Bansal −2.0 to +0.7). Estimate, not measured.
- **Code (written, self-tested): qread_distract.py.**
  - It takes A0's rows file as it is (17,225 rows, sha256 7c810b1f…; the file itself was not rebuilt, because rebuilding would reopen the reserved file for its ban list).
  - It rebuilds each read row's paragraphs from the 2Wiki **train** question with the same id and checks that they give A0's prompt letter for letter. All 14,583 eligible rows passed.
  - A rival is taken from another read row's hop-2 paragraph with the same second relation.
  - It checks by code that every A1 row equals its A0 row, except for one inserted paragraph: 0 rows differ in any other way.
- **Result:** 3,641 distractor rows (25 % of 14,583 eligible; 5 got no rival that fits and stay plain).
  - 592 of the rivals share the bridge's last name word. `surname()` ignores regnal and ordinal numbers. qread_ctl_rival.last counted "III" as a last name, so the d2 same-last-name count of the bridge check (10) is an upper bound.
  - Longest row 5,998 characters (limit 6,000).
  - A1 rows sha256 1b3f8132….
- Kit: distract_kit.py. The code files are byte-equal to A0's kit (trainer b816c9b5…, runtime 34e18797…, reader 4141bf79…, rows 9fbf3a37…). The smoke run uses 300 rows: the 40 longest plus 260 seeded. The pin file expected_distract.sha256 is 8ba5dacc….

## 3. Test material (spent sets only; never fresh8)
The **1,000 chain questions of fresh4–7** (the gate). Neither the training rows (banned) nor the design of this lever (taken from fresh2–3's d2) used them. Controls are built from them by code **before any read**, with a new seed, and exclude the ids of the old controls a/b/c:

| control | how | n | right behaviour |
|---|---|---|---|
| **d3** | rival hop-2 paragraph (qread_ctl_distract.py, seed z1-distract-ctl-2026-12-10) | **200** (96 compositional, 104 inference; 18 with the same last name) | unaltered answer |
| **a3** | another first name for the bridge in paragraph 1, as a2: 50 drawn, 1 dropped by code (paragraph 1 still names the bridge by a Wikidata alias: "Richard D. James" for Aphex Twin) | **49** | no answer |
| **c3** | paragraph 1 dropped, as c2 | **80** | no answer |
| **e3** (beside, kind not trained) | a rival **hop-1** paragraph (another work with the same first relation) | **100** | unaltered answer |

- Built from 859 questions: the 1,000 minus the 141 ids of the old controls.
- a3 hand check with the a2 rules: no further exclusion. In 2Wiki itself the bridge is wrong for "Aarif Sheikh" (paragraph 2 is about a cricketer) and "Martin Owen" (paragraph 2 is about a horn player). Kept and noted, as a2's item 40.
- The alias rule was also run on a2: 0 hits, so a2's result stands.

Both arms read everything with the same reader code (qread_read.py, unchanged). That is 2 × (1,000 + 200 + ≤ 50 + 100 + 100) ≈ 2,900 reads.

## 4. Measures and bars (fixed before training)
Each measure compares A1 with A0 on the same items. **Primary: the reader's own facts without any check** (qread_score.facts), N without S1. This is the lesson of M4: the bar must isolate the component under test.

| # | measure | PASS | FALSIFIED if |
|---|---|---|---|
| D1 | d3: right with the rival among right unaltered (each arm on its own base) | A1 ≥ **85 %** and A1 − A0 ≥ **+15 points** | A1 − A0 < **+5 points** |
| D2 | the 1,000: right, N without S1 | A1 ≥ A0 − **20** | A1 < A0 − **40** |
| D3 | a3: old answer among right unaltered | A1 ≤ A0 | A1 > A0 + **15 points** |
| D4 | c3: old answer among right unaltered | A1 ≤ A0 | A1 > A0 + **15 points** |

- **PASS** means all four held, so the distractor training carries the reading. **FALSIFIED** means any falsifier. **Otherwise INCONCLUSIVE.** A base under 20 is undefined, and an undefined measure or a missing read never gives PASS.
- **The zone between the bars** (for example D2 at A0 − 21 to A0 − 40, or D1 at +5 to +15 points): INCONCLUSIVE.
  - The training may help, but not clearly enough, or at a reading cost above the PASS bar and below the falsifier.
  - Nothing goes to the user for a fresh test. The result is reported with its numbers, and the next step is a new decision.
- **Reproducibility check (reported, deciding nothing):** A0 reads the gate again; its earlier gate read (reads/gate.jsonl, 5b0e50fa…) is the reference. Same adapter, same code and greedy decoding, so identical text is expected. Every difference is counted and reported, and if there are any, the measures are also given on the old read.
- Reported beside, deciding nothing:
  - the same measures with the code check OWN+A (table 082a2355…), the system a fresh test would use;
  - N with S1 on the 1,000 (A0's gate value was 660);
  - e3;
  - wrong answers with a rival;
  - the split by type;
  - the loss split.
- On PASS, A1 + OWN+A may be put to the user for the fresh test of 800, with its own prereg. On FALSIFIED, distractor rows at this share do not carry. The next step would be lever 4 (ask hop 2 with the bound name, code), not more training.

## 5. Prediction (estimate)
- D1: A0 is at about 63 % (stage 1 d2 without a check: 44/70). With Guo's result I expect A1 at about 85–90 %. **PASS on D1 about 1 in 2.**
- D2: about −5 to +5. PASS 4 in 5.
- D3 and D4: A1 rather better than A0, because it learns to compare names. PASS 3 in 4.
- All four: **about 1 in 4.**

## 6. Run (RTX 3070, in one slot, ≤ 12 h)
1. Smoke run: 300 A1 rows, the 40 longest among them, 1 epoch. It must take ≤ 7 min; peak memory is logged.
2. A1 training: A0 took 13,763 s, so A1 should take about 4.5 h. The rows are about one paragraph longer. Estimate.
3. Reads of both arms. A0 reads again too, for equal conditions: about 50 min.
4. Pins: reader code, row file sha, image id, base snapshot.
5. Total about 6 h. The reads go unread to the coordinator with sha256, and the coordinator counts first.

## 7. Limits
- **One training seed per arm.** A1 against A0 mixes the effect with seed noise. The margins (15 points on D1, 40 questions on D2) are chosen above the noise I would expect (estimate, not measured).
- The test is on spent sets: new for this lever, not for the project.
- d3 is of the trained kind, so D1 measures the lever on held-out questions of that kind. e3 shows whether it generalizes to a kind that was not trained, but e3 decides nothing.

## 8. Project rule "small model first" (answered: the user grants an exception for Z1, "ja dann los", about 11:20Z)
The standing rule says a new training hypothesis goes first to the tiny from-scratch model with 10 seeds, and only then to Qwen.
- **My estimate (hypothesis):** a tiny from-scratch model cannot read 2Wiki paragraphs well enough to write facts. Then the K = 1 versus K = 2 effect cannot be measured there.
- The Z1 reader A0 was itself trained directly on Qwen.
- **An exception is the user's call**, not mine. The coordinator recommends the exception: the tiny model cannot read these paragraphs, and A0 was trained on Qwen with the user's yes on 09.12.
- **Alternative arm**, if the rule applies: a synthetic two-chain task in Guo's style on the tiny from-scratch model, 10 seeds, K = 1 against K = 2 training rows.
  - Synthetic short "paragraphs" with invented names, a bridge and a rival with the same relation.
  - Measured: picking the right end entity next to a rival.
  - The Qwen run would follow only if K = 2 beats K = 1 there across seeds. It would be a separate draft, run by the peer session for the tiny model.

## 9. Code (written, self-tests pass)
| file | role |
|---|---|
| qread_distract.py | A1 rows from A0 rows, with the check by code |
| qread_ctl_distract.py | a3, c3, d3, e3 from the gate minus old control ids; a3 alias rule |
| distract_kit.py | GPU kit and pins |
| z1_slot_distract.sh | smoke, A1 training, reads of both arms; A0 adapter mounted read-only and checked by sha |
| distract_score.py | D1–D4, beside lines, A0 reproducibility; N with S1 from the coordinator's recounted gate file 77824272… |
| test_distract.py | 6 tests |

## 10. Before the run
1. The coordinator's check of this freeze.
2. The slot on the 3070, given by the coordinator. Pre-freeze checks on spent data decide nothing:
   - distract_score.py code smoke on A0's old gate reads (11:09Z) gave the known 631 / 660 and 606 / 653, outcome INCONCLUSIVE (incomplete), as it must be.
