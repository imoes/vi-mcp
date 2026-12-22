# PREREG Z2-U (DRAFT, not frozen): two teachers' samples interleaved, then binder-G2, on a new blind set g8i

**Correction (2026-12-04, after 09:05Z), in place because this is a draft:** the first teacher was called "27B"; it is the 177B model Qwen3.8-Flash-Next served under an alias named 27B (11 occurrences replaced by 177B). docs/CORRECTION_Z2_TEACHER_SIZE.md.

**Status:** DRAFT. No task set, teacher call, gp2 run or binder run before the coordinating session has checked this text and the
freeze commit adds docs/PREREG_Z2_U.sha256. Written 2026-12-04 by strand 72.

**Decision:** user, 2026-12-04, "research and keep trying"; relayed by the coordinating session and received at 07:55:22Z
(date -u). Rationale and sources: docs/RESEARCH_Z2_2026-12-04b.md. That note is post hoc on g8h: it chooses the arm, and this
prereg tests it on new tasks.

## 1. Questions

- **Z2 (primary, counted):** does U16+B have fewer evaluations than gp2 U on ≥ 35 of the 40 g8i tasks (task medians over seeds
  0–9)?
- **H-U (secondary):** U16+B < T35+B on task medians: scipy wilcoxon(alternative="less", zero_method="wilcox") over the 40 tasks,
  α 0.05.
  - This tests the mechanism: the second model adds solved seeds and earlier hits.
  - Failing it is not equivalence.
- **Prediction** (Hypothese, stated before any g8i data):
  - The U16+B count is about 34. On g8h's common seeds the point value was 35, the bootstrap median 34 and P(≥ 35) about 0.37.
  - Z2 is therefore more likely missed than met.
  - U16+B − T35+B is about +5 to +8 tasks (g8h common seeds: +8).
  - H-U holds.
- **What would show the reasoning wrong** (falsifiers, pre-stated):
  1. U16+B − T35+B ≤ 2 tasks. Then the union advantage on g8h was a property of that set.
  2. The 177B verifies at sample 1 on fewer than half of the kind-a pairs. On g8h it did so on 55 of 67 complete kind-a pairs
     (82 %), against the 35B's 36 of 70 on seeds 0–6 (51 %). That was the source of the cheap-task wins.
  3. The union solves no task on which each model alone solves fewer than 5 seeds. This is magazine_missed_issues' pattern on g8h;
     its absence would make the "complementary seeds" mechanism unsupported.

## 2. Tasks: g8i, a new blind set

- **Author:** an independent agent with g8h's brief (sha256 b07c0f8b…), changed in three places only:
  - the set name;
  - the output directory;
  - g8h's 40 domain areas added to the forbidden list.
- **Kinds** a/b/c = 10/15/15, with the same check.py assertions as g8h.
- **Sanitised copy and blindness** as for g8h (PREREG_Z2_HY §2). Strand 72 sees only the author's reply (shas, check line, kind
  counts) and the file list before the freeze of the job lists. Scripts read the set; nobody reads it by hand.
- **Named limit:** the ceiling depends on the draw. g8e had 7 tasks solved by no method, and g8h had 4. With 6 or more on g8i, 35
  is impossible for any arm. The score reports that count, and W1 as a descriptive line (RESEARCH_Z2_2026-12-03 §1).

## 3. Arms (per task × seeds 0–9, 400 pairs; CENSOR 15,100)

