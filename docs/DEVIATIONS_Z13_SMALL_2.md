# Deviations from PREREG_Z13_SMALL_2

Each entry is written and committed before the data it touches. PREREG_Z13_SMALL_2 is frozen at c71d821c, and AMEND_Z13_SMALL_2_1 is
approved at 5067ac1a.

## E1 — the W3′ top-up: thinking at the template default, seed 20261225, a positional fill rule (2026-12-24, before the top-up run)

**What happened in step 2** (11:50:10–11:51:29Z, date -u). The one W3′ request ran with `chat_template_kwargs: {"enable_thinking":
false}`. Gemma returned finish_reason "stop" after 1,928 tokens. The holder counted 40 JSON item lines, behind a prose refusal ("Due
to the character limit of this platform, I cannot output all 400 JSON lines in a single response…"). That is 10 % of the quota, so
§3.2 allows one top-up.

**Cause, with evidence (from the holder).**
- Attempt 1's W3 got 400 lines from ONE request. Its body was `{"messages":[{"role":"user","content":brief}],"temperature":0.8,
  "seed":20261210}`, with no `chat_template_kwargs`. Source: the coordinator transcript of 2026-12-10 10:18:33Z, the "Run writer W3 on
  the Gemma server" command; `raw/W3.txt` has 400 lines, all JSON.
- So attempt 1 ran with thinking at the template default. The step-2 body added `enable_thinking: false`. The house rule switches
  thinking off only when an output is cut, and nothing had been cut, so adding it was wrong. The author proposed it and the
  coordinator confirmed it.

**For the top-up (fixed now):**
1. **The body is exactly attempt 1's form:** messages = the W3′ brief (text sha `defc457d…`), temperature 0.8, seed **20261225**,
   no `chat_template_kwargs`, and no `max_tokens` or `n_predict`.
   - The seed differs from step 2's 20261224, so that the run is not a repeat.
   - Image, model file and server flags are those of step 2.
2. **What is kept.** `resp.json` is kept raw. `out.txt` is `choices[0].message.content`; any `reasoning_content` stays only in
   `resp.json`. finish_reason, usage and timings are recorded.
3. **The fill rule, positional and fixed before the run.** W3′ is:
   - the 40 items of step 2, plus the top-up's parseable items in output order until 400 items in total;
   - items beyond 400 are dropped, counted, and kept raw.
   - If the top-up also falls short, W3′ is what exists. There is no third run, because §3.2 allows one top-up. W3′ has no minimum
     in the prereg, so no failure follows.
   - The holder counts and parses. The author gets counts and the kept file's sha.
4. Steps 3 and 4 (W1′, W2′) wait until W3′ is sealed, as before.

**For the RESULT:** the W3′ items come from two requests with different thinking settings (step 2 without thinking, the top-up with
the template default). The 40 items of step 2 are named as such.

## E2 — the Gemma second labels for W2′: redone with thinking off, batches of 10 (2026-12-24; holder record before the rerun, this note after its start)

**Timing.** The holder wrote the record `step5/L2g2/DEVIATION.txt` (sha256 `db6672c1…`) before the rerun's first request. This
note was written after the rerun had started. It holds no item content; the author has seen no W2′ question or label.

**What happened, as reported by the holder.**
- Run 1 of the second labeller (PREREG_Z13_SMALL_2 §3.2: the local Gemma for W2′ items) ran with thinking at the template default,
  in batches of 40.
  - Batch 1 labelled 40 of 40 and stopped normally, with 10,861 completion tokens in 357 s.
  - Batch 2 was still thinking after 30 minutes: 38,640 tokens at 12:58:47Z (date -u). The holder's client timeout of 1,800 s ended
    it at 13:07:16Z. The server slot was idle afterwards, and /props was unchanged (sha256 `843c9a2e…`).
- The server was never restarted or changed: container z13a2-l2, image server-cuda-b12973, model sha256 `b8707e57…`, settings as
  for W3′.

**Rule applied.** The user's rule is: when an output is cut off, switch thinking off, and never set a token cap. Batch 2 was cut off
by the client timeout.

**The rerun:**
- thinking off (`chat_template_kwargs: {"enable_thinking": false}`), temperature 0;
- batches of 10, with the same header and the same item order;
- no `max_tokens` or `n_predict`;
- **all 1,200 W2′ items are labelled again**, so every second label of W2′ comes from one condition.
- The 40 labels of run 1's batch 1 are kept raw and not used.
- First batch of the rerun: 10 of 10 labelled, 271 tokens, 15 s. Expected end about 13:40Z (an estimate).

**Contrast with E1.**
- E1 turned thinking back ON for the W3′ *writer*, because switching it off pre-emptively had changed the output while nothing
  was cut.
- E2 turns thinking OFF for the W2′ *labeller*, because an output was cut. Both follow the same rule: thinking off only after a cut.

**For the RESULT.**
- The second labeller differs by writer: a blind Claude for W1′ and W3′, and Gemma with thinking off for W2′.
- The agreement between writer and second labeller is reported per writer.
