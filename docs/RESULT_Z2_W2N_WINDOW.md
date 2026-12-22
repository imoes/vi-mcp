# RESULT Z2 W2N window test: the prunes help through the budget; a wider window alone does not carry the gain (reading A)

**Status: result of the rerun with the solve fix, 2026-12-12 (date -u).** Author: strand 72. Written for the coordinating session, the
user and the paper (DIVISION_OF_LABOUR_PAPER, Z2 sections). Preregistration: docs/PREREG_Z2_W2N_WINDOW.md (freeze 87d58527, sha256
e24425f1…). Amendment for the solve fix: docs/PREREG_Z2_W2N_WINDOW_amendment_fix.md (freeze e20fed81, sha256 935da321…).

**Verdict: valid, case A.**
- C1 is the only primary contrast: B-seen → P-seen, the prunes with a neutral window. It **passes** the frozen stage 1 gate. There is a
  gain on g8e and on g8h, both by coverage +1, and harm is 0 on every set.
- C2 is B → B-wide, a window of 200 without prunes. It **fails**: a gain on blind_z2 only, and harm on all three sets (6, 10 and 10).
- C3 is the stage 1 contrast B → P on seeds 0–4. It **passes**, so the stage 1 gate reproduces on these seeds.
- By the frozen table this is case A: **the prunes help through the budget; the window is not needed for the gain.**

## How the run went, and who counted first

- **The run.** `w2n_window_fix.py run OUT PY 6 11`, driver stamps start 2026-12-12T12:46:20Z, end 2026-12-12T22:50:10Z,
  left_in_queue=0. The 11 h deadline did not bite.
  - Of the 1,800 jobs, 1,764 ended ok.
  - 30 were stopped by signal 15. These are the gate's two excluded g8e tasks, plumbing_dry_taps and translation_pivot, in all 15
    arm × seed cells each.
  - 6 hit the per-run wall: g8h standards_citations 4, blind_z2 scriptorium_chosen 2. In the first main run, these same 36 jobs were
    not ok. That run had 2 more walls, which are ok now (bwide g8h magazine_missed_issues s3, pseen g8e newsroom_publishable s1).
- **Checksums and counting order.**
  - `SHA256SUMS` of the output directory has 7,132 entries; its own sha256 is 0a62a369…1a32. It went to the coordinating session at
    22:51:55Z, together with `exits.txt` (bb912568…) and `driver_stamps.txt` (12813a9a…).
  - **Counted first by the coordinating session**, 22:52–22:55Z. Its `sha256sum -c` came back clean. It ran the frozen report on a
    symlink copy: rc 0, empty stderr, `window.json` d801f47e…. Its GO came before strand 72 read any number.
- **The author's report.**
  - Strand 72 then ran the frozen `w2n_window.py report` (sha256 47ccc9c8…) into the output directory, under /usr/bin/python3 -I with
    the same W2N_B_* environment and roots. It finished at 22:53:55Z with rc 0 and empty stderr.
  - `report.stdout` is byte-identical to the coordinating session's.
  - `window.json` (9feea921…) is **not byte-identical** to the coordinating session's d801f47e…. The only difference is the field
    `written`, the time the report ran (22:52:59Z there, 22:53:55Z here). With that field masked, `diff` finds no other difference.
    The report writes this field by design, so two runs cannot give the same bytes.

## Validity (preregistration §5, amendment §4)

- **Every ok run went through the pinned fix.** There are 1,764 `solve.json` files for 1,764 ok runs. Each names
  `notation_fixsolve_sha256` cbfa5582… and `binder_sha256` b58b09c6….
- **M1 (path identity B-seen = P-seen where it applies):** applies 518, holds 518, **0 exceptions**. A reading is therefore given.
- **Seeds:** the complete prefix is seeds 0–4 (k = 4 ≥ 2).

## Contrasts (seeds 0–4; base arm in the "B" slot, compared arm in the "P" slot; frozen `w2n_score.score_set`)

