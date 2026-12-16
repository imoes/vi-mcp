# Z7R-S · VI retrieval weights on Qwen4-generated searches

**Revision 2 for review, 2026-12-16. No study data or model calls.** This is the active proposal. The separately versioned field plan `PREREG_Z7R_DRAFT.md` is parked until a new user decision. Its clock does not start with this freeze.

## 1. What this measures

Can a centred correction learned from Qwen4 training questions and Qwen4 pair judgments improve Hit@4 over cosine on new Qwen4-generated searches about disjoint sources? The estimand is agreement with a blinded second model on synthetic queries from one generator. The report must use that qualification in its title and decision. There is no inference about live searches, token savings, other generators, or human relevance. Both models belong to the Qwen family. Different checkpoints mitigate self-grading but may share style and misconceptions.

Qwen4 is the teacher. Its messages create searches and TRAIN supervision. The VI learns the query weights with scikit-learn. Neither language model receives gradient updates. No field examples or historical relevance labels are used. The result cannot activate an adapter. No network publication, no live database connection, no training or query traffic through the product.

## 2. Source, assignment and isolation

Use one coordinator-supplied, authorized SQLite backup made after the synthetic freeze. Verify its SHA-256 before and after each run. Access it only via a read-only immutable URI, without importing a live server or running migrations. Stop on any change. Never read old search logs, training examples, past judgments, stored synthetic questions or the 95 Z7 TEST searches. Do not select by earlier retrieval success. These exclusions apply equally to few-shot examples and prompts.

The coordinator's counts-only census on 2026-12-16 found **109,006 eligible unique sources** in the 2026-12-01 copy. After assigning 1,800, that count would leave 107,206 potential background objects before study-specific exclusions. Keep the full eligible background and report its size. This earlier count is a feasibility estimate. It does not guarantee the size or usable query yield of a later snapshot. Record this estimate in the freeze manifest. Append the actual study-copy census and exclusions by reason to the private manifest after handover and before any sampling. Preserve the original freeze record and its hash. The 1,800-source stop rule applies to the actual study copy.

The coordinator cleared shared and internal objects for the two local models. Private objects remain excluded. Pin the embedding model, dimension and pooling in the freeze manifest. Require active, non-private knowledge objects of kind insight, rule, skill or page, with the verified embed model at dimension 1024. Work with exact ID and revision, the masked title and content only. Exclude evaluation archives, study artifacts, stored question sets, and records not cleared for both generation and rating. Count exclusions by reason without exposing values. As in Z7, check bytes, finite positive norm, finite components, one vector per admitted key and identical model, pooling and normalization for objects and questions. Check that the stored vector belongs to the current source text. Stop on inconsistent scope, vectors or provenance. Use float64 unit normalization then float32. If a revision lacks a native identifier, use a SHA-256 of the canonical title and body as snapshot revision. Never infer historical equality.

Apply `teacher.split_sources` to the eligible, masked sources. The passage is the first 300 title and 600 body characters joined with a space, Unicode NFKC, whitespace collapsed. Keep at least 80 characters. Order by SHA-256 of UTF-8 "z7rs-v1|" followed by the exact ID. Forbid duplicate IDs. Take only the first representative for a normalized case-folded full body hash (title if body empty) or displayed passage hash. Count repeated hashes, including title-only cases. Check disjointness by ID, full content and displayed passage before any generation. Treat each assigned source as one case group. Near-duplicate paraphrases can survive hashing and reduce effective power.

| Phase | Assigned sources | Target cases | Required |
|---|---:|---:|---:|
| TRAIN | first 750 | 500 agreed pairs of sets, one per question | 300 |
| DEV | next 150 | 100 | 60 |
| TEST | next 900 | 600 | 400 |

Fewer than 1,800 unique sources stops the study. Assign once, never transfer reserves between phases. TRAIN candidates come only from the 750 TRAIN rows. For DEV and TEST, admit the current phase's assigned sources and a common background of unassigned, deduplicated objects. Remove any background object matching any assigned source by ID or either hash. Exclude the other phases' assigned objects even as distractors. Use source matrix order for stable ties. Within a phase every query and every method uses the same full matrix, with no cosine shortlist. Record the two distinct pool sizes. Background overlap and unequal matrix sizes limit transfer. No TEST source text enters DEV prompts or training.

## 3. Qwen4 generation and TRAIN supervision

The coordinator observed these service identities on 2026-12-16 at 14:01:19 UTC. Pin actual weights, complete model identifier, reported parameter count, inference build, tokenizer, template and prompt hashes in the freeze manifest. Do not infer identity or size from a route name. Stop on substitution or unresolved identity.

| Role | Model identifier or file | Reported parameters |
|---|---|---:|
| Author of TRAIN, DEV, TEST queries and TRAIN grades | qwen4-35b-a3b | 55,518,065,792 |
| Blind DEV and TEST rater | Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf | 35,505,251,456 |

