# PREREG kit40: a locked evaluation of the kit35 recipe, and reader+solver against the model's own verdict, with costs

Date: 30.11.2026. All times are UTC from `date -u`. This file is frozen with the sha256 values in `PREREG_kit40.sha256`. The freeze
comes before any of these exist: the independent sampler, any kit40 world or item, any training of seeds 44–46, and any answer.

**Decisions.** Both decisions are the user's, relayed verbatim by the coordinator on 30.11.2026:
- locked evaluation: "Ja, alles auf dem Partnerrechner". All training and inference run on the RTX 3060, with no rental.
- reader+solver comparison: "Ja, mit dem Sperrtest (Empfohlen)". It runs on the same 320 items as the locked evaluation; only the
  reader pass is added.

The design is the one proposed to the coordinator on 29.11.2026 (proposals A and B). This prereg fixes everything the proposals
left open. Where it changes or adds to them, it says so.

## Why

The examiner's cum-laude list (DISPUTATION_P2, round 3) asks for two new experiments:
1. **A locked evaluation.** Every evaluation so far used test sets from our own generator, `philosophy_train` and the kit
   builders. Those were written by the same model family that wrote the training data and the recipe. A score on such items can
   reflect the generator's habits, not the recipe.
2. **A pre-registered reader+solver comparison with costs.** It addresses item 9 of the disputation.
   - The comparison was so far post hoc, on stored answers: I3′ gave 74:4 and kit37 15:0 / 14:0 (FINETUNING_PAPER §4a, §5.36).
   - Its costs were never measured.

**Research before this prereg (primary sources, read on 30.11.2026).**
- McCoy, Min and Linzen, "BERTs of a feather do not generalize together" (arXiv 1911.02969, §3.2, §4.1–4.2).
  - 100 BERT fine-tunings differ only in the classifier's initial weights and the data order. On MNLI they score 83.6–84.8 %.
  - On HANS lexical-overlap non-entailed items they range from 5 % to 55 %.
  - The authors attribute this jointly to both factors and say it is "likely" due to many local minima.
- Dodge et al. (arXiv 2002.06305, Tables 3–4). Weight initialisation and data order contribute comparably to the variance.
- Juneja et al. (arXiv 2205.12411, §2–3). Seed-only fine-tunings that are equal in distribution fall into basins, and the
  basins differ out of distribution.
- None of the three studies LoRA, and none uses a 0.6B decoder.
- What follows for this design:
  - a recipe is judged by its spread over seeds, not by one seed;
  - two seeds give no estimate of that spread.

  Our own record agrees. kit39 A named an author in 26/40 worlds for seed 42 and 19/40 for seed 43 (RESULTS_kit39, Part A). Run
  23 retrained with the same seed on another GPU gave a different adapter (FINETUNING_PAPER §7).
- This motivates five seeds and the seed-level reporting below. It does not motivate a hypothesis about the cause of the spread.

## What is frozen now

1. **The recipe.** kit35, rebuilt on 30.11.2026 from `research/philosophy/kit35/build_kit35.py` (RECOVERY.md).
   - It reproduces run 35's stage-A `split/train.jsonl` at sha256 da1da2af… (= `dataset_sha256` in run 35's train.log; 11,264
     rows).
   - Stage B is kit34's `split/logic.train.jsonl`, 863f6970… (5,372 rows).
   - `train.py` d5acfc3b…, `training_runtime.py` 34e18797…, `run.json` 6e5c2ae9…. All are checked by `run_kit40.py train`
     (`KIT_FILES`).
   - Hyperparameters as run 35 and 35-S43 (PREREG_kit35_S43): LoRA rank 64 (alpha 128, dropout 0.05, all linear), fp32, batch 1,
     2 epochs, linear schedule, adamw_torch_fused, learning rate 2e-4 in both stages. Stage B continues out/sft.
   - The **only** change is the seed: 44, 45 and 46, in both stages.
   - Commands (`run_kit40.py train`):
     `train.py --stage sft --preflight …`, then `--stage sft`, then `--stage logic`, each with
     `--fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed N`.
2. **The five adapters**, all of this recipe:
   - run 35 (seed 42; trained on a rented RTX 3070);
   - 35-S43 (seed 43; our own RTX 3070);
   - s44, s45 and s46 (to be trained on the RTX 3060).

   run 35 and 35-S43 never saw anything of the new sampler. No adapter is replaced, dropped or selected after training.
