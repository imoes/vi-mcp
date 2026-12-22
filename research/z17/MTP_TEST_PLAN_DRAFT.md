# Z17: per-request MTP on/off test — plan draft (NOT frozen)

**Closed without a test (2026-12-14, date -u 10:44:20Z).** The user decided "7a": no MTP test now, neither per request (not
executable, section 1) nor at server level. The Monday window was released on 2026-12-13. The non-reproduction stays described,
not explained (RUN_RECORD "Repeat comparison"). This draft was never frozen and nothing of it ran.

Original status: draft for the coordinator's check, written 2026-12-13 (date -u 16:11:35Z). Window booked: Monday 2026-12-14, 16:00–17:30Z.

## 1 The per-request field, read from the server's source

The auxiliary server reports `build_info` `b12977-1579b0254` (`abc_A/meta_start.json`). That is llama.cpp commit
1579b02545274244eb159d204218d8dfab37baf0 (2026-12-04T07:17:21Z, "llama.cpp : bump version to 1.1.1", GitHub API). In that commit:

- `tools/server/server-schema.cpp` lines 200–239 (sha256 a142e3ee…): every per-request speculative field — `speculative.n_max`,
  `speculative.n_min`, `speculative.p_min`, `speculative.type`, `speculative.ngram_*` — sits inside `#if 0` with the comment
  "to keep things simple, we disable speculative parameter adjustments for now". None of them is parsed from a request.
- `tools/server/server-context.cpp` (sha256 c4e8de2e…): whether a slot drafts is `can_speculate()` = `!!spec` (line 591), the
  server-level speculative context. The draft length is `get_n_draft_max()` (lines 609–627), bounded only by the context size and the
  remaining tokens of the request. Lines 3858–3908 start a draft for every generating slot when `spec` exists and that bound is > 0.
- `task_params.speculative` is copied from the server defaults (`server-schema.cpp:496`) and only reported (`server-task.cpp:81,140`).

**Consequence: on this build no request field switches drafting off.** The only request-side lever is the token budget
(`n_predict` ≤ 1 gives `get_n_draft_max()` ≤ 0), and that is forbidden here (no token caps) and would cut every reply.
Assumption, named: the running binary is upstream 1579b0254 without local patches; the build string is the only evidence.

## 2 Decision table (filled by the source reading, before any request)

| Case | Seen | Decision |
|---|---|---|
| A request field exists and the off arm shows draft_n = 0 in every reply | — | run the test as planned |
| No request field exists on the running build | **yes (section 1)** | the per-request test is **not executable**; the Monday slot is released |
| A field is sent but replies still show draft_n > 0 | not tried | would mean the field is ignored; same decision as the row above |

## 3 What would answer the question instead (each needs the user, not decided here)

- A server-level off arm: the auxiliary server started with `--spec-type none` for the window, then restored. That is a server-level
  change and stays the user's decision.
- No test: the MTP hypothesis stays untested. The repeat comparison of 13.12. (RUN_RECORD, "Repeat comparison") already shows that
  the servers do not reproduce themselves at temperature 0 with drafting on, so an off arm would also need repeats within each arm.

## 4 If a server-level test is ever approved (sketch, to be frozen separately)

- Inputs: the 50 s0 inputs of d001–d050 (from `abc_A/results.jsonl`), temperature 0, thinking off, no token cap.
- Arms: drafting on (as now) and off; within each arm two repeats.
- Measures: byte identity of replies between repeats within each arm; draft counts per reply (`timings` draft_n,
  draft_n_accepted) to prove each arm's state.
- Decision: off-arm repeats identical and on-arm repeats not → drafting explains the non-reproduction; both arms not identical →
  drafting is not the (only) cause; off arm shows draft_n > 0 → not interpretable.
- Pins at start and end: /props (build_info, model_path, media_marker), /slots (speculative types), model file sha256 if readable.
