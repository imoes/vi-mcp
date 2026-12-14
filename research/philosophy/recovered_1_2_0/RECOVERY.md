# Recovery of the kollektiv 1.2.0 judge-trace code (02.12.2026)

**Why.** Candidate C6 (counterfactual Facts blocks with a masked prefix) needs the judge answer of kit35 stage B for *changed* facts,
in exactly the training format: Count / Totals / Value check / Duty check (with the h7 lines) / verdict. The code that wrote it lived
in the scratchpad of the old coordinator session d42f00b9 and was wiped by a host reboot (24.11.2026, see `../kit35/RECOVERY.md`).

**How.** The code was recovered read-only from that session's transcript, on the coordinator's instruction of 02.12.2026.
- **Transcript snapshot:** copied at 2026-12-02 12:21 UTC, sha256 `761df15c1d1d816db0f2ba1306a7599bbac7ef3f8fa33da07384e568eafa81cf`,
  523,683,312 bytes. Its subagent transcripts were scanned too.
- **Tools:** `tools/scan.py` lists every tool call that names a target file; `tools/extract.py` and `tools/result.py` write one
  call's input or tool result; `tools/heredoc_body.py` cuts a command's python heredoc.
- **The originals:** the recovered files and the tool commands are kept unchanged outside the repo
  (`~/Dev/data/recovery_1_2_0`, with `ORIGINAL_SHA256SUMS`).
- **The repo copies:** in these, only local paths are replaced (`/home/<user>`, `<old-session-scratchpad>`). No line that
  trace120 loads contains a path, and the acceptance test was run on the repo copies.

## What was recovered, and from which tool call

| Piece | Source (tool call, UTC) | Later changes found |
|---|---|---|
| `value_trace.py` (value check) | Write `toolu_01YA8v9yb5BCiNzSo4kEcW6b`, 2026-11-16T16:33:17.989Z | none (every Write, Edit and Bash naming it was checked) |
| `duty_trace.py` (duty check) | Write `toolu_01JhpJLW8dd4eHjzXKjjo26E`, 2026-11-16T12:34:55Z | none |
| `count_trace` (Count / Totals), `build_kit8.py` lines 60–85 | tool result of `toolu_011DovJEAnGWPBmxPaVe8Xqj` (`sed -n 60,86p build_kit8.py; cat value_trace.py`), 2026-11-18T12:18:23.761Z → `tool_result_kit8_60_86.txt` | build_kit8.py was created before this transcript, so only these printed lines exist |
| `statements` + `add_line` (statement line) | Write `toolu_011Gkg1vCTg7ykw9kMtBy3u9` of `build_kit28.py`, 2026-11-17T09:07:15Z → `build_kit28_record.py` | none |
| `statements_line` (copy form) + `full_trace` (h7) | `build_kit31.py`: Write `toolu_01B5Nk1hU46KRrnWnM6ScnuF` (2026-11-18T07:31:33.863Z), then the python patches of `toolu_013vMfU8EXX5ncZgg8HyyR52` (07:31:54Z), `toolu_01Parvkkm2cijJB7SY58sBRM` (07:32:34Z), `toolu_01SiFViXnbsYsaZuPaDxMgqg` (10:38:44Z, h7) and `toolu_01L3r1Cir3KLLVbkX6treKbw` (10:39:02Z), replayed in this order. Each patch's own asserts passed → `build_kit31_replayed_record.py` | the other commands naming build_kit31.py only ran or read it |
| derived-atom cap lifted (`notation.MAX_SHOWN = 10**6`) | patch `toolu_01TvCs8UGQUXJN9WWJYb6kS8` to `build_kit30.py`, 2026-11-17T20:51:51.630Z: "For building data the cap is lifted here only" | — |
| composition (reading + count + value + duty + verdict) | `build_kit20.py` Write `toolu_0157em2NqWEoigTQTRiF5v1b` (lines 43–60), with the kit22 patch `toolu_01A4iZdqv2mo8TEN7KJZ7SpW` (value check between count and duty) | written out in `trace120.py` |
| solver, `speak` and kollektiv 1.2.0 | `clingo_object` of vi-mcp **v0.66.0** (`git archive v0.66.0 clingo_object`); its `philosophy_kollektiv.py` has sha256 e5e6a546…, the same as the seed file of every kit since | — |

**Reconstructed, not recovered (named):**
- the regexes `LINE` and `SOURCE` that `build_kit8.py` defined above line 60;
- the glue in `trace120.py`;
- in `accept_test.py`, the reading of an empty Facts block (`"Facts:\n"`) and the composition for the 213 messung rows (reading +
  spoken verdict, no trace).

## Acceptance test (the coordinator's rule: every judge row byte for byte, one miss = not used)

- **Command:** `accept_test.py <dir with v0.66.0 clingo_object> logic.train.jsonl`, where logic.train is kit35 stage B, sha256
  863f69708e255f98….
- **Result** (`accept_result.json`): **1,726 of 1,726 judge rows reproduced byte for byte. PASS.**
  - kollektiv: 1,513 of 1,513;
  - messung system text: 213 of 213.
  - Two runs gave the same output.

**The way there** (all on the same rows, kept so the result is not taken for luck):
1. Today's `clingo_object` gave 1,391 of 1,513 kollektiv rows. The current `speak` orders statements s1, s2, …, s10, while the kit
   order is s1, s10, s2.
2. v0.66.0's `clingo_object` gave 1,453 of 1,513. The 60 misses were all worlds of 7–10 statements, where the solver's result keeps
   only 200 derived atoms, so value and duty checks saw half the world.
3. With the recovered cap lift: 1,513 of 1,513.
4. The messung rows: 209 of 213 at first. The 4 misses had an empty Facts block, which the test cut wrongly. With `reading_of`:
   213 of 213.

**Use.**
- C6 rows are written with `trace120.build(ph, pt)` on v0.66.0's `clingo_object`, with the cap lifted, exactly as tested here.
- They are written only after the masked-prefix change in training_runtime has been reviewed.
