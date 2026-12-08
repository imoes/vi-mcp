# Check before Z13 stage C is switched on again: does asking for token probabilities change the answers?

**Frozen 2026-12-08** by the commit that adds this line, before any run, after the coordinator's two reviews; the sha256 is in
`docs/CHECK_Z13_STAGEC.sha256`, with that of `scripts/stagec_identity.py`. Status: not run.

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

**Void** (never counted) if any of these holds. A void run is repeated at most twice; after the third void run, the coordinator and the
user decide how to go on.

1. A call failed, a reply was unhealthy, or a reply came without the grammar, in any pass. The run stops there.
2. A health probe failed. The plain passes A1 and A2 have no check of their own, so every pass carries probes: a fixed question with
   `logprobs`, at the start, every 25 questions and at the end.
3. The model check does not say `pinned` at the start of a pass, or a pass is incomplete.
4. A1 and A2 differ in more than 20 of 599 finals. Two identical runs on the spent set differed in 8 of 600; above 20 the model is too
   noisy for the comparison.

Reason for 1, 2 and 4: a model that is faulty or noisy in A2 makes the repeat differ. The sign test below then cannot reject, and the
run would say "same" too easily.

**Same** if both hold:

1. Items whose final differs only with `logprobs`, against items that differ only in the plain repeat: one-sided exact sign test,
   p ≥ 0.05. That is, no detectable excess over the model's own variation.
2. Wrong goals in B against the frozen gold: at most 6 of 599, the bar of Z13-6. **This is the condition that protects users.**

**Not the same:** stage C stays off; the interim check (a probe without a grammar before and after the calls) is considered instead.

## What the sign test can miss

Computed by `scripts/stagec_identity.py power`, with both counts as Poisson:

| items differing in the repeat alone | excess found with 80 % probability |
|---|---|
| 2 | 10 of 599 |
| 4 | 12 |
| 8 | 15 |
| 14 | 18 |

So with a floor of 8, a true excess below about 15 changed finals (2.5 %) can go unnoticed. It would matter only if the changed finals
were wrong goals, and condition 2 counts those.

The questions are spent: this check says whether the request still behaves as the passed one. It is not a new measurement of the
error rate.

## What it does not cover

- A fault that begins and ends between two probes of a plain pass without failing a call.
- The model's NaN fault in production. That is what the per-answer check and the canary are for, with planted faults in
  `tests/test_inventory_lvc.py`.
- Production questions and the live inventory (named limits of 0.81.0).

## Order

The outputs (`A1.jsonl`, `B.jsonl`, `A2.jsonl`) go to the coordinator with their sha256. The coordinator recounts before `compare` is read here.

## Checked beforehand

- Draft tokens carry real log probabilities, and asking for them does not switch drafting off: one request on 2026-12-08, 21 tokens, 14
  of them accepted drafts with and without `logprobs`, none of the 21 exactly 0.0. One request, so a check, not a proof.
- On the gate's recorded replies the script reproduces all 599 finals and the 4 wrong goals.
