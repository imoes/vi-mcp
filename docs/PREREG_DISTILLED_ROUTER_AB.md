# Pre-registration: the distilled router in an online A/B per conversation — FROZEN 2026-12-06

Written 2026-12-06 (date -u) after the user's decision (relayed by the coordinator, 2026-12-06): measure the distilled router by an
online per-conversation A/B. A small share of conversations gets the distilled ranker at random, the rest today's ranking. The outcome
is action success, with a stop rule if it does worse.

It replaces the not-evaluable off-policy test of PREREG_FEEDBACK_DISTILLATION §5
(docs/RESULT_DISTILLATION_ESTIMATOR_FIXTURE.md). The distillation's interface, storage, labels and checks stay as frozen there.
Nothing here starts without the user: the release, the switch-on and the share are the user's.

## 1. The two arms

- **Arm assignment:** per conversation, by a stable hash `sha256("distill_ab|" + conversation)`. Below `distill_ab_share` → arm
  `distilled`, else `control`.
  - The share is proposed at 0.10 (the user's figure) and capped at 0.5. Config `distill_ab_share`, default 0 = off.
  - The salt differs from Z7's gate hash ("gate|…") and from the use-rate hash, so the assignments are independent.
- **Control:** today's ranking, unchanged.
- **Distilled:** the candidates are ranked by arm (d) of PREREG_FEEDBACK_DISTILLATION §4 (KL + RankNet, randomized override).
  - It is fit offline on the grades collected after the interface release.
  - Its weights are frozen by sha256 before the A/B starts and never refit during it.
  - The fit needs ≥ 1,000 graded actions. Its teacher validity and position-bias checks (§5 there) are reported before the start.
    A teacher validity whose 95 % interval lies below 0 stops the start.
- **Unchanged in both arms:** everything after the ranking — the specificity filters, the ε slot, the hold-back coin, the order
  shuffle and the gate. So the randomized data of the frozen feedback plan keep flowing in both arms.
- **Logged on every action:** `before.distill_ab = {arm, model_sha}`.

## 2. Outcomes

- **Primary:** action success (`ok:yes`) among actions with ≥ 1 candidate hint. Distilled − control, Mantel–Haenszel within
  (instance, tool), with a cluster bootstrap over conversations (B 2000, seed 20261206).
- **Secondary, reported whatever comes out:**
  - the share of shown hints declared used (`data.declared`);
  - the mean teacher grade of shown hints, where graded;
  - the answer rate.
- **Units:** actions with `before_received = yes` (0.79.0), so a timed-out vi_before is not counted as an exposure.

## 3. Decision rules (fixed at the freeze)

- **Adopt the distilled ranker** (a separate user decision afterwards) only if the lower 95 % bound of the primary difference is > 0.
- **Keep it as a candidate** if the lower bound is > −1 point and the upper bound is > 0. That is not adoption; it is reported as
  "not shown better".
- **Stop rule (harm), checked weekly:** stop the A/B if the one-sided 97.5 % upper bound of the primary difference is < 0. The weekly
  looks are not alpha-corrected; this is named, and the rule catches clear harm only.
- **Hint-use guardrail:** stop if the declared-used share in the distilled arm is below control by more than 3 points (one-sided
  97.5 % bound). Agents that ignore the distilled ranker's hints would make the primary uninformative.

## 4. Sample size (computed by `scripts/power_distilled_ab.py`; inputs replaced before the switch-on)

- **Unequal allocation** (coordinator's fix, 2026-12-06): with a share s in the distilled arm, k = (1 − s)/s controls per distilled
  action, the distilled arm needs n₁ = (z_{0.975} + z_{0.80})² · (p₁(1 − p₁) + p₀(1 − p₀)/k) / d² actions before clustering, times
  a design effect DE. The equal-allocation figure in draft 1 (7,457 per arm) was wrong for 10 % / 90 %.
- **Inputs**, estimates from production `vi_stats` (read through MCP, 2026-12-04/06):
  - p₀ = 0.95 (mixed instances; hinted coding-agent actions ~97 %, vi_stats C);
  - DE = 1.5 (Z7 L2's 1.25–1.74 for action-level shares);
  - ~4,500 vi_after a day (vi_stats A: 1,293 in ~7 h on 04.12). The hinted share is not separated there, so the days are a
    lower bound.
- **Result** for s = 0.10, α = 0.05 two-sided, power 0.80:

| target | p₀ | d | n₁ raw | n₁ × DE | n₀ × DE | days |
|---|---|---|---|---|---|---|
| benefit 1 point | 0.95 | +0.01 | 3,429 | 5,143 | 46,287 | 11.4 |
| harm 1 point | 0.95 | −0.01 | 4,842 | 7,262 | 65,358 | 16.1 |
| benefit 0.5 point | 0.95 | +0.005 | 15,150 | 22,724 | 204,516 | 50.5 |

- **Planned:** the run lasts until the distilled arm has the larger of the two 1-point figures, 7,262 actions (≈ 16 days at the
  assumed rate), and at most 60 days.
- **Before the switch-on (amendment A1, pre-period data only, never experiment data):** with the user's permission, a read-only
  pre-period count replaces p₀, DE and the hinted actions per day.
  It counts actions with ≥ 1 candidate, success per (instance, tool), conversations, and the design effect by conversation. The
  table is recomputed with the same script and written here.

## 5. Not contaminating Z7 (L1 frozen, L2 frozen)

- The A/B changes which hints coding agents see in the distilled arm. That touches L1 (error hints after failures: not the
  ranking, but the same agents) and L2 (the gate's precision is measured on shown hints).
- The A/B starts only:
  - after Z7's L2 stage S has ended (earliest 2026-12-13T13:43:21Z) and its stage R is either finished or has a written amendment
    from Z7's owner that excludes or stratifies distilled-arm conversations; and
  - with a written note from Z7's owner that L1 is unaffected or how it is stratified.
- Until both exist the switch stays off. That is a precondition, not a judgement of this file.

## 6. Named limits

- **The ceiling (measurement weakness, stated before data):** success is the tool outcome, not task success.
  - Coding-agent actions succeed ~97 % of the time, so a 1-point effect is near the ceiling there.
  - The primary is reported per stratum (instance, tool) beside the MH estimate.
  - **A null result in the high-success strata (control success ≥ 95 %) says little** and is reported as "not measurable there",
    never as "no effect".
  - The low-success strata (e.g. CentralStation's `analyse`, ~25 %) carry most of the information.
- The distilled ranker learns from self-reported grades. Only this online test can show whether that helps.
- Unchanged in both arms: the ε slot and the hold-back coin keep exploring, so the randomized labels of the feedback plan continue.

## 7. What must exist before the switch-on

Frozen 2026-12-06 after the coordinator's checks of drafts 1 and 2. The sha256 is in `docs/PREREG_DISTILLED_ROUTER_AB.sha256`, with that of
`scripts/power_distilled_ab.py`.

1. The pre-period count of §4 (amendment A1), with the user's OK.
2. ≥ 1,000 graded actions after the interface release, then the frozen model and its sha.
3. Z7's notes of §5.
4. The user's approval of the release and of the switch-on (share, start).
