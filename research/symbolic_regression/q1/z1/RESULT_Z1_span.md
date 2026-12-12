# RESULT Z1 span chooser: FALSIFIED (median seed net +3)

Written 2026-12-11T15:19:45Z (date -u) and after. Plan: [PLAN_Z1_span.md](PLAN_Z1_span.md), frozen at commit 2b932a92
(sha256 21b4c085…), amendment 1 at bf77948c (sha256 e25d6ab4…). Measure: official 2WikiMultiHopQA v1.1 alias EM, the only
measure. Base: the system (A1 + OWN+A code check, S1 fallback) at 658 of the 1,000 spent gate questions.

## 1. Count

The coordinator (d3) counted first, at 15:15:43Z. My recount at 15:16:15Z gave a byte-identical output:

- `~/Dev/data/z1/span_mine/OUT.json` sha256 4a314dad…, stdout 53a78132…, the same as the coordinator's files.
- Command: `span_score.py $D/span/rows/gate_cands.json $D/span/out $D/wdlabel/answers.json $D/step1/rt/q1data/dev.json
  $D/step1/rt/ids/dev.json $D/step1/rt/ids/id_aliases.json $D/span_mine/OUT.json`, rc 0.

| Arm | Gains | Losses | Net against 658 | Answers changed |
|---|---|---|---|---|
| T seed 1 | 34 | 24 | +10 | — |
| T seed 2 | 28 | 42 | −14 | — |
| T seed 3 (median seed) | 37 | 34 | **+3** | — |
| R (random candidate) | — | — | −557 | 824 |
| U (untrained head) | — | — | −615 | 884 |
| L (longest candidate) | — | — | −631 | 910 |

- 911 of the 1,000 questions have candidates.
- The median seed is T3, with net +3. McNemar against the unchanged system: p = 0.81.
- The best control is R. T3 against R: 563 questions right only under T, 3 right only under R.
- T3's changed answers by shape: 70 subsets, 78 supersets.
- **Decision: FALSIFIED** by the frozen clause "T's net ≤ +5" (plan §4, applied to the median seed).

F (free span, beside the decision, descriptive, plan §3 and §4): seed 1 750, seed 2 703, seed 3 721 of 1,000.

## 2. Disclosures