| Contrast | Set | Coverage base → compared | Gained | Harm | Faster : slower (co-covered) | Median ratio | Gain by |
|---|---|---|---|---|---|---|---|
| **C1** B-seen → P-seen | g8e | 30 → 31 | webshop_coupon_scope | 0 | 17 : 0 (30) | 0.970 | coverage |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 27 : 0 (33) | 0.871 | coverage |
| | blind_z2 | 34 → 34 | – | 0 | 29 : 0 (34) | 0.852 | – |
| C2 B → B-wide | g8e | 30 → 30 | – | 6 | 0 : 6 (30) | 1.000 | – |
| | g8h | 33 → 33 | – | 10 | 0 : 10 (33) | 1.000 | – |
| | blind_z2 | 34 → 35 | bonsai_queued | 10 | 2 : 10 (34) | 1.000 | coverage |
| C3 B → P (check) | g8e | 30 → 31 | webshop_coupon_scope | 1 | 14 : 1 (30) | 1.000 | coverage |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 26 : 0 (33) | 0.923 | coverage |
| | blind_z2 | 34 → 35 | bonsai_queued | 1 | 25 : 1 (34) | 0.900 | coverage |
| C4 B → B-seen | g8e | 30 → 30 | – | 0 | 0 : 0 (30) | 1.000 | – |
| | g8h | 33 → 33 | – | 0 | 0 : 0 (33) | 1.000 | – |
| | blind_z2 | 34 → 34 | – | 0 | 0 : 0 (34) | 1.000 | – |
| C5 B-wide → P | g8e | 30 → 31 | webshop_coupon_scope | 0 | 17 : 0 (30) | 0.970 | coverage |
| | g8h | 33 → 34 | matchmaking_pairs | 0 | 27 : 0 (33) | 0.672 | coverage |
| | blind_z2 | 35 → 35 | – | 1 | 30 : 1 (35) | 0.752 | ratio |

- **Gates:**
  - C1 passes (gain sets g8e and g8h; harm ≤ 3 everywhere).
  - C2 fails (gain set blind_z2 only; harm 6, 10 and 10).
  - C3 passes (all three sets).
  - C4 fails, with no difference at all.
  - C5 passes (all three sets).
- **The sign tests of C1** (P-seen below B-seen among co-covered tasks): p = 7.6·10⁻⁶ on g8e, 7.5·10⁻⁹ on g8h and 1.9·10⁻⁹ on blind_z2.
  They are descriptive; the gate decides.
- **Readings** (`window.json`): valid true, C3_reproduces_stage1_gate true, prune_effect_under_neutral_window true,
  window_effect_alone false, **case "A prune"**.

## What the reading means, and its limits

- **Case A, as frozen:** the prunes help through the budget, and the window is not needed for the gain.
- **The frozen consequence for stage 2** is a recommendation; the user decides any change:
  - stage 2 as frozen stays meaningful;
  - the recommendation is to add B-seen and P-seen on blind_z2b as a reported pair.
- **Two of the three stage 1 gains survive a neutral window: webshop_coupon_scope and matchmaking_pairs.** The third, bonsai_queued on
  blind_z2, is gained by C2 (B-wide) and by C3, and not by C1. *Hypothese:* the stage 1 gain on bonsai_queued came from the wider
  effective window, not from the freed budget. The gate does not test this per task, and C2 fails overall.
- **The preregistration's own limits (§6) stand:**
  - B-wide is one dose (200). A fail of C2 does not show that the window is irrelevant for long runs, where P's effective window can be
    far wider.
  - Five seeds are fewer than stage 1's ten.
  - It decides nothing about blind_z2b.
- **C2's harm is a cost in evaluations, not lost tasks.** B-wide loses no task covered by B on any set. Its 26 harmed tasks are tasks
  solved more slowly.

## Descriptive items

**Solver counters from the fix** (amendment §4: per arm and set, the runs with early_false > 0, the sum of early_false, and the runs
with real timeouts):

| Arm | Set | ok runs | solver calls | runs with early_false > 0 | sum early_false | rewaits | runs with real timeouts |
|---|---|---|---|---|---|---|---|
| B-seen | g8e | 190 | 292,748 | 0 | 0 | 0 | 0 |
| B-seen | g8h | 199 | 337,690 | 0 | 0 | 0 | 0 |
| B-seen | blind_z2 | 199 | 481,315 | 0 | 0 | 0 | 0 |
| B-wide | g8e | 190 | 296,178 | 1 | 1 | 1 | 0 |
| B-wide | g8h | 199 | 341,765 | 0 | 0 | 0 | 0 |
| B-wide | blind_z2 | 200 | 486,173 | 0 | 0 | 0 | 0 |
| P-seen | g8e | 190 | 298,461 | 0 | 0 | 0 | 0 |
| P-seen | g8h | 198 | 341,990 | 1 | 1 | 1 | 0 |
| P-seen | blind_z2 | 199 | 484,841 | 1 | 1 | 1 | 0 |
| **Total** | | **1,764** | **3,361,161** | **3** | **3** | **3** | **0** |

