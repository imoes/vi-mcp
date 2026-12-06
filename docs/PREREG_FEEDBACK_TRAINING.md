# Pre-registration: feedback stored training-ready (steps 1 and 2) — FROZEN 2026-12-06

Written 2026-12-05 (date -u) on branch `feedback-train` (from `next-release` cbd5299f). The goal is the user's (2026-12-05): the VI keeps
its data training-ready from the start, as close as possible to how weights are written and read. Router training on the same data
is a side effect. Step 3 (hashed rules as training targets) waits for the L-DEV result and is not part of this plan.

Nothing here is built before this file is frozen (a commit that says FROZEN and records its sha256). A change after the freeze is an
amendment with date and reason, written before the data it concerns is read.

**Frozen 2026-12-06** after the coordinator's checks of drafts 1–3 (faults 1–8, notes a and b). The sha256 of this file is in
`docs/PREREG_FEEDBACK_TRAINING.sha256`, together with that of the count script.

## 0. What exists (code, `next-release` cbd5299f)

- **Two kinds of hint exposure carry a coin.**
  - **The ε slot** (`intuition.before`, 0.57.0): with probability ε the last place is replaced by a uniform pick from further back.
    `before.offer` logs every candidate's probability of being shown: 1 for certain places, 1 − ε for the last one, ε/|rest| for the
    rest.
  - **The hold-back coin** (0.61.0): with probability `hold_probability` all hints of an eligible action are held back
    (`before.held_back`). The would-be-shown list is in `held_back`, so the not-shown counterfactual is logged by name.
  - The order shuffle (Z7g) randomises position, not exposure. The gate arm (Z7i) is a future randomised exposure; it is not used
    here.
- **`metrics.ips_lift`** already estimates, per hint, the self-normalised IPS difference of success when shown minus when not shown,
  over ε offers with 0 < p < 1 (Swaminathan & Joachims 2015).
- **The export (`dataset.py`) makes hint rows from the bandit counters.**
  - `vil.weight_of` = Beta mean of advantage over the tool's base rate, accumulated over EVERY exposure.
  - KTO: weight ≥ 0.6 desirable, ≤ 0.4 undesirable, at least 5 ratings.
  - DPO: per trigger, best against worst with a margin of 0.3, marked `validation: "observational"`.
  - `finetune.py` withholds `observational` rows from default DPO training.
  - KTO hint rows carry no validation mark today. They are trained, but are observational as well — a gap this plan closes (§1.6).
- **The known trap** (`bandit.py` docstring, 08.11.2026): a skill without content shown before Bash "helped 226 times". Closeness is
  not causation. The advantage-over-base-rate counters fixed the base-rate part, but not selection: hints are shown on actions that
  differ from the ones without them.

## 1. Step 1 — randomised rows with IPS labels

### 1.1 Unit and exposure

Revised 2026-12-05 after the coordinator's review (faults 1 and 2, additions 3–7).

**One unit per (action, hint ∈ `before.offer`), with the JOINT propensity of being shown:**
- π = p_offer · (1 − q).
  - p_offer is the hint's entry in `before.offer`: 1 for a certain place, 1 − ε for the last place of a full budget, ε/|rest| for a
    candidate further back.
  - q is `before.hold_probability` (0 when the action was not eligible).
  - The hold-back coin is drawn after the ε pick, over the whole list (intuition.py:416-433), and the two coins are independent.
    So the joint probability is the product.
- Shown iff the hint is in `before.shown`. Not shown has probability 1 − π.
- The unit is kept iff 0 < π < 1.
  - Certain places therefore enter only through the hold-back coin (π = 1 − q).
  - ε candidates enter with p·(1 − q).

**What each contrast estimates (named, not assumed):**
- Through the hold-back coin: the total effect of the whole list (h together with its co-shown hints, against nothing).
- Through the ε slot on a full budget: a substitution effect (h instead of the displaced last place).
- Through the ε slot on a free budget: h added to the list.
- None of these is by itself "the effect of h". §1.2 separates them.

Left out, each counted with its reason:
- `from_memory` answers;
- `ok` unknown;
- infrastructure failures of the excluded classes (`infra_labels`);
- `before_received` ≠ `yes` where it is recorded (0.79 on);
- experiences of instance `vi`;
- **error hints** shown by vi_after after a failure. They have their own hold-back coin (`error_hold_probability`,
  `error_held_back`, intuition.py:792-795) and their outcome is recovery, not the action's success. They are excluded from step 1 by
  name, with their count, and logged with their own coin in step 2.
