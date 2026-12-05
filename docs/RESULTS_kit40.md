# RESULTS kit40: the locked evaluation over five seeds, and reader+solver against the model's own verdict (02.12.2026)

The pre-registration is [PREREG_kit40.md](PREREG_kit40.md). It was frozen at commit 5777576a (30.11.2026 02:08:15 UTC), before any
answer existed, and its hashes are in [PREREG_kit40.sha256](PREREG_kit40.sha256). It has three addenda, all committed before any
answer:
- the item amendment [PREREG_kit40_ITEMS.md](PREREG_kit40_ITEMS.md) (75c758d1);
- its addendum 1 [PREREG_kit40_ITEMS_ADDENDUM.md](PREREG_kit40_ITEMS_ADDENDUM.md);
- addendum 2 [PREREG_kit40_ADDENDUM_2.md](PREREG_kit40_ADDENDUM_2.md) (`run.json` between seeds).

The kit has 320 items: 160 worlds from an independent sampler, each in a literal rendering (L) and in its construction family
F1–F4 (H). Five adapters of the kit35 recipe answered every item twice:
- in full (arm 1, the model's own verdict);
- as a reader that stops at the end of its "Statements:" line, whose Facts block the seed solver then decides (arm 2).

Part A applies the frozen decision rules to the frozen scorer's output. Part B is post hoc: it was written after the scores
existed and decides nothing. The desk research [RESEARCH_kit40_reader_solver.md](RESEARCH_kit40_reader_solver.md) (bdcd5376) was
written after the prereg and before any answer; Part B cites it.

All times are UTC, from `date -u` or from the runner's `times.txt`.

## Run record

### Items and the sampler

- Items: `eval_kit40.jsonl` 4dedd2985f879d6df1e4124f05c14b9f7cde93cd7af30a54399f8bdca9022c08, `report.json`
  39d27bbd9241eb8fb6bbda50492697abb74a4ba4710c0b46f688c48c310eb9af. They are unchanged since the item amendment.
- **The sampler's temporary hash file.** This is the classification from addendum 1, in the same words: **deviation, no
  information inflow, items kept.**
  - The rule is broken literally: the count of accesses outside the agent's directory is 3, not 0.
  - Nothing from outside the directory entered the agent. The file did not exist before the agent wrote it, and it held only
    the agent's own hashes.
  - The items are kept, unchanged.
- **Training overlap:** 0 worlds (`report.json`; the scorer's `training_overlap_worlds` is 0). The "without training overlap"
  figures therefore equal the primary figures in every cell.
- **Gold distribution** (item amendment). There are 309 statements over 160 worlds:

  | Gold value | Statements |
  |---|---|
  | b | 101 |
  | t | 32 |
  | f | 20 |
  | n | 16 |
  | none | 140 |

  This is the sampler's distribution, not the training generator's.
- Blind check: 20 items, 178 sentences, 0 differences (item amendment).

### Training of s44, s45 and s46 on the RTX 3060

- GPU: NVIDIA GeForce RTX 3060 (`gpu.txt`). Each seed ran `run_kit40.py train` as frozen.
- Stage times from `times.txt` (all exit 0):

  | Seed | sft | logic | Peak GPU memory (15 s log) |
  |---|---|---|---|
  | s44 | 02:11:29–04:19:59 (30.11), 7,710 s | 04:19:59–09:44:26, 19,467 s | 11,918 of 12,288 MiB, 1,809 rows |
  | s45 | 09:46:03–11:56:42 (30.11), 7,839 s | 11:56:42–17:20:43, 19,441 s | 9,905 MiB, 1,817 rows |
  | s46 | 23:54:15 (30.11)–02:01:41 (01.12), 7,646 s | 02:01:41–07:25:13, 19,412 s | 12,028 MiB, 1,802 rows |

  - The prereg estimated about 7.8 h per seed. The measured totals are 27,177 s, 27,280 s and 27,058 s (7.5–7.6 h).
  - There was no OOM, no NaN and no restart (stop rule 2 did not apply).
- Logic adapters (`ADAPTER_sN.sha256`):
  - s44 dfca4c27c8408ccc52349ca2be2830b30896a46ff07e4ec3d351b1a8b5717774;
  - s45 081513a5a274918e099c7893cd1d688690e21ea9a013dc90620261a5afcf832f;
  - s46 d0d2a1c0eecc8ced2575685f9a8008525415c3bc19203212af692f4de04403cb.

  The answer runner logged the same three hashes before each pass.
- **`run.json` between seeds** (addendum 2): **deviation, restores identical start state, no information inflow.**
  - After each seed the lineage-extended file was saved as `run_after_sN.json` with its sha256.
  - Then `run.json` was restored by `git checkout` and checked against 6e5c2ae9… before the next seed.
  - For s44, `run_after_s44.json` (498f3a19…) only adds the six lineage keys. Its `preparation_sft_sha256` (b0ab0114…) and
    `preparation_logic_sha256` (e845ba5b…) equal the sha256 of `preparation_s44_sft.json` and `preparation_s44_logic.json`.
- **CRLF in the stage reports.**
  - `train.py` writes `preparation_*.json` in text mode, so on Windows they have CRLF line ends. They are copied and hashed as
    shipped.
  - A plain `sha256sum -c SHA256SUMS` passes, because the runner writes `SHA256SUMS` itself with LF (kit39's sums file was CRLF).
  - Do not strip CR before hashing: that breaks the match with the lineage hashes in `run_after_sN.json`. `tr -d '\r'` is needed
    only to compare their content with an LF copy.
- **A wording artifact of the runner, not a restart.**
  - Each seed's `times.txt` has the line "sN sft incomplete output deleted, stage restarts from its start", at the moment the
    preflight ended (s44 02:11:29, s45 09:46:03, s46 23:54:15).
  - This is the runner deleting the preflight's `out/sft`, which has no adapter. That is its normal path.
  - `run_kit40.py` logs it with restart wording because it does not tell this case from an interrupted stage. In each seed the
    sft stage started in the same second and ran once.

### Answers on the RTX 3060

- Smoke test: PASS on run 35, kit repository commit 9fc9b91 (01.12.2026), before the first answer pass.
- Passes from `times.txt` (all exit 0). Each pass first logged the sha256 of the adapter it loaded.

  | Adapter | Full pass | s per item | Reader pass | s per item |
  |---|---|---|---|---|
  | run35 (1483f832…) | 11:10:39–13:03:37, 6,778 s | 21.2 | 21:35:19–22:06:28, 1,869 s | 5.8 |
  | run35s43 (c32395fc…) | 13:03:47–15:08:51, 7,504 s | 23.4 | 22:07:22–22:44:55, 2,253 s | 7.0 |
  | s44 | 15:08:55–17:14:30, 7,535 s | 23.5 | 22:45:25–23:19:22, 2,037 s | 6.4 |
  | s45 | 17:15:03–19:27:03, 7,920 s | 24.8 | 23:19:27–23:56:59, 2,252 s | 7.0 |
  | s46 | 19:27:11–21:34:43, 7,652 s | 23.9 | 23:57:30 (01.12)–00:28:19 (02.12), 1,849 s | 5.8 |

  - The full passes ran on 01.12.2026. The prereg estimated about 3.5 h per full pass and 0.7 h per reader pass; the measured
    times are 1.9–2.2 h and 0.51–0.63 h.
  - The wall times include model loading. They are not the per-item `gpu_wall_s` used by the cost measure.
- GPU log of the answer passes: 807 rows at 60 s; peak `mem_used` 5,732 of 12,288 MiB.
- The results are in the kit repository, results/kit40-answers-3060, final commit dc9e5404 (02.12.2026 00:29:33 UTC).
  - `SHA256SUMS` sha256 4a91b06a5614560778b2750f043f03fb9876eba5151c41c0dbfc9e71cfb60e73 has 23 entries. `sha256sum -c` gave
    23/23 OK on the scoring host at 00:30 UTC.
  - The answer files have 320 lines each, and none is missing:

    | Adapter | Full answers | Reader answers |
    |---|---|---|
    | run35 | 57b94643d8d2b66ce21deef2bfafcde3df1367fb7e150e4fa8dc20d37bf87c9e | 4073e54dad4cb9e501085ffe0be416bfbfb2f4da5425f4ec54dcfff54b570811 |
    | run35s43 | 6f753afbfa7bf478544a090bb7758745fd558db3026ad92a7aeadb37aaa3dcc3 | 24b62c1a367e8d8d803cc2148cdb1326c3b3809146b1be8492f5f4ab0481b99c |
    | s44 | ef187344a77da1aa648e3d49c3f1cc973af81834cac30f8c59ba301b416761b0 | bba72d0fcc9df1dd6afdb3f0b89fcf943ae5ee2bb6a63432bcfed1bba3dadb47 |
    | s45 | df59aa5bdc56c826f4f8ae3a1c71724b3e6c70e68dfc65dc08f1aa247ef57f9f | b73737c2ecc155d1abbd28b519c68b31dc2066d44f8388b20943fc176fb7d054 |
    | s46 | d9cd654a3e78d6eb96cf7570ea71735419f1ed4529cb07f97115cc8b13c52e5a | 80d5292d73a9a2add5dc70df96efa6288594477880382e839289d9be2d053a07 |

### Scoring

- Before scoring, the 16 frozen files of `PREREG_kit40.sha256` were checked: 16/16 OK, so `score_k40.py` is 4573f6cc… as at the
  freeze.
  - Since 5777576a, the kit36, kit37 and kit40 research directories and `clingo_object` differ only by the added
    `audit_k40.py`, which the scorer does not import.
- Seed `kollektiv120.py` (kollektiv 1.2.0) e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9.
- The scoring command, run from the repository root:
  `research/philosophy/kit40/score_k40.py kollektiv120.py eval_kit40.jsonl report.json run35=answers_full_run35.jsonl,answers_reader_run35.jsonl run35s43=… s44=… s45=… s46=…`
  (the same pattern for every adapter).
  - **Interpreter:** Python 3.12.3 with clingo 5.8.3.
  - Run under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0` with OMP_NUM_THREADS=4. Exit 0, empty stderr.
- **Validity check of the reported run: `solver_error` = 0 in every cell** (5 adapters × L and H).
  - Without clingo the frozen scorer does not stop. In the coordinator's first recount attempt, under an interpreter without
    clingo, it exited 0 with empty stderr.
  - In that attempt every reader item became a solver error (L 160/160, H 158–160), arm 2 was 0/160 everywhere, and B1 flipped
    to "model more accurate (worse in 5 of 5)".
  - A missing solver therefore cannot be told from a real result unless `solver_error` is read. That run is kept by the
    coordinator as evidence (sha256 2c49bc3e…), not as a result.
  - It is a limitation of the frozen scorer, which stays unchanged. It is on the open list below.
- **Two runs, not byte-identical, by design.**
  - Run 1, 02.12.2026 00:31:18–00:31:23 UTC: `scores_kit40.json` sha256
    deedb728f77ff2740ab65fbb27dc314d063ea8f6614147852e7180d3f717e4f2. **This is the record.**
  - Run 2, 00:31:32–00:31:37 UTC: e09e6ed751a07432736ba055b7502a515b50c75864f01679d869ccf85a1f2700.
  - Why they differ: the latency measure contains the solver's wall time, measured anew on the scoring host in every run
    (scorer docstring; prereg "Costs per item").
  - A leaf-by-leaf comparison of the two JSON outputs finds exactly 20 differing values: `latency_ratio` and `solver_wall_s`,
    median and p90, for each of the five adapters. The largest difference in a median latency ratio is 1×10⁻⁴ (0.2479 against
    0.2480 for run35s43), against the threshold of 0.50.
  - Every count, p-value, Holm p-value and decision is identical.
- **Recount by the coordinator** (00:33:35–00:33:39 UTC, confirmed):
  - It downloaded the 10 answer files fresh at dc9e5404; `sha256sum -c` gave 10/10 OK.
  - It ran the same command with its own interpreter (Python 3.12.3, clingo 5.8.3): exit 0, output sha256 aa7a1785….
  - Against run 1, exactly the same 20 timing values differ, and everything else is identical. The coordinator agreed to run 1
    as the record.

## Part A: the frozen rules

| Rule | Decision (scorer output, verbatim) |
|---|---|
| A1 literal rendering | "seed-dependent (4 of 5 adapters >= 136/160)" |
| A2 family F1 | "no structure effect detected (0 of 5)" |
| A2 family F2 | "seed-dependent (3 of 5)" |
| A2 family F3 | "no structure effect detected (1 of 5)" |
| A2 family F4 | "no structure effect detected (0 of 5)" |
| B1 accuracy, L | "not decided (better in 0, worse in 0 of 5)" |
| B1 accuracy, H | "not decided (better in 0, worse in 1 of 5)" |
| B2 cost | "reader+solver cheaper (5 of 5 adapters: median token ratio <= 0.4 and median latency ratio <= 0.5)" |

### Per adapter: world_exact of 160, with Clopper–Pearson 95 % intervals in the score file

| Adapter | L arm 1 | L arm 2 | H arm 1 | H arm 2 | A1 (L arm 1 ≥ 136) |
|---|---|---|---|---|---|
| run35 | 139 | 142 | 128 | 135 | pass |
| run35s43 | 158 | 159 | 140 | 128 | pass |
| s44 | 159 | 160 | 127 | 120 | pass |
| s45 | **119** | 123 | 136 | 133 | **fail** |
| s46 | 159 | 160 | 148 | 144 | pass |
| mean (SD) | 146.8 (17.7) | 148.8 (16.3) | 135.8 (8.7) | 132.0 (8.9) | 4 of 5 |

- s45's L arm 1 interval is the only one entirely below 0.85.
- In s45, L is lower than H in arm 1 (119 against 136). Each of the other four adapters has L above H.

### A2: L against H per family, arm 1 (40 pairs; L-only : H-only; Holm p over the 4 families)

| Adapter | F1 | F2 | F3 | F4 | Families with an effect |
|---|---|---|---|---|---|
| run35 | 0:6, 0.094 | **19:4, 0.010** | 0:1, 1.0 | 7:4, 1.0 | F2 |
| run35s43 | 1:0, 1.0 | **15:0, 0.0002** | 0:0, 1.0 | 3:1, 1.0 | F2 |
| s44 | 0:0, 1.0 | **19:0, < 0.0001** | **8:0, 0.023** | 5:0, 0.125 | F2, F3 |
| s45 | 0:13, 0.001 | 11:4, 0.237 | 2:5, 0.453 | 2:10, 0.116 | none |
| s46 | 0:0, 1.0 | 6:0, 0.125 | 1:0, 1.0 | 4:0, 0.375 | none |

- The counts are the scorer's `first_only` : `second_only` in `families_L_vs_H`.
- An effect needs L-only > H-only and Holm p < 0.05.
- s45's F1 has Holm p 0.001, but in the other direction: H is better than L. Under the rule that is not an effect.
- **F2** is the statement-topic ledger ("On statement sN:" with 1–3 clauses). It is the only family that costs accuracy in three
  of the five adapters. Its H arm-2 counts are the lowest of all families: 21, 21, 12, 17, 28 of 40.

### B1: arm 2 against arm 1 (160 pairs; arm1-only : arm2-only; exact McNemar; Holm over L and H)

| Adapter | L | Holm p | H | Holm p |
|---|---|---|---|---|
| run35 | 0:3 | 0.334 | 6:13 | 0.334 |
| run35s43 | 1:2 | 1.0 | **15:3** | **0.015** (arm 1 better) |
| s44 | 0:1 | 1.0 | 9:2 | 0.131 |
| s45 | 0:4 | 0.25 | 7:4 | 0.549 |
| s46 | 0:1 | 1.0 | 7:3 | 0.688 |

- No adapter has arm 2 significantly better.
- The prereg's minimum detectable effect is 7:0 or 9:1 at Holm's 0.025. Every L cell lies below it.

### Descriptive measures from the score file

| Adapter | facts_exact L (full / reader) | facts_exact H (full / reader) | identical_block L / H | reader finish (block_end / stop / budget) | full answers at budget | solver_error |
|---|---|---|---|---|---|---|
| run35 | 128 / 128 | 127 / 127 | 160 / 160 | 320 / 0 / 0 | 0 | 0 |
| run35s43 | 158 / 158 | 98 / 98 | 160 / 157 | 317 / 1 / 2 | 2 (H) | 0 |
| s44 | 160 / 160 | 106 / 106 | 160 / 159 | 319 / 0 / 1 | 1 (H) | 0 |
| s45 | 87 / 87 | 104 / 104 | 160 / 157 | 317 / 1 / 2 | 2 (H) | 0 |
| s46 | 159 / 159 | 127 / 127 | 160 / 160 | 320 / 0 / 0 | 0 | 0 |

- The reader finish counts equal the counts the RTX 3060 reported for all five passes.
- `identical_block` is 157–160 of 160. Every non-identical item is an H item whose reader answer did not end at the block (stop
  or budget): 3 in run35s43, 1 in s44 and 3 in s45, the same numbers as the reader's stop + budget counts on H. Every reader
  answer that ended at the block equals the full answer's text up to that point. Greedy decoding was therefore reproducible
  across the two passes wherever both reached the end of the Statements line.

### B2: costs (medians over 320 items; record run 1)

| Adapter | Token ratio | Latency ratio | Memory ratio | Full new tokens | Reader new tokens | Full `gpu_wall_s` | Reader `gpu_wall_s` | Solver wall |
|---|---|---|---|---|---|---|---|---|
| run35 | 0.228 | 0.273 | 0.983 | 481.5 | 106.0 | 21.29 s | 5.26 s | 1.74 ms |
| run35s43 | 0.228 | 0.248 | 0.984 | 484.5 | 104.0 | 23.34 s | 5.41 s | 1.68 ms |
| s44 | 0.225 | 0.245 | 0.984 | 480.5 | 102.5 | 22.75 s | 5.18 s | 1.71 ms |
| s45 | 0.229 | 0.235 | 0.984 | 475.0 | 103.5 | 23.06 s | 5.23 s | 1.81 ms |
| s46 | 0.226 | 0.235 | 0.983 | 485.0 | 103.5 | 23.64 s | 5.24 s | 1.80 ms |

- The p90 token ratios are 0.278–0.287 and the p90 latency ratios 0.293–0.335 (run 1). Both are below the thresholds.
- The solver adds under 2 ms to a reader pass of about 5 s.
- Peak memory is almost the same in both arms (ratio 0.98). Reader+solver saves time and tokens, not memory. Memory decides
  nothing (prereg).

## Part B: post hoc reading (no decision)

Everything in this part was written after the scores existed. Pooled counts across adapters are descriptive only; the frozen rules
decide per adapter.

1. **The locked evaluation does not hold for every seed.**
   - Four of five adapters read the independent sampler's literal sentences at 139–159 of 160. s45 reads them at 119.
   - s45's literal facts_exact is 87/160, against 128–160 for the others. Its loss is in reading the facts, not in the verdict
     step.
   - The hardware is confounded with the seed (prereg limits). s45 shares its GPU with s44 and s46, both at 159, so the 3060
     alone does not explain s45 (a hypothesis, not tested).
   - The recipe's literal reading has a seed spread of 119–159. That is what kit40 adds to the single-seed results of kit35–39.
2. **One construction family, F2, is hard for three seeds.** The other three families show no effect, or show H better than L
   (s45, F1).
3. **Reader+solver is not more accurate here, and the literature led us to expect it would be.**
   - In the ablations collected in RESEARCH_kit40 §3.1, the formulation is fixed and only the executor changes: PAL 72.0 against
     23.2, SatLM 69.4 against 54.5 / 26.6, Faithful CoT −50.8 points without the solver. Each found the solver far ahead.
   - kit40 finds no adapter where the solver is significantly ahead. Pooled over the five adapters, arm 2 alone is right on 11
     L items and arm 1 alone on 1. On H it is the reverse: arm 1 alone 44, arm 2 alone 25.
   - That is the direction RESEARCH_kit40 §3.1 stated as a hypothesis before any answer: the adapters were trained on
     solver-checked verdicts, so arm 1 is a trained executor, not an untrained one. kit40 does not test why.
4. **On H, the model's verdict is not a function of the facts it writes.**
   - In run35s43 H, the full answer states the exact facts in 98 items, yet its own verdict is world-exact in 140. The same holds
     in s44 (106 against 127) and s45 (104 against 136).
   - Arm 2 solves the very same Facts blocks (identical_block 157–160), and on these adapters it gets 128, 120 and 133.
   - Two things are therefore true at once:
     - a wrong Facts block often still yields the right verdict, both from the model and from the solver, because a missing or
       extra atom does not always change the duties;
     - the model's verdict is right more often than the solver's verdict on the model's own facts.
   - So the written Facts block is not a faithful trace of how the model reaches its verdict on H (in the sense of Lyu et al.,
     RESEARCH §2.4). This is a hypothesis from counts: the items were not read one by one for this document.
5. **Cost.** B2 is clear in all five adapters: about 0.23 of the tokens and 0.24–0.27 of the time.
   - The literature's cost comparisons concern sampling several times (RESEARCH_kit40 §3.6, §4).
   - kit40's reader is a single greedy pass that stops early, so a token saving was expected by construction. The measured
     size is 0.23, against the character share of about 0.18 calibrated before the freeze.
   - The solver's time is measured, not assumed, and it is negligible for worlds of this size.
6. **What a combination would give** (RESEARCH_kit40 §3.3: "solver, else the model's own verdict") is not computed here.
   - Arm 2 never fails for lack of a parse here (solver_error 0, budget 0–2 per adapter), so the fallback would almost never fire.
   - This document does not compute a combination that takes, per item, the better of the two arms. That would be selection on
     the outcome.
7. **Limits** (the prereg's, and two new ones):
   - one model family wrote the spec, the sampler, the checker and the scorer;
   - the frame is ours;
   - the worlds are within the training generator's bounds;
   - hardware is confounded with seed;
   - five seeds give only a rough spread;
   - **new:** the frozen scorer accepts a run without a working solver (solver_error is the only witness);
   - **new:** the scorer's output is reproducible only up to the measured solver time, so its sha256 is not a reproducibility
     check without the leaf comparison.

## Open list for the next scorer version (not applied to kit40)

1. **Refuse to score** (non-zero exit) when clingo cannot be imported, or when `solver_error` covers a whole arm. The coordinator's
   recount attempt showed that the frozen scorer otherwise produces a well-formed report with flipped decisions.
2. **Separate the measured times from the decided content.** Write the solver wall times to a second file, or round them in the
   decision report. Then the report's sha256 is a reproducibility check by itself.
3. **The runner's log line** for deleting the preflight's `out/sft` should not use restart wording (`run_kit40.py`; see the run
   record).
4. **Each seed in its own working copy of the kit**, as addendum 2 proposes, so the frozen `run.json` is never written.
