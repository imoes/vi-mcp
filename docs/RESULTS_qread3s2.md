# qread3 stage 2: results — Qwen4 reads text by another model family, up to about 40 facts

Prereg: `docs/PREREG_qread3_stage2.md`, frozen 2026-12-10T18:44Z (dcbceff7). Records: `RECORD_qread3s2_texts.md` (texts, audit, calls, D4),
`RECORD_qread3s2_qwen4.md` (the Qwen4 run). All counts below are from `score/score_s2.1.json` = `.2.json`, sha256
a122ff1ef621957e640b38304e06e5ad3515c292bfbde4126ed4f82618f6ca96. The coordinator's independent scoring gave the same sha, before the author read
anything (2026-12-11 18:40:55Z). The author scored twice at 18:42Z, byte-identical, and read only then.

## Decisions

| | Bar (prereg) | Result | Decision |
|---|---|---|---|
| **D1** W (OpenAI `gpt-6.1-sol` via the Codex CLI) on L10 + L20 | ≥ ⌈0.85 n⌉ = 136 of 159 | **159/159** | **reads text of another family** |
| D1 control T on L10 + L20 | ≥ 136 of 160 | 160/160 | control passed |
| **D2** length, L40 vs bar 68 of 80 and vs L10 | "hurts" if below bar, below L10, Fisher p < 0.05 | W 78/80 (p 0.497), T 79/80 (p 1.0), K 76/80 (p 0.120) | **length not shown to hurt** |
| **D3** W vs K (Claude), same worlds | pooled McNemar; "undetermined" below 10 discordant pairs | 6 discordant pairs (W only 4, K only 2, all at L40), p 0.6875 | **undetermined** |
| **D4** Qwen3-1.7B Q8_0, T on L10 + L20 | reads ≥ 136, fails < 80 | 109/160 | **small partly** |
| **D4** Qwen3-4B Q8_0, T on L10 + L20 | as above | 144/160 | **small reads**; on W L10 + L20 only **133/159** (below 136) |

By the prereg, D1 "reads" means stage 2 closes. What follows is the user's decision.

## Qwen4 by writer and rung (deciding worlds)

| Block | Rung | Exact | Right verdicts | Facts left out | Facts too many | Exact sentences by facts per sentence (1 / 2 / 3) |
|---|---|---|---|---|---|---|
| W | L10 | 80/80 | 80 | 0 | 0 | 137/137 · 330/330 · 12/12 |
| W | L20 | 79/79 | 79 | 0 | 0 | 156/156 · 581/581 · 84/84 |
| W | L40 | 78/80 | 79 | 3 | 3 | 128/128 · 962/964 · 366/366 |
| K | L10 | 80/80 | 80 | 0 | 0 | 201/201 · 295/295 · 14/14 |
| K | L20 | 80/80 | 80 | 0 | 0 | 233/233 · 582/582 · 64/64 |
| K | L40 | 76/80 | 78 | 4 | 4 | 401/401 · 1107/1111 · 177/177 |
| T | L10 | 80/80 | 80 | 0 | 0 | 833/833 |
| T | L20 | 80/80 | 80 | 0 | 0 | 1589/1589 |
| T | L40 | 79/80 | 80 | 1 | 1 | 3153/3154 |

- **In all, 712 of 719 deciding items were exact.** No answer was empty, and there were no void attempts.
- **Every error is at L40.** W's and K's wrong sentences all have two facts (W 2 of 964, K 4 of 1,111). T's one wrong sentence has one fact,
  as every T sentence does.
- **Facts left out equal facts too many in every block.** That fits a fact replaced by a wrong one rather than plain omission. This is a
  **hypothesis**: the counts alone do not pair the two.
- **The excluded world** (W, L20, one audit "no") was read exactly. It decides nothing.
- **Exclusions:** W 1 of 240 (L20, "audit fail"), K 0. No rung came near the 20 % limit.

## D4, the small readers (exploratory beyond the T L10 + L20 bar)

| Reader | Block | L10 | L20 | L40 | Right verdicts L10 / L20 / L40 | Left out / too many at L40 |
|---|---|---|---|---|---|---|
| Qwen3-1.7B | T | 70/80 | 39/80 | 0/80 | 74 / 52 / 5 | 451 / 386 |
| Qwen3-1.7B | W | 37/80 | 23/79 | 0/80 | 47 / 29 / 4 | 658 / 398 |
| Qwen3-4B | T | 74/80 | 70/80 | 32/80 | 76 / 78 / 47 | 86 / 85 |
| Qwen3-4B | W | 73/80 | 60/79 | 32/80 | 77 / 67 / 53 | 85 / 59 |

- **Exploratory, not a decision.** The prereg reports D4 per rung, but D2 has no bar for D4.
- **Both small readers collapse at L40.** 1.7B gets 0/80 in T and W; 4B gets 32/80 in both. The scorer's L10-vs-L40 Fisher p values: 1.7B T
  1.2e-34, W 6.1e-14; 4B T 7.8e-13, W 4.3e-12.
- **The per-sentence rate stays high.** 4B T L40: 3054/3154 one-fact sentences exact (96.8 %). Compounded over about 40 facts, a few percent error
  per sentence leaves few items fully exact.
  - This is a **hypothesis** for the shape of the collapse: per-fact errors adding up, not a breakdown at some length. It is not tested here.
  - 4B T L40 has 86 facts left out and 85 too many over 80 items.
