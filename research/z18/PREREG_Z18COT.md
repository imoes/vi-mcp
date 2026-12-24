# Z18 step 3 PREREG (Z18COT): a same-size chain-of-thought comparator on ProverQA medium and hard

Status: **FREEZE CANDIDATE for the coordinator's check** (written 2026-12-21). Nothing runs on the GPU before the coordinator has
checked this frozen version and booked a slot. The code and build hashes are in `KIT_Z18COT.sha256`, committed with this file.

**Decisions by the coordinator.** All were taken on 2026-12-21 before 09:51:14Z; that bound is the coordinator's own `date -u`
correction.
- §2: items D.
- §3: comparator only.
- §4: both decodings. H-C must hold against each.

## 1. Why

- **Z18FB found a SUPPORTED verdict against a comparator that is below a constant answer.** RESULT_Z18FB §8–§9 records:
  - the frozen comparator R1.7 scores 195 of 500 on medium;
  - answering "Uncertain" to every item scores 199;
  - R1.7 answers Uncertain on 93–95 % of items.
- **The published small-model numbers on medium are above both** (RESEARCH_Z18FB §0–§1, primary text re-read):
  - Mistral-7B with chain of thought: 51.0 (ProverQA Table 2, 2-shot);
  - Phi-3.5-mini as an NL→FOL translator: 57.9 (LogicPO Table 10).
- **Question:** does a same-size model that reasons in words, Qwen3-1.7B with chain of thought, beat our neurosymbolic route on the
  same items? In our route, a model reads each sentence into logic and a solver decides.
- **Use of the answer:**
  - If chain of thought wins, R1.7 was not a fair comparator, and the Z18 route's value at 1.7B is in doubt.
  - If our route wins, the Z18FB result gains a fair comparator.

## 2. Items — DECIDED: D

- **The items are ProverQA dev medium and hard, 500 each.**
  - The source files are pinned in `z18_data.PINS`.
  - Every item has the same options: "A) True", "B) False", "C) Uncertain". This was counted by code: 500 of 500 per level.
  - The gold labels read from the source must equal the Z18 gold files `gold_medium` / `gold_proverh`. `z18cot_data.py` stops
    otherwise. Measured on the real build: equal, 500 of 500 per level.
- **They are fresh for C only.** No chain-of-thought output of any Qwen model exists on these items.
- **The route side's totals are already known.** On medium, the Z18FB fallback s2 scores 272 of 500, and R1.7 scores
  193 / 195 / 199. On hard, R1.7 scores 156 / 163 / 156, and W alone scores 135 on its deciding seed (RESULT_Z18V §1).
  - So H-C tests a frozen route against a new arm. It is not a fresh test of the route.
- **F stays reserved for item 3**, the fallback target. F is a seeded sample of `provergen-5000.json`, excluded from all Z18
  training (PREREG_Z18.md §4). Item 3 needs fresh items, because every fallback on dev items can be computed from existing outputs.

## 3. The arm's role — DECIDED: comparator only

- **C is Qwen3-1.7B as released**: `Qwen/Qwen3-1.7B`, the base of every Z18 adapter, with no adapter. It writes its chain of thought
  in the answer, with thinking off.
- **C is compared with:**
  - the Z18FB fallback on medium (H-C, primary);
  - R1.7, the constant answers and the published row (descriptive, §6).
- C is **not** a fallback target here. Routing to C belongs to item 3, with its own prereg on fresh items.
- **Rule against reuse.** C's outputs from this study are never used to choose, tune or select a rule, a threshold or a target for
  item 3. Item 3 is preregistered on fresh items (F) and is judged only on them.

## 4. Decoding — DECIDED: both

**What the model card says.** Source: https://huggingface.co/Qwen/Qwen3-1.7B, repo commit 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e
(lastModified 2025-07-26), fetched 2026-12-21T09:49:32Z. README.md sha256
257e52c419dac2258852643f18af6c974f21f8c6c1b6f371b6cca6201cf29091; generation_config.json sha256 2325da0f15bb848e018c5ae071b7943332e9f871d6b60e2ed22ca97d4cb993d2. Verbatim:
- Line 132 and line 275, thinking mode: "use `Temperature=0.6`, `TopP=0.95`, `TopK=20`, and `MinP=0` … **DO NOT use greedy decoding**,
  as it can lead to performance degradation and endless repetitions."
- Line 151 and line 276, non-thinking mode: "For non-thinking mode (`enable_thinking=False`), we suggest using `Temperature=0.7`,
  `TopP=0.8`, `TopK=20`, and `MinP=0`."
