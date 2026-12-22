# PROPOSAL CT S2 (revised Z12 stage) — DRAFT for the user's decision, nothing started

Written 27.11.2026 after part B was scored (RESULT_CT_S1B.txt) and after the research step (DIARY.md, section "Research after
part B": 11 primary sources with their reading status). Not a prereg. A prereg is written and frozen only after the user decides.

## What part B did and did not show
- Shown: Qwen3-0.6B + LoRA, writing a clingo program that the solver runs, beats writing the derivation itself by a wide margin
  (H1B, H2B). By the exploratory trace check the gap is even larger than the frozen score says: at depth 7 only 2–16 % of D's
  items have a valid derivation, while G's solved programs equal the gold program in ≥ 98.9 % of cases.
- Not shown: formalization or reasoning. The problem text already states every rule and the goal chain. In the sym surface that
  is nearly clingo syntax, in the nl surface one fixed sentence per rule. G only transliterates: training loss is 0.0000 from
  about step 50, and "depth" is just the length of the chain to copy. Repair (H3B, H4B) could not be tested, because the first
  try was already at 97–99 %.
- The literature puts the real difficulty in the NL → formal step: semantic-parsing errors (LINC §5.1, L1/L2), and wrong but
  satisfiable formulas that no solver flags. SatLM Table 4 shows the second as the largest error class on GSM-Sys (20.6 %) and
  GSM (21.2 %), but not on Clutrr, where UNSAT (15.5 %) is larger than Incorrect (7.7 %). [Corrected 27.11.2026; see the diary.] It names high-level error messages as too weak for repair (Olausson et al.; Chen et
  al.), all-at-once derivations as failing beyond the training depth (ProofWriter, Faith and Fate), and templated data as
  inviting shortcuts (Paradox).

## Proposed changes
1. **Make the model formalize, and keep depth in the solver.**
   - The question no longer spells out the chain. It names a target relation, and the rules define it, including recursion
     (e.g. a transitive relation). Question length is then the same at depths 3, 5 and 7, and depth is work for the solver only.
     This is the clean test of the CT claim "hand depth to the solver".
   - The NL surface gets several paraphrase templates per rule form, and the test uses templates held out from training.
   - Implicit information as in LINC's error classes: pronouns for shared variables, "either … or", "unless" (negation as
     failure), and distractor rules and facts.
   - A second test set comes from a different sampling distribution of the same generator (the Paradox check).
2. **Score validity, not only the answer** (fixes the two flaws named before part B).
   - D: strict trace validity is primary (check_d_traces.py: every step a correct rule instance from facts or earlier steps,
     plus the goal chain). Answer-only is secondary, reported chance-corrected as (p − 1/8)/(1 − 1/8).
   - G: answer plus semantic program correctness. Differential testing runs the generated program against the gold program on K
     random fact sets with clingo, which catches wrong but satisfiable programs. Exact gold match is reported beside it.
3. **Arms.**
   - D: derivation, all at once.
   - D-iter: one derivation step per model call; the checker validates the step and feeds it back. This is the
     solver-in-the-loop per step, after ProofWriter's Iterative model.
   - G: formalize once.
   - GR-info: formalize and repair with INFORMATIVE solver feedback. The feedback names the first goal atom without an instance,
     the rule whose body never matches, or a small fact set where the program and the question disagree.
   - GR-perm: the same repair with another item's feedback (the control the literature lacks; it is kept).
4. **Difficulty calibrated before freezing.** In an unscored pilot, choose generator settings so that G's first try solves about
   40–70 % at depth 5. Then repair has room, and H3/H4 have power. Part B's ceiling must not recur.
5. **Optional second round (ToRA "output space shaping")**: sample k programs per training item from the round-1 model, keep the
   solver-verified ones, correct the wrong ones from the gold program, and retrain. ToRA reports +3.4 to +4.0 points, with
   "greater benefits for smaller models". This would be a separate, later decision.

## Hypotheses to freeze later (sketch)
- H1: depth 7, held-out templates — G "none" > D on validity (trace-valid vs semantically correct program).
- H2: D-iter > D on trace validity at depth 7.
- H3: GR-info > GR-perm on the items whose first try failed.
- H4: G's validity at depth 7 is not more than a stated margin below depth 3 (equivalence test; "depth goes to the solver").
- Statistics as in part B (seed 0 McNemar + Holm, replication in seeds 1–2), plus the undertraining guard.

## Order, compute, decisions for the user
- The standing rule "training hypotheses first on the from-scratch small model (10 seeds), then Qwen" conflicts with part A: the
  small model could not write the notation at all (G 0.7 of 300 at depth 7). Proposal:
  - the generator, scorers and difficulty pilot first, with no training;
  - the small model only for D and D-iter;
  - G, GR-info and GR-perm on Qwen.
  The user decides.
- Compute (part B measured): about 1.6–1.9 h per run on the RTX 3070 and about 1.4 × that on the RTX 3060. D-iter's eval needs
  one call per step, so it is slower; it is measured in the pilot. 5 arms × 3 seeds = 15 runs, about 30 GPU hours.
- Decisions needed:
  1. the scope (the full list above, or a subset);
  2. the order question above;
  3. GPU time, through the coordinator.
