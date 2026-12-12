# PLAN Z1 measure: score Z1 by the official 2Wiki answer F1 (DRAFT 2, WITHDRAWN)

> **WITHDRAWN by user decision, 11.12.2026, option b** ("b, Stichprobe ja.", relayed by the coordinator at 11:54:53Z).
> The official 2Wiki v1.1 alias EM stays the only Z1 measure, and the target stays 80 % of questions right. F1 is not added as a
> reported measure. This draft was never frozen, and no F1 was computed. §0 stays as the record of why: our 658 already is the
> official alias EM, 80 % EM is human level on 2Wiki (80.67), and the 775 bound comes from our design, not from the measure.
> Next: the 40-question blinded audit and two lever drafts (a trained answer-span chooser; predicate-directed recovery).
- **Status:**
  - Draft 1 was written from 11:12Z on 11.12.2026 (16871378).
  - Draft 2 was written from 11:22Z (date -u), after the research round RESEARCH_Z1_2026-12-11.md (a3bbeb9a; §7 Codex second opinion in cfc8631a).
  - It goes to the coordinator before it is frozen. Nothing in §5 has been computed.
  - Answer F1 has never been computed for any Z1 system on any set. A grep of every RESULT_Z1_* and PREREG_Z1_* file for "F1" finds only literature numbers.
- **Why:** user decision on 11.12.2026, relayed by the coordinator at 11:04:51Z: change the measure.
  - Under the official alias exact match (EM), even the union of the system and a blind strong answerer reaches only 775 of 1,000 spent gate questions (RESULT_Z1_miss_gate.md §5, C1).
  - The reading levers reach at most 749 (PLAN_Z1_reask.md, ceiling).
- **Sets:** spent sets only. The fresh 800 (dev_fresh8_800.json) stays locked and unread. Opening it needs the user's yes again.
- **What changed from draft 1:**
  - §0 is new.
  - The class SAME now uses the frozen definition of RESULT_Z1_wdlabel.md (103).
  - The predictions are revised down from the literature (RESEARCH §2, finding 3), before any data.
  - Codex's recommendation is in the alternatives table.

## 0. What the user should hear before this is frozen

1. **Our EM already is the official 2Wiki v1.1 alias EM.**
   - Same gold set: {answer} ∪ aliases ∪ demonyms of answer_id (z1_levers.py lines 337–341; v1.1 lines 180, 199–200).
   - Same normalisation (scorer official_score.py lines 59–63; v1.1 `normalize_answer`).
   - Rescoring with the official script, which was Codex's first recommendation, would give 658 again (RESEARCH §7).
2. **80 % official EM is human level on 2Wiki, and small supervised readers reach it.**
   - Human performance on the test set: 80.67 EM / 82.34 F1 (Ho et al., reprinted in CRERC Table 1).
   - Supervised encoders over the given paragraphs: ELECTRA-large 79.22 (dev), StepReasoner 80.88 (test), Beam Retrieval with DeBERTa 88.47 (blind test).
   - So **the 775 bound belongs to our design**: a 0.6B generative reader, clingo, and an answer written from a read fact. It does not belong to the measure (RESEARCH §2, §7).
3. **An alternative to changing the measure:** a trained answer-span chooser after the solver, that is, the mechanism of the supervised readers.
   - Whether it would close our form gap is an untested hypothesis, and it costs a GPU run.
   - The learnt form rule failed (RESULT_Z1_form.md), but it was a rule, not a trained model.
4. **Under F1 the system itself probably stays below 80** (§5: point 74). So the change of measure alone probably does not reach the goal. It changes what the goal means: a mean with partial credit instead of a count of right answers.
5. **A blinded human audit is not part of this plan.** Codex and the judge literature ask for one. If the user wants it, a seeded sample of 40 questions from §4.2 can be prepared for a hand check.

## 1. What the sources say about scoring the answer (details: RESEARCH_Z1_2026-12-11.md §1–§3, §7)

