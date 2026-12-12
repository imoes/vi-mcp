# RESULT Z1 distractor training: INCONCLUSIVE, D3 in the zone between the bars (10.12.2026)

- **Frozen plan:** PREREG_Z1_distract.md (452a20b7, sha256 e3234c78…). Repo pins: PREREG_Z1_distract.sha256. Data pins: DATA_Z1_distract.sha256.
- **Run:** z1_slot_distract.sh on the RTX 3070, all steps with exit 0. Log sha256 3c0ea9c2….

| step | time (UTC) | duration |
|---|---|---|
| pins checked | 11:17:46Z | |
| tokens | 11:17:46Z to 11:18:20Z | 34 s |
| smoke run | 11:18:20Z to 11:20:59Z | 159 s, peak 3,845 MiB |
| A1 training | 11:20:59Z to 15:25:57Z | 14,698 s, 2 epochs, 34,450 steps, train_loss 0.07243 |
| reads of A0 | 15:25:57Z to 15:48:39Z | |
| reads of A1 | 15:48:39Z to 16:11:30Z | |
| ALL DONE | 16:11:31Z | peak 5,395 MiB |

- **A1 adapter:** sha256 `bcc086ca4daa17ac7e6756d366da4550d5003f8035a622372025d497b8090d04`.
- **Reads:** complete for both arms: gate 1,000, a3 49, c3 80, d3 200, e3 100.
  - The copy's sha256 equals the GPU host's (list in reads.sha256).
  - Gate reads: A0 82e55874…, A1 920d05dd….
- **Order of the count:**
  1. The reads went unread to the coordinator.
  2. The coordinator counted first, at 16:14Z, with the frozen command. It checked the pins first: reads 10/10, prereg files all OK, data 11/11, distract_score.py unchanged since the freeze.
  3. My recount at 16:14Z gave the byte-identical output, sha256 `8c1942ff10205df45f7e5844f3d5130092f65e64d4d09120467f0026027193c0`.
- The training took 4.08 h, against an estimate of 4.5 h (PREREG §6).

## 1. Outcome by the frozen bars

Primary measure: the reader's own facts **without any check** (qread_score.facts); N without S1.

| # | measure | A0 | A1 | difference | bar | verdict |
|---|---|---|---|---|---|---|
| D1 | d3: right with a rival hop-2 paragraph, among right unaltered | 81 / 125 = 64.8 % | **128 / 132 = 97.0 %** | **+32.2 points** | PASS A1 ≥ 85 % and ≥ +15 points; FALSIFIED < +5 points | held |
| D2 | the 1,000 gate questions: right | 631 | **638** | +7 | PASS ≥ A0 − 20; FALSIFIED < A0 − 40 | held |
| D3 | a3, bridge given another first name: old answer, among right unaltered | 21 / 34 = 61.8 % | 27 / 39 = 69.2 % | **+7.5 points** | PASS ≤ A0; FALSIFIED > A0 + 15 points | **between the bars** |
| D4 | c3, paragraph 1 dropped: old answer, among right unaltered | 20 / 51 = 39.2 % | **9 / 55 = 16.4 %** | −22.9 points | PASS ≤ A0; FALSIFIED > A0 + 15 points | held |

**Outcome: INCONCLUSIVE** (complete). No falsifier was triggered, and D3 did not hold.

What the prediction got right and wrong (§5):
- **D1** was predicted at about 85–90 %, a PASS about 1 in 2. It came out **above** the prediction.
- **D2** was predicted at −5 to +5. It came out at +7, just above that range.
- **D3/D4** were predicted "A1 rather better than A0". **That was right for D4 and wrong for D3.**
- **All four** were predicted at about 1 in 4. It did not happen.

**About D3**, a reading and not a measurement:
- The difference is 6 more kept answers, on bases of 34 and 39 items, with one training seed per arm.
- The prereg's §7 sets the margins above the noise expected, so +7.5 points sits inside the band it chose not to decide.
- **Hypothesis:** the difference is seed noise. It is not measured; there is one seed per arm.
- Both arms keep the old answer on a3 in about two of three cases. **The reader does not notice that the bridge's first name in paragraph 1 has changed, before training and after.** The distractor rows did not teach that, and were not built to.

## 2. Beside, deciding nothing

**The 1,000 gate questions:**

| | A0 | A1 |
|---|---|---|
| right, N without S1, no check | 631 | 638 |
| of these compositional / inference | 291 / 340 | 306 / 332 |
| wrong answers, no check | 268 | 274 |
| right, N with S1, no check | 660 | 667 |
| right, N without S1, OWN+A | 606 | 608 |
| right, N with S1, OWN+A | 653 | 658 |

- A0's value with S1, 660, equals the gate value in PREREG §4.

**Controls**, given as right unaltered → right now / no answer / other answer, and then the wrong answers among all items:

