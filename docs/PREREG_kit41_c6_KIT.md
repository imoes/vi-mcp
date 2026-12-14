# kit41 C6: the built kit, the token audit, the runner and the scorer (follow-up note to PREREG_kit41_c6)

This note records what `PREREG_kit41_c6.md` (c7a5d9c6, 3b91fd97…) and its amendment 1 (93668215, 422ce69b…) said would be recorded
after the build. It changes no rule. Written on 03.12.2026, before any C6 training and before any C6 answer.

## Build (amendment 1)

- `build_c6.py` 962c6bfc… ran twice in separate processes at 10:58 UTC (date -u).
  - Both runs exit 0 with empty stderr, and their summaries are byte-identical.
  - `diff -r` of the two output trees shows no difference.
- Summary, as amended:

  | Field | Value |
  |---|---|
  | stage-B rows before | 5,372 |
  | kollektiv judge rows | 1,513 |
  | chosen | 756 |
  | counterfactual rows | **750** |
  | mutation kinds | flip:line 697, flip:source 29, drop:closed 18, drop:verified 5, drop:author 1 |
  | refused by trace120 | drop:author: rows 1282, 2141, 3689, 3902, 4231, 4318 |
  | stage-B rows after | **6,122** |

- **The kit is build 1 with `training_runtime.py` replaced** by `git show 6f2feb85:vi_mcp/training_runtime.py`. It differs from
  kit40's kit35 in exactly two files:

  | File | kit40 (control) | C6 |
  |---|---|---|
  | `split/logic.train.jsonl` | 863f6970… | **cd911d7a33c458266abf774000b6dcb196466a773582cb3662de48e7951c3e00** |
  | `training_runtime.py` | 34e18797… | **fa06b92804eb051a2ea442da10a2e0ee2bc528188d36753b77ba00ec0890e4fd** |

- Unchanged files:
  - `train.py` d5acfc3b…
  - `run.json` 6e5c2ae9…
  - `split/train.jsonl` da1da2af…
  - `BUILD31.json` b945547d…
  - `requirements-train.txt` 07acd08d…
  - `split/test.jsonl` f4c938d7…
  - `split/logic.test.jsonl` 9eeca37f…
- The kit's file list (9 files) has sha256 c42f3bdd… and checks OK. The kit holds no `__pycache__`.
- **Checks on the new stage-B file:**
  - its first 5,372 lines are byte-identical to the control's file;
  - its last 750 rows are all `judge_counterfactual`;
  - each of those has exactly one masked assistant turn: the last message, with non-empty string content, and a `masked_prefix` that
    is a proper prefix whose last line starts with "Statements:".

## Token audit (hard stop): PASS in all three checks

Run with `train.py --tokenizer-only --fp32`, Hugging Face offline, Qwen3-0.6B tokenizer. It ran in throwaway copies, so the kit
itself carries no report file. The control's reports are kit40's `preparation_sN_{sft,logic}.json`, identical for s44, s45 and s46.

| Check | dataset | rows | examples | target tokens | longest | rejected | masked turns | masked tokens |
|---|---|---|---|---|---|---|---|---|
| 1. C6 logic | cd911d7a… | 6,122 | 6,122 | 4,281,313 | 5,806 | {} | **750** | 323,046 |
| 2. C6 sft | da1da2af… | 11,264 | 11,264 | 886,949 | 1,529 | {} | 0 | 0 |
| control sft (kit40) | da1da2af… | 11,264 | 11,264 | 886,949 | 1,529 | {} | — | — |
| 3. control logic, reviewed runtime | 863f6970… | 5,372 | 5,372 | 3,469,691 | 5,806 | {} | 0 | 0 |
| control logic (kit40) | 863f6970… | 5,372 | 5,372 | 3,469,691 | 5,806 | {} | — | — |

- In all three checks: tokenizer sha256 bbe1e356…, chat template 41d5929b… and sequence limit 40,960, the same as the control's.
- Report shas: check 1 51348ae4…, check 2 72774473…, check 3 46437330….
- The coordinator recounted the build, the kit and all three audits with their own script on 03.12.2026: all confirmed.

## The dose, measured

| | control | C6 | difference |
|---|---|---|---|
| stage-B rows | 5,372 | 6,122 | +750 (+14.0 %) |
| logic optimizer steps (2 epochs, batch 1) | 10,744 | 12,244 (expected) | +1,500 (+14.0 %) |
| stage-B target tokens | 3,469,691 | 4,281,313 | **+811,622 (+23.4 %)** |

