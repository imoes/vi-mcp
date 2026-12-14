# Run record — qread3 stage 4: worlds, W texts, audit and call file

Prereg: `docs/PREREG_qread3_stage4.md`, FROZEN at commit c6b56692 (sha256 2336555d…, pin list `PREREG_qread3_stage4.sha256` 07b5f42a…,
splitter `split_s4.py` ef9fe91e…). The coordinator checked the frozen version and reproduced the dry draw and the tests in a clean worktree
of its own (`test_s4.py`: ALL 68 PASSED; its `date -u` 09:45:31Z). This record is written after the texts, the audit and the call file exist
and **before the first reader call** (prereg, "Run", steps 3–6). All times are UTC, from `date -u` or from the program logs.

## Interpreter

As in stage 3 (amendment 1 there), every program runs without `-I`:

```
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 \
  env OMP_NUM_THREADS=4 PYTHONPATH=<vi-mcp>/.venv/lib/python3.12/site-packages \
  /usr/bin/python3.12 -B <program> ...
```

The test's 13 arguments, which the prereg does not list (they are in the docstring of `test_s4.py`), in order: kollektiv 1.2.0 package,
eval V, eval T, eval M, eval N, i5 P, stage 2 worlds, stage 3 worlds, stage 2 texts_T, stage 2 texts_W, stage 3 texts_T, stage 1 call
file, dry-draw directory. `make_worlds_s4.py` takes the first eight and an output directory.

## Steps and outcome

