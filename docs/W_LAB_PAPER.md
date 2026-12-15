# Meaning from use in a tiny GPT — Wiktionary, natural sentences and Wikipedia pretraining (the W lab)

Working paper, branch `llm-from-scratch`, 22.11.2026. English. Step-by-step reproduction: `W_LAB_RUNBOOK.md` (not in the public repository). Research
diary with UTC times: `W_LAB_DIARY.md` (not in the public repository).
Sister strand (symbolic regression, division of labour): `docs/DIVISION_OF_LABOUR_PAPER.md` §2.7 and the research diary
`docs/SYMBOLIC_REGRESSION.md`, both on branch `symbolic-regression` of the `vi-mcp-sr` worktree.

**Evidence levels.** A = own measurement, reproducible from the named files; B = read in the cited source; H = hypothesis.
Every number names its pre-registration, commit and result file. Paths are relative to `experiments/llm_from_scratch/` unless they
start with `docs/`. Commit times are UTC (the repository's local clock is UTC+1).

## Summary

A decoder-only GPT with 8.8 M parameters learns what a word means from example sentences. In the hard arm, every occurrence of the
word is replaced by a meaningless placeholder token. On 2,000 held-out words whose definitions it never saw, it picks the correct
dictionary gloss from four options in 43.8 % of cases at three sentences; chance is 25 %. The result holds in all 10 seeds, and more
sentences help (A).

The ability carries over, weaker, to natural Wikipedia sentences: 37.9 % on 229 single-sense words (A). On internal IT documentation
it is at chance (27.9 %, descriptive, A).

The same model pretrained on 130 M Wikipedia tokens works as a language model (perplexity 21 against a unigram bar of 1,091). After
that pretraining it learns meaning from use 1.4 points better (45.3 % vs 43.8 %, 10/10 seed pairs) (A). Pretraining alone, without
any gloss training, already recognises glosses above chance (37.6 %, A). Free generation of a definition is much weaker than
choosing one (A, hand examples §7).

**The symbol model WG (§13).** A second model is trained on meaning symbols: 2,000 grounding symbols, and every other noun sense
as a rule over them in clingo syntax. On unseen senses it picks the correct rule from four at 45.3 % in English and 34.5 % in German;
chance is 25 %. All three pre-registered tests hold in 10/10 seeds (A). Shuffling the symbols at test time drops it to chance, so
the symbols are used. Without any sentence the options alone give only 26–28 % (exploratory, A).

What WG does not show:
- that symbols beat words: in English, the same model with words instead of symbols is equal within the seed spread (44.6 %, A); German favours symbols
  only descriptively;
- that the rules are learned well: 50 % on trained senses;
- that the model can write rules: the head is right in 14 % of cases, against 10 % for a constant answer (A).

**WG2 (§14): 4,000 symbols and German inflected forms.**
- The WG result replicates at twice the inventory: 45.6 % English and 35.4 % German, with 10/10 seeds in all three replication tests
  (A).
- Rendering German inflected forms (Häuser, kleinen) as their lemma's symbol gives +0.85 points in German. **H-WG2-4 is not confirmed**
  as registered (p 0.051). A post-hoc exact-tie correction gives 0.039. WG2-X (§15) attributes the difference to the test rendering,
  not to S4i's training. Z9 stays met through the replication tests H-WG2-1..3 and WG's H-WG1..3.
- On the 32 test items whose input is the same in both arms, the gain is absent. So it is not separated from the richer test
  rendering (A).

**WG2-X (§15): where the German gain of WG2 comes from.** Both WG2 models scored on both test renderings, no training,
pre-registered.
- The symbols in the test sentences carry the gain. Each model gains about 0.8 points when the inflected forms in its test
  sentences are shown as symbols, including the model that never saw them as symbols in training (R: 9/10 seeds, p 0.0049, A).
- S4i's training adds nothing measurable once the input is the same (T: +0.1 points, 4 of 9 seeds, p 0.44, A).
- Neither model loses on the other's rendering (M: p 0.67, A).

**WG3 (§16): teacher sentences for trained German senses — ended without a run.** Design frozen 24.11.2026; gate passed (47/50
teacher sentences correct, A). Under production load and swap on the shared teacher host, generation reached 1,493 of the 2,000
records the design required. The user ended WG3 on 25.11.2026 before any merge or run (supplement 5). Nothing was tested; this is not
a negative result.

**Use (§17, 04.12.2026).** WG is a learnability result, not a component. What is usable now is the Wiktionary lexicon, not the
trained models. The one proposed use is lexicon suggestions for English memory searches without a relevant hit, as an offline test
only. The user approved counting such searches first. The count found 18 in about 19.6 days of search log (fixed rule: stop below
100), so use (a) is not pursued (§17).

## 1 Question and design history

The W lab asks whether a tiny model learns a word's meaning from its **use** (the sentences around it) or only from its **name**
(the word form). Earlier evidence in this repository suggests names act as retrieval keys in tiny models; see the H13 strand and
§8 for g3.

The user set the scope on 20–21.11.2026: Wiktionary as reference, English with German as replication, word meaning only. On
21.11.2026 ~17:55 UTC the user added: test the W1 model on Wikipedia and on the internal knowledge base, and test whether the model
can be trained on Wikipedia at all.

Order of events, all pre-registered before the data they concern:

| step | commit | file |
|---|---|---|
| design W0/W1 | 47fafa0 (16:10 UTC 21.11.) | `wikt/PREREG_W0_W1.md` |
| erratum 1 (design time) | a8d10d5 | same |
| S0 bridge + split, supplement 2 | 615183e | same; `results/wikt/DATA_SHA256SUMS`, `s0_counts.json` |
| build, tokenizer, trainer; supplements 3 + 4 (steps fixed from a smoke run) | c59d4dc | same; `results/wikt/RUN_SHA256SUMS` |
| W0 done, gate G0 | e75d642 | `results/wikt/w0_summary.json` |
| erratum 2 (supplement times were estimates) | dba3427 | `wikt/PREREG_W0_W1.md` |
| design W1x/W2 (before any data step) | 7aa8e80 | `wikt/PREREG_W1X_W2.md` |
| W1x/W2 code | 75cb3a0 | `wikt/wiki_build.py`, `wiki_pretrain.py`, `w1x_score.py` |
| mono-flag fix, supplement 1 | e7e31d9, e937769 | `results/w2/BUILD_SHA256SUMS` |
| internal knowledge-base sentences, supplement 2 | 7f830e8, 3ab40b8 | `wikt/w1x_<kb>.py` |
| W1 EN results | 501aa1e | `results/wikt/W1_RESULTS.md`, `w1_en_analysis.json` |
| W1x Wikipedia | 257498d | `results/w2/w1x_wikipedia_analysis.json` |
| W1x internal KB | 25d35ea | `results/w2/w1x_internal_kb_summary.json` |
| W1 DE replication | b77a8ca | `results/wikt/w1_de_analysis.json` |
| W2 pretraining | 002ad5e | `results/w2/w2_pretrain_summary.json` |
| W2 analysis script, results | 83790b7, 757b446 | `results/w2/W2_RESULTS.md`, `w2_analysis.json` |
| W2 models on Wikipedia sentences | 9203788 | `results/w2/w1x_wikipedia_w2_analysis.json` |
| hand-test tool | 7b0933f | `wikt/ask.py` |
| WG design, supplements 1–3 (gate failed once, passed after the one revision) | 3459134, d6fe8e8, b2799a5, acffe19 | `wikt/PREREG_WG.md` |
| WG analysis script | a1439ea | `wikt/analyze_wg.py` |
| WG results, generation correction | da839e7 | `results/wg/WG_RESULTS.md`, `wg_analysis.json` |

## 2 Data

- **English:** wiktextract raw dump of the English Wiktionary (kaikki.org, dump 2026-10-01), sha256 `5ff2c072…` (B for the source
  [Yl22]; A for the hash in `results/wikt/DATA_SHA256SUMS`).
- **German:** wiktextract extraction of the German Wiktionary (dewiktionary dump 2026-11-01), file `de-extract.jsonl.gz`,
  310,139,416 bytes, sha256 `39ea5598…`.
- **Filters:** senses with a gloss, without `form_of`/`alt_of`; proper nouns dropped. Gloss = `glosses[0]`. Example spans =
  `bold_text_offsets`.
- **Counts (A, `s0_counts.json`):** English senses 865,724; German 221,789.
- **Licence:** CC BY-SA / GFDL. Raw and built data never go into a public repository; only scripts, counts and hashes do.

**S0, one symbol per meaning (descriptive).** A German sense gets the symbol of an English sense only when both sides name each
other in their translation tables and the English label matches the sense's gloss (token overlap ≥ 0.5; a tie is "ambiguous" and
not linked).
- Result (A, PREREG_W0_W1 supplement 2): 27,171 of 221,789 German senses linked (12.3 %); English senses with ≥ 1 German link
  21,398 (2.5 %).
