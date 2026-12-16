# Z7R-S amendment 1 · First eligible night

On 2026-12-16 at 15:32 UTC the coordinator requested an earlier start following the
user's scheduling decision. At that point the coordinator reported no study data
or model inference calls. This amendment requires coordinator review and freeze
before use. The original freeze at `03f24de0` remains intact.

## Schedule

This amendment supersedes “The night beginning 2026-12-16 is unavailable” in
`PREREG_Z7RS_DRAFT.md` §5, line 70, and “Not the night of 2026-12-16” in
`PREREG_Z7RS.FROZEN`, line 29. The earliest start is **2026-12-16 16:00 UTC**.
The 16:00–07:00 UTC window, production reservations, drain time and separate
coordinator slot for each step and resumption still apply. All other rules,
including sampling, retry limits, fitting, blinding and decisions, remain unchanged.

## Named deviation · Shared Qwen4 inference on 16–17 December

The coordinator observed four inference slots on Qwen4 build `b12977-1579b0254`
via `/props` at 15:32 UTC on 2026-12-16. During this night Z7R-S shares that
server with the separately frozen Z13 contrast run. Each study uses temperature
zero and at most one outstanding request at a time.

Concurrent server batching may change outputs in either study compared with
isolated execution, even at temperature zero. Record and seal each response once
under the existing protocol. Never repeat a completed request to compare or
select outputs. The original retry rules for invalid responses and oversized
blind batches remain in force. Neither study claims bitwise reproducibility
under this shared schedule.
