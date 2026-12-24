# Amendment 1 to PREREG_Z13_SMALL (draft)

**Draft 2, 2026-12-15, before the fresh set is opened, after the coordinator's check of draft 1.** It amends [PREREG_Z13_SMALL.md](PREREG_Z13_SMALL.md) (frozen 2026-12-10, sha256
`59d2d641…`). Two additions from the coordinator's review of Codex's hybrid-VI plan. **Both are reported only:** neither changes the
choice of §5, the gate of §7 or the attempts of §8. Nothing has been generated, trained or measured, and the fresh set (sealed by its
holder, sha256 `d2050584…`) is unopened.

## A1 Negative control: a permuted mapping (control PERM, offline)

- **What:** the configuration chosen in §5 is run once more on the fresh set, with its candidate-to-atom mapping permuted.
  - Every candidate sentence keeps its score.
  - The atom it stands for is replaced by the atom of another candidate of the same question, by a fixed permutation drawn with
    `random.Random(20261215)` per question.
  - A question with a single executable candidate is reported apart and keeps its mapping.
- **Why:** if the gate's measures cannot tell a broken mapping from a working one, they measure the wrong thing. PERM should answer
  about as often as the chosen arm, and be wrong far more often.
- **Reading, fixed before any data:**
  - The contrast is PERM's wrong / (correct + wrong) minus the chosen configuration's, with the paired cluster bootstrap 95 % interval
    of A2.
  - If its lower bound is ≤ 0, that is reported as a finding about the measures: "the measures did not separate a broken mapping".
  - If PERM's coverage on the answerable questions is below 0.5 × the chosen configuration's, the contrast is not read. It is
    reported as "the control did not exercise the measures".
  - Either way, the gate's verdict of §7 stays as it is.
- **Cost:** CPU only, the same model file and the same run. No new model, no training, no slot.

## A2 Risk per answered output, beside correct and abstained per question

- **What:** for the chosen configuration, PERM and the descriptive arms, the fresh-set report gives three numbers side by side:
  - correct per question;
  - abstained per question;
  - **wrong per answered output:** wrong / (correct + wrong).
- **Intervals:** each number, each difference to the template-parser arm P+ and the PERM contrast of A1 gets a paired cluster bootstrap
  interval.
  - The clusters are the writer × kind cells of the fresh set: 3 writers × 8 kinds = 24 cells.
    - The writers W1–W3 are fixed in PREREG_Z13_SMALL §6 (4ba9c913).
    - The 8 kinds are the label field `kind` of the sealed set's rows, as fixed in the writers' brief (BRIEF_Z13_SMALL_WRITERS.md,
      d10db369, output format: "`kind` is 1–7 or `"none"`"): the seven goal kinds 1–7 and "none".
    - Defined from the brief, without opening the set.
  - 10,000 resamples, seed 20261215, percentile 95 % intervals.
- **Why:** the gate's 1 % bound already speaks of the answered outputs. This shows the same risk next to the two per-question rates,
  so a low risk bought with many abstentions is visible.
- **Reading:** descriptive only. The §7 decision uses its own Clopper–Pearson bound, unchanged.

## Not amended

- **Arm M** (a weight-space head on a frozen model): it would be a new candidate arm, and under §5's one-arm rule it could become the
  chosen configuration. It waits for the §7 result, or gets its own pre-registration. Decided by the coordinator on 2026-12-15, the
  user's default.
- **The new-operation test** (count_guests → count_stopped) is a separate question.

## Approval

The coordinator checks this draft. It is frozen with a dated header only after the user's yes, before anyone opens the fresh set.
