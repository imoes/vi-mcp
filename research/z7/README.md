# Z7 · Pairwise query adapter

Research extension of `vi_mcp/query_adapter.py` at `e902aba6`. The prototype consumes synthetic in-memory inputs. No connection to the server, sleep cycle, stored weights or release gate. It changes neither VI-Q nor Z19.

## Reproduce

From the repository root with scikit-learn, numpy, pytest and the repository's test dependencies installed:

```bash
python -m pytest -q -p no:cacheprovider research/z7/test_query_pairs.py tests/test_query_adapter.py tests/test_search_scale.py tests/test_vector_hash.py tests/test_vector_memory.py tests/test_relevance.py
```

See `test_history_resolves_an_otherwise_identical_query` for two requests with identical words and different confirmed evidence. `test_full_order_matches_both_search_functions_with_adapter_on` compares the offline order with both search entry points using a synthetic matrix and an in-memory adapter fixture.

## Data contract

- One Request is one decision in one session, before observing feedback. The caller must supply a consistent authorization snapshot, history from this session only, and the complete searchable vector universe in source order. The scope binds the weights to the data boundary. The embedding fingerprint includes revision, pooling and normalization. The module checks identity and dimension. It cannot verify the truth of a supplied fingerprint, permissions, timestamps or labels.
- Keys are (object id, revision). Only the exact visible revision may contribute to scores or history. Confirmed objects are excluded from both arms. Every other visible key must have a candidate and a valid vector. Missing vectors and incomplete pools raise errors. A future adapter for real traces must count these failures, report source coverage and preserve the original search fallback.
- A training judgment records one or more verified relevant objects and one or more verified irrelevant objects. Use separate evidence for each. Never infer negatives from position or lack of a click. Only synthetic tests have been run. A future independent review source must establish provenance outside the ranker. Keep all unanswerable cases for threshold validation and evaluation.
- `query_adapter.examples()` aggregates by text and source at the earliest timestamp. Do not reconstruct a session prefix from it. Retain the actual event sequence, decisions, encoder identity and revisions for any future authorized replay. Keep the existing test catalogs out of training.
- For a future approved study, independent model grades from `relevance.py` (2–3 positive, 0 negative, 1 unused) can supply noisy training pairs after checking revisions. They cannot establish correctness by themselves. A completed Z19 estimate may inform a separate hint-utility analysis if the action, candidate and exposure are identifiable. Never convert it directly into a document relevance label. Reserve separately checked references for evaluation.

## Model

The initial adapter is cosine. Each batch fit starts fresh. For every query the code takes the existing features [cos(q,h), D q*h], with * denoting elementwise multiplication. The optional second block applies the same function to the mean of the distinct, still-visible earlier confirmed vectors. This summary discards order. It is an initial history baseline.

For each positive and negative use their feature difference and the reversed pair with opposite label. The combined weight per request is one. Fit L2 logistic regression without an intercept. Prediction folds each block into the query using the original scale formula, adds the optional history contribution and scores every eligible row. A learned model can change the order of items that were never labeled. The tests retain a three-item counterexample.

The history mean is left at its original length. Diverse directions can cancel, weakening the learned history contribution. A later development comparison should include a normalized mean with an explicit zero-vector fallback.

Keep `scope`, `encoder`, `dimension`, `history` and `coefficients` together when restoring a model. Choose regularization, minimum score and required lead on development data only. Abstain on an empty pool, a low score or an insufficient lead. The numeric floor on the lead is 16 float32 epsilons times the larger of one and the absolute values of the top two scores. Exact ties retain source matrix order for ranking metrics. The scores are ranking values. No probability calibration is claimed.

## Evaluation and remaining work

1. Compare cosine, the existing pointwise adapter and the paired query model. Test the history term separately. Score all authorized candidates, including items outside cosine's top 50. Report full MRR as the mean reciprocal rank of the first matching revision over answerable requests, including zero on misses. Report the cosine shortlist only as a diagnostic. In a synthetic case the new winner was originally 51st. The old shortlist missed both its improvement and the former winner's demotion.
2. Report candidate coverage, Hit@1/4, selection rate, correct selections per answerable request, error given an answer, and stops on empty and answerable cases separately. Empty gold means verified absence. Unknown labels must remain outside evaluation. An undefined denominator yields None. Inspect no-match false positives separately from retrieval misses.
3. Before any real-data work, freeze the protocol, grouping by source and session with a chronological cutoff. Audit labels and held-out revisions, avoid generated-query round-trip bias, report new objects separately and distinguish replayed history from teacher forcing. Plan for blockwise scoring before large pools. The current implementation materializes all rows and is suitable for small synthetic checks.
4. Only a separate evaluation can test end-to-end benefit over the complete hybrid search with its reranker. Keep reader, budget and permissions fixed. Include paired clustered uncertainty, answer evidence, latency, tokens and update cost. A release decision is outside this research code.

## Follow-up

[../z7r](../z7r/README.md): Z7R-S, the same kind of question on synthetic searches with a blinded rater. Closed on 2026-12-23: alpha 0 locked at DEV, TEST not generated.
