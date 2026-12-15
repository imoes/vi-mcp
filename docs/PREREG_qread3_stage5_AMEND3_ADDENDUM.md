# qread3 stage 5, Amendment 3 addendum: the control Tn in the reader steps (code only; FROZEN)

**FROZEN 2026-12-14 (time in the freeze commit, from `date -u`).** Pins: `PREREG_qread3_stage5_AMEND3_ADDENDUM.sha256`.
- The draft is a7c9985f (sha256 `ead57df3…`).
- The coordinator accepted it unchanged, and checked that its four files match their shas, that it touches no frozen file, and that the
  Amendment 3 pins still pass 5 of 5.
- It is frozen before the first reader call of any arm: dev or W5, B0 and B1 included (Amendment 3, § 5).

**What it is.** The code that Amendment 3 § 5 and § 6 announce, and nothing more. It adds no rule; every definition below is Amendment 3's.
No frozen file is changed: `run_s5.py`, `score_s5.py`, `s5_common.py` and the rest are imported unchanged.

## `qread3s5/control_s5.py`

| Entry | What it does |
|---|---|
| `choose` | `score_s5.py choose`, unchanged, over the eleven runs Tq44–48, Tw44–46 and Tn44–46. It gives the epoch per run on the dev set, and "collapsed" against B1. |
| `run` | `run_s5.py`, unchanged, with its W5 guard over the eleven runs. No reader of any arm, B0 and B1 included, reads a W5 sentence before `CHOICE.json` names an adapter for all eleven. **From Amendment 3 on, every reader call of stage 5 goes through this entry.** The frozen runner alone refuses an eleven-run choice, so a call that bypasses this entry cannot read W5. |
| `score` | `score_s5.py score`'s ten arguments and `KIT_TN_TRAIN`. Its three steps are below. |

**The `score` entry:**
1. **The frozen score.** It runs `score_s5.score` unchanged on the eight deciding runs. Two things follow from that:
   - E1 keeps Holm over the eight;
   - E2, the decision table and the mechanism falsifier are unchanged.

   The leak rule reads the training rows of all three kits.
2. **The control.**
   - **Tn scored like every run:** E1 against B1 with Holm over Tn's three runs, E2 per run, and the dev choice.
   - **The comparison of record**, per seed s in 44–46: Tq_s against Tn_s on the deciding W5 sentences with two or three facts. It counts
     the exact sentences and uses exact McNemar, two-sided, with Holm over the three seeds.
   - **F-join and F-pattern**, with exactly Amendment 3's labels and thresholds:
     - F-pattern needs at least 40 sentences in each group;
     - its gap is at least 10 points in every seed, computed with exact fractions.
   - Everything is computed under both readings, on each deciding set. A label that the strict reading reverses is named.
3. **The verdict:** the frozen verdict lines, then `joiner: <F-join>; pattern: <F-pattern>`. If a Tn run is not in the manifest or in
   the choice, the control is "missing" and both labels are "cannot be decided".

## Tests: `qread3s5/test_control_s5.py`, 33 checks (it reuses `test_s5.py`'s helpers unchanged)

- **F-join:** all three labels and both "not shown" cases.
- **F-pattern:**
  - exactly 10 points in every seed gives "joiner pattern";
  - one seed at 8 points gives "no pattern shown";
  - a group under 40 gives "cannot be decided".
- **One-fact sentences** are not compared.
- **McNemar with Holm.**
- **Runs that answer different sentences** are refused.
- **`choose` over eleven runs**, with the frozen eight restored afterwards.
- **The runner's guard** (mock server):
  - B0 and B1 W5 calls, and a Tn adapter, are refused while a Tn run has no chosen adapter;
  - the frozen runner alone refuses an eleven-run choice;
  - Tn46 reads W5 once all eleven are chosen.
- **The score end to end, on stand-in W5 texts.** Half of them carry ", and ".
  - A sentence found only in Tn's kit excludes its world (239 of 240), and the leaked world is reported as a second set.
  - The frozen E1 stays over the eight runs.
  - The frozen rows are unchanged.
  - Scenario A: Tn drops facts only at the seam. Result: "joiner helps" and "joiner pattern".
  - Scenario B: Tn is as good as Tq. Result: "falsified (joiner)" and "no pattern shown".
  - Scenario C: Tn is not answered. Result: "missing", while the frozen part is still scored.
  - The output is deterministic, and the usage error exits 2.

**Run:** `bash qread3s5/run_tests_control.sh` from `research/philosophy/`, 2026-12-14 11:03:59Z–11:06:14Z (`date -u`), exit 0, "ALL 33 PASSED". The
output, `<DATA>/qread3s5/join/tc.out`, is byte-identical to a first run at 11:01:34Z–11:03:49Z.

| File | sha256 |
|---|---|
| `qread3s5/control_s5.py` | `b94287bc91102a0b211064cd394c0f83a59daa965c31439c5aee38a641d6587a` |
| `qread3s5/test_control_s5.py` | `b6552779a494ec269e2a658bf9bb6293421e58f9f7b27062a1546c3503e2ca2f` |
| `qread3s5/run_tests_control.sh` | `a60f1191053d9b1a8f428abad3e4cb9954ad21af8cbedd8226bcadc9a7f3a325` |
| `<DATA>/qread3s5/join/tc.out` | `d4ec0644a8993b7e667181c2f054be011ea44c5dd80d2f16105a68bd97226ec2` |
