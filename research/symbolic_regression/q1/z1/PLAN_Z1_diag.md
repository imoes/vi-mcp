# PLAN Z1 proposal 3 — why the PREF-wrong questions stay wrong with teacher reads merged in (no GPU, existing reads)

Mandate: user decision 02.12.2026 ~10:37 UTC, the third Z1 proposal, after the blind annotation (RESULT_Z1_blind.md) and coverage
v2 (COVERAGE_Z1_v2.md). Written and committed before diag_step1.py runs; the gold-fact ceiling on fresh5 S has not been computed
before. Descriptive diagnosis on a spent set: no gate, no GO / NO-GO. The plan fixes the classes and states predictions.

## 1. Data (all existing, read only)
- Step-1 work dir: dev_fresh5_400.json; S = 113 PREF-wrong + 100 PREF-right (pref/groups.json).
- Arms:
  - PREF: pref/reads_PREF.jsonl, per_PREF.jsonl.
  - The best merge per cell from step 1: 8-P0 T-FIRST, 8-P1 T-FIRST-F, L-P0 T-FIRST, L-P1 T-FIRST-F (cells/*_reads_*, *_per_*).
- Fact labels: blind_key.json, labels_A_session.json, blind_labels_B.json (frozen; RESULT_Z1_blind.md).
- Scorer: the frozen call of eval_step1.score (official_score.py, `--title-anchor --tiebreak shortest`), on the CPU (OMP 1).

## 2. Classes (per arm, per S question, first match wins)
1. **right**: the arm answers it (em_alias = 1).
2. **gold_wrong**: the gold evidence triples, as the only read, also give a wrong answer. The loss is in the pipeline after reading
   (goal template, inference, answer form, alias), whatever a reader writes. This is the gold-fact ceiling, made by
   `diag_step1.py gold`.
3. Otherwise z1_diag.classify on the arm's merged triples, by the question's weakest gold fact:
   - **not_stated**: a gold object does not occur in its subject's paragraph (Wikidata evidence). Not a reading loss.
   - "missed" (stated in v1's sense, no matching triple), split by the missed facts, most excusable first:
     - **missed_N**: both annotators call the fact not stated.
     - **missed_split**: the annotators disagree.
     - **lost_in_merge**: a 0.6B reader had the fact; the merged reads do not.
     - **missed_unlabelled**: none of the above. Expected 0; any case is a defect to report.
     - **missed_YI**: both call it stated or inferable, and no reader has it. A true reading loss.
   - **conflict**: read, but the reads also hold another value for the same subject and relation.
   - **read_ok**: every stated gold fact is read without conflict, and the answer is still wrong, though gold facts win. A
     conversion loss: selection between reads, goal, or answer form.
- For proposal 3's split:
  - "fact not stated" = not_stated + missed_N;
  - "fact read but not used by the pipeline" = conflict + read_ok;
  - "reader miss" = missed_YI;
  - "beyond reading" = gold_wrong.

## 3. Output
- Counts per arm and group (wrong group 113, right group 100) → diag/diag_step1.json.
- The question-level classes per arm. For the right group, the non-right classes are the harm.

## 4. Predictions (written before the data)
- P1: gold_wrong is the largest class among the PREF-wrong questions under the best L merge. In fresh4's diagnosis the gold-fact
  ceiling was far from 100 % (DIAGNOSIS_Z1.md).
- P2: not_stated + missed_N together exceed missed_YI in every arm. Coverage v2 is about 60 %; v1 counted the N facts as misses.
- P3: from PREF to L-P0 T-FIRST, missed_YI falls most, and read_ok + conflict change by at most 5 questions. A better reader
  removes reading losses, not conversion losses.

## 5. Limits fixed now
- Spent set (fresh5 used in step 1); n = 113 / 100; one classification rule (z1_diag's matching), not a hand read.
- The labels cover only the step-1 base set (58 facts). Facts outside it fall into the other classes by rule.
