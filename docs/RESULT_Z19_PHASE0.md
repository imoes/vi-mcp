# Result Z19 Phase 0: hint labels from withheld hints

**Decision: no decision (R-DR unsupported: ESS below 1,000, not identifiable on every test action).** This outcome was stated as
very probable before any outcome was read (AMEND_Z19_3, "A design fact seen before the outcomes"). It says what this logged design
cannot answer: whether a router that changes which hints take the top places beats a random-label router.

- **Plan:** [PREREG_Z19_DRAFT.md](PREREG_Z19_DRAFT.md) (frozen 0297a006), with [AMEND_Z19_1](AMEND_Z19_1.md) (the shared copy),
  [AMEND_Z19_2](AMEND_Z19_2.md) (the gate note and the order-arm split) and [AMEND_Z19_3](AMEND_Z19_3.md) (rev. 2: the logged q, the
  implementation, and the general pseudoinverse with identifiability).
- **Code:** `scripts/z19_phase0.py` at dcc4f11a (sha256 `da4322d3…`). Unit tests: `scripts/test_z19_phase0.py`, 8 passed.
- **Run:** 2026-12-16 11:40:49–11:42:46Z, once, under `systemd-run --user --scope -p MemoryMax=8G`, `OMP_NUM_THREADS=4`.
- **Data:** the shared read-only copy, sha256 `213009354f1a1d8e…`, the same before and after. Output `phase0_result.json` on the
  analysis host, sha256 `6098f2f78b5946a3e884242ee6fb89adbcbff3fdbfa4b97c4d053ec03447544c`. It holds aggregates only: no hint ids
  and no text.

## Counts

- **Actions:** 22,610 eligible. 1,187 have no `ok` label (C5) and are left out, which leaves 21,423.
  - By split: train 12,789, dev 4,280, test 4,354.
  - Gate arm: 0 actions. The gate was in shadow (AMEND_2 B1).
- **Logging cases:** full 18,410, no rest 4,140, not full 51, no top place 9. The logged set lies in the support of every action.
- **Pairs:** 335,066 in all, of which 96,278 pass the overlap rule.
- **Hints with overlap:** 1,217. Labelled by hold-back only 517, by ε only 178, by both 522.
- **Labels:** 870 hints, at these levels:
  - hint level: 7;
  - (content group, made by): 459;
  - made by: 404.

## Arms on test (4,354 actions)

| arm | V (DR) | V (SNIPS) | ESS | min w | max w (clipped) | identifiable | supported |
|---|---|---|---|---|---|---|---|
| R-DR | 0.418 | 0.372 | 21.0 | −47.3 | 231.2 | 1,120 (25.7 %) | no |
| R-rand | 0.586 | 0.594 | 9.1 | −47.3 | 197.0 | 998 (22.9 %) | no |
| selector (b), θ = −0.0042, 3.34 hints shown on average | 0.408 | 0.352 | 19.6 | −47.3 | 231.2 | 912 (20.9 %) | no |
| R-none (DR check) | 0.499 | 0.494 | 847 | −0.00 | 5.0 | 4,354 (100 %) | no (ESS < 1,000) |
| R-now (plain mean of ok) | 0.499 | — | — | — | — | — | — |
| R-none (mean ok of the 847 test hold-back actions) | 0.494 | — | — | — | — | — | — |

- **Decision contrast** V(R-DR) − V(R-rand): DR −0.168, SNIPS −0.222, q.05 −0.319 (10,000 cluster resamples, seed 20261215).
  - It decides nothing, because neither arm is supported.
  - With weights from −47 to 231 and an ESS near 20, these point values carry no information.
- **On the identifiable subsets (descriptive only, each with its own clip):**
  - R-DR: 0.797 (SNIPS 0.890, ESS 528, n 1,120).
  - R-rand: 0.856 (SNIPS 0.900, ESS 579, n 998).
  - Selector: 0.782 (SNIPS 0.894, ESS 230, n 912).
  - These subsets differ from arm to arm, and they are not a random part of test.
- **The other §4 descriptive rows:** V(R-DR) − V(R-now) −0.081, 95 % interval −0.251 to +0.080; selector − R-now −0.091 (−0.258 to
  +0.068). Both rest on unsupported weights.
