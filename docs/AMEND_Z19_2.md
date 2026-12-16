# Amendment 2 to PREREG_Z19: the gate was in shadow; a report-only split by order arm

**2026-12-16, after the count query (`z19_count_output.json`, sha256 `20c0e2f2…`) and before any outcome is read.** It amends
[PREREG_Z19_DRAFT.md](PREREG_Z19_DRAFT.md) (frozen, 0297a006) and [AMEND_Z19_1.md](AMEND_Z19_1.md). The estimators, the overlap
rule, the decision and the falsifiers are unchanged.

## B1 A factual note: the Z7 gate was never randomised in the window

- §2 assumed "the Z7 gate arm: randomised per conversation (`gate_share` 0.5)". That premise is false for this window.
- In the window, 4,179 actions carry a gate record (`data.before.gate`). Every one has `stage = shadow` and `arm = control`. No
  other key carries a gate arm. This was counted from design fields only, by the executor and recounted by the coordinator.
- This is the design of `vi_mcp/gate.py` (module docstring): in the shadow stage every conversation is control, and the hints shown
  are exactly those without the gate. `gated_ids` only logs what the gate would remove.
- The frozen exclusion (`gate.arm = 'gate'`) therefore removes 0 actions, rightly. Nothing is missed and no estimator changes.
- The result reports this note next to the count.

## B2 A report-only split by order arm (Z7g)

- `data.before.order` carries the Z7g order arm in 4,442 eligible actions of the window: `ranked` 3,155 and `shuffled` 1,287. The
  other 18,168 eligible actions carry none.
- The shuffle permutes the order of the shown hints. It does not change which hints are shown, so the logged show and hold-back
  propensities stay valid.
- Position effects are within the slate-linearity limit §3 already names (Swaminathan et al., Assumption 1). PREREG_Z19 did not mention this field.
- **Added, report only:** L-DR is also reported split by order arm (`ranked`, `shuffled`, none), next to the per-release-block and
  per-router splits of §7. Each cell gets its n and its interval.
- The split decides nothing. It changes neither the decision rule nor any falsifier.

## Evidence

- Counts from the shared read-only copy (sha256 `213009354f1a1d8e3b4c5e3a1d39bca57cb864bbfed80cdc741cabc180ba3e69`, unchanged
  before and after every read). Only design fields were read (`before.gate`, `before.order`, `before.offer`,
  `before.hold_probability`). No `ok` tag and no `data.after` were read.
- Coordinator recount 2026-12-16 11:22:18Z with its own script: the same numbers.
