# Z18 stage 1: prior work on a written vocabulary (research notes before the prereg)

2026-12-17. These notes are for PREREG_Z18V (DRAFT). Each paper was read in full by a reader subagent in this session. Its report
gave the sections, tables and quotes behind every claim below. I have not checked figures, and quoted numbers marked (check) need a
look at the PDF before any paper text cites them.

## Reading state

| paper | version | read | not read |
|---|---|---|---|
| Thatikonda, Han, Buntine, Shareghi, arXiv 2409.16461 ("Strategies for Improving NL-to-FOL Translation with LLMs", ProofFOL) | v1 (only version) | HTML in full: body, Tables 1–9, Appendices A–H | figure images (the predicate format examples, Figs. 4, 7, 8; Fig. 2 values) |
| Thatikonda, Han, Buntine, Shareghi, arXiv 2601.09446 ("Improving Symbolic Translation of Language Models for Logical Reasoning"), the paper's ref [122], the bar of Z18 | v1 (only version) | HTML in full: §§1–7, Limitations, Appendices A–G, Tables 1–6 | figure images (Fig. 4 verifier numbers), reference list; the text passed a small model, so quotes need a check |
| Vossel, Mossakowski, Gehrke, arXiv 2509.22338 | v2 | HTML in full: §§1–5, Tables 1–7, references | v1, PDF; one number reconstructed across a fetch boundary (check) |

## What each paper does with a vocabulary

- **2409.16461.** One LoRA model writes the problem's predicates first, then the FOL of each statement with the predicates and the
  earlier FOLs in context ("incremental").
  - Benchmarks: FOLIO, ProofWriter, ProntoQA; no ProverQA.
  - It defines **no predicate-quality metric** and has **no oracle, wrong or shuffled vocabulary control**.
  - Its only with/without comparison (Table 2, LLaMA-2 13B, FOLIO 22.66 → 32.02) is confounded with a 7× to 20× data augmentation.
    The paper says so only implicitly.
  - Error classes named qualitatively (Appendix F): synonyms split into separate predicates; arity used inconsistently across
    statements.
- **2601.09446** (the 4B bar of Z18).
  - Stage 1: P̂ = argmax p(y | S); stage 2: FOL(S) given P̂. Same model for both stages.
  - An in-context 4B verifier fixes arity inconsistency.
  - **Metrics** (§4.2): coverage = |P_x ∩ P_y| / |P_y| (recall-like) and usage = |P_x ∩ P_y| / |P_x| (precision-like). P_x is the
    stage-1 list and P_y the predicates the model's own FOL uses. **Matching rule not specified.** Note that this measures
    self-consistency, not agreement with gold.
  - Qwen3-4B on ProverQA-hard: coverage 74 → 78, usage 75 → 79; end-task accuracy 40.80 → 43.00 with incremental inference (Table 2).
  - The gain from predicates first is small. There is no oracle-vocabulary arm.
- **2509.22338.**
  - Predicate conditioning: a **gold**, alphabetically sorted list of predicate **names**. No arity, no constants.
  - Data: MALLS + Willow, sentence level; metric: Z3 equivalence.
  - Flan-T5-XXL: without a list, exact 35.79 / equivalence 38.83 (Table 5). With the gold list, 63.45 / 70.27 (§4.2). With a noisy
    gold list (plus predicates of five other formulas), 62.39 / 69.06 (Table 7).
  - **With a list predicted by a trained first-step model (Exp. 5): 25.96 / 28.26, below no list at all.** With predicate
    matching, 35.11 / 38.95 (check).
  - The authors name predicate extraction as the main bottleneck. They report no precision, recall or F1 for the extractor.

## What this means for stage 1

1. **The oracle gap is known to be large, and a predicted vocabulary can be worse than none.** 2509.22338's predicted list lost
   10 points against no list, at sentence level and in another data regime. So stage 1 can fail in both directions, and a
   falsifier is meaningful. B (RESULT_Z18INV) is the problem-level analogue of their gold-list arm, with arity and constants.
2. **Nobody in these three papers has the controls we have.** K (retrained on shuffled vocabularies) and a written vocabulary from
   another item are new. 2409.16461's and 2601.09446's with/without comparisons have neither.
3. **Metric.** No paper gives a vocabulary-vs-gold F1 with a stated matching rule.
   - 2601.09446's coverage/usage is self-consistency; 2509.22338 uses a Levenshtein ≥ 0.6 mapping (details unspecified).
   - We must define our own and freeze it: exact match on canonical `(name, arity)` and on canonical constants, micro-averaged.
     A lenient match goes beside it, reported only.
   - Names: our reader is scored by the solver, which needs **consistency within an item**, not gold names. So F1 against gold is
     descriptive, and accuracy decides.
4. **Comparability.** B's 52.0 % on ProverQA-hard (oracle, 1.7B) is above 2601.09446's 43.00 % (Qwen3-4B), but it uses gold
   names. Only a written-vocabulary arm can be compared with the bar, and even then the pipelines differ (Prover9 vs our clingo
   check, silver vs our training targets).
5. **⊕/∨.** None of the three papers addresses the connective swap that is now B's dominant error. It stays a separate question.
