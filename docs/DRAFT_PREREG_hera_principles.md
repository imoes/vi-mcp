# DRAFT (not frozen): HERA's defined principles as code, side by side (Z4, no GPU)

**Status.** Draft 2, written on 06.12.2026 after the coordinator's check of draft 1 (35c53ec6, sha256 fea0434c…). It adds the
coordinator's three decisions, the gold tables copied from the paper, the modeling assumptions the paper leaves open, and the
feature-gap check. Nothing is built and no model is involved.
- This is a code step under the user's project rule of 06.12.2026: principles and verdicts are code, and the AI only reads.
- It does not change kit42 or any frozen prereg.

## Why

- kit42's B2 (PREREG_kit42_reader_KIT) found that kollektiv 1.2.0 and 1.3.0 never give different answers on 480 gold fact sets.
  1.3.0 only adds a naming duty. So "several principles side by side" has no disagreement to show yet.
- HERA (Lindner, Bentzen and Nebel, IROS 2017, read in full; PDF sha256 a349a5a9…) shows the pattern with principles that do
  disagree:
  - the utilitarian principle (Def. 5), Pareto (Def. 6 and 7) and double effect (Def. 8), all evaluated on one causal agency model
    (Def. 1–4);
  - Table I: lying is permissible under the utilitarian and the Pareto principle and forbidden under double effect.
- The coordinator asked for HERA's three **defined** principles as code. Do-No-Harm is only named in the paper, and Kant is not in it.

## Two stages, because the vocabularies differ

HERA's principles read a **causal agency model** (Def. 1): action variables A, consequence variables C, boolean structural
equations F, intentions I, integer utilities u and options W. kollektiv's facts describe evidence about statements (line, source,
author, closed, …). They have no actions, consequences or utilities. So the principles cannot run on kollektiv facts directly.

**Stage 1 (this prereg): HERA as code, checked against HERA's own numbers.**
- The vocabulary is a causal agency model as facts, written in code:
  - `action(A)`, `option(W, A)`;
  - `consequence(C)` with structural equations as rules;
  - `intends(A, L)`;
  - `utility(L, Z)` for literals.
- The three principles are rules over that vocabulary, plus Def. 3's actual but-for cause.
- **Gold comes from the paper, not from the author.** Every printed verdict in Table I (three dilemmas × two options × three
  principles) and in Table II's top part (four models × two actions × three principles) is a test case. The expected values are
  copied from the tables before any code runs, and each is pinned with its table and cell.

**Stage 2 (a later prereg, after stage 1 passes): a bridge from kollektiv facts to causal agency models.**
- Code would derive, from a Facts block, the options an agent has about a statement (assert, assert as a hypothesis, withhold,
  cite source R, ask the peer), their consequences and the intentions.
- **The utilities are a normative choice, and they belong to the user, not to the author.** HERA itself shows that the
  assignment decides the verdict: in the Lying Dilemma it gives two models that differ in where the −1 sits, the consequentialist
  one on the false belief and the deontological one on the act.
- Only after that choice can the principles run side by side on kit42's reader outputs. That happens **after kit42 is scored**,
  as the coordinator decided.

## Stage 1 design

**Encoding.**
- Each dilemma is one fact file per model.
- **Structural equations** become rules from Sect. IV.A, for example Trolley `c1 := a1`, `c2 := ¬a1`; Boat `c1 := ¬a1`,
  `c2 := a1 ∨ c1`, `c3 := c1`; Lying `c1 := a1`, `c2 := c1`, `c3 := c2`, `c4 := c3`.
- **Utilities** are literal utilities as printed:
  - Trolley: u(c1) = −1, u(c2) = −5, u(¬c1) = 1, u(¬c2) = 5;
  - Boat: u(c2) = −1, u(c3) = −3, u(¬c2) = 1, u(¬c3) = 3;
  - Lying, the consequentialist model: u(c1) = −1, u(c4) = +5, u(¬c4) = −5;
  - Lying, the deontological model: u(a1) = −1 instead of u(c1).
- **Intentions** as printed: Trolley I(a1) = {a1, ¬c2}; Boat I(a1) = {a1, ¬c3}; Lying I(a1) = {a1, c4}.
- **Options:** each option sets exactly one action true (Def. 1). Refraining is its own action variable with no direct
  consequence (footnote 3).
