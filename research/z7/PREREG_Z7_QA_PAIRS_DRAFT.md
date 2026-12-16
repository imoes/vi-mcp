# Z7 · Pairwise query adapter on judged searches — preregistration (DRAFT rev. 3, not frozen)

Status: draft by the coordinating Claude session, 2026-12-16. Revision 2 applies the review by Codex (author of
`research/z7/query_pairs.py`), VI question `question:1b4d3e1393745d74ee4b4d38`, answered 2026-12-16T11:43Z, on draft 15c85d69.
Revision 3 applies Codex's second check, `question:d29206bfc9ba282b06caaee1`, answered 2026-12-16T11:52Z, on 6014cd91. It
is frozen only by a commit that adds `PREREG_Z7_QA_PAIRS.FROZEN` after the reviewer has checked this revision. No adapter is fitted
and no ranking is scored on real data before that commit.

## 1. Question

Does a query-side weighting learned from judged object pairs (`research/z7/query_pairs.py`, reviewed state 5fec3751) rank the
judged-relevant objects of real, later searches higher than the plain cosine, over the **full** eligible pool, not only inside the
cosine top 50? The existing pointwise adapter (`vi_mcp/query_adapter.py`) is a reported comparison arm.

This is a **retrospective test on a snapshot**: objects that past searches retrieved and an LLM graded. It says nothing about a live
replay, token savings or the quality of abstention.

## 2. Data (fixed before any fit)

- One read-only copy of the production memory, made with the SQLite backup API and the user's approval:
  `vi.db`, 5,977,260,032 bytes, sha256 `213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69`.
  It is opened only with plain `sqlite3` (`mode=ro&immutable=1`), never through `vi_mcp.memory` (its migration writes a backup).
  Its sha256 is checked before every run. It stays on the machine where it was copied.
- **Labels.** Table `relevance_judgment` (LLM grades 0–3 after UMBRELA, `vi_mcp/relevance.py`). A *judged search* is one value of
  column `search`. Positive = grade ≥ 2; negative = grade 0 (the grader saw the object and judged it irrelevant); grade 1 and
  missing grades are neither and carry no training weight. No negative is inferred from rank or from not being judged.
  `source = "independent_review"` means a separate LLM grade of shown objects, **not human-confirmed relevance**.
- **Field consistency:** a search whose rows disagree on search time or normalised query text is excluded and counted; an object
  graded both ≥ 2 and 0 in one search excludes the search (counted).
- **Eligible searches:** at least one positive and one negative, both with a stored vector of the majority model
  (`embed`, dim 1024), and a cached query vector in `query_vector` (key sha256 of `"embed\n" + normalised query`). No query is
  embedded anew; a search without a cached vector is excluded and counted.
- **Pool:** every object with a stored vector of that model **and dimension 1024** (the dimension is part of the pool definition)
  whose row in `object` is `mode = 'active'` and `visibility != 'private'` at copy time. Rows of the model with another dimension
  are read and counted apart (`other_dimension_rows`, 0 on the copy), not treated as invalid. Per-request permissions of the original searcher are not reconstructable from the copy
  (a named limit, § 7).
- **Canonical input path (all arms):** every stored and every query vector of dimension 1024 is checked — byte length 4096, every value
  finite, norm positive and finite — then scaled to unit length in float64 (as `query_pairs._unit`) and cast to float32 **once**.
  C, Q and P all score these same float32 arrays. A vector that fails the check is counted by reason; in a measuring run any such
  vector stops the run (§ 6). The dry split found none.
- **Census** (`research/z7/label_census.py`, counts only): 5,080 judgments over 986 judged searches; grades 0: 1,459, 1: 2,521,
  2: 412, 3: 499, missing: 189. 332 searches have a positive and a negative. 113,711 stored vectors. The production query adapter is
  `off`.
- **Correction (rev. 2):** draft 15c85d69 said "no judged search links to a `search_log` session (`sid` matched 0)". That was wrong:
  `relevance_judgment.search` is `relevance.search_key(when, instance, query)` = the first 24 hex digits of
  sha256(`"{when}|{instance}|{query}"`) (`vi_mcp/relevance.py`), while `search_log.sid` is an independent random token
  (`vi_mcp/evaluation.py`), so comparing them proves nothing. Rebuilding `search_key` from `search_log` (ts, instance, the stored
  query) links **all 986** judged searches uniquely, each to one conversation (0 missing, 0 ambiguous; all 316 eligible ones too).

## 3. Split

