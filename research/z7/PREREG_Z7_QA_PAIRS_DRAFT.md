# Z7 · Pairwise query adapter on judged searches — preregistration (DRAFT, not frozen)

Status: draft by the coordinating Claude session, 2026-12-16. It is frozen only by a commit that adds `PREREG_Z7_QA_PAIRS.FROZEN`
after an independent review. No adapter is fitted and no ranking is scored on real data before that commit.

## 1. Question

Does a query-side weighting learned from judged object pairs (`research/z7/query_pairs.py`, reviewed state 5fec3751) rank the
judged-relevant objects of real, later searches higher than the plain cosine, over the **full** eligible pool, not only inside the
cosine top 50? The existing pointwise adapter (`vi_mcp/query_adapter.py`) is a reported comparison arm.

## 2. Data (fixed before any fit)

- One read-only copy of the production memory, made with the SQLite backup API and the user's approval:
  `vi.db`, 5,977,260,032 bytes, sha256 `213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69`.
  It is opened only with plain `sqlite3` (`mode=ro&immutable=1`), never through `vi_mcp.memory` (its migration writes a backup).
  Its sha256 is checked before every run. It stays on the machine where it was copied.
- **Labels.** Table `relevance_judgment` (LLM grades 0–3 after UMBRELA, `vi_mcp/relevance.py`). A *judged search* is one value of
  column `search`. Positive = grade ≥ 2; negative = grade 0 (the grader saw the object and judged it irrelevant); grade 1 and
  missing grades are neither and carry no training weight. No negative is inferred from rank or from not being judged.
- **Eligible searches:** at least one positive and one negative, both with a stored vector of the majority model
  (`embed`, dim 1024), and a cached query vector in `query_vector` (key sha256 of `"embed\n" + normalised query`). No query is
  embedded anew; a search without a cached vector is excluded and counted.
- **Pool:** every object with a stored vector of that model whose row in `object` is `mode = 'active'` and
  `visibility != 'private'` at copy time. Per-request permissions of the original searcher are not reconstructable from the copy
  (a named limit, § 7).
- **Census before this draft** (`research/z7/label_census.py`, counts only, no model, no ranking): 5,080 judgments over 986
  judged searches; grades 0: 1,459, 1: 2,521, 2: 412, 3: 499, missing: 189. 332 searches have a positive and a negative (1,171
  pairs, 329 distinct query texts, 2026-11-12 to 2026-12-16); 321 of them have vectors on both sides; 328 of the 332 have a cached
  query vector. 113,711 stored vectors. The production query adapter is `off`. No judged search links to a `search_log` session
  (`sid` matched 0), so no session history can be reconstructed.

## 3. Split

- Chronological: the eligible searches are sorted by `search_ts` (else `ts`). The first 70 % are TRAIN, the rest TEST. The cutoff
  is the timestamp of the first TEST search.
- **Dry split on the copy** (`measure_judged.py --dry-split`, sizes only, no fit, no score): pool 112,965 objects; 316 eligible
  searches (excluded: 654 without a positive and a negative, 16 without a pool vector on one side; 4 searches lost a positive outside
  the pool and keep the others); TRAIN 176, DEV 44, TEST 95; 1 TRAIN search removed for sharing its text with TEST; cutoff
  2026-12-08T00:09:19Z. Output `dry_split.json` is pinned with this file.
- No query text is on both sides: a TEST query whose normalised text also occurs in TRAIN keeps its TEST place and its TRAIN copies
  are removed (counted).
- Inside TRAIN, the last 20 % (by time) are DEV for choosing the regularisation `c` in {0.01, 0.1, 1.0} and the abstention
  thresholds; the final model is refitted on all of TRAIN with the chosen `c`.
- TEST is scored exactly once.

## 4. Arms

- **C** cosine (`Adapter.cosine`).
- **Q** pairwise query-only model, `Adapter.fit_pairs` with `source="independent_review"` on the TRAIN judgments.
- **P** the existing pointwise adapter's fit (`query_adapter._fit` features with its own implicit negatives from cosine ranks
  5–50), fitted on the same TRAIN queries — reported only.
- **H** (history) is **not testable** on these data: no judged search has a session link (§ 2). Reported as "not testable", no
  number.

## 5. Measures and decision

- Every arm scores the **full pool** in one matrix product with the same transformed query as `query_adapter.transform`;
  ties are broken by pool (matrix) order. The rank of a search is the rank of its best positive among all pool objects.
- **Primary:** mean over TEST searches of RR(Q) − RR(C), RR = 1 / rank of the best positive in the full pool.
- **Uncertainty:** 95 % percentile bootstrap over TEST searches, 10,000 resamples, seed 20261216.
- **Decision (one arm, one test):**
  - **Q better** iff the lower bound > 0 **and** the mean difference ≥ +0.02 (the minimum useful gain);
  - **Q worse** iff the upper bound < 0;
  - otherwise **no evidence**.
- **Minimum:** at least 60 TEST searches, else the result is "not measurable" and no claim is made.
- **Reported, deciding nothing:**
  - Hit@1 and Hit@4;
  - MRR inside the cosine top 50 (the old gate's view) for C, Q and P;
  - P − C with the same bootstrap;
  - the number of TEST searches where Q ranks the best positive lower than C (harm count);
  - abstention rates of Q on TEST, with floor = the 10th percentile of Q's top score on DEV (Q fitted on TRAIN only) and a stop on a
    top tie within 16 float32 eps relative (`TIE_TOL`), on all searches and on searches whose positive is ranked > 4 by every arm.
    No verified "no match" exists in these labels, so no stop accuracy is claimed.
- **Power (a model, not a measurement):** on the 16.11.2026 production copy, the paired RR difference had SE 0.0196 at about
  100 test queries (VI insight:2811878e). With about 100 TEST searches the smallest gain this test can show is about +0.04.

## 6. Falsifiers and stop rules

- Q is **not** better than cosine if the decision says "no evidence" or "worse". The adapter stays off in the product in every case;
  a product change is a release and needs the user.
- Stop and report without a number if:
  - the copy's sha differs;
  - fewer than 60 TEST searches remain;
  - a fit does not converge (the code raises on a convergence warning).

## 7. Named limits

- Labels come from one LLM grader on what past searches showed (pooling bias). An unjudged object that is truly relevant counts as
  a miss for every arm, which favours the arm closest to the past search. The direction of this bias is against Q.
- Grade ≥ 2 / grade 0 are LLM judgments, independent of this ranker but not ground truth.
- Permissions per request are approximated by the visibility at copy time.
- Query vectors come from the cache. Their pooling is assumed equal to the stored vectors' (same model name).
- No session history: the history variant remains untested.
- The coordinator wrote this draft and will run it. An independent reviewer (Codex, who wrote `query_pairs.py`, or another session)
  checks it before the freeze.

## 8. Files

- `research/z7/label_census.py` — the census above (counts only).
- `research/z7/measure_judged.py` — the measurement; `research/z7/test_measure_judged.py` — synthetic checks (full-pool ranking equals
  `Adapter.predict`, chronological split without shared texts, sha guard, a planted signal is found and pure noise is not called
  better).
- Results go to `research/z7/RESULT_Z7_QA_PAIRS.md` with the sha256 of every input and output.
