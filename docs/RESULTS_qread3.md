# qread3 stage 1 — results: Qwen4 reads sentences with two or three facts

Prereg: `PREREG_qread3.md` (frozen ca9e6188) with amendment 1 (`PREREG_qread3_AMEND1.md`, ace6894d: new window, the fault-watch rule written out).
Run: window 2, 2026-12-10, 16:01:31Z to 18:12:52Z (`RECORD_qread3_window2.md`). Scored after the coordinator's recount. The coordinator's run and
the author's two runs of `score_qread3.py` gave byte-identical output (sha256 2617a4e0…5d7); the author read nothing before the hashes matched.

## Outcome by the prereg

**Reading: "reads several facts per sentence".** M has 311 of 320 items with every fact exactly right (bar 272; 95 % interval 303.1–315.9). The
control C has 157 of 160 (bar 136), so this is not a prompt fault. The grammar is **not shown to hurt**: F, without the grammar, has 155 of the
same 160 items against M's 154 (one item only without, none only with; exact McNemar p = 1.0). By the prereg the next step is **stage 2: fresh texts
by another model family**, with its own prereg and the user's yes.

| Block | Items | facts_exact | Right verdicts | Bar / role |
|---|---|---|---|---|
| **M** | 320 | **311** | 315 | 272, decides |
| C | 160 | 157 | 158 | 136, control |
| R | 40 | 39 | 39 | repeat of M: 0 of 40 with other facts than M |
| F | 160 | 155 | 156 | without the grammar; M on the same 160: 154 |
| P | 600 | 497 | **583** | gate 580 for right verdicts, decides nothing |

No block had a void attempt. Each was complete on its first attempt.

## Per sentence (M)

| Facts in the sentence | Sentences | Read exactly | Facts left out | Facts too many |
|---|---|---|---|---|
| 1 | 2 | 2 | 0 | 0 |
| 2 | 541 | 536 | 6 | 8 |
| 3 | 694 | 690 | 2 | 4 |

The few errors are spread over both kinds; three facts in a sentence are not harder than two here.

## P: the gate is reached on the count, with no statistical margin