3. **The sampler spec**, [SPEC_kit40_sampler.md](SPEC_kit40_sampler.md), and the agent protocol (below).
4. **The scripts.**
   - `build_kit40.py` checks the sampler's output against the spec, computes gold with the seed solver, and frames the items.
   - `score_k40.py` is the scorer and the decision rules.
   - `phil_answers_k40.py` is the new answer script with cost logging.
   - `run_kit40.py` is the 3060 runner.
   - Tests: `test_kit40.py` and `test_run_kit40.py`.

## The independent sampler (protocol)

1. One agent gets a new empty directory. Its prompt contains SPEC_kit40_sampler.md and nothing else of this project. It is told
   to read nothing outside its directory.
2. It writes `gen_kit40.py`, `worlds_kit40.jsonl` (160 worlds, `random.Random(4001)`), `FAMILIES.md`, `REPORT.json` and
   `README.md`, and reports their sha256.
3. **Checks before use:**
   - `gen_kit40.py` is run again on the scoring host and must reproduce `worlds_kit40.jsonl` byte for byte.
   - A grep of its code must find no path outside its directory and no import other than the standard library.
   - The agent's tool calls are read from its stored transcript and counted. The report lists every file access outside its
     directory, and that count must be 0.
4. `build_kit40.py` must pass every spec check (exit 0). On failure, the agent gets the error list in the same conversation, fixes
   its program, and the checks run again. The world seed stays 4001. The error lists and the number of rounds are reported. There
   are at most 3 rounds; after that, stop rule 1 applies.
5. **The agent's sentences are not edited.** Neither I nor anyone else changes a world, a sentence or a family after the spec
   check has passed.

## Items

- 160 worlds × 2 renderings = **320 items**:
  - `kit40:L:<w>`, the literal rendering;
  - `kit40:H:<w>`, the rendering in the world's construction family F1–F4, 40 worlds per family.
- The frame is kit37's: kit34's judge_same system text, "Situation:" with the sentences numbered in the sampler's order, and
  kit37's question line. The frame is the task interface the recipe was trained on, so it is not part of what is locked.
- The two items of a world are adjacent, and their order is drawn with `random.Random(4005)`.
- **Gold** is the seed's verdict on the world's facts (`philosophy_train.verdict` with kollektiv 1.2.0, sha256 e5e6a546…).
- **Training overlap:**
  - A world equal to a training world (kit35 stage A or B `meta.facts`) is kept and listed in `report.training_overlap`.
  - The primary measures are also reported without these worlds. The rules decide on all 160.
  - The sampler cannot avoid training worlds: it does not know them.

## Blind check of the items (before any answer)

- `build_kit40.py` writes `blind_sample.jsonl`: 10 worlds × 2 renderings, seed 4004. This is a change against kit37–39:
  1. A second agent, in its own empty directory, gets **only the situations** (the numbered sentences, no claimed facts). It
     writes the facts it reads, in the spec's notation, one list per sentence.
  2. The comparison with the sampler's annotations is mechanical: a script that compares the sets per sentence.
  3. Every difference goes to the coordinator, who classifies it as either a sampler error (the sentence does not state the
     annotated facts, or states more) or a reading error of the checker.
- **Pass:** no sampler error in the 20 items.
- **On a sampler error:** the sampler agent fixes its program (still seed 4001), the build runs again, and 20 new items (seed 4007)
  go to a new checker. A second failure stops the experiment (stop rule 1).
- **Amendment.** After the pass, `PREREG_kit40_ITEMS.md` records:
  - the sha256 of the sampler's files, `eval_kit40.jsonl`, `report.json` and both blind files;
  - the checker's reading and the classification.

  It is committed before any answer exists. It may record only hashes, counts and the blind result: no rule changes.

## Measures (`score_k40.py`)

Per adapter (run35, run35s43, s44, s45, s46) and rendering (L, H):
- **Arm 1, the model's own verdict.** world_exact of the full answer, only if `tuned_finish` is "stop":
  - kit37's rule (duties exact, no wrong or missing answer value);
  - no answer for a subject outside the gold subjects. This is score_k36_v2's extra-subject rule, a change against kit37.
