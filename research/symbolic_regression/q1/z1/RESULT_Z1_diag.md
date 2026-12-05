# Z1 proposal 3 result — why PREF-wrong questions stay wrong with teacher reads merged in (02.12.2026, no GPU)

Plan: PLAN_Z1_diag.md, committed in 1bbf0881 (sha256 1c584489…; diag_step1.py 96d4d056…) before the run. Written 02.12.2026
from 10:50 UTC (date -u). Descriptive, on a spent set; no gate.

## Run
- `diag_step1.py gold` (CPU, frozen scorer call): 10:49 UTC, 3.6 s.
  - **Gold-fact ceiling on S: gold facts answer 101 of the 113 PREF-wrong questions and 98 of the 100 PREF-right ones.**
  - Files: diag/per_GOLD.jsonl 55888f4b…, score_GOLD.json 10fde99d….
- `diag_step1.py diag` → diag/diag_step1.json, sha256 a9f86195… (step-1 work dir, outside the repo).

## Classes of the 113 PREF-wrong questions (plan §2, first match wins)

| class | PREF | 8-P0 T-FIRST | 8-P1 T-FIRST-F | L-P0 T-FIRST | L-P1 T-FIRST-F |
|---|---|---|---|---|---|
| right | 0 | 33 | 27 | 34 | 30 |
| gold_wrong (beyond reading) | 12 | 10 | 10 | 9 | 10 |
| not_stated | 30 | 24 | 24 | 22 | 23 |
| missed_N (both annotators: not stated) | 18 | 16 | 18 | 18 | 18 |
| missed_split | 2 | 1 | 1 | 1 | 1 |
| lost_in_merge (a 0.6B reader had it) | 12 | 4 | 6 | 5 | 4 |
| missed_unlabelled | 0 | 0 | 0 | 0 | 0 |
| missed_YI (true reader miss) | 17 | 3 | 4 | 3 | 4 |
| conflict | 4 | 9 | 8 | 8 | 8 |
| read_ok (read, still wrong) | 18 | 13 | 15 | 13 | 15 |

- Harm (PREF-right questions lost):
  - 8-P0: 1 (not_stated);
  - 8-P1: 2 (not_stated, lost_in_merge);
  - L-P0: 2 (lost_in_merge, read_ok);
  - L-P1: 3 (not_stated, lost_in_merge, read_ok).
- missed_unlabelled is 0 in every arm, as the plan expected: every missed fact is in the labelled base set or was read by a 0.6B
  reader.
- **Proposal 3's split, L-P0 T-FIRST (79 still wrong):**
  - fact not stated (not_stated + missed_N): 40;
  - read but not used (conflict + read_ok): 21;
  - beyond reading (gold_wrong): 9;
  - lost in merge: 5;
  - reader miss (missed_YI): 3;
  - split label: 1.

## Predictions (plan §4)
- **P1, "gold_wrong is the largest class": wrong.** It is 9–12 per arm. The pipeline answers 101 of 113 PREF-wrong questions from
  gold facts. Unlike what fresh4's diagnosis led me to expect, the pipeline after reading is not the main limit on S.
- **P2, "not_stated + missed_N exceed missed_YI in every arm": supported.** 48 > 17 (PREF), 40 > 3 (8-P0), 42 > 4, 40 > 3, 41 > 4.
- **P3, "from PREF to L-P0, missed_YI falls most; read_ok + conflict change by ≤ 5": supported.**
  - missed_YI 17 → 3 (−14), the largest fall; then not_stated −8 and lost_in_merge −7.
  - read_ok + conflict 22 → 21.
  - The teacher removes reading losses; conversion losses stay.

## Post hoc (after the run, 10:50–10:52 UTC; descriptive). It changes the reading of "not_stated"
L-P0 wins 8 questions that PREF had as not_stated. Looking at them showed the teacher had written the "not stated" fact every time.
Each of those subjects has no paragraph under its gold name (z1_diag.classify counts that as not stated).
- **not_stated is mostly a name mismatch, not missing text.**
  - In the L-P0 arm, 15 of its 22 not_stated questions have **no paragraph whose title matches the gold subject**. The other 7 have
    the paragraph without the object.
  - PREF: 23 of 30. 8-P0 and 8-P1: 17 of 24. L-P1: 16 of 23.
  - For all 16 such facts in L-P0's 15 questions, the object string occurs in **some** paragraph of the question.
  - The gold subject is a name variant of a paragraph title. Examples:
    - "Beltrán de la Cueva y Toledo, 3rd Duke of Alburquerque" vs the title "Beltrán de la Cueva, 3rd Duke of Alburquerque";
    - "Wilhelmina" vs "Wilhelmina of the Netherlands";
    - "Thy Neighbour's Wife" vs "Thy Neighbor's Wife (2001 film)".
- So the fact is plausibly in the text, under the title's name. That is not checked by hand: a hypothesis.
  - The gold facts answer these questions because they use the question's name for the entity.
  - The reads use the paragraph title's name, and the pipeline does not bind the two.
  - That is a **conversion (entity-binding) loss**, not a reading loss.
- **The same gap sits in coverage v1 and v2.** Both build the base set only from facts with a paragraph under the gold subject's
  name, so these facts are never counted. COVERAGE_Z1_v2.md gets a note.
- **Corrected split for L-P0 T-FIRST (79 still wrong):**
  - not stated (object absent 7 + missed_N 18): 25;
  - **conversion: 41** = name binding 15 (hypothesis) + conflict 8 + read_ok 13 + lost in merge 5;
  - beyond reading: 9;
  - reader miss: 3;
  - split label: 1.

## What it means
- With a large teacher, 3 of 113 PREF-wrong questions are lost because no reader wrote a stated fact. Reading is nearly solved on
  S. What remains splits into:
  - facts the text does not state (25): no faithful reader can fix these;
  - conversion (about 41): name binding, conflicts between readers, merge losses, and wrong answers despite complete facts;
  - the pipeline's own ceiling (9).
- **Levers, each measurable offline on the existing reads before any GPU** (proposals, not started):
  1. **Title-alias binding.** Bind a paragraph title to the question's entity name: strip a parenthetical, compare with
     token-subset and edit-distance rules. Up to 15 questions in L-P0 (PREF: 23).
  2. **Conflict resolution in the merge.** In 5 questions the teacher read the right value, which PREF had missed, but the merge
     kept a second value; 8 conflicts in all. A rule that prefers the value whose object string occurs in the subject's paragraph.
  3. **Merge losses.** PREF itself drops a fact a 0.6B reader had in 12 questions, and T-FIRST in 5.
  4. **read_ok (13).** A hand read of these questions: goal, selection, answer form.
- The step-1 gate (estimated EM ≥ 80 %) needs +3 gained questions over 8-P0's best merge: (287 + 36 − 2.87) / 400 = 80.03 %. Levers 1–3 target more than that
  on this spent set. Whether they hold on a fresh set needs a new plan.

## Limits
- Spent set (fresh5), n = 113 / 100.
- One matching rule (z1_diag, token subsets). The name-binding reading is a hypothesis from 16 facts checked by string, not by a
  hand read.
- The labels cover only the 58 base facts. The class order (most excusable first) puts a question with both a not-stated fact and
  a conversion loss into not stated.
