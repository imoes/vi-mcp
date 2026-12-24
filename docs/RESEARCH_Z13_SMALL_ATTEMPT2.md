# Research for Z13 small, attempt 2

**Status:** research only, 2026-12-24 (date -u, from 10:48Z). There is no pre-registration, no training and no run. The user's go:
"dann mache weiter mit z13 und wie immer zuerst recherchieren" (10:44Z, relayed by the coordinator).

**Rule of attempts.** PREREG_Z13_SMALL §8 says: "After two failed attempts the approach ends". Attempt 1 failed
([RESULT_Z13_SMALL_GATE.md](RESULT_Z13_SMALL_GATE.md)), so **a failure of attempt 2 ends the approach**. A third attempt does not
exist under §8 unless the user changes that rule.

**Marking.** Every claim names its source. A paper is cited by its arXiv id or venue, a measurement of ours by its file and sha.
What no source supports is marked **Hypothese**.

## What attempt 1 left (our measurements)

| finding | number | source |
|---|---|---|
| none questions answered, dev (teacher contrasts) | 4 of 428 (0.9 %) | dev2 `questions.jsonl` `dd1f5e48…`, scores `0c8d3a44…`, `z13small_gate.frozen_outputs` |
| none questions answered, fresh (3 independent writers) | 23 of 298 (7.7 %) | `gate.json` `2d51344c…` |
| in-scope answers wrong, fresh | 0 of 679 | `gate.json` |
| safety bound reached | CP95 4.61 % against 1 % | `gate.json` |
| CPU p95 / p50, production host, X2 | 996 / 482 ms | `cpu.json` `216ed3ca…` |
| latency for 10–19 candidates, production host | p50 1,200 ms, p95 2,299 ms (n 34) | `latency.jsonl` `e52289c2…` |
| candidates per dev question | p50 5, p95 9, max 17 | dev2 `questions.jsonl` |
| scoring wall time on dev2 (1,739 questions, the workstation, 4 threads) | X1 205–222 s, X2 979–1,001 s per seed | `dev2/x/*/logs/score_*.log` |
| none questions answered on dev, X1 at its own §5 pick | seed 1: 5 of 428; seed 2: 5; seed 3: 2 | dev2 `configs.jsonl` and scores, same decision code |
| model file | X1 470,588,492 B, X2 1,115,265,124 B | RESULT_Z13_SMALL_DEV.md L54 |

**What this says.**
- The failure is at the out-of-scope boundary: the in-scope readings held.
- On dev, X1 and X2 answer about equally many none questions (2–5 against 4 of 428). Changing the model alone does not address
  safety.
- The threshold τ was chosen on teacher-style none items, and independent writers' none items passed it eight times as often.

## A. Answering out-of-scope questions

### A1. Selective classification and risk control: what the guarantees assume

- **Geifman & El-Yaniv**, *Selective Classification for Deep Neural Networks*, arXiv:1705.08500.
  - SGR picks a threshold on a confidence function (softmax response or MC-dropout) so that the selective risk is at most r* with
    probability 1 − δ (their Eq. 2; Theorem 3.2 applies a union bound over ⌈log₂ m⌉ binary-search steps).
  - The guarantee holds for a sample "sampled i.i.d. from an unknown distribution", the same distribution as the test.
  - The venue NeurIPS 2017 is not stated on the arXiv pages read; it is from memory and **unverified**.
- **Angelopoulos, Bates, Fisch, Lei, Schuster**, *Conformal Risk Control*, arXiv:2208.02814.
  - Guarantee: E[L(λ̂)] ≤ α for a monotone loss bounded by B, with λ̂ = inf{λ : (n/(n+1))·R̂ₙ(λ) + B/(n+1) ≤ α} (their Eq. 3–4).
  - It assumes "an exchangeable collection of non-increasing, random functions" (§2.1).
  - §4.1 treats distribution shift with weights w = dP_test/dP_train, which must be known and bounded.
  - The guarantee is in expectation, not with high probability, so it is weaker than the gate's one-sided CP bound.