| arm | what | evaluations |
|---|---|---|
| T27 rows | z2/teacher_z2.py unchanged, 177B endpoint: T1's arm-N prompt, thinking off, temperature 0.7, top_k 40, sampling seed 100000·s + 1000·j + 7, up to K = 8 samples, stopped at the first verified | — (input) |
| T35 rows | the same script, the same settings and seeds, 35B endpoint | — (input) |
| **U16+B** (primary) | the interleaved order 177B#1, 35B#1, 177B#2, 35B#2, … (16 calls). Its value is the first verified position: min(2·j27 − 1, 2·j35), with j the model's 1-based first verified index. If neither verifies: 16 + binder-G2 evals. | as stated; CENSOR if the binder fails or the total is ≥ CENSOR |
| T35+B | 35B first verified index, else 8 + binder-G2 evals (= Z2_HY's TB) | descriptive, and H-U |
| T27+B | the same with the 177B rows | descriptive |
| U8+B | 177B#1, 35B#1, … 4 + 4 samples, else 8 + binder-G2 evals | descriptive |
| G | gp2 U: the frozen gp2_arms_d1.py, policy U, budget 15,000; value score_portfolio.gval | — |

- **The U arms are computed exactly from the two models' rows.** Each sample is an independent call with a fixed seed, and no call
  sees another's output. So the order of calls changes no output, and the two endpoints may run in parallel.
- **Each model stops at its own first verified sample.** That gives the exact first index for both models. The 35B also runs on
  pairs the 177B already solved: H-U and T35+B need it. This descriptive cost is beside the measure.
- **Counting:** each teacher sample counts as one evaluation, its training check. The verification over the verify domain and
  stress worlds is uncounted, as for the engines (PREREG_Z2_HY §3). Teacher inference cost is reported beside the measure (BUSTLE
  §3).
- **A failed request** (HTTP error or proxy cut) is written as a request_failed row and counts as a sample that did not verify.
  There is no retry. This is the rule the 35B run met on g8h (8 rows, RESULT_Z2_HY §4).
- **Binder-G2** (binder_g/binder_g2.py, de646b44, unchanged) runs on all 400 pairs, as g8h's ceiling run did. The scorer uses it only
  where an arm falls back.

## 4. Operating rules

- **Model time:** only in windows the coordinating session assigns. Not 2026-12-04 17:00Z–2026-12-05 07:00Z: B12 holds the 177B
  and Z13-4 L the 35B then.
- 1 request in flight per endpoint. Before every request, /slots must show no other slot processing; the wait and the
  unreadable-means-busy rule are as in PREREG_Z2_HY §4.
- **Plumbing gate** per model, as in PREREG_Z2_HY amendment 2: after the first 10 requests, at least 9 must have a parseable
  program; otherwise that model's run stops and is reported.
- The model identity (from /v1/models) is logged at every start. A change of model during the run is a named deviation.
- Rows are written at once; a rerun resumes. The endpoint URLs stay in the local notes and are never committed.
- **CPU:** gp2 and binder runs use g8h's runners (z2/run_gp2_g8h.sh, z2/run_binder_z2.sh) with the set path as an argument.
  Limits: at most 4 workers, nice 19, OMP 1, MemoryMax 4G, 3600 s wall for the binder with one retry; a gp2 job killed by memory
  twice is CENSOR. The host placement is fixed by an addendum before the first job.

## 5. Measures, test and decision (z2/score_z2u.py, to be written and smoked on g8h's files before the freeze)

- **Task value:** the median over seeds 0–9. A missing result counts as CENSOR and is listed.
- **Z2:** the number of tasks with U16+B median < G median. **Met iff ≥ 35.**
- **H-U:** as in §1.
- **Descriptive:**
  - the Z2 counts of T35+B, T27+B and U8+B;
  - the tasks no method solves (G, both teachers, binder-G2);
  - W1 (that count outside the denominator);
  - solved seeds per arm;
  - each model's verified pairs and first-sample hit rate by kind;
  - the falsifier numbers of §1;
  - teacher latency and tokens per model.
- **Smoke before the freeze:** the scorer run on g8h's existing files must give T35+B = 28 (RESULT_Z2_HY's TB). On g8h's common
  seeds its U16+B must equal explore_z2_union.py's 35.
- **Decision:**
  - **Met:** to the user as the first Z2 success, with the cost caveat (two models; teacher inference outside the measure).
  - **Missed:** to the user with the counts above. Nothing further starts on its own.

## 6. Compute (Schätzung from g8h's measured numbers)

- **Teacher calls:** to each model's first verified sample, 400 × 3.86 (177B) + 400 × 5.07 (35B) ≈ 1,540 + 2,030 calls. These are
  g8h's means on the common seeds.
  - At g8h's mean latencies (177B 11.08 s, 35B 9.79 s per call) that is about 4.7 h on the 177B and 5.5 h on the 35B, in parallel.
- **gp2 U:** about 22 CPU-h (g8f measured 22.0 CPU-h for 390 runs).
- **Binder-G2:** about 6.3 CPU-h.
- **Authoring g8i:** one agent run, as for g8h.

## 7. Files to freeze (after the coordinating session's check)

- **Code:** z2/teacher_z2.py and its frozen dependencies (unchanged from PREREG_Z2_HY_files.sha256); z2/score_z2u.py (new); the
  g8i sanitised copy; the gp2 and binder job lists (400 each, random.Random(8) shuffle as in g8f).
- **Research script:** z2/explore_z2_union.py (sha256 cfe1a3ce…), as the source of the prediction.
