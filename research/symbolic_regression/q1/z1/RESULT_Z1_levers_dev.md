# Z1 conversion levers 1–3 and 5 on the existing reads — DEVELOPMENT on the spent set fresh5 (07.12.2026, no GPU)

Mandate:
- User decision 07.12.2026 ~10:00 UTC, "Alle vier": the four offline levers of RESULT_Z1_diag.md.
- Lever 5 (over-linking B, existential "same" C, article before the lexicon D) was added by the coordinator at ~10:10 UTC, after
  HANDREAD_Z1_readok.md. It stays inside that decision.

Written from 10:20 UTC (date -u). **Every number here is development:**
- fresh5 was spent by step 1;
- the levers were designed after the hand read of fresh5 questions;
- the v2 variants were designed after reading v1's losses on fresh5.

These numbers are optimistic by construction. Only a fresh set can test them.

## Method
- `z1_levers.py` rebuilds the frozen pipeline in one process from the frozen runtime's own modules:
  - reader_merge.pref;
  - official_score.py `--title-anchor --tiebreak shortest`;
  - q1_oracle.answer.
- Each lever is a switch. The levers are code only: no model, and no gold at answer time.
- **Self-test:** with every switch off, all 400 PREF predictions and all 213 predictions of each of the four teacher arms equal the
  frozen per-question files. Differences: 0 in every arm. The estimated EMs equal RESULT_Z1_step1.md (79.28, 77.06, 78.82, 77.10 %).
- Run: `z1_levers.py run W RT` → levers_dev2.json, sha256 d576c132…; z1_levers.py sha256 059a309b… (the rerun after the docstring change gave the same JSON). CPU, OMP 1,
  about 6 s per pass.
- Arms:
  - **PREF** = the deployed 0.6B readers (R3r + base), measured on all 400 fresh5 questions.
  - **teacher arms** = step 1's best merge per cell on S (113 PREF-wrong + 100 PREF-right), with step 1's estimated EM on 400.
- "+g −l" counts questions gained and lost against the same arm without levers, on the same reads.

## Levers as built
- **L1 title-alias binding.** A read name that equals no context title, and joins none by q1_oracle.link's rule, is rewritten to the one
  title it matches by an alias rule. Three rules:
  - equal after a parenthetical is taken as its own form;
  - token subset with ≥ 2 name tokens on the smaller side and equal number tokens;
  - difflib ratio ≥ 0.9.

  If two titles match, the name is left unchanged. **L1s** is the same, but it never binds an object to its own subject's title (v2).
- **L2 conflict resolution.** For one subject and relation with non-equivalent values, drop the values not stated in their paragraph
  if any value is stated.
- **L3 merge losses.** pref keeps a secondary triple whose object is stated when none of the primary's values for that group is.
- **B conflict-checked linking.** q1_oracle.link's fuzzy joins are made one at a time. A join is refused if:
  - it puts two different context titles into one entity, or
  - it adds a kin contradiction: self-relation, or more than one of parent / child / spouse / sibling between two entities.

  **Bw** applies the kin check only to weak joins, where the shorter name has fewer than 3 name tokens (v2).
