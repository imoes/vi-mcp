# Z13-2 research diary

Entries are dated with `date -u`. Corrections are made explicitly, never by silent replacement.

## 2026-11-28 19:18 UTC — Small-model reader: runaway first replies (research step, no change to the frozen run)

**Observation (test block 5, arm R_f_small).**
- Model: Qwen3.5-4B Q8_0 under llama.cpp, `--ctx-size 20480 --parallel 1`, temperature 0, thinking off, no token cap,
  no grammar on the reader call.
- In 5 items the first reader reply did not stop. Each generated 5,232–19,512 tokens until the context was full
  (server log: `truncated = 1`).
- The frozen parse retry then appended the reply. That second request exceeded the context (20,504 > 20,480 tokens), and
  the server returned HTTP 400 three times. The item became invalid, and round 1 was lost from the row.
- At 19:15 UTC the arm had 5 invalid of 445 rows (1.1 %). Dev had 1 of 193. S_small had 0 of 490.
- Evidence and a table per task: `RESULTS_NOTES.md` of the test run (data directory, not in the repository).

**Correction.**
- At 19:05 UTC I extrapolated 2.2 rows/min from the first 53 rows and expected the arm to need until about 22:20 UTC.
  That was wrong.
- The runaways sat in the first items, which are ordered by type. By 19:15 UTC the arm had 445 rows.

**Decision of the coordinator (2026-11-28).** No deviation from the frozen design. The §7 rule (invalid ≤ 5 % per arm)
decides. Any change needs a new prereg and the user's decision.

### What the primary sources say

Sources were read 2026-11-28 by a research subagent. I spot-checked the three marked ✓ myself with curl.

**Causes**
- Holtzman et al. 2019, *The Curious Case of Neural Text Degeneration*, arXiv 1904.09751.
  - Maximization-based decoding gives "strangely repetitive" text (abstract).
  - Fig. 4 (§3): "The probability of a repeated phrase increases with each repetition, creating a positive feedback loop."
- Xu et al. 2022, *Learning to Break the Loop*, arXiv 2206.02369 (NeurIPS 2022).
  - Self-reinforcement: "the more times a sentence is repeated in the context, the higher the probability of continuing to
    generate that sentence".
  - Their fix (DITTO) is a training-side method.
- Li et al. 2023, *Repetition In Repetition Out*, arXiv 2310.10226 (NeurIPS 2023).
  - Degeneration correlates with repetitions in the training data.
  - This holds "even when considering larger model sizes and instruction tuning".
- Pipis et al., *Wait, Wait, Wait... Why Do Reasoning Models Loop?*, arXiv 2512.12895 ✓ (title checked).
  - Models loop "at low temperatures or with greedy decoding".
  - Distilled students "loop significantly even when their teachers rarely do".
  - Higher temperature is "a stopgap".
- *LoopGuard*, arXiv 2604.10044 ✓ (title checked).
  - In long-context generation "a subset of heads locks onto a narrow suffix of the history".
  - This is the closest match to our long-prompt reader.

**Vendor**
- Qwen3.5-4B model card, Best Practices ✓ (read with curl, README line 837 and line 1145).
  - Non-thinking mode: `temperature=0.7, top_p=0.8, top_k=20, min_p=0.0, presence_penalty=1.5`.
  - "you can adjust the `presence_penalty` parameter between 0 and 2 to reduce endless repetitions", with a warning about
    language mixing.
  - The card does not mention greedy decoding.
- The Qwen3-4B card warns "DO NOT use greedy decoding … endless repetitions", but for thinking mode.

