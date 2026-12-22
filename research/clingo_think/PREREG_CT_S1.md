# PREREG CT S1 part A — does a small model trained to WRITE clingo reach deeper deductions than one trained to DERIVE? (goal Z12)

Status: FROZEN when its sha256 is in PREREG_CT_S1.sha256 and committed. Written 25.11.2026 (date -u) after the user's go for part A
("Part A + Qwen in parallel", relayed by the coordinator 25.11.2026). Nothing trained; the scored data are generated AFTER the freeze
with the seeds below and hashed before the first training run. Part B (Qwen3-0.6B) is its own prereg, PREREG_CT_S1B.md.
Plan: PLAN_CT.md. Previous stage: PREREG_CT_S0 (3234659), result b278cf7.

**Correction of the draft (e89227e):** the draft said "about 10 M parameters". Measured with the frozen code and the smoke vocabulary
(216 types): 4,849,664 parameters at d 256, 6 layers, 8 heads. The size stays (W-lab sizes); the number was wrong.

## Why this stage
- S0 (A): untrained Qwen3-0.6B, 5/100 deductions by writing clingo vs 16/100 in prose; no edge of competence for RL.
- R2-small Part B (A): a 0.83 M model trained on derivation traces solves 16.6 % in distribution and 0 % at unseen depth 4–5.
- Sources read in full text (B): TinyGSM 2312.09241 (SFT on Python solutions: a 125 M model reaches 63.1 % GSM8K); LLASP 2407.18723
  (SFT of Gemma 2B on template (spec, ASP) tuples; evaluation adds the instance facts to the generated rules); CYCLE 2403.18746
  (repair training on problem + faulty code + execution feedback, Past Generation Mask, 350 M–3 B, up to +63.5 %); CoCoS 2505.23060
  (small models do not self-correct by prompting); LogicLLaMA 2305.15541 (SFT on perturbed pairs with corrections); Olausson et al.
  2306.09896 (repair bounded by feedback quality); Yue et al. 2504.13837 (RLVR does not extend the base model, SFT/distillation can).

## Question
Trained on the same items of depth 1–3, does a model whose target is a clingo program (clingo derives) solve deductions of unseen
depth 5 and 7 more often than a model whose target is the derivation itself? Does a model also trained on repair rows use the
content of the solver's report?

## Data (s1a_data.py, seed `s1`)
- Family D, surface sym only (a from-scratch model has no English). Generator research/symbolic_regression/z3/gen_traces_synth.py
  (imported), arm "ctx", CT library seed `ct:lib:s1`, item seeds `ct:D:s1:<split>:<depth>`.
- Splits: train 20,000 (depths 1, 2, 3 in turn), dev 300 (1–3), testI 300 (1–3, new worlds), testD5 300 (depth 5), testD7 300
  (depth 7). Every item checked with clingo to have exactly one answer; an item whose prompt or (facts, goal) occurs in an earlier
  split, in the S0 items (items_s0a.jsonl) or in the Z3 test sets (data_z3) is dropped and counted (build_stats.json).
- Command: `s1a_data.py DATA --seed s1 --train 20000 --dev 300 --test 300 --z3-tests <data_z3> --s0-items <items_s0a.jsonl>`.
  The sha256 of every produced file goes into DATA_S1A.sha256 before the first training run.

## Arms (training target for the same problem text; one from-scratch model per arm and seed)
| arm | target | scored answer |
|---|---|---|
| **D** | the R2-small derivation trace (one `use` line per goal literal, then `answer: eN`) | the last `answer: eN` |
| **F** | the full gold program: facts, all prompt rules (incl. the two distractors), goal rule, `#show answer/1.` | clingo's single answer |
| **G** | the gold program without the facts; the harness appends the item's facts AFTER the program | clingo's single answer |
| **GR** | 10,000 G rows + 10,000 repair rows built from the OTHER 10,000 train items: problem + a one-edit mutant of the gold G program (drop a rule, swap a base predicate, unsafe variable, syntax slip, wrong start entity) with 30 % of its tokens replaced by `MASK` + the label-free clingo report of the unmasked mutant (program first, facts after) → the gold G program. Mutants whose run gives exactly one answer are not used (they cannot be reported without the gold). | as G |

## Training (s1a_train.py; the R2-small loop of r2train_h.py)
GPT of research/symbolic_regression/z3/gpt.py (pre-LN, RoPE), d 256, 6 layers, 8 heads, trained from scratch; vocabulary = union of
the tokens of all arms' training files and all eval files plus `MASK`, identical for all runs; sequence `<bos> prompt <sep> target
<eos>`, loss on target and `<eos>` only; AdamW lr 1e-3, weight decay 0.01, 5 % warm-up, cosine to 0 over **10,000 steps**, batch 32,
clip 1.0, fp32; seeds 0–9 for every arm (40 runs). Same steps and batch for every arm; target lengths differ (reported).

## Evaluation (s1a_eval.py)
Greedy; budget per call = 2 × the arm's longest training target in tokens; a call that reaches it fails. clingo per call in a
separate process, 10 s. Conditions:
- D, F: one call.
- G: "none" (one call) and "rep" (up to 3 calls with the S0 report wording; the repair prompt shows the failed program masked like
  in training, mask positions seeded per (item, round)).
- GR: "none", "rep", and "perm": the same loop, but the report shown is drawn (seeded) from the first-call reports of OTHER items of
  the same test file; the model's own run still decides when to stop.
Solved = exactly one answer, equal to the item's answer. Per run and test file: solved count.

## Hypotheses (paired by seed 0–9; exact two-sided Wilcoxon signed-rank on per-seed solved counts, α 0.05, Holm over H1–H4)
- **S1-H1 (primary):** testD7: G ("none") > D.
- **S1-H2:** testD5: G ("none") > D.
- **S1-H3:** testD5 ∪ testD7: GR "rep" > GR "none".
- **S1-H4:** testD5 ∪ testD7: GR "rep" > GR "perm".
- Descriptive: F vs G; G "rep" vs G "none" (report without repair training: the test-input effect of the 2×2); all arms on testI;
  budget hits, error classes, target lengths.
- Prediction stated before data: H1 and H2 hold; H3 and H4 open.

## What part A decides
- H1 fails → handing derivation to clingo does not help a from-scratch model reach deeper deductions; reported to the user, and
  Z12's design is revised with the user before any further stage.
- H1 holds → evidence that the clingo route extends in depth where the derivation route does not (R2-small); together with part B.
- H3/H4 fail → the small model does not use the report's content; repair goes to RL (S2) instead of SFT.

## Compute and execution
The 40 runs execute on the user's RTX 3060 through the kit repository (synthetic data only, scanned before the push); evaluation
runs there too (clingo 5.8.3 via pip). A smoke run (one arm, 200 steps) precedes the full queue and is not scored. The measured
GPU hours are reported to the coordinator.

## Relation to other work (not claimed twice)
Z3 measures reading a prompt rule inside the model; CT hands it to clingo. L1 (rule induction) is not part of S1; g8g stays unopened.
R2-small Part B is the D baseline at 0.83 M; S1's D arm re-measures it at 4.85 M on CT's items.
