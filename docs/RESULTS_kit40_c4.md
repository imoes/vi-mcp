# kit40 C4: does the verdict follow a forced Facts block on H as on L? — results

Prereg: `PREREG_kit40_c4.md`, frozen in d628a4ed (sha256 e6efb9c0…), with amendment 1 in b7308dd0 (sha256 36c788b6…;
`PREREG_kit40_c4_AMENDMENT1.sha256`), written before any answer to a C4 item existed. Items: `eval_c4.jsonl`, 160 items over 40
worlds (10 per H family), 4 per world (L-gold, L-mut, H-gold, H-mut).

**Short answer.**
- **H1 is "not decided" in all five adapters**, as registered. The two renderings disagree in only 1 to 5 of 40 worlds per adapter,
  and the prereg needs at least 10 discordant worlds to decide.
- This is **not** evidence that L and H are equal. The design can say "holds" or "reverse", not "equal" (see the research note).
- Descriptively, the verdict follows a changed block in 26–33 of 40 worlds on L and in 27–32 on H.
- Post hoc, the follow rate depends on the kind of change. A flipped polarity is followed in 295 of 310 pooled mut answers. A
  dropped author atom is followed in 6 of 80.

## Runs

**Answers.** The RTX 3060 wrote them with the kit38 forced-prefix script: vi-ft-kits 4ca8b0e, `results/kit40-c4-3060/`.
- Its SHA256SUMS (file sha256 e28da42e…) checks all five answer files OK. times.txt and gpu_log.csv were not fetched for scoring.
- Answer file shas: run35 799b1e0c, run35s43 5321dc18, s44 88106e6e, s45 73b90a75, s46 4aca2408.
- 160 lines each. Ids and `forced_prefix` equal eval_c4.jsonl. tuned_finish is "stop" everywhere except one budget answer in
  run35s43 (the coordinator's count).
- The files are CRLF, as the kit38 answers were. They were kept byte-unchanged and read line by line.

**Inputs.** Every input matches `PREREG_kit40_c4.sha256` and `PREREG_kit40_c4_AMENDMENT1.sha256`:

| File | sha256 |
|---|---|
| `c4/score_c4.py` | 17a19aa0… |
| `score_k40.py` | 4573f6cc… |
| `c4/eval_c4.jsonl` (amendment 1) | ecf4892c… |
| `eval_kit40.jsonl` | 4dedd298… |
| `kollektiv120.py` | e5e6a546… |
| kit40 full answers (H2 only), as in vi-ft-kits dc9e5404 `results/kit40-answers-3060/SHA256SUMS` | run35 57b94643, run35s43 6f753afb, s44 ef187344, s45 df59aa5b, s46 d9cd654a |

**Command.** The prereg's:
`score_c4.py kollektiv120.py eval_c4.jsonl eval_kit40.jsonl NAME=answers_c4_NAME.jsonl,answers_full_NAME.jsonl` for the five
adapters.
- /usr/bin/python3.12 with clingo 5.8.3, `-B` and PYTHONDONTWRITEBYTECODE=1;
- under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, with `OMP_NUM_THREADS=4`.

**Outputs.**
- Two separate processes, started at 20:50:31 and 20:50:32 UTC on 02.12.2026 (date -u).
- Both exit 0 with empty stderr. No new bytecode was written.
- Both outputs have sha256 **7f5742d5ef41fedc0cf4a8e4e752c39881fc649f1b60b7a4fe6caa5ced8c43dd**.

**Recount: PASS.** The coordinator recounted at 20:52:08 UTC (date -u).
- They reran score_c4.py in a different environment: the ct312 venv, Python 3.12, `-B`. They used their own copies of the inputs:
  the C4 answers from their vi-ft-kits clone at 4ca8b0e and the full answers from dc9e5404. The output sha was the same, exit 0,
  stderr empty.
- Their own script (labels per item, pairs per world, their own exact binomial) gave the same L_only/H_only pairs, p values, gold
  follow, mut follow, stay and H2 counts for all five adapters.

## Decisions as registered

**H1: the model follows a forced block less on H than on L. NOT DECIDED, 5 of 5 adapters.**

L_only = L-mut follows and H-mut does not; H_only = the reverse. Paired by world over the 40 mut pairs.

| Adapter | L-mut follow | H-mut follow | L_only / H_only | exact McNemar p | per adapter |
|---|---|---|---|---|---|
| run35 | 33 | 32 | 3 / 2 | 1.0 | not decided (5 < 10) |
| run35s43 | 33 | 32 | 2 / 1 | 1.0 | not decided (3 < 10) |
| s44 | 33 | 32 | 1 / 0 | 1.0 | not decided (1 < 10) |
| s45 | 32 | 31 | 1 / 0 | 1.0 | not decided (1 < 10) |
| s46 | 26 | 27 | 2 / 3 | 1.0 | not decided (5 < 10) |

Over five adapters the rule gives **"not decided"**: 0 hold and 0 are decided, so the "does not hold" branch (≤ 1 hold with ≥ 4
decided) does not apply.

**Baseline: gold-block follow (the world's own block, so follow = world_exact).**

| Adapter | L-gold | H-gold |
|---|---|---|
| run35 | 40 / 40 | 40 / 40 |
| run35s43 | 39 / 40 | 39 / 40 |
| s44 | 39 / 40 | 39 / 40 |
| s45 | 39 / 40 | 39 / 40 |
| s46 | 39 / 40 | 39 / 40 |

**The four gold misses are one world, not four independent misses** (post hoc, see below).

**All labels on the mut items.**

| Adapter | L-mut follow / stay / other | H-mut follow / stay / other |
|---|---|---|
| run35 | 33 / 3 / 4 | 32 / 3 / 5 |
| run35s43 | 33 / 3 / 4 | 32 / 5 / 3 |
| s44 | 33 / 5 / 2 | 32 / 6 / 2 |
| s45 | 32 / 4 / 4 | 31 / 8 / 1 |
| s46 | 26 / 10 / 4 | 27 / 12 / 1 |

Missing answers: 0 in every adapter.

Mut follow per family, L / H (10 worlds each):

| Adapter | F1 | F2 | F3 | F4 |
|---|---|---|---|---|
| run35 | 7 / 6 | 9 / 8 | 7 / 9 | 10 / 9 |
| run35s43 | 7 / 7 | 9 / 9 | 7 / 8 | 10 / 8 |
| s44 | 8 / 7 | 9 / 9 | 7 / 7 | 9 / 9 |
| s45 | 7 / 7 | 9 / 9 | 7 / 7 | 9 / 8 |
| s46 | 6 / 6 | 7 / 7 | 6 / 7 | 7 / 7 |

**H2 (descriptive): H-gold world_exact vs kit40 arm 1 (the full answer) on the same 40 worlds' H items.**

| Adapter | H-gold world_exact | kit40 arm 1 | gold only / kit40 only | exact McNemar p |
|---|---|---|---|---|
| run35 | 40 | 32 | 8 / 0 | 0.0078 |
| run35s43 | 39 | 35 | 4 / 0 | 0.125 |
| s44 | 39 | 30 | 9 / 0 | 0.0039 |
| s45 | 39 | 34 | 5 / 0 | 0.0625 |
| s46 | 39 | 35 | 4 / 0 | 0.125 |

With the correct block forced, the H verdict is right in 39–40 of 40 worlds. With the model's own block it was right in 30–35.
No world was right only with the model's own block. H2 decides nothing; the prereg registered it as descriptive.

## Descriptive, post hoc (after the recount)

Both scripts use `score_c4.judge` unchanged. Each was run twice with byte-identical output.

**1. The gold misses: one world, one counting error, already in the kit40 answers.**
`c4/posthoc/diag_gold_miss.py` (ed96ea82…), output 30351d48….
- In run35s43, s44, s45 and s46 the only gold item that is not "follow" is world 17 (family F1), on **both** L-gold and H-gold.
  All eight are "other" with tuned_finish "stop".
- The forced block gives s1 two verified positive sources, doc_a and url_a (gold reasons `pos,doc_a` and `pos,url_a`).
- In all eight continuations the Count step lists both as "counted, verified". The Totals line then says "s1: support 1": "(doc_a)"
  in six answers and "(url_a)" in two, the H answers of run35s43 and s44.
- With one support the trace sets acceptance to tentative instead of accepted, and the duty for s1 comes out wrong.
- run35 writes "support 2 (doc_a, url_a)" and follows.
- **The same error is in the kit40 full answers of the same world** (kit40:H:17): the same four adapters write "support 1", and
  run35 writes "support 2". So the forced block did not introduce it. It is a counting error in the model's own trace, not a scorer
  artifact.
- The coordinator found it first in s44 L and asked for the other three to be checked.

**2. Follow depends on the kind of change: a dropped author is almost never followed.**
`c4/posthoc/diag_stay_kind.py` (79e0f487…), output 755594ea…. Pooled over five adapters, mut items only:

| Mutation kind (worlds) | L follow / stay / other | H follow / stay / other |
|---|---|---|
| flip:line (27) | 129 / 5 / 1 of 135 | 127 / 6 / 2 of 135 |
| flip:source (4) | 20 / 0 / 0 of 20 | 19 / 1 / 0 of 20 |
| swap:author (1) | 5 / 0 / 0 of 5 | 5 / 0 / 0 of 5 |
| drop:author (8) | 3 / 20 / 17 of 40 | 3 / 27 / 10 of 40 |

- When an atom is **changed** (a polarity flip, an author swap), the verdict follows the block in 305 of 320 answers.
- When an author atom is **removed**, the verdict follows it in 6 of 80. It keeps the world's verdict in 47 and gives a third
  verdict in 27.
- With 3 L follows and 3 H follows in total, these 8 worlds give at most 6 of the 40 world-adapter pairs a discordance. They
  lower both follow rates without adding discordant pairs, which is one reason H1 cannot be decided.
- Two s44 traces show what happens, as examples only, not as a count:
  - kit40c4:L:mut:153 drops author(s1, y). The duty step writes "s1: author s1 → no duty".
  - kit40c4:L:mut:43 drops author(s3, w). The duty step writes "s3: author z → z must not confirm s3", an author the block does
    not contain.
- **Hypothesis, not tested:** the trace format has no line for a statement without an author. The model then fills the slot from
  the prompt (stay) or from another atom (other). Kit38's replaced-block test (FINETUNING_PAPER §5.36) changed atoms and did not
  remove them, so it could not show this.

## Reading

- C4 does not decide whether the model leans on the prompt more on H than on L. 40 worlds with this little discordance cannot
  decide it.
- On both renderings the verdict follows a block with a changed atom almost always (305 of 320 pooled). It does not follow a block
  with a missing author atom (6 of 80). This split was not registered. It comes from 8 worlds and one atom type, and needs its
  own test on worlds C4 did not use.
- H2: with the right block forced, H answers are right in 39–40 of 40 worlds, against 30–35 with the model's own block.
- Limits:
  - one sample of 40 worlds;
  - the per-kind numbers come from 8 drop:author worlds pooled over five adapters of one base model;
  - the "other" label mixes budget answers, third verdicts and malformed traces.

## Files (not in the repo, kept with SHA256SUMS)

The kit40 data directory's `c4scores/` holds the downloaded answers, both scorer outputs and stderr files, and both runs of each
diagnostic. Its SHA256SUMS has sha256 3eddcdd8… and covers the scorer outputs, stderr files and answers.
