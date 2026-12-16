# Pre-registration draft: Z19, hint labels from withheld hints

**Draft 2, 2026-12-15, after the coordinator's check of draft 1; not frozen. Nothing runs, and no server change is proposed for now.** Goal Z19 (adopted by the user on
2026-12-13, assigned on 2026-12-15) asks two things:
- (a) withhold hints at random with a logged propensity, and estimate a hint's effect off-policy, so that it becomes Z7's label;
- (b) a selection of 0–4 hints that may show none.

The Z7 stage-S read (from 2026-12-13T16:08:50Z) and the Z7k step after it are not touched.

## 1 Sources read (reading depth named)

The literature check was done on 2026-12-15 from the primary PDFs.

| Source | What it gives Z19 | Depth |
|---|---|---|
| Dudík, Langford, Li 2011, arXiv 1103.4601 | IPS and doubly robust (DR) estimators. DR is close to unbiased if either the propensities or the reward model is right (Thm. 1). IPS variance grows as p ≪ 1 (Thm. 2). Fit the models apart from the evaluation sample (Sec. 3). | Sec. 1–4, 5.2, 6 in full |
| Swaminathan & Joachims, NeurIPS 2015 (SNIPS) | Self-normalised IPS: biased but consistent, stays within the range of the outcome. Its variance is bounded only with clipped weights; M is chosen on held-out data. | Sec. 1–6 in full |
| Swaminathan et al., arXiv 1605.04812 (slates) | A slate of hints: the pseudoinverse estimator under a linearity assumption. Plain IPS on whole slates has variance Ω(\|S\|). | Sec. 2–3 in full, 5 |
| Joachims, Swaminathan, Schnabel, arXiv 1608.04468 | Propensities may depend only on observed information. Clip at max{τ, Q}. Underestimating small propensities is harmful. | Sec. 4, 5.3, 7.2–7.3 (excerpts) |
| Bottou et al., arXiv 1209.2355 | Off-policy estimation needs active randomisation. Clip at the fifth-largest weight. Inner and outer confidence intervals. The measured cost of randomising. | Sec. 4.2–4.6 (excerpts) |
| Li, Chu, Langford, Wang, arXiv 1003.5956 | Replay estimator for uniform-random logging. | Sec. 3, 3.1 |
| Jeong et al., arXiv 2403.14403 (Adaptive-RAG) | A router trained on silver labels: 54.52 % accuracy (Tables 4 and 6). The labels' accuracy does not track task success: a 40.00 % classifier gave a higher F1 than a 60.30 % one (Table 4). Label noise is acknowledged but not measured. | Sec. 3.2, 4.4, 5, Limitations, Tables 1, 4, 6 |
| Izacard & Grave, arXiv 2012.04584 | Soft targets from the reader distilled into the retriever by KL, without gold passages. KL beats max-margin and MSE (Table 5). Iterating helps up to iteration 2 (Table 1). | Sec. 3 in full, 4.1–4.3, 5.1, Tables 1–5 |
| Kohavi et al. 2009, DMKD 18 | Sample size rule n = 16σ²/Δ² (Sec. 3.2). | Sec. 3.2, 3.5.1 |
| Martino, Elvira, Louzada, arXiv 1602.03572 | Effective sample size of weighted samples, (Σw)²/Σw², with its caveats. | Sec. 2, start of 3 |
| Johnson, Lewis, Nubbemeyer, "Ghost Ads" | the closest per-item holdout design | **not read** (the proxy refused the connection) |

What follows from them for Z19:
- Labels come from randomisation with logged propensities, not from self-report.
- DR with a reward model fitted on a separate split is the estimator. SNIPS with clipped weights is a robustness check.
- Effective sample sizes are reported.
- A label's quality is judged by the success of the policy it trains, not by label accuracy (the Adaptive-RAG lesson).

## 2 What the server already logs (code, release 0.83.x)

- **Whole-set hold-back:** with probability `HOLD_BACK` = 0.05 (config `hold_back`), ALL hints of an eligible action are held back. The
  record carries the probability and the outcome of the coin (`intuition.py` 423–432, 527).
  - This measures the total effect of showing hints, not the effect of one hint.
- **ε-exploration:** with probability `learning.EPSILON` = 0.1, one slot goes to a random candidate from further back. Every candidate's
  probability of being shown is logged in `data.before.offer` (`intuition.py` 416–422, `propensities()`).
  - This is a per-candidate randomisation with known propensities, so per-hint IPS and DR estimates are possible on existing data.
- **The Z7 gate arm:** randomised per conversation (`gate_share` 0.5). An action in the gate arm is ranked differently, and is analysed
  apart.
- **Outcome:** `ok:yes` / `ok:no` per action, and the conversation.
- **Known weak labels:** declared use of machine-made hints 0.3 %, of agent hints 21.7 %. The Z7 total effect is +0.8 points, 95 %
  interval −4.2 to +7.2.

