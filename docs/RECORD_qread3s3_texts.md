# Run record — qread3 stage 3: worlds, W texts, audit and call file

Prereg: `docs/PREREG_qread3_stage3.md`, FROZEN 2026-12-12T12:28:44Z (commit be54a443, sha256 0ba6b09b…), with amendment 1
(`docs/PREREG_qread3_stage3_AMEND1.md`, commit 29bb3fbe, sha256 40f1578f…, checked by the coordinator before the draw). This record is written
after the texts, the audit and the call file exist and **before the first reader call** (prereg, "Order", steps 2–6). All times are UTC,
from `date -u` or from the program logs.

## Interpreter (amendment 1)

Every program of this stage runs under CPython 3.12 with the clingo 5.8.3 of the project's virtual environment on the path, and **without
`-I`**:

```
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 \
  env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<vi-mcp>/.venv/lib/python3.12/site-packages \
  python3.12 -B <program> ...
```

`-I` drops `PYTHONPATH`, so clingo is missing. Since amendment 1, `make_worlds_s3.py` then refuses with exit 2, and the stage 3 wrapper of
`worlds()` stops with exit 3 after 1,000 failed verdicts instead of drawing forever.

## Steps and outcome

| Step | When | Outcome |
|---|---|---|
| 2. `make_worlds_s3.py` (real draw) | 12:49:32Z – 12:49:33Z, exit 0 | equal to the three dry runs: worlds c98b1ce6…, texts_T 857c83aa…, prompts 7ebe6828…; `skipped`: excluded 0, repeated 0, **verdict_failed 0**; 758 keys of stage 2 excluded |
| 3. W writes (`write_w_s2.py`, 4 calls at a time) | 12:49:46Z – 13:07:41Z, exit 0 | 240 of 240 worlds passed the code check at **attempt 1**; no `failed_W.jsonl`; W sentences L10 479, L20 827, L40 1,446 |
| 4. Audit (4 Claude subagents, 60 texts each), `audit-read` | spawned about 13:08Z, `audit-read` 13:11:40Z | 240 decided, 0 unreadable, `audit_retry.txt` empty (0 bytes): W 238 pass, 2 fail |
| 5. `make_calls_s3.py` | 13:12:20Z, exit 0 | `calls_s3.jsonl` 33,852 lines (24 pilot + 33,828 main), sha256 a1277281… |

**Determinism check of step 5.** I ran `make_calls_s3.py` a second time on the same inputs into a separate directory. It printed and wrote
the same sha256 (a1277281…); the copy was then deleted.

**W's tool use.** The 240 event files of the W calls contain, counted with `grep -o '"type":"…"' | sort | uniq -c`: 240 `thread.started`,
240 `turn.started`, 240 `item.completed`, 240 `agent_message`, 240 `turn.completed`, and no other item type. No call ran a command or read a
file.

## Call counts per arm

| Arm | Calls | T L10 / L20 / L40 | W L10 / L20 / L40 | Mean prompt (characters) |
|---|---|---|---|---|
| A (whole text, one call) | 480 | 80 / 80 / 80 | 80 / 80 / 80 | 7,690 |
| S (one call per sentence) | 8,327 | 834 / 1,592 / 3,149 | 479 / 827 / 1,446 | 6,666 |
| V (windows of 3, one call per window) | 8,327 | 834 / 1,592 / 3,149 | 479 / 827 / 1,446 | 6,790 |
| C1 (per sentence, example order o1) | 8,327 | as S | as S | 6,666 |
| C2 (per sentence, example order o2) | 8,327 | as S | as S | 6,666 |
| R (40 seeded repeats of A) | 40 | | | 7,531 |
| Pilot | 24 | 4 from stage 1, 10 S on spent stage 2 T texts, 10 V on spent stage 2 W texts | | |

Total per reader: 33,852 calls. The prereg estimated about 33,900. C's orders, from `ORDER_SEED` 51213: o0 = [0, 1, 2, 3, 4] (= S),
o1 = [0, 2, 4, 3, 1], o2 = [2, 4, 0, 3, 1].

## Audit exclusions and the measurability check

Two W worlds fail the audit. Both are read anyway and reported apart (prereg, as in stage 2).

| Writer–rung | Excluded | Share | n_deciding | Bar ⌈0.85 n⌉ |
|---|---|---|---|---|
| W L10 | 1 (`s3:L10:55`) | 1.25 % | 79 | together with L20: n = 159, bar 136 |
| W L20 | 0 | 0 % | 80 | (see L10) |
| W L40 | 1 (`s3:L40:20`) | 1.25 % | 79 | 68 |
| T (all rungs) | 0 | 0 % | 80 each | T bars fixed: L10+L20 136/160, L40 68/80 |