- **Ho et al. 2020** (arXiv 2011.01060):
  - §2.1: "We evaluate the three tasks by using two evaluation metrics: exact match (EM) and F1 score." **F1 is one of the dataset's two official answer metrics.**
  - §3.2: the answer is a span of the Wikipedia article.
  - §5.3: "We use only one name in the ground truth, while the workers can use other names."
- **The official script** 2wikimultihop_evaluate_v1.1.py (sha256 7c09ee2e…1458):
  - `f1_score` gives token precision, recall and F1 after normalisation; a yes/no/noanswer mismatch scores 0.
  - `update_answer` takes the maximum over the alias gold set.
- **Other multi-hop papers:**
  - HotpotQA §5.2 reports EM and F1, averaged per example.
  - MuSiQue §7.1 reports answer F1 only.
  - IRCoT tunes on answer F1.
  - Every 2Wiki result in RESEARCH §2 reports EM and F1.
- **Validity:**
  - Kamalloo et al. 2023 §4.4: Kendall's τ with humans is 0.23 for EM and 0.37 for F1, against 0.75 for an LLM judge.
  - Bulian et al. 2022 Table 4: agreement with human equivalence labels is 54.69 for EM and 75.95 for F1.
  - F1 gives partial credit to some wrong answers (Bulian Table 1: 0.84 for "P is not equal to NP" against "NP is not equal to co-NP").

## 2. The measure

- **M (primary):** the mean official answer F1 over the 1,000 spent gate questions, times 100. It is computed by `f1_score` and `update_answer` of the official script, copied verbatim, with our alias gold set. An empty answer scores 0.
- **Target:** M ≥ 80.0. **This is not "80 % of questions right"**: it is a mean with partial credit, and every report says so.
- **Always reported next to M:** the official alias EM (unchanged), and the number of questions with F1 = 1.
- **Fixed from now on for Z1:** every later Z1 result reports M and EM. A lever that raises M while it lowers EM by more than 10 questions is flagged in its result.

**Alternatives considered:**

| measure | for | against | decision |
|---|---|---|---|
| official alias EM (now; Codex's primary) | official, strict, already ours | C1 = 775 < 800 in our design | stays as the second number |
| **official F1** | official (§2.1), deterministic code, reported everywhere | partial credit for some wrong answers | **primary, by the user's decision to change the measure** |
| containment (Acc, Cover EM) | lenient | rewards long answers (R1-Searcher §4.2); not a 2Wiki metric | no |
| today's Wikidata aliases added | entity level | id_aliases.json already holds the 2019 aliases; lever A showed today's labels depart from gold (net −10) | no |
| judged equivalence | closest to humans (Kamalloo τ 0.75) | one model family judges its own system (self-preference: Zheng §3.3, Panickssery 2024) | only as the check in §4 |

## 3. Inputs (spent, pinned at freeze)

- **The system's final answers on the gate** (A1 + OWN+A, S1 fallback; 658 right by EM):
  - recomputed by the frozen steps exactly as reask_losses.py does: same RT, MODEL and TABLE, ITEMS_GATE 54719cf2…, READS_A1_GATE 920d05dd…, GATE_REF 77824272…;
  - the script refuses to go on unless it reproduces 658 by EM.
- **The gold set:** answer from dev.json, plus aliases and demonyms of answer_id from id_aliases.json, as in z1_levers.Runtime.
- **The blind strong answerer:** ~/Dev/data/z1/miss_gate/answers.json 0c078f07…, with key.json b961c941….
- **The judge labels:** judge.json 3b0e7f0d…, made on 10.12.2026 before this measure existed.
  - `given` ∈ same / part / different / none, plus the per-fact labels.
  - Only the A1 entry of each of the 342 missed questions is used.
- **The official script:** 7c09ee2e…1458.

## 4. Computation (code: measure_f1.py, written and tested on synthetic inputs before the freeze)

1. **The system's scores:** M, EM (must be 658), and the number of questions with F1 = 1 (must equal EM's count).
2. **Credit over EM, split by judge label**, as the sum of F1 over the 342 missed questions in three classes:
   - **SAME:** `given` = same and no gold fact labelled other. This is the frozen definition of RESULT_Z1_wdlabel.md §3, which gives 103.
   - **LEVEL:** `given` = part and no gold fact labelled other.
   - **REST:** everything else: different, none, any gold fact labelled other, or no A1 entry.