**llama.cpp options that are not a token cap** (server README, `grammars/README.md`, PR #9702)
- Presence, frequency and repeat penalties.
  - Their default window is `--repeat-last-n 64`, far shorter than our runaway outputs.
  - They also change the valid short answers.
- DRY sampler (`--dry-multiplier`, default off).
  - It penalises only repeated sequences longer than `allowed_length`.
  - Its default sequence breakers include `"` and `:`. That would weaken it inside JSON (inference, not tested).
- GBNF/JSON schema with bounds (`{m,n}`, `maxLength`, `maxItems`).
  - This makes the output finite by construction, so it is effectively a schema-given length bound.
  - We need to decide whether that counts as a token cap under our rule.
  - llama.cpp bounds JSON whitespace (`[ \t]{0,20}`).
  - An unbounded-whitespace grammar is reported to loop elsewhere (OpenVINO GenAI issue #4885; a user report, n = 18).
- All penalties and DRY act on the logits before the final greedy step, so the run stays deterministic at temperature 0
  (inference from `common/sampling.cpp`).

### Hypotheses (not tested)

- **H-a:** greedy decoding on a small distilled model, plus long, repetitive context (documentation pages), is enough to
  cause the loops. This is supported by Holtzman Fig. 4, Xu 2022 and Pipis.
- **H-b:** a larger model loops less (Pipis). The 27B reader arms are the observation point. Block 4 rows can be checked
  for `finish = length` when it ends.

### Candidates for a later preregistered run

Ranked by evidence. Each is a design change, so it needs a new prereg and the user's decision.

1. A bounded JSON schema on the reader call, plus a rule that keeps round 1 when the retry fails. This is a length bound
   in effect. Whether it falls under the no-token-cap rule is for the user to decide (coordinator note, 2026-11-28).
2. `presence_penalty` 1.5 with a longer `--repeat-last-n`, as the vendor advises. It changes the valid answers too.
3. DRY with breakers adjusted for JSON. There is no published evaluation on JSON output.
4. Vendor sampling at temperature 0.7. It is reproducible only with a fixed seed and the same build, and Pipis calls it a
   stopgap.

Observation point for any of them: invalid rows and `truncated = 1` count per arm, plus right/wrong on the items that did
not loop. A mitigation must not lower the second.

## 2026-11-28 19:20 UTC — Block 5 final count

- R_f_small ended at 19:19:25 UTC with 490/490 rows. 6 are invalid (1.2 %); the 6th came at the end
  (`test-with_image-0451`, 17,621 tokens in 262 s, `truncated = 1`).
- S_small: 0 invalid of 490.
- H-b observation point (does the 27B loop less?): count `finish = length` in the block 4 reader rows when block 4 ends.
  Compare against the 4B's 6 truncated of 490.

## 2026-11-28 21:46 UTC — Test scored (block 4 done; all arms)

**Block 4** ran 16:08:30–21:38:03 UTC: R_f, R_k 490/490 and the reader repeats 3 × 40 per arm, 0 invalid, every exit 0.
- H-b observation: 0 rounds with `finish = length` among 988 + 240 rounds of the 27B readers (longest reply 1,759 chars). The
  4B had 6 runaways in 490. This fits H-b. It is an observation, not a preregistered test, and the counts come from different
  sources (rows here, the server log for the 4B).

**Scoring** with the frozen `scripts/z13_2_score.py` (`test_score.json`, sha256 f4c24ad2…29a2):
- S 490/490 right, wrong 0. H1 +26.12 points, CI [20.21, 32.26]: holds. H2 holds (CP upper 0.61 %). H3 holds.
- STAR +8.88 points (S_small − R_f_small 34.71 vs S − R_f 25.83), CI [4.47, 13.43], on 484 items. R_f_small's 6 invalid rows are
  left out.
- §7 goal repeat check: 0 mismatches in all three repeats. Repeat 3 is primary 40/40; the sensitivity analysis gives 39/40 with
  the missing row counted as a mismatch. The verdict is the same.
- §7 reader repeat check (`scripts/z13_2_reader_repeat.py`, outside the frozen scorer): right is the same in all 4 runs (R_f 31,
  R_k 24 of 40), so max–min is 0 and H1 is robust to rerunning.
  - Raw strings differ from the main run: R_f 28 of 40 identical, R_k 36 of 40.
  - The repeats agree with each other: R_k 40/40; R_f 38 or 40 of 40.
- Descriptive §6 lines (`scripts/z13_2_predictions.py`, outside the frozen scorer): every threshold line holds. Two direction
  lines fail, both by a tie:
  - R_f misses on tables of > 20 rows undercount 2 and overcount 2, so "more undercount" does not hold.
  - R_f's `one_source`→`agree` misses are 7 German and 7 English, so "more German" does not hold.

**Hypothesis (not tested) for the raw-string difference.** The main reader runs shared the server with other users (4 of 4
slots busy at 16:14 UTC; probes up to 14 s). The repeats ran on a quiet server (probes 0.32–0.39 s; all slots idle at 21:38 UTC).
If batched inference is not batch-invariant, a different batch composition changes the greedy output. A warm prefix cache across
the repeats is the other candidate (named limit of §7). The records cannot separate the two.

**Cleanup.** The production copy, its -shm/-wal, a second migration backup (born 2026-11-28 13:07:49 UTC during the test search)
and the 3070 log copy were deleted at 21:44:55 UTC. `KEEP_SHA256_20261128.txt` lists them and the kept result files.

## 2026-11-29 10:10 UTC — Research step: does greedy output change with load or batch composition on llama.cpp?

Asked by the coordinator after the reader repeat finding. The finding: right is equal in all 4 runs. The raw replies of the three
repeats differ from the main run on the same items (R_f 12 of 40, R_k 4 of 40), while the repeats agree with each other (R_k
40/40, R_f 38–40).

**Sources read** (2026-11-29; the first three were collected by vi-bench 60, VI `insight:761d5957`, and re-read here)
- He et al. (Thinking Machines), *Defeating Nondeterminism in LLM Inference*, blog, 10.09.2025,
  thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference. Read in full by a fetch subagent; quotes checked against
  its report.
  - Cause: "the primary reason nearly all LLM inference endpoints are nondeterministic is that the load (and thus batch-size)
    nondeterministically varies". They also say concurrency and atomic adds "end up being completely uninvolved".
  - Scope: invariance must hold for "how many requests are processed at once and how each request gets sliced up in the
    inference engine". That includes chunked prefill, prefix caching and split-KV decoding.
  - Measured: Qwen3-235B-A22B, 1,000 completions at temperature 0 gave 80 unique completions, first divergence at token 103.
    With batch-invariant kernels all 1,000 were identical.
- llama.cpp server README at 81ff0cab (`tools/server/README.md:606`, read via the GitHub API): with `cache_prompt` "the logits
  are **not** guaranteed to be bit-for-bit identical for different batch sizes (prompt processing vs. token generation) enabling
  this option can cause nondeterministic results. Default: `true`".
- llama.cpp PR #16016, *Deterministic inference mode (CUDA)*, opened 15.09.2025, still open. Read: the title and the
  maintainer's comments.
  - The maintainer does not "want to maintain guarantees for bit-for-bit identical results as the batch size is varied".
  - "you can already get bit-for-bit identical results by disabling prompt caching and using only a single slot for the HTTP
    server".

**Newer, found here** (GitHub search of ggml-org/llama.cpp, 2026-11-29; read: description and last comments)
- PR #32081 *llama,ggml,tests: batch invariance support*, draft, opened 11.11.2026, open. It says "backends can use different
  kernels, or different kernel configuration, depending on the batch size and this can lead to a different order of
  accumulations", and that this shows up in greedy speculative verification and with different `-ub`.
- PR #31504 *ggml-cpu: batch-invariant batched matmul*, opened 01.11.2026, open. "Same prompt at different `-ub` values currently
  gives different output", including "batched server requests, prefix-cache hit-vs-miss".
- Issue #28527: a quantized K cache makes temperature-0 prefix-cache repeats differ. CUDA, `iq4_nl`. Closed as stale; one
  commenter called it "working as intended". Our server runs `-ctk q8_0 -ctv q8_0`. The quantization differs, so this is a
  related case, not the same one.
- Issue #26817: a hybrid Qwen3.6-A3B on Vulkan with `q8_0` KV and `--parallel 2`. Temperature-0 output flipped between runs.
  - The reporter first tied it to the prompt-cache mode.
  - The same reporter then corrected that: `cache_prompt: false` also failed, and default caching passed.
  - So it is nondeterminism in both modes, and the cache mode is not the cause. It is a user report.
- Historical: issue #3014 (2023) *understand why GPU results are different for different batch sizes*.

**What this means for Z13-2 (inference, not tested)**
- The documented position of the project is clear. Output under greedy decoding is not guaranteed across batch sizes, across a
  prefix-cache hit vs miss, or across slots. Bit-identity needs a single slot and no prompt cache. Our server had neither: 4
  slots, shared, cache on.
- So a main-vs-repeat raw difference is expected from the sources, and it does not need a fault in our runs.
- The pattern does not separate the two candidates. With load: the main run was under load and the repeats were quiet. With
  cache: a hit changes how the prompt is sliced, and the README names exactly that as a cause.
- One observation narrows the cache candidate a little. Repeat 1 differs from the main run on the same items as repeats 2 and 3.
  So repeat 1 was not a near-copy of the main run's output, which is what B6b saw right after an identical request.
  - R_f: the main run (16:08–19:16) lay about 2–5 h before the repeats (21:01–21:38).
  - R_k: the main run (19:16–21:01) lay a few minutes to about 2.3 h before them.
  - In both cases our own other requests and other users' requests came in between.
- Decisive control, for a later prereg only: one slot, `cache_prompt: false`, the 40 items, compared with logged `timings.cache_n`
  and the slot id per request. That is the recipe in PR #16016 and the missing items listed in `insight:761d5957`.
- The §7 verdict does not depend on this: right max–min is 0.

## 2026-11-29 10:15 UTC — Research step on the main result: symbolic path vs reader in the literature

Asked by the coordinator. The question: how do +26.1 points (H1), 0 wrong of 490 (H2), STAR +8.9 and the two tied direction
lines compare with primary sources not already cited in PREREG_Z13_2 §2?

**How each source was read.** A research subagent read the sources on 2026-11-29. Each is marked:
- **[full]**: the named sections of the PDF text. I re-checked the quotes below in the extracted text myself (grep, 10:13 UTC).
- **[fetched]**: a web-fetch summary of the HTML. Not checked against the PDF.
- **[abstract]**: abstract only.

**1. Is +26 points in range?** Yes, in the upper middle. The big gains come from templated or synthetic items, as ours are.
- **Logic-LM** (Pan et al., arXiv 2305.12295) [full, §4.1–4.3, Table 2].
  - The headline is a *relative* gain: "an average improvement of 39.2%" (§4.1).
  - Converted to absolute points by the subagent from Table 2 (not re-checked by me): Logic-LM − CoT averages +4.9 to +9.1
    points over the models.
  - On PrOntoQA with GPT-4 it loses to CoT.
  - The authors call the gains on the synthetic sets "somewhat anticipated" (§4.2).
  - When the solver fails, they "fall back on using chain-of-thought". They do not abstain.
- **LINC** (Olausson et al., arXiv 2310.15164) [full, §3–5].
  - Against CoT: +26.1 to +52.8 points on ProofWriter, which is synthetic.
  - On FOLIO, which is written by people: +14.2 (StarCoder+), +7.7 (GPT-3.5), and −2.8 for GPT-4, "(p = 0.58)".
- **TAG** (Biswal et al., arXiv 2408.14717) [fetched]: exact match on 80 queries. Hand-written TAG 0.55, Text2SQL 0.17,
  RAG 0.00.
- **Counter-evidence: Liu et al.**, *Rethinking Tabular Data Understanding*, arXiv 2312.16702 [fetched].
  - On WikiTQ, direct reading beats code: 59.50 vs 55.91.
  - But "symbolic reasoning tends to outperform textual reasoning in counting".
- **SatLM** (2305.09656), **PoT** (2211.12588) and **Binder** (2210.02875) [abstract]: all report gains of programs over
  reading; no comparable effect size.
- **Reading for us:** our items are templated (PREREG_Z13_2 §10, literalness audit). The sources say the program path gains most
  exactly there. Z13-2P (paraphrases) is the observation point for how much survives.
- Not found: a primary source with an effect size specifically for absence/negation, beyond QUEST and AbsenceBench, which the
  prereg already cites.

**2. Does the gain grow for a smaller model (STAR +8.9)?** Partly; there is a floor.
- **Supporting:**
  - LINC on FOLIO: StarCoder+, the smallest model, "benefits the most from LINC" [full]. The gain shrinks with size
    (+14.2 → +7.7 → −2.8).
  - LINC's syntax-error rate falls with size: 38 → 24 → 13 % (§5).
- **Against:**
  - LINC on ProofWriter: the largest gain is with the middle model.
  - **PAL** (Gao et al., arXiv 2211.10435) [full, §6, App. C]: "CoT outperforms PAL with text-davinci-001"; PAL is
    beneficial only "once the base LM is sufficiently strong".
- **Inference:** the gain grows as the model shrinks only while the small model can still translate. Our grammar-constrained
  goal atom keeps the 4B above that floor (S_small 482 right, 0 wrong). On paraphrased questions this floor may move. The
  observation point is S_small in Z13-2P.

**3. "0 wrong" and how others bound it.**
- **Geifman & El-Yaniv**, *Selective Classification for Deep Neural Networks*, arXiv 1705.08500 [full, §3, Lemma 3.1].
  - The risk guarantee is the binomial-tail bound, "the tightest possible numerical" bound.
  - It holds for a set "sampled i.i.d. from P".
- **Abstention survey** (Wen et al., arXiv 2407.18418, TACL) [fetched]: coverage and risk are to be reported together, and
  over-abstention is a named failure.
- **Kamath, Jia & Liang**, ACL 2020 [abstract]: selective guarantees fail under domain shift.
- Logic-LM is near 100 % executable on synthetic sets but 32.6 % on AR-LSAT with GPT-4 [full]. That is the closest primary
  statement that a symbolic path's coverage depends on whether the items fit its language.
- **Consequences for H2:**
  - Our upper bound of 0.61 % is a one-sided Clopper–Pearson bound, the same binomial-tail bound. It assumes independent items.
    With 2 items per anchor it is optimistic. A cluster-level bound over 216 anchor clusters would be about 3/216 ≈ 1.4 %. That
    is a rule-of-three estimate, not computed in the prereg.
  - It holds only for the item distribution: templates × this store × the extractor that also made the references. S's
    coverage was 490/490, so H2 was not tested against abstentions here.
  - Both are named limits for the results text. They are not a change to the verdict, which the prereg rule fixes.

**4. The two lines that tied** (both are reported as failed, per the prereg).
- **Counting direction (> 20 rows: 2 under, 2 over).**
  - *List Counting Failures Are Not One Phenomenon*, arXiv 2609.22230 [fetched].
    - Undercounting is model-specific ("Llama tends to under-count").
    - For Qwen-class models the signed error changes sign with length; only lengths 3–15 were tested.
  - arXiv 2601.02989 [fetched]: errors attract to frequent numbers in both directions.
  - **Reading:** the prereg's "more undercount" rested on Ball et al. (GPT-4) and 4 of 4 development misses. The newer sources
    give no basis for a direction for a Qwen 27B. The tie is unsurprising, and the line was weakly grounded.
- **German vs English (one_source→agree: 7 de, 7 en).**
  - Braun, *Acquiescence Bias in LLMs*, arXiv 2509.08480 (Findings EMNLP 2025) [fetched]: for German "no clear pattern could be
    identified across models or conditions".
  - MLQA [full, Table 5]: German is lower than English, but for extractive spans in zero-shot transfer, not for yes/no.
  - LINC §5 [full]: readers under-use the third label ("Uncertain") compared with the symbolic path. That matches the error
    itself, one_source read as agree, and it does not depend on language.
  - **Reading:** the literature predicts the error and no language direction. The prereg's direction line came from 5 German
    development misses with a hypothesis about the German wording. The test does not support it.

**Correction of the prereg's framing (for the results text, no change to the verdicts):** the two failed direction lines
should be read as weakly grounded predictions, not as surprises. The basis for each was small (4 and 5 development misses), and
the newer literature gives no direction for either.

## 2026-11-29 16:49 UTC — Z13-2P scored once; T2 holds, T1 fails, the prediction is reversed

- 4B arms ended 16:39:40 UTC. The single scoring run (ea3c7d53) was 16:41:54–16:41:58 UTC. Output sha256 e1dad64f…3a66.
- **Verdicts by the frozen rules:**
  - T1 does not hold: S at P1 is 420/490 = 85.71 %, below 90 %.
  - T1's prediction is not met: S loses 14.29 points, S_small gains 0.61.
  - T2 holds: +10.82 points, CI [2.81, 18.90].
  - 0 exclusions; S_T 490/490; every arm ≤ 5 % invalid.
- **Read after scoring (descriptive):** all 70 losses are count_containers abstentions (30/100 right). The 35B reads "app
  instances" as guests: 40 rows tried count_guests first, the check refused it, then the model answered none.
  - English 5/50 against German 25/50 right.
  - Post-hoc hypotheses: the host name works as a cue; the English wording reads as VMs.
  - On that type, R_f has 91/100 right.
- **Research step:** Spider-Syn (ACL 2021) and Dr.Spider (ICLR 2023) report 12–30-point drops when schema words are replaced by
  synonyms. Codex does not drop less there. §2 cited reasoning-over-paraphrase work, not schema-synonym robustness, which is the
  closer literature for the mapping step. This is a correction of the framing; the verdicts are unchanged.
- Results: docs/RESULT_Z13_2P.md.

## 2026-11-29 20:38 UTC — Z13-3 development pilot: the budget bound, a page-id format error, the one prompt revision

- **Pilot** (draft v2, cap 20, 19:00:48–20:14:11 UTC):
  - Smoke: 14/14 rows valid.
  - A_sql: 193/193 items.
  - A_page: stopped cleanly at the 2,500-call budget (2,485 used) after 168 items. 25 of its 26 `with_image` items are missing,
    because items run in type order.
  - R by the frozen-before-pilot rule: 12 (p95 = 10 over 292 answered rows), on incomplete data.
- **Format errors:**
  - A_page: 101 reads of nonexistent page ids, 92 of them the listed id with its `insight:` prefix dropped. Replayed offline
    against the read-only copy. 62 of 168 rows were affected.
  - A_sql: 39 format rounds in 4 rows. 17 are one row's full answer with an extra `}`, rejected by the parser; 22 replies have no
    JSON object.
- **The one allowed prompt revision:** one sentence in A_page's prompt about copying the id exactly (dbc47e03, agent ea6c3860).
  The A_sql parser stays unchanged (coordinator).
- **Not revised, pilot observation only:** node_os, A_sql 0/30. The model never goes from the machine to its node via `pve_host`
  or `guest`.
- **User decisions, relayed 20:2x UTC:**
  - "Ja, alle 193 Fragen (Empfohlen)": rerun A_page on all 193 items with the revision, own budget 1,400.
  - "Ja, bis 6.000 für den Test (Empfohlen)": hard cap of 6,000 calls for the test.
  - The coordinator's call: R is recomputed after the rerun by the same rule.
- **The rerun:**
  - The first start at 20:36:56 was 4 s before its own time window and stopped with no model call (1 budget unit booked).
  - Restarted at 20:37:08 UTC.

## 2026-11-30 01:49 UTC — Z13-3 frozen

- **Rerun result** (A_page, revised prompt, 2026-11-29 20:37:08–21:33:19 UTC, 193 of 193 development items, 1,366 of 1,400 calls):
  page ids without the "insight:" prefix 92 → 0, rows affected 62 → 4, invalid rows 9/168 → 4/193. R by the same rule: 12.
- **Freeze check (coordinator, on draft v4 9da7695f):**
  - The > 2-hop line becomes descriptive only: its definition was chosen after the pilot showed A_sql at 0/30 on `node_os`, so a
    confirmatory label would test an operationalisation picked on the data.
  - Accepted: the per-type decision rules, the scorer written after the freeze with the frozen score_reader, the run plan.
  - Slots: A_sql 30.11 from 19:00 UTC, A_page 01.12 from 19:00 UTC; continue across windows if the runner resumes cleanly.
- **Run control found and changed before the freeze:** the agent checked the window only every 25 items (with the probe), so a run
  could overrun the window's end by up to 25 items (about 7 min at the pilot's mean). The frozen agent (541c4bcb) checks before
  every item. Prompts, tools, parser and scoring are unchanged against ea6c3860. Checked offline by `z13_3_resume_check.py`.
- Frozen: `docs/PREREG_Z13_3.md` with `docs/PREREG_Z13_3.sha256`. The scorer comes next, before any test row is opened.

## 2026-11-30 01:54 UTC — Z13-3 scorer, before any test row

- The coordinator recounted the freeze (780e1303: 7/7 OK; agent diff only the docstring and the per-item window check) and
  accepted the window fix and the resume rule.
- `scripts/z13_3_score.py` implements §5, §6, §8 as frozen. C1 and C2 have the verdicts beats, practically equal (open band
  ±5) or inconclusive. There are 11 secondary predictions with strict inequalities, and fewer than 10 paired items are
  descriptive. The node_os line is descriptive with its label. C3 and C4 are per type, with validity and missing items per type.
- `scripts/z13_3_score_selftest.py` tests on known results only:
  - the development rows reproduce pilot_report_v2's right per type and invalid counts (A_sql 1, A_page 4);
  - self-comparisons give exactly 0 with CI [0.0, 0.0];
  - a synthetic +100 gives "beats";
  - the verdict edges hold.
  It passes. As a check that it can fail, it fails on the first A_page run's rows (9 invalid, 168 rows).
- Hashes in `docs/Z13_3_SCORER.sha256`. The local test runner (it names the host) checks the agent, order, facts and frozen
  sha list before it starts. Its DRY mode showed 490 items and the prompt cap 12 for both arms, and A_page refused to start
  without A_sql's 490 rows. No test row exists yet.

## 2026-11-30 01:55 UTC — Z13-3: reading of the counting predictions, on record before data

- The three counting predictions of §5 are evaluated **per type** (count_containers, count_guests, count_stopped), not pooled,
  because §5's decision rules speak of "the items of that type or subgroup". A type or subgroup with fewer than 10 paired items is
  descriptive. This is how z13_3_score.py (060647e8) already does it. Coordinator, recount of 466c54d5: "per type, not pooled".
- Recount of the scorer commit 466c54d5 by the coordinator: Z13_3_SCORER.sha256 2/2 OK, PREREG_Z13_3.sha256 7/7. No test row
  exists. A_sql starts 30.11 19:00Z (launcher waits until 19:00:30Z), A_page 01.12 from 19:00Z.

## 2026-11-30 20:06 UTC — Z13-3: A_sql complete; A_page moved into tonight's window (coordinator approved, 30.11)

- A_sql ran 19:00:30–19:28:24 UTC in the booked window: 490 rows, 490 distinct ids, 0 invalid, 1,913 model calls; the shared
  budget file shows 1,933 of 6,000 used (calls plus 20 guard probes). Runner exit 0. No score has been read.
- Schedule change, not a protocol change (coordinator approved, 30.11): A_page starts in the rest of tonight's booked window
  (2026-11-30 19:00–22:58 UTC) with the same runner, checks and budget rules; the agent stops at 22:53 UTC, `timeout` at 22:58 UTC.
  Nothing runs on the 35B after 22:58 UTC. If A_page does not finish, the armed launcher for 01.12 resumes it by id from
  19:00:30 UTC; if it finishes, that launcher is cancelled after the STOP recount.

## 2026-11-30 21:17 UTC — Z13-3 A_page complete, scored once

- A_page ran 20:06:59–21:14:23 UTC: 490 rows, 490 ids, 9 invalid (1.84 %), 2,632 model calls. Budget 4,585 of 6,000; the cap did
  not bind. The armed 01.12 launcher was cancelled after the STOP recount (21:15:28 UTC); it had run nothing.
- Scored once at 21:15:52 UTC with the committed scorer (self-test PASS just before; all sha lists OK). Result in
  `docs/RESULT_Z13_3.md`: C1 S_T − A_sql +28.37 points, CI [23.49, 33.26], **beats**; C2 S_T − A_page +26.82, CI [20.80, 33.20],
  **beats**; 3 of 10 secondary predictions met; node_os descriptive −94.00.
- Not yet: literature read after scoring, an error analysis plan, and deleting vi-prodcopy-2311 with KEEP_SHA256.

## 2026-12-01 11:07 UTC — production copy vi-prodcopy-2311 deleted (KEEP_SHA256)

- Basis: the user's choice of option 1a in `docs/PREREG_Z13_3.md` (780e1303, lines 4 and 331–332: "… it is deleted after Z13-3
  with KEEP_SHA256"), and the user's decision relayed by the coordinator on 01.12: "Erst Skript, dann löschen" (the Z7 strand
  runs its script on the copy once, then the copy is deleted).