**Not measurable** (more than 20 % of a rung's 80 excluded; checked first): no cell comes near it; the largest share is 1.25 %. No cell has
n < 40, so none is "undetermined".

The two failing sentences, with the facts they are meant to state and the auditor's reason:

1. `s3:L10:55`, sentence 5, facts `line(s2, pos, fam_c, x); line(s2, neg, fam_a, y)`: "For s2, x provides evidence from fam_c, while y
   provides evidence against it from fam_a." Reason: x's polarity is not stated; "For s2," only names the topic. This is the same class
   as stage 2's one exclusion (`s2:L20:14`). I read the sentence and agree.
2. `s3:L40:20`, sentence 1, facts `author(s1, w); line(s1, pos, fam_d, w); closed(s1)`: "w made s1, supplied evidence for it from fam_d,
   and has a complete evidence record for s1." Reason: the sentence makes the completeness a property of w, while `closed(s1)` says that
   the evidence about s1 is complete. I read the sentence and agree.

**The auditors were not consistent on one sentence class.** `s3:L40:59`, sentence 8, facts
`author(s3, w); line(s3, neg, fam_c, w); closed(s3)`: "w made s3, supplies evidence against s3 from fam_c, and has no more evidence to await
about s3." It has the structure of `s3:L40:20` (w is the subject of the completeness), and another auditor passed it, naming it a borderline
reading. The frozen rule is that the audit's verdict decides, so `s3:L40:59` stays in. The bar this could move: W L40 has n_deciding 79,
bar 68. If `s3:L40:59` were also excluded, it would be n 78, bar 67. Scoring reports this as a named sensitivity line, not as a second
primary result.

The auditors named further borderline readings they passed. "The evidence for s1 is complete" was read as `closed(s1)` (three auditors).
"for which w provides evidence" was read as stating the polarity (`s3:L40:30`, sentence 15).

## Who wrote and who checked

- **W:** OpenAI `gpt-6.1-sol` through `codex-cli 0.169.0` (the version line of `write_w.log`). The exact command is the prereg's:
  `codex exec --ignore-user-config --ignore-rules --ephemeral --skip-git-repo-check -s read-only -m gpt-6.1-sol --json -C <empty dir> -o <file> -`.
  Each call ran in its own new empty directory, and the event and last-message files of all 240 calls are kept (720 entries in `w_work/`).
- **The audit:** 4 Claude subagents (agent type general-purpose) on the model of this session, **Claude Opus 5.5 (`claude-opus-5-5`)**. No
  Fable model was used. Each subagent had its own directory with only `batch.jsonl` (prompts) and an empty `replies/`, and was told to
  write only `replies/<n>.txt` and to run no scripts.
- **The audit was blind to the keys.** The batches from `texts_s2.py audit-batches` carry keys like `W|s3:L10:2`. The subagents got only
  the prompts (`assemble_replies_s2.py hand`), and the replies were mapped back by line number (`assemble_replies_s2.py key`: 240 written,
  none missing). In this stage all texts are W, so the blinding hides the world id, not the writer.
- **A rule break by one auditor, without effect.** The auditor of batch 3 reported that it tried once to write ten reply files with a
  shell loop, which its brief forbade. The permission check blocked it, and it wrote those files with the Write tool. Its replies are
  complete (60 of 60).

## sha256 of every file (data directory `qread3s3/`, outside the repository)

```
c98b1ce685ce72e37193dd377548f4f259c78dcb5ce1971e30b2f033b03481a0  texts/worlds.jsonl
857c83aade5b7616a151b05407e767b634677721e7f6ebf2c18f497a7e79ff9c  texts/texts_T.jsonl
7ebe6828600b5db5c6eb471e66df18665d21d66e63cf14daa03342925cd67f9f  texts/prompts.jsonl
c802a144cda54e967c2603ae6f75269c2a5ea455c82fcaff6ba4b870e7e53b9d  texts/replies_W.jsonl
40f869bde81ad76f54440c65e51991f72ae61e5875e89cd6a5ff8600ba194231  texts/texts_W.jsonl
7a32d26b6076e7e5451de3dc60947959def9838c8b77adbbfbba208f9959ff91  texts/audit.jsonl (copy of audit_batches/audit.jsonl)
74f16f2dda36476905d1f4b183c98b40617defbb0daedca5cb81ca13e41b603f  audit_replies_1.jsonl
6c2bf49c1389535f4a883e2a3f6556c7895690bd23557b9b667627e27e4a5713  audit_batches/audit_batch_0.jsonl
ce354c2f36d3a6b9aea2cb7cf0a216c631af0a263aec32e4d408c232b3eb87f3  audit_batches/audit_batch_1.jsonl
de0e524a5d74eaee4cafc98186f57a272e6e2a04314cefbcb44790aea63db141  audit_batches/audit_batch_2.jsonl
d270304cc238d0cbe30922991041932cf9a915c82f3eb147a658c1ef244791ba  audit_batches/audit_batch_3.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  audit_batches/audit_retry.txt (empty)
a127728117f34c79b8bf332edfbefde91484570064b38fe9e985c1ae3a919b16  calls/calls_s3.jsonl
41f08d62e807d7dd72dd0d1230ddcb1a0e00dacba861dda1b159096ebbe591f9  make_worlds_s3.out
f48f42f35d06e313701c25d0caff62aadd998e825dcd95212dd66a7f34a956ea  write_w.log
```

Inputs of `make_calls_s3.py` from earlier stages (pinned):

```
8430d318c90313d9cbc64450f5472384e5c9681ed3c6bb4345df042cd7c4a643  qread3/calls_qread3.jsonl (stage 1 calls, pilot source)
cb5275d12cc0bfc31a44e27d0e25460c2dafb71c989c863d997cc6df777c0284  qread3s2/texts/texts_T.jsonl (spent, pilot S)
060632db1cf6592b0d1a53668b36ae6baba326c976d827ec445406b609cfb939  qread3s2/texts/texts_W.jsonl (spent, pilot V)
fa133b54483c59b52f5aa7d03ef1ad39a97da36a23ac32435f7b453e9c6dd3b2  qread3s2/texts/worlds.jsonl (excluded from the draw)
```

## Next (not done yet)

Step 7, a 3070 slot from the coordinator: the 4B reader first, then the 1.7B, each with the pilot before its main run (`run_s3.py`). The
servers, image and flags are the prereg's. Scoring follows only after both runs, and the coordinator scores first.
