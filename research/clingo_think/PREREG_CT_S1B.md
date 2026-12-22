# PREREG CT S1 part B — Qwen3-0.6B + LoRA: derive vs write clingo vs write + repair (goal Z12)

Status: FROZEN when its sha256 is in PREREG_CT_S1B.sha256 and committed. Written 25.11.2026 (date -u) after the user's decision
"Part A + Qwen in parallel" (relayed by the coordinator). Nothing trained for part B; no part-A result exists at freezing time.
Plan: PLAN_CT.md. Part A: PREREG_CT_S1.md + Amendments 1 and 2. S0: PREREG_CT_S0 (3234659), result b278cf7.

## Independence from part A, and how the two are compared later
Part B runs in parallel with part A and is frozen before any part-A result exists. Nothing in part B depends on part A's outcome:
its own hypotheses, tests and decision rules stand alone. The two parts share the test ITEMS: part B's `-sym` test items are
exactly part A's testI/testD5/testD7 items (same problem text, same facts, same answers); part B adds the same items in English
(`-nl`). After both are scored, one descriptive table puts them side by side — solved share per arm on the sym test items at
depth 5 and 7: part A mean over seeds 0–9 (4.84 M, from scratch), part B seeds 0–2 (Qwen3-0.6B + LoRA). No joint test. Reading
rules, stated now (hypotheses, H): G > D in both parts → handing derivation to clingo helps at both scales; only in B → the
pretrained model is needed to write the notation; only in A → the LoRA recipe (1 epoch) is the limit, not the idea.

## Question
Trained with the same LoRA recipe on the same 10,000 items of depth 1–3, does Qwen3-0.6B solve unseen depth-5 and depth-7 deductions
more often when it writes a clingo program (clingo derives) than when it writes the derivation itself? Does repair training make it
use the solver's report?

## Data (s1b.py data; built from part A's frozen data, DATA_S1A.sha256)
- Train: part A's items train-0 … train-9999; surface alternates (even index sym, odd index nl; nl rendered from the sym problem by
  ct_items' nl_atom/nl_rule/nl_goal). Arms:
  - **D** — target: the derivation trace (one `use` line per goal literal, then `answer: eN`): the trained counterpart of S0's
    prose arm (Pcot); the model derives itself.
  - **G** — target: the rules and the goal rule as a clingo program; the evaluator appends the item's facts AFTER the program.
  - **GR** — part A's GR rows of the same 10,000 items (4,987 repair rows: problem + masked mutant + label-free clingo report →
    gold G; the rest G rows), the problem part in the item's surface (9,994 rows).
- Test: part A's testI (depths 1–3), testD5, testD7 (300 items each), each in sym and nl → 1,800 items.
- The sha256 of every built file goes into DATA_S1B.sha256 before the first run; the token audit (s1b.py audit) is part of it.

## Training (s1b.py train = research/symbolic_regression/z3/z3q.py cmd_train, unchanged; only the rows are CT's)
Qwen/Qwen3-0.6B at revision c1899de289a04d12100db370d81485cdf75e47ca, chat template with thinking off, LoRA r 16 / α 32 / dropout 0
on q,k,v,o,gate,up,down, AdamW lr 2e-4, 5 % warm-up then cosine, 1 epoch, effective batch 16 (micro 1 × 16), fp32, loss on the
assistant tokens only; seeds 0, 1, 2 for each arm (9 runs). Image with torch 2.7.1+cu128, transformers 5.23.0, peft 0.21.3,
clingo 5.8.3 on the RTX 3070.

## Evaluation (s1b.py eval)
Greedy, thinking off, batch 16. Budget per call = 2 × the longest gold target of the arm in Qwen tokens over training and test files
(the rule of part A's Amendment 1; audit on the built data: D 412, G 478, GR 478 tokens); a call that reaches it fails. D: the last
`answer: eN`. G: "none" (one call) and "rep" (up to 3 calls). GR: "none", "rep", "perm" — exactly part A's conditions (label-free
report in S0 wording; the failed program masked 30 % with seeded positions; "perm" shows a report drawn from the first-call reports
of other items of the same test file). clingo per call in a separate process, 10 s. Solved = exactly one answer equal to the item's.

## Hypotheses (Holm over H1B–H4B; α 0.05)
Primary analysis on seed 0, paired by item, exact two-sided McNemar (binomial on discordant items); a hypothesis HOLDS only if its
Holm-adjusted p < 0.05 in seed 0 AND the same direction (more items solved) appears in seed 1 and in seed 2.
- **S1-H1B (primary):** testD7 (sym + nl, 600 items): G "none" > D.
- **S1-H2B:** testD5 (600 items): G "none" > D.
- **S1-H3B:** testD5 ∪ testD7 (1,200 items): GR "rep" > GR "none".
- **S1-H4B:** testD5 ∪ testD7: GR "rep" > GR "perm".
- Descriptive: every arm on testI; sym vs nl; G "rep" vs "none" (report without repair training); budget hits; error classes;
  training seconds and tokens per run.
- Undertraining guard (as part A): an arm whose seed-0 testI solved share is below 50 % is reported as "not learned in one epoch",
  and a failed H1B/H2B involving it is not read as "cannot extend in depth".
- Prediction stated before data: H1B and H2B hold; H3B, H4B open.

## Compute and execution
RTX 3070 in daytime slots assigned by the coordinator (booked by others 21:30–06:00 UTC). A smoke (arm G, seed 0, 30 steps; 32 items
per test file; NOT scored) measures seconds per step and per evaluated item; the coordinator gets the measured GPU hours before any
scored run. Runner run_ct_s1b_3070.sh: one job at a time in the training image, a hard deadline per slot (a job that does not fit is
not started; a killed job is a technical failure and reruns from scratch), the vision llama-server stopped for the slot if running
and restarted and probed afterwards. Outputs stay on the GPU host's data disk; train_done.json and eval.json come back to the
analysis host.

## Relation to other work (not claimed twice)
Z3 measures reading a prompt rule inside the model (same LoRA recipe, different targets); CT hands the derivation to clingo. The
Z3 test sets are excluded from all CT items (checked when part A's data was built). L1 (rule induction) is not part of S1.