- Before: the Z7 strand ran its row script once, read-only, at 11:06:38–11:06:39 UTC. Its output is committed in a local
  repository with no remote, commit c7c378dac65ab91739f88c63a0e89ac223edac5c (output sha256 79d6b50a…a16a8, checked here). At
  11:07:39 UTC no process held or named the directory (lsof, ps), and `vi.db` still had its sha256 from 23.11.
- Deleted 11:07:52 UTC (date -u). KEEP_SHA256:
  - `vi.db`, 3,431,276,544 bytes, ac4a1f5fc7d5313d2e0b46e1a61d1a2be1ab1cc8b5496aa8d687de2b4a22e4b1
  - `vi.db-shm`, 32,768 bytes, fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb
  - `vi.db-wal`, 0 bytes, e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 (empty)
  - then the empty directory. A later `ls` on the path fails with "No such file or directory".

## 2026-12-05 00:20 UTC — Z13-4 → LV dev → Z13-6: GATE PASS; process slips named

**Path since the last entry** (details in the documents named; times from date -u):
- **Z13-4:** GATE FAIL, arm L 87 wrong of 600 (`RESULT_Z13_4.md`).
- **Dev arms on the spent items, never a gate:**
  - LVa, LVb, LV and a repeat run (`DEV_Z13_LV_RESULT.md`). The repeat floor was 8 of 600 goals changed between two identical runs.
  - LVc: contrast sentence plus polarity check, 14 wrong goals.
  - The offer fix (logic 0b39e8c4) brought it to 9.
  - The entity check (3de7a36b, a correctness fix) brought it to 7 (`DEV_Z13_LVC.md`).
