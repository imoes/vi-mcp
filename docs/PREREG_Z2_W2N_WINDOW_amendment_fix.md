# Amendment to PREREG_Z2_W2N_WINDOW (frozen 87d58527): rerun of the window test with a fix for false solver timeouts

**Status: FROZEN 2026-12-12 (date -u 12:44:52Z), after the fix test and before any rerun run** (sha256 in
docs/PREREG_Z2_W2N_WINDOW_amendment_fix.sha256). Drafted 2026-12-12 12:06Z. Author: strand 72. The draft went to the coordinating
session before any test in it started. The frozen preregistration docs/PREREG_Z2_W2N_WINDOW.md (sha256 e24425f1…) is not edited. This amendment adds a rerun; it does not
replace the first main run, and it does not touch stage 2 or blind_z2b.

**Decision behind it:** the user, 12.12., between 08:27Z and 11:58Z (not measured), relayed by the coordinating session: "2a+c".
- 2a: fix the false timeout in a research copy and rerun the window test.
- 2c: a read-only exposure audit of earlier runs. It is reported separately.
- The product engine `clingo_object/notation.py` is **not** changed. A product fix needs the user and a release, and it was not chosen.

## 1. The defect and its evidence

The full record is docs/Z2_W2N_WINDOW_M1_DIAGNOSTIC.md (commit 2fb6c416).

- **Where:** `clingo_object/notation.py` `_solve` starts `ctl.solve(async_=True)`, calls `finished = h.wait(timeout)` once and reads
  False as "timeout".
