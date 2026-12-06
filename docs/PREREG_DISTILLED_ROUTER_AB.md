# Pre-registration: the distilled router in an online A/B per conversation — DRAFT, not frozen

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

## 4. Sample size (estimate, to be fixed before the freeze)

- Inputs, from production `vi_stats` (read through MCP, 2026-12-04/06), estimates only:
  - ~4,500 actions with hints a day (vi_stats A: 1,293 vi_after in ~7 h on 04.12; the hinted share is not separated there);
  - success of hinted coding-agent actions ~97 % (vi_stats C hint lift line);
  - the instances differ strongly. CentralStation's `analyse` has 25 % success (vi_stats self line), so the per-instance MH strata
    matter.
- Two-sample difference d at p ≈ 0.95 (mixed): n per arm ≈ 2(z_α/2 + z_β)² p(1 − p) / d², times a design effect for clustering by
  conversation.
  - Taken from Z7's L2 power script for action-level shares: 1.25–1.74.
- For d = 1 point, 80 % power, α = 0.05 two-sided: ≈ 7,500 actions per arm × 1.5 ≈ 11,200 in the smaller arm. At a 10 % share of
  ~4,500 a day, that is about 25 days.
- For d = 0.5 point it is about 100 days. The cap is 60 days. After it, the result is reported as it stands.
- **Before the freeze:** with the user's permission, a read-only pre-period count (actions with ≥ 1 candidate, success per
  instance and tool, conversations, design effect) replaces these estimates. The resulting n and duration are written here.

## 5. Not contaminating Z7 (L1 frozen, L2 frozen)

- The A/B changes which hints coding agents see in the distilled arm. That touches L1 (error hints after failures: not the
  ranking, but the same agents) and L2 (the gate's precision is measured on shown hints).
- The A/B starts only:
  - after Z7's L2 stage S has ended (earliest 2026-12-13T13:43:21Z) and its stage R is either finished or has a written amendment
    from Z7's owner that excludes or stratifies distilled-arm conversations; and
  - with a written note from Z7's owner that L1 is unaffected or how it is stratified.
- Until both exist the switch stays off. That is a precondition, not a judgement of this file.

## 6. Named limits

- Success is the tool outcome, not task success. It has almost no room for coding agents (~97 %), so the primary may stay
  uninformative for them. The per-instance strata keep CentralStation's room visible.
- The distilled ranker learns from self-reported grades. Only this online test can show whether that helps.
- Unchanged in both arms: the ε slot and the hold-back coin keep exploring, so the randomized labels of the feedback plan continue.

## 7. What must exist before the freeze

1. The pre-period count of §4, with the user's OK.
2. ≥ 1,000 graded actions after the interface release, then the frozen model and its sha.
3. Z7's notes of §5.
4. The coordinator's check.
