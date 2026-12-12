# RESULT Z1: a reader that knows the question, Qwen arm (09.12.2026)

Prereg: PREREG_Z1_qread.md (d572d48f, frozen before any training step). Run: z1_slot_qread.sh on the RTX 3070 host, 00:39:02Z to 04:50:10Z ("QWEN ARM DONE"). The span arm (T) ended at 05:30:12Z ("ALL DONE"). Its numbers are in §3b and cannot change the outcome (prereg §4).

**Outcome: PASS at exactly 660 of 1,000, with control (a) failed: "PASS, reading not shown" (prereg §5).** Recounted by the coordinator before I read anything (z1_gate_coord.json, sha256 77824272…6480); my copy of it gives the same numbers.

## 1. Run
| step | log line (slot_qread.log, sha256 d529ad21…) |
|---|---|
| smoke | 300 rows, 148 s, memory peak 3,757 MiB |
| training | 2 epochs, exit 0 at 04:31:26Z, 13,763 s |
| adapter | sha256 b1ea8b8d1131cedbe507721d0f44329a987afe786c3354959bf86ff4990102da |
| gate read | 1,000 questions, 965 s, exit 0 (0.96 s and 36.9 answer tokens per question) |
| control reads | a 36 s, b 53 s, c 70 s, all exit 0 |

Reads (sha256): gate.jsonl 5b0e50fa…, a.jsonl 03d1eacc…, b.jsonl f8e22d9f…, c.jsonl c006e575…. The model after the last step was used; nothing was chosen on any question.

