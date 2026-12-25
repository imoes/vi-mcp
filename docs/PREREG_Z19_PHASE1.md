# Pre-registration draft: Z19 Phase 1, per-hint withholding with a logged probability

**Draft 3, 2026-12-25 (date -u). Not frozen.** Nothing is built, switched on or read for this plan yet. The order:
1. the coordinator checks this draft;
2. it is frozen (FROZEN marker and sha256) before any code that collects data goes live;
3. the implementation follows on this branch (`z19-phase1`, off `origin/main` 78286bc2, release 0.85.0), off by default;
4. the coordinator releases, deploys and switches it on, as separate recorded steps.

**The user's yes.** PREREG_Z19 §3 and §9 require a separate pre-registration and the user's yes for Phase 1. The user gave that yes on
2026-12-25 for this pre-registration and for the run: "ja mt lauf". It answered the coordinator's question and was read at 14:36:47Z.
The coordinator's record is `user-decision-z19-phase1-20261225T143647Z.txt`, mode 0400, sha256 `ef904ac48643186f…`.

**Changes from draft 2 (dfb7bfb5), after the coordinator's second review:**
- **E1, an error of mine in the harm simulation.** `cs_lower` put the whole numerator of Howard et al. Eq. 24 under the square root,
  where only (V ∨ 1)(log log(2(V ∨ 1)) + 3.8) belongs there.
  - With the correct line, the two-sided 95 % sequence of draft 2 would have caught a harm of 4 pp in only 12 % of runs, not 83 %.
  - Draft 2's §6.2 numbers were therefore wrong.
  - The guardrail is now one-sided, at α_g = 0.20, with the exact stitched boundary (Eq. 8/10) and m = 100 set at the scale of the
    variance process (§8 rule 3, §6.2).
- **C1, the coordinator's condition:** hints tagged `topic:requirement` are exempt from the per-hint coin. They stay under the
  whole-set coin as since 2026-11-16. Pinned: 486 of 10,047 shown slots (4.84 %), from 24 distinct hints (§3.1, §12).
- The power table is recomputed with the exemption (§6.1).

**Changes from draft 1 (ac535317), after the coordinator's first review and the production pins:**
- **F1:** the power is recomputed on the pinned counts (§6). The run now stops at a count of coin pairs, with a minimum of 28 days and
  a maximum of 91 (§7). ρ rises from 0.15 to 0.25 (§3.4). The decision is taken only if the pair target is reached (§5.1).
- **Exemption removed.** Draft 1 exempted hints of importance ≥ 3 as "the warnings". **That was wrong:**
  - the warning that stays under the whole-set hold-back is the router's separate risk line (`warn`, `intuition.py` 347), not a hint
    of importance 3;
  - importance ≥ 3 held 34.97 % of the shown hint slots (pin, §12);
  - the whole-set hold-back has withheld those hints like all others since 2026-11-16.
  The reasons for removing it are in §3.1.
- **F2:** the pooled effect uses no labels, so it is defined over all pairs (train and test). Its MDE is computed on that same set (§5.2,
  §6).
- **F3:** the sensitivity of the harm sequence, by simulation (§6.2).
- **F4:** the error hints, the prompt hints and the company query adapter are named (§3.3), and so are the learning loops that train
  only on shown hints (§10).
- **F5:** "eligible" is defined exactly as the `z19_count.sql` filter (§3.2, §8).
- **The order arm** is removed from the report-only splits. It is drawn after the coins, so it would condition on them (§5.2). This
  repeats the Phase 0 AMEND_2 flaw, which is not repeated here.

## 1 What Phase 0 left open

Phase 0 ([RESULT_Z19_PHASE0.md](RESULT_Z19_PHASE0.md)) ended with **no decision**: R-DR had an ESS of 21 and was identifiable on 25.7 %
of the test actions. Two causes were named there, and both lie in the design, not in the estimator:
- **F2 of Phase 0, the shared coin.** The only coin that hides a top-three hint is the whole-set hold-back. It hides all hints of the
  action at once, so every top-three hint of an action has the same design contrast. 7 of 870 labels were at hint level.
- **Identifiability.** A policy that drops a top-three hint while showing the others has probability 0 under that design. No
  re-weighting of those logs can estimate it (AMEND_Z19_3 C8c).

**Phase 1 adds one coin per shown hint.** Each hint that would be shown is hidden on its own, independently of the others, with a
logged probability ρ. That gives every shown hint its own randomised contrast. It also gives every subset of the would-be shown set a
positive probability, so a policy that drops some of the hints becomes identifiable.

## 2 Sources read (reading depth named)

Read on 2026-12-25 from the primary texts. The text was extracted from the PDFs with `pdftotext`; one source was read as arXiv HTML.

