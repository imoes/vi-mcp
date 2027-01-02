# Z2 closing measurement: task sets, recount code and score file

What this directory holds, so that a reader can check the verdict of goal Z2 and the structure overlap in
[docs/RESULT_Z2_L3_FRESH.md](../../../docs/RESULT_Z2_L3_FRESH.md) (DIVISION_OF_LABOUR_PAPER §2.16). The result file and every other
Z2 document and script in this repository are byte copies from branch sr-z2-w2n-hard at commit 6c8365eb.

## The three task sets: spent, not usable as blind sets any more

| File | Set | sha256 |
|---|---|---|
| tasks/blind_z2f_tasks.py | blind_z2f, the fresh set of the closing measurement (40 tasks) | b7a82bb021842c81f2b67b0327fb61d28d087baa7c6080cacc2a3ad2089a7969 |
| tasks/blind_z2b_tasks.py | blind_z2b, the stage 2 set (40 tasks) | 1c01a047e3c0453bf2205c802ceaa98203e3aed9a1abfba2c8c3f9b4ef7a1352 |
| tasks/blind_z2h_tasks.py | blind_z2h, the hard-stratum set (60 tasks) | c4b471f73b320bc96a24e93782169eb46d1da92d8c6bda96e566057b1781523c |

- Each file was renamed by its set; the content is byte-identical to the file the runs used (the hashes above are the ones named in
  RESULT_Z2_L3_FRESH §4 and §5).
- **All three sets are spent.** Their reference programs are public now, so none of them can serve as a blind set again.
- They hold only synthetic tasks written by an author agent. The files are Python and are imported by the scripts; load them only
  as you would any code from this repository.
- The structure overlap of RESULT_Z2_L3_FRESH §4 runs from the repository root, with `T=research/symbolic_regression/z2_close/tasks`:
  `python research/symbolic_regression/z2_structure_overlap.py $T/blind_z2f_tasks.py $T/blind_z2b_tasks.py $T/blind_z2h_tasks.py --controls`.
  Rerun on 2027-01-02: 6 of 40 tasks equal to an old one, 40 distinct
  structures, controls 40 of 40 and 60 of 60 self-match, 40 of 40 renamed copies matched, 0 of 40 dropped-literal copies matched.
  The task names inside blind_z2f_tasks.py carry the prefix `z2b`; that is the author's naming, the set is blind_z2f.

## The score file

- results/l3_fresh.json, sha256 3105d9709971aad80406aead6760839efa736eb8054ed60c927ad2c009d2d103: the output of the one scoring run
  (w2n_l3_fresh_score.py over the frozen w2n_score.py, 2027-01-02T05:30:09Z), byte copy.
- **The raw run directories stay local** (result files of the binder arms and of gp2 U, exits, starts). They are not published;
  RESULT_Z2_L3_FRESH §9 names the hashes of the score files and logs.

## The coordinating session's recount code

- recount/recount.py, sha256 ddbf785abc9b9ac6e2a51253df310ec0a76de6d7928dee3314ed48f550c9fd80: byte copy of the recount named in
  RESULT_Z2_L3_FRESH §1. It does not import the project's scorer. Usage: `recount.py RUN GP2_RUNS SET REPORT_JSON|-`; it needs the raw
  run directories, which are not published.
- recount/semantic_check.py, sha256 276d9e144a52e9a5cd94b08944f4370a1ce38cf14b0507faec56748e2816e949: the semantic check of
  RESULT_Z2_L3_FRESH §4 ("semantic.py"). The executed file had sha256 c701b0f5…; this copy differs only in that the data directory
  became its first argument instead of a fixed local path. The coordinating session reran it and got identical output. It also needs
  the raw run directories.

## The copied tests

research/symbolic_regression/binder_g/test_binder_g2_w2n_l3.py, test_w2n_l3_fresh.py and test_w2n_l3_fresh_score.py are scripts, not
pytest files.
- test_binder_g2_w2n_l3.py needs clingo and finds clingo_object through PYTHONPATH, so run it without `-I`, from the repository root:
  `PYTHONPATH=<repository root> python3 research/symbolic_regression/binder_g/test_binder_g2_w2n_l3.py` (optional `--timing`; it
  takes no SCRATCH_DIR). Rerun on 2027-01-02: ALL PASS.
- test_w2n_l3_fresh.py and test_w2n_l3_fresh_score.py: `python3 -I FILE SCRATCH_DIR`, where SCRATCH_DIR must not exist. Rerun on
  2027-01-02: 19 of 19 and 12 of 12.

## gp2_arms_d1.py

- The gp2 U arm ran the frozen G8d-1 file gp2_arms_d1.py with sha256 76ac5a72… (recorded in d1.sha256 and in all 399 gp2 result
  files). Its line 20 holds a local path, so that file is not published.
- research/symbolic_regression/g8d/gp2_arms_d1.py here is the path-free copy from the examiner artifact, sha256
  a41245765523f3503b89fc9b20c45ea16ff0593e776288ed696528fed3dd8084. The coordinating session compared the two: only line 20 differs.
- w2n_fix_gp2.py and d1.sha256 refer to 76ac5a72…. A rerun from the repository therefore needs its own hash file for a4124576….

## Cited, but only on the branch

These files are cited by the Z2 documents here and exist on branch sr-z2-w2n-hard (commit 6c8365eb) but are not in this repository:
CORRECTION_Z2_TEACHER_SIZE, NOTE_Z2_W2N_STAGE2_SKIPS, P3_ROUND10_Z2_W2N, PLAN_Z3, PREREG_SYMLIB_W_draft, PRESTATED_HN_PRECHECK,
PRESTATED_LDEV_EXPANSION_CHECK, PRESTATED_W_FOLLOWUP, RESULT_SYMLIB_LDEV, RESULT_Z2_W2N_STAGE1, Z2_CLOSED, Z2_SOLVER_TIMEOUT_AUDIT,
Z2_W2N_STAGE1_GATE, Z2_W2N_WINDOW_M1_DIAGNOSTIC (all under docs/ there).
PREREG_Z2_W2N_draft and PREREG_Z2_W2N_HARD_draft are cited but are in no current tree.
