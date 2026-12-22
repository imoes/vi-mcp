# PREREG Z2-HY — a teacher in front of the binder, with the teacher's samples as an ordering (TH) or as a filter (TF)

**Status:** frozen at the commit that adds docs/PREREG_Z2_HY.sha256. No teacher call, gp2 run or binder run on g8h before that
commit.

**Decisions:**
- User, 2026-12-01: approved "to be preregistered and run in the next nights". Received from the coordinator at 12:03:27Z (date -u).
- Coordinator conditions:
  - endpoint /qwen27b (production; shared with Z1's L cells);
  - night windows only, from 2026-12-02 23:00Z, each night until 05:30Z;
  - exactly 1 request in flight;
  - before every request, /slots shows no other slot processing;
  - a night starts only after strand 60 has said directly that Z1's L cells are complete, because Z1 has priority.
- CPU jobs on the 3070 host: at most 4 workers, nice 19, OMP 1, MemoryMax 4G; Z3-F and the vision server have priority. The
  placement is fixed by an addendum before the first job.
- Research and rationale: docs/RESEARCH_Z2_2026-12-01.md (5a493735). Sources:
  - HySynth §3.1 and §4.1–4.2, where the binary-surrogate ablation is our filter control;
  - Probe; CrossBeam §4.2; LLM-SR §3.2;
  - DeepCoder §4.4 and App. B; BUSTLE §3.

## 1. Questions

- **Z2 (primary, counted):** with the teacher first and binder_g3_prior ordered by the teacher's samples as the fallback (TH), are
  there ≥ 35 of 40 blind tasks with fewer evaluations than gp2 U (task medians over seeds 0–9)?
- **H-HY (secondary):** is the teacher's information better used as an ordering (TH: sort-and-add, the last stage is the full
  vocabulary) than as a filter (TF: only the predicates present in the samples, HySynth's binary surrogate)? TH < TF on task
  medians.
- **Prediction** (stated before data, Hypothese): about 30 of 40. That is the exploratory development bound on g8e
  (z2/feasibility_teacher_first.py, output 1e11da33), so Z2 is probably missed. TH ≤ TF.

## 2. Tasks: g8h, a new blind set

- **Author:** an independent agent with g8f's brief (from the session transcript; sha256 bacda16a…), changed in three places only:
  - the set name;
  - the output directory;
  - g8f's 40 domain areas added to the forbidden list.
  - The brief's sha256 is b07c0f8b….
- **Kinds:** a/b/c = 10/15/15, with the same check.py assertions as g8f.
- **Delivered** 2026-12-01 (author reply before 12:21Z): `RESULT: PASS — 685/685 checks passed, 40 tasks, kinds a/b/c = 10/15/15,
  27064 verify worlds`.
  - Originals: blind_tasks.py 61af06c7…, check.py a9726d00…, check_output.txt 8f321f68…, AUTHOR_REPORT.md 78d5aca2….
  - Sanitized copy: research/symbolic_regression/binder_g/blind_g8h/; SANITIZED.md has both hash sets.
  - Load check: all 40 tasks load in 28.9 s.
- **Author's deviation, named:** it evaluated with `uv` and clingo 5.8.3 downloaded from PyPI (the same version notation.py
  names), because the named interpreter could not import clingo. The brief forbade the web; a package download is the only
  network access. It does not touch blindness to learners or earlier sets.
- **What strand 72 sees of g8h before the freeze:** only the author's reply (shas, the check line, kind counts) and the file list.
  No reference, domain text or world is read. The sanitised copy follows g8f's SANITIZED.md procedure.
- **Named limit:** g8g's task names could not be read (blind set, access denied), so domain overlap with g8g cannot be excluded.
  It is harmless here because every arm, gp2 included, runs on g8h itself.

## 3. Arms (per task × seeds 0–9, 400 pairs; CENSOR 15,100)

