# qread3, stage 1: can Qwen4 read several facts per sentence? — pre-registration (FROZEN)

**Frozen 2026-12-09T08:58Z (date -u), before any call.** The user said yes on 09.12.2026 ("3 ja", 08:57:57Z, relayed by the coordinator) to running
this test tonight, before the count of prose-only callers (A2) that their order of 26.11.2026 puts first. It is research only; use in the product still
waits for that count. The coordinator checked the draft (vi-mcp-sr b7366132, sha256 93cf1b3d…) and accepted it with F as the last block. Only this
paragraph, the title and the window paragraph in § Run are new. Pins: `PREREG_qread3.sha256`.

## Question

Qwen4 reads V and T almost perfectly: 319 of 320 items (RESULTS_qread2). There, every sentence states one fact. **Does it also read sentences that state
two or three?** Beside it: does it read I5's 600 items, whose wording is free?

As in qread2, Qwen4 writes the facts, code (`evaluate`) gives the verdict, and nothing is trained.

## Calls

| Block | Items | Role |
|---|---|---|
| **M** | all 320 of M: exactly the situations of V and T, two or three facts in nearly every sentence | **decides** |
| C | 160 items of V and T, one fact per sentence | control: does the new prompt still work? |
| R | 40 of M again | do the answers repeat? |
| P | I5's 600 in free wording, still one fact per sentence | reported beside M; decides nothing |
| F | M's items for the same 160 situations as C, **without the output grammar** | is the grammar at fault? |

1,280 calls, plus a pilot of four on training sentences. **Duration: 2 to 6 hours** (estimate from qread2's 6 s per call and the load on the server).

**One prompt for all blocks,** fixed on training sentences:
- the items' own instruction, plus: *If a sentence states several facts, write all of them on its line, separated by "; ".*
- five new examples, chosen by code (seed 4116) from C7's training rows. They mix sentences with none, one, two and three facts. No wording or situation of
  V, T, M, N or P occurs in them.

**The grammar** allows "unknown" or one to six facts per sentence.

qread2's prompt showed one fact per line, so it would not do for M. That is why C is needed: M against C differs only in the sentences.

## Run (`run_qread3.py`)

As in qread2, with the same rules for a void block, except:
- **A void block stops the run.** It starts again from its first call only after the coordinator's go, at most three attempts in all. (On 08.12. this had to
  be done by hand and was a deviation.)
- It waits only while fewer than two of the server's four slots are free. qread2 waited until all were free, and lost 1.6 hours on one block.
- F has no grammar, so its replies need no fixed form. **It runs last:** a reply that does not end is most likely there, and it must not hold up the others.
- If R, F or P has no attempt left, it is reported as not measured. Without M and C there is no reading.

Window: 2026-12-09T16:00:00Z to 2026-12-10T06:30:00Z. The start comes no earlier than 16:00:00Z, only on the coordinator's "go", and at the latest at 00:30Z. The runner stops at 06:30Z. The outputs go
to the coordinator unread, with their sha256 and void attempts included. The coordinator recounts before the author scores or reads anything.

**The server's fault watch (the coordinator's condition at the freeze).** No server setting is changed and nothing is restarted. If the server shows
the NaN fault of 08.12.2026, the run stops and the coordinator is told, with no retry loop. The fault shows as null log probabilities, which void the
block and stop the run (above), or as 100 or more draft tokens with fewer than 10 % accepted. The author watches the second sign from outside the
runner, where the server reports it. No program is changed for this.

## Measure and readings

**facts_exact on M:** items with all facts exactly right, of 320. The bar of 272 is 85 %, the share that V and T had to reach.

The first reading that applies:

| Reading | Rule | Next step (own prereg, the user's yes) | Author's estimate |
|---|---|---|---|
| **reads several facts** | M at least 272 | stage 2: fresh texts by another model family | 70 % |
| **prompt fault** | C below 136 of 160 | repair the prompt. Says nothing about M's sentences | 3 % |
| **partly** | M 160–271 | no stage 2. Code splits the sentences before Qwen4 reads them, then M again | 22 % |
| **fails** | M below 160 | no stage 2; this path ends unless the grammar is suspect | 5 % |

**The grammar is "suspect"** if F is right on significantly more items than M on the same 160 (exact McNemar, p < 0.05). After "partly" or "fails", the
next step is then M without the grammar instead. After "reads", it is only reported. Author's estimate: 10 %.

**P, right verdicts of 600; I5's gate is 580.** Our 0.6B reader got 45.
- **M reads and P reaches 580:** stage 2 as planned.
- **M reads and P misses 580:** P's errors are looked at before stage 2.
- **M does not read: P changes nothing.** Even a perfect P is one fact per sentence, so it must not be read as "free prose works".

The author's estimate for P reaching 580 is 65 %.

## What stage 1 cannot show

- **Whether Qwen4 invents or overlooks facts.** M and P state every fact that the verdict needs. P's title sentences state none, but nothing in them
  resembles a fact.
- **How it reads text from outside the project.** Claude agents wrote both sets.
- **Text without numbered sentences and fixed names.**

## Limits

- **M and P are known sets.** They were used for C7 and I5, and the author has read sentences of both. The added instruction was written after that.
- **M is one kind of sentence:** mostly "Statement s1, which … and which …, is …".
- **M's facts come in familiar words** ("supports", "disputes"), so M tests the sentence form only.
- **P's verdict is blind to one error:** whether a source is web or rag changes none of the 600 verdicts (checked). The lines are reported too.
- F is half of M, and its replies may take any form. Facts before the word "Statements:" count, as for the 0.6B readers.
- Other users share the server, which had a fault on 08.12.

## Checks so far (no model called)

- `test_qread3.py`: 69 checks OK, run twice, with a mock server. Thirteen deliberate faults in the programs were all caught.
- The call list was built twice, byte-identical.
- The scorer gives 45 of 600 on our 0.6B reader's stored answers to P, as scored for I5.
- **Not checked: whether the server accepts the new grammar.** The pilot shows that. A technical fault may then be repaired and is reported; the prompt's
  wording, the examples and what the grammar allows stay.

## Files

In `research/philosophy/qread3/`; the call list is kept with the data.

| File | sha256 |
|---|---|
| `make_qread3.py` | ff7e56b435ec333722a43f942a8531b7de69a90d4ca03024f715949f8b906996 |
| `run_qread3.py` | d1e03cc8f19de16565b501b7ce2fd7833db64ef92dcb0dd9f3c4792b0e1c0eaa |
| `score_qread3.py` | 8b49f2f4843c6633df0f5b5e107bb0b4a22d62e7c68d9103809552f9583eb1a6 |
| `test_qread3.py` | 66743a43f2437d9b173ac24bef3ffa6e9b44dbc2667f5b63fd91ded265dba8ed |
| call list (1,284 calls) | 8430d318c90313d9cbc64450f5472384e5c9681ed3c6bb4345df042cd7c4a643 |
