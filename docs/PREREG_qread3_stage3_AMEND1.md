# qread3 stage 3 — amendment 1: no endless draw (before any text of this stage)

**Written 2026-12-12 between 12:48Z and the commit (date -u), before the real worlds were drawn, before any text was written and before any reader
call.** The coordinator asked for it at about 12:47Z, after reproducing the dry run independently (12:45–12:46Z: worlds c98b1ce6…, texts_T
857c83aa…, prompts 7ebe6828…, sentences 834 / 1,592 / 3,149).

**Only the code below changes.** Everything else in `PREREG_qread3_stage3.md` stays as frozen (be54a443): the question, the worlds, the texts,
the arms, the calls, the bars, the decisions and the run rules. `PREREG_qread3_stage3.sha256` stays as frozen. `PREREG_qread3_stage3_AMEND1.sha256`
pins this file and the three changed programs.

## The defect

The coordinator's first reproduction ran `make_worlds_s3.py` with `/usr/bin/python3 -I`: Python 3.14.4, which has no clingo. It ran at 100 % CPU
for more than 15 minutes, with no output.

The cause (checked 2026-12-12 ~12:45Z):
- `philosophy_train.verdict` raises `ModuleNotFoundError: No module named 'clingo'` with that interpreter.
- Stage 2's `s2_common.worlds` (frozen) catches every verdict exception, counts it as `verdict_failed` and draws again.
- Without clingo, no world is ever kept, so the loop never ends.

Nothing disappeared and no output was wrong: the run simply never finished. With clingo present, every output is unchanged.

## The change

| File | What changes |
|---|---|
| `make_worlds_s3.py` | imports clingo first; refused (exit 2) if it is missing |
| `s3_common.py` | `worlds()` hands stage 2's draw a counting wrapper of `philosophy_train` for that call only. It counts failed verdicts and refuses (exit 3) at `FAILED_CAP` = 1,000. `s2_common` itself is not edited, and `s2_common.PT` is restored afterwards. |
| `test_s3.py` | imports clingo first (exit 2); three new checks |

The three new checks:
1. A draw where every verdict fails is refused with exit 3.
2. `s2_common.PT` is restored after the draw.
3. `make_worlds_s3.py` refuses without clingo (clingo hidden from the same interpreter): exit 2, and it writes nothing.

**Stage 2's code and pins are untouched.** `PREREG_qread3_stage2.sha256` still passes.

The residual risk is a cause that makes some verdicts fail but not all. Such worlds are skipped and counted in `skipped.verdict_failed`, as in
stage 2. This is visible in the summary, and the dry runs had 0.

## Evidence that the outputs are unchanged

- `test_s3.py`: **60 checks, all passed** (57 before, plus the three above).
- **Third dry run** with the amended code, into a new scratch directory (2026-12-12 12:48:20Z): exit 0, worlds c98b1ce685ce72e3…, texts_T
  857c83aade5b7616…, prompts 7ebe6828600b5db5…. These are the same three sha256 as the first dry run and the coordinator's reproduction.

## Pins: old (frozen, be54a443) and new

| File | Old sha256 | New sha256 |
|---|---|---|
| `research/philosophy/qread3s3/s3_common.py` | 289918ca286ff45a221940b33286cfb423537e27264e97623eeaece9e93817b5 | 97e739b96c89cbf0f62a1f30cbc7ee0f54cf9d3224fd0f389aa11d43381960d7 |
| `research/philosophy/qread3s3/make_worlds_s3.py` | b3224c702d5b3ef5a614bf1318d60c0d155a2e3602a0c44b34989579906abf9e | 744404b34d90fda6e5476b0cd740d5b790a12972261457b3cd1863df9ffa1ff9 |
| `research/philosophy/qread3s3/test_s3.py` | e668871701ea5be6f0ab50e144f84c6bd087eb1609d58429a695f7a63e971dff | 414428b7c37ae8b84b61a1e84de0b54e8b6dd648e50784d206c036d2bee25637 |

From this amendment on, a check of the stage 3 code uses `PREREG_qread3_stage3.sha256` for every other file and `PREREG_qread3_stage3_AMEND1.sha256`
for these three.

## The interpreter (also in the run record)

- Every stage 3 program runs with `/usr/bin/python3.12 -B`, with the vi-mcp venv's `site-packages` on `PYTHONPATH` (clingo 5.8.3 there).
- **Never with `-I`:** it drops `PYTHONPATH`, and with it clingo.
- The system's default `python3` (3.14 here) has no clingo. Since this amendment, the programs refuse it at once instead of looping.