| Source | What it gives Phase 1 | Depth |
|---|---|---|
| Dasgupta, Pillai, Rubin, arXiv 1211.2481 (2^K factorial designs) | The main effect of factor j, per unit, as a contrast of potential outcomes: "τij = 2^−(K−1) g′j Y i" (Sec. 3). Theorem 4.1: under complete randomisation its estimator is "an unbiased estimator of the factorial effect … averaging over the randomization distribution". Additivity is needed only for the simpler variance of Cor. 4.2.1, not for unbiasedness. | Sec. 3, 3.2, 4 (Thm. 4.1, 4.2, Cor. 4.2.1) |
| Yadlowsky, Fleming, Shah, Brunskill, Wager, arXiv 2111.07966 v2 (RATE) | TOC (Def. 2, Eq. 2.2), RATE (Def. 3), AUTOC and Qini (Ex. 2, 3, Prop. 2, Eq. 2.4), the estimator Eq. 2.8–2.10, and the IPW score with known π. Ties are broken by averaging over all orders (App. A.2). Asymptotic normality is Thm. 3; inference is by the half-sample bootstrap (Lemma 4, Cor. 5). A learned rule is evaluated "conditional on S(·)" (Sec. 2), trained and evaluated on separate halves (Sec. 5). "We recommend starting with the AUTOC metric if one is unsure" (Sec. 8). | Sec. 1–8 and App. A.1–A.4, read through a reader agent; the quoted places (Eq. 2.4, 2.10, Sec. 2 "conditional on S(·)", Lemma 4, Cor. 5, Sec. 8, A.2, A.4) were checked in the extracted text by me; proofs (App. B) not read |
| Howard, Ramdas, McAuliffe, Sekhon, arXiv 1810.08240 (confidence sequences) | Coverage holds at every stopping time (Lemma 3, Sec. 1). The empirical-Bernstein bound for bounded observations is Thm. 4, Eq. 23, with the closed form Eq. 24. Sec. 4.2 gives the sequential ATE under a per-unit Bernoulli coin with known P_t, using the IPW score Eq. 25 and the variance process Eq. 26. Predictions may be any predictable sequence. | Sec. 1 (in part), 3 (Eq. 14, Prop. 3), 4 (Thm. 4, Eq. 23–26) |
| Johari, Pekelis, Walsh, arXiv 1512.04922 (always-valid inference) | Def. 1: an always-valid p-value controls error at any stopping time. The mSPRT is Eq. 7–9. For binary data the two-stream case is only approximately valid, through the CLT (Sec. 6). | Sec. 4 (Def. 1, Thm. 1), 5 (Eq. 7–9), 6 (opening, 6.1) |
| Fabijan et al., KDD 2019 (sample ratio mismatch) | "To detect an SRM, a chi-square test can be used. If the test determines an unlikely difference between the configured and observed numbers, analysts must investigate the root cause" (Sec. 2.3). Sec. 4.2: SRMs make the analysis invalid. Sec. 5.4: variant interference, for example an experimenter who pauses a variant. | Sec. 2.3, 4.1–4.2, 5.4 (excerpts) |
| Phase 0 sources (PREREG_Z19_DRAFT §1): Dudík et al. 2011, Swaminathan & Joachims 2015, Swaminathan et al. 1605.04812, Bottou et al. 2013, Kohavi et al. 2009, Martino et al. 2016 | DR and IPS, clipping, the slate pseudoinverse, the sample-size rule, and ESS, as used in Phase 0 | as recorded there |
| Hainmueller, Hopkins, Yamamoto 2014 (conjoint AMCE) | **not read**: the author URL returned 404 and SSRN returned 403. Dasgupta et al. stand in for the unbiasedness argument. | — |
| Johnson, Lewis, Nubbemeyer 2017 ("Ghost Ads") | **not read**: SSRN returned 403, and the author page is behind a password | — |

What follows from them:
- **The per-hint coin makes each hint a factor of a randomised factorial design.** Its main effect, averaged over the randomisation of
  the other coins, is estimated without bias, with no additivity assumption (Dasgupta et al. Thm. 4.1).
  - Dasgupta et al. weight the other factors' levels equally. Here they are weighted by the logged coin distribution: shown with
    1 − ρ, withheld with ρ.
  - That weighting is my extension, stated as the estimand (§4.1). It is not their theorem.
- **Whether the labels carry signal is a question about treatment-effect heterogeneity,** that is, whether a rule ranks the pairs by
  their effect. RATE answers it with valid inference for a rule fit on other data (Yadlowsky et al.).
- **The harm guardrail is the Sec. 4.2 setting of Howard et al.,** a per-unit coin with known P_t. It is checked daily, and stopping
  at any check keeps the guarantee.
- **A sample-ratio check on the logged coins comes before any analysis** (Fabijan et al.).