## 3 Two phases

### Phase 0: offline, on logged data (this pre-registration)

No server change. The data is a read-only copy of the production database, taken in the evening window after the user confirms it in
the executing session's window, analysed on `workstation`, and deleted after the report. Only aggregates and hashes leave it.

- **Cutoff and window, fixed:** the actions from **2026-11-16T00:00:00Z up to 2026-12-16T00:00:00Z** (30 days, UTC).
- **Count before outcomes:** `scripts/z19_count.sql` reads only the logged design: offers, hold-back probability, gate arm, router.
  It reads no outcome. It is run first and its output is stored with its sha256; its own sha256 is fixed in §9.
- **Unit:** the pair (candidate h, action a). The analysis clusters by conversation.
- **Gate arm:** actions with a Z7 gate-arm record (`gate.arm = gate`) are left out of every estimate and counted. Z7 stage S and the
  Z7k step are not touched.

### 3.1 Which randomisation supplies which side (overlap)

From the logged design of each eligible action (`intuition.propensities`, `HINT_BUDGET` = 4, ε = `learning.EPSILON` = 0.1, the
whole-set hold-back q = `HOLD_BACK` = 0.05):
- p_shown(h, a) = (1 − q) · offer[h], and p_not(h, a) = 1 − p_shown(h, a).
  - offer[h] is 1 for the first three places, 1 − ε for the fourth when the budget is full, and ε / |rest| for each candidate further back.
- **A top-three candidate:** shown, or not shown only through the hold-back (p_not = 0.05). It is labelled by the **hold-back**.
- **A candidate further back:** shown only through the ε slot. It is labelled by **ε**.
- **The fourth place:** both coins can hide it. It is labelled by **both**.
- **Overlap rule, before data:** a pair (h, a) with p_shown < 0.01 or p_not < 0.01 is left out and counted.
  - Example: a candidate behind more than 9 others in the rest list has ε / |rest| < 0.01.
- **Reported:** the number of candidates labelled by hold-back only, by ε only, and by both.

### 3.2 Labels

- **L-DR(h):** the DR estimate of P(ok | h shown) − P(ok | h not shown) over the pairs (h, a) that pass the overlap rule.
  - Weights 1 / p_shown and 1 / p_not are clipped at the fifth-largest weight of that candidate (Bottou et al. Sec. 4.4).
  - The reward model is fitted on the train split only (§3.4).
- **Pooling:** a label per hint is kept only if its effective sample size (Σw)² / Σw² is at least 200 on each side. Otherwise its pairs are
  pooled by the server's content group and by hint kind (agent-written or machine-made).
- **Slate assumption, stated as a limit:** the contrast treats a hint's effect as additive and independent of the other hints shown.
  This is the linearity assumption of Swaminathan et al. (1605.04812, Assumption 1). It is not tested. A second named limit: for the bandit router the
  ranking itself is a random draw, and the logged propensities are conditional on that draw (`intuition.propensities` docstring). The
  estimates are therefore conditional on the ranking each action received. As a check, L-DR is also reported
  split by the number of hints shown (1, 2, 3, 4).
- **Soft target:** per action, softmax over its candidates of L-DR / τ with **τ = 0.05** (the effects are probabilities), fitted by KL
  (Izacard & Grave Sec. 3.4).

### 3.3 Arms

- **R-now:** the **logged production policy**, as it ran. Its value is the plain mean of `ok` over the eligible held-out actions, with
  no weights. Hold-back actions are included as they happened.
- **R-DR:** a router fitted on the L-DR soft targets with the router's own features (`learning.action_features`,
  `learning.hint_features`).
- **R-rand, the random-label control:** the same fit on the L-DR targets permuted at random among the candidates of each action, seed
  20261215.
- **R-none:** show nothing. Its value is estimated from the hold-back actions.
- **(b) the 0–4 selector:** R-DR shows a hint only if its predicted effect is above a threshold. The threshold is chosen on dev, and
  zero shown is allowed.

### 3.4 Fixed settings

- **Split by conversation:** 60 % train, 20 % dev, 20 % test, `random.Random(20261215)` over the sorted conversation ids.
- **Reward model:** logistic regression (scikit-learn, L2, C = 1.0), with features `learning.action_features` +
  `learning.hint_features` + a shown indicator. It is fitted on train.
- **Policy value of R-DR, R-rand and R-none:** the DR estimate on test, with weights π / μ under the additive (per-slot) assumption of
  §3.2, clipped at the fifth-largest weight of that arm. SNIPS with the same clipping is the check.
- **Intervals:** paired cluster bootstrap by conversation, 10,000 resamples, seed 20261215. A one-sided 95 % lower bound is q.05.

### Phase 1: online (named only to fix the order)