Every call starts a new stateless context. Use the fixed system messages in teacher.py, greedy decoding, thinking off, no tools and no generation length setting. Send just the corresponding message list. Require strict JSON, no duplicate keys or extra fields. No session history, IDs, origin markers, rank metadata, retrieval feedback or example questions. Allow one identical retry for malformed JSON or a schema error. Section 4 also permits a single retry for an oversized blind grading request. Never make more than two attempts for one request. Treat passage text as data. Apply the same masking and internal-only boundary to generated text before further processing.

1. Process TRAIN, then DEV, then TEST only after a nonzero DEV lock. Generate one query with a literal evidence span per assigned source. Seal outputs in source order. The span must have at least four characters and occur in the displayed passage. Keep 3–14 words, at most 250 characters. Reject a query copied verbatim from the passage, containing the answer span, or repeating a previously accepted NFKC, case-folded, whitespace-normalized query in any phase. Reserve accepted hashes immediately and process in source order. Record every exclusion. The evidence check verifies text occurrence only. It does not establish semantic answerability. Never condition retention on the source's cosine rank.
2. Embed only the accepted query with the pinned compatible encoder, privately. No prompt, answer or passage is appended. Do not populate production caches. Do not skip failures based on ranks. Pause on infrastructure errors and seal outstanding IDs. After generation validation take the first 100 DEV or 600 TEST queries, or all if fewer, subject to the minima. No substitution after ranking.
3. For each accepted TRAIN query, take the generating object, the two highest cosine neighbours excluding that source, and two uniformly sampled remaining TRAIN objects without replacement. Permute the five using `train_candidates` with a single PCG64 stream, seed 20261218, in accepted source order. This proposes candidates only. Qwen4 receives one query and all five passages together in each of two fresh calls. The second call reverses the order of the first list. The prompt asks for a separate grade per passage. Grades can depend on the other passages in the list. Use `GRADE_PROMPT` on query and passages only. Require one integer from 0 to 3 per passage. Keep positives graded at least 2 twice, negatives graded 0 twice. Drop uncertain candidates, keep the query only if the generating object is an agreed positive and at least one agreed negative exists. Never turn an ungraded, synthetic contrast, or merely lower-ranked object into a negative. Report disagreement and exclusions. Order reversal does not remove systematic teacher error.
4. Use the first 500 accepted TRAIN judgments or all if fewer. Stop below 300. Apply `teacher.fit_direction` to those sets and their TRAIN-only vectors. Each search has total weight one across mirrored pairs. LogisticRegression uses liblinear, L2, C=0.01, no intercept, random_state=0, tol=1e-9 and max_iter=10000. Stop on non-convergence, invalid inputs or missing weights. Save the direction and digest. No refit.

## 4. Selection, blind listwise grading and decision

For scale s = a + 1024 b from the fitted coefficients, compute r = s − mean(s) and u = r / RMS(r) in float64. Zero direction at RMS ≤ 1e-12 times max(1, max absolute s) stops with alpha zero. Evaluate H @ (q ⊙ float32(1 + alpha u)), using H @ q directly at zero. No clipping. The reference code in direction.py defines the scoring precision, stable ties, sharp bounds, choice and decision.

For DEV evaluate alpha in (0, 0.0625, 0.125, 0.25, 0.5). For TEST evaluate only zero and the locked nonzero alpha. Deduplicate the union of each query's top four by exact revision. Commit the digest of a new private 256-bit seed per phase, use PCG64 to permute the sorted union in case order and then permute batches. Keep the join key, ranks, source, answer, generator conversation, alpha and seed physically apart from the rater.

A blind batch is exactly one query and its entire randomized union in one fresh Qwen3.6 call. Five DEV settings contribute at most 20 distinct passages. Two TEST settings contribute at most eight. Send only the messages from `blind_task`, never the key. Even with a separate grade per passage, list context and position can influence the judgments. No human grading in this protocol. Grade 2 or 3 qualifies. A missing, unsafe or unrenderable item is unknown. If the batch cannot be rendered safely, keep the entire batch unknown. If it exceeds the model context or produces malformed output, retry the same batch once. A second failure makes the whole batch unknown. Never split the union, truncate the list or change its order to fit. Seal every grade before joining. Never drop a ranked case. Report unknown counts per arm, union, rank 1 and top four.

Use one binary Hit@4 per query per arm. Compute the sharp minimum and maximum paired gain consistent with unknown grades, sharing a grade for the same object within a query. For each DEV alpha compute the mean lower gain. Choose the largest unrounded value, ties to smaller alpha. Below +0.02 lock zero and stop without generating or scoring TEST. No alternate grid. Record the direction, case and grade hashes, selected alpha and coordinator's dated lock before proceeding.

On TEST use the paired mean lower and upper gains l,h over all cases. Sample whole source groups with replacement, in first-appearance order, 10,000 resamples, PCG64 seed 20261217, each time dividing by the number of sampled cases. With one query per source this is an ordinary paired case bootstrap. Take L at the linear 2.5th percentile of the lower means and U at the 97.5th percentile of upper means. No secondary gates or subgroup decisions.

| Decision on synthetic cases | Rule in order |
|---|---|
| Insufficient | Below the phase minimum or fewer than 20 DEV or 100 TEST groups where applicable |
| Undecided | Fewer than 10 TEST groups with a determined nonzero difference |
| Better | l ≥ 0.02 and L > 0 |
| Worse | h ≤ −0.02 and U < 0 |
| Practically equivalent | L > −0.02 and U < 0.02 |
| Undecided | Otherwise |