## 3 The design

### 3.1 The coins, in the order the server draws them

For one action, `intuition.before` at 78286bc2 draws as follows; steps 1–2 and 4–5 are unchanged:
1. The ranking, the gate (`gate.decide`; production runs it in shadow, so the places are the ungated ones) and the ε pick
   (`learning.EPSILON` = 0.1) give the would-be shown list `shown_obj`. The offer propensities `offer` are logged as now.
2. **The whole-set hold-back** with probability q = `HOLD_BACK` (production: 0.2). Unchanged: if it fires, nothing is shown and no
   per-hint coin is drawn.
3. **NEW, the per-hint coins.** These apply only if the action is eligible, the whole-set coin did not fire, and ρ > 0.
   - **Every hint in `shown_obj` that is not exempt gets its own independent coin.** With probability ρ it is withheld, and it is
     removed from `shown_obj`.
   - **Exempt** are the hints whose hashtags contain `topic:requirement` (in the older stored spelling also `thema:requirement`).
     They are always shown here, logged as exempt, and get no label.
   - **The coin set** is the list of hints that got a coin, in the order of `shown_obj` before the coins.
4. The order shuffle (Z7g, production `order_shuffle` = 0.3) runs as now on what remains, if at least 2 are left.
5. Repeat suppression (`s.shown`) and the daily cap (`_daily`) record only hints actually shown, as for the whole-set hold-back today.

**Exempt is one named class, the user's rules, and nothing else:**
- **Why the user's rules (C1).** A `topic:requirement` hint carries a rule or decision of the user.
  - Its harm, a broken rule, is invisible to the outcome `ok` and so to the guardrail (§10).
  - It is the one class whose cost the run cannot see.
  - The exemption costs 4.84 % of the shown slots (24 distinct hints).
  - These hints stay under the whole-set coin at q = 0.2, as since 2026-11-16, so nothing changes for them.
