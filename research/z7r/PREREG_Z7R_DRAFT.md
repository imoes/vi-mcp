# Z7R · Does a centred correction improve the first four objects?

**FIELD DRAFT v2 for coordinator review, 2026-12-16. No real rows examined.** A local commit records this protocol and a synthetic-only reference implementation. The coordinator alone freezes it. The earliest permitted real operation is a design census after freeze, a specific slot grant and handover of a verified offline copy. No product switch, deployment, push or live database access is part of this study.

This is the separate, deferred natural-traffic study. The requested Qwen4-generated experiment has its own protocol and decision. No generated question, synthetic grade, learned direction, selected alpha or measured outcome from that experiment enters this field test. Do not start collecting for this protocol without a separate coordinator freeze.

## 1. Claim and scope

For a fresh, logged, free-text search with a cached query embedding, does retaining cosine and adding a learned direction increase the chance that the first four objects include an answer? One primary contrast, correction minus cosine. Each search contributes one paired binary Hit@4 difference. A passage graded 2 or 3 qualifies. A negative judgment on the first four does not establish that the database has no answer. This is snapshot retrieval on a common admitted pool. It makes no claim about task success, token savings, historical permissions, or a language model's own weights.

The earlier Z7 experiment closed with Q worse. Its 95 TEST searches are spent. Do not select, fit, score, inspect individual examples, or tune on that interval. Published aggregate counts inform feasibility only. The new rules were motivated by Z7 and synthetic simulations. Neither supplies fresh test evidence.

## 2. Clock and data contract

Use UTC instants and half-open intervals. F is the timestamp in the coordinator’s field freeze. Let D be the first UTC midnight strictly after both F and 2027-01-04T23:59:59Z. This delays DEV until at least January 5 to reduce holiday-related changes in traffic and query mix.

| Phase | Fixed interval for search times | Handling |
|---|---|---|
| TRAIN | [2026-11-12T00:00:00Z, 2026-12-08T00:09:19.161Z) | Also require grade time strictly before the upper boundary. This is the start of the old TEST block. |
| Quarantine | [old TEST boundary, D) | No query selection or grade use. Apply source time filters before constructing examples. |
| DEV | [D, D + 10 days) | First 100 eligible by (search time, search key). Require ≥60 in ≥20 components. |
| TEST | [T, T + 42 days) | T is the first UTC midnight strictly after the coordinator records the nonzero DEV lock. First 600 eligible. Require ≥400 in ≥100 components. |

No rolling looks. After each window, allow 48 h for indexing and logging. Use the first coordinator snapshot made thereafter, recording the exact copy time. Use evidence available by the end of the window plus 48 h for the original search records. The vector cache and active object pool are those of that snapshot. Fit and score DEV using the DEV snapshot. Save and hash the direction. At TEST use that exact direction on the TEST snapshot with the same encoder fingerprint, without refitting. If DEV stops, there is no TEST snapshot request. If the model or pooling changed, the provenance is ambiguous, or the coordinator cannot supply the authorized inputs, stop. Record snapshot age, counts of later vectors and material changes. Later revisions and surviving objects limit generalization. The experiment is retrospective even though case collection is prospective.

The coordinator supplies SQLite backups and SHA-256 values through a private channel. Verify before and after each run. Open only those copies via SQLite URI `mode=ro&immutable=1`. No server initialization, attachment to a live database, private exports, or automatic re-embedding. Paths below are relative to a new access-restricted study directory **outside** Git. The coordinator records the mapping privately after freeze.

- TRAIN uses the earlier Z7 rules for a judged pair. Group by search key, require consistent original timestamp and whitespace-normalized query, use distinct object keys, grade ≥2 positive and 0 negative, ignore 1 and missing. Exclude conflicts, empty texts and missing sides after filtering to the pool. Require ≥100 usable searches. Never infer a negative from rank. Each search contributes total weight one.
- DEV and TEST use search_log linked uniquely to an existing relevance_judgment event via the first 24 hex digits of SHA-256 over the exact stored time, instance and original query joined with vertical bars, as in relevance.search_key. Require a nonempty conversation, consistent search timestamp and normalized text, and a cached vector. Require at least one original judgment record, including failed judgments, **regardless of grade, sign, prior rank or previous success**. Do not read original grades for selection or as evaluation labels. The event is the proxy for the free-text stream selected by relevance.pending. No feedback or future actions as features.