- **Why it can return early:** in clingo v5.8.3, clasp's `Async::doWait` waits with a timeout only once:
  `mqCond_.wait_for(lock, t); t = 0.0;`. Any wakeup before the result is ready then returns False
  (clasp/src/clasp_facade.cpp, lines 383–393 by the coordinating session's fetch;
  https://raw.githubusercontent.com/potassco/clingo/refs/tags/v5.8.3/clasp/src/clasp_facade.cpp).
- **Measured:**
  - in isolation, 1 false timeout in 300,000 async calls (after 0.5 ms, limit 10 s), and 0 in 300,000 synchronous control calls;
  - in the binder, 3 of 180 diagnostic runs had one, each after about 1 ms. They were exactly the 3 rows where M1 failed.
- **Effect in gp2/binder:** in `Search._verify`, a false timeout gives a correct program a spurious counterexample. In the gold of a
  world, it makes the run fail on budget.
- **Still a hypothesis:** what causes the early wakeup (the attach notification at solve start, or a spurious wakeup).

## 2. The fix

**Form: a deadline loop.** This is one of the coordinating session's two preferred forms.

```python
deadline = time.monotonic() + timeout
with ctl.solve(on_model=on_model, async_=True) as h:
    finished = h.wait(timeout)
    while not finished:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        finished = h.wait(remaining)
    if not finished:
        h.cancel()
    result = h.get()
```

- **Why this form:** it is the smallest change.
  - The Control arguments, the async path, cancel and get stay as they are.
  - When the first wait returns True, the behaviour is identical to the frozen code.
  - A "timeout" now means that the monotonic deadline has passed.
  - The other preferred form, a synchronous solve with an interrupt timer, would change the solve path for every call.
- **Counters:** the module counts `SOLVE_STATS = {calls, early_false, rewaits, timeouts}`.
  - `early_false` counts the first waits that returned False before the deadline: these are the defect events the loop absorbed.
  - `timeouts` counts real timeouts.
  - The counters are instrumentation only.

**Files** (sha256 at the time of writing; the coordinating session's check fixes them):

| File | sha256 | What |
|---|---|---|
| `research/symbolic_regression/binder_g/notation_fixsolve.py` | cbfa5582… | copy of `clingo_object/notation.py` (46aeaf7c…). The diff is only the docstring head, `SOLVE_STATS` and the loop in `_solve`. |
| `research/symbolic_regression/binder_g/w2n_fix_launch.py` | 0c07cfd5… | installs the copy as `clingo_object.notation` before anything imports the package. It checks that `gp2.E.n` is the copy (exits otherwise), loads the frozen binder `binder_g2_w2n_window.py` (b58b09c6…) unchanged and calls its `main()`. At exit it writes `RES.solve.json`: the counters plus the sha256 of the copy and the binder. |
| `research/symbolic_regression/binder_g/w2n_window_fix.py` | 3ac1bb2f… | copy of the frozen runner `w2n_window.py` (47ccc9c8…). The only code change is that `run` starts `w2n_fix_launch.py` instead of the binder; the docstring says so. |
| `research/symbolic_regression/binder_g/posthoc/wait_microtest_fix.py` | 9b3f2b1d… | the fix test (§3). |

- **Functional smoke test,** not counted (2026-12-12, before this draft):
  - The launcher ran g8e bike_frame_fit, seed 0, as B-seen. The result equals the main-run file in every field except seconds.
    `solve.json` showed 748 calls, early_false 0 and the binder sha b58b09c6….
  - The fix test ran 300 calls per mode on one world. inject-orig gave 300 false timeouts out of 300; inject-fixed gave 0, with
    early_false 300; fixed and orig gave 0. Models were equal in all four modes.
  - These smoke runs used the copy before a one-character docstring fix (f001a487…). The code is the same.

## 3. Test of the fix (before any rerun run)

All parts run on CPU, each process in its own scope (MemoryMax 8G, no swap, nice 19), with the `env -i … -s -P` form and the hash
seeds of m1diag5 (3, 20, 21). There are at most 6 processes at a time. The worlds are the 3 worlds whose solve returned a false timeout in
m1diag4 (interloan_selected s2: 1674aeaa…, 02d7aa3e…; cheesecave_flagged s1: 579ac414…).

- **T1, forced defect.** In each world, a wrapper makes clingo's `SolveHandle.wait` return False at once on its first call in every solve.
  N = 10,000 calls per world and mode.
  - inject-orig (the product file): **must** give false timeouts = N in every world. This shows that the wrapper reproduces the defect.
  - inject-fixed: **must** give 0 false timeouts, 0 model mismatches and early_false = N in every world.
- **T2, natural rate.** In each world, N = 1,000,000 calls with the fix (mode fixed), and at the same time 1,000,000 calls with the
  product file (mode orig) as a positive control. That is 3,000,000 calls per mode in all.
  - fixed: **must** give 0 false timeouts and 0 model mismatches.
  - Descriptive:
    - early_false with the fix, i.e. the absorbed events;
    - false timeouts in orig. The expectation (Schätzung) from 1 in 300,000 is about 10.
  - If orig shows 0 events, T2 has no power. The pass then rests on T1, and the report says so.
  - Time (Schätzung): 100,000 calls took 49–55 s, so 1,000,000 take about 9 min. That makes 6 processes for about 10 min.
- **T3, reproduction with the launcher.** The pre-freeze check of §3 of the preregistration (39 rows × 4 modes, 156 runs, 6 workers)
  runs again through `w2n_window_fix.py`. In addition, B-seen and P-seen run on the 3 rows of the M1 exceptions.
  - Checks 1 and 2 (reproduction of the stored B and P) **must** be 39 of 39. Check 3 (M1) **must** have 0 exceptions, including the 3
    former exception rows.
  - Every ok run **must** have a `solve.json` with the copy's sha256.
  - A reproduction mismatch is listed with its first differing field and its counters. It is not explained away. A stored run can itself
    have been hit by the defect; that would be a finding, and it stops the plan until the coordinating session decides.
  - Time (Schätzung): about 25 min. The 156 runs took 23.5 min on 11.12.
- **If any "must" fails: stop and report.** Nothing runs further.

### 3a. Fix test result (written 2026-12-12T12:44:52Z, date -u; before the freeze, no rerun run exists)

- **Driver:** `posthoc/fixtest.sh`, commit 4c4dabfb. It was added after the coordinating session's 12:06:51Z check of dc44b61d. The
  coordinating session reviewed it at 12:13Z. Its commit message says "verified by the coordinating session"; at the time of the commit
  that was not yet true. This note corrects it.
- **Runs:**
  - T1 ran 12:08:14Z–12:08:24Z, T2 12:08:24Z–12:18:08Z, and T3 12:18:08Z–12:42:50Z.
  - Load stayed at most 4.55 and MemAvailable at least 53 GB.
  - All 12 microtest processes ended with rc 0. All 162 T3 runs (156 + 6) ended "ok".
- **Output:** the data directory w2n_fix_test, with SHA256SUMS (684 files, sha256 83f32086…). The coordinating session counted it first
  (12:44:24Z: `sha256sum -c` 0 failures) and gave the GO to read. Strand 72 then read it and recounted.
- **T1, forced defect,** 10,000 calls per world:
  - inject-orig gave 10,000 false timeouts in each of the 3 worlds, after 0.41–0.80 ms (the first 50 recorded per world).
  - inject-fixed gave 0 false timeouts, 0 real timeouts and 0 model mismatches. early_false = rewaits = 10,000 in each world.
  - The counters show 14,326 calls per process. The 4,326 extra calls are the solves of the Task build, before the injection.
  - **Must holds.**
- **T2, natural rate,** 1,000,000 calls per world:
  - fixed gave 0 false timeouts, 0 real timeouts and 0 model mismatches in all 3 worlds. **Must holds.**
  - The fix absorbed 5 events: early_false was 2, 1 and 2 in the three worlds.
  - orig, the positive control, had 2 false timeouts in 3,000,000 calls (cheesecave 0.478 ms, interloan 02d7aa3e 0.466 ms; 0 in
    1674aeaa). This is below the Schätzung of about 10, but above 0, so T2 has power.
- **T3, reproduction through the launcher:**
  - check report: n_rows 39, repro_b_equal 39, repro_p_equal 39, M1 applies 31 and holds 31, 0 exceptions, 0 missing. **Musts hold.**
  - The coordinating session reran the check report itself with /usr/bin/python3 -I and got byte-identical output.
  - All 162 ok runs have a solve.json with notation_fixsolve cbfa5582… and binder b58b09c6…. Over them: 357,680 calls, early_false 0,
    timeouts 0. **Must holds.**
  - On the 3 former M1 exception rows, frozen `w2n_window.m1` gives [], so M1 holds:
    - g8h calibration_traceability s1: cex 3/3, evals 855/722, solved;
    - z2 cheesecave_flagged s1: cex 8/8, evals 3,423/3,145, unsolved;
    - z2 interloan_selected s2: cex 3/3, evals 2,178/1,694, solved.
  - Limit: the defect is rare, so a clean run of these 3 rows is weak evidence on its own. T1 and T2 carry the proof.
- **Verdict: every "must" of §3 holds.** The amendment is frozen. The rerun starts after the coordinating session has checked the freeze
  sha256.

## 4. Rerun plan (otherwise unchanged)

- **The same as §4 and §5 of the preregistration:** the arms B-seen, P-seen and B-wide; the sets g8e, g8h and blind_z2 with 40 tasks
  each; seeds 0–4, 1,800 runs, seed-major order; 6 workers, the gate, the per-run limits, the 11 h deadline; the seeds read out 0 to k
  with k ≥ 2; contrasts C1–C5, gate, multiplicity, readings A–D and the descriptive items.
- **What changes:**
  - a new, empty output directory;
  - the commands `w2n_window_fix.py jobs OUT`, then the host snapshot (as before), then `w2n_window_fix.py run OUT PY 6 11`, where PY
    is the same ct312 interpreter as in the first main run;
  - the read-out with the frozen `w2n_window.py report OUT P_ROOT G8E_G G8H_G Z2_G` under /usr/bin/python3 -I. This is the interpreter
    of the first report; the report code reads only the run files.
- **Added validity rules:**
  - Every ok run has a `solve.json` whose module sha256 equals the pinned copy's. Otherwise there is no reading, and the runs are listed.
  - M1 is checked as frozen: **any M1 exception means no reading** (preregistration §5), whatever its cause. Each exception row is
    reported first with its first differing field. The counters only classify the cause:
    - early_false > 0 in either run: the defect occurred and was absorbed, so it is not the explanation either;
    - early_false = 0 in both runs: the defect did not occur in this pair.
    In neither case is a reading given. (Clarified 2026-12-12 at the coordinating session's request, before the freeze; the first draft
    could be read as allowing a reading in some cases.)
- **Added descriptive items:** per arm and set, the number of runs with early_false > 0, the sum of early_false, and the runs with real
  timeouts (`timeouts > 0`).
- **Order of counting:**
  1. the sha256 list of the output goes first;
  2. the coordinating session counts first;
  3. I read only after its GO.
  This order is unchanged.

## 5. What this cannot show, and what stays as it is

- **The stored arms B and P were not run with the fix.** They come from stage 0/1 and went through the unfixed `_solve`, and they are
  not rerun here, because the plan is otherwise unchanged.
  - C1 (B-seen → P-seen, the only primary contrast) runs fully under the fix.
  - C2, C3, C4 and C5 compare a fixed arm with an unfixed stored one. A defect hit in a stored run costs that run evaluations or its
    solution. These contrasts are therefore reported with that note.
  - The exposure audit (2c) estimates how many stored runs could have been hit.
  - Rerunning B and P with the fix would be a change of plan. Schätzung from the preregistration: about 29 CPU h per arm. It is for the
    user to decide.
- **The first main run** (11.12., 11:44:38Z–21:52:14Z) stays as it is. Its read-out stays "no reading" (M1: 3 exceptions). Its contrasts
  and readings stay unread unless the coordinating session decides otherwise.
- **Other sources of nondeterminism are not removed by the fix.** §4's added M1 rule catches them.
- **Real timeouts** (the full 10 s) still make `answers` return None. That is the frozen behaviour and stays.
- **It decides nothing about blind_z2b.** This is unchanged from the preregistration, §6.

## 6. Order

1. The coordinating session checks this draft and the four files and writes "verified" for the fix test.
2. T1–T3 run. Their outputs go with their sha256 to the coordinating session, which counts first.
3. If every "must" holds: this amendment is frozen (sha256 file with the four files and the T1–T3 summary), and the coordinating
   session writes "verified" for the rerun.
4. The rerun, then the read-out under the counting order of §4.
5. The result goes to the user through the coordinating session, with the stage 2 consequence of §5 of the preregistration.