- **Why not importance ≥ 3** (draft 1's exemption, removed in draft 2):
  - Parity: the whole-set hold-back has withheld every class at 20 % since 2026-11-16, and no class with a measured special risk is
    known.
  - Measurement: an exemption of 35 % of the shown slots would remove from measurement the hints thought to matter most.
  - Importance ≥ 3 stays a report-only split (§5.2).

A withheld hint is not named in the answer: the agent sees fewer hints, nothing else. This is the same as the whole-set hold-back
today (comment at `intuition.py` 442–446: "The answer does not say it").

### 3.2 What is logged (data.before of the experience)

**Eligible** means exactly the filter of `z19_count.sql`, and of the coordinator's count of 2026-12-25: `before.offer` and
`before.hold_probability` are both present and not null. `hold_probability` is logged only for eligible actions (`intuition.py` 547),
so this is the server's own eligibility.

On every eligible action whose whole-set coin did not fire, when ρ > 0:
- `withhold_probability`: ρ;
- `withhold_coins`: the coin set, in order (empty if `shown_obj` was empty or held only exempt hints);
- `withheld`: the ids withheld by the per-hint coins;
- `withhold_exempt`: the exempt ids that were shown without a coin.

`shown`, `offer`, `hold_probability`, `held_back`, `exploration_id`, `gate` and `order` stay as now. Because step 3 is skipped when the
whole-set coin fires, every action with `held_back` non-empty lacks these keys, by construction.

### 3.3 The switch, and what the coin does not touch

- A new config key `withhold` (float, default **0.0 = off**), read at start like `hold_back` (`server.py` 512). It is clamped to
  [0, 0.25], and a value outside that range falls back to 0.
- **Kill switch:** set `withhold` to 0 and restart the server. The coordinator does it and records it.
- **Not touched, and named as such:**
  - **Error hints** after a failed action (`error_hints`, `vi_after`, with their own coin `error_hold_probability` at
    `intuition.py` 815) get no per-hint coin. `hold_back` stays at its live value 0.2, because it also drives that coin. The user
    decided on 2026-12-04 that the L1 error-hint hold-back stays at 1 in 5.
  - **Prompt hints** (`vi_prompt_context`, before a user prompt) get no per-hint coin.
  - **The company query adapter of 0.85.0** reorders only the vector search of `vi_recall` (`vector.py` 446–460). The hint candidates
    of `intuition.before` do not come from that search.
    - It does learn from the hints an action showed (`company_adapter.feedback(…, shown)`, `intuition.py` 798), as the bandit does
      (`bandit.book_entry`).
    - So a withheld hint gives them no feedback, as under the whole-set hold-back today (§10).
  - The gate (shadow), the order-shuffle, use-rate (off) and nudge (`feedback_nudge_off` 0.2) settings run as they are. The per-hint
    coin is independent of all of them.

### 3.4 ρ, and the harm budget

**ρ = 0.25, the top of the clamp.**
- **Why this high:** at the pinned volume, ρ = 0.15 would need about 1.5 times as many pairs for the same precision of the score,
  because Var(Γ) ∝ 1/ρ + 1/(1 − ρ): 7.84 against 5.33. The run would then last past the 91-day maximum.
- **What it costs:** with q = 0.2, a given non-exempt hint is not shown in q + (1 − q)·ρ = **40 %** of the eligible actions, instead
  of 20 % today. A `topic:requirement` hint stays at 20 %.
  All four hints of a four-hint action are withheld by the coins with probability ρ⁴ ≈ 0.4 %, on top of the whole-set hold-back.
- **The evidence on harm is weak but not alarming:**
  - the Z7 total effect of showing hints was +0.8 points (95 % interval −4.2 to +7.2; PREREG_Z19_DRAFT §2);
  - the stratified hold-back difference was +0.1 ± 1.0 points (SE; VI insight:d0f95e40);
  - Phase 0 found +0.5 points on test (descriptive).
- **What stops harm:** the one-sided sequence of §8 stops the run in time to protect users only against large harm:
  - a harm δ of 4 points of success with 81 % probability by the pair target;
  - 6 points with 86 % probability by day 28 (§6.2).

## 4 Estimands, labels and estimators

### 4.1 Unit and estimand

- **Unit:** the pair (h, a) of a hint h in the coin set of action a. The outcome is r = `ok` (1 = `ok:yes`, 0 = `ok:no`). An action with
  neither tag, or both, has no label; it is left out and counted, as in Phase 0 C5.
- **The pair's coin:** x = 1 if h was shown, 0 if withheld. P(x = 1) = 1 − ρ, with ρ the logged `withhold_probability`.
- **The estimand of a hint, τ_h:** the mean over its pairs of r(h shown) − r(h withheld). The other hints' coins are drawn from their
  logged distribution, and everything else is as logged: ranking, ε, gate, order and history.
- This is a main effect in the sense of Dasgupta et al., weighted by the coin distribution (§2). It needs no additivity across hints.

### 4.2 The pair score

Γ = (x − (1 − ρ)) / (ρ(1 − ρ)) · (r − m),
- which is 1/(1 − ρ) · (r − m) if h was shown,
- and −1/ρ · (r − m) if h was withheld.

m is a baseline that does not depend on the pair's own coin, so E[Γ | everything but x] = r(1) − r(0) for any such m. This is the
known-π IPW/AIPW score of Yadlowsky et al. Sec. 2.2 / Eq. 2.11, with m̂(·, 1) = m̂(·, 0) = m, and Howard et al. Eq. 25.

- **The baseline m:** the mean `ok` of the action's stratum (instance, tool), always fitted on data outside the pair's own part.
  - **Test pairs** use the means of all of train.
  - **Train pairs** are cross-fitted: train conversations are split into two halves (`random.Random(20261226)` over the sorted
    ids), and each half uses the other half's means.
  - **For the pooled effect over all pairs (§5.2),** test pairs are cross-fitted the same way against train, and train against test.
  - A stratum with fewer than 20 labelled actions in the fitting data uses the fitting data's overall mean.
- **The robustness version:** m = 0 throughout, the pure IPW score.

### 4.3 Split

By conversation: **60 % train, 40 % test**, with `random.Random(20261225)` over the sorted conversation ids. An action without a
conversation is its own cluster, as in Phase 0 C4. There is no dev split, because nothing is tuned (the selector threshold is fixed in
§5.2).

### 4.4 Labels (train only)

**L(h)** = the mean of Γ over the train pairs of a level. The label comes from the first level where both sides have at least 200
pairs (shown at least 200 and withheld at least 200):
1. the hint;
2. (content group, made by);
3. made by;
4. all pairs.

- "Made by" and the content group are defined as in AMEND_Z19_3 C3. The content group is the `content_cluster` entry of the analysis
  copy.
- Level 4 gives every pair the same label, so it ranks nothing.
- The count per level is reported.

### 4.5 The decision statistic: AUTOC on test

- **The rule:** S(h, a) = L(h), from train.
- **The order:** the test pairs sorted by S, descending, with n test pairs.
- **The estimate:**
  θ̂ = (1/n) Σ_k Γ_(k) · (H_n − H_(k−1) − 1),
  where H_j is the j-th harmonic number. This is the exact plug-in of Eq. 2.9 with α(u) = 1:
  - TOC(j/n) = (1/j) Σ_{k≤j} Γ_(k) − Γ̄;
  - the weights then follow by exchanging the sums. A numeric check against the direct definition agrees to 1e-12.
- **Ties:** every pair of a tied block gets the block's mean weight. This equals averaging over all orders inside the block
  (Yadlowsky et al. App. A.2).
- **Qini** is reported alongside, not decided on: α(u) = u, with weights (n − k + 1)/n² − (n + 1)/(2n²), and the same tie rule.
- **Inference: the half-sample bootstrap by conversation.**
  - 10,000 draws, `numpy.random.default_rng(20261225)`.
  - Each draw takes half of the test conversations (⌊C/2⌋, without replacement) with all their pairs, and recomputes θ̂ with the same
    labels and the same m.
  - σ* is the standard deviation of the draws (Lemma 4: √n(θ̂* − θ̂) has the same limit as √n(θ̂ − θ)).
  - The one-sided 95 % lower bound is θ̂ − 1.645 σ*.
  - Resampling conversations instead of pairs is my extension for the clustering. The paper assumes iid units and does not discuss
    clusters.

## 5 Decision and descriptive results

### 5.1 The only decision: "the per-hint labels carry signal"

**Precondition, the pair target:** the decision is taken only if the run reached its target of **41,100 coin pairs** (§7), counted
from the design field `withhold_coins`.
- If the run ends at the 91-day maximum below the target, the result is **"no decision (underpowered)"**. Every number of §5.2 and θ̂
  with its bound are still reported, descriptively.

When the target is reached, the result is one of three:
- **Yes**, if all hold:
  - the AUTOC lower bound θ̂ − 1.645 σ* > 0 (H0: θ ≤ 0, Yadlowsky et al. App. A.4);
  - the AUTOC point estimate with the robustness score (m = 0) is also > 0;
  - the gates of §8 passed: no SRM stop, no harm stop, and logging complete.
- **No**, if the gates passed and the lower bound is ≤ 0. The labels then rank no effect heterogeneity of the size §6 can detect.
  It does not mean "no heterogeneity".
- **No decision**, in either of these cases:
  - the two scores disagree in sign (not robust; this mirrors Phase 0 §6);
  - a gate of §8 stopped the run. That outcome is reported as such: a harm stop is itself a finding about hints.

### 5.2 Descriptive, with no decision

- **The pooled average effect of one hint.**
  - The mean Γ over **all** pairs, train and test, with m cross-fitted between the two parts (§4.2). It uses no label, so the split
    does not need to protect it.
  - Interval: cluster bootstrap by conversation, 10,000 resamples with replacement, seed 20261225.
  - Also given split by:
    - made by;
    - importance ≥ 3 against the rest;
    - slate size (the size of the coin set, 1–4);
    - tool family (shell, MCP, other).
- **The selector (b): show a hint of the coin set iff L(h) ≥ 0.**
  - Its value on the non-held test actions, against the logged rule "show the whole coin set", uses exact IPW under the product design:
    w = Π_{h ∈ coin set} 1[x_h = π_h] / P(x_h).
  - The ESS is reported. Every subset of the coin set has positive probability, so the selector is identifiable on every action, and
    the report says so.
  - SNIPS is the check. The Phase 0 pseudoinverse is reported too: here it is exact under the product coins, given linearity.
- **The Phase 0 hurdle (PREREG_Z19 §6, the last falsifier), report only.**
  - The made-by labels from the per-hint coins are set beside the same groups' whole-set hold-back contrast in the same window, the
    Phase 0 estimator over the shared coin.
  - A sign disagreement where both 95 % intervals exclude 0 is named. The whole-set side is the Phase 0 design, so its intervals are
    wide.
- **The exemption:** the count of exempt slots and of distinct exempt hints, against the pinned 4.84 %.
- **Carryover:** the count of withheld hints that were shown later in the same conversation within `REPEAT_S` (§10).
- **Report-only splits of θ̂ and of the pooled effect:**
  - by release block (§9);
  - by logged router;
  - by use-rate arm, if it is switched on during the run.
  Each cell gets its n and its interval, and none decides anything.
  - **Not split by order arm.** The arm is drawn after the coins, and only if at least 2 hints remain (`intuition.py` 455), so it
    conditions on the coins. This is the flaw AMEND_Z19_2 B2 had in Phase 0.
  - **Not split by gate arm.** Production runs the gate in shadow, where every conversation is control.

## 6 Power, on the pinned counts

**Source:** the coordinator's design-only count on production, 2026-12-25 14:48–14:49Z (date -u). The filter is `before.offer` and
`before.hold_probability` not null, the same as `z19_count.sql`. No `ok` tag and no `data.after` were read. Window 2026-12-11 to
2026-12-24, 14 full days.
- **Volume:** 3,561 eligible actions, **254.4 a day**. The window includes the holidays (2026-12-20: 3 actions); 2026-12-11 to 12-16
  average about 380 a day.
- **Held:** share 0.2061.
- **Shown hints:** a mean of 3.554 per non-held action (sizes 1: 275, 2: 169, 3: 98, 4: 2,285 of 2,827).
- **Exempt:** 486 of 10,047 shown slots (4.84 %) are `topic:requirement` hints (count of 14:55:48Z).
- **Taken from Phase 0, not counted now:** 94.8 % of eligible actions with an `ok` label, and p(ok) ≈ 0.50.

### 6.1 Labels and the pooled effect

- Coin pairs a day = 254.4 · (1 − 0.2061) · 3.554 · (1 − 0.0484) ≈ **683**.
- Labelled pairs a day ≈ 648.
- 40 % of the pairs are test pairs.
- Every row is printed by [`scripts/z19_phase1_power.py`](../scripts/z19_phase1_power.py).

| days | ρ | labelled pairs (test) | pooled-effect MDE, all pairs | AUTOC: ±δ/2 split | AUTOC: top 10 % | Qini: ±δ/2 | not shown per hint |
|---|---|---|---|---|---|---|---|
| 28 | 0.15 | 18,100 (7,300) | 2.9 pp | 11.8 pp | 17.8 pp | 9.4 pp | 33 % |
| 60 | 0.15 | 39,000 (15,600) | 2.0 pp | 8.0 pp | 12.1 pp | 6.4 pp | 33 % |
| 28 | **0.25** | 18,100 (7,300) | 2.4 pp | 9.7 pp | 14.6 pp | 7.8 pp | **40 %** |
| **≈ 60 (target)** | **0.25** | **≈ 39,000 (15,600)** | **1.6 pp** | **6.6 pp** | **10.0 pp** | **5.3 pp** | **40 %** |
| 91 (max) | 0.25 | 58,900 (23,600) | 1.3 pp | 5.4 pp | 8.1 pp | 4.3 pp | 40 % |

How the columns are computed:
- **Pooled-effect MDE:** two-sided 5 %, 80 % power, 2.80 · √(p(1 − p) / (N ρ(1 − ρ))) over all N labelled pairs, with the pairs
  treated as independent.
- **AUTOC and Qini columns:** the smallest δ that one-sided 5 % and 80 % power detects on the test pairs when the rule ranks perfectly.
  - "±δ/2 split": half the pairs have +δ/2 and half −δ/2. AUTOC = 0.347 δ, Qini = 0.125 δ.
  - "top 10 %": 10 % of the pairs have +δ and the rest 0. AUTOC = 0.230 δ.
  - Var(Γ) ≈ 0.25 · (1/(1 − ρ) + 1/ρ).
- These are **lower bounds**:
  - labels from train are noisy, so the real rule ranks worse than perfectly;
  - clustering widens every interval.
- **The target:** 41,100 coin pairs give about 39,000 labelled pairs. That puts the AUTOC at about 10 pp for concentrated and 6.6 pp
  for diffuse heterogeneity.
  - At 254 a day it is reached in about 60 days; at 380 a day, in about 40.
- **What this says before the run:** Phase 1 detects only large differences between hints, several points of success.

### 6.2 Sensitivity of the harm sequence (F3)

A simulation of §8 rule 3 as now specified ([`scripts/z19_phase1_power.py`](../scripts/z19_phase1_power.py), seed 20261226,
400 runs per cell):
- the pinned shown-size mix, each slot exempt with probability 0.0484;
- ρ = 0.25, so c₀ = 4;
- p(ok) = 0.50;
- the labelled actions the target implies, about 11,520 (5,361 after 28 days); actions whose coin set is empty drop out;
- δ = ok(all shown) − ok(at least one withheld).

| true δ | stop by the pair target | stop by day 28 |
|---|---|---|
| 0 | 0.2 % | 0.0 % |
| 3 pp | 48 % | — |
| 3.5 pp | 68 % | — |
| 4 pp | **81 %** | 38 % |
| 4.5 pp | 91 % | — |
| 5 pp | 97 % | 66 % |
| 6 pp | — | **86 %** |
| 7 pp | — | 97 % |

- **80 % power:** δ ≈ 4 pp by the pair target, and ≈ 5.5 pp by day 28. This meets the coordinator's aim of about 4 pp by the end.
- **"No harm stop" therefore reads:**
  - at the end, no harm of about 4 points or more;
  - in the first four weeks, only harm of about 6 points is caught reliably.
  - **A harm of 1–3 points would usually go unseen. That is the harm the user accepts with this run,** for at most 91 days, and only
    on hints outside the user's rules.
- **Draft 2's table was wrong** (E1): its two-sided 95 % sequence, computed correctly, catches 4 pp in only 12 % of runs (coordinator's
  rerun). The gain comes from three changes: one side instead of two, α_g = 0.20 instead of 0.05, and m = 100.
