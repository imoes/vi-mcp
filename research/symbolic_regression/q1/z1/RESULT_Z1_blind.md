# Z1 blind second annotation — result (02.12.2026)

Protocol: PROTOCOL_Z1_blind.md, frozen in 7557abd6 (hashes c6b5214f; PROTOCOL_Z1_blind.sha256, `sha256sum -c` OK before scoring)
before annotator B saw any item. Written 02.12.2026 from 10:45 UTC (date -u).

## Run
- Items: 100 (58 step 1 + 42 step 0b), built 10:41:03 UTC; annotator/items.json sha256 aa893a5a…, key 2b604912… (blind_key.json).
- Annotator B: a fresh opus subagent with the guideline and the items path only, run once, finished before 10:45 UTC.
  - Output: annotator/labels_B.json (copied as blind_labels_B.json), sha256 b86ca6fe….
  - **Blindness check** (grep over its transcript): its file tools touched only items.json (4 reads) and labels_B.json (writes).
  - Its context carried the session's ambient instructions (global CLAUDE.md, the memory index, VI hook lines). A grep found none
    of: the step-1 labels file, the audit's insight id, "stated_recall", or the label counts.
- Scoring: `blind_items.py score` → blind_agreement.json, sha256 214e4ee9….

## Agreement (A = this session, B = blind)

| set | n | κ Y/I/N | agreement | **κ binary (Y+I vs N)** | agreement | A: Y / I / N | B: Y / I / N |
|---|---|---|---|---|---|---|---|
| step 1 | 58 | 0.779 | 86.2 % | **0.897** | 94.8 % | 21 / 9 / 28 | 16 / 13 / 29 |
| step 0b | 42 | 0.836 | 90.5 % | **0.951** | 97.6 % | 22 / 3 / 17 | 19 / 5 / 18 |
| pooled | 100 | 0.805 | 88.0 % | **0.920** | 96.0 % | 43 / 12 / 45 | 35 / 18 / 47 |

- Confusion, pooled, rows A, columns B: YY 35, YI 8, YN 0; IY 0, II 9, IN 3; NY 0, NI 1, NN 44.
- **Reading by the fixed rule: audit confirmed.**
  - Pooled binary κ is 0.920, at or above 0.61.
  - B labels 29 of the 58 step-1 facts N, at least 15.
- B is stricter between Y and I (8 Y → I, 0 I → Y). That does not touch the binary split.

**The 4 binary disagreements:**

| item | fact | A | B | B's reason |
|---|---|---|---|---|
| F012 | Abu Sufyan, place of birth, Mecca | I | N | "the Quraysh tribe of Mecca" names his tribe |
| F033 | Cezaria Jędrzejewiczowa, father, Baudouin de Courtenay | I | N | part of her own name |
| F078 | Leverian collection, inception, 1775 | I | N | a display date, not a founding |
| F085 | Kim Polese, citizenship, America | N | I | "25 Most Influential Americans" |

On F033 and F078 I now agree with B: the guideline sends "part of the subject's own name" and "when unsure" to N. My labels
stay as frozen; the corrected base set below uses only facts both call Y or I, so it does not depend on who is right.

## Coverage of the facts both annotators call Y or I (descriptive)

| set / cell | base (A ∧ B Y/I) | covered | share | frozen string-presence figure |
|---|---|---|---|---|
| step 1, 8-P0 | 28 | 17 | 60.7 % | 32.8 % |
| step 1, 8-P1 | 28 | 17 | 60.7 % | 31.0 % |
| step 1, L-P0 | 28 | 18 | 64.3 % | 32.8 % |
| step 1, L-P1 | 28 | 18 | 64.3 % | 32.8 % |
| step 0b, 8B teacher | 24 | 15 | 62.5 % | 38.1 % |

- Under A's labels alone: 60.0 / 60.0 / 63.3 / 63.3 % and 64.0 %. Under B's alone: 58.6 / 58.6 / 62.1 / 62.1 % and 62.5 %.
- The "pooled" coverage rows in blind_agreement.json divide one set's hits by both sets' facts. They mean nothing; ignore them.
  This is a defect of the frozen scorer's output; it was not changed after the fact.

## What changes
- **Step 1 (RESULT_Z1_step1.md):** the post hoc reading is now confirmed by a blind annotator.
  - Frozen outcome: 4, NO-GO.
  - Under the corrected base, every cell covers 60.7–64.3 %, above the 50 % line.
  - So the result reads as outcome 3: "teacher reads, pipeline does not convert". That is also NO-GO, because the best estimated
    EM is 79.28 %, below 80 %.
- **Step 0b (RESULT_Z1_step0b.md), correction:** "teacher path closed at this size" (16 / 42 = 38.1 %) **does not hold** under the
  corrected base, where the 8B teacher covers 15 of 24 = 62.5 %.
  - By step 0b's own rule, that branch would be "NO-GO: the teacher reads the facts, the pipeline does not convert them".
  - The reason: T-FIRST's harm is 5.0 per 100 right, above 3, although its net estimate of 13.9 per 400 clears 12
    (step0b_result.json).
  - The frozen outcome stays as it was recorded; its reading is corrected here.
- **Both steps agree:** a ≤ 9B or a 177B teacher reads about 60–64 % of the facts the text states and the 0.6B readers miss. The
  limit is conversion and harm, not reading. This is the input to proposal 3, the no-GPU conversion diagnosis.

## Limits
- B is the same model family as A. It is blind to the outcome and to A's labels, not to shared model tendencies; no human annotated.
- A labelled step 1 from the matching sentences only, and step 0b partly from the whole paragraph. B always saw the whole paragraph.
- 100 facts; both coverage bases are small (28 and 24), so one fact moves a cell's share by about 4 points.