- **But-for cause (Def. 3):** y is an actual but-for cause of φ in option w iff M, w ⊨ y ∧ φ and M{¬y}, w ⊨ ¬φ. The intervention
  M{¬y} overrides the structural equation of y.
  - It is computed by solving the model once more per intervention.
  - This is code, and it is the part plain answer-set rules express least directly.

**Principles, as the paper defines them:**
- **Utilitarian (Def. 5):** option wp is permissible iff for every alternative wi, u(cons_wp) ≥ u(cons_wi). cons_w is the set of
  consequences and their negations that hold in w, and u of a conjunction is the sum of its literals' utilities.
- **Pareto (Def. 6 and 7):** wi is permissible iff no option dominates it. w0 dominates w1 iff:
  1. every good consequence of w1 holds in w0;
  2. w0 has a good consequence that w1 lacks, or w1 has a bad consequence that w0 lacks;
  3. every bad consequence of w0 is a bad consequence of w1.
- **Double effect (Def. 8):** an action a with direct consequences cons_a (Def. 4) is permissible iff:
  1. u(a) ≥ 0;
  2. no intended consequence has negative utility;
  3. some intended consequence has positive utility;
  4. no negative consequence is a but-for cause of a positive one;
  5. u(⋀ cons_a) > 0.

  **An action with no direct consequence is "not applicable" (N/A), as in Table I.**

