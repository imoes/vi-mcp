# kit40 desk research: reader+solver against the model's own verdict, with costs

**Status of this file.**
- **When it was written.** It was written on 01.12.2026 (started 13:18 UTC by `date -u`).
  - That is AFTER the prereg (`PREREG_kit40.md`, 5777576a, frozen 30.11.2026 02:08:15 UTC) and its addenda (75c758d1, 362fa7bc,
    73629d3b).
  - It is BEFORE any kit40 answer was read. When it was written, the answers were still being generated on the RTX 3060.
  - The writer opened no answer file, no `results/kit40-*` directory and no score.
- **What it changes.** Nothing in the frozen analysis: no rule, threshold, measure, item or script.
- **What it is for.** It informs the discussion in RESULTS_kit40. Anything it suggests beyond the prereg is labelled
  "post hoc, exploratory" and decides nothing.
- **Why it exists.** The prereg's literature section (lines 24–40) cites primary sources for the seed design only: McCoy et al.,
  Dodge et al. and Juneja et al. For the second part, reader+solver against the model with costs, it cites only our own record
  (I3′ 74:4, kit37 15:0 / 14:0). This file fills that gap.

**How the sources were read.**
- Every source was read from its arXiv HTML version on 01.12.2026, with the version noted below.
- Every quote and number in this file was checked against the downloaded text by `grep`. Where a source is inconsistent with
  itself, the inconsistency is named.
- Section and table numbers are the paper's own.

## 1. The question kit40 asks, in the literature's terms