- Hand check of 50 random links, judged by the agent, not by a human: 43 correct, 5 partial, 2 wrong. Precision is 86 % strict,
  96 % lenient.

**The S0 symbols are never training tokens.** They serve only the split: a meaning held out in one language is held out in the
other.

**Split by lemma** (case-folded, all senses together), seed `random.Random("wikt-split-2026-11-21")`. 10 % of lemmas are never
trained: English 61,442 of 614,417, German 16,506 of 165,056 (A).

**Built sets** (`wikt/build.py`, supplement 3):
- A usable example has ≤ 300 characters and a known headword position.
- Distractors are 3 glosses of other lemmas with the same language, part of speech and split class.
- 2,000 items per evaluation set; W1 held-out items have ≥ 3 usable examples.
- Hashes are in `results/wikt/RUN_SHA256SUMS`.

## 3 Model, tokenizer, training, scoring

- **Model:** `h13/gpt.py` (sha `76e53aaa…`), pre-LN decoder, RoPE, d 256, 6 layers, 8 heads, context 512, **8,835,072 parameters**
  (A, `w0_summary.json`).
- **Tokenizer:** byte-level BPE, 8,000 types, `tokenizers` 0.23.3, trained on the training text of both languages. Special tokens
  ids 0–103: `<pad> <bos> <eos> <unk> <s0>…<s99>`. Training it twice gives the same hash (A); `tokenizer.json` sha `12da8348…`.
- **Optimiser:** AdamW lr 1e-3, weight decay 0.01, warm-up 5 %, cosine schedule, clip 1.0, batch 64, bf16 autocast, torch
  2.8.0+cu128, one RTX 4080 SUPER (RunPod community cloud).
- **Loss:** next-token loss over the whole sequence.

**Sequences** (`wikt/train.py`, sha `6a733dc3…` for all W1 runs):
- **W0:** `<bos> word (pos): gloss <eos>`.
- **W1:** `<bos> s1 \n … sk \n means: gloss <eos>`, where k is drawn uniformly from 1..min(3, n) each time a sense is drawn.
  - **Arm N:** the sentences unchanged.
  - **Arm A:** in each sentence every span of the headword becomes one placeholder `<sK>`, with K drawn per sentence without
    repetition inside the item. The same 100 placeholders are reused by every word, so a placeholder carries no meaning of its own;
    the meaning must come from the context.

**Score.** For each of the 4 options, the mean token log-probability of ` option` after the context; the highest wins. Chance is
25 %. At evaluation, arm A draws its placeholders with `random.Random("w1-eval-" + id)`, the same for every seed. An untrained
model scores 23.1–26.9 % on every set (A, supplement 4).

**Steps,** fixed from a 200-step smoke run before any real run (supplement 4): W0 EN 120,000, W0 DE 30,000; W1 EN 43,000 per run,
W1 DE 26,500.

**Tests.** The unit is the seed. Exact one-sided Wilcoxon signed-rank over all 2^n sign patterns (`wikt/analyze_w1.py`, standard
library). With 10 seeds the smallest p is 1/1024 = 0.00098.

