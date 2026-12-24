# Z18 step 3 RESULT (Z18COT): the fallback does not beat a same-size chain-of-thought model on ProverQA medium — H-C FALSIFIED

Status: **counted; recounted by the coordinator on 2026-12-22, finished at 10:06:45Z (`date -u`).**
- The coordinator used its own code: `cot_recount.py`, sha 643b87d8….
  - Its parser was written from the PREREG_Z18COT §5 text. It does not import `z18cot_score.parse`.
  - On 12 synthetic edge cases it equals the frozen parser.
  - It has its own exact McNemar test and its own pin checks.
  - It reused only the frozen fallback rebuild (the Z18FB functions), as in the Z18FB §9 recount.
  - It printed no model text.
- The recount covers:
  - the gate and every pin;
  - row, key and runaway counts, and the out-of-memory classes;
  - the fallback rebuild;
  - every correct count, discordant pair and p value in §2 and §3;
  - the parse-rule counts;
  - the predicted-label counts of C-greedy on medium and hard;
  - the per-label recall in §3, medium and hard;
  - the out-of-memory range 38,160–38,309 over all 30 runaway rows (5 + 1 + 1 + 2 + 21);
  - the constant answers;
  - the R1.7 references;
  - the arithmetic 28,722 s, 52,711 s = 14.6 h, 183/448 = 40.8 %, 272/500 = 54.4 %.

**My count only, not recounted** (all descriptive):
- C against the constant answers as McNemar tests;
- the comparison with the expectations (§4);
- the cost figures (§5).

**One correction from the recount, applied here.** PREREG_Z18COT §6 specifies the comparison C against R1.7 as an **exact
two-sided** McNemar test. My report to the coordinator gave the one-sided values. §3 now reports the two-sided values. Only
H-C itself uses the one-sided test (§6).

Prereg: `PREREG_Z18COT.md`, frozen in 1fc351dc, sha256 4e3eae2d…. Code and build hashes: `KIT_Z18COT.sha256`.
Scorer: `z18cot_score.py`, sha256 737a983148403cf2c27d5a6803189aa760d1b9df77e708c4b6d42aa3565c0130. Its only commit is 1fc351dc.

## 0. Three disclosures (named in advance with the coordinator)

1. **The slot driver was written after the freeze.**
   - `z18cot_slot.py`: sha256 bbcfb9e7114e96824bd3642b723e61813a9eec96c0955a554962845f33edeac5, commit 96482410, with 3 tests.
   - It is infrastructure only:
     - it runs the frozen order of §8;
     - it writes `.done` markers;
     - it logs per-step statistics and the HARD_END rule.
   - It builds on `z18inv_slot.Slot` (sha256 464dc89e…). It changes no inference, scoring or gate code.
   - The coordinator accepted it before the slot.
2. **meta.json logs the generation config before transformers merges in the model's defaults.**
   - The image runs transformers 5.23.0 (meta `versions`, out/host.json). The coordinator checked the merge path against the
     5.24.0 source.
   - `_prepare_generation_config` fills only fields that are `None` from the model's `generation_config.json`.
   - So for C-greedy (`do_sample=False`), temperature 0.6, top_p 0.95 and top_k 20 are filled in.
   - They are inactive: the sampling warpers are applied only when `do_sample` is true, and otherwise generation takes the argmax.
   - The warning "generation flags are not valid and may be ignored: ['temperature', 'top_p', 'top_k']" in every greedy log is this
     effect.
   - C-sampled sets all four of its sampling values itself (0.7 / 0.8 / 20 / 0.0), so nothing is filled in there.
3. **The model revision is pinned only by the cache.**
   - meta `base_revision` is `None`.
   - The run loaded Qwen/Qwen3-1.7B offline (`HF_HUB_OFFLINE=1`) from a cache that holds the single snapshot 70d244cc….
   - The prereg's card quotes (§4) are from that commit, 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e.

## 1. The slot

- **Where:** the RTX 3070, in the pinned Z18 image: torch 2.7.1+cu128, transformers 5.23.0, Python 3.11.13 (out/host.json).
- **Settings:** bfloat16, batch 8, context 40,960. There was no token cap: generation stopped at EOS or ran out of memory.
- **Start:** 2026-12-21T09:59:47Z. HARD_END was start + 24 h, 2026-12-22T09:59:47Z.
- **Order and state:**

  | step | state | rows | runaways (out-of-memory at batch 1) | infra | seconds |
  |---|---|---|---|---|---|
  | lstar (3 repeats) | complete | — | 3 / 3 OOM at 38,497 tokens | — | — |
  | C-greedy medium | complete | 500 | 5 | 0 | 13,895 |
  | C-s1 medium | complete | 500 | 1 | 0 | 3,708 |
  | C-s2 medium | complete | 500 | 1 | 0 | 4,502 |
  | C-s3 medium | complete | 500 | 2 | 0 | 6,617 |
  | C-greedy hard | **PARTIAL**, stopped by the HARD_END timeout | 448 | 21 | 0 | 54,046 |
  | C-s1 / s2 / s3 hard | **not run** | — | — | — | — |

