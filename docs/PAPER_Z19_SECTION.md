# Z19 Phase 1: counterfactual labels for single hints by per-hint withholding — methods

*A paper section, written 2026-12-26 on branch `z19-phase1`. Each number names its file and the commit in which that file reached the
state cited; the list for the recount is at the end.*

**Status: methods only. There is no outcome and there are no data.**
- The design is pre-registered and frozen (2c69efa8).
- The implementation is c121796d, released in vi-mcp 0.86.0 (27007e22, tag v0.86.0). The coordinator reports it deployed to the
  production host on 2026-12-26 with withholding **off**.
- At ρ = 0 the server draws no per-hint coin and logs no per-hint key. So no Phase 1 action exists yet.
- Switching it on (ρ = 0.25) needs the user's separate yes to the harm the run accepts (§5). Until then withholding stays off, and as
  of 2026-12-26 the coordinator reports it off.
- Everything below describes what will be measured and how it will be decided, fixed before any outcome exists.

## 1 The question, and what Phase 0 left open

**The VI's hints.** Before an agent acts, the VI shows it at most four hints from memory. We want a label per hint: does showing *this*
hint raise the chance that the action succeeds? A router trained on such labels could prefer the hints that help.

**Phase 0.** It tried to get these labels from the logs of the existing design, and ended with **no decision** (RESULT_Z19_PHASE0.md,
37f56507):
- the doubly robust router arm had an effective sample size of 21;
- it was identifiable on only 1,120 of 4,354 test actions (25.7 %).

PREREG_Z19_PHASE1 §1 (frozen with 2c69efa8) names two causes in the design, not in the estimator:
- **One coin for the whole set.** The only randomisation that hides a top hint is the whole-set hold-back. It hides all hints of an
  action at once, so all of an action's hints share one contrast. Only 7 of 870 labels could be formed at the level of the single
  hint (RESULT_Z19_PHASE0).
- **Identifiability.** A policy that drops one hint and shows the others has probability 0 under that design. No re-weighting of the
  logs can estimate it.

**Phase 1** gives every shown hint its own independent coin with a logged probability. Each hint then has its own randomised contrast.
Every subset of the would-be-shown set has a positive probability, so a policy that drops some hints becomes identifiable.

## 2 Design

### 2.1 The coins, in the order the server draws them

PREREG_Z19_PHASE1 §3.1, as implemented in `vi_mcp/intuition.py` (c121796d):
1. **Ranking.** The ranking, the gate (in shadow in production) and the ε pick give the would-be shown list. The offer propensities
   are logged as before.
2. **The whole-set hold-back,** unchanged, with q = 0.2. If it fires, nothing is shown and no per-hint coin is drawn.
3. **New: one coin per hint.** Only on eligible actions that were not held back, and only when ρ > 0. Each hint that is not exempt
   is withheld independently with probability ρ.
4. **The order shuffle,** unchanged, on what remains.
5. **Repeat suppression and the daily cap** count only hints actually shown.

A withheld hint is not named in the answer: the agent sees fewer hints, and nothing else changes. This is the same as under the
whole-set hold-back. One visible trace is shared with that hold-back: the closing line "N more hits" counts withheld hints too
(AMEND_Z19_PHASE1_1 I4).

**Exempt: the user's rules.** Hints tagged `topic:requirement` get no coin. They carry a rule or decision of the user, and the outcome
`ok` cannot see a broken rule, so the run could not see this harm. They stay under the whole-set hold-back as before. AMEND_Z19_PHASE1_1
I1 corrects the older stored spelling the prereg named: the code exempts all four spellings of the class. In the pinned window these
hints held 486 of 10,047 shown slots (4.84 %), from 24 distinct hints.

**Not exempt: importance ≥ 3.** A first draft exempted these hints as "the warnings". That was wrong, and it was corrected before the
freeze (PREREG §"Changes from draft 1"):
- the warning that stays visible is the router's separate risk line, not a hint of importance 3;
- such hints held 34.97 % of the shown slots;
- the whole-set hold-back had withheld them like all others since 2026-11-16.
Their split is reported only.