- **Actions of the gate arm** while `gate_stage` is `randomised` (Z7i). The gate changes which places exist before both coins.
  Excluded with their count. Shadow-stage actions are kept: there the gate changes nothing that is shown.

### 1.2 The label (per hint, over a window W) — fixed before any data

**Estimator: a per-action linear IPS regression over all hints on the list**, so that co-exposure is separated:
- `ok_a = α_s(a) + Σ_h γ_h · offered_{a,h} + Σ_h β_h · shown_{a,h} + e_a` over the actions of W with ≥ 1 kept unit (draft 3,
  fault 8 of the coordinator's review).
  - Success = `ok:yes`.
  - s = stratum (instance, tool), a fixed effect.
  - offered_{a,h} = 1 iff h ∈ `before.offer` of a.
    - Which hints are candidates depends on the action's situation (the router ranked them).
    - γ_h absorbs "actions where h is relevant against actions where it is not", so β_h is identified only by the coins' variation
      among actions that offered h.
  - Named assumption: the offer effects are additive. Interactions between offer sets are not modelled.
  - Weighted least squares. An action's weight is 1 / P(the list it actually showed), stabilised by dividing by the mean:
    - P = q when held (nothing shown, whatever the ε coin did);
    - P = (1 − q)·(1 − ε) when not held and without an ε pick;
    - P = (1 − q)·ε/|rest| when not held with an ε pick;
    - the ε factor is 1 when the action had no candidate further back.
  - Not a product of the per-unit π: the hold-back coin acts on all units together, and the ε pick is one draw among the rest, so the
    units are not independent.
  - q is the LOGGED `before.hold_probability` of each action, never a constant. Production runs `hold_back` 0.2 per vi_stats C ("held
    back on a random 20 % of actions"), confirmed by the production config (`hold_back` 0.2, read 2026-12-06 ~13:05Z) and the per-q
    count below — while the code default is 0.05.
  - **Propensity check, before any label is computed:** per logged q value, the realised share of held actions among the eligible
    actions must lie within q ± 3 binomial standard errors.
    - If it does not for any q value, that q's actions are excluded with the count.
    - If the excluded actions are more than 10 % of the window, step 1 is "not evaluable" for that window: the coin cannot be
      trusted.
    - The same check runs for the ε coin: the realised share of actions with an ε pick against ε, among actions with a rest.
- β_h is the label's lift.
- Uncertainty: a cluster bootstrap over conversations, B = 2000, seed 20261205. It gives the **90 %** interval [lo, hi]. It was 80 % in
  the draft; it is raised because of multiplicity, see §1.4.
- **Identification rule (the leave-one-co-hint-out check):** h gets a row only if it has ≥ 5 *separating* units for every co-hint g
  that is co-shown in ≥ 50 % of h's shown units.
  - A separating unit is one where exactly one of h and g is shown, counted only among actions where BOTH h and g are kept units, that
    is offered with 0 < π < 1 (draft 3). Both are then offered, and both showings come from the coins.
  - The count script `scripts/feasibility_feedback_training.py` implements exactly this rule (exposures only, no outcome).
  - Without them β_h cannot be told apart from β_g, and the row is named "not separable from <g>".
- Desirable if lo > 0; undesirable if hi < 0; otherwise no row (named "undecided").
- At least 5 shown and 5 not-shown kept units of h, else no row (named "too few").
- **KTO row:**
  - the same prompt and completion as today;
  - `meta.validation = "randomized"`;
  - `meta.lift`, `meta.interval_90`, `meta.exposures {shown, not_shown, separating}`;
  - `meta.ips_weight_sum`, the summed inverse propensities, recorded for a trainer that can weight rows. TRL's KTO and DPO trainers take
    no per-row weight, and that gap is named in the datasheet.
- **DPO pair:** per trigger, two hints that both have a randomised label with opposite signs (lo > 0 against hi < 0). Marked
  `validation: "randomized"`.

### 1.3 Admission

- `finetune.py` admits `randomized` KTO and DPO rows to default training.
- `observational` rows stay withheld, and since this step that includes the KTO hint rows from the counters (§0).
- This applies only after §1.5 decides "adopt". Before that, the export writes the randomized rows with `validation:
  "randomized_unadopted"`, which is withheld like observational ones.

### 1.4 The fixtures (before any data)

**Trap fixture.** A synthetic memory with:
- a content-less skill shown before Bash in both arms, success 95 % either way;
- a real hint that raises success from 70 % to 85 %, randomised by ε and by hold-back.

Required:
- the content-less skill gets no randomized row (undecided);
- the real hint gets a desirable row;
- the old counter path's label for the content-less skill is reported next to it, whatever it is.

**Co-exposure fixture** (the trap moved from selection to co-exposure). The content-less skill is co-shown with the real hint in 90 %
of actions, and it varies alone only through ε. Required: the content-less skill gets no desirable row; either undecided or "not
separable". The real hint is still desirable.

**Easy-action fixture** (draft 3). A content-less hint is offered only on easy actions (base success 95 %, against 70 % elsewhere),
with the coins as in production. Required: it gets no desirable row. Without γ it would get one, and the fixture checks that too: the
same estimator without γ must label it desirable in the fixture. Otherwise the fixture does not test what it claims.

**Null fixture (multiplicity).** 200 hints with no effect, exposure as in production (ε 0.1, hold-back 0.05, four places), fixed seed
20261205.
- The false-label rate (desirable or undesirable) is reported.
- Expected at a 90 % interval: about 10 % (5 % per sign) among the hints that pass the exposure rules.
- The datasheet states the measured rate.
- The counter-test gates adoption; it does not remove this rate.

### 1.5 The counter-test (decides adoption; fixed now, before any data is read)

- **Data:** one production copy, read only, approved by the user. Its window is the 30 days before the copy.
  - T1 = days 1–20, where the labels are made.
  - T2 = days 21–30, the outcome period.
- **Label sources on T1 only:**
  - **O, observational:** today's rule, the advantage-over-base-rate Beta counters, recomputed from T1 exposures. Desirable ≥ 0.6,
    undesirable ≤ 0.4, n ≥ 5.
  - **R, randomized:** §1.2 on T1.
- **Target on T2:** per hint, `lift_T2(h)` = β_h by the same §1.2 regression on T2. This is a causal effect of showing it in T2,
  and it is independent of both label sources.
  - Only hints with ≥ 5 shown and ≥ 5 not-shown kept T2 units enter Δ; otherwise the T2 noise dominates.
  - Hints whose `content_sha256` changed between T1 and T2 are excluded from the target, with their count.
- **Metric, per source S:** Δ_S = (mean `lift_T2` of the S-desirable hints) − (mean `lift_T2` of the S-undesirable hints).
  - Hints are weighted equally among those with a T2 estimate.
  - 95 % interval by a cluster bootstrap over T2 conversations, B = 2000, seed 20261205.
  - The paired difference Δ_R − Δ_O comes from the same resamples.
- **Bar, adopt step 1:** the lower 95 % bound of Δ_R > 0, and the lower 95 % bound of Δ_R − Δ_O > 0.
- **Not evaluable:** fewer than 20 hints with an R label and a T2 estimate, or fewer than 10 per sign. Then step 1 is not adopted, and
  the counts are reported. A feasibility count (exposures per hint, no outcomes) may be read before the freeze to set expectations;
  it does not change the bar.
- **Reported whatever the outcome:** Δ_O, Δ_R, the difference, all counts, and the trap-test result.
  - A bar that is not met is "not shown", never re-drawn.
- **Named limits:**
  - Success is `ok:yes`, the tool outcome, not the task outcome.
  - Most hints have few randomised exposures (ε and hold-back are 5–20 %), so few labels are expected. This is a hypothesis until the
    feasibility count. The identification rule (§1.2) removes further hints that are mostly co-shown.
  - Multiplicity: a hint without effect gets a label with a probability of about 10 % at the 90 % interval. The null fixture's measured
    rate is reported in the datasheet.
  - The scorer's later re-booking (`bandit.rebook`) changes counters but not experiences; the test reads experiences.

### 1.6 What changes for training (CHANGELOG material)

- KTO hint rows from counters become `observational` and are withheld by default, like the DPO pairs.
- Randomized rows are admitted after adoption.
- The datasheet names both counts and the reason for each.

## 2. Step 2 — the training form written at feedback time

### 2.1 The log

- **The table:** an append-only table `feedback_event` (portable SQL, SQLite and PostgreSQL), one row per event. It is written in the
  same transaction as the experience or the feedback that causes it.
- **Common fields:** ts, schema `fb-log-v1`, event, `before_id`, experience id, instance, conversation, tool, `triggers_sha256`, the
  triggers (the situation, already masked hashtags, never raw arguments), hint id, and `content_sha256` of the hint's text and
  content at that moment.
- **Events:**
  - `offered`: per candidate in `before.offer`, at vi_after time. Fields:
    - shown 0/1;
    - p_offer, q (`hold_probability`), and the JOINT π = p_offer · (1 − q) of §1.1, so the log does not repeat the draft's fault;
    - position, `held` 0/1, ε pick 0/1, order arm, gate arm and stage (when on).
    - The outcome `ok` goes on the same row; vi_after is when it is known.
  - `error_offered`: per error hint after a failure. Fields: shown 0/1, its own coin q_e (`error_hold_probability`),
    π_e = 1 − q_e, and the recovery outcome when the next action of the same tool is known (a later event, `error_outcome`).
  - `declared`: per hint in `data.declared`, with used/unused/ignored and its source (vi_after `used=` or vi_feedback).
  - `feedback`: vi_feedback helped/wrong, and vi_confirm/vi_refute booked on an action, with value ±1.
  - `rebook`: the scorer turns a success into a failure. The affected hint ids and the new outcome.
- **Rules:**
  - Nothing is updated in place.
  - A retention cut (config `feedback_log_days`, default 365) deletes whole days and counts them in `vi_stats`. Nothing vanishes
    silently.

### 2.2 The export from the log

- `dataset.export` reads the log for every hint row it can produce: the counters' KTO/DPO (observational) and §1's randomized rows.
- Counter state the log cannot rebuild (exposures before the log existed) is exported from the counters as today, marked
  `source: "counters"`. Every row says its source.

### 2.3 The equivalence test

On a memory where both exist:
- **Synthetic:** a fixture that runs actions through vi_before/vi_after, vi_feedback and a rebook. The export from the log must equal
  the export from the counters, row for row: the same rows, labels and weights to 1e-9.
- **On the production copy of §1.5**, from the log's start: every difference is named in a fixed class list.
  - `pre_log_history`;
  - `content_changed` (the log has the hash at exposure, the counters do not);
  - `rebook_timing`;
  - `archived_or_deleted_hint`;
  - `ok_unknown_closed_later`.
  - A difference outside these classes fails the test.

### 2.4 Cost

- Estimate, an extrapolation, not measured: about 4,500 vi_after a day (production vi_stats A, 1,293 in 7 h on 04.12) × about 4 offered
  hints ≈ 18,000 `offered` rows a day.
- At about 300 bytes each that is about 5 MB a day and about 2 GB at 365 days.
- It is measured on the copy before the freeze of step 2's default retention.

## 2.5 Feasibility, read before the freeze (exposures only, no outcome)

Read only on the production memory with the user's permission (2026-12-06, in the window of session 86), by
`scripts/feasibility_feedback_training.py` (sha256 7c345938…). Window 2026-11-06T12:58:06Z – 2026-12-06T13:46Z. Not read:
`ok`, error text, success or any lift. The exclusions that need them (ok unknown, infra, before_received) are therefore not
applied in these counts.

- Actions with an offer: 20,393. Skipped: 44,665 without an offer, 54 from_memory. Error-hint draws: 10,530 actions (8,478 shown,
  2,052 held), their own coin, excluded from step 1.
- Joint-π units (0 < π < 1): 2,294 hints, 302 with ≥ 5 shown and ≥ 5 not shown; 57,910 shown, 240,159 not-shown units.
- The identification rule of §1.2 (separating units only among kept units of both hints): 242 hints pass.
- **The propensity check of §1.2 passes for both logged q values:**
  - q 0.05: 1,134 eligible actions, 62 held = 0.0547;
  - q 0.2: 18,346 eligible actions, 3,671 held = 0.2001;
  - both within q ± 3 binomial SE.
  - The ε check needs the rest sizes per action and is run with the label code.
- Expected yield: at most 242 hints can get a randomized label. The interval, the exposure floor and the outcome exclusions will
  lower that number.

## 3. Order and estimate (Schätzung)

1. Freeze this plan (coordinator's check). Feasibility count, if the user approves the read.
2. Step 1 build: the label, the export, admission behind `randomized_unadopted`, the trap fixture. About 1.5–2 days.
3. Step 1 counter-test on the approved copy. About 0.5 day once the copy exists, plus the wait for the user's approval of the copy.
4. Step 2 build: table, writers, export from the log, the synthetic equivalence test. About 2 days.
5. Step 2 equivalence on the copy, plus a cost measurement. About 0.5 day.

Total about 4.5–5 days of work. The copy approval is not included.

## 4. Not in this plan

- Step 3: hashed rules as training targets (after L-DEV).
- Any change to ranking, hint selection or the coins themselves.
- Training a model. That is a person's explicit decision (`vi_finetune`).
- The user's feedback-as-distillation arms (2026-12-06): (c) distillation and (d) distillation + IPS. They cannot be tested on the
  30-day copy of §1.5, because no distilled feedback exists before the vi_feedback interface is extended. They need a later,
  separate pre-registration on data collected after that extension is released, with its own T1/T2 window. Step 1's counter-test
  stays O against R.
