# PREREG Z2-TR (DRAFT, not frozen) — the teacher's samples, then a model-free repair, then the binder

**Status: draft.** It is frozen only on the user's decision, relayed by the coordinator, by a commit that adds
docs/PREREG_Z2_TR.sha256 and docs/PREREG_Z2_TR_files.sha256. That commit must come **before** score_z2hy.py runs and before any
g8h teacher row is read by anyone. Until then nothing here runs on g8h.

- **Rationale:** docs/RESEARCH_Z2_2026-12-03.md (1eea414b), §2 and §5; recounted by the coordinator.
- **Decisions this does not make, the user's:**
  - D1: allow the domain sentence;
  - D2: the goal's wording.
  - TR keeps Z2's current rules: names and data only, K = 8, task medians, ties do not count.

## 1. Question and prediction

- **Z2 (primary, counted):** does TR reach ≥ 35 of 40 g8h tasks with fewer evaluations than gp2 U (task medians over seeds 0–9)?
- **H-TR (secondary):** TR < TH on task medians. TH is PREREG_Z2_HY's arm.
- **Prediction** (Hypothese, before any g8h teacher data):
  - TR − TH lies between −2 and +2 tasks, so Z2 is met only if TH reaches about 33. Z2 is probably missed.
  - H-TR probably fails, because at most a few tasks differ.
- **Reasoning:**
  - On g8e (development, seed 0) the repair solved 2 of the 7 tasks the teacher missed (carpentry_sole_source, pottery_kiln_plan).
  - The cap's overhead can flip binder wins whose margin to gp2 is below 8 + R. On g8h that applies to 7 tasks (RESEARCH §5), and
    only where the teacher fails on 5 or more seeds.
- **What would show the reasoning wrong:**
  - TR − TH ≥ 3;
  - TR − TH ≤ −3;
  - no repair solve on any g8h pair: the near-miss class does not transfer.

## 2. Tasks

- g8h, as frozen in PREREG_Z2_HY §2, unchanged.

## 3. Arm TR (per task × seeds 0–9; CENSOR 15,100)

1. **Teacher:** the K = 8 samples of PREREG_Z2_HY's arm T (T.jsonl of nights 1–2, unchanged). No new teacher call. If a sample is
   verified, the value is the index of the first verified sample, as in T.
2. **Repair** (z2/repair_tr.py), only for pairs whose 8 samples contain no verified one:
   - a best-first local search seeded with the 8 programs;
   - priority: training worlds exact (descending), then wrong answer atoms, then edit depth, then insertion order;
   - a program that does not translate is a seed at the lowest priority. This fixes the defect named in RESEARCH §2;
   - expansion: the one-edit neighbourhood of z2/explore_teacher_repair.py: delete a literal or a clause, toggle ~, add an
     inequality, add a positive or negated literal over the clause's variables;
   - one counted evaluation = one distinct new program on the training worlds; verification on the verify domain and the stress
     worlds is uncounted;
   - **cap R = 600**, chosen on g8e: the two dev solves needed 195 and 590. The dev check of this draft at 16:28:48Z reproduces
     both at R = 600 (carpentry 195, pottery 590); the other 5 reach the cap unsolved, 12–17 s each.
   - Value: 8 + repair evaluations if solved.
3. **Binder:** otherwise binder-G2 unchanged. Its TB run of PREREG_Z2_HY is reused, not rerun: binder_g2.py is deterministic per
   (task, seed), and the LFF shadow reproduced 101 of 101 g8e runs exactly.
   - Value: 8 + repair evaluations + binder evals if solved and below CENSOR; otherwise CENSOR.
4. **G:** gp2 U as in PREREG_Z2_HY.

## 4. Measures, tests, decision (z2/score_z2tr.py)

- **Task value:** the median over seeds 0–9. A missing file counts as CENSOR and is listed.
- **Z2:** TR median < G median. **Met iff ≥ 35.**
- **H-TR:** scipy wilcoxon(TR, TH, alternative="less", zero_method="wilcox") over the 40 task medians, α 0.05. TH's medians are
  read from score_z2hy.py's output. Failing it is not equivalence.
- **Descriptive:**
  - repair pairs, repair solves and repair evaluations;
  - the tasks where TR's median differs from TH's;
  - repair CPU seconds beside the teacher's wall time (BUSTLE accounting).
- **Decision:**
  - Z2 met: to the user as the first Z2 success, with the cost caveat.
  - Missed: the result goes to the user with the D1/D2 question unchanged. Nothing further starts on its own.

## 5. Order and compute

1. Freeze this prereg (user decision) before score_z2hy.py.
2. After night 2 (all 400 pairs): TH/TF as registered, and TR's repair runs.
   - Placement: ≤ 4 workers in total, nice 19, OMP 1, MemoryMax 4G.
   - Schätzung from the dev check: at most about 20 s per repair pair.
3. Then score_z2hy.py and score_z2tr.py.

**Scorer smoke** (coordinator's condition, 2026-12-03; no real data):
- z2/smoke_score_z2tr.py (sha256 95bf7ade972f7150029314d0946bc745d2ba34917927962b434a6185fe3df868) builds 5 synthetic tasks × 10
  seeds and runs z2/score_z2tr.py (3c9d32db08cc331cc975e36f89004b3628ec50526b0d735ce6c519ef570ddeed) on two cases.
- **Interpreter:** the system python3 (3.14.4, scipy 1.16.3), which can run score_z2hy.py and score_z2tr.py. The task files import
  only the standard library.
- **Case A (control vs control):** TH = TR's own medians. Result: 0 differences (tie 5), statistic None, holds False.
- **Case B (known differences):** fewer 1 / tie 2 / more 2, Wilcoxon statistic 3.0, p 0.625, holds False.
- **Both cases:**
  - Z2 count 2 (met False);
  - repair pairs 30, solves 10, evaluations 13,000;
  - 10 missing teacher pairs listed;
  - every expected value checked: PASS.
- Run twice at 16:31Z, in fresh directories, exit 0 both times. Outputs identical, sha256
  d8d4e254dc36b125f245849a4e159b3422de8380c42e10d5b7620a58f869425e.

## 6. Files to freeze (draft shas, will change if the draft changes)

- z2/repair_tr.py
- z2/explore_teacher_repair.py (imported: edits, score, verified)
- z2/score_z2tr.py and its smoke z2/smoke_score_z2tr.py
- the dependencies already frozen in PREREG_Z2_HY_files.sha256

## 7. Limits

- R and the edit grammar were chosen on 7 development tasks and one seed; R = 600 just covers the slower dev solve (590).
- The repair is a local search. It cannot supply a missing concept (RESEARCH §2: scaffold_stability, translation_pivot).
- Reusing the TB runs assumes binder-G2 is deterministic per pair. The 101/101 reproduction on g8e supports that; it is not a
  proof for g8h.