## 4 W0 — dictionary lookup (gate)

Trained senses / held-out lemmas (A, `results/wikt/w0_summary.json`, commit e75d642):
- **EN:** 77.1 % / 65.2 % at 120,000 steps.
- **DE:** 81.2 % / 53.4 % at 30,000 steps.

Gate G0 (EN trained ≥ 60 %) passed. Part of the held-out score comes from the word form (stem cue), because derived words share
stems with trained ones.

## 5 W1 — meaning from use (confirmatory)

Held-out lemmas, mean over 10 seeds (min–max), % (A, `results/wikt/W1_RESULTS.md`, `w1_en_analysis.json`, commit 501aa1e):

| arm | k = 1 | k = 2 | k = 3 |
|---|---|---|---|
| A (placeholder) | 40.63 (39.65–42.60) | 42.87 (41.55–43.80) | **43.84** (43.10–44.65) |
| N (word visible) | 53.83 (52.80–55.35) | 56.98 (55.80–57.85) | 58.20 (56.85–59.45) |

- **H-W1a holds:** arm A, k = 3, accuracy − 0.25 > 0 in 10/10 seeds (+18.10 … +19.65 points), W+ 55, p 0.00098.
- **H-W1b holds:** arm A, k3 − k1 > 0 in 10/10 seeds (+2.05 … +3.70), W+ 55, p 0.00098.
- **Arm N − A at k = 3:** +14.36 points (descriptive).
- **German replication** (3 seeds, 26,500 steps, commit b77a8ca): arm A k = 3 38.40 %, direction of H-W1a and H-W1b in 3/3 seeds.
  With 3 seeds the smallest one-sided p is 0.125, so this is a replication of direction, not a test.

**Reading.** Arm A recognises the gloss from the context alone. That is meaning from use in the weak, distributional sense: any
association between sentence words and gloss words helps. It is not proof of a concept (H).

## 6 W1x and WP (called W2 in the files)

**W1x, natural sentences** (PREREG_W1X_W2, supplements 1–2). The items, options and answer are the same; only the sentences
change. They come from Wikipedia shards 20–29, which W2 never trains on (article-id overlap 0, A).

Coverage (A):
- 1,111 of 2,000 items have 3 sentences.
- 805 items are monosemous (one kept English sense), and 229 of them have 3 sentences.
- Correction: the first build flagged 593 items as monosemous because of a `split()` bug (§9).

Results (A, `results/w2/w1x_wikipedia_analysis.json`, commit 257498d):
- **H-W1x holds:** arm A, monosemous, k = 3 is 37.90 %, above chance in 10/10 seeds, p 0.00098.
- **Same items, dictionary vs natural sentences, k = 3:** arm A 43.15 vs 36.24 %, arm N 53.53 vs 45.02 %. Natural sentences cost
  7–9 points.
- **Internal knowledge base** (descriptive, seeds 0–2, 302 items, commit 25d35ea): arm A 27.92 %, i.e. chance; arm N 36.42 %. Only
  aggregates leave the internal hosts; the monosemous subset (10 items) is too small to read.

**W2, Wikipedia pretraining.** 130 M tokens (3,967 steps × 64 × 512) from shard 0 of `wikimedia/wikipedia` 20231101.en [Wp23];
same model and tokenizer. About 619 s per run on an RTX 4080 SUPER (A, `w2_pretrain_summary.json`).

- **Does it work (pre-registered bar):** valid perplexity on 2,000 windows of shard 30 is 20.60–21.35, mean 21.0, in 10/10 seeds.
  The unigram bar is 1,090.7 (A, commit 002ad5e).
- **Generation:** fluent in form, repetitive, no facts. "The capital of France is" → " the largest city in the world. The city is
  the largest city in the world. …" (seed 0, A).
- **H-W2 holds:** arm A, held-out, k = 3: pretrained then fine-tuned 45.27 % vs from scratch 43.84 %, +1.43 points, positive in
  10/10 seed pairs (+0.20 … +2.25), W+ 55, p 0.00098 (A, `W2_RESULTS.md`, commit 757b446). Arm N: +1.10 points, 6/10 pairs
  (descriptive).
- **Before any gloss training** (step 0 of the fine-tune, never saw `means:`): arm A 37.63 %, arm N 40.78 % (A). Explanation (H,
  untested): the mean log-probability of a gloss after the sentences rewards word overlap between sentence and gloss.
- **W2 models on natural sentences:** arm A monosemous k = 3 40.78 % vs 37.90 % from scratch (A, commit 9203788).

## 7 Trying the model by hand (22.11.2026)

`wikt/ask.py` (commit 7b0933f) takes sentences with the word in `[brackets]` and candidate meanings, or real held-out items. Without
options it writes a meaning greedily (budget 40 tokens, marked `[incomplete]` when reached). On CPU (torch 2.8.0+cpu) one call takes
about 1 s.

- **200 random held-out items, sample seed 7, k = 3:** model A seed 0 gets 99/200 (49.5 %), model N seed 0 gets 130/200 (65.0 %).
  The full-set values of the same models are 43.9 % and 58.55 % (`w1_en_analysis.json`). Both samples are higher; at n = 200 the
  standard error is about ±3.5 points. The difference was not examined further (H: sampling).
- **Three self-written "bench" sentences with four self-written options:** both models wrong. Both chose "A loud noise made by a
  bird."; they wrote "A road or pathway, especially one that is not a road." (A) and "A place where people meet." (N). Single items
  say little at 44–58 % accuracy.
- **Free continuation, W1 model N seed 0, "The river flows":** " through the water.\nmeans: To flow or flow slowly." The W1 model
  only knows the dictionary format.

## 8 Related: H13s g3 (names as retrieval keys)