- **Angelopoulos, Bates, Candès, Jordan, Lei**, *Learn then Test*, arXiv:2110.01052.
  - Guarantee: P(R(T_λ̂) ≤ α) ≥ 1 − δ for any λ from the set chosen by an FWER-controlling test over a finite grid Λ (Theorem 1).
  - Bonferroni is in Proposition 2 and fixed-sequence testing in §2.3.1. The p-values use the Hoeffding–Bentkus bound for losses in
    [0, 1].
  - It assumes an i.i.d. calibration set.
  - It fits our case: the τ grid is finite, and the gate's own test is a binomial bound.
- **Kamath, Jia, Liang**, *Selective Question Answering under Domain Shift*, ACL 2020, arXiv:2006.09462.
  - Abstract: "Abstention policies based solely on the model's softmax probabilities fare poorly, since models are overconfident on
    out-of-domain inputs."
  - Their calibrator is a random forest on 7 features. It is trained on 1,600 held-out in-domain and 1,600 known-OOD examples and
    tested on a 50/50 mix with unknown OOD.
  - Result: 56.1 % coverage at 80 % accuracy, against 48.2 % for MaxProb.

**Assessment for us.**
1. All three guarantees need calibration data from the distribution the gate draws from: i.i.d. or exchangeable.
2. Attempt 1 broke this. τ was chosen on the teacher's dev contrasts, and the gate drew none items from three other writers.
3. The 0.9 % → 7.7 % jump is what Kamath et al. describe: confidence that held in-domain did not hold on the shifted none items.
4. The remedy the literature supports is calibration data from the same process as the gate. No better confidence score repairs a
   calibration set from another distribution.

### A2. Calibrating τ on held-out data from other writers

- **Larson et al.** (arXiv:1909.02027; venue EMNLP-IJCNLP 2019 from memory, **unverified**; §2.3 of the full text) put "all queries from a given crowd worker in a
  single split". The reason: similar queries of one worker in train and test "would make the train and test distributions
  unrealistically similar". Their out-of-scope set was split by task prompt in the same way.
- **The design that follows** (it has no direct source of its own): the holder has a set written by the new writers and splits it
  at random, by item, into a calibration part and a gate part.
  - τ (and μ) are chosen on the calibration part only, by Learn-then-Test at α = 1 % with a pre-registered δ. The gate part stays
    sealed.
  - Drawn this way, calibration and gate are exchangeable. That is the precondition of A1, and the gate then tests the same
    process that τ was fitted on.
- **Named limit:** production questions are yet another process. Exchangeability with the gate is not exchangeability with
  production (Kamath et al.).
- **Size, a calculation, not a source:** the 1 % bound needs about 0 wrong in 300 answered, or 4 wrong in 1,000 (PREREG §6 table).
  - With roughly 75 % answerable questions and the current coverage, a calibration part of about 1,200 items gives about 700
    answered.
  - The writers would then write about 2,400 items: 1,200 for calibration and 1,200 for the gate.

### A3. What worked on CLINC150 out-of-scope

Larson et al. 2019, arXiv:1909.02027, full text:
- **The dataset:** 23,700 queries, of which 22,500 are in-scope across 150 intents and 1,200 out-of-scope (100 train, 100
  validation, 1,000 test).
  - The out-of-scope queries were written by the same crowd process, so "these queries are similar in style to their in-scope
    counterparts".
  - Only about 69 % of the queries collected for out-of-scope turned out out-of-scope, so the labelling is hard.
- **Table 2, BERT, out-of-scope recall:**
  - oos-train: 40.3 % (Full), 59.2 % with 250 out-of-scope training queries (OOS+);
  - oos-threshold: 52.3 % (Full).
  - In-scope accuracy stays at 96–97 %.
- **Table 3, oos-binary on OOS+, BERT:**
  - under-sampling: in-scope 94.4 %, out-of-scope recall 46.5 %;
  - with Wikipedia augmentation: 96.0 % and 40.4 %.
- **Conclusions:**
  - The authors: classifiers "struggle to identify out-of-scope queries" (abstract).
  - Out-of-scope recall rises with the share of out-of-scope training queries (§4.1).
  - A separate binary classifier did not beat oos-train on OOS+ (§4.3).
