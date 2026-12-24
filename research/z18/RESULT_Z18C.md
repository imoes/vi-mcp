# Z18c RESULT (DRAFT for the coordinator): the ProverQA-hard and FOLIO breaks, classified by code against gold FOL

Status: **draft (revision 2, after the coordinator's check of a5340afb).** Counted first and verified by the coordinator
(2026-12-15 ~11:16Z, §6). Prereg `PREREG_Z18C.md` (frozen 74b9f6f0), addendum 1 (955b487f), pin file `PREREG_Z18C.sha256` sha
57e02d97…, 21 lines. Addendum 2 (49f64439, exploratory, post-result, decides nothing): union repairs, §3 b. CPU only, existing
outputs only.

## 1. Decision (as frozen, §6)

**H ("the plural universal surface form is the main break") is FALSIFIED on both benchmarks**, by row 2 of the verdict table (F1:
the `univ-plural` repair is not strictly ahead of every other surface class). All six reader runs give the same verdict on both
benchmarks; the label is "stable over seeds".

| R1.7 s3 (median seed, RESULT_Z18.md lines 81 and 84) | ProverQA-hard | FOLIO |
|---|---|---|
| eligible items | 487 / 500 | 177 / 204 |
| not eligible (reason) | no gold 11, oracle ≠ label 2 | gold unparsed 10, no gold 7, oracle ≠ label 10 |
| W items (eligible, wrong before repair) | 333 | 108 |
| recovered by the `all` repair | 304 | 108 |
| recovered by one surface class: fact / univ-plural / univ-singular / univ-unmarked / existential | **104** / 2 / 0 / 1 / 0 | **15** / 5 / 6 / 6 / 4 |
| F1 (univ-plural ≤ some other class) | holds (2 ≤ 104) | holds (5 ≤ 15) |
| break rate univ-plural, lines, Wilson 95 % | 133 / 206 = 0.646 [0.578, 0.708] | 95 / 236 = 0.403 [0.342, 0.466] |
| break rate univ-singular, lines, Wilson 95 % | 284 / 495 = 0.574 [0.530, 0.617] | 82 / 164 = 0.500 [0.424, 0.576] |
| F2 (plural rate ≤ singular rate) | does not hold | holds |
| share (univ-plural / all) | 0.0066 | 0.046 |
| verdict | **FALSIFIED (row 2)** | **FALSIFIED (row 2)** |

- **Scope of the verdict:** it is about the frozen verb-rule operationalisation of "plural" (§4.2 of the prereg). The read-check
  found that rule's grammatical number wrong on 5 of 16 sampled universal lines (§3 b); the exploratory union repairs of ADD2
  (E1, E2, §3 b) show what the universal sentences recover as a group.
- The empty-repair check found 0 mismatches in all 12 run × benchmark cells (ADD1), so no item left the repair counts.
- Alignment rule 2 (whitespace and trailing punctuation) matched 0 lines on both benchmarks; every gold line came from the exact
  match.
- Against the expectations (§7, an estimate before data): ProverQA-hard FALSIFIED was expected, and the eligible share (97.4 %) is
  above the expected 90 %. FOLIO was expected PARTLY or FALSIFIED, with `structure` the largest failure class: both hold. Its
  eligible share is 86.8 %, not near the 50 % line as feared.

## 2. What breaks instead (reported beside; decides nothing)

**2.1 ProverQA-hard: the fact lines.** 7749 of 9195 eligible lines (84 %) are facts (no quantifier), and 4236 of them (54.7 %) are
not `clean`. Repairing only the broken fact lines recovers 104 of the 304 items the `all` repair recovers. By failure class over
all lines of R1.7 s3: `structure` 3715 (connective 1797, granularity 1122, polarity 796), `naming` 1160, `constant` 181,
`unparsed` 57, clean 4082. Repairing by failure class: `structure` 80, `unparsed` 18, `naming` 5. By rule shape:
`ground-compound` 19, `ground-literal` 15, `univ-disj-or-xor` 4.

**2.2 The breaks are spread over the lines of an item.** A single-class repair cannot recover an item that also has broken lines of
another class, and most W items have broken lines in two or more surface classes:

| R1.7 s3 | W items | broken lines in one surface class | in two or more | in none | univ-plural recovered within the one-class group |
|---|---|---|---|---|---|
| ProverQA-hard | 333 | 50 | 283 | 0 | 0 |
| FOLIO | 108 | 12 | 96 | 0 | 3 |

On FOLIO no single surface class recovers more than 15 of 108; the `all` repair recovers all 108. So F1 compares classes that each
reach only a small part of the items. That is the frozen test, and it is the honest reading: on these benchmarks no surface form
is the main break.

**2.3 The univ-plural break rates.** ProverQA-hard: plural 0.646 against singular 0.574. The intervals overlap, and plural lines
are 206 of 9195. FOLIO: plural 0.403 below singular 0.500. Over all six runs, ProverQA-hard plural lines break in 133–146 of 206
and singular in 284–307 of 495; FOLIO plural 86–102 of 236, singular 74–90 of 164.

**2.4 Naming kinds** (deviating pairs, R1.7 s3): ProverQA-hard granularity 609, different word 432, other 166, inflection 79,
function word 11; FOLIO granularity 53, different word 35, other 19, function word 8, inflection 4. Inflection, the ProntoQA form
(RESULT_Z18 §5.5, (d)), is a small part on real-word benchmarks.

**2.5 Training forms** (`r_train.jsonl`, by the §4.2 verb rule on sentences whose training target has an outer ∀): univ-plural
5145, univ-singular 7042, univ-unmarked 3390; besides these, fact 5852, existential 109, other 6. Plural universal sentences of
real words are frequent in the reader's training. This fits Z18b's scoped reading (invented-noun plural morphology) and does not
test it.

**2.6 Statement predicates absent from the context** (as RESULT_Z18 §5.4, reader, parsed items): ProverQA-hard 280 of 452, FOLIO
96 of 190.

**2.7 First word against verb rule** (beside, §4.2): disagreements 11 lines on ProverQA-hard, 3 on FOLIO.

## 3. Read-check of 20 lines per benchmark (§8; GO by the coordinator after its recount)

Drawn by code (`z18c_breaks.py sample`, `random.Random(20261215)` over the sorted eligible lines of R1.7 s3; `sample.json` sha
e340d5f9…). I read the sentence, the gold formula, the reader formula and the assigned classes of these 40 lines. Nothing was
changed by it; the findings are limits of §4, named here.

- **(a) `structure:connective` also holds argument decomposition.** In 6 of the 9 lines assigned `connective` in the sample, the
  reader did not change a connective. It split a verb phrase into a binary relation with an object constant, for example
  "Addilynn embraces challenges." → `embrace(addilynn, challenges)` against gold `embraces_challenges(Addilynn)`; likewise
  `has(jayceon, strong_motivation)`, `experiment_with(ingredients, melissa)`, `baked_by(x, melissa)`. The other 3 are genuine
  connective errors (∨ for ⊕; `¬(A ⊕ B)` for "either A or B"). The §4.1 sub-class takes "same atom count, different skeleton" as
  connective and so cannot tell an argument change from a connective change.
- **(b) The verb rule misses plurals with a lexical verb.** "Vampires suck.", "Composers write music pieces." and "All of Max's
  favorite animals love to sleep." are `univ-unmarked`, not `univ-plural`. One singular sentence went to `univ-plural`, because the
  first be/have/do form was in the consequent ("If someone studies, then they are a student."); ProverQA-hard has one more ("For
  any lemur, if they …, then they have …"). FOLIO universal lines in the sample: 4 of 12 assigned the wrong grammatical number;
  ProverQA-hard: 1 of 4.
  - **Does this touch the verdict? CORRECTION of the first draft (a5340afb).** It claimed a bound: "plural and unmarked repairs
    together recover at most 2 + 1 = 3 (ProverQA-hard) and 5 + 6 = 11 (FOLIO)". That is **not a bound**. A union repair can
    recover items that neither single repair recovers, namely items with broken lines in both classes, and such mixed items are
    the common case (§2.2). The coordinator pointed this out. The question is answered by the exploratory union count of ADD2
    (E1, E2), below.
  - **ADD2 (EXPLORATORY, post-result, decides nothing):** E1 = repair of `univ-plural` ∪ `univ-unmarked`, E2 = repair of all
    three universal classes, against the fact repair, on R1.7 s3. The coordinator ran it first; my run's `union.json` is
    byte-identical (sha 8445dc8e…, 11:19:54–11:19:58Z, exit 0, consistent with `counts.json` on both benchmarks).

    | R1.7 s3, recovered of W | fact | univ-plural | univ-unmarked | univ-singular | E1 (plural ∪ unmarked) | E2 (all universal) |
    |---|---|---|---|---|---|---|
    | ProverQA-hard (W 333) | **104** | 2 | 1 | 0 | 3 | 4 |
    | FOLIO (W 108) | **15** | 5 | 6 | 6 | 12 | 19 |

    - FOLIO's E1 (12) exceeds the sum of its two single repairs (5 + 6 = 11). This shows directly that the corrected "bound" was
      none.
    - E1 stays below the fact repair on both benchmarks. So a plural-specific break does not appear under the looser number
      assignment either.
    - On FOLIO all universal sentences together (E2, 19) recover more than the fact class (15). That is a union of three classes
      against one class, not a like-for-like comparison.
    - On ProverQA-hard the facts dominate by far, whatever the number assignment.
- **(c) FOLIO gold FOL is not always aligned with its premise.** In folio_val_95 the sentence "Fluffy is Tom's cat." sits at the
  index of a biconditional about rent in `premises-FOL`, though both lists have 9 entries. Counted afterwards on the gold file
  (not preregistered): 10 of 204 FOLIO records have lists of different length (folio_val_9, 10, 11, 87, 105, 106, 107, 173,
  174, 175); 3 of them are eligible, and all 3 are W items: folio_val_105, folio_val_106 and folio_val_107. An index shift with
  equal lengths, as in folio_val_95, cannot be detected by code.
- **(d) The gold formula is sometimes looser than the sentence.** "If a cartoon character is ugly, then it is not popular." has
  gold `∀x (Ugly(x) → ¬Popular(x))`. The reader's `cartoon_character(x) ∧ ugly(x)` is more faithful and counts as
  `structure:granularity`. ProverQA-hard: "Everyone either sets goals or stays disciplined, but not both is not necessarily true."
  has gold `∀x (sets_goals(x) ⊕ stays_disciplined(x))`, which drops the outer negation.
- **The rest fits.** Clean lines are clean (consistent names count, as in the scorer), polarity errors are polarity (`¬(A ⊕ B)` for
  "A ⊕ B"), a misspelt constant (`lumlm`) is `constant`, and dropped conjuncts or antecedents are `granularity`.

## 4. Reading

- **Z18b's break does not carry over, as operationalised here.** On real-word benchmarks the plural universal form (by the frozen
  verb rule) is not strictly ahead in recovery: its repair recovers 2 of 304 items on ProverQA-hard and 5 of 108 on FOLIO.
  - Break rates, plural against singular: on ProverQA-hard plural lines break more often, 0.646 [0.578, 0.708] against 0.574
    [0.530, 0.617], with overlapping intervals; on FOLIO they break less often, 0.403 [0.342, 0.466] against 0.500 [0.424, 0.576].
  - Real English plural universals are frequent in the reader's training (§2.5).
  - **Hypothesis (not tested here):** the ProntoQA break was the plural morphology of invented nouns (Z18b's scoped reading of
    arm A), which these benchmarks do not have.
- **Measured:** on ProverQA-hard the fact lines are the largest single recovery class (104 of 304).
  - **Hypothesis (not tested):** two kinds of error inside them:
    - verb phrases decomposed into a binary relation with an object constant, inconsistently across lines (§3 a);
    - "either … or" compounds given the wrong connective or negation (∨ against ⊕, `¬(A ⊕ B)`).
  - §2.1's `structure:connective` count (1797) mixes both and cannot be split without a new rule.
- **On FOLIO the breaks are spread:** 96 of 108 W items have broken lines in two or more surface classes. No single
  surface-class repair recovers more than 15 of them, while the repair of all lines recovers all 108. In the exploratory union of
  ADD2, all universal sentences together recover 19 (§3 b).

## 5. Limits

- The classes are defined against gold FOL. Equivalent formulas of a different shape count as `structure`, and gold looser than the
  sentence counts against the reader (§3 d).
- **Verdict sensitivity:** the verdict is about the frozen verb-rule operationalisation, which assigned the wrong number on 5 of 16
  sampled universal lines (§3 b). In ADD2 (exploratory) the plural ∪ unmarked union stays below the fact repair on both
  benchmarks (3 vs 104, 12 vs 15).
- FOLIO alignment trusts the list index (§3 c).
- **What the coordinator's recount covers:** it re-derives the decision layer from the per-item and per-line classes and does not
  reclassify lines from the raw outputs. The byte-identical rerun covers the code's determinism, not its classifier logic; the
  read-check (§3) is what probes that, on 40 lines.
- These are design-touched outputs (RESULT_Z18 §5.5): the result steers a next recipe; it is not an independent test.
- The read-check rules (§3 a–d) were found by looking. A test of the hypothesis in §4 needs a rule fixed before counting, and
  fresh items or a split that has not been looked at.

## 6. Coordinator check

- 28 / 28 output shas verified on its copy.
- It reran the frozen code at 955b487f with the same interpreter (step 0, then count) into its own directory: both exit 0, and all
  26 output files are byte-identical.
- Its own decision code (`coord_recount.py`, reading only items_*/lines_*) applied §6 + ADD1. It obtained row 2 FALSIFIED on both
  benchmarks for R1.7 s3, "stable over seeds", and the same eligible, W and recovered counts as `counts.json`.
- It checked the first draft (a5340afb). It found the false "bound" of §3 b, asked for the ADD2 union count and ran it first on
  its copy (union.json 8445dc8e…), and asked for the text fixes made in this revision:
  - the scope of the verdict (§1);
  - the measured parts separated from the Hypotheses, with the break-rate numbers (§4);
  - no overstatement of the all-lines repair (§4);
  - the ids in §3 c.

## 7. Run record

- Step 0: 2026-12-15 11:10:32–11:10:39Z, exit 0; all 12 cells reproduce `score_primary.json`. Interpreter and clingo 5.8.3 are
  recorded in `step0.json` (data directory, not in the repository).
- Count: about 11:10:50–11:11:37Z, exit 0, no `stop.json`, empty stderr. `counts.json` sha d6bf7d64….
- Sample: `sample.json` sha e340d5f9…, drawn after the coordinator's GO.
- ADD2: `z18c_union.py` (pins `PREREG_Z18C_ADD2.sha256` ea55f066…), 11:19:54–11:19:58Z, exit 0, `union.json` 8445dc8e…,
  byte-identical to the coordinator's run.
- Data notes: the FOLIO length-mismatch count (§3 c) was made afterwards with a one-off read of the gold file. The read-check
  printer is a scratch script; it prints the sampled lines only and computes nothing.