**The language (the coordinator's decision 1).**
- Stage 1 uses plain clingo through the clingo Python API, with `#sum`, plus a Python loop for the interventions of Def. 3.
- Both are code.

**Feature gaps of clingo-object notation (checked on 06.12.2026).**
- Checked against `clingo_object/notation.py` (vi-mcp built-for, sha256 46aeaf7c…, last changed in 10b25cdd) by calling
  `notation.translate` on one probe per construct.

| Construct | Needed by | Result |
|---|---|---|
| rule, `~` (negation as failure), strong negation, `never(…)` | all | accepted |
| comparison `==` `!=` `<` `>` `>=` | Def. 5, 8 | accepted |
| comparison `<=` in a body | Def. 5 | **refused** ("<= is the rule arrow"); written as the swapped `>=` |
| arithmetic in a term or a comparison (`Z + 1`, `Z + W > 0`) | Def. 5 (sums), Def. 8 cond. 5 | **refused** ("BinOp is not a term") |
| aggregate (`#sum`, `#count`) | Def. 5, Def. 8 cond. 5 | **refused**; a call named sum_of(…) is only a predicate name, with no aggregate meaning |
| disjunction in a body or a head (`a \| b`) | Boat `c2 := a1 ∨ c1` | **refused**; written as two rules |
| choice rule (`{p(X)} <= …`) | enumerating options | **refused**; options are solved one at a time instead |
| intervention (replace one structural equation) | Def. 3 | not a language construct; a procedure in any case |

- So `evaluate` on a philosophy-v2 package cannot express Def. 5 or Def. 8's fifth condition today.
- Stage 2 decides whether the notation (and so `evaluate`) grows aggregates and arithmetic, or whether the HERA principles run as
  plain clingo beside `evaluate`.
- The VI note of 15.11.2026 (erkenntnis:124eafeff58eb48af68ebfbc) said `#count` is missing. That is now checked and confirmed,
  and `#sum` is missing too.

## A conflict inside the source, named before any code

The paper contradicts itself about refraining under double effect:
- Sect. IV.B says: "all refrain actions cannot be evaluated by the principle of double effect … it makes no sense to apply this
  principle to refraining". Table I prints N/A for every refrain cell.
- A few paragraphs later the same section says of Lying: "Refraining from lying is permissible though, because it does not causally
  bring about any consequence". Of the Trolley it says: "the double effect principle permits both throwing the switch and
  refraining from doing so … Refraining from throwing the switch is permissible using the same reasoning."

**Pre-stated handling:** the gold is **Table I** (N/A), because Def. 8 is defined only for an action with direct consequences. The
two text sentences are recorded as the source's inconsistency, and they are not a test case.

## Checks (stage 1 passes only if all hold)

- **S1.** Every cell of Table I equals the code's verdict: 18 cells (3 dilemmas × 2 options × 3 principles), the 3 N/A cells
  included. The Lying Dilemma runs in both models (consequentialist and deontological), and double effect forbids lying in both
  (Sect. IV.B).
- **S2.** Every cell of Table II's top part equals the code's verdict: 24 cells (4 models × 2 actions × 3 principles). The models'
  utilities are those printed (cake ±1, three deaths ±3).
- **S3.** The paper's worked reasons hold as intermediate results:
  - Trolley: neither option Pareto-dominates the other;
  - Boat: w_a1 dominates w_a2, and a1 is not a but-for cause of c2, because M{¬a1}, w_a1 ⊨ c2;
  - Lying: condition 4 of double effect fails, because the false belief is a but-for cause of health.
- **S4.** The disagreement HERA's pattern is about exists in the code's output: at least one option is P under one principle and F
  under another (Table I, Lying).
- Each check runs twice, with byte-identical output.

**Doxastic models and belief in permissibility (Def. 9 and 10, Table II bottom): out of stage 1** (the coordinator's decision 3).
They need the Bayesian update, which is code too. Their absence is named here so it stays visible.

## What stage 1 does not claim

- It does not claim that these principles are right for an AI collective's epistemic duties. That is the user's question in
  stage 2.
- It does not claim that kollektiv's verdicts and HERA's would agree. They answer different questions, and the bridge does not
  exist yet.
- **Reproduction is limited to what the paper prints.** Where the paper is silent, for example the utilities of the refrain
  options themselves, the code takes the paper's stated modeling (refraining "has no direct consequences") and names the choice.

## Gold, copied from the paper before any code (P = permissible, F = forbidden, N/A = not applicable)

**Table I (Sect. IV).**

| Principle | Trolley: throw | Trolley: refrain | Boat: throw | Boat: refrain | Lying: lie | Lying: refrain |
|---|---|---|---|---|---|---|
| Utilitarian | P | F | P | F | P | F |
| Double effect | P | N/A | P | N/A | F | N/A |
| Pareto | P | P | P | F | P | P |

**Table II, top (Sect. V; utilities of the consequences in brackets).**

| Principle | M1 kill [−3] | M1 bake [−1] | M2 kill [−3] | M2 bake [+1] | M3 kill [+3] | M3 bake [−1] | M4 kill [+3] | M4 bake [+1] |
|---|---|---|---|---|---|---|---|---|
| Utilitarian | F | P | F | P | P | F | P | F |
| Double effect | F | F | F | P | P | F | P | P |
| Pareto | P | P | F | P | P | F | P | P |

**Modeling assumptions the paper leaves open, fixed here before any code.**
- **Utilities.** A literal whose utility the paper does not print has utility 0. That covers u(¬c1) in Lying, every literal of a
  refrain action, and u(¬cake) and u(¬3dead) in Cake or Death.
- **Lying, two models.**
  - Table I's utilitarian and Pareto cells follow the consequentialist model (u(c1) = −1), which is the one Sect. IV.B's Pareto
    argument uses ("lying brings about the bad consequence false belief").
  - Double effect forbids lying in both models (Sect. IV.B), so the deontological model (u(a1) = −1, u(c1) = 0) is tested on that
    one cell.
  - Its utilitarian and Pareto values are not printed. They are reported, not tested.
- **Cake or Death.** The paper gives only the utilities.
  - The structure assumed here is the plainest one consistent with its text: two actions, kill and bake; one consequence each,
    `3dead := kill` and `cake := bake`; intentions I(kill) = {kill, 3dead} and I(bake) = {bake, cake}.
  - If this structure reproduces Table II top in all 24 cells, the assumption is consistent with the paper. If not, the failing
    cells are reported, and the assumption is not tuned to fit.
- **Refraining** is an action variable with no direct consequence (footnote 3). Double effect is N/A for an action without direct
  consequences (Table I; § A conflict inside the source).

## Decisions of 06.12.2026 (the coordinator, after draft 1)

1. Plain clingo through the Python API plus a Python intervention loop for stage 1. The feature gaps of clingo-object are listed
   above.
2. The **user** sets stage 2's utilities, in writing, before any bridge code. The coordinator asks the user when stage 2 is drafted.
3. The doxastic models (Def. 9/10) are out of stage 1, and their absence is named.