Scored and analysed in this branch after the takeover from the LLM Benchmark session (commits 2eaf585, baa8d4f;
`h13/G3_RESULTS.md`, `h13/AMENDMENT3a_H13s.md`).
- **H13a′:** uninformative in both readings, because arm p90 fails the pre-registered floor rule (T1_rand 2.95 % < 10 %).
- **T3 recall (descriptive):** p100 99.8, p90 99.4, p50 92.7, p0 4.6 %.
- **H13b′:** holds, but at a T2 floor of about 1 %.

The W lab answers the complementary question: what a tiny model learns when the name is taken away.

## 9 Corrections and deviations (not silent)

- **Correction (22.11.2026 08:29 UTC): `wiki_stats.json` hash.** PREREG_W1X_W2 supplement 1 says "Hashes above are after the fix".
  That is true for the four data files, not for `wiki_stats.json`. Its hash `d2c93743…` in `results/w2/BUILD_SHA256SUMS` is the
  pre-fix statistics file (mono_items 593).
  - Shown on the re-run pod: recomputing the statistics with the old `split()` reading reproduces exactly `d2c93743…` (A).
  - The corrected file (mono_items 805, 229 with 3 sentences) has sha `8f5a9822…`.
  - The four data files (`wiki_train.u16`, `wiki_valid.u16`, `unigram.json`, `w1x_wikipedia_en.jsonl`) were rebuilt bit-identical
    from the public shards on 22.11.2026 (A).
- **Correction (22.11.2026): citation of In-Context Algebra.** PREREG_W0_W1 cites arXiv 2512.16902 for "context-only meaning needed
  width ≥ 512". The abstract (Todd, Brinkmann, Gandikota, Bau; v1 18.12.2025, v2 25.02.2026) does not state a width. The claim is
  downgraded to H until checked in the full text. No decision depended on it: H-W1a held at d 256.
- **Deviation: W2 weights lost.** The first pod was deleted on 22.11.2026 after the results, but without pulling the W2 model
  weights. Only six W1 checkpoints had been pulled (A/N seeds 0–2, for the internal scoring).
  - Seed 0 was re-run on 22.11.2026 to have W2 models for hand testing (§10).
  - Rule since then: pull every final model before deleting a pod.
- **Times:** the supplement headings of PREREG_W0_W1 carried estimated times; erratum 2 replaced them with commit times.

## 10 Re-run of W2 seed 0 (22.11.2026, stopped by the user)

Pod: RTX 4000 Ada, secure cloud, 0.28 $/h. Same code (exchange kit `w2`), same public shards.
- **Build:** the four data files match the original hashes (A).
- **Pretraining** (08:29–08:40 UTC): valid perplexity **21.3** against 21.353 in the original seed-0 run, unigram 1,090.7 (A).
  Model `w2_wiki_s0.pt`, sha `f36e6bbd…`, kept outside git.
- **Fine-tunes:** stopped by the user at 08:45 UTC, because the next model is the symbol model (§11). The pod was deleted after the
  pretrained model had been pulled and hash-checked. Cost about 0.14 $ (estimate: uptime × price).

## 11 What was not built: the symbol model (correction of a naming error)

**Correction (22.11.2026 ~08:45 UTC).** PREREG_W0_W1 "Decision" reserves the name **W2** for the step after a positive H-W1a: "a
grounding-vocabulary GPT: the grounding words as symbols, every other word as a rule over them, the definitions followed by the
solver". When the user later asked for a Wikipedia test, the agent named that study W2 as well. One name then stood for two things,
and the pre-registered step was not taken.

From here on, the Wikipedia study of §6 and §10 is called **WP**. Its file names keep `w2`, which is recorded here, not renamed.

**No model trained so far is trained on meaning symbols.**
- W1 arm A uses 100 placeholders that are meaningless by design.
- The S0 symbols (one per meaning) were only used for the split.

The user's aim since 21.11.2026 is a model trained on symbols ("Worte als Symbole speichern"). On 22.11.2026 the user chose the
pre-registered form: grounding vocabulary + rules.

Inputs from the sister strand (VI insight:b2cd27b1, insight:6429de53; level A there, not re-measured here):
- definitional graph of English Wiktionary: Kernel 9.81 %, greedy minimal grounding set 11,423 words (2.44 %);
- 351,989 `is_a` and 7,248 `part_of` genus facts, about 34 of 40 correct in a hand check.

This model is designed with that strand and pre-registered under its own name before any run. It is **WG**, reported in §13.

## 12 Limits

- One model size (8.8 M parameters) and one model family.
- A 4-way recognition test, not production.
- Dictionary examples are written to illustrate their sense.
- Natural sentences may use another sense; hence the monosemous subset.
- 130 M pretraining tokens.
- The S0 hand check was done by the agent, not a human.
- The exact Wiktionary dumps may no longer be downloadable (kaikki.org replaces them regularly); the sha256 values identify them.
- Not done:
  - the swap probe (arm N, sentences of word j under the name of word i);
  - the cross-language probe with shared symbols: WG trains both languages at once, but only 8 held-out symbols have items in both
    (§13).

## 13 WG — words as symbols (22.11.2026)

Pre-registration `wikt/PREREG_WG.md`. Results: `results/wg/WG_RESULTS.md` (all numbers and files, A unless marked).

**Design.**
- **Inventory:** 2,000 grounding symbols `<g0>`…`<g1999>`, chosen from the sister strand's minimal grounding set and ranked by gloss
  frequency.
- **Rules:** every other English noun sense gets a 6-digit code and a rule over the symbols in clingo syntax, for example
  `is_a(x,<g12>). used_for(x,<g873>).`.
  - Allowed: one head (`is_a` or `part_of`) and at most one differentia.
  - The grammar `wikt/wg_grammar.lp` checks every rule.
  - clingo follows genus chains through monosemous genus words up to depth 4.
- **German:** German senses linked to an English sense share its code and rule.
- **Training text:** the model trains on rule lines and on example sentences followed by the rule.
- **Test:** a held-out sense's sentences, then a 4-way choice among rules.
- **Arms:**
  - S: symbols, 10 seeds;
  - W: the same text with the English lemma word in place of each symbol, 10 seeds;
  - C: S with 10 % of the items permuted, 3 seeds.
