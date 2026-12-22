# Result of the Z12 lever 1b balance check: not supported

Written 2026-12-07 19:12 UTC. Rule: Z12_L1B_BALANCE_CHECK.md (frozen). The coordinator recounted with its own code first; the frozen script gives the same counts.

**In short:** CT-S2's GR, trained evenly on three sentence frames, misreads family 4's union sentence *more* often than GR-P, not at most half as
often. By the frozen rule, **the imbalance is not the likely cause of GR-P's union errors, and lever 1b stays as drafted.**

| on testD7F4 | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| **wrong union links, first try, of 228: CT-S2 GR** | **199** | **219** | **193** |
| bar (at most) | 16 | 21 | 20 |
| GR-P | 32 | 42 | 40 |
| second measure, wrong union links in items that fail C1: CT-S2 GR | 171 | 191 | 178 |
| GR-P | 23 | 24 | 32 |
| C1 of 600: CT-S2 GR | 225 | 265 | 291 |
| GR-P | 566 | 566 | 564 |
| wrong inverse links of 228: CT-S2 GR | 200 | 118 | 185 |
| GR-P | 7 | 16 | 1 |

**Consequence:** the balanced redraw of the old pool does not become lever 1b's first arm. It stays in the draft as the control (GR-Pr).

**How the union links are misread (post hoc, three seeds).** The sentence is "{R} leads wherever {A} leads and wherever {B} leads."

| written as | CT-S2 GR | GR-P |
|---|---|---|
| one clause with both in the body, so "and" is read as a conjunction | 434 | 5 |
| one right clause, the other missing | 0 | 56 |
| another single clause | 177 | 49 |
| none, or two clauses with an error | 0 | 4 |
| **all wrong links** | **611** | **114** |

RESULT_Z12_L1.md §3 rejects the conjunction reading for GR-P. That stands; it is CT-S2's main error.

**Limits**
- The two models differ in the whole pool, not only in its balance. So this does not show what causes GR-P's lead, and it does not rule out
  that balance would help within GR-P's larger pool.
- One union wording, 228 uses. It says nothing about other wordings, and union is not one of lever 1b's slots.

Reproduce: z12_l1b_balance_check.py and z12_l1b_balance_errors.py; outputs in results_z12/. Evals: GR_s0 459acb4e…, GR_s1 6a7cd241…, GR_s2 d7bb17c4….