- **L\* = 38,497 tokens**, so the infra threshold 0.9 · L\* is 34,647.3.
  - Every out-of-memory row ended at 38,160–38,309 tokens, above the threshold.
  - So 0 infra items in every run.
- **The slot log ends with:**
  - "09:59:47Z cot_greedy_hard exit=timeout seconds=54046";
  - "STOP after failed step cot_greedy_hard".
  - The hard greedy meta has no finished field, because the step was stopped before its last write.
- **Hard greedy:** 448 unique keys, 0 extra. The 52 missing items were **not run**; they are not failures. Its runaway rate is
  21 of 448 rows (4.7 %).
- **Hashes:**
  - Every output, log and host-side code file is in `OUT_Z18COT_slot1.sha256` (29 lines, sha256 6fa6426b…) in the data directory.
  - The coordinator hashed the GPU host's files itself and unsealed at 10:04:20Z.
  - The host's `z18cot_infer.py` equals the kit, d4dd4ff0….

## 2. Gate (§7) and H-C (§6)

**Gate: TESTABLE**, reasons none.
- The lstar preflight is present.
- The four medium C files are complete: 500 rows each, 0 missing keys.
- Infra items: 0 / 0 / 0 / 0. Long runaways: 5 / 1 / 1 / 2.
- All 8 pins are true:
  - R1.7 s1 / s2 / s3;
  - Z18FB `inv_W_s2.jsonl`, `w_s2_medium.jsonl` and `v_items_medium.jsonl`;
  - the templates.
- The rebuilt fallback is 272 (seed 2), with the baseline's deciding seed 2.

**H-C: FALSIFIED** (row 2: fallback ≤ median C-sampled on the point estimate). n = 500; exact one-sided McNemar test, fallback better:

| comparison | fallback | C | fallback-only : C-only | p (one-sided) |
|---|---|---|---|---|
| fallback vs C-greedy | 272 | 270 | 136 : 134 | 0.476 |
| fallback vs C-sampled median (seed 3) | 272 | **274** | 130 : 132 | 0.573 |

- The sampled runs score 268 / 278 / 274, so the median is seed 3 (274).
- **What FALSIFIED says, and what it does not:**
  - Our route does not beat a same-size model that reasons in words, under either decoding.
  - It does **not** say that chain of thought is better, and it does not show the two equal. **No difference was detected:**
    two-sided p is 0.95 in both comparisons. This is not an equivalence test. With n = 500 and about 265 discordant pairs it cannot
    rule out a difference of a few points either way. About 130 items each go one way or the other.

## 3. Descriptive (reported, never gating)

**C per run, medium** (n = 500, gold True 147 / False 154 / Uncertain 199):

| run | correct | runaways | unparsed | parse rules json / answer_key | recall True | recall False | recall Uncertain |
|---|---|---|---|---|---|---|---|
| greedy | 270 | 5 | 0 | 491 / 4 | 107/147 | 88/154 | 75/199 |
| s1 | 268 | 1 | 0 | 497 / 2 | 96/147 | 91/154 | 81/199 |
| s2 | 278 | 1 | 0 | 497 / 2 | 106/147 | 91/154 | 81/199 |
| s3 | 274 | 2 | 0 | 495 / 3 | 103/147 | 87/154 | 84/199 |

- Every runaway counts as not correct. Its predicted label is "none".
- C-greedy predicts False 147, True 245, Uncertain 103, none 5.
- The third parse rule (option phrase) was never needed.

**C against R1.7** (exact **two-sided** McNemar test, as §6 specifies; recounted). This answers "was R1.7 a fair comparator":

| level | C run | C | R1.7 (deciding) | C-only : R1.7-only | p (two-sided) |
|---|---|---|---|---|---|
| medium | greedy | 270 | 195 (s2) | 192 : 117 | 2.35·10⁻⁵ |
| medium | sampled median (s3) | 274 | 195 (s2) | 189 : 110 | 5.74·10⁻⁶ |
| hard, PARTIAL | greedy | 183 | 156 (s3) | 141 : 114 | 0.103 |

- On medium, C beats R1.7 clearly under both decodings. **R1.7 was not a fair comparator.** Z18FB's SUPPORTED was a verdict
  against a weak comparator, as RESULT_Z18FB §9 had already shown with the constant answer.
- **The hard row is descriptive and partial.**
  - n = 500, with the 52 items that were not run counted as not correct.
  - p = 0.103 is not significant and is not read as "near significant".
  - No hard sampled run exists, and nothing is extrapolated to them.

**C against the constant answers** (recounted counts; the McNemar values are my count):
- Medium: "Uncertain" scores 199. Every C run is above it: 268–278, two-sided p 1.0·10⁻⁵ to 9.3·10⁻⁵.
- Hard (C-greedy, partial, 183):
  - "False" scores 183, equal;
  - "Uncertain" scores 174, two-sided p 0.62.
  - All 183 correct answers come from the 448 rows that ran.
  - Recall is over the 500 gold labels, so not-run items count as misses: True 67/143, False 70/183, Uncertain 46/174.
  - C-greedy hard predicts False 127, True 212, Uncertain 88, none 73 (= 21 runaways + 52 not run).
  - Parse rules: json 425, answer_key 2.

