# Result: the estimator fixture of PREREG_FEEDBACK_DISTILLATION §5 fails under the production mechanism (2026-12-06, before data)

The frozen pre-registration (sha256 5266301d…) requires, before any data:

> wPI must recover V(π) of a known top-4 policy within its bootstrap interval in ≥ 90 % of 200 seeded replications.

The fixture was run as specified. It used the production mechanism (q 0.2, ε 0.1, four places, |R| = 15), a known additive φ, and the
supported target "the places with the last one replaced by the best rest item". There were 1,500 actions per replication, and the
95 % interval came from a 200-resample conversation bootstrap.

## Measured (`tests/test_distill_eval.py`)

- Coverage: **167 of 200** (83.5 %). The bar is 180 (90 %). **The fixture fails.**
- The weights are unbiased, as Prop. 1 says: for one action, E_μ[q^T Γ^† x] = 1.000 and E_μ[r · q^T Γ^† x] = 0.770 = V.
- But over 30 seeds wPI has mean 0.747 and SD 0.137. List-level SNIPS gives the same mean and SD.
  - `test_wpi_equals_list_ips_when_the_logged_slates_are_independent`: the two estimates are identical, to 1e-9, on every one of
    10 seeds.

## Why

- The logging policy can show only 2 + |R| slates:
  - empty;
  - the places;
  - the places with the last one swapped for one rest item.
- Their indicator vectors, with the constant, are linearly independent. Γ is then the weighted Gram matrix of independent vectors,
  and q^T Γ^† 1_s is non-zero only for the exact target slate. So PI reduces to slate-level IPS.
- PI gains over IPS only when many logged slates overlap, as with product logging (1605.04812, Example 4).
- Here about 14 of 1,500 actions show a supported target. The estimate rests on them, its distribution is heavy-tailed, and the
  percentile interval under-covers.
- Any target that differs from the places in more than the last place is not supported at all (`test_an_unsupported_target_is_named`).

## Consequence, as the frozen text fixes it

- The counter-test of §5 cannot be powered with today's exploration.
- The frozen §5 names the only remedy: more randomised exploration in production (a higher ε, or exploration that varies several
  places), which is a user decision and a new pre-registration. It is never a change of the frozen one.
- Possible designs for that decision, not chosen here:
  - (1) Product-like logging: each place is independently replaced with a small probability. This is PI's best case (Example 4).
  - (2) An online randomised A/B of the distilled ranker against the current one per conversation. This is a direct causal answer
    and changes what agents see in the treated arm.
- Everything else of the distillation is built and tested: the interface and its code checks, the storage in the feedback log, the
  labels, the four arms, teacher validity, position bias and the answer rate. The grades are collected and kept training-ready from
  the release on, whatever the evaluation design becomes.
