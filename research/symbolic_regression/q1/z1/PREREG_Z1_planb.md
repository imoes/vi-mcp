# PREREG Z1 plan B: train the extractive reader, then one fresh test (08.12.2026)

Frozen by commit and PREREG_Z1_planb.sha256 before any training step. Mandate: the user's "ja" to "training on the 3070, then the test on 800 new questions" (relayed by the coordinator, 08.12.2026
after 12:41 UTC). The fresh test gets its own prereg (DRAFT_PREREG_Z1_fresh7.md), frozen after the gate and before any question is drawn. The bridge rule does not count for Z1; it is a reported line.

## 0. What the user was told before deciding
- **Asking only where the program is stuck (S) cannot reach 80 %, however good the reader:** with perfect answers it would have 954 of 1,200 spent questions (79.5 %), or 944 (78.7 %) without facts from
  noisy questions. The untrained reader already has 914. A trained one pays off only if it may also replace listed values (A).
- **A needs a safety margin.** Untrained, asked everywhere: 899 right, 36 lost. If it replaces a listed value only when it is very sure (margin 14, post hoc): 916 right, 37 gained, 10 lost, 172 wrong
  answers (today 171).
- **Expectation for the fresh test: 75 to 78 %, about 1 in 12 for 80 %** (estimate).

## 1. Reader
sjrhuschlee/deberta-v3-base-squad2 (184 M parameters, MIT licence, revision 958684b5), trained further with planb_train.py: plain PyTorch, float32, batch 8 in parts of 4, AdamW 2e-5, 2 epochs, seed 42.
One run. Questions, windows and the reading of answers as in ask_pipeline.py.

## 2. Training rows (build_planb_rows.py, 24,176 rows; train 22,974, held out 1,202)
| kind | rows |
|---|---|
| stated: the value stands in the paragraph, in a sentence with a word for the relation | 12,088 |
| hard "not stated": a known value that is not in this text | 5,708 |
| easy "not stated": no word for the relation | 3,880 |
| "not stated": another entity's paragraph | 2,500 |

- **No paragraph of DEV or TEST** (33,843 left out). **No triple that only SAFE's noisy TRAIN questions give** (5,083 left out).
- 17 relations 1:1, at most 1,000 per side; director, country, date of birth, publication date and performer with other entities' paragraphs, because they have no natural negatives.
- Thin: producer 106, award 102, child 96, place of burial 42 stated rows.
- **Hand check, done** (PROTOCOL_Z1_planb_check.md, e3f512b4; readers: blind opus agents that saw question and paragraph only): **2 of 100 training labels are wrong, 10 of 300 held-out ones** (3.3 %; two of
  these are only "America" for "American"). Below 10 %, so the rules stay. I read the 12 conflicts: the readers are right in all.
  - **The two readers count as one:** their answers are identical in 389 of 400 rows and agree in all 400. They opened only their own files; it is the same model twice. What carries the check is that the
    labels, made from Wikidata by code, agree with it in 388 of 400.

## 3. How it is used
- **S:** asked where the derivation stops at a missing fact.
- **A:** asked at every hop. Where the list has no value, the answer fills it. Where it has one, the answer replaces it only at a margin τ over "no answer". **τ is set by the training script alone,** on the 300
  hand-checked held-out rows and against the readers' values, not our labels: the smallest margin at which at least 98 % of at least 30 answers are right. **No such margin: outcome NO-TAU,** reported
  as such; A trained then does not exist, and the gate goes on to S trained. For the untrained reader τ is 12.0 (104 of 106 right), so the bar can be reached.

## 4. Gate, before any fresh question is drawn (spent material; planb_gate.py, test_planb_gate.py)
**Safety, for A** (items_ask.json; the 44 by their new labels, 42 without the split ones):

| measure | bar | untrained |
|---|---|---|
| known facts (200) replaced by a wrong value at τ | ≤ 2 | 3 at its τ of 12.0 |
| invented on the 42 | ≤ 4 | 7 |
| wrong paragraph answered, of 52 | ≤ 3 | 3 |

**Choice of N, the line that goes into the fresh test** (fresh4 to fresh6, 1,200 questions; the first that applies):

| condition | N |
|---|---|
| A trained passes the safety bars **and** has ≥ 926 right (untrained S: 914) | A trained |
| S trained has ≥ 920 right, and loses at most 2 answers against L | S trained |
| otherwise | S untrained |

Found of the 52, and of the 27 where the list is silent, is reported (untrained: 29 and 21); it decides nothing, because answers count, not facts.

## 5. Run
- RTX 3070 host, z1_slot_planb.sh, hard end 16:25 UTC on 08.12.2026. Pins: input hashes (expected_planb.sha256: rows, start model, trainer) and the image id. One model is written.
- **After the first hundred steps** memory, loss and speed are looked at. If the projected end is later than 16:25 UTC, or a technical fault stops it, the run is ended and started again later, unchanged; that is
  reported. No other reason ends it early, and nothing is tuned on what is seen.
- Gate outputs go to the coordinator with sha256 before N is named.

## 6. Prediction (estimate)
Gate: A trained passes the safety bars with 1 in 3; N = A trained 1 in 3, S trained 1 in 4, S untrained the rest.

## 7. Limits
- The hand check's two readers are one model and count as one (§2); so do the threshold's values.
- One seed, one training setting. On a GPU the trainer is untested before this run. The gate sets are spent and have been looked at many times; they choose N, they prove nothing.
- All of Z1 gets only the matching paragraphs. **An option, not in the test:** with all ten paragraphs of a question, the start paragraph mentions exactly one other title, the right one, in 477 of 600 spent chain
  questions, a wrong one in 4 (mention_count.py). Text links could so replace the handed-over paragraphs.
