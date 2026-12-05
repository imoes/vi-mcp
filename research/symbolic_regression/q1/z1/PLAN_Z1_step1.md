# PLAN Z1 step 1 — teacher size or teacher prompt? A 2×2 reading diagnostic on a new set fresh5 (DRAFT, 01.12.2026)

**Status:** draft, committed before any fresh5 data exists. No fresh5 id has been drawn, and nothing has been read.
- The coordinator checks it against the resources first.
- Then the code named in §6 is written and self-tested, and the plan is frozen by PLAN_Z1_step1.sha256 before the first fresh5
  read.
- Changes after the freeze only by a dated addendum, before the data they concern.

**Mandate.** User decision 01.12.2026, about 11:30 UTC, relayed by the coordinator: "Z1 mache weiter". Z1 is no longer parked. The
coordinator asked for research first, then this plan. The large-model teacher is a diagnostic only. It is above the BabyLM teacher
limit (≤ 9B), so it cannot be a BabyLM teacher.

## 0. Why this step (sources)
- **Where Z1 stands.**
  - PREF (R3r + base, primary-first merge) scores 75.5 % official alias EM on fresh4 (spent); the target is ≥ 80 %.
  - The loss is mostly stated facts that neither small reader writes: 31 of 44 missed facts (DIAGNOSIS_Z1.md).
  - Step 0, sampling the 0.6B reader, covered 9 of 42 of them (RESULT_Z1_step0.md).
  - Step 0b, Qwen3-8B with the 0.6B reader's prompt, covered 16 of 42 = 38.1 %. Used in place of R3r, it gained 29 of 98 and broke
    5 of 100 (RESULT_Z1_step0b.md).
  - Step 0b named two untested options: a prompt written for the teacher, and a larger teacher.
- **Literature (LITERATURE_Z1_part2.md, 11 papers read in full text):** on Wikipedia/Wikidata relations, the prompt moves extraction
  more than model size does.
  - REPLM (arXiv 2310.11085, Table 5): Llama-3.1 8B → 70B adds +22.0 F1 on DocRED with poor demonstrations, only +6.8 with good ones.
    The better prompt alone adds +25.5 at 8B.
  - GoLLIE (arXiv 2310.03668, Tables 3–4): guidelines add +13.0 F1; 7B → 34B adds +1.9.
  - Distilling step-by-step (arXiv 2305.02301, Table 1): a 20B teacher gives nearly the same student as a 540B teacher.
  - Filtered teacher triples raised recall on new facts without loss on old ones: DocGNRE (arXiv 2311.07314, Table 3), 2.17 → 21.86.
  - So a larger teacher with the old prompt alone cannot separate size from prompt. The design crosses both.

## 1. Data: fresh5 (new, unseen)
- **Draw.** `make_fresh5.py`, a copy of make_fresh4.py with the seed string `"q1-fresh5-2026-12-01"`: 100 questions per type
  (bridge_comparison, comparison, compositional, inference) from the 2WikiMultiHopQA dev set (12,576 questions).
- **Disjointness.** The draw is disjoint by `_id` from:
  - every Q1 set used so far: development 400, fresh 400, fresh2, fresh3, fresh4;
  - every other file in the working data that holds 2Wiki dev items, for example the vi-facts sets.
  - The excluded files and their sha256 are listed in PLAN_Z1_step1.sha256 at the freeze.
- **Paragraphs.** Each question's gold supporting paragraphs, as in q1_read_v2.py, d0_docs.py and step 0b: 2.5 per question on
  fresh4.
- **Teacher subset S.** All fresh5 questions PREF gets wrong, plus 100 drawn from those it gets right with
  `random.Random("q1-step1-S-2026-12-01")`, as in step 0. Expected size about 200 questions, about 500 paragraph reads (an estimate).

## 2. Readers (all greedy, temperature 0, thinking off, no token cap, the same loop guard and parser)
- **Reference:** R3r 0-shot and base 2-shot on all 400 fresh5 questions → PREF, exactly as deployed. This also gives a fresh
  estimate of the deployed score.
