# qread3 stage 1 — amendment 1: a new window (before any call)

**Written 2026-12-10T09:02Z (date -u), before any qread3 call.** Window 1 of `PREREG_qread3.md` (frozen ca9e6188) passed without a start
(`RECORD_qread3_window1.md`, 83953bd1): no call was made, so there was no attempt and no data. The user said "ja" to a new evening window on
2026-12-10, in this session (about 09:01Z), to the question whether the test should run in a new evening window.

**Only two things change. Everything else in `PREREG_qread3.md` stays as frozen:** the question, the calls, the order of the blocks, the grammar, the
measure, the readings, the run rules and the pins (`PREREG_qread3.sha256`).

## 1. The window (replaces the window paragraph in § Run)

Window: 2026-12-10T16:00:00Z to 2026-12-11T06:30:00Z. The start comes no earlier than 16:00:00Z, only on the coordinator's "go", and at the latest
at 00:30Z. The runner stops at 06:30Z (its UNTIL argument is 2026-12-11T06:30:00Z). The outputs go to the coordinator unread, with their sha256
and void attempts included. The coordinator recounts before the author scores or reads anything. If this window also passes without a start, the
same applies as for window 1: it is recorded, and a new window needs a new amendment and the user's yes.

## 2. The fault watch in detail (the coordinator's rule of 2026-12-09, set before any call)

The frozen text says that the author watches the draft sign from outside the runner. The coordinator fixed how, on 2026-12-09, before any call:

- `watch_draft.py` (in `research/philosophy/qread3/`, not a frozen program) sends one prose question every 10 minutes ("Explain in three sentences why the
  sky is blue."), streamed, with log probabilities. It logs the time, draft_n, draft_n_accepted and whether null log probabilities appeared. The
  log's sha256 goes to the coordinator with the outputs.
- **A single probe alone does not stop the run.** If one probe has at least 100 drafted tokens with under 10 % accepted, a second probe follows at
  once. The runner is stopped only if that second probe has null log probabilities or shows the same sign. The open attempt is then void, the
  coordinator is told, and there is no retry without the coordinator's go.
- Why the second probe: on 05.12.2026 single probes showed 97 drafted with 0 accepted. One probe is too thin to void a whole attempt.
- Null log probabilities in the runner's own replies void the block at once, as frozen.

This is narrower than the frozen sentence, which would stop on the first such probe. It changes nothing that the runner does and nothing that is
measured.

## What is known before the start (no qread3 call)

The pre-start check of 2026-12-09 (`RECORD_qread3_window1.md`) found no sign of the fault. The prose question drafts 108 tokens. All four server slots were then busy
with other users, and the runner's 300 s timeout can void a block through load alone.
