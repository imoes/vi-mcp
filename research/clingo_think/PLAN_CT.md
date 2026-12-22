# PLAN CT — thinking in clingo (DRAFT, not frozen, nothing run)

Author: session-af, 24.11.2026 (date -u). Branch clingo-think of vi-mcp-sr-binder (coordinator's decision, 24.11.). User instruction 24.11.2026: "mein nächster Ansatz war, in clingo das Reasoning zu
betreiben. Denke dir eine Versuchsanordnung aus, wie wir diese Fähigkeit erlernen können."
Leitsatz 13.11.2026 (VI erkenntnis:10ce70c0): "clingo ist die Sprache für LLMs".

## 1 Question
Can a small model learn to do its reasoning AS a clingo program — formalize the problem (facts, rules, constraints, query), let
clingo derive, read the answer set, and revise on the solver's feedback — and does that beat reasoning in prose at the same token
budget on problems deeper and newer than anything in training?

The skill to be learned is NOT derivation (that stays with clingo; R2-small B–G and Z3-2 show models do not derive reliably:
0.73 per step, 84 % template errors) but three things:
- **F formalize:** text or facts → a clingo program whose answer sets are the right ones;
- **R read:** answer set / UNSAT / several models / syntax error → the next step;
- **V revise:** change the program after feedback (repair), and stop when it is right.

## 2 Why we expect it to work (sources; full texts read earlier, VI insight:e216ac80, insight:0d0f4c3c)
- Solver instead of text execution: PAL 72.0 vs 23.2 (§6), SatLM 69.4 vs 54.5 (Table 2), LINC FOLIO 56.0 vs 41.8.
- Feedback loops raise executability but accuracy stagnates (Logic-LM §4.4) → measure correctness, not executability.
- Tool use inside thinking works after cold-start SFT then RL (ReTool, ToRL 1.5B); nothing shown below 1.5B → open question.
- RL creates capability only at the edge of competence with headroom (2512.07783); otherwise it sharpens (2504.13837) →
  measure headroom first (stage S0) and pick task difficulty from it.
- Process rewards reduce hacking (2512.07783); outcome-only rewards do not make traces faithful (Turpin 2305.04388). In clingo
  every intermediate program is itself checkable → exact process reward.

## 3 Task families (all synthetic with a gold program; every item checked for determinacy: exactly one intended answer set)
| id | family | source to reuse | what F must produce |
|---|---|---|---|
| D | deduction, depth 1–8, kinship / R2 worlds, prompt rules with counterfactual names | Z3-2 / R2-small H generators (57) | facts + given rules + query |
| T | text → facts → deduction (2-hop) | R3r reader, vi-facts teacher_r3 (60) | facts from text, then rules |
| K | constraints: knights & knaves, small scheduling | Logic-RL style generator (new, small) | choice rules + integrity constraints |
| I | induction: examples → rule | L1 data 79,592 rows, gp2 traces (57) | rule; clingo checks on worlds |
| Q | questions over VI objects in clingo-object | clingo_object notation + 16 measured questions (13.11.) | clingo-object query |

## 4 Trace format (the "thinking")
```
<think>
% step 1: formalize
parent(a,b). parent(b,c).  grand(X,Z) :- parent(X,Y), parent(Y,Z).
#show grand/2.
</think>
<clingo/>              <- harness runs clingo, inserts compact result:
<result>SAT 1 model: grand(a,c)</result>   or  <result>UNSAT</result> / <result>ERROR line 2: unsafe X</result>
<think> % step 2: (revise or stop) </think>
<answer>grand(a,c)</answer>
```
Solver output is masked from the loss (ToRL/ReTool). Call budget k = 3 (ZeroTIR: 1.5B barely calls at cap 2 → measure).

## 5 Arms (same model, same token budget per item)
| arm | thinking | solver |
|---|---|---|
| P | prose chain of thought | none |
| C0 | one clingo program (PAL style) | runs once, no feedback |
| **C1** | clingo program + feedback loop (the target skill) | up to k calls |
| C1-sim | same program, model must state the answer set itself | none (isolates the solver; PAL §6 analogue) |
| C1-shuf | same loop, feedback from a different item | wrong feedback (tests whether feedback is used) |

From S1 on, the arms are crossed with the training condition (proposal of the W-lab strand, after WG2-X; PREREG_WG2X.md):
every trained model is evaluated both WITH and WITHOUT solver feedback at test time (2×2: training effect T, test-input effect R,
interaction M), plus a permutation arm with the same tokens and compute whose solver results are swapped between problems (does
the model read the content of the feedback or only its format?). Same step and token budget in every arm, 10 seeds, exact
Wilcoxon over seeds.

## 6 Training stages
- **S0 headroom (no training):** base models on all arms; pass@1 and pass@k (k = 1…64). Decides which depths sit at the edge.
- **S1 SFT (cold start):** gold programs + synthetic repair traces (mutate gold → real clingo feedback → gold), CodeIt/SOAR hindsight
  relabelling of wrong programs. Mix long:short 1:4 for ≤1.5B (2502.12143).
- **S2 RL (GRPO):** reward = answer set equals gold on the item AND on held-out perturbation worlds (same program, re-sampled
  facts → catches programs that hard-code the answer). Process reward per call: syntax ok, satisfiable when it should be,
  atom-distance to gold shrinks. Anti-hacking checks: answer atoms may not appear as facts; no lookup-table rules
  (rule count/size limit, MDL penalty); format reward mild (SimpleRL-Zoo §3.1).

## 7 Models ("Kleinmodell zuerst", standing rule)
1. from-scratch small model (W-lab ~10 M, session-40 setup; clingo grammar already in wg_grammar.lp), 10 seeds, families D and I;
2. Qwen3-0.6B + LoRA (Z3-2 recipe), 10 seeds where affordable;
3. teacher for traces: whichever T1 (qwen3.8) proves; otherwise generator-only traces.

## 8 Tests (never seen; built by an independent author like g8g)
- depth extrapolation (train ≤ 4, test 5–8; Allen-Zhu 2407.20311 Result 2);
- new names and new predicate names (name trap, H13s; counterfactual rows Z3-2);
- held-out by BEHAVIOUR class, not syntax (canon() lesson from H13s);
- transfer: train D+I, test K and Q.

## 9 Hypotheses (to be frozen per stage before data)
- H1: C1 > P on depth 5–8 at equal tokens.
- H2: C1 > C1-sim (the solver, not the notation, carries the gain).
- H3: C1 > C0 and C1 > C1-shuf (the model uses feedback).
- H4: S2 > S1 at depths where S0 pass@64 > 0 (edge of competence); and S2 pass@64 ≥ base pass@64 (create vs. sharpen).
- H5: training on D+I improves K and Q (transfer of the formalize skill).
Falsification: H2 fails → it is the notation, not the reasoning; H3 fails → no real loop; H4 second part fails → RL only sharpens.

## 10 Measures
Exact answer match; formalization correctness (program equivalent to gold on 20 perturbation worlds); repair rate per round;
syntax-error rate; calls used; tokens; error classes (type binding, superlative, direction — Z5 R4b, R3r kin direction).

## 11 Shared parts and boundaries (agreed with the sessions on 24.11.2026)
- **Family I = L1 (SR strand).** CT measures L1's tasks, it does not rebuild them. The blind set g8g is reserved for PREREG_L1:
  CT never opens or uses it before L1 is scored. Development only on the scored sets G8b-1, G8d-1, g8e, g8f.
  Feedback for family I is imported from research/symbolic_regression/l1/loop.py (`counterexample`, `view_prompt`); loop.py is not
  changed (it freezes with L1). UNSAT/syntax detail lives in CT's own wrapper.
- **Overlap with Z3 (rule reading).** Family D uses the frozen generator z3/gen_traces_synth.py (imported) with a CT-own library
  seed and CT-own item seeds; every item is checked against the Z3 test sets (testI/CF/D/CFN/CFU, data_z3.sha256) and dropped on
  overlap. No Z3 test item enters CT training. Z3 measures reading a prompt rule INSIDE the model; CT measures handing it to
  clingo. The same result is not claimed twice: CT reports only its own arms.
- **Small model (W lab).** Architecture and trainer of wikt/wg_train.py + gpt.py, trained from scratch with a CT tokenizer;
  no WG checkpoints (their tokenizer and data hold no `:-`, variables or solver output). CT traces do not go into WG3 (frozen).
- **Family T (Z5).** vi-facts teacher_r3.jsonl (300 unchecked 8B reads) only as a draft for formalisation, never as gold;
  internal text: local hosts only, never RunPod, never published; its sha256 is pinned in the stage prereg.
  The R4b(b) cases (type binding G051, superlative G059) are TEST items only (sealed R4b test). G059 in two variants: masked chunk
  (expected "not findable") and unmasked text (expected 22.05.2024), to separate the masking cause from the reasoning cause.
  Scope note (Z1 session, 25.11.2026): these two loss classes do NOT carry to 2Wiki — the R3r reader breaks a relation type in 4 of
  4,544 triples and a type guard changes 0 answers (Z1 diagnosis on fresh3/fresh4). G051/G059 are Z5-specific test items, not
  evidence of a general error class.
- **Name trap (H13s g3).** determinacy() and classes_of() (seed 31) are imported from h13g3.py; canon() is not used. The g3 trap
  set data3/T3.jsonl is comparable only with h13score.py. In CT the trap measures something else than in g3: whether the model
  trusts clingo's check more than a remembered rule name. That is named as such in the stage prereg.
- **Family Q (VI questions).** Taken by the Z11 session only after the coordinator's release and the user's go.
- Back to the SR strand: the C1-sim control for L1 stage 2, and S0's accuracy per depth to choose L1 tasks at the edge of
  competence (both only via PREREG_L1 and the user's go).

## 12 Order
1. S0 on family D with existing generators and Qwen3-0.6B base on CPU (PREREG_CT_S0.md); qwen3.8 as a second model only after
   T1 has finished, one worker, within the research cap.
2. Harness: one `clingo_think.py` reused from L1 loop.py (feedback format shared with L1).
3. S1 small model (D, I) → S1 Qwen → S2.
Each stage gets its own PREREG before data.
