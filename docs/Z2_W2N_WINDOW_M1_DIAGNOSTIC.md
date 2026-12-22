# Z2 window test — M1 diagnostic record (post hoc, 2026-12-11)

Written for the coordinating session, the user and the vi-mcp maintainer. All times are UTC from `date -u` or from the drivers' own
stamps. Every run here is post hoc, on spent data, on CPU, with the frozen binder `binder_g/binder_g2_w2n_window.py` (sha256 b58b09c6…)
unchanged. Nothing in `clingo_object/notation.py`, gp2 or g8_eval was changed. The window test's contrasts, readings and report.stdout
were **not read**. blind_z2b stayed sealed.

## 1. Why this record exists

- **Main run:** `PREREG_Z2_W2N_WINDOW.md`, 11:44:38Z–21:52:14Z, 1,800 runs.
  - Exits: ok 1,762, memory 30, wall 8.
  - Correction: I first reported the totals as 1,755/30/15. The per-cell counts were right; the sum was wrong. The coordinating session
    found the error.
  - The 30 "sig15" rows are memory kills. Each has an "oom-kill" scope line in the user journal within 1 s. The runner's rc→label
    mapping (`w2n_window.py`: a negative rc becomes "sig<N>") is a labelling defect. It changes no score, because a missing file is
    CENSOR. `exits_labels.txt` sits beside the untouched `exits.txt`.
- **Report:**
  - Attempt 1, with the ct312 venv, failed: no scipy.
  - Attempt 2 used /usr/bin/python3 -I, the interpreter stage 1 scored with, and returned rc 0.
  - The coordinating session reproduced it byte for byte, except the "written" stamp.
- **Validity failed.** M1 (path identity B-seen/P-seen) applies on 517 pairs and holds on 514. The 3 exceptions are:

  | Set | Task | Seed | cex B-seen | cex P-seen |
  |---|---|---|---|---|
  | g8h | calibration_traceability | 1 | 3 | 4 |
  | z2 | cheesecave_flagged | 1 | 8 | 9 |
  | z2 | interloan_selected | 2 | 4 | 3 |

  - In all three, solved, program and accepted are equal, and budget_stops is 0.
  - By prereg §5 the window test has **no reading**.

## 2. The chain, prediction against outcome

Each step had a timestamped prediction (PREDICTION.txt in its data directory) before its first run. Each step was released by the
coordinating session.

