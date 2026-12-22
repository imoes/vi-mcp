# PREREG CT Z12 lever 1, Amendment 1: Qwen4-35B-A3B as the teacher of the wording pool

**Status: FROZEN** when its sha256 is in PREREG_CT_Z12_L1_AMEND1.sha256 and committed with CODE_Z12_L1_A1.sha256, before the
first Qwen4 call. User decision relayed by the coordinator on 2026-12-04 (after 14:00Z): Qwen4 replaces the 177B. Pin completed
from the Qwen4 test's final production pin (read by that strand 14:44:09Z) and cross-checked here at 14:44:43Z. Prepared on 2026-12-04 between 13:20 and 13:27Z (date -u), without any teacher call and without
any data from Qwen4. It applies only under the user's conditional decision, relayed by the coordinator: if Qwen4-35B-A3B
replaces the 177B teacher (rule: faster AND not worse on the 16-task evaluation of the Qwen4 test), Z12 lever 1 restarts with Qwen4
as the teacher ("Ja, mit Qwen4 neu").
- **If the decision is Qwen4:** the fields marked READ AT AMENDMENT TIME are filled. Then this file becomes
  PREREG_CT_Z12_L1_AMEND1.md and is **frozen**: its sha256 goes into PREREG_CT_Z12_L1_AMEND1.sha256, and the code into
  CODE_Z12_L1_A1.sha256. Both are committed before the first Qwen4 call.
- **If the 177B is kept:** this draft is deleted and never committed. PREREG_CT_Z12_L1.md resumes as frozen, from an empty
  pool.json. That is an operational restart, not a design change.

Base: PREREG_CT_Z12_L1.md (sha 667477dd…, frozen in clingo-think 221fcf40). Everything not named below stays exactly as frozen.

## 1. Why

- **2026-12-04, before 13:00Z:** the user paused the teacher pool until Qwen4's performance is known.
- **At the pause** (13:00:39Z), the 177B had made 3 generation calls for slot plain. Its output is kept read-only as the record of the
  pause, local data store z12_l1/pool_paused_20261204T130039Z.json (sha256 2dd1f77f…).
- **Never used for Qwen4:** none of that output enters the Qwen4 pool or the training data.
- **One pool, one teacher:** the amended pool starts empty and is written by Qwen4 alone.

## 2. What changes

**2.1 Teacher (Status, "Teacher").**
- Model: Qwen4-35B-A3B. Per its model card (huggingface.co/Qwen/Qwen4-35B-A3B, "Model Overview"): "35B with 3B activated, plus 20B
  n-gram embedding and 2B MTP".
