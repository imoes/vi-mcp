# Result: asking for token probabilities does not detectably change the answers

The check of [CHECK_Z13_STAGEC](CHECK_Z13_STAGEC.md) (frozen in 2646c06f, left unchanged) ran once, on 2026-12-08 from 16:51:02Z to
17:22:25Z. **The run is valid and the result is "same".** The coordinator recounted the raw outputs with their own code before
`compare` was read here; both agree.

| | A1 (plain) | B (with probabilities) | A2 (plain again) | limit |
|---|---|---|---|---|
| finals that differ from A1, of 599 | – | 14 | 13 | 20 (A2) |
| of these, only in this pass | – | 7 | 6 | p ≥ 0.05; here 0.50 |
| answers delivered | 221 | 223 | 226 | – |
| of these, wrong goals | 4 | **4** | 5 | 6 (B) |

- Valid: no failed call, no failed health probe, the model check `pinned` at the start of each pass.
- All 14 changes in B are between an answer and no answer: 8 gained, 6 lost. None swapped one answer for another.
- B's four wrong goals (q107, q213, q263, q575) are wrong in all three passes; they are not caused by the probabilities.

## What this does not say

- It is no new error rate: the questions are spent. 4 of the 223 delivered answers were wrong, and 219 of the 403 answerable questions
  were answered, about what Z13-6 found.
- With 6 items differing only in the repeat, the sign test finds an excess of 13 changed answers (2 %) with 80 % probability. A smaller
  effect can go unnoticed.
- Production questions and the live inventory are not covered.

## Raw outputs

Kept outside the repository (the questions are internal). sha256:

    5ae4c081c9c3ce5b80b1f7fe455efc9c528fb9cb146a6354e5125405548c81e7  A1.jsonl
    03b5b72415ed7ffc6c5fe04e665af9dfde70666dd94ff4c396d61b4b9c1d48a5  B.jsonl
    54ca2a4e74859c0fc518a3adda2766a649ebae78b8b052777ffb973f6da5d930  A2.jsonl

Stage C stays off until the user switches it on.