- **Not used:** a betting confidence sequence (Waudby-Smith & Ramdas). It might be tighter, but it was not read, and the stitched
  sequence reaches the aim.

## 7 Run length and stopping

- **Start:** the coordinator's recorded switch-on time (date -u), t0.
- **End, whichever comes first, but never before t0 + 28 days** (four whole weeks):
  - the coin set holds **41,100 pairs** (counted from `withhold_coins` alone, never from an outcome);
  - **t0 + 91 days**, the maximum.
- **Why 91 days:** this is my proposal, and the coordinator may shorten it with the user.
  - It is 13 weeks, so the weekly cycles are whole.
  - At the pinned volume the target falls near day 60, so the maximum leaves room for a slower period like the holidays.
  - It still ends before the L1 error-hint hold-back's 120-day cap (2026-12-04 + 120 d = 2027-04-03), if the run starts by the end
    of 2026-12.
- **The end itself:** the coordinator sets `withhold` to 0 and records the time, t1. The analysis window is [t0, t1).
- **Early stop:** only by the gates of §8. A run stopped early is analysed under §5.1 as "no decision (stopped)", with every number
  reported.

## 8 Guardrails and gates (run by the coordinator, daily)

A monitor script (`scripts/z19_phase1_monitor.py`) is committed and frozen before go-live, and it only reads. It runs once a day on
the production data and prints aggregates only. It reads the design fields and, for the harm check alone, the `ok` of actions
grouped by one indicator. It never computes a per-hint label.