- **T3 ran with the allocator flag; T1 and T2 ran without it.** T3's first run failed with a CUDA OOM at 14:20:27Z after 263 s.
  The cause was fragmentation: 6.64 GiB allocated, 813 MiB reserved but unallocated. Amendment 1 (bf77948c, released by the
  coordinator at 14:21:42Z) added `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to the slot script and nothing else.
  The rerun started at 14:22:55Z and finished with exit 0 after 3,085 s.
  - Peak memory: T3 6,831 MiB, T1 6,895 MiB, T2 6,891 MiB.
  - Training times: U 21 s, T1 3,078 s, T2 3,077 s, T3 3,085 s.
- **The slot stop time (15:45Z) came from a coordinator error and had no effect.** All runs ended before it; the GPU was handed
  back at 15:14:20Z.
- **Only 33,059 training rows were usable, not the planned 40,000.** All 33,059 were used (`train_counts.json` c6637737…).
- **My correction:** an earlier start message said "14:14Z + 52 min"; the T3 rerun actually started at 14:22:55Z.
- **My F estimate was wrong.** The plan (§5) estimated 45–70 % for F; the measured values are 70.3–75.0 %, at or above the top
  of that range.

## 3. Observations (the coordinator's points, as observations; they do not reopen the decision)

1. **The controls hardly ever keep a, so the clauses that compare T with the best control (plan §4) were never a real test.** Post hoc
   (`span_post.py`, §4): of 911 questions with candidates, R keeps the system's answer a in 87, L in 1, while T keeps it in
   760–774. The candidate set has on average 15.69 distinct texts per question. So "T beats the controls" mostly measures
   "T keeps a". This is a design flaw of the control rule: R, U and L were not allowed to keep a. Tightening C(a) did not fix it.
   The FALSIFIED verdict comes from the net clause and does not depend on the control clause.
2. **The seeds spread widely.** T ranges from −14 to +10, F from 703 to 750. A single seed would have misled in either
   direction; the frozen median rule protected the decision.
3. **F is striking: 703–750 against the system's 658.** Checked by code before writing about it:
   - (a) **Same scoring path.** `span_score.py:164` scores F with `em(fa[i], golds[i])`, the same `em` and `golds_for` (from
     `audit_draw`) that score T at `span_score.py:103` and the base at `:122`.
   - (b) **Same input.** Post hoc: the ids of `gate_rows`, `gate_cands` and `items_gate.json` are identical; every item has exactly
     2 paragraphs; and every row's context equals `span_data.context(items[i]["paras"])`, which is the two gold paragraphs the
     system reads. This is the oracle (gold paragraph) setting, not the 10-paragraph distractor setting.
   - (c) **Same window and cap.** F reads the same encoded rows as T, cut at MAX_LEN 512 on the context side
     (`span_data.py:133`, `only_second`). `free_span` (`span_score.py:58`) takes only context tokens (`seq == 1`), and a span
     covers at most 30 tokens (F_MAX). 219 of 1,000 inputs reach the 512 cap. F is right on 142 of them under seed 1 (64.8 %)
     and on 608 of the 781 others (77.8 %).
   - (d) **Not developed on the gate.** F_MAX = 30 and `free_span` are in the frozen commit 2b932a92 unchanged. The plan lists F
     as "descriptive … decides nothing". Nothing about F was tuned after the gate data were seen. The gate itself is spent (it
     was used for earlier Z1 decisions), so 703–750 is a descriptive number, not a confirmatory estimate.

   F was not planned as a decision. Everything below about F is descriptive and post hoc.

## 4. Post hoc (decides nothing)

`span_post.py` (sha256 a280df5d…) → `~/Dev/data/z1/span_mine/post.json` (sha256 34af3dd4…), run at 15:18:30Z.

| | Seed 1 | Seed 2 | Seed 3 |
|---|---|---|---|
| F right | 750 | 703 | 721 |
| right under both F and the system | 608 | 581 | 589 |
| right only under F | 142 | 122 | 132 |
| right only under the system | 50 | 77 | 69 |
| F right on the system's 342 misses | 142 | 122 | 132 |
| F right on compositional questions (system 315 of 500) | 371 | 358 | 365 |
| F right on inference questions (system 343 of 500) | 379 | 345 | 356 |

- The gate holds only two question types, 500 compositional and 500 inference, and no yes/no answers. Every gold answer is a
  span-like entity, which suits an extractive reader.
- F is ahead of the system on both types.
- The two are complementary. F or the system is right on 800 (seed 1), 780 (seed 2) and 790 (seed 3) questions. That is an
  **oracle union**: choosing between the two needs the gold answer, so it is an upper bound, not a system.

## 5. Research (primary sources, read 11.12.2026)

- **Ho et al. 2020, the 2WikiMultiHopQA paper** (COLING 2020, arXiv 2011.01060; I read the full text from the PDF, Tables 4–7):
  - Their baseline is the modified HotpotQA model of Yang et al. 2018 (bi-attention, not a pretrained encoder), in the
    10-paragraph distractor setting. Answer EM: dev 35.30, test 36.53 (Table 5).
  - By type on test (Table 6): compositional 50.40, inference 41.10, comparison 26.49, bridge-comparison 18.47.
  - Human (Table 7, 100 test questions): average 80.67 EM, upper bound 91.00 EM.
  - Their paper reports no gold-paragraph-only reader.
- **Beam Retrieval, Zhang et al. 2023** (arXiv 2308.08973v2; read via a fetch subagent: sections 1–5 verbatim, Appendix A not
  read):
  - Retrieval on 2Wiki dev is near perfect: 99.93 EM (Table 3, beam size 1).
  - The downstream reader is DeBERTa-large with a multi-task head for answer and supporting facts (§4.2.2), trained on the full
    training set. It reaches 88.47 answer EM on the blind 2Wiki test set (Table 5).
  - Because retrieval is near perfect, that reader works almost in the gold-paragraph setting. This is the closest published
    comparison to F. **Hypothese:** the gap from F (70–75) to 88 comes from model size (base against large), training data
    (33,059 rows against the full set), the missing supporting-fact head, and the 512-token cut (F's accuracy drops on truncated
    inputs, §3 point c).
- Sources I did not reach: Appendix A of Beam Retrieval (reader details); a dev-set reader number for 2Wiki in Beam Retrieval.

**What F means for Z1's design question (descriptive).** On the same two gold paragraphs and the same measure, a plain
extractive base-size reader trained for 50 minutes beats the generate-then-reason system (Qwen3-0.6B reader + clingo) by 45 to
92 questions. Its errors overlap only partly with the system's. Two consequences:

1. The span chooser asked the wrong question. It could only reshape the system's answer a, and a was mostly already right where
   T kept it.
2. The published evidence (Beam Retrieval, 88.47 test EM with a large span reader) says that a span reader in near-gold conditions
   can clear the 80 % goal on this dataset. Whether a combination keeps the clingo path's value is open: the oracle union reaches
   800 (seed 1), but no gold-free rule has been measured.

## 6. Proposal (no run; for the user's decision sheet)

Prereg Z1-F, a confirmatory measurement of F on fresh, unread data (the 800 questions in `fresh8`, which stay unread until
then). Arms, all frozen in advance:

- **F-ens:** the mean of the start/end logits of the three frozen seeds. This is gold-free and removes the seed choice that
  observation 2 warns about.
- **System:** unchanged.
- **Gold-free combination:** F-ens wherever the system abstains or OWN+A dropped a fact, otherwise the system. Its rule is fixed
  in advance, never fitted on the gate.

No new training, CPU or a short GPU slot for the forward passes only. This needs a decision by the user, as a change to Z1's
pipeline design.

## 7. Correction (11.12.2026, written after 17:18:40Z by date -u)

§6 above said the Z1-F proposal needs "no new training", with an ensemble of "the three frozen seeds". **That was wrong.** The
three trained span models were never saved:
- `span_train.py` writes only `gate_logits.jsonl` and `log.json` per seed. It has no save step.
- On the GPU host, the only model file under the run directory is the untrained DeBERTa base (`model/model.safetensors`),
  checked with `find` before 17:18:40Z.

What survives is the stored gate logits of each seed. An ensemble on the spent gate can still be computed from them, but a test on
new questions needs the models retrained. Reported to the coordinator, with options, before any draft was frozen. Nothing above
§6 changes.