- **The whole-set hold-back on test:** R-now 0.499 against hold-back 0.494, a difference of +0.5 points. It is descriptive and has
  no interval here. The Z7 total-effect measurement is the place for that question.

## Report-only splits: the overall DR contrast over all overlapping pairs (C10)

| split | cell | L | pairs | 95 % interval |
|---|---|---|---|---|
| slate size | 1 | −0.003 | 1,706 | −0.023 to +0.018 |
| | 2 | +0.003 | 1,630 | −0.022 to +0.032 |
| | 3 | +0.003 | 1,877 | −0.022 to +0.033 |
| | 4 | −0.001 | 86,145 | −0.010 to +0.009 |
| router | bandit | +0.002 | 38,966 | −0.008 to +0.013 |
| | modell | −0.003 | 52,342 | −0.017 to +0.011 |
| | heuristik / modell@vi-mcp-router | — | 23 / 27 | too few to read |
| release block | 0 (to 08.12 14:31Z) | −0.001 | 79,252 | −0.011 to +0.008 |
| | 1–6 | −0.068 … +0.224 | 259–5,119 | wide; block 3 (61 actions) +0.224 (+0.095 to +0.384) |
| order arm | none | −0.029 | 71,963 | −0.040 to −0.019 |
| | ranked | +0.108 | 13,773 | +0.088 to +0.126 |
| | shuffled | +0.101 | 5,622 | +0.066 to +0.129 |

- **The order-arm split is not interpretable (a flaw of AMEND_2 B2, found after the run):**
  - `intuition.py:436` assigns the order arm only when the action was not held back (`if not held and len(shown_obj) >= 2`).
  - So the arm is drawn after the hold-back coin. The cells `ranked` and `shuffled` contain no held-back action, and every
    held-back action is in `none`.
  - Conditioning on the arm therefore conditions on the coin. The not-shown side of a top hint exists only in `none`.
  - The three cells' contrasts are a selection artefact, not an effect of the order.
  - The split decides nothing, as AMEND_2 fixed. It is reported with this note, not removed.
- **Slate size and router** show no contrast distinguishable from 0 at this resolution.
- **Block 3** (2026-12-10 12:18:14–15:33:29Z, release 0.82.1/0.82.2; 61 actions) is the only cell away from 0. It is one cell of eleven in that split
  and has a small n, so it is read as no finding.

## Limits and record notes

- **F2, the shared coin:** a top-three hint's label is, by linearity, the contrast of its whole shown set. Every top-three hint of
  an action has the same design contrast, and per-hint differences come only from variation across actions. 7 of 870 labels are at
  hint level. The rest are pooled.
- **Identifiability:** a policy that drops a top-three hint is not identifiable from this design. That is stronger than a low ESS.
  No re-weighting of these logs can answer it.
- **Base rate:** p(ok) is 0.50 on test, not the 0.9 that §5 assumed. With n = 21,423 labelled actions and q = 0.2, the whole-set
  hold-back's minimal detectable effect is 2.4 points by the §5 formula with p = 0.50, not 1.4.
- **Negative weights:** the frozen clip limits only the large positive weights (fifth-largest). The pseudoinverse weights reach
  −47.3 on the policy arms; the table shows them.
- **Recount note (coordinator):** the 11:22:18Z recount counted the order arms over the whole window. The eligible-only split
  (ranked 3,155, shuffled 1,287, none 18,168) was confirmed separately at 11:25:06Z, and it is identical.
- **Revision history before the outcome:** AMEND_Z19_3 rev. 1 used the product-form weight. It is biased here, as the
  coordinator's exact enumeration showed, and rev. 2 replaced it before any outcome was read.

## What Phase 1 needs (for the user's choice)

- Per-hint withholding with a logged probability: each shown hint hidden on its own, not the whole set.
  - It makes each hint's contrast its own, which answers F2.
  - It makes dropping a top hint identifiable.
- The margin should be chosen with p(ok) ≈ 0.5. The §5 table assumed p = 0.9, so it is optimistic by a factor of about 1.7.
- Phase 1 is a release and gets its own pre-registration and the user's yes (§3).