**Logged per action** (PREREG §3.2):
- `withhold_probability` (ρ);
- `withhold_coins` (the hints that got a coin, in order);
- `withheld`;
- `withhold_exempt`.

"Eligible" is the server's own definition: `offer` and `hold_probability` are present and not null.

**Not touched** (§3.3):
- the error hints after a failed action, which keep their own coin;
- the hints before a user prompt;
- the company query adapter, which reorders only the vector search of `vi_recall`.

The learning loops (bandit, adapter) receive only the hints that were shown, as under the whole-set hold-back.

### 2.2 ρ and its cost

**ρ = 0.25,** the top of the accepted range [0, 0.25]. Any other configured value switches the experiment off (AMEND I3).
- Var(Γ) ∝ 1/ρ + 1/(1 − ρ), which is 5.33 at ρ = 0.25 and 7.84 at ρ = 0.15. At 0.15 the run would need about 1.5 times as many pairs
  and would pass its 91-day maximum (PREREG §3.4).
- **The cost:** a given non-exempt hint is not shown in q + (1 − q)ρ = 40 % of eligible actions, instead of 20 % before.

## 3 Estimand, score and decision

**Unit and estimand** (PREREG §4.1):
- **Unit:** the pair (h, a) of a hint h in the coin set of action a.
- **Outcome:** r = 1 for `ok:yes` and 0 for `ok:no`. An action with neither tag or both has no label and is counted.
- **Estimand τ_h:** the mean over h's pairs of r(h shown) − r(h withheld). The other hints' coins follow their logged distribution, and
  everything else is as logged.