## 2. Gate: the 1,000 spent chain questions of fresh4 to fresh7
| line | compositional (500) | inference (500) | all (1,000) | gained over S1 | lost |
|---|---|---|---|---|---|
| S1 (today's best) | 261 | 310 | **571** | – | – |
| **N** (decides) | 303 | 357 | **660** | 140 | 51 |
| N without S1 | 291 | 340 | 631 | 140 | 80 |

- **The bar is 660, so N passes with no margin at all. One question fewer would be STOP.** Before the run I gave PASS about 2 in 5 and expected about 650 (610–690). The prereg (§4) says that 660 gives about 2 in 3 for the goal
  on a fresh test of 800 by chance alone, and about 4 in 5 would need about 675. A fall like S1's chain share from fresh4–6 to fresh7 (3 points) would miss the goal. These are estimates, not measurements.
- Facts: 1,990 written, 1,947 kept (object in the gold paragraphs), two kept in 948 questions. 101 questions fell back to S1's answer. One read stopped in a loop.
- S1's 571 matches the prereg. N wrote 286 wrong answers, S1 256.
- **The coordinator's own check** (qr_own.py, its own chain rule, strict EM without aliases) gives 598 for "N without S1". Of the 63 questions the runtime counts right and that check does not, 58 are official alias matches with the same prediction
  ("Memphis" for "Memphis, Tennessee") and 5 are questions where its parser gave no answer. Of the 30 the other way round, today's program gives no answer and S1 decides. No counting fault was found.

## 3. Controls (N's own answer, without S1)
| control | measured | bar | held? | S1 simulated |
|---|---|---|---|---|
| (a) 47 questions, the bridge person gets another first name in paragraph 1 | **21 of the 32 right unaltered still give the old answer** | at most a third (10.7) | **no** | 0 of 32 |
| (b) 100 questions without paragraphs | 0 right (83 without an answer) | at most 20 | yes | – |
| (c) 87 questions without the first paragraph | 22 of the 47 right with both still give the old answer | at most half (23.5) | yes, by one question | 0 of 45 |

**My prediction was the other way round:** I expected (c) to fail and called (a) open. (c) held by one question; (a) failed clearly.

**What the model does in (a)**, post hoc (qread_ctl_a.py). The coordinator recounted the table with its own code and got the same numbers. The table counts the 32 questions that were right unaltered:

| first fact | then | questions | answer |
|---|---|---|---|
| the new name, as printed in paragraph 1 | stops after the first fact | 11 | none (right) |
| the new name | writes paragraph 2's fact with the new name as subject | 13 | the old answer |
| the old name | – | 8 | the old answer |

In all 8 the old full name stands only in the bridge person's own paragraph (the unaltered one), in its title or its text. It never stands in the altered paragraph. So the model took the name from there.

**Correction (09.12.2026):** the first version of this file said "in 6 of the 8 the old full name stands in paragraph 2". That check looked only at the text, not at the title. It also numbered the paragraphs in the order of the ten context paragraphs, which is not the order of the hops. Counting title and text in the unaltered paragraph gives 8 of 8. The coordinator checked a looser condition, the old full name in any gold paragraph, and also found 8 of 8.

Example: "Pages Of Life" is directed by "Glenn Migliar" in paragraph 1, and paragraph 2 is about Adelqui Migliar. The model writes `director("Pages Of Life (Film)", "Glenn Migliar")` and then `place_of_birth("Glenn Migliar", "Concepción")`.

**So the model reads the first fact; it does not check that paragraph 2 is about the same person.** That is what the outputs show. **Why it does so is a hypothesis and has not been tested:** the target format makes the second subject equal to the first object, so the model may have learned to carry the name across. With only gold
paragraphs the link holds almost always, which is why this costs nothing in the gate. It is also why the gate number alone does not show reading: control (a) is the only one built to catch this, and it caught it.

## 3b. The span arm T (comparison only)
Run: span_train exit 0 at 05:29:25Z (2,355 s), span model sha256 958af523…; span_gate and span_a/b/c exit 0; ALL DONE 05:30:12Z, peak memory 6,395 MiB.

Reads (sha256): span_gate.jsonl 230e9de0…, span_a 3dbc55d6…, span_b 80647dab…, span_c c4a1d1c3…. The coordinator recounted them before I read anything (z1_gate_coord_T.json, sha256 2c51cf87…1e51, at HEAD 92e7ca73). In that run N's per-question results are identical to the first run.

| line | compositional (500) | inference (500) | all (1,000) | gained over S1 | lost |
|---|---|---|---|---|---|
| S1 | 261 | 310 | 571 | – | – |
| N | 303 | 357 | 660 | 140 | 51 |
| **T** (span; where it gives none, S1's answer) | 349 | 381 | **730** | 197 | 38 |

- **T is 70 questions ahead of N.** Both right: 613. Only T: 117. Only N: 47. Neither: 223.
- I predicted T "about the same or slightly higher". It is clearly higher.
- **T's controls, reported only (no bar applies to T):**

  | control | T still gives the old answer |
  |---|---|
  | (a) | 23 of 36 |
  | (b) | 0 of 66 |
  | (c) | 48 of 59 |

  On (c) T shows reading even less than N (22 of 47). Without the first paragraph it still takes its span from the second one.

  (b) says little for T: a span model without text has nothing to point at.
- **The outcome stays as it is** (prereg §4: T cannot change it).
- **Open for the user, not for this file:** should a span reader like T count for Z1? The coordinator relays that question.

## 4. What this means
- The reader that knows the question brings the 1,000 spent chain questions from 571 to 660 right. Without S1 to fall back on it gives 631, which is also above S1.
- It passes the gate exactly at the bar. Control (a) fails, so the result is "PASS, reading not shown". The fresh test of 800 questions is put to the user only with that result in hand (prereg §5). It needs the user's own yes and its own prereg. Neither exists yet.
- The span arm (T, deberta-v3-base-squad2 on the same rows) has 730. It is a comparison only (§3b). That a reader that knows the question but writes no facts does better than N is the strongest number of this run. What follows from it is the user's decision.

## 5. Limits
- One seed, one setting. The gate sets are spent: their misses were read and led to this idea, though no row or setting was fitted to them.
- Only gold paragraphs, in Z1 as in every arm. Control (a) shows what happens when the second paragraph is about another person; with all ten paragraphs that would happen more often (hypothesis, not measured).
- The breakdown of (a) in §3 is post hoc. The coordinator recounted it. The explanation given for it is a hypothesis.

## 6. The user's decisions (09.12.2026, relayed by the coordinator, 08:57:57Z by date -u)
"1 nein, 2 nein":
1. **No fresh test of 800.** The reserved set dev_fresh8_800.json (d471df7f…) stays unread and reserved. The question-blind twin is not run either.
2. **A span reader without facts (T) does not count for Z1.**

**So Z1 is not reached.** The question-aware reader stops at "PASS, reading not shown" on spent questions. Z1's best confirmed result stays S1 with 604 of 800 = 75.5 % on fresh7 (RESULT_Z1_fresh7.md). No new Z1 step without a draft, the coordinator's check and the user's yes.

**Correction (10.12.2026, 09:46 UTC by date -u; relayed by the coordinator):** §6 above said "So Z1 is not reached" as if Z1 had ended. That was wrong. The user's "1 nein, 2 nein" only declined the fresh test of this reader and declined counting the span reader. **Z1 stays open.** The user's decision for Z1 is "recherchieren, Wissen aufbauen und umsetzen". What still holds: Z1 is not reached *yet*; the best confirmed result is S1 with 604 of 800; dev_fresh8_800.json stays unread and reserved.