- **Teacher cells, 2 × 2, each on S:**

| | prompt P0: the 0.6B reader's prompt (as step 0b) | prompt P1: the teacher prompt (below) |
|---|---|---|
| **8B:** Qwen3-8B Q4_K_M (step 0b's file, sha256 d98cdcbd…) | cell 8-P0 (repeats step 0b on new data) | cell 8-P1 (inside the BabyLM limit) |
| **L:** the large reader model on the inference host (server-reported n_params 176,943,899,520, IQ4_XS, build and model sha recorded per run) | cell L-P0 | cell L-P1 |

- **Teacher prompt P1.** It is written from 2Wiki TRAIN only and never tuned on fresh4 or fresh5:
  - the same system message and output format as P0;
  - one guideline line per relation, with its value type and typical object values (GoLLIE; for example "country of
    citizenship: a country; demonyms like 'French' count");
  - the explicit rule "facts about the title entity only; another entity's facts are not this entity's" (DIAGNOSIS_Z1: subject
    binding);
  - "write nothing for a relation the text does not state";
  - the same 2 shots as P0.
  - Not chosen, with reasons:
    - one query per relation (REPLM §4): 34 calls per paragraph, beyond the compute here;
    - retrieved demonstrations: a second change at once, so a P1 effect could not be attributed;
    - chain of thought: no support for reading recall in the sources read.
  - P1 is checked on 2 TRAIN paragraphs (a smoke test) before the freeze, and its text is frozen with the plan.

## 3. Measures
- **Coverage, primary, per cell:**
  - Base set: the stated gold facts of the S questions that neither greedy 0.6B reader writes (stated_recall.py, step 0's
    definition).
  - Coverage = the share of those facts the cell's reads contain.
- **Merges, computed offline from the reads with reader_merge.py and the frozen official_score.py (7f9170e9, `--title-anchor
  --tiebreak shortest`):**
  - T-FIRST = pref(pref(teacher, R3r), base);
  - T-FIRST-F = the same, after the value-in-text filter: a teacher triple is kept only if its object string, or a listed alias,
    occurs in the paragraph (Gu et al. §3.3.3; it also guards against facts the teacher knows from pretraining, Wadhwa §3.2).
  - Per merge: gain on S-wrong, harm on the 100 S-right, and the estimated EM on 400 = PREF EM + (gain − harm rate × number of
    PREF-right questions) / 400. The extrapolation is an estimate, as in step 0b.
- **Descriptive:**
  - the teacher's facts in three classes: stated and in gold; stated but not in gold (object in the paragraph); not stated
    (object not in the paragraph);
  - T-ALONE;
  - the DIAGNOSIS classes per cell;
  - read seconds per paragraph.

## 4. Decision rule (fixed now; applied per cell in this order)
- **Pass for a cell:** coverage ≥ 50 % (the step 0b threshold, kept), AND the better of its two merges has an estimated EM ≥ 80 %,
  AND that merge's harm ≤ 3 per 100.
  - Two merges per cell, and four cells, give eight chances to pass. This is named as a multiplicity. The rule is a diagnostic
    gate, not a test.
- **Outcomes:**
  1. **GO, BabyLM-valid:** an 8B cell passes → propose to the user a distillation of that cell's reads into R3r. The literature
     sets the expectation: at least 10⁴ TRAIN paragraphs, explicit empty answers (UniNER Table 4); a 0.6B student will likely stay
     a little below its teacher (Wadhwa Table 2). That needs its own plan and the user's go.
  2. **Diagnostic only:** only an L cell passes → model size closes the reading gap, but no BabyLM-valid teacher does. The user
     decides whether Z1 continues outside BabyLM.
  3. **NO-GO, "teacher reads, pipeline does not convert":** some cell has coverage ≥ 50 %, but none passes. The next lever is the
     merge or the answer form, not reading.
  4. **NO-GO, "reading gap not closed by size or prompt":** every cell has coverage < 50 %. Z1 by a better reader ends at this
     design; report to the user.
  5. **UNDETERMINED** for a cell with fewer than 80 % of S read when its window ends; it resumes in a later window.
- **Predictions (from the literature, written before the data):**
  - the prompt effect on coverage (P1 − P0) is at least as large as the size effect (L − 8B) at each prompt;
  - 8-P0 lands near step 0b's 38 %;
  - T-FIRST-F has less harm than T-FIRST in every cell.

## 5. Compute (estimates, for the coordinator's resource check)
- **0.6B reference reads**, R3r and base on 400 questions (about 1,000 paragraphs each): the 3070 slot, with the vision server
  stopped and restored as in steps 0 and 0b, or the peer's 3060 as in R3m. Duration not measured on this host; about 1–2 h (an
  estimate). These come first, because S needs PREF.
- **8B cells**, 2 × about 500 reads: the 3070 slot. Step 0b measured 2.5 s per paragraph with P0; P1 is longer. About 1 h for both
  (an estimate).
- **L cells**, 2 × about 500 reads: the inference host, 1 request in flight, in a night window.
  - Estimate per read: B10's logs give a median of 22.8 generated tokens/s and 383 prompt tokens/s on this server; a step 0b read
    was 611 characters on average. That gives about 13 s with P0 and about 17 s with P1.
  - Total about 4–5 h (an estimate).
  - **Not during the vi-bench F3 reranker test** (01.12. 23:00 – 02.12. 06:00 UTC at the latest). The reranker runs on the same
    host, and F3 must see no added load. The coordinator places the L window.
- **Order:** fresh5 draw → 0.6B reads → PREF and S → 8B cells and L cells (independent of each other) → analysis.

## 6. Code (written after the resource check, self-tested before the freeze)
- `make_fresh5.py`: the draw of §1, with the exclusion files as arguments.
- `q1_read_teacher.py`:
  - add `--prompt P0|P1`, with P0 unchanged;
  - add an explicit no-proxy opener for the inference host's https endpoint, because urllib otherwise honours the environment
    proxy.
- `eval_step1.py`: eval_step0b.py extended to the four cells, the filter and the three fact classes.
- **Self-test, as in step 0b:** R3r's reads given as the "teacher" must reproduce PREF in T-FIRST, with coverage 0, plus a
  fake-server test of the client.

## 7. Limits (stated now)
- One draw of 400; S is about 200 questions; the extrapolation to 400 is an estimate.
- One quantisation per model. L's server is shared, and its outputs are not bit-identical across load (vi-bench B6).
- Wikipedia text is almost surely in both teachers' pretraining. The value-in-text filter and the "not stated" class make that
  visible; they do not remove it.
- Coverage measures what a teacher reads, not what a 0.6B student would learn from it.

## Addendum 1 (01.12.2026, after the coordinator's resource check, before any fresh5 data; it freezes the plan)
- **Resource check (coordinator, after 14ab42f4):**
  - **3070:** free now. The 0.6B reference reads run first, then the 8B cells. The vision server is stopped, then restored and
    probed, as in steps 0 and 0b. Hard end 01.12. 21:00 UTC.
  - **L cells:** tonight, after the vi-bench F3 test has reported STOP, until 02.12. 05:30 UTC, with 1 request in flight. If F3
    does not run, or ends after 01:00 UTC, L is skipped tonight. The next window is then 02.12. 23:00 – 03.12. 05:30 UTC, same rules.
- **L endpoint path:** `/qwen27b` on the inference host.
  - Model file Qwen3.8-Flash-Next UD-IQ4_XS; server-reported n_params 176,943,899,520; llama.cpp build b1-81ff0ca; 4 slots.
  - The path's alias says "27b", but the server reports 177B parameters.
  - Other users of that server: it is the server behind CentralStation's global LLM connector "Qwen 3.8" (triage, the sysadmin
    agent, ki_fragen, the field documentation and the weight layer). CentralStation's funnel analysis moved to `/qwen35b` on
    01.12. The server also serves the VI server's classification and pair generation (data.qa version model "qwen27b") and
    vi-bench's B10 reader.
  - So every L request first reads the server's `/slots`. It is sent only when no slot is processing; otherwise it waits 5 s and
    checks again, so it never queues behind production. Every check is logged (checksL.jsonl). `/props` is recorded at the start
    and the end of each L cell.