1. **Logging completeness.** Among the eligible actions (§3.2) with `held_back` empty, every one must carry `withhold_probability`
   and `withhold_coins` while ρ > 0. Missing records above 0.5 % of such actions on a day mean: stop and investigate.
2. **SRM.** Withheld coins against coin-set size times ρ: a two-sided exact binomial test on the cumulative counts (the coins are
   independent). **p < 0.001** means stop and investigate, and the run counts as stopped.
   - Fabijan et al. name the chi-square test and no fixed threshold in the parts read; 0.001 is my choice.
   - Reported beside it: the share of coin-set actions without an `ok` label, split by "any withheld" against "none withheld". A
     difference here is outcome missingness caused by the coin, and it is named.
3. **Harm (confidence sequence).**
   - Units: the eligible, non-held actions with a non-empty coin set and a label, in time order.
   - Z_t = 1 if no hint of the action was withheld, with P_t = (1 − ρ)^k, where k is the action's coin-set size.
   - X_t is Howard et al. Eq. 25 with Ŷ_t(1) = Ŷ_t(0) = the mean `ok` of all earlier units (0.5 for the first). It estimates
     δ = ok(all shown) − ok(at least one withheld).
   - The first term of Eq. 25 is 0, and |Y − Ŷ| ≤ 1, so X_t lies in [−c₀, c₀] with c₀ = 1/min_k min(P, 1 − P), over k = 1 … 4. At
     ρ = 0.25, c₀ = 1/0.25 = 4 (k = 1).
   - X_t is mapped to [0, 1] by X′ = (X + c₀)/(2c₀), so the scale is c = 1. With X̄′_t the running mean and the predictable
     prediction X̂′_i = X̄′_(i−1) (0.5 for the first), V_t = Σ_{i≤t} (X′_i − X̂′_i)².
   - **The one-sided lower bound for the mean of X′:** X̄′_t − u(V_t)/t (Thm. 4, Eq. 23). u is the stitched boundary of Thm. 1,
     Eq. 8, with:
     - h(k) = (k + 1)^s ζ(s), which is Eq. 10;
     - η = 2, s = 1.4, l₀ = 1, c = 1;
     - **m = 100**, near the variance process the design implies: V ≈ 100 after 28 days and ≈ 200 at the target. Howard et al.
       Prop. 3 shows for the normal mixture that the boundary is tightest near its tuning time, and m plays that role here.
     - crossing probability **α_u = 0.10**.
   - **Thm. 4 is read conservatively.** As extracted, it gives the one-sided statement with probability ≥ 1 − 2α_u. So α_u = 0.10
     gives a guardrail error of at most **α_g = 0.20**.
     - A check: with η = 2, s = 1.4, m = 1 and α_u = 0.025, this boundary stays below Eq. 24, the paper's simplified upper bound
       (asserted in the script).
   - **Why α_g = 0.20:** a false harm stop only ends the run early, at the cost of the experiment, and it hurts no user. A missed harm
     hurts users. The simulated false-stop rate at δ = 0 is 0.2 % (§6.2).
   - **Stop for harm** when the lower bound, mapped back to δ, is > 0. Hiding hints is then shown to cost success.
   - The guarantee holds at every daily look (Lemma 3). The sensitivity is in §6.2.
