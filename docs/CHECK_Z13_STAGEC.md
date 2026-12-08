# Check before Z13 stage C is switched on again: does asking for token probabilities change the answers?

Draft, 2026-12-08. To be frozen by commit before the run. Status: not run.

## Why

Stage C (`inventory_rules = auto`) ships exactly the state that passed Z13-6. The per-answer model check (`inventory_auto.healthy`)
adds one thing to every request: `logprobs`. That should not change what the model writes at temperature 0, but nothing shows it yet.

## What runs

`scripts/stagec_identity.py run` on the 599 spent questions of Z13-6 and its frozen inventory copy, against the pinned model:

- A1: the request as it passed the gate.
- B: the same request with `logprobs`, every reply checked.
- A2: as A1 again, to measure how often the model differs from itself.

About 2,800 requests, one at a time, waiting while the server is busy. Only in a window the user has agreed to (the model serves
production).

## Rule, fixed before the run

- **Valid** only if all three passes are complete, the model check says `pinned` in each, and no reply in B is unhealthy.
  - More than five unhealthy replies in B: the run stops and says nothing. It is then repeated, not counted.
- **Same** if both hold:
  1. Items whose final differs only with `logprobs`, against items that differ only in the plain repeat: one-sided exact sign test,
     p ≥ 0.05. That is, no detectable excess over the model's own variation.
  2. Wrong goals in B against the frozen gold: at most 6 of 599, the bar of Z13-6.
- **Not the same:** stage C stays off; the interim check (a probe without a grammar before and after the calls) is considered instead.

The questions are spent: this check says whether the request still behaves as the passed one. It is not a new measurement of the
error rate, and it cannot show a difference smaller than the model's own variation.

## What it does not cover

- The model's NaN fault itself. That is what the per-answer check and the canary are for, with planted faults in
  `tests/test_inventory_lvc.py`.
- Production questions and the live inventory (named limits of 0.81.0).