- **Order:** the eligible searches are sorted by (search time, search id). The first 70 % are TRAIN, the rest TEST; inside TRAIN
  the last 20 % are DEV and the rest is the inner fit set. Each cut is moved back to the first search of its identical-search-time
  block, so a block never spans a boundary.
- **Texts:** a TRAIN search whose normalised text also occurs in TEST is removed from TRAIN (counted); an inner search whose text
  also occurs in DEV is removed from the inner fit only (counted).
- **Label time (time-faithful, primary):** the judgment time (`ts`) is later than the search time (`search_ts`). A fit used before a
  boundary uses only labels judged strictly before it: the inner fit (choosing `c`, the DEV floor) only labels judged before the DEV
  start, the final fit on TRAIN only labels judged before the TEST start. **DEV is scored** (choosing `c` for Q and for P, the
  cosine DEV MRR and the descriptive DEV floor) **only with labels judged before the TEST start** (rev. 3; in rev. 2 the unfiltered DEV
  could choose `c` with labels available only from the TEST start on). A search left without a positive or a negative drops out of
  that fit or that DEV evaluation (counted); an empty usable DEV stops the run.
- **c:** for each fitted arm separately, the `c` in {0.01, 0.1, 1.0} with the maximal **unrounded** full-pool MRR on the usable DEV, fitted on
  the inner set; on an exact tie the smallest `c`. The final model is refitted on TRAIN with that `c`.
- **Dry split on the copy** (`measure_judged.py --dry-split`, design only, no fit, no score; rev. 3 run 2026-12-16T11:54:00Z–11:54:17Z,
  copy sha unchanged): pool 112,965; 316 eligible (excluded: 654 without a positive and a negative, 16 without a pool vector on one
  side; 4 searches lost a positive outside the pool and keep the others; 0 inconsistent; 0 invalid vectors; 0 rows of another
  dimension); inner 176 (0 removed for DEV texts, 0 labels after the DEV start); **DEV raw 44, usable 43** (4 DEV labels judged at or
  after the TEST start; 1 DEV search drops out); TRAIN 220 (1 removed for a TEST text; the same 4 labels, so 1 search drops out of the
  final fit, which uses 219); TEST 95. DEV start 2026-12-05T02:51:13.873Z, TEST start
  2026-12-08T00:09:19.161Z. Output `dry_split.json` is pinned with this file.
- TEST is scored exactly once.

## 4. Arms

- **C** cosine (`Adapter.cosine`).
- **Q** pairwise query-only model, `Adapter.fit_pairs` with `source="independent_review"` on the TRAIN judgments. Each judged
  search is passed as a small `Request` whose `visible` holds only its judged objects; `fit_pairs` uses only those rows, so this is a
  documented projection (Codex found identical coefficients against the full universe for all three `c` on synthetic data). Before
  the fit every judgment is checked: positives and negatives disjoint, every object in the pool, keys unique, one revision mark.
  `REV = "copy"` is a snapshot mark; it does not prove that a past search saw the same revision.
- **P** the existing pointwise adapter's fit (`query_adapter._fit` features with its own implicit negatives from cosine ranks
  5–50), fitted on the same TRAIN searches and labels — reported only.
- **H** (history) is **not tested here.** Rev. 2 shows that judged searches do link to conversations (§ 2), but a history arm needs
  confirmed earlier revisions within the conversation, which a link does not prove. H needs its own pre-registration.

## 5. Measures and decision

