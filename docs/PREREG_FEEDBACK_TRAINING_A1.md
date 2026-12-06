# Amendment A1 to PREREG_FEEDBACK_TRAINING (frozen 2026-12-06, sha256 ce8e3f2c…) — an estimability check for β_h

Written 2026-12-06 (date -u), during the step 1 build, before any outcome data of production was read. Only exposures were counted
before (§2.5 of the plan). The frozen plan is unchanged; this file adds one rule to §1.2.

## What happened

- The trap fixture of §1.4 was first built with the real hint and the content-less skill each in a certain place of every list of
  their stratum, with three rotating co-hints.
- That deviated from §1.4: the plan says the real hint is "randomised by ε and by hold-back", and in a certain place it is not
  randomised by ε.
- In that design, the regression of §1.2 gave the skill β = −0.036 with a 90 % interval [−0.056, −0.021] (B = 200, seed 3). That is a
  tight, wrong "undesirable" label.

## The cause

- Every shown list of a stratum held exactly one of {real, skill} and exactly three other hints. The ε slot only swaps one other
  hint for another.
- So the direction "add c to every other hint's β, subtract 3c from β_real and β_skill" leaves every prediction unchanged. Only the
  list effect is identified, not its split.
- The least-squares solver returns the minimum-norm point of that unidentified line, and the bootstrap reproduces the same artefact
  in every resample. The interval looks certain, but the number has no meaning.
- The pairwise identification rule of §1.2 does not see it: no single co-hint is "heavy". The confound is with the constant count of
  co-hints.
- The same structure is likely in production. A hint that the ranking always puts in places 1–3 for its situation is shown with
  exactly three others whenever the list is shown.

## The added rule (§1.2)

- A hint gets a label only if its β is **estimable**: the unit vector of its β column lies in the row space of the design.
  - Checked by solving Xᵀz = e_h with lsqr; the residual norm must be below 1e-4.
  - Otherwise the state is `not_identified`, with the residual recorded. It gets no row, and it is counted in the datasheet.
- The check runs after the exposure floors and the pairwise rule, on the same design as the fit (with γ).

## The evidence

`tests/test_randomized_labels.py`:
- `test_amendment_a1_a_hint_always_shown_with_a_constant_co_count_is_not_identified`: the first design. Both hints are now
  `not_identified`.
- The trap fixture built as §1.4 specifies: the real hint is in the last place (replaced by ε) on 70 % of its actions and further
  back on 30 %. Real gets `desirable`; the skill gets no row.
- Unchanged and passing: the co-exposure fixture, the easy-action fixture (the no-γ estimator still labels the easy-only hint
  desirable), and the null fixture: 16 false labels of 200 decided hints = 0.080 at B = 200.

## What it changes for expectations

- Fewer hints get a label than the 242 that passed the pairwise rule in §2.5. Hints always in a certain place of their situation
  become `not_identified`.
- Their count is reported. It is the price of not reporting artefacts.

## Additions after the coordinator's check (2026-12-06, still before any outcome data)

- **Threshold sensitivity:** every labelling run reports, descriptively and computed with the same code, how many of the checked
  hints are estimable at residual < 1e-3, < 1e-4 and < 1e-5 (`estimable_sensitivity`). **Only 1e-4 decides** the label. The other
  two counts only show whether the threshold drives the label count.
- **Hold-back-only fixture:** a hint that is the only candidate of its situation (no rest, so no ε variation) is identified by the
  hold-back coin alone.
  - `test_a1_a_hint_estimable_only_through_hold_back_is_accepted`: the rule accepts it (residual < 1e-4), and its effect +0.15 gives
    `desirable`.