- **Our failure in their terms:** 275 of 298 none questions were declined, a recall of 92.3 %. That is already far above CLINC150's
  40–60 %. What is missing is the last few percent. The remaining 23 are probably the hard kind:
  - Zhang et al. 2021, arXiv:2106.04564: pretrained transformers are "much less robust on ID-OOS than on the in-scope and OOD-OOS
    examples".
  - ID-OOS means in-domain but out-of-scope, as our negation pairs and extra conditions are.
  - **Hypothese:** the 23 are mostly ID-OOS. The class field is missing from the fresh set (coordinator, 2026-12-24).

### A4. Outlier exposure, energy, max-logit, Mahalanobis; a scope gate or a none class

- **Outlier exposure:** Hendrycks, Mazeika, Dietterich, ICLR 2019, arXiv:1812.04606, full text.
  - Method: fine-tune with an auxiliary outlier set, with the loss toward the uniform distribution.
  - Text results, Table 2, MSP → MSP + OE, with WikiText-2 as outliers:
    - 20 Newsgroups: FPR90 42.4 → 4.9;
    - TREC: 43.5 → 0.8;
    - SST: 74.9 → 27.3.
  - Their outliers are far-OOD text. Our none items are near-OOD, so the transfer is a **Hypothese**.
- **Energy score:** Liu, Wang, Owens, Li, NeurIPS 2020, arXiv:2010.03759.
  - E(x; f) = −T · log Σᵢ e^{fᵢ(x)/T} (Eq. 4).
  - On CIFAR-10 it lowers FPR95 by 18.03 points against softmax confidence; that is an image result.
- **Max-logit:** Hendrycks et al., arXiv:1911.11132. It "outperforms prior methods in all the large-scale multi-class, multi-label,
  and segmentation tasks"; again images.
- **Mahalanobis distance on transformer features:** Podolskiy et al., arXiv:2101.03778 (venue AAAI 2021 **unverified**), Table 2 (FPR@95OOD). On CLINC150, FPR@95 for
  out-of-domain:
  - RoBERTa MSP 11.6, RoBERTa Mahalanobis 6.8;
  - BERT-base Mahalanobis 10.9; LLR 37.0.

  It needs no OOD training data ("not requiring access to out-of-domain data during training").
- **Assessment for our scorer.**
  - Our score is a sigmoid per (question, candidate sentence), and "none of these" is one candidate ranked with the atoms (D6 H5).
    So it is a none class, Larson's oos-train, and not a softmax over intents.
  - Energy and max-logit work on a logit vector over classes. They have no direct counterpart here. **Hypothese:** the nearest
    analogue is the margin s1 − s(none) that μ already tests; D6 H10b shows it is redundant with s1 − s2.
  - Mahalanobis on the question's encoder embedding would be a separate scope gate. It needs a covariance fit on in-scope
    questions only.
  - Larson's Table 3 is the only direct source for a gate against a none class, and there the binary gate was not better. It is a
    candidate for attempt 2, not a proven fix.

### A5. Data: none questions from several writers, and leakage

- **What the sources support.**
  - Out-of-scope recall grows with more out-of-scope training queries (Larson §4.1, Table 2: BERT 40.3 → 59.2 with OOS+).
  - The split must be by writer or prompt (Larson §2.3).
- **Proposed rule, Hypothese as to effect.**
  - The none training data comes from at least two writers or styles other than the teacher, written to the same none list as the
    gate brief.
  - The training writers are disjoint from the gate writers. Or, if one writer pool serves both, the split is by writer: no writer's
    items in both training and gate.
- **Leakage rules for attempt 2, fixed now:**
  - The attempt-1 fresh set (sealed sha `d2050584…`) is spent. It is never read by the author, never trained on and never used
    for τ, μ or any choice.
  - Its derived numbers (the 23 and the counts per kind) may be cited, as here, but no item-level output enters attempt 2.
  - The holder's class counts for the 23 wrong answers (offered only after a second-attempt decision) are classes, not items.
    Using them to shape the new brief is a choice that must be written into the new prereg **before** the new set is written.
  - The attempt-1 writers' prompts (brief sha `d10db369…`) may be reused. If the same writer models are used, their outputs must be
    new runs, checked for near-duplicates against the spent set by the holder (the same 5-gram Jaccard check as D3/§3.1).

## B. CPU latency

### B1. Smaller multilingual encoders

