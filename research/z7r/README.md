# Z7R-S · learned retrieval direction on synthetic searches

**Status: closed on 2026-12-23. Decision: stop at DEV, alpha 0 locked, TEST not generated.** Nothing in the product changed.

## Question

Does a centred correction of the query embedding, learned from searches that one model (Qwen4-35B-A3B) wrote and a second, blinded
model (Qwen3.6-35B-A3B) graded, raise Hit@4 over plain cosine (bge-m3, 1024 dimensions) by at least +0.02 in the mean lower paired
gain? The estimand is agreement with the blinded rater on synthetic searches, not field relevance.

## Result in one paragraph

On 100 DEV searches over a pool of 109,007 objects, no nonzero alpha reached the frozen margin. The largest mean lower paired gain
was 0.00 (alpha 0.25). At alpha 0.5 Hit@4 fell from 0.86–0.87 to 0.72–0.73. The frozen rule therefore locked alpha 0 and stopped
without generating TEST. This is not evidence of equivalence: 100 cases, one generator and one rater. Full numbers, deviations and
limits: [RESULT_Z7RS.md](RESULT_Z7RS.md) and [RESULT_Z7RS.json](RESULT_Z7RS.json) (written from the sealed decision, no number typed
by hand). An independent recount from the sealed inputs agrees with the decision in every field.

## Reading order

1. [PREREG_Z7RS_DRAFT.md](PREREG_Z7RS_DRAFT.md): the pre-registration (sha256 90229dcd…, frozen 2026-12-16, marker
   `PREREG_Z7RS.FROZEN`). [PREREG_Z7R_DRAFT.md](PREREG_Z7R_DRAFT.md) is the separate field study on natural traffic; it is parked
   until a new decision and was not run.
2. Amendments, each frozen before the data it governs: `AMEND_Z7RS_1` (with `AMEND_Z7RS_1.CORRECTION`), `_2`, `_3`, `_3a` and
   [AMEND_Z7RS_4.md](AMEND_Z7RS_4.md) (DEV run timing, by a direct decision of the project owner).
3. [RUN_Z7RS.md](RUN_Z7RS.md): how the stages were run (one grant per stage, receipt chain).
4. [RESULT_Z7RS.md](RESULT_Z7RS.md): the result.

## Code

| File | Role |
|---|---|
| `run.py` | the slot-bound driver; the handoff contract is in `RUN_Z7RS.md` |
| `stages.py` | the private stages; only the messages in `blind/tasks.jsonl` may cross to the rater |
| `teacher.py` | private-side transformations for generation and supervision; no database, network or product writes |
| `blind_client.py` | the isolated grader; standard library only, no project or configuration imports |
| `direction.py` | the centred correction: pure scoring and inference |
| `offline.py` | private files and the immutable SQLite projection of the pool |
| `derive_fingerprints.py` | amendment 2: recovers only archive-proven fingerprints in a fresh backup |

Tests (synthetic, no model or server needed):

```bash
python -m pytest -q -p no:cacheprovider research/z7r
```

## Exploratory, after the decision

A post-hoc DEV error analysis was run once after the lock and recounted byte-identically; it is exploratory and changes nothing:
of 100 DEV cases, 86 hit, 13 missed and 1 is unknown; for 12 of the 13 misses, a relevant passage is within the union of the top 20.
A later, separate study (V4–V6) tested a frozen adapter on questions written by another author. That study, not Z7R-S, is the
evidence behind the opt-in company query weights in 0.85.0 (`docs/COMPANY_ADAPTER.md`).

## Relation to Z7

[../z7](../z7/README.md) studied a pairwise query adapter on judged searches. Z7R-S asks the same kind of question with synthetic
searches and a blinded rater; no historical relevance labels were used.
