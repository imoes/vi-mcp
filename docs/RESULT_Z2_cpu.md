# Z2-HY CPU arms on g8h: gp2 U (arm G) and the binder part of TB, raw counts

**Status:** counts of completed runs, no decision. Z2 and H-HY (PREREG_Z2_HY, frozen on branch sr-binder at commit 4b82cb1e) need
the teacher arms T, TH and TF, which have not run. Written 2026-12-02 (date -u 11:41:51Z) by strand 72. The coordinator first counted
these runs on 01.12. This file re-counts them from copies of the raw files and commits the evidence.

## 1. Source and copies

- **Where they ran:** both arms ran on 2026-12-01 on the CPU of the RTX 3070 host, the same machine as the g8h teacher.
  - gp2 U used z2/run_gp2_g8h.sh: nice 19, MemoryMax 4G.
  - TB's binder used z2/run_binder_z2.sh: MemoryMax 4G, nice 19, OMP 1, 3,600 s wall, one retry.
- **Runner logs** (copied byte for byte into research/symbolic_regression/z2_cpu/):

  | file | sha256 | lines |
  |---|---|---|
  | gp2U_exits.txt | f9ad619eb051905cc90cf4e355d490327c92e791140eba9e8bcfaf523e8239cb | 405: 398 exit 0, 4 exit 137, 3 "WORKER DONE" |
  | TB_exits.txt | c8c67793b709931ee6af015523d874acbe724cb79703fac338126881ecde2324 | 402: 399 exit 0, 2 exit 124, 1 "WORKER DONE" |

  - These hashes equal the coordinator's hashes of the host files, which were re-read on 02.12.
- **Raw result files:**
  - 398 gp2 U JSON and 399 TB JSON files, about 3.5 MB in total.
  - Not committed. Their sha256 list is RAW_RESULTS.sha256 (797 lines).
- **Index:** index_z2_cpu.py reads the raw files and writes runs_index.tsv (one row per run) and SUMMARY_Z2_cpu.json.
  - It was run twice, with identical output: runs_index.tsv ab64f16c…, SUMMARY_Z2_cpu.json ce64099f….

## 2. Counts

| arm | result files | solved | unsolved | censored (task, seed) | sum of run seconds |
|---|---|---|---|---|---|
| gp2 U (G) | 398 of 400 | 312 | 86 | bookbinding_leather s2, s8 | 14.85 h (seconds_total) |
| TB, binder-G2 part | 399 of 400 | 328 | 71 | standards_citations s2 | 6.59 h (seconds) |

- **Coverage:** both arms cover 40 tasks × seeds 0–9.
- **Unsolved per task, gp2 U:**
  - 10 of 10: dye_workshop_orders, grant_fundable, space_station_escape;
  - calibration_traceability 9;
  - 8 each: bookbinding_leather (of its 8 results), microscopy_induction, smart_home_inverters, standards_citations;
  - recruitment_interviews 6, matchmaking_pairs 5, accessibility_audit 2;
  - 1 each: hvac_filter_warnings, magazine_missed_issues.
- **Unsolved per task, TB binder:**
  - 10 of 10: consent_data_flows, dye_workshop_orders, grant_fundable, magazine_missed_issues, matchmaking_pairs,
    space_station_escape;
  - standards_citations 9 (of its 9 results);
  - scuba_dive_permission 2.
- **The numbers match the coordinator's first count:** 398 / 312 / 14.85 h and 399 / 328 / 6.59 h, with the same three censored
  cells.

## 3. Censoring (rules from PREREG_Z2_HY §3 and §5)

- **gp2:** "a job killed by memory twice is CENSOR".
  - bookbinding_leather seeds 2 and 8 each have two exit-137 lines (memory kill under MemoryMax 4G), then no result file.
- **Binder:** 3,600 s wall and one retry.
  - standards_citations seed 2 has try 1 and try 2, both exit 124 (wall timeout), and no result file.
- **Value:** a missing result counts as CENSOR = 15,100 evaluations (§5).
  - runs_index.tsv also gives unsolved runs the value 15,100, as binder_g/score_portfolio.gval does for gp2.

## 4. What these counts are not

- **TB's binder part is not TB.** The registered TB value is T's index of the first verified sample, or 8 + the binder's evaluations.
  T (the teacher) has not run, so no TB value is computed here.
- **No Z2 count, no H-HY test.** Both need TH, which needs the teacher's samples.
- **The hours are summed run times, not wall-clock.** gp2 U ran on 3 workers and TB on 1 or more, so the wall-clock time was
  shorter.

## 5. Files (research/symbolic_regression/z2_cpu/)

| file | sha256 |
|---|---|
| gp2U_exits.txt | f9ad619e… |
| TB_exits.txt | c8c67793… |
| RAW_RESULTS.sha256 | 09c8eca4… |
| index_z2_cpu.py | a26be87a… |
| runs_index.tsv | ab64f16c… |
| SUMMARY_Z2_cpu.json | ce64099f… |
