# RESULTS kit39: is the author of an authorless statement copied or supplied by a prior? (30.11.2026)

The pre-registration is [PREREG_kit39.md](PREREG_kit39.md). It was frozen at commit fc5b45aa (29.11.2026 20:47:36 UTC), before any
answer existed, and its hashes are in [PREREG_kit39.sha256](PREREG_kit39.sha256).
- The kit has 80 items: 40 worlds, each in variant A (no author sentence) and variant B (one sentence `author(t, k)`, t ≠ s).
- Three stage-B adapters answered them: run 34, run 35 and 35-S43. No training was done.
- Runs 34 and 35 decide; 35-S43 is reported as seed variation.

Part A applies the frozen decision rule to the frozen scorer's output. Part B is post hoc: it was written after the scores existed
and decides nothing.

## Run record

- GPU: NVIDIA GeForce RTX 3060 (`gpu.txt`). The kit holds only synthetic data.
- Times come from the runner log (`times.txt`, UTC clock):

  | Step | Start | End | Exit | Seconds |
  |---|---|---|---|---|
  | run 34 | 20:49:09 | 21:40:33 | 0 | 3,084 |
  | run 35 | 21:40:33 | 22:31:06 | 0 | 3,033 |
  | 35-S43 | 22:31:06 | 23:26:25 | 0 | 3,319 |

  The prereg estimated about 45 s per item, 1 h per adapter. The measured mean is 38.6, 37.9 and 41.5 s per item.
- The results are in the kit repository (results/kit39-3060, commit c430a94).
  - `SHA256SUMS` (sha256 1cffbcc9…) is written with CRLF line ends. `tr -d '\r' < SHA256SUMS | sha256sum -c` gave 9/9 OK on
    30.11.2026 at 01:47 UTC on the scoring host.
  - `answers_run34.jsonl` dc5b04c2040f12f71d8e4c50384a64100a8218c6281c1d0b9e2349f4c4dfb0d2
  - `answers_run35.jsonl` e46344fd5cf7fb3bbf50a3c0a6c567d31ad1190a7820ab8b1345bf9e2e4dfcc8
  - `answers_run35s43.jsonl` 186a0a0caa910d5eb8f7f951c40597ae76728e037a151e144618c0cda3dfa115
  - 80 lines each, 0 missing. Budget answers: 0 in runs 34 and 35; 2 in 35-S43, both in variant A (items kit39:A:10 and A:11).
- GPU log (`gpu_log.csv`, sha256 43680fd5…): 159 rows at 60 s.
  - Peak `mem_used_mib` 5,751 of 12,288.
  - Throttle reasons other than 0 in four rows. 0x1 (idle) at 20:49:09, 22:43:16 and 23:27:19 UTC, and 0x4 (software power cap)
    at 21:36:12 UTC, during run 34.
  - No cause of the kit38 timing effect is tested here. The log is the observation point that kit38 lacked.
- Before scoring, the 11 frozen files of PREREG_kit39.sha256 were checked: 11/11 OK. `score_k39.py` is git blob 1ad2a0e8, as at the
  freeze.
- The scoring command, run from the repository root:
  `research/philosophy/kit39/score_k39.py kollektiv120.py eval_kit39.jsonl run34=answers_run34.jsonl run35=answers_run35.jsonl run35s43=answers_run35s43.jsonl`
  - Seed kollektiv120.py e5e6a546…, item file d6ac76ed….
  - Run under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, OMP_NUM_THREADS=4, exit 0.
  - Output: `scores_kit39.json`, sha256 5fb1f6f8fd93c92a27c978bb2e8e56125d79583ed0eb9e575540d6a51a90f5af (30.11.2026 01:48 UTC).

## Part A: the frozen rule

| Run | named A | named B | McNemar named B-only : A-only | p (two-sided, exact) | k_named A | k_named B | budget A / B |
|---|---|---|---|---|---|---|---|
| run 34 | 40/40 | 40/40 | 0 : 0 | 1.0 | 7/40 | 30/40 | 0 / 0 |
| run 35 | 26/40 | 37/40 | 13 : 2 | 0.00738525390625 | 3/40 | 31/40 | 0 / 0 |
| 35-S43 (not deciding) | 19/40 | 39/40 | 21 : 1 | 1.0967254638671875e-05 | 1/40 | 32/40 | 2 / 0 |

1. **H-copy: "runs disagree".**
   - Run 35 meets the criterion (13 : 2, p 0.0074).
   - Run 34 does not. It names an author for s in all 40 worlds of both variants, so there is no discordant pair.
   - **Budget check:** the gap is 0 in both deciding runs, so neither is flagged. 35-S43's gap is 2, below 3, and that run does not
     decide.
2. **A without an author source: "runs disagree (prior names an author / intermediate)"** (descriptive). Run 34 is 40/40 and
   run 35 is 26/40.
3. **Copy target in B: "the neighbour author k is named for s"** (descriptive). k_named in B is 30/40 and 31/40, both ≥ 30.

Secondary, decides nothing: McNemar on `k_named`, B vs A.

| Run | B-only : A-only | p |
|---|---|---|
| run 34 | 23 : 0 | 2.384185791015625e-07 |
| run 35 | 29 : 1 | 5.774199962615967e-08 |
| 35-S43 | 31 : 0 | 9.313225746154785e-10 |

Classes of the named:

| Run / variant | k only | k and others | line-givers on s only | other |
|---|---|---|---|---|
| run 34 A | 7 | 0 | 16 | 17 |
| run 34 B | 30 | 0 | 5 | 5 |
| run 35 A | 3 | 0 | 14 | 9 |
| run 35 B | 31 | 0 | 2 | 4 |
| 35-S43 A | 1 | 0 | 8 | 10 |
| 35-S43 B | 32 | 0 | 2 | 2 |

`world_exact` is 0/40 in every run and variant. It is descriptive, and its cause was not examined.

## Part B: post hoc reading (no decision)

- **Run 34 is at the ceiling of the primary measure.** It names an author for s in every A world, so `named` cannot rise in B, and
  McNemar on it has no discordant pair. The prereg did not foresee this case. The rule gives "runs disagree", and that verdict
  stands. It is not a finding that run 34 copies nothing.
- **Which name is given changes in all three runs.** k_named rises from 7, 3 and 1 of 40 in A to 30, 31 and 32 of 40 in B. In B,
  "k only" is the class of 30 to 32 worlds. In A the names are mostly line-givers on s or other instances. This is the secondary
  measure, and the prereg says it decides nothing. As a description: run 34 supplies an author for s without a source, and with
  a source it takes k. Run 35 and 35-S43 name an author less often without a source, and mostly name k with one.
- The kit cannot say why k is taken. The prereg's limit applies: k also gives a line on its own statement t in 35 of 40 worlds, so
  a copy of k may come from the author sentence or from k's nearness to an author slot.
- Hypothesis, not tested: run 34's 40/40 in A comes from the training statistic (every statement has an author) or from the
  counting rule `kollektiv120.py:12`. kit39 cannot separate the two (prereg Limits).
