# PREREG CT S0 — headroom: prose vs. thinking in clingo, untrained Qwen3-0.6B, family D

Status: FROZEN when its sha256 is in PREREG_CT_S0.sha256 and committed; written 24.11.2026 (date -u) before any scored item was
generated or run. Plan: PLAN_CT.md. Coordinator's decision 24.11.2026: start CT with S0 on family D, no training.

## Question
Without any training, how often does Qwen3-0.6B solve a multi-step deduction (a) in prose with thinking, (b) by writing a clingo
program that clingo runs, with and without label-free solver feedback, and (c) by writing the program and stating its result
itself? Where, by depth and surface, does the clingo route sit between 10 % and 90 % (the "edge of competence" for S1/S2)?

## Items (ct_items.py)
- Family D, generator research/symbolic_regression/z3/gen_traces_synth.py (imported, frozen in Z3), arm "ctx", CT library seed
  `ct:lib:s0a`, item seeds `ct:D:s0a:<depth>`; depths 1, 2, 3, 5, 7; 10 base items per depth = 50 base items, each in two
  surfaces (sym, nl) = **100 items** (size set by the measured throughput: about 10 min per item for four arms, two processes → about 8 h).
- Determinacy: every base item's gold program (facts + rules + goal rule) gives exactly one answer with clingo, equal to the
  generator's answer; otherwise dropped and counted.
- Overlap: dropped and counted if its prompt or its (facts, goal) equals an item of the Z3 test sets (data_z3: testI, testCF,
  testD, testCFN, testCFU; data_z3.sha256 sha256 0a38e1ca01f909ff…).
- Command: `ct_items.py ITEMS_S0A.jsonl --per-depth 10 --seed s0a --z3-tests <sr-binder>/research/symbolic_regression/z3/data_z3`.
  The items file's sha256 is recorded in DIARY.md before the first run.

## Arms (ct_s0.py; one worked example per arm, the same tiny problem, answer checked by clingo at start-up)
| arm | thinking | what is scored |
|---|---|---|
| Pcot | off | the last `answer: eN` line after step-by-step prose (worked prose example) — the primary comparison: same decoding mode as the C arms, only the language of the reasoning differs |
| P | on | the last `answer: eN` line (Qwen3 thinking mode); secondary |
| C1 | off | clingo's single answer after at most 3 calls with label-free feedback (syntax error, unsat, no answer, several answers, several models, timeout); never the gold |
| C0 | — | the first call of C1 (same generation), no feedback |
| C1sim | off | the stated `answer: eN`; the program is also run (program_correct) |

## Decoding and budget
- Greedy decoding (do_sample False), fp32, CPU, 4 threads per process, 2 processes (shards 0/2, 1/2), each in systemd-run with a
  MemoryMax.
- Total generation budget **1,536 new tokens per item and arm** (C1: summed over its calls). A generation that reaches its budget is
  flagged budget_hit and the arm FAILS the item. Rationale: equal token budget is part of the question (H1); the budget-hit rate is
  reported per arm.
- Sampling and pass@k are NOT part of S0 (measured throughput ≈ 6.5 new tokens/s per process on this CPU: pass@k is not affordable);
  they move to a later S0b on a GPU or the teacher host.
- clingo: per call a separate process, 10 s wall clock, 2 GB address space.

## Environment
Python 3.12; torch 2.15.0+cpu, transformers 5.24.1, tokenizers 0.23.3, clingo 5.8.3; model Qwen/Qwen3-0.6B snapshot
c1899de289a04d12100db370d81485cdf75e47ca; code = this commit (ct_items.py, ct_s0.py, clingo_run.py).

## Solved
`correct` = the arm's final answer equals the item's answer (exactly one entity). No answer, several answers, budget hit, error →
not solved.

## Hypotheses and tests (all on the 100 items, paired by item; exact two-sided McNemar = binomial test on discordant pairs, α 0.05)
- **S0-H1 (primary):** C1 solves more items than Pcot.
- **S0-H2:** C1sim's run program is correct more often than C1sim's stated answer (the solver, not the notation, carries the gain;
  PAL §6 analogue).
- **S0-H3:** C1 solves more items than C0 (feedback helps without training).
- **S0-H4 (secondary):** C1 solves more items than P (thinking mode) at the same 1,536-token budget. Its budget-hit rate is
  reported next to it; if P hits the budget on more than half of the items, H4 is read as "thinking does not fit the budget",
  not as "prose reasoning is worse".
- Holm correction over H1–H4.
- Prediction stated before data: H1 holds, and the gap C1 − Pcot grows with depth (descriptive, per depth).

## Descriptive (no test)
Accuracy per arm × depth × surface; budget-hit rate; tokens and seconds; for C arms the class of each failed call (syntax, unsat,
no answer, several answers, several models, timeout); rounds used; the cells where C1 accuracy lies in (0.1, 0.9).

## What S0 decides
- H1 holds → the clingo route has headroom where prose has none; S1 trains formalisation, starting at the depths/surfaces with C1
  in (0.1, 0.9).
- H1 fails (C1 ≤ Pcot) → the 0.6B cannot write the programs untrained; S1 must first teach the notation (SFT on gold programs) before
  any comparison, and the small-model line starts there.
- H2 fails → stating the program's result is as good as running it; the claim "the solver carries the gain" is dropped for this
  model.
- H3 fails → label-free feedback does not help an untrained model; S1 adds repair traces.

## What S0 does not claim
Nothing about trained models, nothing about other families (T, K, I, Q), nothing about sampling (pass@k). One model, one seed of
items, greedy.

## Smoke (not scored)
Before freezing, 3 development items (seed dev0, never scored) were run to measure throughput. Their results are in DIARY.md and
do not enter any test. The smoke showed the thinking arm reaching the budget on its first two items while re-reading facts;
that is why Pcot was added as the primary prose arm BEFORE any scored item. Its first instruction produced only a direct
answer (5 tokens); it was changed to explicit step-by-step prose (one line per goal literal) before any scored item.
