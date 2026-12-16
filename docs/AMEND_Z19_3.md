# Amendment 3 to PREREG_Z19: the logged hold-back probability, and every implementation choice of Phase 0

**2026-12-16, before any outcome is read.** It amends [PREREG_Z19_DRAFT.md](PREREG_Z19_DRAFT.md) (frozen, 0297a006) with
[AMEND_Z19_1.md](AMEND_Z19_1.md) and [AMEND_Z19_2.md](AMEND_Z19_2.md). The analysis is
[`scripts/z19_phase0.py`](../scripts/z19_phase0.py), committed with this note. The decision rule, the falsifiers and the ESS rule
are unchanged.

What was run before this note:
- `--design-only`, which reads no `ok` tag;
- `--dry-outcome`, which replaces `ok` with a seeded Bernoulli(0.9) and does not read the tags.

## C1 The hold-back probability is the logged one, not 0.05 (a correction)

- §3.1 fixed q = `HOLD_BACK` = 0.05, which is the code default (`vi_mcp/config.py` `hold_back`).
- Production ran with the configured value: the logged `before.hold_probability` is 0.2 in 22,511 eligible actions and 0.05 in 99
  (all on 2026-11-16).
- 4,506 of 22,610 actions (19.9 %) were held back.
- §3.1 also says "from the logged design of each eligible action", so q is the **logged value per action**.
  - p_shown = (1 − q) · offer[h], where offer is the probability before the hold-back coin (`intuition.py`: the coin is drawn after
    `propensities`).
  - A top place therefore has p_not = 0.2. The fourth place of a full budget has p_not = 1 − 0.8 · 0.9 = 0.28.
- **§5 filled in:** n = 22,610 eligible actions and q = 0.2 give a minimal detectable effect of 1.4 points for the whole-set
  hold-back, by the §5 formula. The table's 0.05 column does not apply.

## C2 Features (the router's own, as far as they are a function of the copy)

- **Action features:** `learning.action_features`, re-implemented: the triggers with the kinds `tool: skill: host: topic: error:`,
  and `hour:HH`.
- **Hint features:** `learning.hint_features`, re-implemented:
  - `hint:<id>` and `hint_kind:<kind>`;
  - `age:new` (born ≤ 7 days before the action, `metrics.NEW_DAYS`);
  - `content:<group>`, from the copy's `content_cluster` table.
- **Left out, because they need the live server state:**
  - `naehe`, the vector proximity;
  - the language-model rule features (`feature_writer`);
  - the hint prior (`hint_prior`).
  Running server code on the copy is forbidden: its migration writes a backup next to it.
- **R-DR and R-rand use only the hint features.** Under a softmax over the candidates of one action, a feature that is the same for
  every candidate of the action gets zero gradient. Without interactions, the action features would therefore stay at their zero
  start, so leaving them out changes nothing. The reward model uses both feature sets and the `shown` indicator, as §3.4 fixes.

## C3 Groups

- **Made by:** a hint is machine-made when its object's author instance is `vi`, the memory itself (the hint line's "from vi"). All
  others are agent-written. 152 of the 1,191 hints with overlap are machine-made.
- **Content group:** the hint's `content_cluster` entry at copy time. 1,182 of the 1,191 have one.

## C4 Split

- `random.Random(20261215).shuffle` of the sorted conversation ids. The first 60 % (rounded) are train, the next 20 % dev, the rest
  test.
- An action without a conversation is its own cluster.
- Counts: 9,703 / 3,235 / 3,234 conversations, and 13,420 / 4,662 / 4,528 actions.

## C5 Outcome

- `ok` = the tag `ok:yes` (1) or `ok:no` (0) on the experience.
- An action with neither tag, or with both, has no label. It is left out and counted.

## C6 Labels (§3.2)

- Computed on the **train** pairs that pass the overlap rule.
- Per pair: ψ = m1 − m0 + x · w_s · (r − m1) − (1 − x) · w_n · (r − m0).
  - w_s = 1/p_shown and w_n = 1/p_not.
  - Each side is clipped at that side's fifth-largest weight within the label's pairs; with fewer than 5 weights there is no clip.
- The label is the mean of ψ.
- **Levels:** the label comes from the first level where both sides have ESS ≥ 200:
  1. the hint;
  2. (content group, made by);
  3. made by.
  If none of them reaches it, the hint has no label, and it is counted.
- A candidate without a label takes no part in the soft target.

## C7 Routers (§3.3)

- **Score:** w · φ(h), a linear function of the hint features.
- **Fit:** the sum over train actions with at least 2 labelled candidates of KL(softmax(L/τ) ‖ softmax(score)), plus 0.5 · ‖w‖²,
  τ = 0.05. L-BFGS-B, zero start, at most 500 iterations; convergence is reported.
- R-DR shows the 4 highest-scoring of all offered candidates (`HINT_BUDGET` = 4).
- R-rand is the same fit on labels permuted within each action, with `random.Random(20261215)` in action order.

## C8 Policy value (§3.4) — revision 2, after the coordinator's check