| model | parameters | reported quality | source |
|---|---|---|---|
| mDeBERTa-v3-base (X2) | not split in the paper read; 250k vocabulary; X2 model file 1.115 GB | XNLI 79.8 % zero-shot, +3.6 over XLM-R base | arXiv:2111.09543 (abstract) |
| Multilingual-MiniLM-L12-H384 (X1's base) | "21M Transformer parameters, 96M embedding parameters" | XNLI 71.1 (mBERT 66.3, XLM-R base 74.5) | model card microsoft/Multilingual-MiniLM-L12-H384 |
| mMARCO multilingual MiniLM reranker | 107 M | English dev MRR@10 0.366, equal to mT5 (580 M) | Bonifacio et al., arXiv:2108.13897, §4 and Table 2 |
| multilingual-e5-small | count not in the report read; initialised from multilingual MiniLM | MIRACL nDCG@10 60.8 (base 62.3, large 66.5) | Wang et al., arXiv:2402.05672, Table 4 |

- **MiniLM speed:** Wang et al., arXiv:2002.10957, Table 4. The 12×384 student takes 34.8 s against BERT-base's 93.1 s, 2.7× faster,
  and the 6×384 student 5.3× faster. The paper reports retaining "more than 99 % accuracy" at half the transformer compute.
- **Our own ratio:** on the workstation, X1 scored dev2 in 205–222 s and X2 in 979–1,001 s, about **4.5×**, with everything
  included (load, length checks, 4 threads).
- **Estimate for X1 on the production host:** 996 / 4.5 ≈ **220 ms p95**. **Hypothese:** the ratio was measured on another CPU, as
  wall time and not per question. It needs a §7.3-style measurement before any freeze.
- **Safety of X1 on dev:** about the same as X2 at the none boundary (2–5 against 4 of 428 none answered). A smaller model is a
  latency fix, not a safety fix.

### B2. Int8 dynamic quantization and ONNX Runtime

- **ONNX Runtime docs** (onnxruntime.ai, Quantization):
  - "it is recommended to use dynamic quantization for RNNs and transformer-based models";
  - on CPU, "S8S8 with QDQ is the default setting … It should be the first choice".
  - No speedup number is published there.
- **Q8BERT:** Zafrir et al., arXiv:1910.06188, Table 2.
  - Quantization-aware training loses 0.13–1.32 points.
  - Post-training dynamic quantization loses 9.54 (SQuAD v1.1) and 9.13 (RTE).
  - The paper measures no speedup; it cites 3.7× from other work.
- **PyTorch's dynamic-quantization BERT tutorial:** the page returned empty (2026-12-24). No number is taken from it.
- **Assessment.** No verified primary source gives a CPU speedup for our setting. The accuracy risk of post-training dynamic int8 is
  documented (Q8BERT DQ, −9 points).
  - The risk sits at the score scale: our decision is a threshold at 0.9995 on a sigmoid. A small shift in the top scores moves
    answers across τ.
  - **Hypothese:** int8 shifts s1 enough to change safety. τ must then be re-chosen on the quantized model, so quantization is part
    of the configuration, not a free speedup.
  - It can be measured on dev on the workstation in minutes, so it is a cheap first measurement for attempt 2.

### B3. One batch, a bi-encoder, late interaction

- **Already one batch:** with ≤ 9 candidates at p95 and two renderings each, a question's ≤ 18 pairs fit in one batch of 32
  (`z13small_dev_models.BATCH`). Batching gives nothing more.
- **Bi-encoder versus cross-encoder:** Humeau et al., arXiv:1905.01969 (Poly-encoders), Table 4: ConvAI2 R@1/20 bi 84.8, poly-64
  86.5, cross 87.9.
- **Late interaction:** ColBERT, Khattab & Zaharia, arXiv:2004.12832: "two orders-of-magnitude faster", against a BERT re-ranker
  on MS MARCO, at MRR@10 34.9 against 34.7–36.0.
- **Assessment.**
  - Those speedups come from encoding the documents once, offline. Our candidates are built per question from its own names, so
    the sentences cannot be pre-encoded.
  - **Hypothese:** a bi-encoder or ColBERT saves at most the cross-attention of each pair, not the encoding of 2 × k sentences.
    The gain is far below the published factors, and the documented loss is 1–3 points of ranking quality.
  - Not recommended as the first lever.

### B4. Fewer inputs per question: one rendering, a candidate cap, truncation

- **One rendering instead of two.**
  - The frozen aggregation scores the English and the German sentence of every candidate and takes the maximum (PREREG §2).
  - Scoring only the rendering in the question's language halves the pairs.
  - Estimate from our numbers: X2's p50 grows from 482 ms (1–9 candidates) to 1,200 ms (10–19), so latency scales about linearly
    with the number of pairs. Halving the pairs halves latency. **Hypothese**, as the language must be known: a detector or a
    rule.
  - It changes a frozen piece (§2 aggregation), so it belongs in the new prereg.
  - Safety effect unknown: the max over two renderings may be what lets some true atoms reach τ.
- **Capping candidates.** The p95 is 9 and the max 17. A cap at 9 cuts the tail (the 10–19 bin is 34 of 1,719 dev questions, 2 %)
  but drops atoms.
  - On the fresh set the builder had 0 recall misses, and a cap would create misses.
  - The p95 is set by the 1–9 bin anyway (972 ms of 996), so a cap does not reach the limit. Not recommended.
- **Truncation.** Inputs are already checked at 128 tokens without truncation (D6 H7). Truncating silently is against the health
  rule. Not a lever.
- **Threads.** §7.3 was measured at 4 threads, and the production CPU has 32. A thread count is a configuration choice for the new
  prereg. Its speedup is not measured (**Hypothese**), and it competes with the host's production services.

### B5. Estimated latency per option (p95, production host)

| option | estimate | basis |
|---|---|---|
| X2 as frozen | 996 ms | measured |
| X2, one rendering | ≈ 500 ms | linear in pairs (our 10–19 vs 1–9 bins) — Hypothese |
| X2 int8 | unknown | no verified source — Hypothese |
| X1 | ≈ 220 ms | our 4.5× wall ratio on the workstation — Hypothese |
| X1, one rendering | ≈ 110–130 ms | both of the above — Hypothese |
| X1 int8 | unknown, below X1 | — Hypothese |

## C. What attempt 2 must keep (§8 and §6–§7)

1. **Its own pre-registration**, frozen before any data is written, trained or measured, with the coordinator's check and the
   user's yes (§9 pattern).
2. **A new fresh set,** with new writers or a new brief, sealed by the holder, whose sha256 is published before any model runs on
   it. If the calibration split of A2 is used, the holder splits and seals both parts, and the gate part stays unseen by the author.
3. **The same gate limits unless the user changes them:**
   - safety CP95 ≤ 1 % on the answered questions;
   - use: more correct than P+, exact McNemar p < 0.05;
   - CPU p95 ≤ 300 ms and a model file ≤ 1.2 GB on the production host;
   - the guards: Z13-6 ≤ 6 wrong, the canary, per kind and per language ≤ 10 % with ≥ 30 answered.
4. **§8:** a failure of attempt 2 ends the approach. It is two failures, not three.
5. **One configuration faces the gate.** τ, μ, model sha and seed are frozen before the gate part is opened.

## Proposal: at most three designs, ranked

### 1. X1 with matched calibration and multi-writer none training (recommended)

- **What changes:**
  - **Model:** X1 (multilingual MiniLM cross-encoder). The arm already exists and trained in 4.7 min per seed on the 3070.
  - **Training data:** add none questions from at least two writers other than the teacher, written to the brief's none list and
    split by writer.
  - **τ and μ:** chosen on a calibration part drawn from the same writer process as the gate, by Learn-then-Test at α = 1 % (A2).
    No longer on teacher contrasts.
  - **Optionally**, scoring one rendering only, written into the prereg.
- **Expected safety:**
  - With matched calibration, the gate tests the process τ was fitted on (LTT Theorem 1 under exchangeability).
  - The none answer rate on that process must fall from 7.7 % to about 1 %, so that ≤ 4 wrong come in about 1,000 answered.
  - Larson's OOS+ (+150–250 out-of-scope training queries) raised BERT recall by 19 points. Our recall is 92.3 %, and the rest is
    probably ID-OOS (Zhang et al.).
  - **Hypothese:** a reachable but uncertain reduction. If τ must rise to get there, coverage falls. Use is still very likely to
    pass, as P+ had 5 of 888.
- **Expected latency:** ≈ 220 ms p95, ≈ 110–130 ms with one rendering (B5, Hypothese).
- **What would show it wrong:**
  1. On the calibration part, no τ in the grid passes LTT at α = 1 % with at least 500 answered.
  2. Or the prereg-mandated CPU check of the frozen X1 on dev on the production host gives a p95 above 300 ms.

  Either stops the attempt before the gate is opened. The pre-gate stops should be written into the prereg so they do not count as
  a gate failure; that is for the user to decide.
- **CPU cost on the workstation:**
  - candidate building and X1 scoring of about 1,200 calibration items: about 3 min per seed, X1 runs at ~0.12 s per question;
  - the LTT grid: seconds.
  - Training is on the 3070, about 5 min per seed.
  - All of it under MemoryMax 8G and 4 threads, one heavy process.
  - Writing the new items needs writer runs: an external service needs the user's yes, as Codex did in attempt 1.

### 2. X1 with a separate scope gate before the ranker

- **What changes:** design 1, plus a binary in-scope classifier on the question alone, ahead of the candidate ranking. It is either
  a fine-tuned head on multilingual MiniLM, or Mahalanobis distance on its embedding (Podolskiy et al.). Its threshold is also
  chosen by LTT on the calibration part. An answer needs both the gate and τ.
- **Expected safety:**
  - Two independent chances to decline.
  - Evidence is mixed: Mahalanobis cut CLINC150 FPR@95 from 11.6 to 6.8 (RoBERTa), but Larson's oos-binary did not beat oos-train,
    and ID-OOS is the hard case (Zhang et al.).
  - **Hypothese:** better than design 1 on extra-condition and negation questions only if the gate sees the question's form, which
    a question-only encoder can.
- **Expected latency:** design 1 plus one encoder pass of the question, ≈ +10–20 ms (**Hypothese**, one sequence against 10–18
  pairs).
- **What would show it wrong:** the same calibration stop as design 1, or on calibration the gate declines more in-scope questions
  than it saves none answers (coverage loss > none-answer reduction).
- **CPU cost on the workstation:** a Mahalanobis fit is one pass over the training questions (minutes). A fine-tuned head is a
  short GPU run on the 3070.

### 3. X2 int8 with one rendering, and the safety changes of design 1

- **What changes:** keep mDeBERTa, apply int8 dynamic quantization (ONNX Runtime's recommendation for transformers), score one
  rendering, re-choose τ on the quantized model with matched calibration.
- **Expected safety:** as design 1 at best. Q8BERT documents a 9-point loss for post-training dynamic quantization, and our
  0.9995 threshold is sensitive to score shifts. **Hypothese:** riskier than design 1.
- **Expected latency:** 996 ms → ≈ 500 ms with one rendering (B5). int8 must then give at least 1.7× more, with no verified source.
  **Hypothese:** marginal.
- **What would show it wrong:** the quantized model on dev at the production host still above 300 ms p95, or its dev pick changes
  by more than a few answers from the float model.
- **CPU cost:** quantization and a dev re-score on the workstation, ~20 min (X2 at ~0.56 s per question).
- **Ranked last:** it has the least margin on both failure points.

## Sources read

- Primary sources, arXiv abstract and full text, 2026-12-24:
  - 1705.08500, 2208.02814, 2110.01052, 2006.09462;
  - 1909.02027, 1812.04606, 2010.03759, 1911.11132, 2101.03778, 2106.04564;
  - 2002.10957, 2108.13897, 2111.09543, 2402.05672, 1910.06188, 2004.12832, 1905.01969.
- Model cards: microsoft/Multilingual-MiniLM-L12-H384 and cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 on huggingface.co.
- onnxruntime.ai quantization docs.
- PyTorch dynamic-quantization tutorial: not readable, so nothing is taken from it.
- Venues are confirmed only where a source states them:
  - ACL 2020: the arXiv comment of 2006.09462;
  - ICLR 2019: the paper header of 1812.04606;
  - NeurIPS 2020: the paper text of 2010.03759.

  Every other venue named here is from memory and **unverified**.