- Served by llama.cpp at the endpoint /qwen4 (OpenAI-compatible, /v1). One request in flight. No token cap.
- Pin, read at amendment time on 2026-12-04 at 14:20Z (date -u), from the /qwen4 endpoint's /v1/models and /props and the
  server's container and download records. No model call was made.
  - **Model id:** "qwen4-35b-a3b". /v1/models reports n_params 55,518,065,792, size 48,992,961,024 bytes, ftype Q8_0, vocab
    248,320, n_ctx_train 1,048,576; the server runs n_ctx 262,144.
  - **Weights:** ggml-org/Qwen4-35B-A3B-GGUF, Q8_0, three parts. Every sha256 was checked "OK" by the download on 2026-12-04,
    finished 13:37:21Z.

    | file | sha256 |
    |---|---|
    | Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf | b03df4acf9c15005f646f0fe5800e08f6612d8e91542037c5efec740752afe97 |
    | Qwen4-35B-A3B-Q8_0-00002-of-00003.gguf | 3c4409015f3c39342f41797094ba5d0789c4001c8cf5ad0162292f9737146ff7 |
    | Qwen4-35B-A3B-Q8_0-00003-of-00003.gguf | 1711040e2f336c3772a028c25efd184327278ee07461ae4f2e913da883f15a8d |
    | MTP head mtp-Qwen4-35B-A3B-Q8_0.gguf (only if MTP is on) | 665a2bdff3350c3fece326cb27c93d181ef1a24eeaf7490cc07b9127714ab0e4 |

  - **Server:** image llama-vulkan:b12977-1579b02. /props build_info is "b12977-1579b0254" (llama.cpp commit 1579b0254,
    2026-12-04). Container arguments: -ngl 99, --ctx-size 262144, -fa on, --batch-size 2048, --ubatch-size 512, --jinja,
    --load-mode mmap, --cache-ram 2048, --fit off, -ctk q8_0, -ctv q8_0. 4 slots. There are no sampling flags.
  - **MTP speculative decoding: OFF.** The Qwen4 test reports that MTP produced garbage under parallel load. Production
    container started 14:43:36Z; its arguments (read 14:44:43Z) contain no -md / --spec-type, and /props reports
    speculative.types "none". The MTP head's sha256 is listed for completeness only.
  - **Server sampling defaults** (/props; the GGUF brings temperature, top_p and top_k):
    - temperature 1.0, top_p 0.95, top_k 20, min_p 0.05, presence_penalty 0.0, repeat_penalty 1.0.
    - Off: frequency_penalty 0.0, dry_multiplier 0.0, xtc_probability 0.0, typical_p 1.0, top_n_sigma −1, mirostat 0.
    - n_predict −1, which means no cap.
  - **Effect:** the generation request overrides temperature, top_p, top_k, min_p, presence_penalty and repeat_penalty (2.3).
    Without that, the server would sample with temperature 1.0, top_p 0.95 and min_p 0.05. The verification request sends
    temperature 0, so it decodes greedily.
  - **Chat template capabilities** (/props): reasoning_effort levels low, high and xhigh; "off" is not listed. This amendment
    switches thinking off with enable_thinking=false (2.2), which the card states is equivalent to reasoning_effort "off".
- If any of these fields changes during the pool run, the run stops. The change goes to the coordinator before any further call.
- Window: booked by the coordinator, 2026-12-04 until 16:50Z (hard stop by timeout), otherwise the next day window. One request in
  flight from this run.
- **Background load, named:** /qwen4 also serves the CentralStation connector and the VI's classify job, on 4 server slots.
  Calls of this run can share a batch with foreign requests. That changes the speed, and it can change sampled tokens: llama.cpp
  batch numerics are not guaranteed bit-identical across batch compositions. So the seeds make a call reproducible only in
  intent, not bit for bit. This does not touch the verifier of record (clingo).

**2.2 Thinking off.** Unchanged in code: every request sends chat_template_kwargs {"enable_thinking": false}.
- The Qwen4 card ("API Usage", "Thinking Control") says: "The `enable_thinking` switch can still be used and
  `enable_thinking=False` is equivalent to `reasoning_effort="off"`".
- The Qwen4 test (strand f4, relayed by the coordinator) reports that the served model honours it.
- Check, descriptive: completion-token counts per call are stored (pool.json "calls" → "usage"). A generation call with more than
  1,000 completion tokens is listed in the result as a possible thinking leak.

**2.3 Generation sampling (§4 "Generation").** The frozen text uses "the Qwen3 model card's non-thinking values" (0.7 / 0.8 / 20).
The amendment applies the same principle, the teacher's own model card, now Qwen4's.
- The values, from the Qwen4 card, non-thinking mode ("API Usage" and "Best Practices"): temperature 0.7, top_p 0.80, top_k 20,
  min_p 0.0, presence_penalty 1.5, repetition_penalty 1.0.
