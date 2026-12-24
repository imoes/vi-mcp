# Z18 C-b RESULT: a gold-and-scorer check on the corrected FOLIO release

Status: counted. The coordinator recounted independently (own rerun of 547152ea byte-identical, own recount code, same numbers) and
passed it. Draft for the coordinator before any paper text. 2026-12-15.

**Scope.** A check of gold formulas and of our frozen scorer `z18_fol` on the corrected FOLIO validation release of Brunello et al.
(arXiv 2606.02837v2; github.com/dslab-uniud/Fixing-FOLIO-and-MALLS @ bac88aa1). No model ran, no reader output was read. **Nothing here
is a claim about the reader R1.7 / R0.6.** Prereg: PREREG_Z18C2.md, frozen 547152ea (pins `PREREG_Z18C2.sha256`). Outputs:
`OUTPUTS_Z18C2.sha256` (cc818784).

**Why C-a was not run.** The release is built on the Hugging Face FOLIO validation split with revised premise text; Z18 used FOLIO
v0.0. Of the 204 v0.0 rows, 13 align (story sentence set and conclusion equal after case folding, whitespace collapse, a stripped
final period and the old premises split into sentences); by exact string matching 10 (coordinator's count). That is below the floor
of 30, so re-scoring the frozen reader outputs could not decide anything (`Z18C2_ALIGN.sha256`, 0c5503ee).

## 0. Before the verdicts: what is excluded, unstable or failing

- **Excluded from the primaries:** the 6 conclusions with `NLI_requires_more_info` (the old arm has no such premise). Primary
  population: 196 of 202 conclusions. The 6 are in §4.
- **`unstable_timeout`: 0.** The two passes agreed on every item and arm; there were no timeouts at all.
- **Outcome classes, all 202 items:** new arm 161 decided, 30 `unnormalized`, 7 `inconsistent`, 4 `too_big`; old arm 127 decided,
  75 `unnormalized`.
- **K1 pre-check (string level, the 15 stories with `corrected` = no):** 10 `equal`, 4 `piece count differs` (story_80, 96, 107,
  203), 1 `parse failure` (story_292). Classified by reading in §3.

## 1. Verdicts (PREREG_Z18C2 §5)

| | measure | value | rule | verdict |
|---|---|---|---|---|
| H1 | new arm = `label_z3`, jointly decided | **154 / 159 = 0.9686**, Wilson 95 % [0.9285, 0.9865]; jointly decided 159/196 (159/202 with the 6) | point estimate ≥ 0.95, floor 30 | **SUPPORTED** |
| H2 | "decided and = label", new vs old, paired | new only **58**, old only **9**; exact one-sided McNemar p = 3.4 × 10⁻¹⁰ | new > old, p < 0.05, floor 10 discordant | **SUPPORTED** |
| H2 carrier | new-only pairs by old state | from old `undecided` **42**, from old `unequal` **16** | larger part | **parse/decide coverage**, not gold content |
| K1 | same outcome in both arms (uncorrected story and conclusion) | 31 items, 1 disagreement (concl_292_163) | any disagreement | **NOT label-preserving** (frozen code's verdict) |
| K2 | two passes | 0 differences | any non-timeout difference → STOP | passed |

Read with the table:
- **H1's margin is small.** The point estimate decides, as frozen, but the Wilson lower bound 0.9285 is below the 0.95 bar. All 5
  disagreements have the same shape: we answer Uncertain where Z3 answers True or False (concl_306_85, 379_103, 379_104, 361_109,
  361_110). The old arm against `label_old_z3`, descriptive only: 117/123 = 0.9512, Wilson [0.8977, 0.9775].
- **H2 is a coverage result.** By the frozen carrier rule, the gain comes mainly from items whose old gold did not pass our normaliser
  (42), not from items where the old gold was decided and wrong (16). We do not claim "gold noise" from H2. The 16 old-`unequal` →
  new-`equal` items are a smaller part: in them the corrected formulas changed a decided wrong label into the right one.
- **K1, stated with the frozen verdict, not relabelled.** (a) The one disagreement is an old-arm normaliser failure (`unnormalized`,
  story_292) against a decided new-arm False; it is not two decided labels that differ. (b) Of the 31 K1 items, 30 are decided in both
  arms, and all 30 agree. (c) **Finding about our own prereg:** §5 says "our decided label must be equal in both arms", the frozen code
  compares outcomes including failure classes. The reported verdict is the code's.

## 2. Measures

**M1 parse coverage** (strings accepted by `folio_formula` + `parse`):

| arm | stories | conclusions | background | all |
|---|---|---|---|---|
| old | 337/377 (corrected=no 55/56, yes 282/321) | 183/202 (no 124/128, yes 59/74) | — | 520/579 = 0.898 |
| new | 453/467 (no 64/64, yes 389/403) | 198/202 (no 125/128, yes 73/74) | 3/13 | 654/682 = 0.959 |

All failures are `unnormalized`. Story counts differ between arms because the new story is split at top-level ∧ (§3).

**M2 solver = label** (196 primary items): old 105/196 = 0.536, new 154/196 = 0.786.

| split | old arm | new arm |
|---|---|---|
| conclusion corrected = no | 83/125 = 0.664 | 99/125 = 0.792 |
| conclusion corrected = yes | 22/71 = 0.310 | 55/71 = 0.775 |
| story corrected = no | 31/37 = 0.838 | 37/37 = 1.000 |
| story corrected = yes | 74/159 = 0.465 | 117/159 = 0.736 |
| is_original_correct = no | 17/62 = 0.274 | 46/62 = 0.742 |
| is_original_correct = yes | 88/134 = 0.657 | 108/134 = 0.806 |

**M3 solver = Z3** (jointly decided): new 154/159 = 0.969 (conclusion corrected no 99/100, yes 55/59); old 117/123 = 0.951.

**H2 table** (old state × new state, 196 items): equal|equal 96, equal|undecided 8, equal|unequal 1, undecided|equal 42,
undecided|undecided 29, undecided|unequal 2, unequal|equal 16, unequal|unequal 2.

## 3. K1 pre-check, read by id

- **story_80, 96, 107, 203 (`piece count differs`): the split rule over-splits.** In each, one premise sentence is itself a ground
  conjunction (story_107: "German(heinrichSchmidt) ∧ Politician(heinrichSchmidt)"; story_203: "HouseholdAppliance(duster) ∧
  ¬Suck(duster)"; story_80 three such premises; story_96 two). The top-level ∧ split cuts them into separate pieces (old 2/5/5/4
  lines → new 4/6/8/6 pieces). The formulas are the same; the release did not change them. Harmless for C-b (a set of premises equals
  their conjunction), **but it breaks per-sentence alignment**: C-c cannot use the top-level ∧ split to recover one formula per
  sentence.
- **story_292 (`parse failure`): the release changed a story flagged `corrected` = no.** Old premise 2:
  `∃x ∃y (Bird(x) ∧ Bird(y) ∧ Hawk(x) ∧ Hawk(y) ∧ ¬(x=y))` (equality, which our parser does not accept → `unnormalized`); new:
  `∃x (Bird(x) ∧ Hawk(x))`. That is a different formula under a `corrected` = no flag (see §5).

## 4. The 6 background-knowledge items (outside the primaries)

| id | label | old arm | new with premise | new without | Z3 |
|---|---|---|---|---|---|
| concl_213_52 | False | Uncertain | unnormalized | unnormalized | False |
| concl_2_58 | False | unnormalized | unnormalized | unnormalized | False |
| concl_83_75 | False | Uncertain | unnormalized | Uncertain | False |
| concl_472_100 | True | Uncertain | True | Uncertain | True |
| concl_472_101 | False | Uncertain | False | Uncertain | False |
| concl_183_115 | False | unnormalized | unnormalized | unnormalized | False |

The extra premise makes 2 of 6 right (472_100, 472_101); 4 stay undecided under our normaliser (the background formulas parse 3/13).

## 5. Exploratory, after the result (not preregistered)

Prompted by story_292, I compared `FOL_sentence_old` with `FOL_sentence_new` for the 128 conclusions flagged `corrected` = no.
The paper defines `corrected` as "whether the new FOL formula (FOL_sentence_new) is different from the original one" (Appendix D).
- 12 of 128 differ as text. 5 are equal after our normaliser (parentheses only).
- 7 differ in substance or in a way our normaliser cannot compare: concl_120_70 (`Starring(y, x)` → `Star(x, y)`), concl_262_111
  (equality removed), concl_315_124 (`¬(SoloEV(c) ∧ Car(c))` → `¬SoloEV(c) ∧ Car(c)`, a different meaning), concl_386_171 (a
  disjunction rewritten as an implication), concl_51_177 (constant `tokyo` → `tokyoolympics`), concl_467_127 and concl_330_131 (both
  with equality; both unnormalized in at least one arm).
- Together with story_292: **at least 8 records flagged `corrected` = no carry a changed formula.** Hypothesis: the flag records the
  annotators' verdict on correctness, and some edits were made as convention or clean-up without setting it (the paper's own note on
  "ontological looseness" in Appendix D points that way). Not checked with the authors.

## 6. Reading

**Measured:**
- Our frozen scorer and the release's Z3 encoding agree on 154 of 159 jointly decided corrected conclusions (0.969), and on 117 of 123
  original ones (0.951). Every new-arm disagreement is ours Uncertain against a decided Z3 label.
- On the corrected gold our scorer reproduces the label for 154 of 196 conclusions; on the original gold for 105 of 196. The gain is
  carried by coverage (42 items whose old gold our normaliser rejected), with a smaller content part (16).
- 30 `unnormalized` conclusions remain on the new arm; our normaliser rejects equality and other forms the corrected release uses.

**Hypothesis (not tested):**
- The 5 H1 disagreements come from our bounded domain (at most 4 fresh constants) or the plural/name merge; none was read.
- For Z18/Z18c on FOLIO v0.0: part of the 27/204 ineligible items there may also be coverage of our normaliser rather than wrong
  gold. C-b cannot say how much, because the versions do not align (13/204).

## 7. Limits

- The release is the Hugging Face validation split, not Z18's v0.0; nothing transfers item by item.
- `label_z3` is the authors' Z3 encoding, not run by us; agreement is agreement of two tools.
- Our scorer is a bounded-domain decider without equality; it is not a complete first-order prover.
- K1's code and prereg wording differ (§1); the code's verdict stands.
- §5 is post hoc and exploratory.
- Paper reading level: 2606.02837v2 full text extracted; read verbatim: Introduction with Contributions, §2–2.1, Table 1, Appendices B,
  D and the start of E. The rest of E and F–N are not read. The paper's "17 labels (∼8.4%)" stands as found: 17/275 = 6.2 %, 17/202 =
  8.4 % (which base is meant is our hypothesis, not resolved).
- Licences as found, not resolved: release README CC BY 4.0 (no LICENSE file); GitHub Yale-LILY/FOLIO CC BY-SA 4.0; Hugging Face card
  metadata MIT. Nothing was redistributed.

## 8. Consequences for C-c (the reader arm in the B prereg)

- The top-level ∧ split does not give one formula per sentence: 4 of the 15 uncorrected stories already over-split. C-c needs a
  different alignment (or must score whole stories, not lines), and its NOT-TESTABLE rule (pieces ≠ sentences) would fire often. This
  is to be counted on all 73 stories in the B prereg, before any reader run.
- 30 new-arm conclusions are `unnormalized` for our scorer; whatever the reader writes, those items cannot be scored correct. C-c must
  report against the 161 decided items, or extend the normaliser first (equality) under its own prereg.

## 9. Run record

- Pin re-check 2026-12-15T12:58:15Z, HEAD 547152ea, 6/6 OK (`precheck.log`).
- Run 12:58:19Z–12:58:25Z (date -u), exit 0, no `stop.json`; one heavy process; Z18b venv, clingo 5.8.3.
- Outputs (sha256, `OUTPUTS_Z18C2.sha256`): items.jsonl a6483452…, strings.jsonl 3b63f871…, summary.json a7ab363b…, timing.json
  f461e9d3…, precheck.log bef316f6…, run.log 9aa92f6d….
- Coordinator recount: passed (own rerun byte-identical for items, strings, summary; own code, same numbers; z3 fields and corrected
  flags match the release).