Revision 1 used the product-form pseudoinverse weight, Σ_h 1[π_h = x_h]/μ_h − (K − 1). Swaminathan et al. derive it only for a
logging policy that is a product over slots. Ours is not:
- the hold-back coin hides all hints of an action at once;
- the ε pick replaces the fourth place.
The coordinator's exact enumeration (q 0.2, ε 0.1, three top places, a fourth at 1 − ε, five rest) shows the bias even under an
exactly linear reward: "show none" is 0.800 true and 0.651 expected (−0.149). `scripts/test_z19_phase0.py` reproduces this.
Revision 2:

- **C8a, the exact logging distribution per action,** rebuilt from the logged offer and q as `intuition.py` at 5bfd1b57 draws it
  (`propensities` 266–277, the ε draw 416–420, the coin 431–433):
  - with probability q, nothing is shown;
  - otherwise the ranking's top set is shown, or, with probability ε (only when rest is non-empty), the top set with one uniform
    rest candidate. That candidate replaces the last place when the budget is full and is added when it is not.
  - Only an eligible action logs `hold_probability`. With no top place, an action is eligible only if its ε draw fired, so its
    logged distribution is conditional on that: one uniform rest candidate, then the coin.
  - **Checked on every eligible action:** the marginals of this distribution equal (1 − q) · offer within 1e-6, except in the 9
    actions of the no-top-place case (cases: full 18,410, no rest 4,140, not full 51, no top place 9). Those 9 are named, and their
    conditional marginal is used. The logged shown set lies in the support of every action.
  - C6 takes p_shown from the same distribution. It differs from (1 − q) · offer only in those 9 actions, so the overlap count
    moves from 96,252 to 96,278 pairs.
- **C8b, the weight:** the general pseudoinverse w = z_πᵀ Γ⁺ z_x with z = [1; x] and Γ = E_μ[z zᵀ] over the exact support.
  - It is used in DR, SNIPS, the clipping (above, at the arm's fifth-largest weight on test), the ESS and the dev selector grid.
  - On identifiable policies it is exact under the linear reward: 0.800, 0.870 and 0.920 in the enumeration, as the unit tests
    show.
- **C8c, identifiability:** per action and arm, P z_π = z_π within 1e-9, with P = Γ Γ⁺.
  - An arm is **supported** only if its ESS is ≥ 1,000 AND it is identifiable on every test action.
  - Each arm reports its identifiable count and share.
  - Its value on the identifiable subset (with its own clip) is reported as descriptive only. Nothing is dropped silently.
  - A policy that drops a top-three hint is not identifiable from this design (rank Γ 7 of 10 in the enumeration). No weight can
    estimate it.
- **The rest of C8 is unchanged:**
  - m̂(a, S) = mean_h m0(a, h) + Σ_{h∈S} [m1(a, h) − m0(a, h)], clipped to [0, 1].
  - DR: the mean of m̂(a, S_π) + w · (r − m̂(a, S_logged)).
  - SNIPS: Σ w r / Σ w.
  - R-now is the plain mean of `ok` on test.
  - R-none is the mean `ok` of the test hold-back actions. Its DR row is the check: under C8b its SNIPS equals that mean exactly,
    and its ESS equals the number of hold-back test actions, as the dry run shows.

## F2 A named limit (the coordinator's note)

Under the shared coin, the label of a hold-only (top-three) hint is, by linearity, the contrast of the whole shown set, not of that
hint alone. All top-three hints of an action get the same design contrast. Per-hint differences come only from variation across
actions. The result names this next to the slate limit of §3.2.

## C9 Selector (b)

- The predicted effect is τ · score.
- Thresholds: the 21 quantiles (0 %, 5 %, …, 100 %) of the dev scores, and +∞ (show none).
- The threshold with the highest DR value on dev is chosen; on a tie, the first in this order.
- At most 4 hints are shown.

## C10 Report-only splits

- The overall DR contrast (the mean ψ over all overlapping pairs of all splits, reward model from train) is reported:
  - per slate size (1–4; the size is the would-be shown count, which for a held-back action is its held list);
  - per release block (the §7 restarts);
  - per logged router;
  - per order arm (AMEND_2).
- Each cell gets its n and a 2.5 %–97.5 % cluster-bootstrap interval.

## C11 Bootstrap

- Per-action terms are fixed: the models and the clips are not refit.
- Conversations are resampled with replacement, 10,000 times, with `numpy.random.default_rng(20261215)`.
- The arms are paired within each resample.

## A design fact seen before the outcomes

The dry run (revision 2) used the synthetic outcome. Weights, ESS and identifiability depend on the design and the policy, not on
the outcome. On the 4,528 test actions:

| arm | ESS | identifiable |
|---|---|---|
| R-DR | 24.1 | 1,092 (24.1 %) |
| R-rand | 7.7 | 973 (21.5 %) |
| selector | 25.0 | 1,085 (24.0 %) |
| R-none | 883 | 4,528 (100 %) |

- The real labels will change the fitted policies, but not the structure. A policy that changes the top places is identifiable
  only where it coincides with a logged support set.
- Under the frozen rule (ESS ≥ 1,000 and identifiable everywhere) the decision is therefore very probably "no decision (R-DR
  unsupported)".
- This is stated before the outcome, and no estimator change is made to get a decision. §4 foresees this result. The report then
  says what Phase 1 needs: per-hint withholding with a logged probability.

Environment: Python 3.12.3, numpy, scipy 1.18.1, scikit-learn 1.4.2.