The sampling frame depends on production sleep grading. Before sampling, pin the production checkpoint, full version string including prompt hash, sleep cadence and relevance_per_sleep quota in the private manifest. Count distinct events per full version and missing or mixed versions before exclusions, using both the dispatch record and original judgment metadata. A change to the model, version, prompt hash or quota, even between DEV and TEST, is material. Stop and report, including unresolvable provenance. Historical TRAIN can span versions. Count all TRAIN versions separately and check all their checkpoint identities against the rater. Report the number of usable TRAIN pairs per full relevance version string. The planned TRAIN period spans a recorded model change on 2026-12-04 at 23:15:55 UTC from Qwen3.8 Flash Next to Qwen4. The resulting label mix is a limitation. Reject mixed-version searches instead of assigning pairs to an arbitrary version. The agent-side trial remains parked until a new explicit user decision.

Version 0.84.0 was scheduled for deployment on 2026-12-16 from 16:00 UTC, before D. Obtain the actual deployment timestamp and confirmation from the coordinator. The machine hint change targets the action hook. As a diagnostic, request only anonymous hourly counts for the seven full days on either side of deployment, excluding the deployment hour. Report search events/day, distinct judgment events/day by version, judged fraction of logged searches within 48 h and relative changes. Flag a rate ratio outside [0.75, 1.25], marking missing or zero baselines separately. This diagnostic is descriptive only. No individual row from the quarantined interval may be examined or used.
- Exclude queries with the same whitespace-normalized, case-sensitive text or conversation identity as a used earlier partition. Apply this forward only. Identify conversations by (instance, conversation), require an unambiguous link for TRAIN too and persist private fingerprints of used identities. Keep repeats inside a phase. Connect searches transitively on shared text or conversation within that phase, in chronological order, as in measure_judged.clusters. Use frozen selected rows even when no positive is found. Count each exclusion in processing order, counts before caps, source coverage, cache misses and unique conversations. No replacements after ranking.
- Both arms use the same common research scope, pre-authorized by the coordinator, active non-private rows, model embed with dimension 1024, stable source row order, distinct IDs, exact snapshot revision and passage fingerprints. Verify the encoder, revision, pooling and normalization for both query and object vectors in a private manifest. Cached key is SHA-256 of model, newline and normalized query. Use Z7's byte, finite and nonzero checks, float64 unit normalization then float32. Count other dimensions separately. Reject duplicate keys, invalid in-scope vectors, nonfinite results, incomplete pools or fewer than four candidates. Only material cleared for the blinded evaluator may enter the common pool or prompts. No request-specific live visibility claim. No object content, search text, identifiers or secret seeds in the public report.

## 3. Fixed learner and DEV lock

1. Use the pinned query-only pairwise fit, no history, no intercept, mirrored half weights, liblinear L2, C=0.01 fixed, max_iter=10000, tol=1e-9, random_state=0. Apply measure_judged.fit_q on TRAIN only. Stop on convergence warning or missing fit. With dimension d the effective scale is s = a + d b, from the fitted cosine and dimension coefficients.
2. In float64 subtract the mean of s, then divide by the RMS of the centred values. If the RMS is ≤ 1e-12 times max(1, max absolute s), use the zero direction. Record spread, direction hash and the fraction of negative scaling factors per alpha. Signed factors are allowed, no clipping. If the direction is zero, lock zero and stop.
3. For alpha in (0, 0.0625, 0.125, 0.25, 0.5) compute H @ (q ⊙ float32(1 + alpha u)) over the **entire** common pool in float32. The zero arm directly uses H @ q. Stable descending scores resolve ties by source order. No shortlist, threshold or hidden abstention.
4. Blindly grade the union of the five top fours on DEV. Compute the mean lower bound of Hit@4 gain for each nonzero alpha under §5. Choose the largest unrounded gain, ties to smaller alpha. If the best lower mean is below +0.02, lock alpha=0 and **stop without TEST**. This includes no gain. With too few DEV cases or groups, stop as insufficient. No alternative grid or fit after grades. A dated coordinator lock records the selected scalar, hashes of scale, direction, case list, sealed grades and selector version. No DEV claim of efficacy.

## 4. Blinded judgments

Proposed independent field rater is the locally served Qwen3.6-35B-A3B-UD-Q4_K_XL checkpoint, subject to verification. Pin the exact identifier returned by the models endpoint, weights digest, parameter count, quantization, tokenizer, template, inference version and prompt hash at freeze. Aliases do not establish identity. Resolve every historical TRAIN model from actual version records and the coordinator's deployment ledger. Require a different base checkpoint from every TRAIN labeller and from the Qwen4 teacher. If any identity is unresolved, shared or unavailable, stop for review. Related model families may still share biases. Keep the same stateless rater across phases, greedy decoding, thinking off, no generation length setting and no tools.

Every grading run, including a resumed one, requires its own explicit coordinator slot. One request at a time in the intersection of 16:00–07:00 UTC and nonproduction time. No weekday use from 08:00 to 17:00 Europe/Berlin. Drain before the boundary. Record interruptions, their cause, sealed case count and resume authorization as named deviations. Never silently rerun a completed item.

