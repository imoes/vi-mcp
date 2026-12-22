# PREREG CT S2 — Amendment 1: replication seeds 1 and 2 for D, G and GR only (written 29.11.2026, before any seed-1 run)

Status: FROZEN once its sha256 is in PREREG_CT_S2_AMEND1.sha256 and committed. It amends PREREG_CT_S2.md (sha fb91be81…, frozen
28.11.2026 13:32:23 UTC, commit 1764216c).
- Written after the seed-0 results of all four arms were known: queue.log count lines from 08:15Z on; the full analysis
  results_s2/analysis_seed0.json (sha 0e89f986…), recounted byte-identically by the coordinator.
- No seed-1 or seed-2 run has started.
- This is a decision made with the seed-0 data in view, so it is disclosed as such. It changes which arms are run, and it changes
  no scoring rule, no code (CODE_S2.sha256 unchanged) and no data.

## Decision (user, relayed verbatim by the coordinator, 29.11.2026)
"Nur sinnvolle Arme wiederholen (Empfohlen)".
- Seeds 1 and 2 run for the arms **D, G and GR** only: 6 runs on the RTX 3070.
- **D-iter is not run again.** H2 and H3 are not tested.
- Both are reported as diagnosed artefacts of the seed-0 design. A corrected D-iter protocol and repair flag would be a new,
  separately pre-registered study.

## What follows for the hypotheses
- **H1** (testD7, G "none" semantic > D trace-valid): **as registered.**
  - Primary analysis on seed 0 (exact two-sided McNemar). It holds only if the Holm-adjusted p < 0.05 in seed 0 AND the same
    direction appears in seeds 1 and 2.
  - With H2 and H3 not tested, the Holm family is {H1}.
  - The seed-0 Holm value computed over H1–H3 (4.4e-14) is kept as reported. It is conservative against the family {H1} (raw p
    2.2e-14).
  - Seed 0 points the opposite way: D 106 vs G 22. H1 therefore cannot hold, whatever seeds 1 and 2 show; they are reported for
    the direction.
- **H2** (testD7, D-iter > D): **not tested.** Diagnosis (research/clingo_think/DIARY.md, 29.11 16:10 UTC entry; evidence from
  the seed-0 eval.json and train_Diter.jsonl):
  - D-iter's accepted steps stop at exactly 0, 2 or 4, always on the gold prefix, also in distribution: testI depth 3 is 0/200
    valid, and 117 items stop after 4 of 7 steps.
  - The training targets by prefix length favour the answer step exactly there: k = 2 has 872 answer vs 1,016 step; k = 4 has
    589 vs 412; k = 6 is answer only.
  - H: a position shortcut, not a code mismatch. Training and test use the same diter_prompt (s2.py:61–64); there is no
    truncation, and 0 budget hits.
  - Its seed-0 testI share of 0.278 is below the registered undertraining guard of 0.5.
- **H3** (D5 ∪ D7, GR "info" > "perm" on flagged items): **not tested.** Diagnosis (same entry):
  - The frozen gold-free report (s2_score.report) flags GOLD programs at a high rate, each time by "these relations derive nothing
    on the facts" (the distractor relations of setting c2):

    | file | gold programs flagged |
    |---|---|
    | testI | 304/600 |
    | testD5 | 244/600 |
    | testD7 | 237/600 |
    | testT7 | 216/600 |
    | testA5 | 141/600 |

  - 296 of GR's flagged seed-0 first tries were already correct. Real reports broke 84 of them, permuted reports 61.
  - The flag is therefore uninformative about correctness.
  - GR is still evaluated with "info" and "perm", because the frozen eval code does not change. Those numbers are reported
    descriptively.
- **H4** (G "none" semantic share testT7 ≥ testI − 0.05): **as registered.**
  - Holds if the seed-0 Newcombe lower bound is > −0.05 (met: 600/600 vs 600/600, [−0.0064, 0.0064]) AND the point estimate is
    > −0.05 in seeds 1 and 2.
  - Not Holm-adjusted, as registered.
- **Undertraining guard and descriptive analyses:** as registered, for the arms that run.

## Runs and schedule
- **Jobs**, in this order: D:1, G:1, GR:1, D:2, G:2, GR:2.
- **Code and runner:** run_ct_s2_3070.sh (frozen) and the waiter wait_ct_s2_3070.sh, with START_BY 21:00 of each day, and the
  watchdog (21:00 / 21:01).
- **Per-job worst cases** (EST, waiter arguments; operational changes logged in the diary): D 9,900 s, G 9,000 s, GR 11,500 s.
  Measured on seed 0: D 9,339 s, G 8,109 s, GR 10,401 s.
- **Analysis:** analyze_s2.py, changed before any seed-1 data so that a missing D-iter arm is reported as missing and H2 as
  "not tested" (new sha de3a4e51…). Its seed-0 output is byte-identical to the recounted results_s2/analysis_seed0.json
  (0e89f986…). H3's info/perm counts stay descriptive.