τ_h is a main effect in the sense of Dasgupta, Pillai and Rubin (arXiv:1211.2481, Thm. 4.1: unbiased "averaging over the randomization
distribution", with no additivity assumption). They weight the other factors equally; here the weights are the coin distribution. That
weighting is our extension, stated as the estimand.

**Pair score** (§4.2): with x = 1 if h was shown,

  Γ = (x − (1 − ρ)) / (ρ(1 − ρ)) · (r − m).

This is the known-propensity IPW/AIPW score of Yadlowsky et al. (arXiv:2111.07966, Sec. 2.2) and of Howard et al. (arXiv:1810.08240,
Eq. 25).
- m is the mean `ok` of the action's (instance, tool) stratum, always fitted outside the pair's own part (cross-fitted).
- The robustness version uses m = 0.

**Split, labels and statistic** (§4.3–4.5):
- **Split:** 60 % train and 40 % test, by conversation, with `random.Random(20261225)`.
- **Label L(h):** the mean Γ over train pairs, from the first level of a fixed hierarchy that has at least 200 shown and 200 withheld
  pairs: hint → (content group, made by) → made by → all.
- **Decision statistic:** the AUTOC of Yadlowsky et al. on test pairs ordered by L(h):

  θ̂ = (1/n) Σ_k Γ_(k) (H_n − H_(k−1) − 1),

  with H_j the j-th harmonic number. This is the exact plug-in of their Eq. 2.9 with α(u) = 1.
  - Tied blocks get their mean weight (their App. A.2).
  - Qini is reported alongside and decides nothing.
- **Inference:** the half-sample bootstrap of their Lemma 4 and Cor. 5, by conversation instead of by unit (our extension, for
  clustering): 10,000 draws, seed 20261225, one-sided 95 % bound θ̂ − 1.645 σ*.

**The decision** (§5.1) is taken only if the run reaches **41,100 coin pairs**, counted from the design field `withhold_coins` and
never from an outcome. Otherwise the result is "no decision (underpowered)". The possible results:
- **Yes:** the lower bound is > 0, the m = 0 point estimate is also > 0, and all gates passed.
- **No:** the gates passed and the bound is ≤ 0. This means no heterogeneity of a size the run can detect, not "no heterogeneity".
- **No decision:** the two scores disagree in sign, or a gate stopped the run.

**Descriptive only** (§5.2):
- the pooled effect of one hint over all pairs, by cluster bootstrap;
- splits by made by, importance ≥ 3, slate size and tool family;
- the selector "show h iff L(h) ≥ 0", by exact IPW under the product design;
- the Phase 0 hurdle;
- carryover, and the exempt counts.

The order arm is deliberately **not** used as a split. It is drawn after the coins and only if two hints remain, so it conditions on
them; this was a flaw of Phase 0's AMEND_Z19_2.

## 4 Power on pinned production counts

**The pin** (PREREG §6 and §12). The coordinator read design fields only — no `ok` tag, no outcome — from production on 2026-12-25 for
the window 2026-12-11 to 2026-12-24:
- 3,561 eligible actions, 254.4 a day;
- held share 0.2061;
- a mean of 3.554 shown hints per non-held action;
- 4.84 % exempt slots.

That gives about 683 coin pairs and 648 labelled pairs a day. The target of 41,100 coin pairs falls near day 60 (about day 40 at the
pre-holiday rate of 380 actions a day).

The table is printed by `scripts/z19_phase1_power.py` (output `docs/z19_phase1_power.out.txt`, both frozen):

| days | ρ | labelled pairs (test) | pooled MDE | AUTOC, ±δ/2 split | AUTOC, top 10 % | Qini, ±δ/2 |
|---|---|---|---|---|---|---|
| 28 | 0.25 | 18,131 (7,252) | 2.4 pp | 9.7 pp | 14.6 pp | 7.8 pp |
| 60.2 (target) | 0.25 | 38,963 (15,585) | 1.6 pp | 6.6 pp | 10.0 pp | 5.3 pp |
| 91 (max) | 0.25 | 58,925 (23,570) | 1.3 pp | 5.4 pp | 8.1 pp | 4.3 pp |

- **Pooled MDE:** two-sided 5 % at 80 % power.
- **AUTOC and Qini columns:** the smallest δ that a one-sided 5 % test at 80 % power detects if the rule ranks perfectly.
- These are **lower bounds**. Train labels are noisy and pairs cluster within conversations.
- **What this says before the run:** Phase 1 can detect only large differences between hints, of several points of success.

## 5 Guardrails, checked daily

`scripts/z19_phase1_monitor.py` (c121796d, sha256 `bd9faf18…`) is a standard-library, read-only script. The coordinator runs it once a
day. It prints aggregates only and never a hint id. A test asserts that no object id appears in its output. Its four gates (PREREG §8):

1. **Logging completeness.** Every eligible, non-held action must carry `withhold_probability` and `withhold_coins` while ρ > 0. More
   than 0.5 % missing on a UTC day means stop.
2. **Sample-ratio mismatch.** The withheld coins are tested against coins × ρ with an exact two-sided binomial test on the cumulative
   counts; p < 0.001 means stop. This follows Fabijan et al. (KDD 2019, Sec. 2.3), who name the test but no threshold; 0.001 is our
   choice. Missing `ok` labels by arm are reported beside it.
3. **Harm, a one-sided confidence sequence.**
   - Units: labelled actions with a non-empty coin set, in time order.
   - Z = 1 if none of the action's hints was withheld, with P = (1 − ρ)^k for coin-set size k.
   - X_t is the IPW score of Howard et al. Eq. 25. It is bounded by c₀ = 4 at ρ = 0.25 and mapped to [0, 1].
   - The lower bound for δ = ok(all shown) − ok(at least one withheld) is X̄′_t − u(V_t)/t, mapped back (Thm. 4, Eq. 23). u is the
     stitched boundary of Eq. 8 with h(k) = (k + 1)^1.4 ζ(1.4), η = 2, m = 100 and α_u = 0.10.
   - Read conservatively, Thm. 4 then gives a guardrail error of at most α_g = 0.20.
   - **Stop** as soon as the lower bound is above 0. Coverage holds at every stopping time (Lemma 3), so the daily look costs no
     validity.
   - Why α_g = 0.20: a false stop ends only the experiment, while a missed harm hurts users.
4. **Technical errors** in the new code path, read from the server log. The kill switch is `withhold = 0` and a restart.

Two design checks are added, both of which stop the run (AMEND I5): more than one logged ρ, and a coin set larger than 4. Neither can
occur by the code.

**Sensitivity of the harm gate.** A simulation of the frozen rule, 400 runs per cell, gives the share of runs that stop:

| true δ | stop by the pair target | stop by day 28 |
|---|---|---|
| 0 | 0.2 % | 0.0 % |
| 3 pp | 48.0 % | — |
| 4 pp | 81.0 % | 37.8 % |
| 5 pp | 96.5 % | 66.0 % |
| 6 pp | — | 86.2 % |

**What the user is asked to accept.** For at most 91 days, and only on hints outside the user's rules, a harm of 1–3 points of
success would usually go unseen. A harm of about 4 points is caught with 81 % probability by the target, and about 6 points with 86 %
probability within four weeks (PREREG §6.2). This is the harm the user's separate yes covers, and that yes is the condition for
switching on.

**Run length** (§7):
- the run lasts at least 28 days, and ends at 41,100 coin pairs or at 91 days, whichever comes first;
- early stops happen only through the gates;
- the analysis reads nothing before the end time t1 (§11).

## 6 Implementation and its checks

**The code** (c121796d) holds:
- the switch `withhold`, off by default;
- the coins and the exemption in `intuition.before`;
- the four logged keys;
- the monitor.

AMEND_Z19_PHASE1_1 (written after the freeze and before any code went live, c121796d, sha256 `3e2e3dcb…`) records every choice the
plan left open:
- I1: the spelling of the exempt class;
- I2: the ε pick keeps its id when withheld;
- I3: the range rule;
- I4: the "N more hits" line;
- I5: the monitor's choices;
- I6: what other records that read "shown" now mean.

The decision rule, estimators, gates, ρ, target and run length are unchanged.

**Tests** (CHANGELOG 0.86.0, 27007e22):
- `tests/test_withhold.py`, 10 tests:
  - the coins and their order;
  - the exemption;
  - the share at ρ 0.25 over 20,000 coins;
  - no coin on a held-back action;
  - nothing drawn or logged when off;
  - the stored record;
  - the config range.
- `tests/test_z19_phase1_monitor.py`, 7 tests. The monitor's boundary and harm path equal the frozen power script's to 1e-9, and its
  binomial p equals scipy's. On a real memory it counts the coins and stops on a missing record.
- **Full suite** on SQLite: 1,821 passed, 0 failed, against 1,804 for 0.85.0. The server code has no SQL change, so no PostgreSQL run
  was needed. The coordinator's independent recount on 2026-12-25 also gave 1,821 passed and 0 failed.

**Release and deployment:**
- Released as vi-mcp 0.86.0 (27007e22).
- Deployed on 2026-12-26 with `withhold` absent, so ρ = 0 and behaviour is unchanged. That deployment is the coordinator's recorded
  step and is not part of this repository.

## 7 Errors found before the freeze

A design is also a result of its corrections. Three errors in earlier drafts were found by review and fixed before anything went live
(PREREG §"Changes from draft 1/2"):
- **The volume.** Draft 1 assumed about 754 eligible actions a day, from Phase 0's 22,610 in 30 days (ac535317). The pinned count was
  254.4 a day. The power was recomputed on the pinned counts, and the run now stops at a pair count.
- **The harm boundary.** Draft 2's simulation put the whole numerator of Howard et al. Eq. 24 under the square root. Computed correctly,
  its two-sided 95 % sequence would have caught a 4-point harm in only 12 % of runs. Draft 2 had reported 83 %. The gate became
  one-sided, with α_g = 0.20, the exact stitched boundary and m = 100.
- **The exemption.** Draft 1 exempted importance ≥ 3. That was wrong, as described in §2.1.

## 8 Limits, named before the run

PREREG §10.
- **The outcome.** `ok` is a proxy for success. A rule stored without the `topic:requirement` tag is not protected.
- **Carryover.** A withheld hint may be shown later in the same conversation. So τ_h is the effect of withholding at this action, not
  of never showing the hint; the count of such cases is reported.
- **Learning loops** learn only from shown hints. Later rankings drift slowly, as under the whole-set hold-back.
- **The estimand** is the effect at ρ = 0.25 with the other arms as they run. The selector's value is estimated directly, not
  composed from the labels.
- **Power** is limited to large heterogeneity and to a harm of about 4 points.

## Sources of the numbers (for the recount)

Paths are relative to the repository root on branch `z19-phase1`.

| number(s) | file | commit |
|---|---|---|
| ESS 21; 1,120 of 4,354 (25.7 %) identifiable; 7 of 870 labels at hint level | docs/RESULT_Z19_PHASE0.md | 37f56507 |
| coin order; q 0.2; the exemption; 486 of 10,047 (4.84 %), 24 hints; 34.97 %; logged keys; ρ 0.25; Var factors 5.33 / 7.84; 40 % not shown; estimand; Γ; 60/40 split, seed 20261225; label hierarchy at 200/200; AUTOC formula; 10,000 draws; 1.645; 41,100 pairs; decision outcomes; pins (3,561, 254.4/day, 0.2061, 3.554); 683 and 648 pairs a day; day 60 / day 40; gates 0.5 %, p < 0.001, c₀ 4, η 2, s 1.4, m 100, α_u 0.10, α_g 0.20; 28 / 91 days; draft errors (12 % against 83 %) | docs/PREREG_Z19_PHASE1.md (frozen; sha256 8811a93a…) | 6399af2d, frozen by 2c69efa8 |
| power table rows; harm sensitivity (0.2 %, 48.0 %, 81.0 %, 96.5 %; 0.0 %, 37.8 %, 66.0 %, 86.2 %) | docs/z19_phase1_power.out.txt (sha256 d77e3660…), from scripts/z19_phase1_power.py (da5d2649…) | 6399af2d, frozen by 2c69efa8 |
| I1–I6; two design checks; the range [0, 0.25] | docs/AMEND_Z19_PHASE1_1.md (sha256 3e2e3dcb…) | c121796d |
| monitor (sha256 bd9faf18…), exit codes, no id in output | scripts/z19_phase1_monitor.py, tests/test_z19_phase1_monitor.py | c121796d |
| 10 and 7 tests; 1,821 passed against 1,804; no SQL change | CHANGELOG.md, section 0.86.0 | 27007e22 |
| draft 1's 754 a day (22,610 in 30 days) | docs/PREREG_Z19_PHASE1.md, draft 1 | ac535317 |
| the coordinator's recount: 1,821 passed, 0 failed, 2026-12-25T15:28:03Z | the coordinator's recount report (outside the repository) | of c121796d |
| deployed 2026-12-26, withholding off | the coordinator's deployment record (outside the repository) | of 27007e22 |

Quotes checked again on 2026-12-26 against the extracted texts of the papers:
- Dasgupta et al., Thm. 4.1: "an unbiased estimator of the factorial effect … averaging over the randomization distribution".
- Yadlowsky et al., Sec. 2: estimates are "conditional on S(·)". Sec. 8: "we recommend starting with the AUTOC metric if one is
  unsure".
- Howard et al., Sec. 1: coverage "for all stopping times".
- Fabijan et al., Sec. 2.3: "To detect an SRM, a chi-square test can be used".