583 of 600 right verdicts against the frozen gate of 580: reached by three items. **The one-sided lower 95 % bound is 0.958, below 580 / 600 = 0.967.**
So the gate is reached on the point count as frozen, but the data do not show that the true rate lies above it. By the prereg ("M reads and P reaches
580") stage 2 goes ahead as planned; this margin is named here so that nobody reads P as more than it is.

Exactly right items in P are only 497 of 600. The lines show where (lines, not items):

| Kind of sentence | right | wrong | nothing read |
|---|---|---|---|
| source | 1,756 | **142** | – |
| author | 585 | 11 | 4 |
| unknown | 1,898 | 0 | – |
| verified | 664 | 0 | – |
| closed | 600 | 0 | – |

**Source sentences carry almost all errors**, as for the 0.6B readers in I5 (FINETUNING_PAPER §5.42). The prereg's limit applies: whether a source is web or
rag changes none of the 600 verdicts, so these errors do not reach the verdicts. That is why right verdicts (583) are far above exact items (497).

## The distance to the 0.6B readers (for the small-model line, not a footnote)

The same 320 items of M, as read by the project's six 0.6B readers (stored answers of C8 and C7; shown beside, not pinned in the prereg):

| Reader | facts_exact of 320 | Right verdicts |
|---|---|---|
| **Qwen4, untrained (this test)** | **311** | **315** |
| C8 s44 / s45 / s46 | 2 / 2 / 3 | 2 / 2 / 7 |
| C7 c7s44 / c7s45 / c7s46 | 4 / 7 / 10 | 9 / 20 / 20 |

The 0.6B readers mostly leave facts out: of 1,082 facts in two-fact sentences they omit 481–710, of 2,082 in three-fact sentences 1,055–1,584.
**The sentences can be read; the small readers cannot read them.** Together with qread2 (one fact per sentence: Qwen4 319 of 320, the 0.6B 22–32 of 160
on V and T), the limit is the small model or its training, not the notation or the sentences. Whether a 0.6B reader *can* learn this is not shown by
either test.

## What this does not show

- Text written outside the project: Claude agents wrote M and P (prereg "What stage 1 cannot show"). That is stage 2.
- Whether Qwen4 invents or overlooks facts in text that does not state them all.
- Text without numbered sentences and fixed names.
- M is mostly one sentence form ("Statement s1, which … and which …, is …"), with familiar words for the facts.

## Run notes and limits

- **Exit code.** The runner's exit code was not captured; the background wait watched only its process. The evidence for a normal end is the
  status line "done" at 18:12:52Z, which the runner prints only on the path that ends with exit 0, and five complete first attempts.
- **Window.** Window 1 was missed without any call (`RECORD_qread3_window1.md`); amendment 1 set window 2 before any call.
- **Fault watch.** 13 probes from 16:02:16Z to 18:04:59Z, none with null log probabilities and no stop. One probe drafted 90 tokens, under the watch's line
  of 100, so that probe could not show the sign.
- **Other load on the server (open).** The VI's stage C used the same server from 15:33Z. Which of the busy slots were stage C is still open: the
  attribution against the VI's journal times has not arrived. The slot log has 130 readings (16:03:15Z–18:12:18Z), with busy slots, own included, as
  follows: 0 → 1 reading, 1 → 56, 2 → 46, 3 → 21, 4 → 6. Load could only have caused a void, and there was none.
- **Known sets.** M and P were used before (C7, I5), and the author has read sentences of both. The added instruction was written after that.
- One run, temperature 0; R repeats 40 of M with no different facts.

## Research for the next step (stage 2), after the result

Read 2026-12-10; for all four papers, **only the abstract or a search summary was read**, not the full text. So these are pointers, not checked claims.

- **Longer texts.** Gajo et al. (ACL 2026 short, arXiv 2604.08752): fine-tuned 7–70B models beat a 124M graph parser on texts with few relations and
  lose clearly above about 18 relations per text. M has about 10 facts per item (3,166 facts over 320 items). **Proposal:** stage 2 should include
  texts with more than 18 facts, and report exact items by the number of facts per text.
- **Who writes the texts.** Wataoka et al. (arXiv 2410.21819) find that judging models favour text with lower perplexity for them, and Panickssery et al.
  (arXiv 2404.13076) find that models rate their own generations higher. A 2026 follow-up disputes the perplexity explanation. Neither paper measures
  extraction. M and P were written by Claude agents and read by a Qwen model, so writer and reader are already of different families. **Proposal:** the
  stage-2 texts should come from a third family, neither Claude nor Qwen, or from people. Report Qwen4's perplexity on them beside M's as a covariate,
  not as a gate.
- **Omissions as their own error class.** The RAMIE paper (arXiv 2411.15700) names omission as an error type in sentences with several entities or
  triples. The scorer already separates omitted from extra facts. Stage 2 should keep that split, because the 0.6B readers fail mostly by omission.
  One reader, c7s46, also adds many facts: 1,047 too many against 1,634 left out.
- **Source sentences** carry 142 of the 153 wrong P lines. They change no verdict, so stage 2 needs no repair for them. But they are where free wording
  still costs exactness. Looking at them is post hoc and does not touch stage 1.

**Correction (2026-12-10, after reading the full texts for the stage-2 prereg, `PREREG_qread3_stage2.md`).** Two statements above were wrong. They
are left as written so the error stays visible.
- **Gajo et al.** The "about 18 relations" is not a per-text crossover. §1 says the parsers win "on texts underlying graphs that on average have more than
  ~18 edges", which is a **dataset average**. enEWT, with a mean of 17.83, is already a parser win (Table 2). The paper reports no per-text curve. The LLMs
  were fine-tuned; only Mistral-7B was also tested untrained.
- **"A 2026 follow-up disputes the perplexity explanation."** No such paper was found in the full-text check. The closest (arXiv 2609.32196) claims
  that post-training barely moves a judge's taste toward predictable writing. That is a different claim, and it was read as an abstract only.
- The other two pointers stand as written: Panickssery et al. measure judging only (summaries), and RAMIE names omission as an error type with no counts.

## Files

The outputs are in the data directory, sha256 in `RECORD_qread3_window2.md`. Score: `score/score_qread3.1.json` = `.2.json` = the coordinator's
`coord/score_coord.json`, sha256 2617a4e0c3951637b6bf4e6379b6a5b7d3f9bc30b7f9d20333c33276fefd45d7. Command (from `research/philosophy/qread3/`,
DATA = the data directory):

```
score_qread3.py DATA/kit41/c7_score/in/kollektiv120.py DATA/kit41/items/eval_c8_V.jsonl DATA/kit41/items/eval_c8_T.jsonl
  DATA/kit41/items/eval_c8_M.jsonl DATA/qread3/in/i5_P.jsonl DATA/qread3/calls_qread3.jsonl DATA/qread3/run DATA/qread2/run/E1.1.jsonl
  DATA/qread3/in/i5_P_answers_run35.jsonl s44=…/answers_M_s44.jsonl s45=… s46=… c7s44=… c7s45=… c7s46=… (DATA/kit41/c7_score/in/)
```

The six reader files are not pinned by the prereg. sha256 (prefix): s44 f670f453, s45 42192bee, s46 1556332e, c7s44 da83090c, c7s45 9d076a8f,
c7s46 bd65bf71.