- **Gate:** the data gate failed once (41/50 hand-checked rules) and passed after the one allowed revision (47/50).
- **Training:** 23 runs, 9.9 M parameters, fp32, 23,200 steps each, on the user's AMD GPU host, 09:21–18:55 UTC.

**Confirmatory (arm S, exact one-sided Wilcoxon over 10 seeds, Holm):**

| test | result | p |
|---|---|---|
| H-WG1: EN held-out k3 > 0.25 | 0.4531 (0.444–0.465) | 0.00098 |
| H-WG2: EN held-out − test-time permutation > 0 | 0.4531 vs 0.2536 | 0.00098 |
| H-WG3: DE held-out k3 > 0.25 | 0.3448 (0.324–0.374) | 0.00098 |

All three hold. The registered decision: the symbols carry meaning; the next registered step is a larger inventory and German
grounding words with inflection.

**Descriptive:**
- **S − W:** English +0.0075 (7/10 seeds); German +0.018 (8/10); German trained senses +0.026 (9/10). H: shared symbols help the
  German side.
- **k:** k1 → k3 adds 3 points in English, nothing in German.
- **Arm C:** like S.
- **Cross-language agreement:** only 8 shared items, so no reading.
- **Rule generation:** 99.98 % well-formed. The head equals the gold head in 14.2 % (S, EN) and the gold head or an ancestor in
  25.0 %. A constant `person` gets 9.9 %, and the models write `person` about 40 % of the time.

**Exploratory (not pre-registered):** options alone, without sentences, reach 0.279 (S, EN). Reading the sentences adds +0.174
(10/10 seeds), so the effect is reading and not an option prior.

**Correction.** The trainer stored the generated rules with a decode that drops special tokens, so arms S and C lost every symbol.
The scores were not affected.
- `wikt/wg_regen.py` regenerated the rules from the saved models. Of the 23 runs, every one reproduces its stored text exactly
  (100 %).
- The trainer is fixed.
- Supplement 3, point 3 ("writes the clingo form without a symbol") is withdrawn as evidence.

**Limits:**
- one size;
- lemma-level grounding;
- the rule gate was judged by the agent;
- glue words in the inventory;
- 50 % accuracy even on trained senses: the model has learned the task only partly at this size.

## 14 WG2 — 4,000 symbols and German grounding words with inflection (23.11.2026)

Pre-registration `wikt/PREREG_WG2.md` (design b12108e, frozen by sha256 before any data; addenda 2a–2c). Related work, read before
any accuracy was opened: `wikt/RELATED_WORK_WG2.md` (0626115). Results with every number and file: `results/wg2/WG2_RESULTS.md`
(A unless marked). Diary: `docs/W_LAB_DIARY.md`.

**Design.**
- **Inventory:** 4,000 grounding symbols instead of 2,000; otherwise the WG pipeline.
- **German inflection:** inflected forms of German grounding lemmas come from the Wiktionary inflection tables (kaikki, public). A
  form is mapped only when exactly one symbol claims it. Gate 0b checked 47/50 by hand.
- **Arms:**
  - S4i: inflected forms rendered as the lemma's symbol, inflection dropped; 10 seeds.
  - S4l: inflected forms left as text; 10 seeds.
  - W4: words instead of symbols; 5 seeds, descriptive.
- **Training:** 25 runs on one RTX 3070, 10.9 M parameters, fp32, 26,600 steps, 08:38–17:11 UTC. 25/25 are technically clean.
- **Coverage:** German word tokens rendered as symbols rise from 9.78 % (base forms) to 16.34 % with inflected forms. English is
  33.87 % (27.81 % at 2,000).

**Confirmatory** (exact one-sided Wilcoxon over seeds, Holm over four):

| test | result | p | holds |
|---|---|---|---|
| H-WG2-1: S4i EN held-out k3 > 0.25 | 0.4557 (0.439–0.491) | 0.00098 | yes |
| H-WG2-2: S4i EN − test-time permutation > 0 | 0.4557 vs 0.2601 | 0.00098 | yes |
| H-WG2-3: S4i DE held-out k3 > 0.25 | 0.3539 (0.337–0.375) | 0.00098 | yes |
| H-WG2-4: S4i DE − S4l DE > 0, paired by seed | +0.0085 (+4.0 of 469 items; 7 of 8 non-zero seeds) | 0.051 frozen, **0.039 corrected** | **not confirmed** (see below) |

**Correction 1 (not silent).**
- The analysis ranks differences of accuracies that the trainer stored rounded to 4 decimals. So equal item-count differences
  (+5 items: 0.0106 and 0.0107; ±6 items: 0.0128 with float noise) got unequal ranks.
- On exact accuracies the pre-registered test gives W+ 31 of 36, p = 10/256 = 0.039, instead of W+ 30 and p 13/256 = 0.051.
  Both are exact enumerations. The frozen ranks were 1, 2, 3, 4.5, 4.5, 6, 7, 8, because float noise tied two of the three
  |6|-item differences and put the negative one above them.
- It was found after unblinding, by recomputing W+ from item counts, and it would change the decision. Both values are reported.
- **Verdict (user decision, 24.11.2026, relayed by the coordinating session): not confirmed.** As registered, H-WG2-4 fails
  (p 0.051). The tie correction is post hoc (p 0.039) and is reported, not used for the decision. WG2-X (§15) then attributes the
  difference to the test rendering, not to S4i's training (H-X1 p 0.44, H-X2 p 0.0049). Z9 stays met through H-WG1..3 and
  H-WG2-1..3. Earlier versions of this section said "holds only after correction, at the boundary"; that wording is replaced here,
  not silently.
- Zero differences (2 seeds) are dropped, as in the frozen script. The pre-registration did not say how to handle them. Pratt's rule
  gives p 0.027 (sensitivity only).
- No earlier W-lab test is affected: all had 10/10 positive differences, or no ties.