- **Arm 2, reader+solver.**
  - The reader answer is generated until the end of its "Statements:" line (`phil_answers_k40.py reader`).
  - Its Facts block (kit37's `atoms_of`) is solved by the seed (`philosophy_train.verdict`) and spoken (`speak`).
  - The result is scored with the same rule as arm 1.
  - A reader answer that reached the budget, or an atom list the solver rejects, is wrong.
- **Costs per item.**
  - tokens = reader `new_tokens` / full `new_tokens`;
  - latency = (reader `gpu_wall_s` + the solver's wall time on the scoring host) / full `gpu_wall_s`;
  - memory = reader `peak_mem_bytes` / full `peak_mem_bytes`.

  Medians and 90th percentiles are taken over all items with both answers, budget answers included. Absolute medians and the
  maximum peak memory are reported per arm.
- **Descriptive measures:**
  - facts_exact of both arms (atoms = world facts);
  - reader finish classes and solver errors;
  - `identical_block`: the reader text equals the full answer's text up to the end of its Statements line. Greedy decoding should
    make these equal: kit38's 35-S43 rows 1–20 were byte-identical between two passes (RESULTS_kit38, run record).
  - Clopper–Pearson 95 % intervals per adapter;
  - per family: world_exact H and the L/H discordant pairs.
- **Seed level:** for L and H and both arms, the five values with their mean, min, max and SD.

## Decision rules

All five adapters decide, as one recipe. There is no "deciding pair" as in kit36–39. If an adapter is missing, the scorer gives
"incomplete" and decides nothing.

- **A1, literal rendering of an independent sampler.**
  - An adapter passes with arm 1 L ≥ 136/160 (85 %, kit37's control threshold of 34/40).
  - 5 of 5 pass: "holds". 0–2 pass: "fails". 3–4 pass: "seed-dependent".
- **A2, construction families.**
  - Per adapter and family: exact two-sided McNemar, arm 1 L vs H, paired by world (40 pairs), Holm over the 4 families.
  - A family has an effect in an adapter if L-only > H-only and Holm p < 0.05.
  - Per family: effect in ≥ 4 of 5 adapters: "structure effect"; in ≤ 1: "no structure effect detected"; otherwise
    "seed-dependent".
- **B1, accuracy of reader+solver.**
  - Per adapter and rendering: exact two-sided McNemar, arm 2 vs arm 1 (160 pairs, one per world), Holm over L and H.
  - Per rendering: arm 2 better (arm2-only > arm1-only, Holm p < 0.05) in ≥ 4 of 5: "reader+solver more accurate"; arm 1
    better in ≥ 4: "model more accurate"; otherwise "not decided".
  - No non-inferiority margin is set. There is no external basis for an acceptable loss, and the user approved the two-sided
    test as proposed. The discordant counts are reported in every case.
- **B2, cost.**
  - An adapter is cheaper on reader+solver if its median token ratio is ≤ 0.40 **and** its median latency ratio is ≤ 0.50.
  - 5 of 5: "reader+solver cheaper". 0: "not cheaper". Otherwise "seed-dependent".
  - **Why these thresholds** (calibration before the freeze, `calibrate_k40.py share` on stored answers): the reader block (start to end of the
    Statements line) is a median 0.175 / 0.178 / 0.179 of the characters of kit37 answers (runs 34, 35, 35-S43; 320, 320 and
    313 answers with a block). It is 0.168 for run 35's kit39 answers. Its 95th percentile is at most 0.225.
  - That is a character share, not a token share: the scoring host has no tokenizer. 0.40 allows about twice the calibrated
    share for longer worlds and other wording. The latency threshold of 0.50 also covers the prompt prefill, which both arms pay.
  - Peak memory is reported and decides nothing.

**Minimum detectable effects** (exact two-sided McNemar):
- A2: 40 pairs at Holm's smallest level 0.0125 need 8:0 (p 0.0078).
- B1: 160 pairs at 0.025 need 7:0 (p 0.0156) or 9:1 (p 0.0215).

## Running on the RTX 3060 (`run_kit40.py`)

- **Training:** `run_kit40.py train --kit KIT35_DIR --seed N --out results\kit40-train-sN --gpu-logger <ps1>`.
  - It checks the kit hashes.
  - A preflight comes first.
  - A finished stage is skipped. An interrupted stage is deleted and rerun from its start.
  - Afterwards `out/` becomes `out_sN/`, and `ADAPTER_sN.sha256` and `SHA256SUMS` are written.
  - The GPU log runs every 15 s.
- **Smoke test** (before the first answer pass): `run_kit40.py smoke … run35=<dir>`.
  - It answers 2 items in both modes.
  - PASS needs: full stopped; reader ended at the block; the reader text equals the full answer's block.
  - FAIL stops the answer passes until the cause is found and reported.
- **Answers:** `run_kit40.py answers --mode full|reader …`, with the GPU log every 60 s. It is resumable. The adapter sha256 is
  checked for run35 and run35s43 and written for all five.
- Every file is written with "\n" line ends. That is the coordinator's fix after kit39's CRLF `SHA256SUMS`.

**Time and memory (estimates, not measurements):**

| Job | Basis | Estimate |
|---|---|---|
| training, one seed | run 31 on this 3060: stage A 5,914 s for 8,564 rows, stage B 20,110 s (VI insight:fb1829dc). kit35 stage A has 11,264 rows: × 1.32 ≈ 7,780 s. Stage B is the same file. | about 7.8 h |
| training, 3 seeds | | about 23 h |
| full answers | kit39 on this 3060: 38.6 / 37.9 / 41.5 s per item; × 320 | about 3.5 h per adapter, 17.8 h for five |
| reader answers | the block's character share is about 0.18, plus prefill: about 8 s per item (a guess) | about 0.7 h per adapter, 3.6 h for five |
| total | | **about 45 h** (the proposal said about 42 h) |

- **Memory:**
  - Run 31 peaked at 12,087 of 12,288 MiB on this GPU (VI insight:fb1829dc). kit35's longest rows equal kit31's: stage A max
    5,153 characters, stage B max 18,071 (`calibrate_k40.py rows`, 30.11.2026).
  - So the same peak is expected (a hypothesis). The 15 s GPU log measures it.
  - kit39 inference peaked at 5,751 MiB in the logger.
- **Order** (the coordinator sets the windows). LC step 2 keeps the night 30.11 → 01.12.
  - From 01.12 → 02.12: s44, s45, s46 (one night each).
  - Then the smoke test and the full answers: run35, run35s43, s44 in one window, s45 and s46 in the next.
  - Then the reader pass for all five.
  - A window may hold less. Every job is resumable, except that an interrupted training stage restarts from its start.

## Stop rules

1. **Before any answer:**
   - the sampler fails the spec check after 3 rounds; or
   - the blind check fails twice; or
   - a unit test fails.

   Nothing runs. Report.
2. **The recipe is not changed.** OOM, NaN or a crash in training is reported with its log and GPU log. A stage may be restarted
   once with the identical command (logged). After that, nothing changes without the user: no gradient-accumulation change, no
   shorter rows, no other GPU.
3. **No re-generation after answers.** Once the first answer exists, the sampler, the items and the scripts stay as hashed.
4. **No selection.** All three new seeds count. If one cannot be trained (rule 2), the decisions are "incomplete", and the four
   adapters are reported descriptively.
5. Only the RTX 3060 runs training and answers, in windows agreed with the coordinator. The kit holds synthetic data only.

## Limits

- **One model family** wrote the spec, the sampler (a separate agent), the checker and the scorer. The independence is of
  implementation and wording, not of model family. The examiner's recount is the independent part.
- The agent's isolation is by instruction, checked by its tool log and a code grep. It is not technically enforced.
- **The frame is ours** (system text, "Situation:", the question line). Only the sentences and the world distribution are locked.
- **The world distribution** is the sampler's, within the spec's bounds. The bounds are those of the training generator
  (1–3 statements, 0–4 lines, 0–2 sources per statement, one author per statement), so the locked evaluation tests wording and
  sampling, not larger worlds.
- **Hardware is confounded with seed.** Run 35 trained on a rented RTX 3070, 35-S43 on our own RTX 3070, and s44–s46 on the RTX
  3060. Same-seed retraining on another GPU has changed results before (FINETUNING_PAPER §7). The seed spread therefore includes
  a possible hardware effect.
- **The two cost components are measured on different hosts:** the generation on the 3060, the solver on the scoring host.
  Both are reported separately.
- **The reader arm stops at the Statements line.** It measures this architecture with this model. It says nothing about a reader
  trained for the task alone.
- **The token threshold** is calibrated on character shares, not token shares.
- **Five seeds** estimate a spread, but only roughly (McCoy et al. used 100).