3. **Ceiling C1-F1:** the mean over the 1,000 of max(system F1, blind answerer F1 where it answered), times 100. It is an upper bound for the union of the two, not a forecast for any reader.
4. **Outputs:** one JSON with M, EM, the three class sizes and credit sums, C1-F1, and the per-question F1 and class.
   - The coordinator counts first, then I recount.
   - The outputs go to the coordinator unread, with sha256.

## 5. Predictions (before any F1 is computed; revised from draft 1 before any data)

| quantity | draft 1 | **draft 2** |
|---|---|---|
| M (system) | 76 (74–79) | **74 (69–79)** |
| credit SAME (103 questions) | – | **72 (55–85)** |
| credit LEVEL (about 35) | 16 (8–22) | **15 (8–22)** |
| credit REST (about 200) | 21 (10–35) | **19 (8–35)** |
| C1-F1 | 85 (82–88) | **84 (80–88)** |

- **Bottom up:**
  - EM-right answers give 658 points.
  - Name-scope pairs score about 0.8–0.86: "Sofía of Spain" for "Queen Sofía of Spain", "Prince Andrew of Greece" for "… and Denmark".
  - Place levels score 0 to 0.67.
  - Wrong answers share a word now and then.
- **From the literature** (RESEARCH §2, finding 3): F1 minus EM is 2.4–7.6 points for 2Wiki systems with given paragraphs. That would put M at 68–73.
  - Codex warns against converting targets with another system's gap. So this only widens the range.

## 6. Decision rules and falsifiers (applied in this order)

1. **Integrity:** EM ≠ 658, or any question with EM right and F1 < 1 → the run is void and nothing is read.
2. **Validity falsifier:** credit REST ≥ credit SAME → F1 rewards wrong answers at least as much as the answer form.
   - M is **rejected** as Z1's measure, and Z1 stays on EM. The user gets the numbers.
3. **Reachability falsifier:** C1-F1 < 80.0 → 80 is **not reachable** in the gate design under F1 either, even for the union of the system and the blind answerer.
   - The measure change alone does not make the goal reachable. The user decides again: full articles, a span chooser, or another target.
4. **Otherwise M is valid and the target is reachable in principle:**
   - **M ≥ 80.0:** the system meets the target on the spent gate.
     - This is descriptive, because the gate is spent.
     - A confirmation needs a fresh set, and the fresh 800 needs the user's yes.
   - **M < 80.0:** the gap 80 − M is the gap the next Z1 levers must close, scored by M with EM beside it.
5. **My prediction is wrong** if M falls outside 69–79 or C1-F1 outside 80–88. This is reported; it decides nothing.

**Why the target is reachable (the claim this plan tests):**
- Under EM, a right answer under another name of the same entity scores 0. The blind answerer writes such names too, which is why C1 stops at 775.
- Under F1 such an answer scores about 0.67–0.9, so the union's bound rises toward the text bound (C2 891, C3 852 under EM).
- Falsifier 3 tests this directly.

## 7. Limits

- F1 is lexical: τ 0.37 with humans (Kamalloo). It gives partial credit to some wrong answers. Falsifier 2 bounds this only on the 342 judged questions.
- The judge labels come from one Opus judge pass, and the judge calls itself lenient. κ 0.97 against an earlier judge shows agreement, not correctness (Codex). There is no blinded human audit (§0.5).
- The gate is spent, and the system was developed on it. M on it is descriptive.
- A mean F1 of 80 is a different claim from 80 % right answers, and from human EM 80.67. The paper must not mix them up.

## 8. Files (at freeze)

PLAN_Z1_measure.md, measure_f1.py, test_measure_f1.py, and PLAN_Z1_measure.sha256 (plan, script, test, official script).
DATA_Z1_measure.sha256 (the inputs of §3). Output: ~/Dev/data/z1/measure/{coord,mine}/OUT.json.