- **Arm 1 (the model's own verdict).** One fine-tuned model reads the world, writes its Facts and Statements block, and continues to
  the verdict itself.
- **Arm 2 (reader+solver).** The same adapter writes the same block. Generation stops at the end of the Statements line, and the
  seed solver computes the verdict from the atoms.
- **The decisions:**
  - B1 compares accuracy (McNemar, two-sided).
  - B2 compares cost: the median token ratio must be ≤ 0.40 and the median latency ratio ≤ 0.50.
- **What is unusual.** The model is held fixed and only the executor changes. In the papers below, the two arms are usually
  different methods (a prompted LLM with or without a solver), and sometimes different models.

## 2. Sources

### 2.1 Program-aided LM: PAL (Gao et al., ICML 2023, arXiv 2211.10435v2)

- **Method.** A prompted Codex (code-davinci-002) writes Python, and the interpreter computes the answer. Nothing is fine-tuned
  (§2, §4).
- **The ablation closest to kit40's arm 1** (§6, "Is PaL better because of the Python prompt or because of the interpreter?").
  - The same kind of prompt, but the LM must "execute" its own program and write the answer.
  - Result: "This resulted in a 23.2 solve rate on gsm8k, much lower than PaL (72.0), and only 4.5 points higher than Direct."
- **Table 6** (Appendix B): Direct 19.7, CoT 65.6, PaL 72.0, Succinct Code 47.8, LLM Simulating Runtime 23.2.
- **Inconsistency in the source.** 23.2 − 19.7 is 3.5 points, not the 4.5 the text states.
- **Cost.** None reported: no tokens, no latency, no call counts.

### 2.2 Program of Thoughts: PoT (Chen et al., TMLR 2023, arXiv 2211.12588v4)

- **Method.** The same idea as PAL: the LM writes Python (with SymPy), and the interpreter computes. The models are prompted
  (Codex and others), not fine-tuned.
- **Headline.** "PoT has an average performance gain over CoT of around 12% across all datasets" (abstract). The gains are largest
  where LLMs miscalculate large numbers (§3.2).
- **Cost.** None reported.

### 2.3 SatLM (Ye, Chen, Dillig, Durrett; NeurIPS 2023, arXiv 2305.09656v3)

- **Method.** The LM writes a declarative specification, and Z3 solves it. The models are prompted, mainly code-davinci-002
  (§3, §4.1).
- **Solver ablation** (§4.3, Impact of SAT Solver & Declarative Prompting):
  - The same declarative prompt, with three ways to get the answer:
    - SatSymSolver: the solver computes it.
    - SatCotSolver: the LM solves the equations itself in natural language.
    - SatNoSolver: the LM gives the answer directly.
  - GSM-Sys / GSM / Clutrr:

    | Variant | GSM-Sys | GSM | Clutrr |
    |---|---|---|---|
    | SatSymSolver | 69.4 | 71.7 | 68.3 |
    | SatCotSolver | 54.5 | 63.2 | 48.9 |
    | SatNoSolver | 26.6 | 23.7 | 40.7 |

  - Table 2 splits SatCotSolver's errors into planning errors (72.5 / 42.5 / 47.5 %) and execution errors (27.5 / 57.5 / 52.5 %).
  - **Inconsistency in the source.** In the v3 HTML the ablation table has no caption, and the text calls it "Table 4". Table 4 is
    the selective-prediction table.
- **Failure counting** (§3.2, §4.4, Table 4). The solver returns ERROR, UNSAT or AMBIG. These count as not correct in overall
  accuracy, and SatLM abstains instead of falling back.
  - GSM-Sys, ProgLM / SatLM:

    | Row | ProgLM | SatLM |
    |---|---|---|
    | Correct | 43.3 | 69.4 |
    | Incorrect | 52.5 | 20.6 |
    | Error | 4.2 | 2.6 |
    | Unsat | – | 2.4 |
    | Ambig | – | 5.0 |
    | Answered | 95.8 | 90.0 |
    | Selective Acc | 45.2 | 77.1 |

  - §6: the approach "returns the answer in a one-round fashion". Re-prompting on failures is named as future work.
- **Cost.** §4.1 uses fewer samples for some datasets "Due to the high computation cost". No numbers are given.

### 2.4 Faithful Chain-of-Thought (Lyu et al., IJCNLP-AACL 2023, arXiv 2301.13379v3)

- **Method.** The LM translates the problem into a chain that interleaves natural-language comments with symbolic code. A
  deterministic solver runs it (Python, Datalog or a PDDL planner, by task). The models are prompted.
- **Solver ablation** (§6.1). "The external solver relieves the burden of problem solving from the LM."
  - Without the solver, accuracy falls by 50.8 points on GSM8K, 22.9 on Date Understanding and 19.4 on CLUTRR.
  - On SayCan it rises by 2.9.
- **Cost: the only absolute inference cost in this set** (Appendix A):
  - "The inference cost per example is $0 for all Codex models since they are in limited beta period, and $0.01 - $0.03 for
    GPT-3 models depending on the dataset."
  - Inference takes "2-15 seconds" per example with Codex and "1-8 seconds" with GPT-3. The GSM8K test set (1,319 examples) took
    3.5 h and 2.3 h.
  - These are totals for the method. The paper does not compare them with CoT, and it reports no token counts.

### 2.5 Logic-LM (Pan et al., Findings of EMNLP 2023, arXiv 2305.12295v2)

- **Method.** Problem formulator (LLM) → symbolic reasoner → result interpreter.
  - The solvers are Pyke (LP), Prover9 (FOL), python-constraint (CSP) and Z3 (SAT).
  - The models are ChatGPT, GPT-3.5 and GPT-4, all few-shot. Fine-tuning is named only as future work (Limitations).
- **Fallback** (§4.1): "For these un-executable cases, we fall back on using chain-of-thought to predict the answer."
  - Logic-LM's headline accuracies (Table 2) therefore mix solver answers with CoT answers whenever the formulation does not run.
- **Execution rate** (§4.2, Table 3). Exe_Rate is "the percentage of symbolic formulations that are executable by the corresponding
  symbolic solver".
  - "Exe_Rate only reflects the grammar correctness of the logical form."
  - GPT-4 reaches near 100 % on the synthetic sets but "79.9% and 32.6%" on FOLIO and AR-LSAT.
  - The authors note that the synthetic sets' high rate "is somewhat anticipated, given that their problems are mostly
    synthetically generated, limiting language variability."
- **Cost.** None reported. ProofWriter was subsampled "To reduce overall experimentation costs".

### 2.6 LINC (Olausson et al., EMNLP 2023, arXiv 2310.15164)

- **Method.** The LLM is a semantic parser to FOL, and Prover9 decides. Majority voting over K = 10 samples filters out syntax
  errors (§2, §3).
  - The models are StarCoder+ (15.5B, run locally), GPT-3.5 and GPT-4.
  - The authors fine-tune nothing.
- **Error profile against CoT** (§5.2, GPT-4 on FOLIO).
  - "Compared to CoT, LINC has worse recall but better precision on True/False predictions."
  - LINC predicts Uncertain 57 % of the time, CoT 41 %.
  - Precision is 93 % against 81 %, recall 60 % against 75 %.
  - "2% of predictions" threw an error.
- **Cost** (§8, Limitations, "Computational costs"). The cost is named, not measured:
  - The approach "requires non-trivial resources": costly API requests, or dedicated GPUs for StarCoder+.
  - "Especially as we use majority voting, many generations must be made for each query".

### 2.7 LoGiPT (Feng et al., arXiv 2311.06158v1): the fine-tuned alternative

- **Method** (§3). 13B models (Vicuna-13B, CodeLlama-13B) are fine-tuned on solver traces so that they emulate the solver
  themselves. The traces come from GPT-4 parses run through an instrumented Pyke.
- **Argument against pipelines** (abstract). "any parsing errors will inevitably result in the failure of the execution of the
  external logical solver and no answer to the logical questions".
  - Table 1: prompted 13B models parse successfully in only 17.00 % (Vicuna-13B) and 71.33 % (CodeLlama-13B-Instruct) of
    ProofWriter cases.
- **Result** (Table 2). ProofWriter / PrOntoQA:
  - LoGiPT (CodeLlama-13b-hf): 89.50 / 95.60.
  - LogicLM (gpt-4): 79.66 / 83.20.
- **Cost.** None reported for inference. Training took 8 × A100-80G for 12 hours (§4.3).
- **Confound.** The comparison changes the model and the training at once: a fine-tuned 13B model against a prompted GPT-4
  parser. It does not separate "fine-tuned model executes" from "solver executes".

### 2.8 Cost literature

See §4. A separate search looked for any paper that measures the tokens, latency, calls or compute of a solver or program
pipeline against an end-to-end answer.

## 3. What follows for kit40 (discussion only; the frozen rules decide)

1. **kit40's contrast has the shape of PAL's §6 ablation and SatLM's solver ablation.**
   - In those, one formulation is fixed, and only who executes it changes. Every such ablation found here favours the solver by a
     wide margin:
     - PAL: 72.0 against 23.2.
     - SatLM: 69.4 against 54.5 (SatCotSolver) and 26.6 (SatNoSolver).
     - Faithful CoT: −50.8 points on GSM8K without the solver.
   - **Limits on that evidence.** All of it comes from prompted LLMs that were never trained to execute, on arithmetic or
     relational tasks.
   - **What is different in kit40.** Our adapters were trained on solver-checked verdicts. Arm 1 is therefore a trained executor,
     not an untrained one.
   - **Hypothesis.** The gap between the arms is smaller than in the literature. Our post hoc record points the same way as the
     literature: I3′ 74:4 and kit37 15:0 / 14:0, all favouring the solver.
2. **The fine-tuned-executor literature (LoGiPT) points the other way, but it is confounded.**
   - It compares a fine-tuned 13B emulator with a prompted GPT-4 parser.
   - kit40 holds the model fixed across both arms. No source read here does that with a fine-tuned model.
   - That is a contribution of the design, and RESULTS_kit40 can say so. It must also say that the 0.6B model and the synthetic
     worlds limit how far the result travels.
3. **Failure counting.** kit40 counts a budget-limited reader answer, or one the solver rejects, as wrong (prereg, arm 2). There
   is no fallback and no retry.
   - That matches SatLM's counting (Table 4, abstentions not correct) and its "one-round" pipeline.
   - It differs from Logic-LM, whose accuracies include a CoT fallback (§4.1), and from LINC's vote over 10 samples.
   - So arm 2's accuracy is the no-fallback number. RESULTS_kit40 should not set it beside Logic-LM's Table 2 without saying so.
   - **Post hoc, exploratory.** A Logic-LM-style "solver, else the model's own verdict" combination could be computed from the
     stored answers. It is not pre-registered, it would use both passes (so cost both), and it decides nothing.
4. **Execution rate as a separate number.** Logic-LM separates grammar correctness (Exe_Rate) from semantic correctness (Exe_Acc).
   - The prereg already reports the reader's finish classes, the solver errors and facts_exact. Those are the counterparts of
     Exe_Rate and of the parse's semantic accuracy.
   - The discussion can use Logic-LM's warning: a near-100 % rate on synthetic text "is somewhat anticipated". kit40's worlds are
     synthetic too, though written by an independent sampler.
5. **Error direction.** LINC shows that a solver pipeline can trade recall for precision: more Uncertain, fewer wrong True/False
   answers (§5.2).
   - kit40's gold has four values (b, t, f, n) plus "none".
   - The prereg reports the discordant counts. Where they fall by gold value is descriptive and post hoc, and it decides nothing.
     It would show whether the two arms fail in different directions, as LINC's do.
6. **Cost: kit40 measures what the literature names but does not measure** (see §4).
   - The B2 thresholds (0.40 tokens, 0.50 latency) have no external benchmark. They rest on our own calibration (prereg, "Why these
     thresholds"), as the prereg says.
   - Note the direction of cost: in LINC and in self-consistency setups, the solver pipeline costs MORE than one CoT answer,
     because it samples K times.
   - kit40's arm 2 is a single greedy pass that stops early, so it can only be cheaper in tokens. The literature's cost concern is
     about sampling, not about the solver step.
   - The solver's own time is measured on the scoring host and reported separately (prereg, limits). SatLM names solver time as a
     possible cost "when dealing with complex formulas involving quantifiers or nonlinear arithmetic" (§6). kit40's worlds are
     small.

## 4. Cost literature search

**Result.**
- No paper found compares the measured cost of a logic-solver pipeline (NL → FOL/SMT/ASP → solver) with that of a fine-tuned
  model answering directly.
- None of Logic-LM, LINC, SatLM, Logic-LM++ (2407.02514) or LoGiPT reports an inference cost number.
- The measured comparisons that do exist set the solver or program path against prompted or reasoning models. They disagree on
  the direction.

**Measured (each number checked by `grep` against the arXiv HTML text, 01.12.2026, unless marked).**

- **McGinness & Baumgartner, "Large Language Models Imitate Logical Reasoning, but at what Cost?"** (arXiv 2509.12645; the
  HTML text says "accepted for publication in the proceedings of AJCAI2025")
  - **Setup.** Small prompted models (Phi4 14B, Gemma3 12B, Falcon 10B) translate for Z3. They are compared with DeepSeek-R1
    answering end to end. Nothing is fine-tuned.
  - **Table 2** ("Raw Data by model and method"): average tokens, inference FLOPs and accuracy.

    | Model and method | Tokens | FLOPs | Accuracy |
    |---|---|---|---|
    | R1, Normal | 1928 | 1.483×10¹⁴ | 94.3 % |
    | R1, Top Down | 2674 | 2.068×10¹⁴ | 97 % |
    | Phi4 + Z3, 3 examples | 1888 | 5.27×10¹³ | 99.3 % |
    | Phi4 + Z3, 1 example + repair | 1281 | 3.57×10¹³ | 99.7 % |

  - **§4.** The small models with Z3 reach higher accuracy "at approximately 20% of the computational cost of Deepseek".
  - **§3.** "latency was not measured or considered in this study".
  - **Reading.** The token counts are of the same order. The saving comes from the smaller model, not from fewer tokens.
- **Zhao et al., "Automatic Model Selection with Large Language Models for Reasoning"** (arXiv 2305.14333)
  - **Table 3** (ChatGPT, GSM8K, 1,319 items):
    - CoT@15: $33.69, 21.56 M total tokens, 2.72 M generated.
    - PAL@15: $41.64, 27.13 M total tokens, 1.90 M generated.
  - **Reading.** The program path generates fewer tokens but costs more in total, because of its longer prompt.
- **Chen et al., "Steering Large Language Models between Code Execution and Textual Reasoning"** (arXiv 2410.03524)
  - **Setup** (§3.5, "Costs of tokens and runtime"). Tokens count input plus output. Runtime counts LLM inference plus code
    execution.
  - **Appendix Table 4**, turn 1, averaged over several prompted models:

    | Method | Score | Tokens | Runtime |
    |---|---|---|---|
    | All Text | 73.9 | 1015.7 | 11.7 s |
    | All Code | 77.2 | 682.5 | 10.3 s |
    | Code Interpreter | 76.3 | 1045.4 | 19.3 s |

- **Gao et al., "Efficient Tool Use with Chain-of-Abstraction Reasoning"** (arXiv 2401.17464)
  - **What it compares.** This is the only measured comparison found against a fine-tuned model without tools (CoT-FT). Its tools
    are a calculator and Wikipedia search, not a logic solver.
  - **Table 7**, seconds per HotpotQA question, 7B / 70B:
    - CoT-FT: 1.937 / 6.401.
    - CoA: 1.896 / 6.369.
  - **Math.** "CoA is slightly less inference-efficient compared to CoT-FT, likely due to the decoding of additional tokens".
- **Not checked by grep, reported by the search agent from the PDF.** Yue et al., "Large Language Model Cascades with Mixture of
  Thoughts Representations" (arXiv 2310.03094, ICLR 2024), Appendix C.
  - The relative cost of GPT-4 PoT-SC against CoT-SC is 0.745 on GSM8K but 1.402 on DATE and 1.302 on Navigate. The average is
    1.017 (Table 8).
  - Program offloading was cheaper on some tasks and dearer on others.

**Only qualitative or absolute (no comparison):**
- Faithful CoT, Appendix A (§2.4).
- LINC §8.
- SatLM §4.1 and §6.
- SymbCoT (2405.18357, Appendix G): tokens per module, no baseline. Its "solver" is the LLM itself.

**What follows for B2 (discussion only).**
1. kit40 measures a cost ratio that the literature has not measured for this kind of pipeline with a fine-tuned model. The B2
   thresholds remain internal calibrations, as the prereg says.
2. The literature's two opposite findings both apply only to sampling or prompt length:
   - a program path generates fewer tokens (GSM8K, All Code);
   - a program path costs more in total (longer prompts, more samples).

   kit40 has neither confound. Both arms get the same prompt and one greedy pass, and arm 2 is the prefix of arm 1 when
   `identical_block` holds. A token ratio below 1 is therefore expected by construction; the open question is how far below.
   This is why the prereg's threshold is 0.40, not 1.
3. **Latency.** The solver's wall time is part of arm 2's latency (prereg, Costs per item). McGinness & Baumgartner measured Z3's
   time and left it out as negligible (§3.2, Appendix 0.B, reported by the search agent and not checked here). kit40 measures the
   seed solver's wall time per item instead of assuming it.

## 5. Limits of this research

- **Selection.** §2 reads seven papers in full: the six the coordinator named, plus LoGiPT as the fine-tuned counterpart. §4
  comes from one targeted web search.
  - Neither part is a systematic review.
  - The search agent did not check FrugalGPT, Divide-and-Translate, LogicAsker or the 2025–26 surveys.
- **Version.** Only the arXiv HTML versions were read. The published versions may differ; LoGiPT's NAACL 2024 version was not
  checked.
- **Setting.** Every source works on public benchmarks with prompted models of 13B parameters or more, apart from LoGiPT's
  fine-tuning. None uses LoRA on a 0.6B decoder or a four-valued duty logic.
