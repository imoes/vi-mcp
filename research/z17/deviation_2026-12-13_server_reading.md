# Z17 deviation from Z17_STAGE2 §11: server reading taken by the run session

Recorded 2026-12-13 before any data of the dev check (tune, gate, A/B/C) were produced.

## What §11 asks

"MTP n-max of both servers is read by the host session at the start of each window (`--server-note`)."

## What happened instead

- The Saturday window (2026-12-12 08:00Z–14:00Z) passed unused: the host session never sent the reading,
  and the run did not start without it. Nothing ran; no output directory existed.
- The coordinator relayed the user's decision to rerun the unchanged Saturday plan on Sunday
  2026-12-13 until 14:00Z, with the reading taken by the run session itself.

## The reading (2026-12-13T09:20:40Z, date -u, GET /props and GET /slots of both servers)

| Server | Build | /props `speculative.types` | /slots `speculative.types` (all 4 slots) | n-max | Busy slots at reading |
|---|---|---|---|---|---|
| reader server (35B) | b1-81ff0ca | none | none,draft-mtp | **not exposed by the API: unknown** | 1 of 4 |
| auxiliary server | b12977-1579b0254 | none | none,draft-mtp | **not exposed by the API: unknown** | 1 of 4 |

- /props shows the request default; the per-slot value shows that draft-MTP speculation is active.
- Neither endpoint reports an n-max value, so n-max is recorded as the named state *unknown*,
  not as a number.
- One slot on each server was busy at reading time. Other load was present; latency figures of this
  run are not comparable to a quiet server.

Raw responses are kept outside the repository with SHA-256 sums:

```
a2963653b56778928bc2c5c34dd018446854e2d52547b11664747c3792034263  qwen35b_props.json
7b6dedfbd6d200c8c386b001378f84d4eddb6a700f5d5a8041d4e8f928542d49  qwen35b_slots.json
1bdb87471e106d144ace8d30967a7189002b304e50f74eef0779c47e94f59c3f  qwen4_props.json
b2973fd7dafb6cd2a946cf4746468122337e36f5b05da4f7b6f2db59b87ecf74  qwen4_slots.json
```

## Effect on the frozen plan

None on items, prompts, thresholds or decision rules. The deviation concerns only who took the reading
and that n-max is unknown. The sealed test set is not touched today; stage 3 moves to a later window.