**Descriptive:**
- **The test-rendering confound** (named in RELATED_WORK_WG2 §6.1 before the data):
  - The German gain is carried by the 437 items whose test sentences contain inflected forms (+1.05, 8/10). These sentences are
    rendered per arm.
  - On the 32 items with identical test input, S4i − S4l is −1.87 points (2 of 10 seeds positive).
  - So WG2 gives **no evidence that training on inflected forms as symbols improves German knowledge by itself**. H: the gain comes
    mostly from more symbols in the test sentences (compare the context effect in Kandpal et al. 2023, B).
- **Symbols vs words:** at 4,000 symbols, S4i − W4 is +2.95 (EN) and +3.67 (DE) points, and S4l − W4 is +2.40 and +2.39, in 5/5 seeds
  each. WG at 2,000 had +0.75 in English. Five seeds, no test.
- **By gold-head rank** (exploratory, registered before the data):
  - Items whose gold head is a rare symbol (rank ≥ 2,000) are **below chance** in every arm: EN 0.17–0.21, DE 0.07–0.08.
  - The model prefers the distractors there. H: a frequency prior over options; not measured.
  - The German S4i lead sits in the frequent band (+0.95).
- **Rule generation:** equal across arms. Head = gold 11.7–12.1 % (EN) and 8.1–8.3 % (DE); a constant `person` gives 8.3 % and
  7.25 %.

**Against the literature's predictions (RELATED_WORK_WG2 §5):**
- "S4i > S4l weakly to moderately": observed at the weak end, as Tan et al. 2020's lemma-only ablation suggested (B).
- "Rare band lower": observed, and stronger than predicted, below chance.
- "German below English in every arm": observed.

**Limits:**
- all of §13;
- H-WG2-4 not confirmed as registered; the post-hoc correction alone would pass it;
- the training/test confound, with a 32-item separating subgroup;
- W4 with 5 seeds;
- the seed spread (S4i EN 0.439–0.491) is larger than the H-WG2-4 effect.

