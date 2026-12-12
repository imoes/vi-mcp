# Z1 in-house research: what was tried, what is possible, what is left (08.12.2026, no GPU, no model)

Mandate: the user's "Z1 ist wichtig. Recherchiere mehr dazu", relayed by the coordinator. Written 11:15 UTC (date -u).
**Every number is development on spent sets.** Plan for sections 2 and 3: PLAN_Z1_askback.md, frozen in 486ed599 before the counts.

## In short
- **80 % is possible on this measure.** The text supports about 358 of fresh6's 400 gold answers (estimate); 320 are needed.
- **Asking back only where a fact is missing cannot reach it:** at most 302 of 400 with perfect answers. Asking at every hop could (section 6).
- **New: a code rule gains 3.5 points and lost nothing** on 1,600 spent questions, 74.4 → 77.9 %. It needs a fresh test.
- **Never tried: most of the training data.** R3r saw about 8 % of the available supporting paragraphs.

## 1. Everything tried for Z1
EM = official alias EM. Sets fresh, fresh2 to fresh6: 400 questions each.

| approach | set | outcome | commit | what it does not rule out |
|---|---|---|---|---|
| goal-directed prompt (only the goal's relations) | dev 400 | 54.5 vs 57.3 %, worse | SYMBOLIC_REGRESSION.md | a reader trained on such prompts; only R1-full was tried |
| tie-break, title anchor | fresh | 67.5 → 71.0 %, kept | 4e9f10f1 | – |
| object links, kin filters, grounding filter | dev 400 | no gain, or +3 −1 | 32870bad | – |
| R3r reader + base | fresh2 | 70.75 vs 66.0 %, kept | c3e7f9e6 | more or other training data |
| R3r alone | fresh3 | 70.25 vs 71.0 %, rejected | 856dd78d | – |
| primary-first merge (PREF) | fresh4 | 75.5 vs 70.0 %, kept | 47a6c14e | – |
| domain filter; type guard; gold arbiter bound | fresh2; fresh3–4 | 0; 0; at most +0.25 to +2.0 points | 8f63b34a, 860530b4 | – |
| 8 sampled reads + vote | fresh4, 198 q. | +7 per 400 (est.), NO-GO | 97a56101 | the vote combined with other gains |
| 8B teacher | fresh4, 198 q. | +13.9 per 400 (est.), harm 5 %, NO-GO | 842d5d8c | – |
| 8B and 177B teachers × 2 prompts | fresh5, 213 q. | 77.1–79.3 % (est.), NO-GO | d7f660cd | one query per relation, retrieved examples |
| code levers | fresh5 | PREF 71.75 → 73.5 % | ea1a769a | – |
| levers + 8B teacher first | fresh6 | 72.5 %, FAIL; route closed by the user | 50d6dbcd | another merge order (section 2) |

The 177B reader was never measured on 400 questions. Its 78.8 % is an estimate from fresh5 (81.1 % with levers). The same estimator was about
7 to 9 points too high for the 8B teacher on the next set, so the 177B's real value is unknown.

### What R3r was trained on
- 16,125 rows from 15,075 paragraphs of 2Wiki TRAIN. Targets: Wikidata claims whose value occurs in the paragraph (build_r3r.py).
- **The crawl was cut to the first 20,000 supporting titles of about 188,000** because Wikipedia throttled it (crawl script of
  20.11.2026, in the session transcript). In a sample of 22,379 TRAIN questions, 4,142 of 40,603 evidence subjects are R3r paragraphs (10 %).
- **TRAIN questions and their evidence triples were never reading targets.** They served the question templates, the kinship rules and
  kit R2's derivation rows. The triples need no crawl and carry 2Wiki's own spelling of each value.
- Kinship is thin: 1,548 father, 891 mother, 1,026 spouse and 688 sibling facts, repeats included.
- Paragraphs without any fact were dropped, so the reader never saw an empty answer.

## 2. Could anything reach 80 %?
- **Union on fresh6:** some 0.6B arm is right on 302 of 400; some arm including the 8B teacher on **323 = 80.75 %**. That assumes a perfect
  choice per question.
- **Support of the gold answer:**

| group | supported by the text | not supported |
|---|---|---|
| right, sample of 60 | 59 | 1 |
| right, weighted to 289 | 283 (est.) | 6 (est.) |
| wrong, 111 (hand read, RESULT_Z1_error_count.md) | 75 | 36 |

- So about 42 of 400 gold answers are not supported, almost all among the failures. A system that reads only what the text says can
  reach about 358 (89.5 %, estimate), or 335 if none of the 23 answer-form cases is solved.
- The re-read of 24 wrong questions agreed with the first read on all 24. It was not fully blind: I had just seen some of those questions with their classes.
- Post hoc: R3r first, then teacher, then base gives 298 with levers, better than teacher first (290). It still needs the 8B model at answer time.

## 3. The solver asks back: at most 13 questions
| | not_read (21) | conversion (30) | form (23) | not_in_text (36) | unclear (1) | all 111 |
|---|---|---|---|---|---|---|
| the derivation stops at exactly one missing fact | 13 | 13 | 0 | 13 | 1 | 40 |
| … and that entity has its own paragraph | 9 | 2 | 0 | 11 | 1 | 23 |
| won with perfect answers (bound D, also several or ambiguous slots) | 8 | 4 | 0 | 10 | 1 | 23 |

- **Text-supported bound: 13, below 31.** By the frozen rule, ask-back alone cannot reach 80 % (302 of 400).
- The bound counts an answer only where a gold fact matches the asked name. The loosest count, every text-supported question that stops at a
  missing or ambiguous fact, is 30, still below 31.
- It risks nothing here: none of the 289 right questions would be asked.
- In 59 of 111 cases the solver has an answer and does not notice that it is wrong.
- My prediction (D about 30, at most 20 text-supported) was too high in all; the conclusion held.

## 4. New: the other paragraph is the bridge entity (bridge_title.py)
11 of the 13 one-fact conversion cases stop at a name that fits no paragraph: the reader wrote "Vedley Knight", the paragraph is "Beverley
Knight". A two-hop question has two paragraphs, so the second one must be the bridge. The rule links them, only where the derivation stops.

| set | PREF + levers | with the rule | gained | lost |
|---|---|---|---|---|
| fresh3 | 301 | 319 | 18 | 0 |
| fresh4 | 306 | 317 | 11 | 0 |
| fresh5 | 294 | 307 | 13 | 0 |
| fresh6 (where the idea came from) | 289 | 303 | 14 | 0 |
| **all 1,600** | **1,190 = 74.4 %** | **1,246 = 77.9 %** | **56** | **0** |

- The code was committed (d37f033e) before it ran on any set. On fresh3 to fresh5, which did not suggest it, it gains 42 of 1,200.
- **It uses that the pipeline gets only the gold paragraphs.** Every Z1 arm does, but this rule leans on it harder; with
  distractor paragraphs it would be weaker. Whether that is acceptable for Z1 is the user's decision.
- The levers were tuned on fresh5 and all four sets are spent, so a fresh set can come out lower.
- It corrects DIAGNOSIS_Z1.md ("no pipeline step over the current reads helps") and weakens my recommendation to park Z1.

How the ideas add up on fresh6 (only the first row is measured, the others are upper bounds):

| idea | of 400 |
|---|---|
| bridge rule | 303 |
| bridge rule + perfect ask-back | 311 |
| bridge rule + every answer form solved | 326 |
| all three | 334 |

**Answered and wrong** (added after the coordinator's recount, research_counts2.py; all 1,600):

| | right | wrong answer | no answer | right among the answered |
|---|---|---|---|---|
| PREF + levers | 1,190 | 223 | 187 | 84.2 % |
| with the rule | 1,246 | 244 | 110 | 83.6 % |

The rule fires 96 times: 62 right (6 were right before), 10 still without an answer, 24 wrong where there was no answer before. In 13 of
those 24 the name tokens contain the gold answer's or the reverse, so they are mostly answer form. "0 lost" holds for EM only.

## 5. Noted in the literature files, never tried
- **One query per relation** (REPLM, UniNER: one prompt for all types costs 3.3 F1). Our reader always gets all 34 relations at once.
- **Training with empty answers** (UniNER: +21.9 F1).
- **Retrieved examples** (REPLM, 8B: 30.0 → 40.9 F1). The base reader always gets the same two.
- **Question or multiple-choice format** (QA4RE: +7 to +9 F1).
- **An answer-form rule per question template**, tuned on TRAIN.

These gains are from other tasks and mostly larger models; none transfers as a number.

## 6. Asking one question per hop, everywhere (added after the coordinator's objection)
Section 3 covers only missing facts; it does not bound this. With every gold fact as the read, fresh6 gives 374 of 400.
- Leaving out the questions whose facts the text does not state (29 of those gains): **345**.
- Leaving out also the 21 gains that come from the gold spelling of an answer: **324**, only 4 above the target.

So per-hop asking could reach 80 %, but only with almost perfect answers or with part of the answer form solved as well. It also puts the
289 right answers at risk, which section 3's version does not.

## 7. Leakage and training supply in 2Wiki TRAIN (train_counts.py, public data, ids from Wikidata)
### Leakage: large, and fully avoidable

| | in DEV | also in TRAIN |
|---|---|---|
| evidence triples | 26,329 | 13,882 (53 %) |
| (subject, relation) pairs | 26,129 | 13,861 (53 %) |
| supporting paragraphs | 23,561 | 15,886 (67 %) |
| questions with every triple in TRAIN | 12,576 | 4,207 (33 %) |
| fresh6 questions with every triple in TRAIN | 400 | 128 (32 %) |

- Training on all TRAIN triples would be lookup for a large part of DEV. bridge_comparison is worst (2,022 of 2,751 questions).
- **Holding out every DEV and TEST paragraph removes it:** 0 DEV triples are left among the kept paragraphs, and 4 of 4,837 kinship
  triples in reverse. 146,832 of 180,675 supporting paragraphs stay.
- R3r is not affected: its builder held out every DEV title. Four R3r titles equal a DEV title after normalising; none is a supporting one.

### Supply: yes, 20,000 to 40,000 rows at 1:1
Counted on the kept paragraphs: **stated** = a TRAIN triple about the paragraph's own entity, object string in the text. **N1** = a known
value that is not in the text. **N2** = no known value and no cue word for the relation.

| relation | stated | N1 | N2 |
|---|---|---|---|
| place of birth | 4,531 | 2,874 | 2,327 |
| father | 4,315 | 548 | 42,556 |
| composer | 4,092 | 2,677 | 29,182 |
| spouse | 3,284 | 949 | 46,538 |
| mother | 973 | 527 | 43,767 |
| place of death | 959 | 1,483 | 3,923 |
| educated at | 321 | 1,758 | 42,484 |
| cause of death, producer, sibling, employer, award, child, burial | 980 | 6,126 | 296,687 |
| date of death | 7,485 | not usable | 3,925 |
| country of citizenship | 26,261 | not usable | 2,764 |
| country of origin | 11,784 | not usable | 4,984 |
| director, country, date of birth, publication date, performer | 100,804 | 1,248 | – |

- **1:1 within each relation:** 20,466 rows at a cap of 1,000 per relation and side, **34,466** at 2,000, 62,256 without a cap.
- **The hard negatives alone (N1) give at most 19,670 rows.** N2 rows are easy: often a one-line biography. A set made mostly of them may teach "short
  text, no answer" (hypothesis).
- The relations our errors need are thin: mother 973, place of death 959, sibling 151, child 105. Holding out cost 1,682 mother facts.
- The last row has almost no negatives, so it cannot be balanced within its relations.
- **Hand check, 68 examples, one reader:** stated 24, of which 2 wrong and 1 doubtful (a place named for another reason); N1 24, of which 4
  wrong, all dates or "English" for British, hence "not usable"; N2 20, of which 1 doubtful.

A first run of this count was wrong and is discarded: evidences_id is empty for all date-comparison questions, so their triples were missing.

## Recommendation (nothing is started)
Revised after the coordinator's two objections (section 4's table, section 6):
1. **Train the 0.6B reader to answer one (paragraph, entity, relation) question, "not stated" included,** on TRAIN without any DEV or TEST
   paragraph (section 7). Of the ideas here, only this one could pass 80 % by its bound without solving every answer form. It needs a GPU,
   a prereg and the user's go. First measure whether it answers well: section 6 leaves little room for errors.
2. The bridge rule as an addition, reported with answered-and-wrong. Whether it may use that only gold paragraphs are given is the user's decision.
3. Asking only where a fact is missing wins at most 8 questions beyond the bridge rule.

## Files
- askback.py, answerable.py, bridge_title.py, union_fresh6.py, research_counts2.py, train_counts.py, support_labels6.json. askback.py got an import guard after the count (d37f033e).
- A fault in askback.py's printout: "questions_asked" for bound A also counts questions without an askable paragraph. The 23 above is the right number.
- ~/Dev/data/z1/research: askback6.json 63821e8e…, bt3–bt6.json, support_sheet.txt. From item 31 on I read that sheet shortened to the first and the matching
  sentences, with the full text for four unclear items.
