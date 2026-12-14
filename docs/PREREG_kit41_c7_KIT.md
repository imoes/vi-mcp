# kit41 C7: the kit, the runner and the answer files (a record, not a rule change)

Written on 05.12.2026 (date -u 09:47Z), after C6 and C6R were scored and before the C7 TASK goes to the RTX 3060.
- The rules are those of `PREREG_kit41_c7.md`, frozen on 02.12.2026. This note changes none of them.
- No C7 adapter exists. No M answer exists, and nobody has read an M item.

## Kit `kit41-c7` (17 files, `SHA256SUMS` sha256 428f9db7cab70359bd1a27ecdd07975d931c8101adf4262ec134ac02e90d2420)

**`kit35_c7/`** is the local candidate kit that was recounted before the freeze. The coordinator's full build gave logic.train
270c40f4…, and `diff -rq` against the candidate showed no difference (PREREG_kit41_c7, "recount").

| File | sha256 | Note |
|---|---|---|
| `split/logic.train.jsonl` | 270c40f4… | C7's stage B (756 of 5,372 lines re-rendered) |
| `train.py`, `training_runtime.py`, `run.json` | d5acfc3b…, 34e18797…, 6e5c2ae9… | kit40's own |
| `split/train.jsonl`, `split/test.jsonl`, `split/logic.test.jsonl` | da1da2af…, f4c938d7…, 9eeca37f… | kit40's own |
| `BUILD31.json`, `requirements-train.txt` | b945547d…, 07acd08d… | kit40's own |

**Top level.**

| File | sha256 | Note |
|---|---|---|
| `run_kit40.py` | 4ec1054e… | unchanged |
| `run_kit41_c7.py` | ff06abce… | the wrapper (below) |
| `phil_answers_k40.py` | 25c7b29e… | unchanged; pinned in PREREG_kit41_c7.sha256 |
| `run.json` | 6e5c2ae9… | kit40's |
| `eval_c8_M.jsonl` | a68a04a9… | sealed family M; its sha was checked against the pin, and its content was not read |
| `eval_c8_T.jsonl` | baf289d2… | as pinned |
| `eval_kit40.jsonl` | 4dedd298… | for the runner's smoke test |
| `eval_kit40_f2f4h.jsonl` | 362c747b… | the 80 F2/F4 H items (below) |

`check_kit_clean.py` (acb1fa5f…) prints `KIT CLEAN: 17 files, no bytecode`.

## Runner wrapper

`research/philosophy/kit41/c7/run_kit41_c7.py` (ff06abce…) follows the pattern of C6's and C6R's wrappers:
- it checks `run_kit40.py` = 4ec1054e… and runs nothing otherwise;
- it replaces `KIT_FILES` (kit40's, with logic.train = 270c40f4…), `NAMES` (c7s44, c7s45, c7s46) and `KNOWN` ({}), and nothing else.

The prereg names the runner as kit40's `run_kit40.py train`. The wrapper is needed because that runner refuses any stage B other than
kit40's 863f6970….

**Test.** `test_run_kit41_c7.py` (29c91fa7…) runs on the C7 kit, with kit40's GPU-less stand-ins, under MemoryMax 6G. Result: **ALL OK**.
It checks:
- seeds 44 and 46 train with kit40's exact recipe in both stages;
- seed 43 is refused;
- another stage B is refused;
- a changed `run_kit40.py` is refused;
- the names s44, c6s44, r2s44 and run35 are refused, and c7s44 is accepted (reader answers and smoke);
- no bytecode is written.

## The F2/F4 H item file

PREREG_kit41_c7 answers the 80 kit40 F2 and F4 H items. `run_kit40.py answers` reads only the whole `eval_kit40.jsonl`, so the 80
items are written into their own file:
- `research/philosophy/kit41/c7/make_f2f4h.py` (76803250…) copies, byte for byte, the lines with `meta.subset == "H"` and
  `meta.family` in F2/F4. That is the same filter as `score_c7.py`, which reads `eval_kit40.jsonl` itself and pairs answers by id.
- Run twice: 80 of 320 items both times, outputs byte-identical, sha256 362c747b….

## Order in the TASK

- **Step 1: the controls' M answers.** The kit40 adapters s44–s46 already exist, so their M answers can be written first. The
  prereg requires only that they come from the same TASK as C7 and after the freeze. Both hold.
- **Step 2:** the three C7 seeds.
- **Step 3:** the C7 answers on M, T and F2/F4 H.

The overlap check of M against K1–K5 is the coordinator's (PREREG_kit41_c7). Its class is reported before any C7 score is read.

Where the control answers for the other sets come from:
- T: TASK-KIT41-C8 (`results/kit41-c8-3060`, answers_c8_T_s44/45/46);
- F2/F4 H: kit40's reader answers, pinned in PREREG_kit40_posthoc.
