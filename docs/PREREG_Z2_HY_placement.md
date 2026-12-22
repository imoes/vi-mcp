# PREREG_Z2_HY — addendum: compute placement (committed before the first CPU job; the prereg 4b82cb1e is unchanged)

- **Approval:** coordinator, 2026-12-01: the Z2 CPU jobs (gp2 U, TB, later TH/TF) run on the 3070 host's CPU.
- **Limits:** at most 4 workers in total, nice 19, OMP 1, MemoryMax 4G each. Z3-F and the vision server have priority. If a Z3-F
  job runs more than 10 % over its 2.4 h estimate (2.64 h) while these jobs run, the CPU jobs are paused and this is reported.
- **Where:**
  - a new work directory on the 3070 host (z2_g8h);
  - code copied from this repository: clingo_object, g8b, g8, z2, t1, binder_g's binder_g2.py, binder_g3_prior.py,
    score_portfolio.py, and the blind_g8h (and g8e, for the smoke test only) task files;
  - the hashes checked on the host equal docs/PREREG_Z2_HY_files.sha256: binder_g2 de646b44, binder_g3_prior d41afd7b, the filter
    variant 01c90e19, run_binder_z2.sh e148b614, run_gp2_g8h.sh f09e72f6, gp2.py 9789e1ee, g8_eval.py 95cf9fcd, blind_tasks.py
    61af06c7 (g8h.sha256 OK).
- **Python:** the G8d-1 venv on that host (clingo 5.8.3), the one g8e/g8f's gp2 ran with.
  - A smoke run of binder-G2 on a g8e development task (hotel_deep_clean, seed 0) solved with 2 evaluations. No g8h task was run.
- **gp2 U (arm G):** z2/run_gp2_g8h.sh with W = gp2work (blind_tasks.py, g8h.sha256, jobs_g8h_U.txt) and CODE = the frozen G8d-1
  code directory on that host (d1.sha256 checked OK at 2026-12-01 ~12:25Z, and again by the runner at every worker start).
  - Cutoff 2026-12-05T00:00Z: a far cutoff, since this work has no day window; the runner's cutoff logic stays.
  - **3 workers.**
- **TB (binder-G2):** z2/run_binder_z2.sh TB, **1 worker**.
- **TH/TF:** only after the teacher's samples exist (night runs), each with at most the workers left over from the 4.
- **Measured reporting:** START and STOP, with CPU-h summed from the result files' seconds fields.
