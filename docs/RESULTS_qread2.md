# qread2: results

**Decision by the frozen rule: "readable". Untrained Qwen4 reads 160 of 160 items of V and 159 of 160 of T exactly right (bar 136); our trained
0.6B readers read 22–32. The small model is the limit, not the sentences. C11 is not needed to get a reader.**

**What this does not say:** that Qwen4 reads free prose, that a 0.6B could learn to read these sentences, or that Qwen4 is steady enough for daily use.

Prereg: `PREREG_qread2.md` (c94c640a…, frozen in c7132ae1).

## Counts

| Items with every fact right, of 160 | V | T | L (control) |
|---|---|---|---|
| **E1, with five examples (decides)** | **160** | **159** | 158 |
| **E2, the same again (decides)** | **160** | **159** | – |
| P, without examples | 148 | 145 | – |
| 0.6B readers s44, s45, s46 (kit41 C8) | 26, 25, 30 | 31, 28, 29 | – |

| Right verdicts (facts read, clingo decides), of 160 | V | T | L |
|---|---|---|---|
| E1 | 160 | 159 | 158 |
| E2 | 160 | 159 | – |
| P | 152 | 151 | – |
| 0.6B readers | 67, 68, 73 | 62, 61, 65 | – |

- **E2 is no second reading.** It gives the same facts as E1 in all 320 items, so it shows that the answers repeat, not that they generalise. The four
  deciding counts are really two.
- **Errors with examples:** 1 of 3,166 sentences on V and T, and 2 of 1,474 on L. All three have one wrong name, such as instance z instead of w.
- **The "against" cue does not explain the result.** The examples carry it, but without them both sets still pass the bar.
- **The examples help:** 27 items are right only with them, 1 only without.
- **Errors without examples:** 38 of 3,166 sentences: 15 a wrong name, 13 a reference read as an instance's evidence, 5 a wrong polarity, 2 both, 3
  nothing read. In two items two lines are only swapped, so 34 facts are wrong.

## Run

- 2026-12-08T17:23:58Z to 2026-12-09T01:32:45Z (date -u), with a break. Pilot 3 of 3; nothing had to be repaired.
- `score_qread2.py` twice, 01:34:08–01:34:19Z: identical (5c89966f…), exit 0, empty stderr. Output: `research/philosophy/qread2/score_qread2.json`.
- **Recount:** the coordinator's own parser agrees on all seven counts that the rule uses. They counted 32 wrong sentences in P, the scorer 38; no reading
  depends on it.

| Block | Answers | sha256 |
|---|---|---|
| E1, attempt 1 | 480 | c5b494714fa2f6add855ef5d75ebf05e66810465b9b216098a07abf6a8c6eeeb |
| E2, attempt 1, **void** | 265 | 361c35ef4b8a7a1062d4a9b334084b50946efb96fd454024d6f658c7a8865efb |
| E2, attempt 2 | 320 | 1c49b5f9ad6ac6d17f89cb88902ef952962d9dd1c966c51ab761fee9f8c50977 |
| P, attempt 1 | 320 | 902a913a190c48de5b9b44897dcb517adbfc5aa2e36be5f159c639379629a7c1 |

## Deviation

**The automatic retry of E2 was replaced by a stop.** The server began to return invalid numbers (NaN), a known intermittent fault, and the first attempt
failed with HTTP 500. The author stopped the runner before its retry, on the coordinator's standing instruction, so that no attempt was spent on a
faulty server. It went on at 22:49Z, after the server had recovered and both sessions had probed it. No answer had been read.

The fault is not in the counted answers: the runner voids a block if any token lacks a valid log probability.

## The author's estimate

50 % for "readable", 40 % for "partly".

## Before the next step, free prose

**1. The name covers two things.** I5's "free prose" (600 items; our reader 45, gate 580) is free only in its wording. It still has one fact per numbered
sentence, and every name stands in it. Text as people write it also has several facts per sentence, sentences that state no fact, and facts that
are missing.

**2. An open step from 26.11.2026 comes first, if the user's order still holds.** The user decided then: first count whether anyone needs a prose reader (I6,
A2), then test a large model, then a new kit. A1 gave 5.9 % of provenance entries in prose only (upper bound 6.5 %, limit 5 %), so A2 was to decide. The author
found no such counter in the released code (a search by name in origin/main 0450bd74).

**3. What the sources say:**

| Source | Finding | For our test |
|---|---|---|
| Yang, Ishay, Lee 2023, a language model writes facts and an answer set program decides (arXiv 2307.07696; read except appendices E.2–F) | Read sentence by sentence: 1 reading error in 1,000. Whole stories: 21 in 400, among them missed facts, references and swapped names. Faulty labels: 107 in those 1,000 | Several facts per text is where reading fails. The gold must be checked blind |
| Legal reasoning with a solver (arXiv 2606.16118; first half read) | The error "undecided, but called proven" is 12–43 % for models asked directly and 1–13 % with a solver. With the solver, 4 of 5 models still get fewer cases right overall | Include items where a needed fact is **not** stated |
| Raspanti et al. 2025, output grammars (ACL industry 34; main text read) | Grammars help small models most. From 14B on, with examples, they sometimes hurt (Qwen2.5-14B on FOLIO, 5 examples: 0.36 → 0.26) | Ask once without the grammar as well |

None of them tests our notation or a model like Qwen4.

**4. Proposal (not started; needs its own prereg and the user's yes):**
- **Stage 1, one night, only existing sets:** M (320 items) and I5's P (600). M has exactly the worlds of V and T, but two or three facts per sentence, so
  any loss against 319 of 320 comes from the sentences. Our 0.6B readers get 2–20 of 320 right there. Both sets are spent, so stage 1 only decides whether
  stage 2 is worth it.
- **Stage 2, if stage 1 passes:** fresh items by writers of another model family, some with a needed fact left out, with and without the grammar.
- **Use in the product** would still wait for the count in point 2.