For each query pool the union by exact object revision, once per item. Up to 20 items on DEV and eight on TEST. Privately draw and commit a SHA-256 digest of a secret random 256-bit seed per phase before rendering. Use an independent NumPy PCG64 stream with this seed to permute the sorted unique keys per query in case order, then permute the query batches. Separate the mapping and arm ranks from the blind payload with distinct access controls. Use only a random opaque batch ID outside the prompt. The rater receives **only** the masked query and numbered passages, no IDs, scores, arm, order information, seed, historical grades or key. Use the pinned relevance.SYSTEM and passage format in relevance.judge (first 300 title and 600 content characters, same for all arms), schema relevance._schema(k). A coordinator-controlled offline renderer must not call the live judge wrapper. Validate exactly one integer 0–3 per index, no booleans. One identical retry on a schema error. Unavailable, empty, unsafe or unrenderable passages stay unknown, as do missing or invalid answers after retry. On incomplete batches keep the entire affected batch unknown. Never change the order based on a grade. Count failures by class, preserve the original denominator and seal all grades before joining the key.

Report per arm the numbers graded, unknown, unknown at rank 1, any unknown at ranks 1–4, unambiguously positive, unambiguously negative and unresolved searches. Count overlap and unjudged union items separately. One model's verdicts are a proxy. No human accuracy claim. The coordinator should recount the locked files independently before any result is accepted.

## 5. Primary test and falsifiers

One paired difference per TEST search, R minus cosine. Give each distinct (query event, object revision) one binary relevance value. Share that value across all arms showing the same object. Compute the minimum and maximum possible difference over all binary completions of the unknowns *within* the search. These are sharp bounds. For example, two identical lists always give [0,0] even with missing grades. A hit on either list is the logical OR of its four indicators. For the upper contrast, a known hit or an unknown exclusive to R can win if cosine has no known hit. A forced loss occurs only when cosine has a known hit and R has no possible hit. All other maxima are zero. Swap arms and negate for the lower bound. No complete-case dropping.

Order components by first selected appearance. Draw as many components as observed, uniformly with replacement, 10,000 times using NumPy default_rng PCG64 seed 20261217. In each draw divide the total of each endpoint by the total number of sampled searches including repetitions, preserving a search-weighted mean. Report [L,U] using the linear 2.5th percentile of lower means and 97.5th percentile of upper means. This is a conservative bootstrap envelope with incomplete judgments, not an exact finite-sample confidence guarantee. With complete judgments this reduces to the usual paired cluster percentile interval. Use full precision for decisions. Let l and h denote the observed mean lower and upper endpoints.

| Decision | Locked rule |
|---|---|
| Insufficient | Below the TEST minimum for searches or components. No superiority or equivalence claim. |
| Undecided due to sparse differences | Fewer than 10 distinct components with at least one fully determined nonzero paired difference. |
| Better | l ≥ 0.02 and L > 0 |
| Worse | h ≤ −0.02 and U < 0 |
| Practically equivalent | L > −0.02 and U < 0.02 |
| Undecided | All remaining cases, including a wide interval crossing zero |

No superiority claim on a DEV stop. The two percentage point threshold is the minimum useful observed difference, not a lower confidence bound of two points. Report wins, losses, ties and unresolved pairs, cluster sizes, union size and unknown counts as diagnostics only. A fully determined difference can include unknown passages if they cannot change either outcome. No additional primary metric, alternative threshold, conditional subgroup decision, sequential testing or post hoc extension.

## 6. Feasibility before access

A December 17 start would put DEV over Christmas. A drop to five eligible cases per day would yield 50, below the minimum of 60. The January start reduces that risk but does not relax the gate. Fewer than 60 cases or 20 components at DEV means insufficient and no TEST. The field study stays deferred while the Qwen4 experiment is being reviewed.

From published Z7 counts, 986 judged searches over about 35 calendar days give roughly 28 events/day. Only 316 met the previous, stricter paired-label requirements, roughly 9/day. Neither rate measures new cache and cross-partition coverage. At 35–70% retention of the first rate, a **planning scenario** is 10–20 eligible fresh searches/day. A low scenario of 5/day would fail. For a 10-day DEV this suggests 100–200 before the 100 cap, for a 42-day TEST 420–840 before the 600 cap. Counts may be smaller around holidays or with missing cache records. There are zero eligible prospective cases at proposal time by construction. At the caps the blinded job contains at most 2,000 + 4,800 passages, fewer where methods agree.

Let p be the discordant fraction of paired binary hits, delta the effect and d the design effect of clustering. For planning only, Var(difference) = p − delta². Assume d = 1.5, complete labels, independent clusters, normal approximation, two-sided 5% and 80% power. A rough detectable difference is 2.802 sqrt(d p / n). Required n is ceil(d p (2.802 / delta)²). This approximates excluding zero, before applying the extra decision gates. It is optimistic under missing labels or stronger dependence.