**Next step** (the user's choice, per the pre-registration): options in WG2_RESULTS §6. The cheapest separation of training from test
rendering is an evaluation-only pre-registration on the existing models: score both arms on the same rendering.
The user chose that option on 24.11.2026; it is §15.

## 15 WG2-X — the WG2 models on both German test renderings (24.11.2026)

Pre-registration `wikt/PREREG_WG2X.md` (design 877b124, frozen by sha256 at 09:24:44 UTC, before any crossed cell was computed).
Results with every number: `results/wg2x/WG2X_RESULTS.md`. Evaluation only: the 20 WG2 models S4i and S4l, no training.

**Design.** Per seed, a 2 × 2 of trained arm (S4i, S4l) × German test rendering (i: inflected grounding forms as `<gK>`; l: as
text). The matched cells A_i and B_l are WG2's numbers. The crossed cells A_l (S4i on text) and B_i (S4l on symbols) are new.
- Three balanced contrasts, each using every cell once:
  - training T = (A_i + A_l) − (B_i + B_l);
  - test input R = (A_i + B_i) − (A_l + B_l);
  - matched − crossed M = (A_i + B_l) − (A_l + B_i).
- T + R = 2 (A_i − B_l), twice the H-WG2-4 difference.
- A full-text reading before the freeze ([Ku18], [Pr20], [Ch23], [Ge24]) moved the draft from simple effects to these contrasts. A
  simple effect pairs a matched cell with a crossed one, and a crossed cell is expected to be penalised.
- Scoring ran on CPU. Gate G-X0 passed: every German choice of the matched cells equals the stored GPU choice in all 20 models; 5
  models differ in 1 of 1,977 English items.

**Confirmatory** (German held-out k = 3, exact Wilcoxon on item counts, Holm over three):

| test | mean (points, sum contrast) | seeds positive | p one-sided | holds |
|---|---|---|---|---|
| H-X1 training T > 0 | +0.11 | 4 of 9 | 0.441 | no |
| H-X2 test input R > 0 | +1.60 | 9 of 10 | **0.0049** | **yes** |
| H-X3 matched − crossed M > 0 | +0.02 | 3 of 9 | 0.674 | no |

**Reading, as pre-registered:** on balance, WG2's German gain comes from the symbols in the test sentences. S4i's training adds
nothing measurable at this size. The WG2 difference behind H-WG2-4 (not confirmed, §14) is therefore a test-input effect, not a
training effect.
- Cell means at k = 3: A_i 0.3539, A_l 0.3458, B_i 0.3533, B_l 0.3454.
- Within each model, symbols in the input give +0.79 (S4l) and +0.81 points (S4i). Within each rendering, the models differ by +0.06
  and +0.04 points.
- No measurable familiarity penalty (M), against the prediction from [Ku18] and [Pr20]. H: the crossed inputs are made of tokens
  each model knows, and only the grounding words change.
- A failed test is not a shown absence: a training effect below about one point cannot be excluded at 10 seeds.

**For the goal (H):** symbols help as an input code at use time, even for a model not trained on that mapping. A symbol-trained
model should get its input lemmatised into symbols. The inflection mapping in training did not carry the gain by itself.

**Limits:** all of §14; the crossed cells are out of distribution for one model each, and unequal penalties would shift T against R
(M ≈ 0 makes this smaller, not zero); the matched cells were known when the question was chosen.

## 16 WG3 — teacher sentences for trained German senses (ended by the user without a run, 25.11.2026)

Pre-registration `wikt/PREREG_WG3.md`, design frozen 24.11.2026 11:02:56 UTC (42c44c1, sha256 2b2b681e…), with three supplements.
**WG3 ended on 25.11.2026 by the user's decision, before any merge or run (supplement 5). No WG3 model was trained, and H-WG3-1/2
were not tested. This is not a negative result.** The section records the design, the gate, the deviations and why it ended.

**Question.** WG2 left German at 35.4 % and the rare-symbol band below chance (7.4 %, 69 items). WG2-X showed that the symbols work
as input (§15). Real German data are thin: 2.6 Wiktionary examples per trained sense, and 515 senses have none. Do teacher-written
example sentences for the **trained** German senses raise German accuracy on the **real** sentences of held-out senses?

**Design.**
- **Teacher:** the model server's route `/qwen27b` (reported model `qwen3.8-flash-next-unsloth-ud-iq4_xs`). The user chose it as
  teacher for our from-scratch models on 18.11.2026 and confirmed "variant 1, the teacher writes sentences" on 24.11.2026.
- **Data:** 5 sentences per sense, one random situation per sentence from a fixed list of 40 (against repetitive output, [EL23],
  [Gu23]), thinking off, no token cap, temperature 0.8. The headword is marked and becomes the grounding symbol by WG2's own
  segmentation. Fixed line rules reject unmarked, too long, duplicate or copied lines. All real data are kept ([Sh24], [Ge24b],
  [Do24]: one teacher round with real data kept is the protected setting).
- **Senses** in a fixed random order, so a cut gives a random subset. Held-out senses are refused by the client and by the merge.
- **Tokenizer, test items and trainer** are WG2's, unchanged. Arm L = S4i on WG2 + teacher data, 10 seeds; arm B = WG2's S4i runs.
- **Tests:** H-WG3-1 German held-out L − B > 0 (469 items); H-WG3-2 the rare band (69 items, underpowered, named as such). Exact
  one-sided Wilcoxon over seeds, Holm over two. English is the harm check (descriptive).

**Gate G-WG3-0 (passed).** 50 accepted sentences from the first 500 senses, drawn with a fixed seed and judged by the agent: **47 of
50 correct** (threshold 43). Wrong:
- a meaning echoed from an odd gloss in an implausible setting;
- *Paralyse* used for frost-damaged plants;
- a mark inside a compound (*Metall**trophäe***).

Four borderline sentences were counted correct; counting them wrong still gives 43 (A, `results/wg3/g_wg3_0_judged.jsonl`). Marks
inside a longer word occur in 14 of 2,325 spans (0.6 %, A) and are a named limit.

**Deviations, in order (all written into the pre-registration before the data they concern were used):**
- **Supplement 1** (24.11, ~11:07): no probe while the server reports the model unloaded.
- **Supplement 2** (24.11, 17:38): supplement 1 reversed. The route unloads when idle and loads only on a request (measured by the
  coordinating session), so waiting for "loaded" could deadlock. The probe is always sent, with 120 s; the 4 GB memory guard stays.
- **Supplement 3** (25.11, 08:18): **extension by the user's decision.**
  - The frozen deadline 25.11 08:00 UTC would have given about 1,420–1,470 senses, below the minimum of 2,000. Under production load
    the teacher answered 32–57 senses per hour, against 337 per hour at midday on 24.11 (A, from the records' finish times).
  - Under §1 the user decided. They chose to extend: stop at 2,000 records, at the latest 26.11 06:00 UTC.
  - The answer reached the agent after 08:00. No automatic stop existed, so generation ran on from 08:00 to 08:18. That is an
    omission, and it is recorded; under the new rule those records belong to the first 2,000 anyway.

**What cost time (diary 24.–25.11).**
- The teacher hung 13:08–13:15 (circuit breaker), and the client host was upgraded with two reboots.
- An ssh workaround of the agent broke the memory guard from 14:38 to 17:34, about 3 h. The host's own ssh fix (14:42) was
  overridden by the workaround's option.
- Production load on the teacher dominated the night.
- Supplement 4 (25.11, 14:55): a data-validity bug. Streams the server closed mid-answer had been stored as short answers: 79 of
  1,526 records, 134 sentences, some cut mid-sentence. The gate sample was not affected. The client now treats such a stream as a
  failure, and the 79 records were moved aside to be regenerated.
- **End (supplement 5):** the user ended WG3 at 15:12 UTC on 25.11. Final count: 1,493 records (1,447 with sentences, 46 errors),
  6,919 sentences, below the minimum of 2,000. Reason: the teacher was too slow under production load and swap on the shared host
  (17–30 senses per hour against 337 at midday on 24.11), so the minimum was not reachable by the 26.11 06:00 cap. The data are
  archived, not deleted.
- **Lesson for a rerun (H):** a teacher on a shared production server needs a reserved window or its own instance. A guard can only
  wait; it cannot create capacity.

**What the literature predicts (H, from PREREG_WG3 §6).**
- A gain on real held-out sentences is plausible ([We22]: the student surpasses its teacher; [Gu23]: real plus synthetic beat real
  alone), but the student here is far smaller.
- The rare band is where teacher errors would hurt most ([Sh24], [Do24]).
- With 2,000 of 9,541 senses (21 %), any effect is diluted. If H-WG3-1 fails, this is a reason to read "no measurable gain" as
  limited, not as absence.

## 17 Using WG in the stack — application note (04.12.2026)

The user asked how WG can be used. The full note with a table per use is `docs/Z9_APPLICATION_NOTE.md` (6225522e). In short:
- **What carries over:** H-WG1–3 and H-WG2-1..3 (§13–§14). What does not: symbols ≈ words in English; the German lead was a test-input
  effect (§15); rule production is weak (head right 14 % vs 10 % for a constant answer). So the trained models are not a component
  any pipeline could rely on (a 45 % four-way choice). The usable asset is the lexicon: 865,721 senses, 351,989 `is_a` and 7,248
  `part_of` facts, about 34 of 40 sampled `is_a` facts correct (Wilson 95 % 0.71–0.93), English only.
- **Uses weighed:**
  - (a) lexicon terms as suggestions to the agent for English memory searches without a relevant hit (no automatic expansion). The
    literature expects little gain for complete queries and some for short, weak ones, and disambiguation must be very accurate to
    help ([Vo94], [Sa94], abstracts read);
  - (b) the goal step's offer for image names (Z13): no help, because Docker image names are not dictionary words;
  - (c) words to symbols before clingo (Z1, Z12): low, because a 45 % sense choice would add errors;
  - (d) the 0.6B model's vocabulary: no support from WG or WG2-X.
- **Recommendation:** (a) as an offline measurement only, after a step 0 that counts English searches without a relevant hit over the
  available log window (stop below 100); otherwise nothing from WG now.
- **The user's decision (04.12.2026, relayed):** count first; if the count passes, prepare (a).
- **Count (04.12.2026, A):** on the user-approved production copy of 01.12.2026, read-only, with the language rule fixed and committed
  before the run (`wikt/z9_step0_count.py`, 1f995355): 1,348 searches from 12.11 to 01.12 (about 19.6 days, the whole log), 506
  English by the rule; **18** English searches without a relevant hit as far as known (2 graded all 0, 16 with zero hits); 410 English
  searches ungraded. 18 < 100, so **(a) stops** by the rule fixed in the note. Even scaled to 30 days and with the ungraded ones at the
  graded rate, the estimate stays near 50 (H).

## References

- [Yl22] T. Ylonen. Wiktextract: Wiktionary as Machine-Readable Structured Data. LREC 2022, pp. 1317–1325.
  https://aclanthology.org/2022.lrec-1.140 — data source; citation as requested on kaikki.org/dewiktionary/rawdata.html (B,
  title, author and pages checked on the ACL Anthology page 22.11.2026).
- [Wp23] Wikimedia Foundation. `wikimedia/wikipedia`, config 20231101.en, Hugging Face datasets.
  https://huggingface.co/datasets/wikimedia/wikipedia (B).
- [VL16] P. Vincent-Lamarre, A. Blondin Massé, M. Lopes, M. Lord, O. Marcotte, S. Harnad. The Latent Structure of Dictionaries.
  Topics in Cognitive Science 8(3):625–659, 2016. arXiv:1411.0129. "MinSet … is about 1% of the dictionary, 15% of the Kernel"
  (B, arXiv abstract read 22.11.2026; the journal volume/pages are from a search result, not from the journal page).
- [To25] E. Todd, J. Brinkmann, R. Gandikota, D. Bau. In-Context Algebra. arXiv:2512.16902, 2025 (B for title and authors; see the
  correction in §9).
- [Wi45] F. Wilcoxon. Individual comparisons by ranking methods. Biometrics Bulletin 1(6):80–83, 1945 (test used; not re-read).
- [Ta20] S. Tan, S. Joty, L. R. Varshney, M.-Y. Kan. Mind Your Inflections! Improving NLP for Non-Standard Englishes with
  Base-Inflection Encoding. EMNLP 2020, pp. 5647–5663. doi:10.18653/v1/2020.emnlp-main.455 (B, §§1–5.3 read in full 23.11.2026).
- [Ka23] N. Kandpal, H. Deng, A. Roberts, E. Wallace, C. Raffel. Large Language Models Struggle to Learn Long-Tail Knowledge.
  ICML 2023, arXiv:2211.08411 (B, main text pp. 1–9 read 23.11.2026).
- The other WG2 sources and their reading extent: `wikt/RELATED_WORK_WG2.md`.
- [Ku18] T. Kudo. Subword Regularization: Improving Neural Network Translation Models with Multiple Subword Candidates. ACL 2018,
  arXiv:1804.10959 (B, full text read 24.11.2026; quote p. 6 checked against the text).
- [Pr20] I. Provilkov, D. Emelianenko, E. Voita. BPE-Dropout: Simple and Effective Subword Regularization. ACL 2020,
  arXiv:1910.13267 (B, full text and appendices read 24.11.2026).
- [Ch23] N. Chirkova, G. Kruszewski, J. Rozen, M. Dymetman. Should you marginalize over possible tokenizations? ACL 2023,
  arXiv:2306.17757 (B, full text read 24.11.2026).
- [Ge24] R. L. Geh, H. Zhang, K. Ahmed, B. Wang, G. Van den Broeck. Where is the signal in tokenization space? EMNLP 2024,
  arXiv:2408.08541 (B, full text read 24.11.2026).
- Read and not used for WG2-X: K. Sun et al., Tokenization Consistency Matters for Generative Models on Extractive NLP Tasks,
  Findings of EMNLP 2023, arXiv:2212.09912 (it compares tokenizations within fine-tuning, not training against test input).
- [EL23] R. Eldan, Y. Li. TinyStories: How Small Can Language Models Be and Still Speak Coherent English? arXiv:2305.07759, 2023 (B,
  full text read 24.11.2026 for PREREG_WG3; quotes p. 4 checked).
- [We22] P. West et al. Symbolic Knowledge Distillation: from General Language Models to Commonsense Models. NAACL 2022,
  arXiv:2110.07178 (B, as above; quotes pp. 8, 13 checked).
- [Gu23] S. Gunasekar et al. Textbooks Are All You Need (phi-1). arXiv:2306.11644, 2023 (B, as above; quotes pp. 5, 14 checked).
- [Sh24] I. Shumailov et al. AI models collapse when trained on recursively generated data. Nature 631:755–759, 2024 (B, as above;
  quotes pp. 1, 4 checked).
- [Ge24b] M. Gerstgrasser et al. Is Model Collapse Inevitable? Breaking the Curse of Recursion by Accumulating Real and Synthetic
  Data. arXiv:2404.01413, 2024 (B, as above; quote p. 1 checked).
- [Do24] E. Dohmatob et al. A Tale of Tails: Model Collapse as a Change of Scaling Laws. ICML 2024, arXiv:2402.07043 (B, as above;
  quote p. 3 checked).
- Note on [Gu23], [Sh24], [Ge24b]: the full titles were added from memory; PREREG_WG3 §6 gives only short titles and identifiers. Not
  re-checked against the source pages.
- [Vo94] E. M. Voorhees. Query expansion using lexical-semantic relations. SIGIR '94, pp. 61–69. doi:10.1007/978-1-4471-2099-5_7
  (B, abstract read 04.12.2026).
- [Sa94] M. Sanderson. Word sense disambiguation and information retrieval. SIGIR '94, pp. 142–151. doi:10.1007/978-1-4471-2099-5_15
  (B, abstract read 04.12.2026).
