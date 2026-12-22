# PREREG_CT_Z12_L1 — Amendment 2b: a second, separate author set from a GPT model

**Status:** frozen before the GPT call. Base: Amendments 2 and 2a.
- **Decision:** the user approved an external author (a GPT model). The coordinator relayed it on 04.12.2026 (message of 19:03:43Z
  date -u), with the conditions below.

## 1. What is sent, and where

- **Prompt:** the frozen author prompt of Amendment 2 §3, verbatim: z12_l1_a2.AUTHOR_PROMPT, sha256 0c4f2485…. It contains only
  the reading line that opens every test item, the 8 slot meanings as clingo rules and the rules of the check. It contains no
  family, pool or test sentence (test test_author_prompt_shows_no_family_or_pool_sentence), no internal data, no host, no user name.
- **Endpoint:** the ChatGPT Codex responses endpoint, with the OAuth token of the local chatgpt-codex-api skill. Caller:
  z12_l1_a2b_gpt.py.
  - Request: model "gpt-5.5" (the skill's default), instructions "You are a helpful assistant.", one user message, store false,
    stream true.
  - No output-token cap and no sampling parameter is sent; the endpoint's defaults apply. Test
    test_gpt_request_is_the_frozen_prompt_without_token_cap checks the request.
- **One call.** A technical failure or an unparsable reply is recorded and not retried without the coordinator.
- **Recorded in a2b/gpt_call.json:**
  - the request without the token;
  - the model name and version, the response id, and status, usage and reasoning settings where the stream reports them;
  - date -u at start and end;
  - the sha256 of the raw stream (a2b/gpt_stream.txt, every line unchanged) and of the parsed author_raw.json.
- **Precondition:** the user signs in once with the device code (codex_auth_start / codex_auth_complete). On 04.12.2026 no token existed
  on this host. Checked between 19:03:43Z and 19:07:09Z date -u; the exact time was not measured. Until the sign-in, nothing is sent.

## 2. Treatment

- **Filters:** those of Amendment 2a. **Verification:** that of Amendment 2, blind, by a fresh Claude subagent; recursion is
  required for target.
  - The verifier order seed is "ct-z12-l1:a2b:verify-order", with z12_l1_a2.py --set gpt.
  - The verifier is of the Claude family. A GPT wording that a Claude verifier misreads is dropped; this is a named limit.
- **Separate set:**
  - own work directory a2b/;
  - own draw seed "ct-z12-l1:a2b:wording:<id>";
  - own test file dataW/testD7F4G.jsonl, on the same 600 testD7F4 fact sets;
  - own per-wording report, using the analyze step with --set gpt.
  - The GPT wordings do not fill the Claude set's gaps. Every number is reported per author.
- **Second author:** the GPT set gets none. The frozen "one second author" rule of Amendment 2 §3 applies only to the Claude set.
  If a slot of the GPT set has fewer than K = 10 wordings after filters and verification, it goes to the coordinator before any
  build.
- **Claim wording (Amendment 2 §8):** evaluated per author set. "generalises to independently written wordings" needs the criteria
  in both sets. A difference between the sets is reported as such.

## 3. Scoring

The same runner, adapters and window as Amendment 2 §7. dataW holds both files, and `s2.py eval` scores every test*.jsonl there,
so one eval per adapter covers both sets.
- Schätzung: about 2,000 s per GR-P adapter and more per D-P adapter, about 4 h for the 6.
- The confirmed window is Sun 06.12 after D:2 and the coordinator's recount, deadline 21:30Z. If it is too short, the D-P adapters
  go first to a later window agreed with the coordinator. The order is fixed now: GR:0 GR:1 GR:2 D:0 D:1 D:2.

## 4. Code

z12_l1_a2b_gpt.py (the caller) and z12_l1_a2.py (--set gpt), with hashes in CODE_Z12_L1_A2B.sha256.