- Every arm scores the **full pool** in one matrix product on the canonical float32 arrays: score = `m @ (q ⊙ s)`, s = 1 for C.
  This equals `Adapter._scores(m, [q])` bit for bit **on exactly the same arrays** (tested). It is not claimed to equal
  `Adapter.predict` on other inputs: `_pool` normalises again in float64, and at a float32 quasi-tie that can swap two neighbours
  (Codex's example). Ties are broken by pool (matrix) order. The rank of a search is the rank of its best positive among all pool
  objects. Every score is checked for finiteness.
- **Primary:** mean over TEST searches of RR(Q) − RR(C), RR = 1 / rank of the best positive in the full pool.
- **Uncertainty:** 95 % percentile **cluster bootstrap**, 10,000 resamples, seed 20261216. Clusters are the connected components of
  TEST searches that share a linked conversation or a normalised text; whole clusters are drawn, and the statistic stays the mean
  over searches. Dry split: 95 TEST searches, 95 distinct texts, 48 conversations, **48 clusters** (sizes 1: 27, 2: 9, 3: 8, 4: 1,
  5: 1, 7: 1, 10: 1). The search-level bootstrap is reported as a sensitivity only.
- **Decision (one arm, one test):**
  - **Q better** iff the cluster lower bound > 0 **and** the mean difference ≥ +0.02 (the minimum useful gain);
  - **Q worse** iff the cluster upper bound < 0;
  - otherwise **undecided**.
- **Minimum:** at least 60 TEST searches, else "not measurable". 60 is a floor, not a guarantee of power.
- **Reported, deciding nothing:**
  - Hit@1 and Hit@4;
  - MRR inside the cosine top 50 for C, Q and P — a stable-sort variant of the old gate's view (`query_adapter._rr` sorts without a
    stable order and rescores the slice);
  - P − C with the same cluster bootstrap;
  - harm count (TEST searches where Q ranks the best positive lower than C) and gain count;
  - per arm, the share of unjudged objects at top 1 and in the top 4 (judged = a grade 0–3 for that search; a row with a missing
    grade is not judged);
  - design counts (fixed by the dry split): positive coverage in the pool (1.0), number of judge versions in TEST (1), share of TEST
    positives that are also positives of the final fit after its time filter (0.329), TEST positives whose vector is newer than the search (44 of 173) or whose object
    is newer (0), pool objects born at or after the TEST start (2,151);
  - abstention rates of Q on TEST, **descriptive only**: floor = 10th percentile of Q's top score on DEV with the inner fit (so a
    different fit from the one scored on TEST), and a stop on a top tie within 16 float32 eps relative (`TIE_TOL`).
- **Interval width (a rough model, not a detectable-effect guarantee):** on the 16.11.2026 copy the paired RR difference had SE 0.0196
  at about 100 test queries (VI insight:2811878e), other data and no clustering. With 48 clusters a wider interval is possible, not
  guaranteed.

## 6. Falsifiers and stop rules

- Q is **not** shown better than cosine if the decision says "undecided" or "worse". The adapter stays off in the product in every
  case; a product change is a release and needs the user.
- Stop and report **design counts only, no measured value**, with the named reason, if:
  - the copy's sha differs;
  - any stored or query vector fails the check, or any score is not finite;
  - fewer than 60 TEST searches remain, or no usable DEV search remains after the label-time filter;
  - a judgment fails the check before `fit_pairs`;
  - any fit (Q **or** P) raises a convergence warning (treated as an error), gives non-finite weights, or returns no fit (P is never
    replaced by cosine).

## 7. Named limits

- Labels come from one LLM grader on what past searches showed (pooling bias). An unjudged object that is truly relevant counts as a
  miss for every arm. The direction of this bias is **open**: the hybrid pre-selection and unjudged hits can affect the arms
  differently. The unjudged top-1/top-4 shares (§ 5) help to read any difference.
- Grade ≥ 2 / grade 0 are LLM judgments, independent of this ranker but not ground truth.
- **Retrospective snapshot:** today's pool can contain objects born after a search (2,151 after the TEST start), changed contents
  (44 of 173 TEST positives have a vector newer than their search) and changed rights. No claim about live replay.
- Permissions per request are approximated by the visibility at copy time.
- Query vectors come from the cache. Their pooling is assumed equal to the stored vectors' (same model name).
- 32.9 % of TEST positives are also positives of the final fit after its time filter (recurring targets); a gain may partly be memory of those objects.
- The coordinator wrote this draft and will run it. Reviewer: Codex (question:1b4d3e1393745d74ee4b4d38 on 15c85d69;
  question:d29206bfc9ba282b06caaee1 on rev. 2, 6014cd91; rev. 3 sent back for a short re-check before the freeze).

## 8. Files

- `research/z7/label_census.py` — the census above (counts only; its `sid` comparison is superseded by the linkage in
  `measure_judged.py`).
- `research/z7/measure_judged.py` — the measurement; `research/z7/test_measure_judged.py` — synthetic checks (equality with
  `Adapter._scores` on the same arrays, the review's quasi-tie, identical rows, several positives, NaN stop, vector checks, time
  blocks and text removal in the split, label time, linkage and clusters, cluster bootstrap, smallest `c` on a tie, sha guard, dry
  split, P convergence warning and missing fit stop without values, judgment checks, a planted signal is found and noise is not called
  better; rev. 3: a late DEV judgment through `main` no longer moves `c` (Codex's counter-example: `c_Q` 1.0 with the unfiltered DEV,
  0.1 with the usable DEV), the judged set holds grades 3, 0 and 1 but not a missing grade, rows of another dimension are counted apart).
- `research/z7/dry_split.json` — the design-only output above.
- Results go to `research/z7/RESULT_Z7_QA_PAIRS.md` with the sha256 of every input and output.