- **Prompt-size bound:** 24,000 characters of message text per read. With P1 on fresh4's 1,000 gold paragraphs: median 6,140,
  maximum 9,934 characters. A longer read is not sent and is counted as skipped.
- **Code, as written and self-tested before the freeze:**
  - `q1_read_teacher1.py` is a new file, so step 0b's frozen q1_read_teacher.py stays unchanged. It adds `--prompt P0|P1`,
    `--max-prompt-chars`, `--slots-url` and `--check-log`, and uses a no-proxy opener. P1 changes only the system message: P0's
    system message, plus one guideline line per relation (GUIDE, 34 lines), plus the four reading rules.
  - `eval_step1.py` has three subcommands: `pref`, `cell`, `decide`.
  - `make_fresh5.py`.
  - `z1_slot_1.sh` has two modes: `small` (the 0.6B reads) and `teacher8` (the P1 smoke test on 2 TRAIN paragraphs, then cells
    8-P0 and 8-P1). They are separate launches, because S needs PREF scored on this workstation in between.
  - The 0.6B reads use q1_read_v2.py unchanged (sha256 5c6e9c6d…, the reader of R3m) with the R3r adapter on the 3070 host
    (adapter_model.safetensors f94be8b9…, equal to the R3m kit's hash).
- **Scorer runtime:**
  - The examiner artifact's p3_division/z1/CODE/scorer, copied, with `q1data/dev.json` and `ids/` added.
  - Hashes: official_score.py 7f9170e9…, dev.json 48b9bdc6…, ids/dev.json 21b0a6ff…, id_aliases.json f08ffcb6…, the same as the
    November runtime.
- **Self-tests (01.12.2026, before the freeze; all pass):**
  1. `eval_step1.py pref` on fresh4's R3m reads reproduces PREF 302/400 = 75.5 %. per_PREF.jsonl is identical to
     r3m/fresh4/per_PREF.jsonl.
  2. `cell` with step 0's groups and step 0b's teacher reads reproduces step 0b: coverage 16/42, T-FIRST gain 29 and kept 95,
     T-ALONE gain 31 and kept 85.
  3. `cell` with R3r's reads as the teacher gives coverage 0/42 and T-FIRST and T-FIRST-F 0 gain and 100 kept, that is PREF.
  4. A fake-server test of q1_read_teacher1.py, with a dead proxy in the environment:
     - P0 messages are byte-identical to step 0b's q1_read_teacher.messages();
     - P1 differs only in the system message;
     - no max_tokens or n_predict, temperature 0, thinking off;
     - a request is sent only after a free `/slots` check: 24 checks, 8 busy, 16 requests;
     - the size bound skips all reads at 100 characters and sends none.
- **Disclosed: seen before the freeze, on spent fresh4 only.** Self-test 2 also computed the new T-FIRST-F merge on step 0b's 8B
  P0 reads: gain 27, kept 97, harm 3/100, estimated EM 79.98 %.
  - So the filtered merge of an 8B P0 teacher sits at the 80 % line on development data.
  - The thresholds (coverage 50 %, EM 80 %, harm 3/100) and the merge definitions were committed in 14ab42f4 before this was
    computed. Nothing in the plan changes because of it. It does make the predicted harm advantage of T-FIRST-F plausible: 3 vs 5
    on fresh4.
- **P1 smoke test:** 2 TRAIN paragraphs (2Wiki train `_id` 000236840bdc11eba7f7acde48001122: "The Leading Man", "John Duigan";
  the first compositional train question by `_id` with two supporting titles). It runs on the 8B at the start of the `teacher8`
  slot. Only the counts are logged, and nothing in P1 changes because of it. If P1 produces no facts at all, the P1 cells stop by
  amendment.
