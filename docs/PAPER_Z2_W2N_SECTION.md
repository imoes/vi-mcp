<!-- Insertion text for DIVISION_OF_LABOUR_PAPER.md, written by strand 72 for a byte-exact merge.
     Place: directly after §2.15 (before "## 3 Interpretation (H)"). Everything below the next line is the section text. -->
### 2.16 Where not to search: sound prunes for binder-G2, and whether their gain is a window effect (W2N; added 12.12.2026)

*Status: registered before every counted run (PREREG_Z2_W2N, frozen 55c0ef84; PREREG_Z2_W2N_WINDOW, frozen 87d58527; its amendment for a
solver defect, frozen e20fed81). Stage 1 and the window test are development: all three sets were already spent. The confirmatory test
is stage 2 on a new blind set, which is not opened. The coordinating session counted each result first, with its own run of the frozen
scorer. The run outputs are not in the examiner artifact, so §3 does not use them.*

**Why Z2 continues.** On 10.12.2026 the user corrected the end of Z2 in §2.15: Z2 is not closed. The target of 35 of 40 stays, and two measured
sub-goals were added: coverage and efficiency.

**The question.** binder-G2 evaluates many candidates that can never be accepted. Three published, sound prunes skip such candidates
without evaluating them:
- p1 bans specialisations of a too-specific clause (learning from failures: Popper, Cropper & Morel 2021);
- p2 bans generalisations of a too-general clause, with polar constraints for negation (NOPI, Cerna & Cropper 2024);
- p3 bans bodies that are unsatisfiable by the background knowledge (Disco, Cropper & Hocquette 2023).

Does the freed budget let binder-G2 solve more tasks, or the same tasks with fewer evaluations? **P** is binder-G2 with the prunes and
**B** is binder-G2 without them. Measures and sets are those of §2.15: 40 tasks per set, the median over seeds, and CENSOR 15,100.
- **Coverage** is the number of tasks whose median run solves.
- **Harm** is the number of tasks P solves more slowly than B, or loses.
- **The gate:** a gain on at least 2 of 3 sets, where a gain is coverage +1 or a median ratio P/B ≤ 0.8, and harm ≤ 3 on every set.

**Stage 1 passes, by the smallest margin** (docs/RESULT_Z2_W2N_STAGE1.md, 35d9e967; gate table 26fd12d6; seeds 0–9).

| set | coverage, B → P | gained task | harm | median ratio P/B |
|---|---|---|---|---|
| g8e | 30 → 31 | webshop_coupon_scope | 1 | 1.000 |
| g8h | 33 → 34 | matchmaking_pairs | 2 | 0.938 |
| blind_z2 | 34 → 35 | bonsai_queued | 0 | 0.901 |

- **Soundness:** in stage 0, the prunes produced 0 violations on 119 of 120 shadow runs; 1 run was censored at the wall in both arms.
  A shadow run evaluates every candidate and so walks B's path. On P's own path, soundness is shown for 29 of the 30 runs on the three
  gain tasks.
- **A confound found after the gate.** binder-G2's look-ahead window is counted in evaluations, and a skipped candidate costs no
  window. So P looks further down the same ranking than B, and it can accept a different clause. In 11 of the 12 runs where P's path
  differed from its full-path shadow, counting the window as P does reproduced P's path. The gain may therefore be a window effect, not
  freed budget.

**The window test** (PREREG_Z2_W2N_WINDOW; docs/RESULT_Z2_W2N_WINDOW.md, 21f1053e; seeds 0–4; 1,800 runs). It adds three arms:
- **B-seen** and **P-seen** count the window per ranked candidate seen, whether evaluated or skipped. That makes the window neutral, and
  the prunes then act only through the budget.
- **B-wide** is B with the window doubled to 200.

| contrast | what it isolates | g8e | g8h | blind_z2 | gate |
|---|---|---|---|---|---|
| **C1 (primary)** B-seen → P-seen | the prunes, budget only | 30 → 31, harm 0, ratio 0.970 | 33 → 34, harm 0, ratio 0.871 | 34 → 34, harm 0, ratio 0.852 | **passes** |
| C2 B → B-wide | a wider window alone | 30 → 30, harm 6 | 33 → 33, harm 10 | 34 → 35, harm 10 | fails |
| C3 B → P (check) | stage 1 on seeds 0–4 | 30 → 31, harm 1 | 33 → 34, harm 0 | 34 → 35, harm 1 | passes |

- **Reading A, as registered:** the prunes help through the budget, and the window is not needed for the gain.
  - C1 gains webshop_coupon_scope and matchmaking_pairs.
  - P-seen is faster than B-seen on 17 of 30, 27 of 33 and 29 of 34 co-covered tasks, and slower on none.
  - The median wall time per run is unchanged (1.75/1.75, 1.9/1.9 and 2.0/2.1 s).
- **C2 costs evaluations without gaining tasks.** B-wide loses no task. It solves 26 tasks more slowly, and it gains only
  bonsai_queued. *H:* stage 1's gain on bonsai_queued came from the wider effective window. C1 does not gain that task. The gate does not
  test this per task.
- **Path identity was checked (M1).** A prune skips only candidates that cannot become a round's best clause. So when a B-seen run
  ends within its budget without a budget stop, P-seen must find the same program, with the same accepted clauses and counterexamples,
  in at most as many evaluations. This held on all 518 pairs where it applies.

**A solver defect, found by that check and fixed before the valid run.**
- **The first main run** (11.12.2026) gave no reading: M1 had 3 exceptions.
- **The cause** was in clasp, not in the binder. Clasp's timed wait returns once, also when it is woken early, and our solver wrapper read
  that early `False` as a 10 s timeout (docs/Z2_W2N_WINDOW_M1_DIAGNOSTIC.md, 2fb6c416).
- **The fix**, in a research copy of the wrapper, waits again until the deadline. A frozen amendment registered it with its own test:
  - 30,000 forced early returns were all absorbed;
  - unforced, 0 false timeouts in 3 M calls, against 2 in 3 M without the fix.
- **The rerun went entirely through the fix.** Of 3.36 M solver calls, 3 returned early and were absorbed, and no call timed out.
- **The first run's "no reading" is superseded by the valid rerun, not erased.**

**What this does not show.**
- **The stored arms were not rerun.** Stored B and P went through the unfixed wrapper, so C2–C5 compare with them.
  - An exposure audit found 0 timeout flags in the stored B runs of g8h and blind_z2; for g8e B and for all P runs, hits cannot be
    measured from the logs (docs/Z2_SOLVER_TIMEOUT_AUDIT.md, cfef0de9).
  - Stored B and the fixed B-seen agree on every task median of every set.
- **B-wide is one dose**, so a fail of C2 does not show that the window is irrelevant for long runs.
- **Five seeds** are fewer than stage 1's ten.
- **The sets are spent.** Nothing here is about the blind stage 2 set.
- **The prunes do not reach class 4** (§2.15): on blind_z2's four class 4 tasks, P solves 0 of 40 pairs in stage 1.