- Line 277: "For supported frameworks, you can adjust the `presence_penalty` parameter between 0 and 2 to reduce endless repetitions.
  However, using a higher value may occasionally result in language mixing and a slight decrease in model performance."
- Line 279: "We recommend using an output length of 32,768 tokens for most queries."
- generation_config.json: `do_sample` true, temperature 0.6, top_p 0.95, top_k 20. These are the thinking-mode settings.

The greedy warning is scoped to thinking mode, and we use non-thinking mode. But the card's own non-thinking setting is sampled, so a
greedy-only primary could understate C, and that bias would favour H-C. So both decodings run, and H-C must hold against each.

| arm | settings | runs | deciding run |
|---|---|---|---|
| **C-greedy** | `do_sample=False` set explicitly; temperature, top_p, top_k, min_p unset | 1 | the run |
| **C-sampled** | `do_sample=True`, temperature 0.7, top_p 0.8, top_k 20, min_p 0.0 | seeds 1, 2, 3 (`transformers.set_seed`) | the median seed, by `z18_score.median_seed` |

- **Shared settings:**
  - batch 8 (RESULT_Z18V §5 measured that greedy output depends on the batch size);
  - bf16, thinking off;
  - no presence or repetition penalty;
  - the generation config is built fresh, not taken from the model's `generation_config.json`.
- **The effective generation config of every run is logged** in `OUT.jsonl.meta.json`. This includes `do_sample` and the ignored model
  defaults.
- **Order:** by prompt length, then by id as a string. A resumed sampled run is marked `resumed` in its meta file.

The fetched copies are not in the repository; the hashes above identify them.

## 5. Prompt and parser

- **Prompt source:** the ProverGen repository, commit 1d8abd227912cee0b24819eb373ceba80979cb49 (2025-06-11).
  - The prompt is built as in `evaluation.py` `Evaluator.create_prompt` and the CoT branch of `evaluate`.
  - Templates come from `logic_data/icl_examples/ProverGen.json`, pinned in `z18cot_data.TEMPLATE_PINS`:
    - `medium_CoT` 155481acd805fa1a560e2528bd9a2983c65a637f9015a715448539fba1d54cb3;
    - `hard_CoT` 620da489421eb9ef36010e60c2cfb2303f4e12b1865b8574c9664f031bb64b24.

    These are the 2-shot demonstrations of the official evaluation.
  - **No overlap with the dev items.** The number of dev items whose context occurs in the template was counted by code: 0 on
    medium, 0 on hard.
- **Messages:**
  - system: `Given a problem statement as contexts, the task is to answer a logical reasoning question. Your answer should be in JSON format with keys: reasoning, answer.`
  - user: the level's template with `context.strip()`, `question.strip()` and the stripped options joined by newlines.
  - The Qwen3 chat template is applied with `enable_thinking=False`.
- **No token cap** (standing user rule). The official script sets `max_new_tokens = 1024`; we set none. `max_length` is the model's
  context length.
- **Stopping and runaways.** Generation stops at EOS only, because the answer is multi-line JSON. A row without EOS is a runaway and
  counts as wrong. A batch-1 out-of-memory row is a runaway with `oom: true` and its lengths.
- **Parser** (`z18cot_score.parse`, frozen with tests). Code fences are removed first. Then the first rule that matches decides:
  1. `json`: the last JSON object in the text that loads and has an `answer` value starting with A, B or C (an optional "(" is
     allowed before the letter);
  2. `answer_key`: the last `"answer": "X` in the text, for JSON that does not load;
  3. `option_phrase`: the last `The correct option is: X`;
  4. otherwise `unparsed`, which counts as wrong.

  The letter maps A → True, B → False, C → Uncertain.
- **Difference from the official scorer.** `ProverGen/result/metrics.py` uses ad-hoc parsers per model family. Ours is one fixed rule
  set for every run. The per-rule counts are reported.

## 6. Hypothesis and verdict

- **H-C (primary, medium, n = 500):** the Z18FB fallback on its deciding seed beats C under both decodings.
  - The fallback is seed 2, 272 of 500, frozen. The scorer rebuilds it with the frozen functions.
  - It is tested against C-greedy and against the median C-sampled run, with an exact one-sided McNemar test each (fallback better),
    α = 0.05.

