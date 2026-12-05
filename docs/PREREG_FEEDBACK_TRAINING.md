# Pre-registration: feedback stored training-ready (steps 1 and 2) — DRAFT, not frozen

Written 2026-12-05 (date -u) on branch `feedback-train` (from `next-release` cbd5299f). The goal is the user's (2026-12-05): the VI keeps
its data training-ready from the start, as close as possible to how weights are written and read. Router training on the same data
is a side effect. Step 3 (hashed rules as training targets) waits for the L-DEV result and is not part of this plan.

Nothing here is built before this file is frozen (a commit that says FROZEN and records its sha256). A change after the freeze is an
amendment with date and reason, written before the data it concerns is read.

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

The unit is a pair (action, hint) where the hint's showing was decided by a coin. Two cases count:

- **(a) An ε offer:** the hint is in `before.offer` with 0 < p < 1. Shown iff it is in `before.shown`. Propensity of showing p,
  of not showing 1 − p.
- **(b) A hold-back draw:** the action has `before.hold_probability` = q > 0 and the hint was on the would-be-shown list. That list
  is `before.shown` when not held, `before.held_back` when held. Propensity of showing 1 − q, of not showing q.
- A hint that is in both (a) and (b) for one action is counted once, as (b). The hold-back coin is drawn after the ε pick, on the
  whole list.

Left out, each counted with its reason:
- `from_memory` answers;
- `ok` unknown;
- infrastructure failures of the excluded classes (`infra_labels`);
- `before_received` ≠ `yes` where it is recorded (0.79 on);
- experiences of instance `vi`.

### 1.2 The label (per hint, over a window W)

- `lift_W(h)` = SNIPS(success | shown) − SNIPS(success | not shown).
  - Weights 1/p for shown and 1/(1 − p) for not shown, per §1.1.
  - Success = `ok:yes`.
- Uncertainty: a cluster bootstrap over conversations, B = 2000, seed 20261205. It gives the 80 % interval [lo, hi].
- Desirable if lo > 0; undesirable if hi < 0; otherwise no row (named "undecided").
- At least 5 shown and 5 not-shown randomised exposures, else no row (named "too few").
- **KTO row:**
  - the same prompt and completion as today;
  - `meta.validation = "randomized"`;
  - `meta.lift`, `meta.interval_80`, `meta.exposures {shown, not_shown}`;
  - `meta.ips_weight_sum`, the summed inverse propensities, recorded for a trainer that can weight rows. TRL's KTO and DPO trainers take
    no per-row weight, and that gap is named in the datasheet.
- **DPO pair:** per trigger, two hints that both have a randomised label with opposite signs (lo > 0 against hi < 0). Marked
  `validation: "randomized"`.

### 1.3 Admission

- `finetune.py` admits `randomized` KTO and DPO rows to default training.
- `observational` rows stay withheld, and since this step that includes the KTO hint rows from the counters (§0).
- This applies only after §1.5 decides "adopt". Before that, the export writes the randomized rows with `validation:
  "randomized_unadopted"`, which is withheld like observational ones.

### 1.4 The trap test (a fixture, before any data)

A synthetic memory with:
- a content-less skill shown before Bash in both arms, success 95 % either way;
- a real hint that raises success from 70 % to 85 %, randomised by ε and by hold-back.

Required:
- the content-less skill gets no randomized row (undecided);
- the real hint gets a desirable row;
- the old counter path's label for the content-less skill is reported next to it, whatever it is.

### 1.5 The counter-test (decides adoption; fixed now, before any data is read)

- **Data:** one production copy, read only, approved by the user. Its window is the 30 days before the copy.
  - T1 = days 1–20, where the labels are made.
  - T2 = days 21–30, the outcome period.
- **Label sources on T1 only:**
  - **O, observational:** today's rule, the advantage-over-base-rate Beta counters, recomputed from T1 exposures. Desirable ≥ 0.6,
    undesirable ≤ 0.4, n ≥ 5.
  - **R, randomized:** §1.2 on T1.
- **Target on T2:** per hint, `lift_T2(h)` by the same §1.2 estimator. This is a causal effect of showing it in T2, and it is
  independent of both label sources.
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
    feasibility count.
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
  - `offered`: per candidate in `before.offer`, at vi_after time. Fields: shown 0/1, propensity, position, `held` 0/1,
    `hold_probability`, ε pick 0/1, order arm, gate arm (when on). The outcome `ok` goes on the same row; vi_after is when it is known.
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