- **Z13-6:**
  - Frozen at 65db9b64, with the user's bar of 2 % at n = 600 (relayed 23:04:15Z).
  - Fresh set: 599 items, 403 answerable.
  - Stage-2 pin at 2cdce1dd, 998e3855 and e6e45209. The score script was pinned there, closing a gap in the frozen §7.
  - Arm LVc 23:49:58–00:05:52Z: **GATE PASS**, 4 wrong, CP 1.52 %, coverage 0.541. The coordinator recounted (`RESULT_Z13_6.md`,
    933c152c).
  - 3 of the 4 wrong goals come from one offer cause: a bare image matched inside a path.
  - Arm L stopped at 512/599 (00:14:17Z) as a production precaution: the /qwen4 fault on the same host, VI insight:84b9615f. It is
    not reported.

**Process slips, named (no effect on any number above):**
1. **Commit 4d07e13d.**
   - A failed python edit did not stop a `;`-chained `git commit`. The first RESULT_Z13_6 commit therefore held an unredacted draft:
     two internal image project names, and a sentence about item-level paths that was not measured.
   - It was amended to 933c152c before any push. 4d07e13d is now on no branch (`git branch --contains 4d07e13d` is empty), so a push
     cannot carry it.
   - Rule from now on: chain a commit after an edit with `&&`, never `;`.