| row | condition | verdict |
|---|---|---|
| 1 | a §7 gate condition holds | NOT TESTABLE |
| 2 | fallback ≤ C-greedy **or** fallback ≤ median C-sampled, on the point estimate | FALSIFIED |
| 3 | fallback above both, but either p ≥ 0.05 | NOT SHOWN |
| 4 | otherwise | SUPPORTED |

- **Reported, never gating:**
  - **C against R1.7**, with an exact two-sided McNemar test:
    - medium: against R1.7's deciding run s2 (195);
    - hard: against R1.7's deciding run s3 (156).

    This answers "was R1.7 a fair comparator".
  - **C against the constant answers:** Uncertain on medium (199); Uncertain (174) and the majority class False (183) on hard.
  - **C's per-run details:** per-label recall, predicted-label counts, parse-rule counts, and runaway, unparsed and missing counts. The
    runaway rate is reported per run (coordinator).
  - **C against W alone on hard:** totals only (W 135 on its deciding seed, RESULT_Z18V §1). No paired test, because the W hard
    per-item list is not rebuilt here.
  - **C against the published ProverQA Table 2 row:** Llama3.1-8B, 2-shot chain of thought, 46.60 on medium and 33.60 on hard. Same
    prompt, other model.
- **Expectation** (Schätzung, before any data):
  - C at 35–50 % on medium (175–250 of 500), in both decodings;
  - H-C SUPPORTED or NOT SHOWN;
  - a runaway rate under 5 % for C-sampled and possibly higher for C-greedy.

  Why: Llama3.1-8B gets 46.6 under the same prompt and is larger. I have no Qwen3-1.7B ProverQA number.

## 7. Gate (the one list; NOT TESTABLE if, and only if, one holds)

1. The L\* preflight `lstar.json` is missing.
2. A medium C output (`cot_greedy_medium`, `cot_s1_medium`, `cot_s2_medium`, `cot_s3_medium`) is missing, or lacks a row for any of
   the 500 ids.
3. More than 5 medium items of one C run are touched by an `infra` out-of-memory row. An `oom` row counts as `infra` when its
   `oom_total_len` is below 0.9 · L\* (`z18v_gate_a1.oom_class`).
4. A frozen input differs from its pin:
   - the R1.7 outputs (`z18fb_score.BASELINE_PINS`);
   - `w_s2_medium.jsonl` and `inv_W_s2.jsonl` (OUT_Z18FB.sha256 lines 11 and 20);
   - `v_items_medium.jsonl` (KIT_Z18FB.sha256);
   - the template hashes in the build report.
5. The rebuilt fallback differs from its frozen value: seed 2 must give 272, with the R1.7 deciding seed 2.

The hard files are descriptive. If one is missing or partial, it is reported with its state and changes no verdict.

**Dry run before the freeze.** The scorer ran with an empty C out directory on 2026-12-21. Results:
- every frozen pin is true;
- the rebuilt fallback is 272, with the baseline deciding seed 2;
- R1.7 scores 193/195/199 on medium (deciding s2) and 156/163/156 on hard (deciding s3);
- the constants score 199 (medium Uncertain), 174 (hard Uncertain) and 183 (hard False);
- the gate is NOT TESTABLE only because the preflight and the four C files are missing.

No C output existed at that time.

## 8. Code, cost, process

- **Code:**
  - `z18cot_data.py` builds the items, CPU.
  - `z18cot_infer.py` runs the inference: modes `lstar` and `run`, with the out-of-memory loop of `z18v_infer_a1.py`.
  - `z18cot_score.py` holds the parser, gate, verdict and descriptive blocks.
  - `test_z18cot.py` has 42 tests, all passing. Every scorer test runs with string and with integer ids.
  - The hashes of the code and the build are in `KIT_Z18COT.sha256`.
- **Slot**, in this order, on the RTX 3070 in the pinned Z18 image:
  1. `lstar` with 3 repeats;
  2. medium: C-greedy, then s1, s2, s3 (the verdict files);
  3. hard: C-greedy, then s1, s2, s3.

  The slot's output hashes go to the coordinator before anything is scored.
- **Cost:** about 4–10 h (Schätzung). Each run has 500 prompts of up to about 2,000 tokens. A runaway can run to the context length,
  which dominates the time if there are many.
- **HARD_END:** slot start + 24 h. What is missing then is handled by §7 alone.
- **Process:**
  1. freeze;
  2. the coordinator's check;
  3. the slot;
  4. the hashes;
  5. unseal;
  6. gate, then score;
  7. the coordinator's recount;
  8. RESULT.

  No push without the user's yes.
