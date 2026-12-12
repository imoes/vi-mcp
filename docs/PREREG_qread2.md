# qread2: can Qwen4, untrained, read the sentences that our 0.6B readers fail on? — pre-registration (FROZEN)

**Frozen 2026-12-08T11:16Z (date -u), before any call.** The user decided on 2026-12-08 to test Qwen4 as the reader and not to run C11 now. The
coordinator checked draft 1 (91e163b4, sha256 8960a47f…) and accepted it; only this paragraph, the title and § Window are new. Pins:
`PREREG_qread2.sha256`.

## Window

In the night of 2026-12-08, on the coordinator's signal, at the latest start 03:30Z. The runner stops at 2026-12-09T06:30:00Z. The outputs
go to the coordinator with their sha256, void attempts included. They recount before the author scores or reads anything.

## Question

The 0.6B readers get 22–32 of 160 items right on V and on T (RESULTS_kit41_c8). **Can a larger model that we already run read these
sentences?** If it can, the small model is the limit, not the sentences.

Qwen4 writes the facts, and code (`evaluate`) gives the verdict. Nothing is trained.

**Why this test now, after it was withdrawn on 07.12.** (DRAFT_PREREG_kit41_qread): then it could not change whether C11 runs. Now Qwen4 is a
candidate reader **instead of** C11. The prompts and the examples are the ones written then, unchanged.

## Calls

| Block | Items | Prompt | Role |
|---|---|---|---|
| E1 | V, T (320) | with five solved training examples | **decides** |
| E1 | L (160): kit40's literal set, where four of our five readers get 128–160 | the same | control: does the prompt work at all? |
| E2 | V, T (320) | the same | **decides**; Qwen4 against itself |
| P | V, T (320) | without examples | rules out that the examples mislead |

1,120 calls, plus three on training sentences as a pilot. **Duration: 1.5 to 3 hours** (estimate; the prompt speed is not measured).

**Everything is fixed on training sentences.** Code chose the examples (seed 4114) and left out every wording and world of V, T and N.

**The output grammar** allows one line per sentence, each with one fact of the eight types or "unknown". That is what the prompt
asks for. Every fact in the training rows fits it.

## Run (`run_qread2.py`)

- One request at a time; it waits while the server is busy. Temperature 0, thinking off, no token cap, no prompt cache.
- No server setting is changed and nothing is restarted.
- **Log probabilities are asked for in every call,** so a faulty reply shows itself, not only a faulty probe.

**A block is void at once if:**
1. a call fails or takes over 300 s;
2. a reply has missing or invalid log probabilities, does not end by itself, or does not fit its grammar;
3. a health probe fails (a fixed question at the start, every 25 calls and at the end);
4. model, build or slots differ from the pinned ones at the start or end of the block;
5. the window ends.

A void block starts again from its first call, at most twice. After a third void attempt the run stops, and the coordinator decides.
**Nothing is scored before all blocks are complete.**

**Pilot:** if the server rejects the request, the technical fault may be repaired and is reported. The wording of the prompts, the
examples and what the grammar allows stay as they are.

## Measure

**facts_exact:** all facts of an item exactly right. C8's measure and C8's bar, 136 of 160. Beside it: right verdicts (arm 2, kollektiv 1.2.0),
the kinds of error, E1 against E2, and the wordings Qwen4 misreads at least half the time.

## Readings (the first that applies)

"The four counts" are V and T in E1 and in E2.

| Reading | Rule | Meaning | C11 | Author's estimate |
|---|---|---|---|---|
| **readable** | all four at least 136 | the sentences and the notation can be read; the 0.6B is the limit | not needed for a reader. The author would advise against it, unless a small reader is a goal in itself | 50 % |
| **prompt fault** | L below 136 | Qwen4 misreads even what our small readers read: this prompt does not suit it. Says nothing about the sentences | undecided; stays a draft | 8 % |
| **Qwen4 fails too** | all four, and both counts of P, below 80 | no model we tried reads them | **ends** | 2 % |
| **partly** | anything else | neither a usable reader nor a sign that the sentences cannot be read | stays a draft; first the error kinds are looked at | 40 % |

**The next step** after "readable": Qwen4 on free prose, with its own prereg and the user's yes.

**"Qwen4 fails too" would end C11, but it would not prove the sentences wrong.** Qwen4 could simply fail, and on 02.12. a blind Claude
checker read 115 of these sentences with no difference from the gold facts. A blind check of the wordings would follow.

## N is not asked

The author advises against it. N would not change any reading: V and T decide. It is the only set whose sentences nobody has read. Each use
costs some of that, and it is more useful later, as the fresh test of whichever reader is chosen.

## What "readable" would not show

- **Free prose.** In I5 our readers got 45 of 600. V and T have one fact per sentence, in a fixed set of names.
- That a 0.6B could learn it.
- That Qwen4 is fast or steady enough for daily use.

## Limits

- **The examples carry a cue.** All 6 negative evidence sentences contain "against", and none of the 20 positive ones does. Large models
  are prone to such shortcuts (Tang et al. 2023, arXiv 2305.17256; only the abstract was read). P is the check.
- **The grammar helps Qwen4.** It rules out copies and extra facts on a line, and invalid forms. For the small readers these are only
  18–51 of 671–747 wrong sentences, so the grammar cannot explain a large gap.
- **V and T come from one writer** and share their wordings. The author knows them, but the prompts were not fitted to them.
- **The 136 bar is hard.** With about 10 sentences per item, it needs about 98.4 % of the sentences right (if errors are independent).
- Other users share the server. E2 measures how much the answers vary.

## Checks so far (no model called)

- `test_qread2.py`: 45 checks OK, run twice, with a mock server. Nine deliberate faults in the programs were all caught.
- The call list was built twice, byte-identical.
- **Not checked: whether the server accepts the grammar.** The pilot shows that.
- The coordinator recounts before anything is interpreted.

## Files

In `research/philosophy/qread2/`; the call list is kept with the data.

| File | sha256 |
|---|---|
| `make_qread2.py` | 37fdad8b6e2bdf8eb4f25dafcd3a2b80dd5b4df95b1ecadf4cb85c6da51c29af |
| `run_qread2.py` | 761c0523d892dae7f1d658ef3988adb7e253a8d9d4a7137ecbb1e433ce5545e7 |
| `score_qread2.py` | 12833a3686f679917b311661922d47744123f7c53ed17bd6f9bf00ddf2f952dc |
| `test_qread2.py` | f3fdf1d567bdf6021f1444979ee44b29bdcb131fc6fae253d358e74656e9c82e |
| call list (1,123 calls) | a045f95bfa658ddd6a9a94c20e292e53465be16a732a62a5d4d7e231d49eb7bd |
