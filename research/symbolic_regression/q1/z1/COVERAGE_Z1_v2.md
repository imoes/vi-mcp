# Z1 coverage v2 — the corrected coverage definition (02.12.2026)

Mandate: user decision 02.12.2026 ~10:37 UTC, proposal 2, "a corrected coverage definition … for any later step", to be done after
the blind annotation confirmed the audit (RESULT_Z1_blind.md, binary κ 0.920). Written 02.12.2026 from 10:47 UTC (date -u).

## Why v1 fails
v1 (step 0, used in steps 0b and 1) puts a gold fact (s, p, o) in the base set when o's string occurs in s's paragraph
(stated_recall.stated) and neither greedy 0.6B reader has it. Two annotators agree that about half of those facts are not stated
as the relation: 47 of 100 by the blind annotator, 45 by this session. A faithful reader cannot cover them, so v1 coverage tops
out near 50 % even for a perfect reader. Each step's 50 % gate was then a test of the base set, not of the teacher.

## Definition v2
A gold fact (s, p, o) of a question is in the **v2 base set** when all of these hold:
1. o's string occurs in s's paragraph (v1's stated_recall.stated). This is a cheap prefilter and is kept.
2. Neither greedy 0.6B reader (R3r, base) has the fact (eval_step0.has, as in v1).
3. **Two annotators both label it Y (stated) or I (light inference)** under the guideline in PROTOCOL_Z1_blind.md, from subject,
   relation, object and paragraph only. One annotator may be the session; the other must be blind (a fresh agent, or a person)
   that sees no teacher output, cell or the other's labels.

Facts with a split label (one Y/I, the other N) are excluded and counted, never silently dropped.

**Coverage v2** of a teacher = the number of v2 base facts whose triple is in that teacher's reads (eval_step0.has), divided by
the v2 base size. Code: coverage_v2.py (`base`, `coverage`).

## Procedure for a later step (what changes against steps 0b and 1)
- **Label before the teacher reads.** The base set depends only on gold, paragraphs and the 0.6B reads, which all exist before any
  teacher run. So both annotations are made, scored (κ) and frozen in the plan's commit **before** teacher data exist. In steps 0b
  and 1 the labels came after the outcome; that cannot recur.
- Report κ (binary and Y/I/N) with the plan. If the binary κ is below 0.61, the guideline is revised and the labelling repeated
  before any teacher run. Not after.
- The gate uses coverage v2. Report next to it, descriptively: v1 coverage (continuity with steps 0–1), Y-only coverage, and the
  excluded count.
- Base size: steps 0b and 1 had 24 and 28 v2 facts, so one fact is about 4 points. A later plan sizes S so that the v2 base has at
  least 50 facts, or states the wider uncertainty: an exact binomial 95 % interval on coverage v2, reported with the gate.

## v2 applied to the finished steps (descriptive; the frozen outcomes stand)

| step / cell | v2 base (of v1) | covered | coverage v2 | v1 |
|---|---|---|---|---|
| step 0b, 8B teacher | 24 (of 42) | 15 | 62.5 % | 38.1 % |
| step 1, 8-P0 | 28 (of 58) | 17 | 60.7 % | 32.8 % |
| step 1, 8-P1 | 28 | 17 | 60.7 % | 31.0 % |
| step 1, L-P0 | 28 | 18 | 64.3 % | 32.8 % |
| step 1, L-P1 | 28 | 18 | 64.3 % | 32.8 % |

- Excluded split labels: F012, F033, F078, F085 (RESULT_Z1_blind.md).
- Recomputed with coverage_v2.py from blind_key.json and both label files. It equals the scorer's both_YI rows in
  blind_agreement.json.
- With v2, every teacher clears the 50 % line. **Reading, not the gate, is no longer the open question; conversion is.** That is
  proposal 3.

## Limits
- Both annotators are Claude models (same family). "Stated" is a judgement; κ measures agreement, not truth.
- The guideline's I class ("light inference") is the soft part: 8 of 12 pooled Y/I disagreements fall between Y and I. That does
  not affect v2, which merges Y and I.
- v2 still requires the object string in the paragraph (prefilter 1). Facts stated with a different surface form of the object (a
  synonym, a pronoun chain) stay outside both v1 and v2. Their share is not measured.
- **Gap found 02.12.2026 by the conversion diagnosis (RESULT_Z1_diag.md, post hoc):** v1 and v2 take only facts with a
  paragraph under the gold subject's own name. A gold subject that is a name variant of a paragraph title ("Wilhelmina" vs
  "Wilhelmina of the Netherlands") never enters the base set, though the object occurs in the context. In step 1's L-P0 arm, 15
  of the PREF-wrong questions have this shape. A later plan must match subjects to titles with an alias rule (the same as diagnosis
  lever 1) before the prefilter, or report those facts as a separate, counted class.