- The three early returns were absorbed by the deadline loop, one wait each. They occurred in B-wide g8e callcentre_routing s4,
  P-seen g8h hvac_filter_warnings s0 and P-seen blind_z2 sheepfarm_listed s0.
  - Without the fix, each of them would have read as a timeout and made `answers` return None.
  - The rate is 3 in 3.36 M calls. The fix test's unfixed arm (T2) gave 2 in 3 M.
- **No real timeouts** occurred: 0 runs with `timeouts > 0`.

**C1 descriptives** (preregistration §5):

| Set | Pairs solved B-seen / P-seen | Skipped share in P-seen (p1 / p2 / p3) | Prune violations in P-seen files | Median wall time per run (s) |
|---|---|---|---|---|
| g8e | 149 / 153 | 0.692 / 0.053 / 0.033 | 0 / 0 / 0 | 1.75 / 1.75 |
| g8h | 164 / 169 | 0.779 / 0.028 / 0.031 | 0 / 0 / 0 | 1.9 / 1.9 |
| blind_z2 | 166 / 168 | 0.219 / 0.137 / 0.030 | 0 / 0 / 0 | 2.0 / 2.1 |

- `budget_stops` per arm is listed in the preregistration's descriptive items, but the frozen report does not write it. It is not
  computed here. This is a gap, not a zero.

## C2–C5 compare against stored arms that ran without the fix (amendment §5)

- **What ran with the fix.** C1 (B-seen → P-seen) ran entirely under the fix. B-seen, P-seen and B-wide are this rerun's arms.
- **What did not.** The stored arms B and P come from stages 0 and 1. They went through the unfixed `_solve`, and they were not rerun.
  - C2 (B → B-wide), C4 (B → B-seen) and C5 (B-wide → P) each compare a fixed arm with an unfixed stored one.
  - C3 (B → P) compares two unfixed stored arms. It is the stage 1 contrast restricted to seeds 0–4.
- **What a hit would cost.** A false timeout in a stored run costs that run evaluations or its solution. The exposure audit
  (docs/Z2_SOLVER_TIMEOUT_AUDIT.md, item 2c) found:
  - 0 timeout flags in the stored W2N B runs of g8h and blind_z2;
  - for the g8e B runs and for all P runs, hits are **not measurable from logs**.
- **A descriptive cross-check.** C4 (stored B → fixed B-seen) shows no difference on any task median of any set: 0 faster, 0 slower,
  equal coverage.
  - So on seeds 0–4 no false timeout moved a task median of stored B.
  - This does not cover single runs, and it says nothing about stored P.
- **Rerunning B and P with the fix** would be a change of plan, for the user to decide. Schätzung from the preregistration: about 29 CPU
  h per arm.

## The first main run: superseded by a valid run, not erased

- **The first main run** (11.12.2026, 11:44:38Z–21:52:14Z, unfixed `_solve`) gave **no reading**: M1 had 3 exceptions.
  - The cause was the clasp one-shot wait (docs/Z2_W2N_WINDOW_M1_DIAGNOSTIC.md).
  - That read-out stands as it was, and its files stay where they are.
  - Its contrasts and readings were not read and are not read here.
- **This rerun supersedes it** as the valid run of the same plan. It is the plan amended only by the fix, under the counting order of
  the amendment.

## Files

- Code: `research/symbolic_regression/binder_g/w2n_window_fix.py` (3ac1bb2f…), `w2n_fix_launch.py` (0c07cfd5…),
  `notation_fixsolve.py` (cbfa5582…), the frozen `w2n_window.py` (47ccc9c8…) and binder (b58b09c6…).
- Data, outside the repository, output directory `w2n_window_fix_main/`:
  - `SHA256SUMS` 0a62a369…, `exits.txt` bb912568…, `driver_stamps.txt` 12813a9a…;
  - `window.json` 9feea921… (the coordinating session's copy: d801f47e…; they differ only in `written`);
  - `report.stdout` 055f2d28…, `report.stderr` empty.