- What changes against the frozen request:
  - temperature, top_p and top_k: unchanged.
  - min_p 0.0: now sent explicitly. Otherwise the llama.cpp server applies its own default, 0.05 (common/common.h at 1579b0254:
    `min_p = 0.05f`).
  - presence_penalty 1.5: new, the card's value. The card says "you can adjust the `presence_penalty` parameter between 0 and 2
    to reduce endless repetition", and warns that "a higher value may occasionally result in language mixing and a slight decrease
    in model performance". Here it acts within one reply of 10 sentences, so it should favour different wordings (hypothesis).
    Language mixing is caught by the new filter (2.4).
  - repeat_penalty 1.0 (llama.cpp's name; the server also accepts "repetition_penalty"): sent explicitly. It equals the server
    default (common.h: `penalty_repeat = 1.00f`).
- Seeds and seed tags are unchanged ("ct-z12-l1:pool:<slot>:<call>", regeneration "ct-z12-l1:pool-regen").

**2.4 New filter 0, before the frozen filters 1–3.**
- A sentence with any character outside ASCII and the Unicode block General Punctuation (U+2000–U+206F: curly quotes, dashes) is
  dropped.
- Its reason is "script: non-English characters", counted per slot like every other drop.
- This filter exists because the card names language mixing as a risk of presence_penalty. The frozen filters only look at the
  words [a-z]+, so a sentence mixed with another script could otherwise reach the verification.

**2.5 Verification (§4 "Verification").** Unchanged: greedy (temperature 0), its own seed, a fresh context. Presence and
repetition penalties stay at the server's disabled defaults.
- The Qwen4 card has no statement on greedy decoding: "not found" on the card and on the ggml-org GGUF page, read 2026-12-04.
- The verifier of record stays clingo: the extension on 20 fact sets.

**2.6 Compute (§9 "Teacher").** The number of calls is unchanged (about 530–580).
- The Qwen4 test measured 21.8 tok/s single-stream non-thinking on free text and 20.7 on code (relayed by the coordinator).
- Schätzung: 48 generation calls at about 250–400 output tokens each, about 15–20 s per call. About 480 verification calls at
  20–60 output tokens plus prompt processing, about 2–5 s per call. Together about 0.5–1 h, plus the background load. This fits
  the window until 16:50Z.

**2.7 Risks (§10), added.**
- Teacher and verifier are still the same model, so the self-confirmation risk stays as named. Qwen4 is a different generation
  from the 177B Qwen3.8 but the same vendor family; there is still no second family on our hosts.
- presence_penalty 1.5 may slightly lower the teacher's quality (card). Kept sentences are still checked by clingo; rejected ones
  are counted.
- Qwen4 was released days before this amendment (card citation: December 2026). The serving support is new: llama.cpp support for
  qwen4_moe is required ("Requires a llama.cpp build with `qwen4_moe` support", GGUF page). A server error is a technical failure:
  the call is retried once after 30 s, and on a second failure the run stops and is reported.

## 3. Code

- New: z12_pool_a1.py (sha256 a1951fdf…), a wrapper around the frozen z12_pool.py.
  - It sets the generation sampling of 2.3 and puts filter 0 (2.4) in front of the frozen placeholder rule.
  - Drops by filter 0 are named "script: non-English characters" in pool.json.
  - It retries a call once after 30 s on a technical failure (HTTP error, connection error, timeout); a second failure ends the run
    (2.7). The client disconnects before the retry; llama.cpp normally cancels a request whose client has gone. On a timeout,
    though, the first request may still be running for a moment.
  - pool.json records the amendment name and the sampling.
- Usage: `z12_pool_a1.py --url <endpoint /qwen4> --model <model id> --out pool.json`. Prompts, seeds, filters 1–3, verification and
  minimum come from z12_pool.py.
- New: test_z12_pool_a1.py (sha256 ea57a138…). A local stub server checks the request bodies: the sampling, thinking off, and no
  max_tokens / n_predict. It also checks the script filter, the relabelling, the single retry, and that the frozen module is left
  as it was. 23 of 23 pool tests passed on CPU (2026-12-04 13:26Z).
- Unchanged and checked: z12_pool.py, z12_l1_data.py, test_z12_pool.py (CODE_Z12_L1.sha256: OK, 13:25:16Z).
- z12_l1_data.py reads the amended pool unchanged. Its manifest records the pool's sha256, so the data names its teacher.

## 4. What does not change

- The question, the goal and the slots.
- Family 4, the generation prompt, the held-out lexicon and bigrams, and the placeholder rule.
- The verification and the minimum of 15 kept sentences per slot, with one regeneration.
- The training wording; the arms, tests and recipe.
- The gate (§6), the hypotheses (§7), the falsifier (§8) and the GPU part (§9 GPU).