- The counterfactual rows carry about 1,082 target tokens each, against about 646 for an average original stage-B row. That is
  because their target is a whole Count … verdict trace.
- So the dose confound named at title level in the prereg is larger in trained tokens (+23.4 %) than in steps (+14 %).

## Runner: `research/philosophy/kit41/c6/run_kit41_c6.py` (c93b324d…)

- It checks that `run_kit40.py` next to it is 4ec1054e…, and runs nothing otherwise. It then replaces exactly three constants of the
  unchanged kit40 runner:
  - `KIT_FILES`: the C6 shas above;
  - `NAMES`: c6s44, c6s45, c6s46;
  - `KNOWN`: empty.
- Tested on 03.12.2026 with kit40's stand-in trainer (`KIT40_TEST_TRAIN`) and a fake `nvidia-smi`. The scorer host has no GPU.
  1. The C6 kit is accepted. preflight, sft and logic run with the kit40 recipe: `--fp32 --lora-rank 64 --epochs 2 --lr 2e-4
     --seed 44`, and `out_s44` is written.
  2. kit40's control kit is refused: `training_runtime.py` 34e18797 ≠ fa06b928, "nothing was run".
  3. A changed `run_kit40.py` is refused.
  4. An answer pass with a control name (`s44=…`) is refused.

## Scorer: `research/philosophy/kit41/c6/score_c6.py` (dc1df025…; first version d98b3de3…, e5d6d092)

- It implements the prereg's decision rules and amendment 1's descriptive H1 without drop:author. It uses `score_c4.judge`
  (17a19aa0…) and `score_k40` (4573f6cc…: `exact`, `arm2`, `mcnemar`, `holm`) unchanged.
- **Reading of the prereg's table.** The table's reading is given only for H1 "holds" and "does not hold". For "seed-dependent"
  and "not decided" the scorer prints "no pre-stated reading" beside the H1 label.
  - Correction, 03.12.2026: the first version (d98b3de3…, e5d6d092) read the "not holds" row for every result other than "holds".
  - The coordinator rejected that before any C6 answer existed. Reading "seed-dependent" or "not decided" as "the rows did not make
    the verdict follow the block" turns absence of evidence into a stronger negative claim than the test supports.
  - Only this line of the scorer changed, plus its docstring.
- **Smoke run, the control against itself** (C6 files = control files, seeds 44–46). The current version ran twice, with
  byte-identical output 19b08e77…. The first version gave 111ed552… twice, which the coordinator reproduced. The two outputs differ
  only in the reading, which is now "no pre-stated reading".
  - 0 discordant pairs in every test.
  - H1: "not decided" in each seed and overall.
  - No-harm: Holm p 1.0 and no harm on L or H.
  - Dose reading: "not applicable (no rise on mut)" in each seed. Reading: "no pre-stated reading" (H1 "not decided").
  - Missing answers: 0.
  - The control's own counts equal RESULTS_kit40_c4:
    - L-mut / H-mut follow: s44 33 / 32, s45 32 / 31, s46 26 / 27;
    - gold follow: 78 of 80 in each seed;
    - 64 mut items without drop:author.
- **Cross run** (output 9e41960b…), to exercise the non-zero path: s44's answers against s46's, as if they were C6 and control.
  - H1: 12 / 0 discordant, p = 0.00049, "holds".
  - Gold: 0 / 0, so the dose reading is "specific".
  - No-harm on H: 3 / 24, Holm p = 9.8e-5, harm. On L: 0 / 0.
  - This is a test of the code, not a result.

## Control inputs for scoring

These are copied into the data directory, with SHA256SUMS:
- C4 answers: s44 88106e6e…, s45 73b90a75…, s46 4aca2408… (RESULTS_kit40_c4, vi-ft-kits 4ca8b0e).
- kit40 full answers: s44 ef187344…, s45 df59aa5b…, s46 d9cd654a… (vi-ft-kits dc9e5404).
- The seed package `kollektiv120.py`: e5e6a546….

## Next

- The C6 TASK for the 3060 is written only after the coordinator has checked this note's shas and given the OK.
- The TASK:
  - ships the kit (9 files), `run_kit40.py`, `run_kit41_c6.py`, `phil_answers_k40.py`, `phil_answers_k38.py` and the two item files;
  - states the M seal;
  - keeps the order C6 → C7.