- **C bridge-end comparison.** When the goal has a bridge, only entities reached over it are compared, not the candidate itself. This
  is the bridge-end rule; no subject-type guard (the coordinator's preference).
- **D.** A value with a leading "the" is also looked up without it in the denote lexicon.

## Result (development, fresh5)

| lever set | PREF (400, measured) | 8-P0 T-FIRST (est.) | 8-P1 T-FIRST-F (est.) | L-P0 T-FIRST (est.) | L-P1 T-FIRST-F (est.) |
|---|---|---|---|---|---|
| none | 71.75 % (+0 −0) | 79.28 % (+0 −0) | 77.06 % (+0 −0) | 78.82 % (+0 −0) | 77.10 % (+0 −0) |
| L1 | 72.00 % (+1 −0) | 79.32 % (+3 −1) | 77.56 % (+2 −0) | 79.32 % (+2 −0) | 77.60 % (+2 −0) |
| L2 | 71.75 % (+0 −0) | 79.03 % (+0 −1) | 77.06 % (+0 −0) | 78.82 % (+0 −0) | 77.10 % (+0 −0) |
| L3 | 71.75 % (+1 −1) | 79.28 % (+0 −0) | 77.06 % (+0 −0) | 78.82 % (+0 −0) | 77.10 % (+0 −0) |
| L2+L3 | 72.25 % (+2 −0) | 78.78 % (+0 −2) | 77.06 % (+0 −0) | 78.56 % (+0 −1) | 77.10 % (+0 −0) |
| B | 71.75 % (+1 −1) | 79.53 % (+1 −0) | 77.32 % (+1 −0) | 79.32 % (+2 −0) | 77.60 % (+2 −0) |
| L1+B | 72.00 % (+2 −1) | 79.56 % (+4 −1) | 77.82 % (+3 −0) | 79.82 % (+4 −0) | 78.10 % (+4 −0) |
| C | 72.75 % (+4 −0) | 80.28 % (+4 −0) | 77.82 % (+3 −0) | 79.82 % (+4 −0) | 78.10 % (+4 −0) |
| D | 72.00 % (+1 −0) | 79.28 % (+0 −0) | 77.06 % (+0 −0) | 79.06 % (+1 −0) | 77.35 % (+1 −0) |
| B+C+D | 73.00 % (+6 −1) | 80.53 % (+5 −0) | 78.06 % (+4 −0) | 80.56 % (+7 −0) | 78.85 % (+7 −0) |
| L1+L2+L3 | 72.50 % (+3 −0) | 78.82 % (+3 −3) | 77.56 % (+2 −0) | 79.06 % (+2 −1) | 77.60 % (+2 −0) |
| L1+B+C+D | 73.25 % (+7 −1) | 80.56 % (+8 −1) | 78.56 % (+6 −0) | 81.06 % (+9 −0) | 79.35 % (+9 −0) |
| L1+L3+B+C+D | 73.25 % (+8 −2) | 80.56 % (+8 −1) | 78.56 % (+6 −0) | 81.06 % (+9 −0) | 79.35 % (+9 −0) |
| L1+L2+L3+B+C+D | 73.75 % (+9 −1) | 80.06 % (+8 −3) | 78.56 % (+6 −0) | 80.81 % (+9 −1) | 79.35 % (+9 −0) |
| v2: L1s | 72.00 % (+1 −0) | 80.03 % (+3 −0) | 77.56 % (+2 −0) | 79.32 % (+2 −0) | 77.60 % (+2 −0) |
| v2: Bw | 72.00 % (+1 −0) | 79.53 % (+1 −0) | 77.32 % (+1 −0) | 79.32 % (+2 −0) | 77.60 % (+2 −0) |
| v2: L1s+Bw | 72.25 % (+2 −0) | 80.28 % (+4 −0) | 77.82 % (+3 −0) | 79.82 % (+4 −0) | 78.10 % (+4 −0) |
| v2: Bw+C+D | 73.25 % (+6 −0) | 80.53 % (+5 −0) | 78.06 % (+4 −0) | 80.56 % (+7 −0) | 78.85 % (+7 −0) |
| **v2: L1s+Bw+C+D** | **73.50 % (+7 −0)** | **81.28 % (+8 −0)** | 78.56 % (+6 −0) | **81.06 % (+9 −0)** | 79.35 % (+9 −0) |
| v2: L1+Bw+C+D | 73.50 % (+7 −0) | 80.56 % (+8 −1) | 78.56 % (+6 −0) | 81.06 % (+9 −0) | 79.35 % (+9 −0) |
| v2: L1s+B+C+D | 73.25 % (+7 −1) | 81.28 % (+8 −0) | 78.56 % (+6 −0) | 81.06 % (+9 −0) | 79.35 % (+9 −0) |

### Each lever's harm on all 400 (PREF arm), and the L1 × B interaction
- L1 +1 −0. L2 +0 −0. L3 +1 −1. B +1 −1. C +4 −0. D +1 −0.
- L1 × B: L1 alone +1 −0, B alone +1 −1, both +2 −1. v2: L1s +1 −0, Bw +1 −0, both +2 −0.
- The teacher arms are measured on S (213) only. Their losses are listed per set in the table.

### The losses, read one by one (development)
- **B, PREF, maternal grandmother of Countess Johanna Magdalene.** The reads hold a wrong spouse fact (Johanna "spouse" Anna Magdalena).
  The right join of "Anna Magdalena of Birkenfeld-Bischweiler" with the title "Countess Palatine Anna Magdalena of
  Birkenfeld-Bischweiler" would make Anna both mother and spouse, so B refuses it. The reader's error, not the join, is the
  contradiction. Bw trusts joins whose shorter name has ≥ 3 name tokens.
- **L1, 8-P0, Tiberius (son of Justinian II)'s uncle.** A wrong sibling read "Justinian II" is bound through the title's
  parenthetical ("son of Justinian II" ⊇ {justinian, ii}) to Tiberius himself. Tiberius becomes his own sibling, and the answer is
  lost. L1s refuses a binding that relates an entity to itself.
- **L2 (8-P0 Cocktails; L-P0 This'll Make You Whistle).** L2 drops normalised country values ("United States", "United Kingdom")
  that the text writes as demonyms ("American", "British"). The string test of "stated" does not see them. L2 gains nothing anywhere.
- **L3, PREF, Balthasar of Nassau.** L3 keeps a base-reader value that is a run-together string ("Margaret George I of
  Leiningen-Westerburg"). L3 gains 1 and loses 1 in PREF and changes nothing in the teacher arms.

## Reading
- **Levers 2 and 3 do not work on these reads.**
  - Their gains are at most +2 (L2+L3, PREF only). They cost 1–2 questions in the teacher arms.
  - The cause is the definition of "stated" (string presence), which misses normalised values. RESULT_Z1_step1.md found the same
    weakness in the coverage base set.
  - Proposal: leave L2 and L3 out of the registration.
- **Lever 5 carries most of the gain; C alone is the largest single lever** (+3 to +4, no loss in any arm).
- **Lever 1 is small** (+1 to +3), smaller than RESULT_Z1_diag.md's "up to 15". Tracing the 15 L-P0 not_stated questions without a
  matching title (development, this session) found:
  - 3 true title-binding failures (Gaius (Caligula), Maria Alexandrovna (Marie of Hesse), Albert, Prince Consort);
  - 5 answer form;
  - 4 facts no reader wrote;
  - 1 over-linking ("Palatine");
  - 2 wrong reader values.

  **This corrects RESULT_Z1_diag.md's post-hoc reading** that "not_stated is mostly a name mismatch". That reading was labelled a
  hypothesis there, and the trace does not support it.
- **Best development set: L1s+Bw+C+D.**
  - PREF +7 −0 (71.75 → 73.50 %).
  - 8-P0 T-FIRST +8 −0 (79.28 → 81.28 % est.).
  - L-P0 T-FIRST +9 −0 (78.82 → 81.06 % est.).
  - It has no loss in any arm.
  - The 0.6B system alone stays far below 80 %. The gate is reachable only with teacher reads merged in.
- The margin over 80 % is about 1.3 points, 5 questions of 400. The levers and v2 were tuned on this set, so a fresh set will probably
  show less. That is a prediction, not a measurement.

## Not done
- The answer-form normaliser (coordinator: a separate arm, tuned on 2Wiki TRAIN gold forms only, frozen before it touches fresh5) is
  not built.
- Official alias check of the 14 answer-form predictions from HANDREAD and the not_stated trace: none is accepted. The aliases even
  hold mirrored forms the readers do not write: "Richard I of Normandy" against the read "Richard I, Duke of Normandy", "Otto I, Duke
  of Saxony" against "Otto I of Saxony".
- Fresh4 counterexamples to stripping qualifiers: gold "Richard I of Capua", "King Zhao of Wei". Fresh5: gold "Ivan Asen II of
  Bulgaria", "Princess Madeleine, Duchess of Hälsingland and Gästrikland".

## Limits
- One spent set, n = 400 (PREF) and 213 (S); the estimated EM extrapolates from S as in step 1.
- Every lever was designed or refined after seeing fresh5 questions.
- One run per configuration. The pipeline is deterministic on CPU: the self-test reproduces every frozen prediction.
