# Amendment A2 to PREREG_FEEDBACK_TRAINING (frozen 2026-12-06, sha256 ce8e3f2c…) — the events the log needs

Written 2026-12-06 (date -u), at the start of the step 2 build, before any log exists and before any outcome data was read. The
frozen plan is unchanged; this file extends the event list of §2.1 and names one more difference class in §2.3.

## Why

- §2.3 requires the export from the log to equal the export from the counters, row for row, on a synthetic fixture.
- The counters are not booked once. `bandit.recompute` rebuilds them from all experiences in every on-demand training run
  (`on_demand.py:79`), about a minute after new data.
- `bandit.recompute` labels each (action, hint) with `scorer.label` (scorer.py:306). Its inputs are:
  - direct feedback (`data.feedback`);
  - the hint judge's verdicts (`data.judge`, hint_judge.py:153);
  - conversation grades (objects of kind `rating`, scorer.py:181/190/238/364) and their calibration;
  - the scorer's code stage (`data.score`, scorer.py:174);
  - the `ok` tag.
- The base rates come from all rated actions of 90 days, also those without a hint (`bandit._base_rates`).
- Most of these arrive after vi_after. A log with only offered/declared/feedback/rebook rows cannot reproduce the counters.

## Added events (§2.1)

| event | written when | carries |
|---|---|---|
| `outcome` | every vi_after, and an `ok:unknown` close | experience id, before_id, instance, conversation, tool, ok (yes/no/unknown), from_memory, shown, prompt_shown, error_hints |
| `offered` | with `outcome`, per candidate in `before.offer` | as in §2.1: p_offer, q, joint π, position, shown, held, ε pick, order arm, gate arm |
| `feedback` | `intuition.feedback` books a value on an action | hint, value ±1 |
| `declared` | `intuition.declare_used` | used / unused / ignored and the source |
| `judge` | the hint judge stores its verdicts on an action | the verdict per hint |
| `score` | the scorer stores the code stage on an action | the score object |
| `rating` | a conversation grade is created | conversation serial, note, scorer, certainty |
| `rebook` | `bandit.rebook` | the hints and the tool |
| `error_offered` | vi_after shows or holds back error hints | per hint: shown, q_e, π_e |

- The export from the log rebuilds each action's label inputs from its events, in order, and calls the same `scorer.label`.
- It computes the base rates and counters with the same arithmetic as `bandit.recompute`. That arithmetic is factored into one
  function used by both, so there is one definition.
- Calibration (`scorer.calibration`) is read at export time, as the counters do.

## The added difference class (§2.3)

- `label_inputs_before_log`: an action whose label inputs were partly written before the log existed. Example: an old experience
  that got a conversation grade after the log started.
- With `pre_log_history`, it covers every action older than the log.
- The synthetic fixture runs entirely with the log on, so there it must be exact.

## What does not change

- The log is append-only.
- Nothing is updated in place.
- Retention cuts whole days and counts them.
- A write failure of the log never breaks the action. It is counted by class and shown in `vi_stats`.