| Assumed discordance | Detectable at n=600 | Searches for 5 points | Searches for 2 points |
|---:|---:|---:|---:|
| 5% | 3.13 points | 236 | 1,473 |
| 10% | 4.43 points | 472 | 2,945 |
| 20% | 6.27 points | 943 | 5,889 |

At n=400 and p=10% the estimate is 5.43 points. This study can screen for a substantial gain. Even 600 observations are generally inadequate to resolve two points. If that precision is required, agree on a different collection design **before** freezing. Missing the minimum ends this protocol without an answer. Changing the horizon requires a new protocol and new cases.

## 7. Reproducibility and boundaries

Local branch `z7r-direction`, draft v1 `5c1b1b875be598c7f7b9276ed6dce727e44aefe8`, starting commit `1d19707aa7cb03c8bebc2f13e66b81c901f5b5de`. The old freeze is `852fb4e9a5a86072278e117ac9eb89ae3ef93d07`, aggregate results `1a5923f6c1989c0dbff810379604f50511d53459`, editorial corrections in the starting commit. Pinned paths relative to repository root, SHA-256 below.

```text
635617cf76a66b6a4db79d0d824ee19d31eb3e52a6cdee10236678d3f48d6e68  research/z7/query_pairs.py
f8e3f644499b97fb064896e6798bef5f9e401ac796021686410fb534375189fa  research/z7/measure_judged.py
4dca6fe3c368c89652dd936b948fe9ba705389ed1634d7b9192809c8d7b8c80c  research/z7/PREREG_Z7_QA_PAIRS.FROZEN
c3c0d117df863b8c6f198c39f4e1238e6e8d852426abb685ecca4b660f8ffffb  research/z7/dry_split.json
99bb82b52202beac3479d684e9ae09a47ca98c3d3076d0304dc6ca9f9d4e657a  research/z7/RESULT_Z7_QA_PAIRS.json
1eaa5730c012bd25224ec8df4311aa13d2872bb1b9cd532a45d02f1ee8ff6ddd  research/z7/RESULT_Z7_QA_PAIRS.md
8b95e31de70f7f815976ea239ddf8af5ccf6d8cbf81f80e2f1c48367ebe8c0ff  vi_mcp/relevance.py
ce570b75b583fd496eed0d7d0b043cc890ebdebb56a3455a61bb468c9ebd098f  vi_mcp/query_adapter.py
5450fddacda37b42f36109fa99ac0f7a9f154d6b02331ebebe7f0bd51026832b  research/z7r/direction.py
6fac79ddc04e6731d8242eda14b1f75428ea9672f9b60641c53a84c172c55543  research/z7r/test_direction.py
```

Draft path `research/z7r/PREREG_Z7R_DRAFT.md`. Its own hash and commit go into the coordinator's review and subsequent `research/z7r/PREREG_Z7R.FROZEN` marker. Reference tests use Python 3.12, NumPy 2.5.4 and scikit-learn 1.4.2 with SciPy 1.18.1. Run `python -B -m pytest -q -p no:cacheprovider research/z7r` with one BLAS thread. The code supplied at draft time is the analytical core and synthetic tests. The restricted copy reader, blind renderer, rater driver and join need independent review and hashes before any real use. Do not execute the old measurement entry point, which would include the spent interval.

Before real access the coordinator pins the implementation, dependency versions, rater manifest and clock. Per phase, write once to a new private directory `dev/` or `test/`. Expected files are `copy/vi.db`, `input-manifest.json`, `design.json`, `sealed/cases.jsonl`, `sealed/direction.npy`, `sealed/key.jsonl`, `blind/tasks.jsonl`, `blind/grades.jsonl`, `grade-lock.json`, `sealed/paired.jsonl`, `decision.json` and `recount.json`. Store the selected alpha in `dev/alpha-lock.json`. Record every input and output digest as files become available, then countersign the detached phase manifest. No invented future hashes. Reject changes, incomplete files or key mismatches. Validate output destinations before scoring. A technical interruption requires a logged coordinator decision, never an unreported rerun. Hold all results provisional until the coordinator independently rebuilds the pooled hits, bounds, groups, selection and decision from sealed records. Only reviewed aggregates may enter `research/z7r/RESULT_Z7R.md` and `research/z7r/RESULT_Z7R.json`. Retention and deletion stay with the coordinator.

Real work requires an explicit slot, one process, OMP and OpenBLAS at most four threads, MemoryMax at most 8 GiB. Short synthetic tests under one minute are the sole slot exception. Neither this proposal nor a result grants a product change.