4. **Technical.** An exception in the new code path stops the run (kill switch, §3.3). The server already logs exceptions; the
   coordinator checks the log at the daily look.

A stop under 1–4 is recorded by the coordinator with time, cause and numbers. After a stop, Phase 1 restarts only with a new yes from
the user.

## 9 Non-stationarity

- **Releases during the run are allowed.** Propensities are logged per action, so the coins stay valid across releases.
- Every restart and release in [t0, t1) is listed with its time. θ̂ and the pooled effect are reported per release block (report only).
- The other arms (order, nudge, and use rate if it is switched on) are independent of the coins. They change the population the labels
  describe, not their validity.

## 10 Limits, named before the run

- **The outcome:** `ok` is a proxy for success, as in Z7 and Phase 0. In particular it does not see a user rule that was broken
  because its hint was withheld. That is why `topic:requirement` hints are exempt (§3.1).
  - A rule stored without that tag is not protected.
  - Hints of importance ≥ 3 are not exempt; their split is reported (§5.2).
- **Carryover.** A withheld hint is not recorded as shown, so it may be shown in a later action of the same conversation. This is the
  same as for the whole-set hold-back. τ_h is therefore the effect of withholding h at this action, given the history, not of never
  showing it. The count is reported (§5.2).
- **Learning loops.** The bandit (`bandit.book_entry`) and the company adapter (`company_adapter.feedback`) learn only from shown hints.
  - A withheld hint gets no update at this action, so the coins slowly change later rankings.
  - The labels stay unbiased for each action, given its history. What drifts is the population of later actions.
  - The whole-set hold-back has the same property today.