| arm | what | evaluations |
|---|---|---|
| **T** | teacher only: z2/teacher_z2.py, T1's arm-N prompt on gp2.Task(task, s), thinking off, temperature 0.7, top_k 40, sampling seed 100000·s + 1000·j + 7, up to K = 8 samples, stopped at the first verified one (t1/teacher.check = gp2's "solved") | index of the first verified sample; none → CENSOR |
| **TB** | T, then binder-G2 unchanged (binder_g/binder_g2.py, de646b44) | T's value, or 8 + binder evals |
| **TH** | T, then the frozen binder_g/binder_g3_prior.py (d41afd7b), k0 3, budget 15,000, with a prior from that (task, seed)'s 8 teacher samples (z2/prior_from_teacher.py: prior_s3.shares' formulas) | T's value, or 8 + evals |
| **TF** | T, then z2/binder_g3_prior_filter.py: the same file with one change in stages(), a single stage made of the inputs with non-zero share and no full-vocabulary stage | T's value, or 8 + evals |
| **G** | gp2 U: the frozen gp2_arms_d1.py of G8d-1, policy U, budget 15,000; value first_solution.evals (score_portfolio.gval) | — |

- Each teacher sample counts as one evaluation, its training check. The verification over the verify domain and stress worlds is
  uncounted, as for the engines.
- **The teacher's inference cost is not counted in Z2's measure.** Wall-clock and token counts are reported beside it (BUSTLE §3
  accounting).
- Binder runs (TB, TH, TF) use z2/run_binder_z2.sh: scope MemoryMax 4G, nice 19, OMP 1, 3600 s wall (g8f's binder limit), and one
  retry.
- gp2 uses z2/run_gp2_g8h.sh: g8f's runner with nice 19 and 4G only; a job killed by memory twice is CENSOR.
- TH and TF run only for pairs whose 8 teacher samples contain no verified one.

## 4. Operating rules for the teacher (z2/teacher_z2.py)

- A request starts only inside 23:00Z–05:30Z. Exactly 1 request is in flight.
- Before every request, GET /slots must show no slot processing; otherwise it waits 30 s. An unreadable /slots counts as busy.
- **Plumbing gate:** after the first 10 requests, at least 9 must have a parseable program; otherwise the run stops (exit 3) and is
  reported. This is not a tuning step; nothing is changed afterwards.
- The model identity is read from /v1/models at the start of each night and logged. A change of model between nights is a named
  deviation.
- Rows are written at once; a rerun resumes.

## 5. Measures, tests and decision (z2/score_z2hy.py)

- **Task value:** the median over seeds 0–9. A missing result counts as CENSOR and is listed.
- **Z2:** the number of tasks with TH median < G median. **Met iff ≥ 35.**
- **H-HY:** TH < TF, scipy wilcoxon(alternative="less", zero_method="wilcox") over the 40 task medians, α 0.05. Failing it is not
  equivalence.
- **Descriptive:**
  - the Z2 count of T, TB and TF;
  - TH vs TB (the same call, no decision);
  - the verified teacher pairs;
  - solved seeds per arm;
  - teacher latency and tokens.
- **Decision:**
  - **Z2 met:** to the user as the first Z2 success, with the cost caveat.
  - **Missed:** the "nobody solves" tasks are classed. Which route continues Z2 is the user's decision.
  - **H-HY** is reported either way.

## 6. Compute (Schätzung from g8f's measured times)

- gp2 U: g8f measured 22.0 CPU-h for 390 runs.
- binder-G2: g8f measured 6.3 CPU-h.
- TH and TF: at most about 6 CPU-h each.
- Teacher: at most 3,200 calls × 18.45 s ≈ 16.4 h of night windows, so 3–4 nights.

## 7. Frozen files

docs/PREREG_Z2_HY_files.sha256 (paths relative to research/symbolic_regression/): the z2 code; the frozen dependencies
(binder_g2.py, binder_g3_prior.py, score_portfolio.py, t1/teacher.py, g8b/gp2.py, g8/g8_eval.py); g8h's sanitized copy; the gp2 job
list (400 jobs, random.Random(8) shuffle as in g8f). The teacher URL stays in the local notes and is never committed.