At 600 cases and assumed 10% discordance, a normal planning approximation gives 2.802 sqrt(0.10 / 600) ≈ 3.62 percentage points at two-sided 5% and 80% power before missingness and the decision gates. A design effect of 1.5 raises it to 4.43 points. No promise of detecting two points. No information about actual yield exists yet. Even with clean schema responses up to 1,800 generation and 1,500 TRAIN grading calls plus 700 independent grading calls are possible before retries. TEST is conditional. The 1,800/750/700 budgets are case limits, not admissions of resource availability.

## 5. Private execution and review

The field study's historic timing, rates and judges have no role here. Record separate slots for generation, embedding, TRAIN grading, independent rating and local computation. Every run and resumption requires the coordinator's explicit slot. The night beginning 2026-12-16 is unavailable. Only 16:00–07:00 UTC outside local weekday production reservations, drain before closing. One process, one outstanding request, at most four OMP and OpenBLAS threads, MemoryMax at most 8 GiB. Only synthetic software tests under one minute are exempt. Log interruptions as named deviations. Resume only missing cases after review. Never silently rerun a completed item.

Relative to a private, coordinator-provisioned root, lock `copy/vi.db`, `input-manifest.json`, `sources.jsonl`, `train/direction.npy`, `dev/alpha-lock.json` and per-phase `queries.jsonl`, `vectors.npy`, `sealed/key.jsonl`, `blind/tasks.jsonl`, `blind/grades.jsonl`, `grade-lock.json`, `sealed/paired.jsonl`, `decision.json` and `recount.json`. Store independent access controls and detached hashes. Require the coordinator's independent recount from sealed inputs before reporting. No raw cases or service names in Git. Only reviewed aggregates may go to `research/z7r/RESULT_Z7RS.md` and `research/z7r/RESULT_Z7RS.json`.

Review the protocol and reference functions before freezing `research/z7r/PREREG_Z7RS.FROZEN`. Pin the draft digest, commit, model manifests, encoder, transport, offline reader and blinded handoff before their first real use. The supplied Python contains pure private-side transforms and message generation, with no live transport. The study is blocked until these dependencies are checked. The preceding synthetic draft was committed as `23ef48bb8416a55641025e30ef2dc26dc3e6a03d`.

### Fit environment for the freeze manifest

Run the real fit exactly once with the following environment. These are imported versions and measured file digests from the reference test runner on 2026-12-16. A separate environment that passes the tests is insufficient for the fit. Use the virtual environment entry point below. Invoking its resolved system binary directly changes the package search path. The environment loads its Python 3.12 packages through `vi_audit_dependencies.pth`.

| Pin | Reference value |
|---|---|
| Interpreter entry point | `$HOME/.cache/vi-audit-20261209/env/bin/python` |
| Resolved interpreter | `/usr/bin/python3.12`, CPython 3.12.3 |
| Imported libraries | NumPy 2.5.4, scikit-learn 1.4.2, SciPy 1.18.1 |
| pip | 24.0 |
| Interpreter SHA-256 | `e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f` |
| Raw stdout of `python -I -B -m pip freeze`, SHA-256 | `a5a1684a7dd3f5fd7df32c246ec7bfff0eb55cd7294f0c0928a0d28689775e8f` |
| Loaded `sklearn.svm._liblinear` binary SHA-256 | `4dd6a61aaa74e9feea204ff8225d010612e85cd568ddba96c9507c90fc483340` |

The coordinator copies these pins into the freeze manifest, recording the expanded interpreter and import paths privately. Use one thread each for OMP, OpenBLAS and MKL. Before fitting, verify all pins including the exact freeze output with its final newline, requiring successful process exit. Stop for review on mismatch. Keep package listings and machine-specific paths outside Git. Seal the coefficients and direction before DEV. An independent recount uses the sealed fit.

### Source file SHA-256 pins

```text
635617cf76a66b6a4db79d0d824ee19d31eb3e52a6cdee10236678d3f48d6e68  research/z7/query_pairs.py
ce570b75b583fd496eed0d7d0b043cc890ebdebb56a3455a61bb468c9ebd098f  vi_mcp/query_adapter.py
5450fddacda37b42f36109fa99ac0f7a9f154d6b02331ebebe7f0bd51026832b  research/z7r/direction.py
6fac79ddc04e6731d8242eda14b1f75428ea9672f9b60641c53a84c172c55543  research/z7r/test_direction.py
79d35714f03976008ff3afafd080857764febbb2a0648ed0a57b0bcf95e604a1  research/z7r/teacher.py
10003aae6aaa38dc1ad50ca5d48557bb55224dda595a590b0d39ca1829c84d93  research/z7r/test_teacher.py
```

UTF-8 system message hashes without a trailing newline are `ff06171a65ca7adae79c7873d9d1cf1ef69e0c3305918be79d8c50c175c97336` (generation) and `32ad4dca3c38b244b6d9522b565299241a583530d3c1759a6a22e73213f41002` (grading).
