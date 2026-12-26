# Hybrid follow-up V6: source search with questions written by Claude — result

Result of the pre-registered study [CLAUDE_V6.md](CLAUDE_V6.md), with amendments [AMEND_V6_1.md](AMEND_V6_1.md) and
[AMEND_V6_2.md](AMEND_V6_2.md); the package is commit 0bd11389 (manifest 6c96a1a2). Written by the coordinating session on
2026-12-26 from the sealed outputs, so that the paper can cite a committed file. The run ended on 2026-12-25.

## What was tested

Whether the reranking adapter trained on questions written by one model (Qwen4) also improves source search for questions written by
a different author (Claude Sonnet). 2,000 valid questions, each from an independent family; the primary measure is whether the source
passage is among the first four hits, cosine baseline against adapter, decided by an exact two-sided sign test.

## Primary result

| Measure | Cosine baseline | Adapter |
|---|---:|---:|
| Top-1 | 1,084 (54.20 %) | 1,131 (56.55 %) |
| **Top-4 (primary)** | **1,488 (74.40 %)** | **1,513 (75.65 %)** |
| Top-20 | 1,759 (87.95 %) | 1,759 (87.95 %) |
| MRR@20 | 0.642700 | 0.660028 |

- Top-4: 64 wins, 39 losses, 1,897 unchanged; exact two-sided p = 0.017609. By the pre-registered rule the adapter is chosen.
- Top-1, descriptive: 113 wins, 66 losses.
- The 241 sources outside the first 20 cannot move up by reranking.
- Encoder parity across the five control comparisons: minimum cosine 1.0 (as reported by the run; not re-embedded).

Source: [RESULT_V6.result.json](RESULT_V6.result.json) (sha256 70c4db63…), a byte-identical copy of the run's `result.json`.

## Question set

From [RESULT_V6.seal_counts.json](RESULT_V6.seal_counts.json) (sha256 d181930e…): 2,000 valid; 65 skipped; 206 rejected for a copied
4-gram; 2 duplicates; 1 with evidence that was not verbatim; 326 not needed once 2,000 were valid. Pool 11,012 free families,
12,512 candidates, 2,600 excerpts drawn (from the independent recount below).

## Recounts

- **Coordinator**, 2026-12-25 11:54:43Z: the result recomputed from the stored ranks matches exactly.
- **Codex**, independent: PASS, with its own script (`recount_claude_v6.py`, sha256 d45d412e…, kept outside this branch) that uses none
  of the holder's ranking functions. It rebuilt the selection from the corpus and four lock lists, checked 26 input packages and 24
  return files, found the question list and the seal counts byte-identical, and recomputed all 2,000 rank pairs from the stored vectors
  and adapter weights with 0 deviations. The encoder was not called again.

## Post-hoc sensitivity (not part of the decision)

63 copied family IDs did not match, 55 of them among the valid questions. For 4 of the 55 the evidence text also occurs in another
excerpt of the same package; that alone does not show a misassignment. Without all 55 and without replacement: n = 1,945, top-4
1,446 → 1,472, 63 wins and 37 losses, p = 0.012033. Computed by Codex and recounted by the coordinator (2026-12-25 11:57:39Z, match).
The primary result stays as it is.

## Deviations and limits

- Three recorded deviations (the run's deviation log, sha256 b3b106cb…): self-checks by shell, two extra helpers for IDs and evidence,
  and two reserve packages after a pre-count of 1,939 valid questions; at that point no ranks existed.
- The recount confirms the computation, not the quality of every question. Other passages may also contain a correct answer.
- The four-identical-words rule does not exclude close paraphrases.
- Questions were written from masked excerpts; no real employee questions or production search logs were used.
- No activation and no retraining followed from this result.

## The series

| Study | Question author | Target | Wins / losses | p |
|---|---|---|---:|---:|
| V4 | Qwen4 | source among the first four | 79 / 41 | 0.00033 one-sided |
| V5 | Qwen4 | answer judged fully correct | 82 / 54 | 0.02026 two-sided |
| V6 | Claude Sonnet | source among the first four | 64 / 39 | 0.01761 two-sided |

V4 and V5 have no committed result file of their own yet; their numbers here are from the project record and are not recounted in
this file. All three decision rules chose the adapter; because the targets and procedures differ, the results are read separately.