| Step | Code (commit) | Runs | Prediction | Outcome |
|---|---|---|---|---|
| m1diag, 22:01:26–22:04:34Z | `posthoc/m1diag.sh` (96a015ae) | 15: B-seen/P-seen ×2 repeats; P-seen `--shadow` | (a) false prune claim → shadow violations > 0; (b) cross-process nondeterminism → repeats differ from main | **(b) shown:** 4 of 12 repeats differ from their main file (interloan P-seen r1 ≠ r2). **(a) not shown:** 0 violations on all 3 rows. |
| m1diag2, 22:06:49–22:12:11Z | `posthoc/m1diag2.sh` (9e2be02b) | 24: PYTHONHASHSEED 0 and 1, twice each | (b1) hash order: equal within a seed, different between seeds; (b2') differences within a seed | **"Neither":** all 24 identical, within and between seeds. **My expectation (b1) missed.** |
| m1diag3, 22:14:54–22:21:24Z | `posthoc/run_logged.py`, `burn.py`, `m1diag3.sh` (312c4750) | 6 check + 18 under load (6 workers + 2 burners) | (b2) load timeout: a deviating run shows a logged timeout at its extra counterexample | **"Not reproduced under this load":** 0 deviations, 0 None events. Load peaked at 8.7 on 32 CPUs. |
| m1diag4, 22:22:55–22:55:35Z | `posthoc/m1diag4.sh` (70f89836), summary 4a91fc08 → fix 5c0990b5 | 180: PYTHONHASHSEED 2..31 | a deviation with 0 None → hash order; a deviation with a timeout at the extra counterexample → (b2) | **3 deviations, each with exactly one "timeout" None after 0.001 s** (see below). **My expectation (deviations with 0 None) missed.** |
| m1diag5 (i), 22:58:44–23:02:27Z | m1diag4.sh | 18: seeds 3, 20, 21 rerun | under a timing race, the deviations do not recur with the seed | **As predicted:** 0 deviations, 0 None events. |
| m1diag5 (ii), 23:02:27–23:03:58Z | `posthoc/wait_microtest.py`, `m1diag5_micro.sh` (ea466144) | gp2 Task world solved N times: async (notation as it is) vs sync control | async ≥ 1 false timeout with sync 0 → early return shown outside the binder | **N = 3,000:** 0 in 9,000 async (could not decide; addendum written 23:02:56Z). **N = 100,000:** **1 false timeout in 300,000 async calls (0.000545 s), 0 in 300,000 sync**, 0 model mismatches. |

The three m1diag4 deviations:

- **h3, B-seen, interloan s2:** cex 4, evals 2,564, solved, same program.
  - This is byte for byte the main run's B-seen deviation.
  - The None sits in `gp2 Search._verify` (verify call 3, where the common path passes): a correct program got a spurious
    counterexample.
- **h20, B-seen, interloan s2** and **h21, B-seen, cheesecave s1:** cex 130 and 131, budget 15,000 reached, unsolved.
  - The None sits in `gp2 Task.__init__`, in the gold of a world. A gold of None matches no program, so each round added a
    counterexample until the budget ran out.

The coordinating session checked one main-run row for this question, outside the contrasts: bwide g8h circus_load_paths seed 4 has
cex 62 at evals 15,000, unsolved. Every other run of that task solves in 48–241 evals (seed 3 of bwide: 1 cex at 896). That is the same
catastrophic signature. It is a hypothesis until traced.

## 3. Mechanism (shown in part; the trigger is a hypothesis)

- `g8/g8_eval.py` `answers` returns None when `raw["timeout"]` is set.
- `gp2 Search._verify` (g8b/gp2.py:395–402) returns a world whenever `E.answers(...) != gold`, so a None is a counterexample.
- `clingo_object/notation.py:399–425` `_solve` runs `ctl.solve(async_=True)` and then `finished = h.wait(timeout)`, once. It reads False
  as "timeout" and cancels.

clingo v5.8.3 vendors clasp; it is not a submodule. Source:
https://raw.githubusercontent.com/potassco/clingo/refs/tags/v5.8.3/clasp/src/clasp_facade.cpp. The lines are 383–393 by the
coordinating session's own fetch (42,389 B); my fetch carried no line numbers.

```
virtual bool doWait(double t) {
    for (mt::unique_lock<Clasp::mt::mutex> lock(mqMutex_);;) {
        if (signal() && running()) { // propagate signal to async thread and force wait
            mqCond_.notify_all();
            mqCond_.wait(lock);
        }
        else if (ready()) { break; }
        else if (t < 0.0) { mqCond_.wait(lock); }
        else if (t > 0.0) { mqCond_.wait_for(lock, t); t = 0.0; }
        else              { return false; }
    }
```

- **The timed wait is one-shot.** After the first `wait_for`, t is 0.0, so any wakeup before `ready()` ends the wait with False.
- `doNotify` calls `notify_all()` on every event: attach (sets state_run), model, resume and detach.
- `ready()` is `state_ != state_run`.
- **Shown:** the clingo 5.8.3 docstring promises that a positive timeout "blocks for the given amount time or until a result is
  ready". `notation.run_program` nevertheless returned "timeout" after 0.5–1 ms with a 10 s timeout, both in the binder (3 of 180 runs)
  and in isolation (1 in 300,000 calls). The synchronous control never did.
- **Hypothese:** the wakeup comes from the attach notification at solve start, or is a spurious wakeup.
- **Not read:**
  - `Gringo::SolveFuture::wait` in libgringo, so it is not confirmed that `clingo_solve_handle_wait` forwards to clasp's `waitFor`
    unchanged (libclingo/src/control.cc: `*result = handle->wait(timeout);`);
  - the standard library's clock for `condition_variable::wait_for`.

## 4. Reach

- **Every binder and gp2 run** on every set and stage goes through `g8_eval.answers` → `notation._solve`. This includes stage 0/1 B
  and P and the window arms.
  - A false timeout in `_verify` adds a spurious counterexample: +1 cex and more evals, with the same program.
  - A false timeout in a world's gold makes the run fail on budget.
  - Which stored runs are affected cannot be read from their result files, because they do not record None events.
  - Observed: 1 in 300,000 calls in isolation; 3 in 180 binder runs. The gap between the two is unexplained.
- **The vi-mcp server's logic engine** (`vi_logic`, philosophy evaluation, every `notation.check/ask`) uses the same `_solve`. A false
  "timeout" there reports "no answer within … s" although the program solves in milliseconds.
- The coordinating session informs the user and the vi-mcp maintainer. This record does not.

## 5. Remedy — proposal only, not applied

`clingo_object/notation.py` is frozen in several preregs and is the server's logic engine. Any change is for the user and the
maintainer. Possible forms:

- Loop on `h.wait(remaining)` until the handle reports finished or a monotonic deadline (`time.monotonic()`) has passed. Count a
  timeout only when the deadline has passed.
- Or solve synchronously, with `ctl.interrupt()` from a timer thread at the deadline.
- Either way, record the timeout's elapsed time, so that a "timeout" under the limit is visible as a defect.
- A regression test would run the microtest at a scale large enough to expect several events with the old code. 0 events with the new
  code would then be the check.

## 6. What stays open

- Whether stage 1's P-vs-B gate and the window test's contrasts are robust to this noise. That decision goes through the coordinating
  session to the user.
- The trigger of the wakeup (attach or spurious); the forwarding in SolveFuture.
- The rate: 1 in 300,000 calls in isolation against 3 in 180 binder runs. The gap is unexplained.

## Data (outside the repository)

Run directories w2n_window_main, w2n_window_m1diag, m1diag2, m1diag3, m1diag4, m1diag5 (n100k). Each has PREDICTION.txt, stamps.txt,
exits.txt and SHA256SUMS or per-file shas as sent to the coordinating session.