2. **Estimated times.** Several VI status entries on 04.12 gave estimated times ("~22:40Z" … "~23:35Z") instead of date -u
   readings. "~23:35Z" lay in the future when it was written (date -u read 23:31:37Z). Corrected in the VI and reported to the
   coordinator. One later message to the paper strand ("/props at 00:0xZ") was corrected the same way.
3. **Tool-call counts.** My transcript parse counted repeated transcript entries twice, so the Z13-6 stage-2 pin first gave wrong
   counts. Corrected in e6e45209 to the harness's own counts. The files each agent touched were unchanged.
4. **`dev_only: true` in the Z13-6 run meta (found 2026-12-07 by the coordinator's pin recount).**
   - The flag is a constant inherited from the LV dev runner (introduced in 2677e4b0; z13_6_run.py is a byte copy of 2808d897 with one
     changed line). No script reads it (`git grep dev_only 933c152c -- scripts/` finds only the writes). It does not describe the run:
     Z13-6 is a gate run by its frozen prereg (65db9b64), its stage-2 pin and its fresh question set. Left unchanged in the record.
   - Rule from now on: a gate runner writes the run kind from its arguments, never as a constant.

**Pin list for the stage-C release (2026-12-07), and one correction of it:**
- Sent to the coordinator and the release session: logic files at 3de7a36b, runner 32d9dba3…, lvc_sha256 04fa92a8…, sentences_sha256
  d91bd7d1…, kb 0dd7f508…, model and call settings. Recounted by the coordinator: all match.
- **Correction:** I first described sentences_sha256 as the hash of "the 7 fixed goal sentences". It is the hash of
  `json.dumps([SENT, NONE_EN, SYSTEM_GOAL, SYSTEM_CHECK, CHECK_GBNF], ensure_ascii=False)` (runner lines 392-393).
- Not pinned by the run meta, named afterwards: the llama.cpp build of the 35B (only a later /props read exists, b1-81ff0ca on
  06.12; the same build on 04.12 is a Hypothese), clingo_object/notation.py (6f60c682…, on the import path), and the clingo package
  (5.8.3, Python 3.12.3; its dist-info dates from 2026-11-26, before the run).

**Two additions after the 35B endpoint's NaN fault of 2026-12-07 (nothing of Z13 called it that day):**
- **The corruption scan in RESULT_Z13_6 §1 proves nothing for this arm.** All 921 calls were grammar-constrained. A model with NaN logits
  still writes well-formed replies under a grammar, so "0 corrupted texts" had to come out. Checked on the recorded run instead: the 218
  exact answers are spread over the whole run, at least 4 in every minute from minute 3 on, and the last came 2 s before the end. A
  lasting fault is ruled out. The first three minutes hold only 13 items, 3 of them exact, so a short fault there is not ruled out.
  Without those 13 items it would be at most 4 wrong of 586, bound about 1.56 % (Poisson approximation), still under 2 %.
- **The llama.cpp build:** the incident record gives the container as up since 2026-11-25 16:33:57Z, with a build ending in 81ff0ca,
  until its restart on 2026-12-07. So the same build served the run of 04.12. This is evidence from another session's reading of the
  host, not from the run's own meta.

**Fault of the same kind on the 35B endpoint, 2026-12-03 13:15–13:49Z (reported on 2026-12-07): no Z13 or Z17 run overlaps it.**
- 526 result, log and meta files of Z13 to Z13-6 and Z17: no timestamp on 2026-12-03 at all. The only files written that day around the
  fault are Z13-4's questions and labels (12:16–12:25Z, file times), made without the 35B.
- Z13-4 arm L ran 2026-12-04 17:00:01–17:10:34Z. It does not show the pattern: 600 calls, all with a grammar and finish `stop`, none
  longer than 2.8 s, no error. Every minute has 13–33 exact answers. The 87 wrong goals are spread over the run (4–15 per minute; rough
  chi-square 12.7 on 10 df, p about 0.24).
- The Z13 shadow of the production server was on that day but made no model call in it: 2 calls in 7 days, both after 2026-12-06 12:02Z.
- No deviation, nothing rescored.

**Correction of RESULT_Z13_6 §1 and of the pin list (2026-12-07): "speculative decoding none" was not evidence.**
- I read `speculative.types` from /props. That is the request default. On 2026-12-07 both shared servers say "none" there and
  "none,draft-mtp" in /slots, and another session's server logs show accepted drafts on the 35B. My own Z13-2P record
  already named draft-mtp on this server, so the Z13-6 line contradicted it and I did not notice.
- What holds: the 35B most likely drafted during the gate run as well (hypothesis: the same container ran from 2026-11-25 to 2026-12-07).
  n-max was not recorded at the gate and cannot be read from its files.
- The verdict does not change: 4 wrong of 599 counts the replies as they came. The pass holds for the server as it ran. The repeat floor of
  8 changed goals in 600 on spent items was measured on this same endpoint. A later change of n-max or of MTP is a change of the pinned setting.
- RESULT_Z13_6.md at 933c152c (sha 039f2575…) stays the pinned version; the corrected file has a new sha.