- **The estimand depends on ρ and on the other arms.** A main effect averaged over the other coins at ρ = 0.25 is not the effect under
  a different selector. The selector's value (§5.2) is estimated directly and is not composed from the labels.
- **Hints from further back** are reached only through ε, as in Phase 0. A policy that promotes a rest candidate is not what Phase 1
  identifies.
- **The router's ranking** may itself be a random draw (the bandit). The coins are conditional on it, as are all the estimates.
- **The power** is limited (§6): only large heterogeneity and a harm of about 4 points or more are detectable.

## 11 Data handling

- The analysis reads nothing before t1.
- **The copy.** After t1 the coordinator makes a read-only copy of the production database (SQLite backup API, as for Phase 0) and
  records its sha256. It is analysed on the workstation only, under `systemd-run --user --scope -p MemoryMax=8G`, `OMP_NUM_THREADS=4`.
- **The analysis script** `scripts/z19_phase1.py` is committed before the copy is read. Any implementation choice this plan leaves
  open goes into a dated amendment, also before any outcome is read. Its unit tests run on a synthetic outcome (a seeded Bernoulli), as
  in Phase 0.
- **What becomes public:** only aggregates go into the RESULT and the public repository. No hint ids, no hint text, no host, user or
  instance names.
- **Deletion:** the copy is deleted after the report, with a tombstone line (path, sha256, time, reason).

## 12 Pins and approvals

**Pins read by the coordinator from production on 2026-12-25 at 14:48:14Z and 14:49:23Z (date -u), read-only.** Absent keys take the
defaults of `vi_mcp/config.py` at 78286bc2.

| Pin | Value | Used in |
|---|---|---|
| `hold_back` | 0.2 | §3.3, §3.4, §6 |
| `gate_stage` | shadow (so `gate_share` does not apply) | §3.1, §5.2 |
| `order_shuffle` | 0.3 | §3.1, §5.2 |
| `use_rate_share` | absent, so 0.0 (off) | §5.2, §9 |
| `feedback_nudge_off` | absent, so 0.2 | §3.3 |
| `withhold` | absent | §3.3 |
| backend | SQLite | §11 |
| eligible actions, 2026-12-11 to 12-24 | 3,561 (254.4 a day); held 0.2061; non-held 2,827, mean shown 3.554 | §6 |
| shown slots with importance ≥ 3 | 34.97 % of 10,047 | §3.1 |
| shown slots with `topic:requirement` (14:55:48Z, same window and filter) | 486 of 10,047 (4.84 %), 24 distinct hints, 211 of the 486 slots also importance ≥ 3 | §3.1, §6 |

| Step | Approval |
|---|---|
| This draft, checked by the coordinator, then frozen | the user's yes of 2026-12-25 (above); the coordinator's check |
| The implementation (branch `z19-phase1`, off by default) and the monitor script | local commits; the coordinator recounts and scans names |
| Release and deploy | the coordinator |
| Switch-on (`withhold` = 0.25), every daily look, the end and any stop | the coordinator, recorded with date -u |
| The read-only copy after t1 and the analysis | covered by the user's yes of 2026-12-25; the analysis follows this plan |
