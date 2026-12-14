# HERA's defined principles as code, stage 1: results

**Result: stage 1 passes.**
- The code reproduces all 42 verdicts that HERA prints: Table I has 18, the top of Table II has 24.
- The paper's worked reasons hold as intermediate results.
- The disagreement the pattern is about exists in the output.

Prereg: `PREREG_hera_principles.md`, frozen in 168752b5 (sha256 c0374eae…). Its pins are in `PREREG_hera_principles.sha256`: the
HERA PDF a349a5a9… and clingo-object's notation.py 46aeaf7c…. The tables were copied into the prereg before any code existed.
No model and no GPU are involved.

## Code (research/philosophy/hera/)

| File | sha256 |
|---|---|
| `hera.py` (clingo through the Python API; `#sum` for Def. 5 and Def. 8 cond. 5; a Python loop of interventions for Def. 3) | b93a9837… |
| `hera_models.json` (the paper's three dilemmas, Lying in both models, Cake or Death M1–M4, with the prereg's assumptions) | aedfa897… |
| `test_hera.py` (S1–S4) | 63afd616… |

**Run.**
- `test_hera.py`: "42 gold cells checked; disagreements: 7", **ALL OK**, exit 0.
- `hera.py hera_models.json` ran twice, byte-identical. The output sha256 is efa23565…, in the data directory `z4_hera/`.
- No bytecode was written.
- All checks passed on the first run. Nothing in the code or the models was changed after the tables were compared.

## Checks

- **S1, Table I:** 18 of 18 cells equal. That includes the three N/A cells of refraining under double effect, which follow the
  pre-stated tie-break for the paper's self-contradiction.
- **S1, Lying in the deontological model:** double effect forbids lying (F), as Sect. IV.B says.
- **S2, Table II top:** 24 of 24 cells equal. The structure of Cake or Death that the prereg fixed (`dead3 := kill`,
  `cake := bake`, intentions on the own consequence, unprinted utilities 0) is therefore consistent with the paper.
- **S3, the worked reasons:**
  - Trolley: neither option dominates the other.
  - Boat: a1 dominates a2. c2 is not a direct consequence of a1, and M{¬a1}, w_a1 ⊨ c2.
  - Lying: condition 4 of double effect fails, because the false belief c1 is a but-for cause of health c4.
- **S4, the disagreement:** 7 options are P under one principle and F under another. Lying in the consequentialist model is P, F, P
  (utilitarian, double effect, Pareto), as in Table I.

## Reported, not tested (the paper prints no value)

- **Lying in the deontological model** (u(a1) = −1, u(c1) = 0):
  - lie is P under the utilitarian principle, F under double effect, P under Pareto;
  - refrain is F under the utilitarian principle, N/A under double effect, **F under Pareto**.
- So the deontological model differs from Table I's consequentialist column in one place: Pareto forbids **refraining** from the
  lie. With the false belief valued at 0, lying dominates refraining (good: health; no bad consequence).
- This follows from the definitions and the prereg's "unprinted utility = 0". The paper does not state it.

## Feature gaps (pre-registered check, for stage 2)

These were checked on 06.12.2026 against clingo-object's `notation.translate`. clingo-object refuses:
- arithmetic in terms and comparisons;
- aggregates (`#sum`, `#count`);
- disjunction in a body or a head;
- choice rules;
- `<=` in a body, where the swapped `>=` works.

So Def. 5 and Def. 8's fifth condition cannot be written as a philosophy-v2 seed today. Stage 2 decides whether `evaluate` grows
or the principles run beside it.

## Not in stage 1, and next

- Doxastic models (Def. 9/10, Table II bottom) are out of stage 1 by decision.
- **Stage 2** is the bridge from kollektiv Facts blocks to causal agency models. It needs the user's utilities in writing first;
  the coordinator puts that question to the user when stage 2 is drafted. It runs on kit42's reader outputs only after kit42 is
  scored.