**C against W alone on hard:** totals only, as §6 says. W scores 135 on its deciding seed (RESULT_Z18V §1); C-greedy scores 183,
partial. There is no paired test.

**C against the published ProverQA Table 2 row** (Llama3.1-8B, 2-shot chain of thought; same prompt, other model):
- Medium: 46.60 % [Qi et al., Table 2]. C scores 53.6–55.6 %.
- Hard: 33.60 %. C-greedy scores 36.6 % over 500, counting the 52 not-run items as not correct, or 40.8 % over the 448 that ran.
  Neither hard figure is a complete run.

## 4. Against the expectations of PREREG_Z18COT §6 (written before data; my count)

- **C at 35–50 % on medium (175–250 of 500), in both decodings:** did not hold. C scored 268–278 (53.6–55.6 %), above the range.
- **H-C SUPPORTED or NOT SHOWN:** did not hold. It is FALSIFIED.
- **Runaway rate under 5 % for C-sampled, possibly higher for C-greedy:** held. Sampled 0.2–0.4 %, greedy 1.0 % on medium. Hard
  greedy was 4.7 % of the rows that ran.
- **Cost of about 4–10 h** (Schätzung): did not hold. Medium alone took 8.0 h of generation. Hard greedy used the remaining
  15.0 h and was still incomplete.

## 5. Cost (my count)

- Generation seconds: medium 28,722 (7.98 h); hard greedy 54,046 (15.0 h) for 448 rows.
- **Runaways dominate the cost.**
  - A runaway is an item that only ends at the out-of-memory point.
  - Its batch fails at batch 8, then at 4 and 2, and the item finally fails at batch 1. Typical log seconds per failed attempt:
    about 125 / 290 / 720–770 / 1,165.
  - The seconds of all failed attempts, summed from the per-run logs:
    - hard greedy: 99 attempts, 52,711 s, which is 97.5 % of its 54,046 s;
    - medium: 25 / 9 / 11 / 16 attempts, 13,403 / 3,227 / 4,012 / 6,109 s.
    The finished batches' own work is redone after each split, so this is time spent in failing attempts, not time saved without
    them.
- **A later slot with C needs a time budget per run**, from a HARD_END and the order of runs, with partial runs reported as here.
  The project rule forbids a token cap.

## 6. What it changes

- **At 1.7B on ProverQA medium, the neurosymbolic route does not beat plain chain of thought.**
  - The route: V writes the vocabulary, W reads each sentence into logic, the solver decides, and R1.7 takes over on an
    inconsistent theory.
  - Fallback 272. C ranges 268–278 over four runs.
  - No difference was detected (two-sided p 0.95 in both comparisons). This is not an equivalence test.
  - The route's measured value at this size is no longer "beats the baseline" but "**does not beat a same-size
    chain-of-thought model**". That is the case PREREG_Z18COT §1 named: "the Z18 route's value at 1.7B is in doubt."
- **The comparator question is answered.** R1.7 is clearly below C (two-sided p ≤ 2.35·10⁻⁵). The Z18FB verdict is kept, labelled
  as against a weak comparator.
- **Research after the result** (2026-12-22, for the next step only; nothing here changes this verdict):
  - Canoğlu and Qara (arXiv 2611.10319 v1, Sec. 5) report the same pattern for hosted models on the ProverQA hard split, verbatim:
    "The raw proof-tree verdict is barely better than CoT (Figure 2); validation and gated repair supply most of the gain".
  - Their gate (Sec. 3.4) keeps a decisive True/False verdict and lets the prover act only on Uncertain.
  - No model sizes are given there, and no 1–2B models are tested.
  - Two comparators, to be tested on fresh items F only and never computed on D, were accepted for the item-3 draft:
    - (a) W where its theory is consistent, else C;
    - (b) C's True/False kept, with W or R1.7 only replacing C's Uncertain or runaway answers.
  - The coordinator's conditions:
    - sources read in full;
    - the post-hoc origin disclosed (proposed after this result on D);
    - one primary hypothesis;
    - a HARD_END and a partial-run rule;
    - the GPU only after a checked freeze.

## 7. Bounds

- One model (Qwen3-1.7B, thinking off), one prompt (ProverGen CoT, 2-shot templates pinned by hash), one fixed parser, n = 500
  per level.
- **H-C is about medium only.** Hard is partial (448 of 500, greedy only) and descriptive.
- The fallback is one frozen seed (s2, 272). The other fallback seeds (283, 263; RESULT_Z18FB) lie inside or near C's range; they
  are not tested here.
- Items D had been used before:
  - the route's routing rule was chosen on hard;
  - medium is the Z18FB test set.
  C was run only on them, by §2's decision. A fresh-item test is item 3.