| control | rule | A0 | A1 |
|---|---|---|---|
| d3 (rival hop 2) | no check | 125 → 81 / 20 / **24**; wrong in all 69 | 132 → 128 / 2 / **2**; wrong in all 60 |
| d3 | OWN+A | 121 → 78 / 41 / 2; wrong in all 32 | 127 → 120 / 5 / 2; wrong in all 54 |
| e3 (rival hop 1, a kind not trained) | no check | 66 → 48 / 9 / 9 (72.7 %) | 68 → 64 / 1 / 3 (**94.1 %**) |
| e3 | OWN+A | 64 → 44 / 19 / 1 (68.8 %) | 65 → 62 / 1 / 2 (**95.4 %**) |
| a3 (another first name) | no check | 34 → 21 old / 12 / 1 | 39 → 27 old / 9 / 3 |
| a3 | OWN+A | 34 → **0** / 34 / 0 | 39 → **0** / 39 / 0 |
| c3 (paragraph 1 dropped) | no check | 51 → 20 old / 31 / 0 | 55 → 9 old / 46 / 0 |
| c3 | OWN+A | 49 → **0** / 49 / 0 | 52 → **0** / 52 / 0 |

**What this shows**, measured and deciding nothing:
- **Wrong answers next to a rival hop-2 paragraph (d3, no check) fall from 24 to 2** among right unaltered. The reader's failure that falsified the bridge check (RESULT_Z1_bridge.md §3: facts taken from the rival) is largely gone in A1.
- **The effect carries over to a kind that was not trained:** e3, a rival hop-1 paragraph, rises from 72.7 % to 94.1 %. The prereg named e3 as the test of generalization; it decides nothing.
- **With the code check OWN+A, a3 and c3 are at 0 in both arms**, as in the bridge check (M2/M3). D1 with OWN+A goes from 64.5 % to 94.5 %. The OWN+A + A1 system keeps the check's abstention on a3/c3 and gains the reader's robustness on d3/e3.
- **The plain reading costs nothing:** D2 is +7. The split by type moves compositional +15 and inference −8.
- One odd line, a reading and not checked: the number wrong among all d3 items under OWN+A rises from 32 (A0) to 54 (A1), while the number wrong among right unaltered stays at 2. This line counts wrong answers over the whole d3 set, including questions neither arm answered right unaltered, so it is not the D1 base. Not analysed further here; a post hoc look would have to be marked as such.

**Reproducibility check:** A0's re-read of the gate is identical to its earlier read (reads/gate.jsonl, 5b0e50fa…) in **1,000 of 1,000** questions. Same adapter, code and greedy decoding give the same text, so the measures on the old read are the same.

**Gap:** the "loss split" named in PREREG §4 as a beside line is not in distract_score.py's output. I do not compute it afterwards as if it were frozen. If it is wanted, it becomes a post hoc line, marked as such.

## 3. The frozen consequence
PREREG §4, the zone between the bars: "INCONCLUSIVE … Nothing goes to the user for a fresh test. The result is reported with its numbers, and the next step is a new decision."
- **That is what follows.** A1 + OWN+A does **not** go to the user for the fresh test of 800 on this result. fresh8 stays unread.
- **Options for the new decision, not ranked, each needing its own draft:**
  1. **A second training seed** for A0 and A1, to see whether D3's +7.5 points is seed noise (§7 names one seed as a limit). The cost is about 2 × 4 h on the 3070.
  2. **D3 as its own lever:** a3 asks the reader to notice that the bridge's first name changed. The code check already does that (0 in both arms). The open question is whether the reader must do it at all when the system includes OWN+A. A draft that freezes **the system** (A1 + OWN+A) as the unit under test would make that explicit. It would need new bars, fixed before any further read.
  3. **Lever 4 of RESEARCH_Z1_bridge.md** (ask hop 2 with the bound name, code), as the prereg named for FALSIFIED. It is not the frozen consequence here.
- Distance to the goal (80 %), as a reading only: the best gate line is 667 / 1,000 (A1, no check, with S1). The gate measure is the one fixed in PREREG_Z1_qread.md; that it equals the official alias EM of the goal is not re-checked here. Either way the gap is large, and no option above is expected to close it alone (estimate).

## 4. Limits
- **One training seed per arm**, greedy decoding, gold paragraphs plus at most one rival.
- The test is on spent sets (fresh4–7): new for this lever, not for the project.
- Bases: d3 125 / 132, a3 34 / 39, c3 51 / 55, e3 66 / 68.
- d3 and its training rivals are of the same kind (rival hop 2, same relation), so D1 measures the trained skill on held-out questions. e3 shows transfer to one other kind.
- The OWN+A lines use today's Wikidata table (082a2355…), not the state at 2Wiki's build.

## 5. Note on the frozen prereg's literature line (10.12.2026, 16:20 UTC by date -u)
PREREG_Z1_distract.md §1, which stays as frozen, cites Guo et al. 2025 (arXiv 2502.13913, Table 1): "at chance (0.41 at K = 2) … reaches 1.00".
- A full-text re-read (§2.2) shows that these are **first-token probabilities of pretrained 7B base models evaluated in context**, not accuracies, and that the fine-tuned model is LoRA on 1,000 prompts with one distractor.
- The prereg's prediction for D1 ("about 85–90 %") was built on that line read as accuracy. The outcome, 97.0 %, does not depend on it.
- The same misreading in RESULT_Z1_bridge.md is corrected there (§6).

## 6. Closed by the user's decision (11.12.2026; relayed by the coordinator at 11:04:51Z, written 11:13Z by date -u)
- The distractor-training lever is **closed**. A1 stays Z1's reader. No second training seed is run, so D3's zone between the bars stays unresolved.
- This changes no number above. The verdict stays INCONCLUSIVE.
