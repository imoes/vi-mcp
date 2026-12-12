# qread3 stage 1, window 1: missed, not started

**Recorded 2026-12-10T08:58Z (date -u).** PREREG_qread3 (frozen ca9e6188) set the window 2026-12-09T16:00Z to 2026-12-10T06:30Z, with the start
only on the coordinator's "go" and at the latest at 00:30Z. No "go" came. The coordinator's session was waiting on a question to the user
from before 16:00Z until 08:58Z (the coordinator's own account). **No qread3 call was made, so there was no attempt; the run directory does not
exist.** Nothing was scored or read. A new window needs an amendment of the window paragraph and the user's yes.

## Pre-start check of 2026-12-09, 16:00–16:06Z (kept for the next start)

`probe4_qread3.py`: two requests per server slot, each pinned to its slot with a 60 s timeout; log kept with the data, `prestart/probe4_20261209.log`.

- Pins: `sha256sum -c PREREG_qread3.sha256` OK; call list OK; the server matched the pinned model, build and four slots.
- 5 of 8 requests were answered. All ended by themselves, and none had null log probabilities. The prose answer ("Explain in three sentences why the sky
  is blue.") had 116–117 tokens with 108 drafted and 63–64 accepted (58–59 %). The runner's own health probe passed.
- 3 of 8 timed out with no token: slot 0 twice and one prose request on slot 2. Slot 0 was busy before the first request. Between 16:05:32Z and
  16:06:02Z the server's slot list showed all four slots processing other users' requests; one of them had generated 2,899 tokens. **Reading (a
  hypothesis):** these were waits for a busy slot, not the server fault of 08.12.2026, which shows as null log probabilities.
- **What this means for the next start.** At that hour the server was fully used. The runner waits at most 900 s for two free slots and then
  sends. A call that then waits over 300 s in the server's queue voids its block. That void comes from load, not from a fault, but it still
  costs an attempt.

## Fault watch prepared (coordinator's option B, 2026-12-09)

`watch_draft.py`, outside the frozen runner: every 10 minutes the prose question above, streamed. It logs time, draft_n, draft_n_accepted and whether
null log probabilities appeared. If a probe drafts at least 100 tokens with under 10 % accepted, a second probe follows at once. The runner is
stopped (SIGTERM, the attempt is void) only if that second probe has null log probabilities or shows the same sign. Offline test with mocked
probes: no stop when clean; no stop after one bad and one clean probe; stop after bad then bad and after bad then null. The prose question drafts
108 tokens, just over the line. Neither helper is one of the frozen programs, and neither changes what the runner does.
