# Z1 lever 4 — hand read of the read_ok questions (07.12.2026, no GPU, development on the spent set fresh5)

Mandate: user decision 07.12.2026 ~10:00 UTC ("Alle vier"), relayed by the coordinator: the four offline levers of
RESULT_Z1_diag.md, lever 4 first. Written from 10:08 UTC (date -u). Every number here is **development** on fresh5, which step 1 spent.

## Material
- Arm: L-P0 T-FIRST, the arm whose split RESULT_Z1_diag.md reports. It has 13 read_ok questions in the PREF-wrong group, plus 1 read_ok
  question in the PREF-right group, which is the harm the arm causes there. All 14 are read here.
- diag/diag_step1.json sha256 a9f86195… (equal to RESULT_Z1_diag.md).
- `handread_readok.py W RT` prints for each question:
  - the reads of the gold relations;
  - each reader's own values of the last gold relation (R3r, base, 8B teacher P0, large teacher P0);
  - a trace of the frozen answer program on the arm's reads: goal, the name clusters of q1_oracle.link, and for comparisons the
    country facts with their lexicon (denote) entries.
- Output: 14 questions, sha256 f2c7d8b4…. Every traced answer equals the scored prediction in cells/L-P0_per_TFIRST.jsonl, 14 of 14.
- One reader (this session), not blind. The classes below come from the trace, not from judgement alone. The single judgement step is
  "the prediction names the same entity as gold, in another form".

## Result: four causes; two are new, both in the answer program, not in reading or merging

| cause | questions (of 13 wrong) | harm (of 1) | where | new? |
|---|---|---|---|---|
| A. answer form: right entity, other string than the gold label | 8 | 1 | reader string → answer | known (DIAGNOSIS_Z1.md, fresh4) |
| B. over-linking: q1_oracle.link merges different people | 2 | 0 | answer program | **new** |
| C. existential "same": a type-violating fact on the candidate decides | 2 | 0 | answer program (COMPARE) | **new** |
| D. lexicon miss: a leading article ("the US") | 1 | 0 | answer program (denote lookup) | new, small |

**B, C and D, the answer program's own errors, are the fifth cause asked about: 5 of the 13 questions.** None of levers 1–3 reaches
them. Lever 1 (title alias) makes linking *looser*; B is linking that is already *too loose*.

### A. Answer form (questions 3, 4, 5, 6, 9, 10, 11, 12; harm 14)
| # | gold | prediction | other readers |
|---|---|---|---|
| 3 | 1934 | January 1934 | all four readers write "January 1934" |
| 4 | Mount Nemrut | Tomb-sanctuary of Antiochus atop Mount Nemrut in Turkey | the 8B teacher wrote "Mount Nemrut" (8-P0 answers it) |
| 5 | Anna Feodorovna | Anna Feodorovna of Ratnie | all four: "… of Ratnie" |
| 6 | Richard I | Richard I, Duke of Normandy | all four |
| 9 | Charles Louis | Prince Charles Louis of Hohenlohe-Langenburg | all four |
| 10 | Otto I | Otto I of Saxony | all four |
| 11 | Grammy | 5 Grammy Award nominations | the 8B teacher wrote "Grammy Award" (8-P0 answers it); arguably also a wrong value (nominations) |
| 12 | Constantinople | Eyüp Palace, Constantinople | R3r "Eyüp Palace"; base and both teachers longer |
| 14 (harm) | American | German-American | R3r wrote "American"; PREF answers it; T-FIRST puts the teacher's value first |

- In 6 of the 9, every reader writes the same longer form: it is the paragraph's own wording, and gold is a shorter label. This is not
  a reading loss and not a merge loss. No reader or merge choice among the existing reads can fix these 6.
- In 3 (4, 11, 14), another reader had the gold form. The merge order chose the longer one. This is lever 2/3 territory, but lever 2's
  rule ("the value whose object string occurs in the subject's paragraph") does not separate them: both forms occur in the text.

### B. Over-linking (questions 1, 2)
`q1_oracle.link` joins two names when one name's token set is a subset of the other's. The join is transitive, by union-find.
- **1, Mariamne III's paternal grandfather** (gold Herod the Great):
  - The reads hold "Aristobulus IV child Herod".
  - The single token "herod" joins "Herod", "Herod the Great", "Herod of Chalcis", "Herod Agrippa I" and "Agrippa I" into one entity.
  - The answer takes that entity's first surface form, "Herod of Chalcis".
  - Gold facts lack the bare "Herod", so they answer correctly.
- **2, Sultan Hatun's mother-in-law** (gold Emine Hatun): {sultan, hatun} ⊂ {valide, sultan, emine, hatun}, so the read value "Valide
  Sultan Emine Hatun" becomes the question's own subject. The answer is "Sultan Hatun".

### C. Existential "same" (questions 7, 8)
COMPARE derives `yes` when *any* reachable node of each candidate has *any* attribute value with the same meaning. `reach(C,C)` makes
the film itself such a node.
- In both questions the large teacher wrote "country of citizenship American" for each film, a person relation on a work.
- The directors' values are read correctly (American/British; American/Australian), but the films' own spurious values give `yes`.
- Question 7 also shows a goal-slot error: "Beauty And The Bad Man and Wild Child (Film)" was split at the first "and" into "Beauty"
  and "The Bad Man and Wild Child (Film)". Linking repaired it here; elsewhere it may not.

### D. Lexicon miss (question 13)
The value "the US" has no denote entry; "US" has one (denote2.jsonl line 164). The leading article blocks the lookup, so "the US"
and "American" never share a meaning, and the answer is `no`.

## What it means for the levers
- **Levers 1–3 do not touch any of the 13 read_ok questions.**
  - Lever 1 targets not_stated name mismatches (up to 15 questions).
  - Levers 2 and 3 target conflict and lost_in_merge (8 + 5).
  - read_ok is a different set.
- **A fifth lever, code in the answer program** (proposal, nothing changed):
  - B: a single-token name never joins by subset, and no join may pass through it. Alternative: no transitive join where it would
    merge two names that each carry a distinguishing token.
  - C: when the goal has a bridge relation, compare only values at the bridge's end, not at the candidate itself. Alternatively a
    subject-type guard: drop person relations (citizenship, birth, death, parents) from a subject that has work relations
    (director, performer, publication date).
  - D: strip a leading article before the lexicon lookup.
  - Upper bound on these 13: 5 questions. On the whole set, the rules may also break right answers. That has to be measured on all
    400 fresh5 questions (harm on PREF-right) before any fresh-set registration.
- **Answer form (A) is the largest class (8 + 1 harm).** Six of them no reader choice can fix. A code rule would be a
  surface-form normaliser:
  - drop a trailing ", <title> of X" or " of <place>" after a personal name;
  - drop a leading honorific;
  - reduce a date to the granularity the question type takes.
  - It conflicts with gold forms that keep the qualifier (fresh4: gold "Richard I of Capua", "King Zhao of Wei"). The direction is
    not knowable from the read alone.
  - A rule could be tuned on 2Wiki TRAIN answers (gold label forms), not on fresh5. It is a hypothesis with a real harm risk.
    Whether to try it is a decision for the coordinator.

## Limits
- One arm and 14 questions; one reader who knew the arms' classes; development on a spent set.
- read_ok is assigned by z1_diag.classify's string matching. A question with a conversion loss and also a not-stated fact is counted
  elsewhere (RESULT_Z1_diag.md, class order).
- B and C were traced on these questions only. How often they decide a question across the 400 is not counted yet.
