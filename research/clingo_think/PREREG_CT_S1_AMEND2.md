# PREREG CT S1 part A — Amendment 2: 5,000 steps, F last, runner fixes (written 25.11.2026 09:14 UTC)

Status: frozen with its own sha256 (PREREG_CT_S1_AMEND2.sha256) and commit BEFORE any scored job. What has run: one UNSCORED smoke of
the superseded kit 83bc6ed on the RTX 3060 (25.11.2026 09:07:25–09:08:51 UTC, reported by the coordinator): arm G, seed 0, 200 steps,
50 testD5 items, exit 0, 81 s; training 55.7 s (0.598 s at step 0, i.e. ≈ 0.28 s/step on average incl. warm-up); peak 7,149 MiB on
the whole card; eval 0 solved (200 steps). No scored job has started. That smoke is not used for anything but timing.

## 1 Compute (the reason for the change)
PREREG_CT_S1 estimated "about 13 h"; the user approved part A on that basis. Measured ≈ 0.28 s/step for arm G (mean sequence 572
tokens). Scaled by the arms' mean training sequence lengths (D 498, F 960, G 572, GR 648 tokens), 10,000 steps cost about D 0.67 h,
F 1.3 h, G 0.78 h, GR 0.9 h per seed → about 36 h of training for 40 runs, plus evaluation — a multi-day run (estimate, H).
Change: **5,000 steps** per run (warm-up 5 % = 250 steps, cosine over 5,000; batch 32 → 160,000 sequences = 8 epochs of the 20,000
items), and the job order **D, G, GR for seeds 0–9 first (30 jobs, about 12 h of training + evaluation, estimate), then F for seeds
0–9 as an optional block (about 6.5 h, estimate)**. F is in no hypothesis (descriptive F vs G only); if the GPU is needed elsewhere
the F block is skipped and "F vs G" is reported as not measured. Seeds stay 10 (exact Wilcoxon needs n = 10 for Holm over four
tests to be reachable).
Interpretation rule added before data (undertraining guard): an arm whose mean testI solved share (depths 1–3, in distribution)
is below 50 % is reported as "not learned in 5,000 steps", and a failed H1/H2 involving that arm is not read as "cannot extend in
depth".

## 2 Runner fixes (run_ct_s1a_3060.py; found by the smoke and by a local end-to-end test)
- The 83bc6ed runner ended silently after its smoke: `gzip.open(..., mtime=0)` raises TypeError (gzip.open has no mtime argument)
  while packing the eval file; nothing caught it and the window was hidden. Now `gzip.GzipFile(fileobj=..., mtime=0)`; main() is wrapped so any
  exception is written to runner_traceback.txt and logged as RUNNER CRASH; the eval counts (n, solved, budget hits per test file)
  of the smoke and of every job are logged.
- Tested locally end to end (CPU, stub git): smoke → job → gzip → SHA256SUMS → push path; log lines as above.

## 3 Correction to Amendment 1's code
s1a_eval.py as committed with Amendment 1 (sha256 407006df…) had a syntax error introduced by that edit (a comment inside the
greedy call). It was never run on data. Fixed; the frozen version is the one hashed in PREREG_CT_S1_AMEND2.sha256. The budget rule
of Amendment 1 is unchanged (measured max_new for D = 340 in the local test).

## 4 Correction of the parameter count
PREREG_CT_S1 gave 4,849,664 parameters (smoke vocabulary of 216 types). On the frozen data the vocabulary has 195 types:
**4,838,912 parameters**. Architecture unchanged.