Per-hint independent withholding with a logged probability is a release. It gets its own pre-registration and the user's yes, after
Phase 0. Nothing of it is proposed now.

## 4 Decision and descriptive results (Phase 0)

- **The only decision: "the withheld-hint labels carry signal".** q.05[V(R-DR) − V(R-rand)] > 0 on test, where both arms have an ESS of
  at least 1,000.
- **Descriptive from the start, with no decision:**
  - V(R-DR) − V(R-now);
  - the selector (b): average hints shown and V against R-now;
  - V(R-none).
  The reason: §5 shows that a 1-point margin cannot be tested with this data. The report states the margin the counted n could test, so
  that the user can choose one for Phase 1.
- **ESS per arm:** an arm whose policy-value ESS is below 1,000 gets its value reported, marked "unsupported", and takes part in no
  decision. If R-DR fails the ESS rule while R-now passes, the decision is "no decision (R-DR unsupported)".

## 5 Minimal detectable effect

Standard two-proportion formula, two-sided 5 %, 80 % power, p(ok) ≈ 0.9 (Kohavi et al. Sec. 3.2; the algebra for unequal groups is
mine). n = actions in which the contrast's units occur; q = the randomised share.

| n \ q | 0.05 | 0.10 | 0.20 | 0.50 |
|---|---|---|---|---|
| 2,000 | 8.6 pp | 6.3 | 4.7 | 3.8 |
| 5,000 | 5.5 | 4.0 | 3.0 | 2.4 |
| 10,000 | 3.9 | 2.8 | 2.1 | 1.7 |
| 20,000 | 2.7 | 2.0 | 1.5 | 1.2 |
| 50,000 | 1.7 | 1.3 | 0.9 | 0.8 |

- The whole-set hold-back (q = 0.05) needs about 20,000 eligible actions for 2.7 points. Per single hint, n is far smaller, so pooling
  (§3.2) is required.
- With weights, the effective size is smaller (Martino et al.). It is reported, not assumed.
- The counted n (§3, z19_count.sql) fills this table before any outcome is read.

## 6 Falsifiers

- V(R-DR) is not above V(R-rand): the withheld-hint labels carry no usable signal.
- The DR and SNIPS estimates of the decision contrast disagree in sign: not robust, no decision.
- An ESS below 1,000 for R-DR or R-rand: no decision.
- Later, in Phase 1: the off-policy estimate and the online result disagree in sign (the hurdle Z19 proposes).

## 7 Non-stationarity

- **Releases in the window:** 0.81.x, 0.82.x, 0.83.x, with router refits. Propensities are logged per action, so the weights stay
  valid across them. What changes is the population the labels describe.
- **Stability check:** L-DR is reported per release block and per logged router (`before.router`).
- **Restarts inside the window are listed:**
  - 2026-12-08 14:31Z (0.81.2);
  - 2026-12-10 10:18:23Z (0.82.0), 12:18:14Z (0.82.1/0.82.2) and 15:33:29Z (0.83.0);
  - 2026-12-12 06:51:33Z (cause unknown).
  The 2026-12-15 16:00:24Z restart (0.83.2) falls before the cutoff and is listed too.

## 8 Data and limits

- **Data:** VI-internal only, analysed on `workstation`. Nothing goes to an external service. The copy is deleted after the report; the private
  material is kept for the period the user decides.
- **Positivity:** it holds only where the overlap rule passes. Hints that were never offered get no label (named, not imputed).
- **Outcome:** `ok` is a proxy for success, as in Z7. A label says "associated with success under randomisation".
- **Interference:** earlier hints in a conversation can change later actions. Clustering covers the inference, not the bias.

## 9 Pins and approvals

- `scripts/z19_count.sql`: sha256 `025e2721496c4ca9faa56b20e892074a47ca9b52ce5cb8335b35cf6890a77486`.
- **Key check, done 2026-12-15 on a test database (code z19-prereg = main 51e93be8, 0.83.x schema):**
  - one hook-path action (`vi_before` then `vi_after`) stored `data.before` with the keys `offer`, `hold_probability`, `router` (no gate
    record outside randomisation);
  - with the window widened, the query counted it: eligible_actions 1, eligible_conversations 1, actions_by_router:heuristik 1;
  - German keys: the 0.67.0 name migration rewrites leftover German data keys at start (CHANGELOG, entries on that migration), so
    rows in the window carry the English keys. If the copy shows any `vorher`/`angebot` key, both spellings are counted and the
    number is reported.

| Step | Approval |
|---|---|
| Freeze this draft; the coordinator checks it | the user's yes |
| The read-only production copy (evening window) | the user's yes in the executing session's window |
| The count query, then the Phase 0 analysis (local, CPU) | none beyond the freeze |
| Phase 1 (per-hint withholding, a release) | its own pre-registration and the user's yes |