- **The writer matters for the small readers; for Qwen4 it is undetermined (D3, 6 discordant pairs).** On W, 1.7B is at 37/80 at L10 against 70/80 on T. Here 4B is 133/159 on W L10 + L20
  against 144/160 on T. Sentences with three facts are read worse: 1.7B W L20 52/84; 4B W L40 302/366.
  - This is not D3 (D3 is Qwen4, W vs K), and no test was preregistered for it. **Exploratory.**

## Predictions (frozen) against the results

| Prediction (author, before data) | Result |
|---|---|
| D1 "reads" 70 % | reads |
| T at L40 at or above its bar 75 % | yes (79/80) |
| W at L40 at or above its bar 45 % | yes (78/80) |
| "Length hurts" in W 40 % | no |
| "The writer's family matters" 20 % (if so, K above W) | undetermined. Of the 6 discordant pairs, 4 favour W. |
| **Qwen3-1.7B "fails" 80 %, "partly" 18 %, "reads" 2 %** | **partly: the prediction missed.** The author expected the trained 0.6B readers' 2–10 of 320 to carry over to an untrained 1.7B. It did not: 109/160 on T L10 + L20. |
| Qwen3-4B "fails" 45 %, "partly" 40 %, "reads" 15 % | reads on T (144/160); on W it would be "partly" (133/159) |

**No falsifier was triggered.** T passed its control. "Length hurts" did not hold for T. K was not above W.

## What this changes

- **The writer-family limit of stage 1 is lifted for Qwen4, within this format.** Stage 1 used only Claude-written text. Qwen4 read text by an OpenAI
  model just as exactly: 159/159 on L10 + L20, 237/239 over all rungs.
- **The length bound is pushed from about 22 to about 40 facts per item for Qwen4.** No L40 block fell below its bar. The L40 worlds have 36–44 facts (mean 39; L20: 18–22, mean 19.9, counted from `worlds.jsonl` by the coordinator).
- **The distance question from stage 1 sharpens.** An untrained Qwen3-4B already reads short code-rendered text at the bar, which the trained 0.6B
  readers did not come near (22–32 of 160 on C8's sets; the 0.6B readers were not run on stage 2's worlds). The gap opens with length and with free writing: 4B T L40 is 32/80, and 4B W L10 + L20 is 133/159.
  - **Hypothesis**, not a stage-2 result: the trained 0.6B readers' failure is more about model size and length than about the task itself. A small
    reader would profit from shorter units, for example one call per sentence or per window of sentences. That design was not tested.

## Limits

- **Format.** Numbered sentences, identifiers kept verbatim, one to three facts per sentence. Text without that form was not tested.
- **One writer per family, one prompt, one reader run** at temperature 0. W is "OpenAI's model inside the Codex agent" (about 32,000 tokens of agent
  context), not the bare model. The reader's five examples are Claude-written.
- **The audit is Claude's.** For K it is a self-review. Only 1 world was excluded, and it was read exactly, so the exclusions cannot carry the result.
- **D3 has little power.** Qwen4 makes almost no errors, so only 6 discordant pairs exist. Nothing is claimed either way.
- **The Qwen4 GGUF is not pinned by sha256.** The reader is identified by alias `qwen4-35b-a3b`, build `b12977-1579b0254` and 4 slots, as in stage 1.
  `model_path` is recorded as an unpinned input (coordinator's decision: no 20 GB read on the production host).
- **Slot 3 at the pre-start.** It was held by an unknown client from 16:01 to 16:05Z, with two probe timeouts, and the run started on 3 answering
  slots. A re-probe at 16:06:55Z was clean on all 4. The runner sends one request at a time to any free slot.
- **D4 server build.** D4 ran on `b12973`, not `b12977` (no CUDA image exists for b12977). The four commits between them do not touch CUDA,
  sampling or the grammar. The 4B server used 2 slots, not 4, so that the context per slot stayed at 6144.
- **A scorer trap, a code defect: nothing may disappear silently.** `score_s2.py` reads `TEXTS_DIR/audit.jsonl`, and its `rows()` returns an empty
  list for a missing file, without a warning.
  - `texts_s2.py audit-read` writes `audit.jsonl` into the audit batches directory. So the layout the frozen docstring names ("TEXTS_DIR holds …
    audit.jsonl") was never produced.
  - Run with `texts/` as given, the audit is lost and W and K count as 80/80 excluded at every rung. The coordinator's first run did exactly that
    (output a9bb17b2…, D1 "not measurable").
  - The valid scoring used a view directory: symlinks to every `texts/*` file plus `audit.jsonl` (10e352c6…) from `audit_batches/`. No data file was
    changed.
  - `failed_W.jsonl` does not exist and is read as empty in the same way. That is harmless here only because all 240 W texts passed the code check
    (`texts_W.jsonl` has 240 lines).
  - Frozen code is not changed. A later stage must make `rows()` refuse a missing file.

## How to reproduce

From `research/philosophy/qread3s2/`, DATA = the data directory, VIEW = DATA/qread3s2/score/view as above:

```
score_s2.py DATA/kit41/c7_score/in/kollektiv120.py VIEW DATA/qread3s2/run_qwen4 1p7b=DATA/qread3s2/d4_1p7b 4b=DATA/qread3s2/d4_4b
```

- `kollektiv120.py` sha256 e5e6a546… (v0.66.0).
- Python 3.12 with clingo; OMP 4. Exit 0, stderr empty, output a122ff1e….