| Step | When | Outcome |
|---|---|---|
| 3. `make_worlds_s4.py` (real draw, from HEAD c6b56692) | 09:43:25Z – 09:43:26Z, exit 0 | worlds 99a600d4…, prompts dccabdb9… = the dry run's pins; the printed account is byte-identical to the dry run's (`diff` empty; both df2a31e1…): 5,628 T sentences unchanged by the splitter, 998 keys excluded, 0 excluded / repeated / failed verdicts |
| 4a. W writes (`write_w_s2.py`, 4 calls at a time) | 09:44:07Z – 10:01:51Z, exit 0 | 240 of 240 worlds written; 239 passed the code check at attempt 1, `s4:L20:65` at attempt 2 (attempt 1: "names: a name of the facts is missing"); no `failed_W.jsonl`; W sentences L10 477, L20 824, L40 1,421 |
| 4b. Audit (4 Claude subagents, 60 texts each), `audit-read` | spawned about 10:02Z, `audit-read` 10:04:50Z | 240 decided, 0 unreadable, `audit_retry.txt` empty (0 bytes): **W 240 pass, 0 fail** |
| 5–6. `make_calls_s4.py` (prints the splitter's account) | 10:05:07Z – 10:05:14Z (two runs), exit 0 | `calls_s4.jsonl` 11,396 lines, sha256 f1706d72…; the second run into a separate directory gave the same sha256 and the same printed output; the copy was then deleted |

**W's tool use.** The 241 event files of the W calls (240 worlds plus the one second attempt) contain, counted with
`grep -o '"type":"…"' | sort | uniq -c`: 241 each of `thread.started`, `turn.started`, `item.completed`, `agent_message`, `turn.completed`,
and no other type. No call ran a command or read a file, and the 241 call directories are empty. `name_scan_hits` is 0 in all 241 replies.

## Call counts per block

| Block | Calls | Sentences | Mean prompt (characters) |
|---|---|---|---|
| S.W.L10 / L20 / L40 (control: one call per new W sentence) | 477 / 824 / 1,421 | 477 / 824 / 1,421 | 6,682 |
| P.W.L10 / L20 / L40 (one call per piece of a split new W sentence) | 570 / 1,182 / 2,594 | | 6,645 |
| P.W3.L10 / L20 / L40 (the replay on stage 3's W texts) | 557 / 1,158 / 2,519 | 479 / 827 / 1,446 | 6,645 |
| R3 (40 of stage 3's S calls again) | 40 | | 6,678 |
| R (40 new S calls again) | 40 | | 6,678 |
| Pilot (stage 1's 4 + 10 P pieces on stage 2's spent W) | 14 | | |

Total: **11,396 calls** for Qwen3-1.7B; the prereg estimated about 11,460. Stage 3's inputs match their pins (texts_W 40f869bd…, calls
a1277281…; `make_calls_s4.py` refuses otherwise).

## The splitter's account (step 5, before any call)

Printed by `make_calls_s4.py` (`make_calls_s4.out`, 2d007f98…). Sentences by number of facts and class:

**New W (decides):**

| Rung | 1 fact | 2 facts: fully / partly / not split / lost | 3 facts: fully / partly / not split / lost | Pieces |
|---|---|---|---|---|
| L10 | 126 | 267 / 1 / 69 / 0 of 337 | 7 / 6 / 1 / 0 of 14 | 766 |
| L20 | 140 | 479 / 0 / 116 / 0 of 595 | 50 / 37 / 2 / 0 of 89 | 1,440 |
| L40 | 82 | 742 / 0 / 168 / 0 of 910 | 270 / 146 / 10 / **3** of 429 | 2,854 |

Rules fired (sentences, new W): R1 75, R2 1,639, R3 325, R4 137, R5 370, R6 332. No one-fact sentence was split.

**Stage 3's W (replay, decides nothing):**

| Rung | 1 fact | 2 facts: fully / partly / not split / lost | 3 facts: fully / partly / not split / lost | Pieces |
|---|---|---|---|---|
| L10 | 144 | 255 / 0 / 59 / 1 of 315 | 7 / 12 / 1 / 0 of 20 | 761 |
| L20 | 147 | 474 / 1 / 119 / 1 of 595 | 40 / 42 / 2 / 1 of 85 | 1,426 |
| L40 | 115 | 781 / 4 / 174 / 0 of 959 | 235 / 121 / 15 / 1 of 372 | 2,823 |

Shares fully split on the new W (dev in brackets, stage 2 W): 2 facts L10 79 % (77 %), L20 81 % (84 %), L40 82 % (83 %); 3 facts L10 50 %
(50 %), L20 56 % (61 %), L40 63 % (61 %).

**The three lost sentences of the new W** (a fact whose names lie in no single piece; listed by a scratch script that calls the frozen
`split_s4.split` and `s4_common.sentence_class`):

1. `s4:L40:41`, sentence 2: "From fam_a, y provides evidence for s1, while v provides evidence both for and against s1." → "From fam_a, y
   provides evidence for s1." / "v provides evidence both for and against s1." The fronted origin stays with the first piece; the prereg
   names this case.
2. `s4:L40:69`, sentence 16: "From fam_b, w supplies evidence both for and against s6, and y supplies evidence against s6." The same class.
3. `s4:L40:75`, sentence 1: "y made s1, and both the evidence for it from y and the evidence against it from z come from fam_a." →
   "y made s1." / "Both the evidence for s1 from y." / "The evidence against s1 from z come from fam_a." **A splitter defect on new data:**
   R2 split a noun-phrase coordination ("both … and … come from"), which the frozen guards are meant to leave whole. The pieces are
   fragments. The splitter is frozen; this sentence is scored as it is and counts against P (prereg: a lost fact is missing).

The frozen splitter is not changed, and these three are reported in the scoring's splitter account.

## Audit and the measurability check

All 240 W texts pass. No cell has an exclusion, so none is "not measurable" (more than 20 % excluded) and none is "undetermined" (n < 40).

| Cell | n_deciding | Bar ⌈0.85 n⌉ |
|---|---|---|
| W L10 + L20 | 160 | 136 |
| W L40 | 80 | 68 |

**Borderline readings the auditors named and passed** (the frozen rule: the audit's verdict decides):

- "The evidence for sN is complete" read as `closed(sN)` (auditors of batches 0, 1, 2: `s4:L10:12` sentence 3, `s4:L20:25` sentence 2,
  `s4:L20:38` sentence 2). 83 sentences of the new W contain "evidence for … is complete"; the same reading was taken in stage 3 by three
  auditors.
- `s4:L40:72` sentence 5, facts `author(s3, y); line(s3, pos, fam_b, y); closed(s3)`: "y made s3, supplies evidence for it from fam_b, and
  has no further evidence to await about s3." This is the class of stage 3's `s3:L40:59` (passed there) and `s3:L40:20` (failed there): the
  instance, not the statement, is the subject of the completeness. Passed here, so it stays in. Sensitivity: excluding it would make W L40
  n 79, bar ⌈0.85 × 79⌉ = 68, the same bar.
- "url_a is a web/rag source for sN" / "listed as a source for sN" read as stating `pos`, because the same prompts write "source against" for
  `neg` (batch 3: `s4:L20:61`, `s4:L20:67`, `s4:L40:67`).

**An audit with no failure.** Stage 3's audit failed 2 of 240, stage 2's failed 1. Here all four auditors failed none; three of them
remarked that an all-pass batch is unusual. The writer's command, prompt and code check are unchanged, and one world needed a second
attempt at the code check. I have not re-audited: the prereg fixes one audit, and a second audit chosen because the first passed
everything would be a selection by outcome. The coordinator may decide otherwise before GO.

## Who wrote and who checked

- **W:** OpenAI `gpt-6.1-sol` through `codex-cli 0.169.0` (read with `codex --version` before the draw and in the first line of
  `write_w.log`). The exact command, unchanged from stages 2 and 3:
  `codex exec --ignore-user-config --ignore-rules --ephemeral --skip-git-repo-check -s read-only -m gpt-6.1-sol --json -C <empty dir> -o <file> -`,
  the world's prompt on stdin, each call in its own new empty directory under `w_work/` (241 event and 241 last-message files kept).
  The coordinator confirmed that the user's Codex decision of 10.12.2026 covers this draw (prereg, "Material").
- **The audit:** 4 Claude subagents (agent type general-purpose) on **Claude Opus 5.5 (`claude-opus-5-5`)**, with stage 3's brief word for
  word apart from the directory. No Fable model. Each had its own directory with only `batch.jsonl` (prompts, from
  `assemble_replies_s2.py hand`) and an empty `replies/`, and was told to write only `replies/<n>.txt` and to run no scripts.
- **Blind to the keys:** the subagents saw only the prompts; the replies were mapped back by line number (`assemble_replies_s2.py key`: 240
  written, none missing).
- **A rule break by one auditor, without effect.** The auditor of batch 0 reported that it tried once to write the all-yes files for lines
  20–39 with a shell command, which its brief forbade. The permission check denied it, and it wrote those files with the Write tool. Its 60
  replies are complete. Stage 3 had the same event in its batch 3.

## sha256 of every file (data directory `qread3s4/`, outside the repository)

```
99a600d4fd5844bc043075b5c5f2976c344353832a76c1f933216ca09613e77c  texts/worlds.jsonl
dccabdb9e3605611b20a0f9f1c06b4106fcb021716082acaa8f4953057913147  texts/prompts.jsonl
35da3cbbe803efacf6df5182facc1a8fa95bb8b948616d7abab599379311d17f  texts/texts_W.jsonl
13a016f8a4b083906f21b7044f828f7376d7b991f223236fadc9c7d61667da18  texts/replies_W.jsonl
061d0029b0ea463ed2b29158abf495651b2842a06289240424ceddd66e0a3855  texts/audit.jsonl (copy of audit_batches/audit.jsonl)
f1706d72b6643458d6785cb5709b6bb0e0cd605a2b91d2d7c1b87e4ba27bd109  calls/calls_s4.jsonl
2d2bbe5b0883dbcd262c0c6a30133aabbd51b4e816b84891759aa2a8e77c57ae  audit_replies_1.jsonl
c89dd10a309e276ae7c818a985ba3884059ce47d742544f5e8b3a5983ed807b3  audit_batches/audit_batch_0.jsonl
ba3d02da7a75a7481a8529f2192473960db0eb8d955fc41e91de701b99d7a92a  audit_batches/audit_batch_1.jsonl
b593c2f97409cd5f747e878aa301299bcf9853e8ed3bd0a943d3bfcc1fe6c295  audit_batches/audit_batch_2.jsonl
bbe7a7b359db135b9c34556b27598acdaeff8938684ab50d66a572fb96c5e185  audit_batches/audit_batch_3.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  audit_batches/audit_retry.txt (empty)
b9caf7f0b352d471cee94227255d5ca3920f5b29f0385ebdc6e7b9fb6526ad24  write_w.log
df2a31e192b1d24b94c9b9dff4a8abeaf13fed3cd4ad2d4826e0490585cf497d  texts.out (= dry.out)
2d007f98faaecf56b07ea9537404cb9b93800ec482c9f1bea5f5a4d65933b2c6  make_calls_s4.out
```

Stage 3 inputs read: `qread3s3/texts/texts_W.jsonl` 40f869bd…, `qread3s3/calls/calls_s3.jsonl` a1277281… (both their pins).

## Next

The coordinator checks this record and sends GO. Then, in the reserved 3070 slot (2026-12-13 10:30Z–14:30Z): the server as in stage 3
(image server-cuda-b12973, Qwen3-1.7B Q8_0, `-c 24576 -np 4`), the pilot, then the run with `run_s4.py`. The container log goes under
`qread3s4/` before any `docker rm`.
