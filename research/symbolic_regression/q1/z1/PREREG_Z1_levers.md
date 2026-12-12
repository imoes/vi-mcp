# PREREG Z1 levers: conversion levers on a fresh 2Wiki set (frozen 2026-12-07T10:34Z (date -u), before any fresh6 data)

Status: FROZEN. Draft 1 (28093884) and draft 2 (7d6b3e81) were checked by the coordinator; their corrections are in this text.
This file and every file in PREREG_Z1_levers.sha256 are committed together in the freeze commit. fresh6 does not exist yet:
make_fresh6.py runs only after the coordinator has confirmed this commit, and the GPU slot starts only on the coordinator's
signal.

Basis:
- RESULT_Z1_levers_dev.md and HANDREAD_Z1_readok.md, both development on the spent fresh5.
- Mandate: the user's decision of 07.12.2026, "Alle vier"; lever 5 added by the coordinator inside that decision.

## 1. Question and hypotheses
- Question: do the conversion levers FINAL = {L1s, Bw, C, D} (z1_levers.py), applied unchanged to the frozen pipeline, bring the 8B
  teacher merge to official alias EM ≥ 80 % on a 2WikiMultiHopQA set nobody has looked at?
  - The 8B teacher merge is T-FIRST = pref(pref(8B P0 reads, R3r), base).
- **H1 (gate, §5):** levered 8-P0 T-FIRST reaches official alias EM ≥ 80.0 % on fresh6, and the levers' harm stays ≤ 3 per 100.
- **H2 (descriptive only):** the levers gain more questions than they lose on the same reads. Measured by an exact one-sided McNemar
  (sign) test on the discordant questions of levered vs unlevered T-FIRST, α 0.05.

## 2. Data: fresh6
- `make_fresh6.py` (sha256 8d230ebc…) = make_fresh5.py (4a38d043…) with only the seed string changed, to "q1-fresh6-2026-12-07":
  - 100 questions per type from the 2Wiki dev set (scorer q1data/dev.json, 48b9bdc6…);
  - disjoint by `_id` from the USED files;
  - prints counts only.
- USED files (sha256, checked 07.12.2026 10:2x UTC):

  | file | sha256 |
  |---|---|
  | dev_devel400.json | d4ae11a38e627209b171ed4b8465f8961d6e633718e12923dc379e32c932020c |
  | dev_fresh400.json | 49123438d02479f94a346510b74fe001bf79e9b154ceec75e12df761fad433af |
  | dev_fresh2_400.json | c6aaddd2266c4d25524e0dc09cf9091e506d0ef1ec45051efe313521879b99d5 |
  | dev_fresh3_400.json | 2682689b2ac240e9ab83dcf82278894b9e3a279924d362b3ecb71b594749b37d |
  | dev_fresh4_400.json | 448abff0d714b8318822858ef63026e1479aa8249f393bef66d445e5a17225e9 |
  | dev_fresh5_400.json | 5bc118d48df631e26e8c9f388e1d9810628969d252dc4aefff008eee2ff3deca |

  The first five are step 1's exclusion list (PLAN_Z1_step1.sha256); fresh5 is added.
- Generated **after** the freeze commit, on the workstation. dev_fresh6_400.json's sha256 is recorded in the result. Nobody reads its
  questions before the scoring.

## 3. Reads (the coordinator's GPU step, on the RTX 3070 host where step 1 ran)
Order:
1. The 0.6B reads on all 400.
2. `z1_levers.py sample` on the workstation.
3. The 8B teacher reads in the order of teacher_order.json: S first, then the rest.

Thus S is complete first, and the estimator fallback (§5) stays possible if the slot ends early.
- **0.6B readers** (step 1's small slot, z1_slot_1.sh `small` with the fresh6 file):
  - q1_read_v2.py sha256 5c6e9c6d…, `--per-type 100 --seed 11`;
  - R3r: `--adapter` (adapter_model.safetensors f94be8b9…, as PLAN_Z1_step1.sha256) `--shots 0`; base: `--shots 2`;
  - container image claude-ft-bench:cuda-gcc, image id sha256:cd9009f18d70…, created 2026-11-15;
  - base model Qwen/Qwen3-0.6B from the host's HF cache, snapshot c1899de289a04d12100db370d81485cdf75e47ca (refs/main, file time
    2026-11-15), with HF_HUB_OFFLINE=1.
  - The adapter file belongs to root and the session user cannot read it, so its sha could not be checked today. The slot script
    hashes it inside the container before reading and stops on a mismatch.
- **8B teacher P0:**
  - q1_read_teacher1.py sha256 64eab692…, `--prompt P0 --ids teacher_order.json`.
  - Server: llama.cpp image ghcr.io/ggml-org/llama.cpp:server-cuda, **pinned by image id sha256:c6fd6053d3b6…**. Labels: version
    b11434, revision 5e03bdd8700948b9c41c54dd1b00f28a2aebc03f, created 2026-10-06. It is the only local image of that tag.
  - Server arguments as step 1: `--n-gpu-layers 99 --ctx-size 8192 --parallel 1 --flash-attn on --jinja`.
  - Temperature 0, thinking off, no max_tokens / n_predict.
  - **GGUF, pinned:** ~/vifacts/models/Qwen3-8B-Q4_K_M.gguf of the slot user.
    - Size 5,027,783,488 B, mtime 2026-11-22 15:52:13Z.
    - sha256 d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785.
    - Checked by the coordinator by ssh as the slot user, 07.12.2026 (its message; the time it gave, ~11:10 UTC, lies after this freeze by date -u and is an estimate).
  - The file is unchanged since its download on 22.11: its sha equals the download-time sha.txt of 2026-11-22 15:52:16Z, written for
    "Qwen3-8B-Q4_K_M.gguf.part". Step 1 (01.12) read from this path, so it is very likely step 1's file. Step 1 recorded no sha.
  - **Correction of draft 2:** draft 2 said the file was "no longer at step 1's path". That was wrong. My check ran as a user who
    cannot list that directory (drwx------ of the slot user), so the file looked absent.
  - The image: step 1 recorded no image id. That the pinned image is step 1's is a strong Hypothese: it is the only local image of
    that tag, and it predates step 1.
- **Slot script z1_slot_6.sh** (a copy of z1_slot_1.sh; sha256 pinned at the freeze). Before the GPU is used, it checks:
  - the input hashes (expected_6.sha256);
  - both image ids;
  - the GGUF's sha256;
  - the R3r adapter's sha256, read **inside the container** because the file is root-owned, against f94be8b9…;
  - that nvidia-smi answers without error (that host had a driver/library mismatch on 2026-12-05).

  Any mismatch stops the slot before a single read. The vision server stays off for good (user decision 06.12.2026), so the script
  neither stops nor restarts it. It starts only when no GPU compute process, no claude-* container and no z3q.py runs. Mode `small`
  runs the 0.6B reads; mode `teacher8` runs cell 8-P0 on `--ids teacher_order.json`. They are separate launches with
  `z1_levers.py sample` between them.

## 4. Pipeline (frozen by sha256 at the freeze)
- reader_merge.py b4964509… (pref) and stated_recall.py 4467fb8e….
- The scorer runtime, the same as step 1:
  - official_score.py 7f9170e9…, q1_oracle.py 71ad56a7…, g8_eval.py fb29c385…;
  - goal_templates.py 7f457a63…;
  - kin_selected.jsonl 1a38508b…, kin_inference_g2.json 50fecc6f…;
  - q1data/dev.json 48b9bdc6…, denote2.jsonl ab5f4c60…, train_sample_q1.json 01754df3…;
  - ids/dev.json 21b0a6ff…, id_aliases.json f08ffcb6….
- **z1_levers.py** (sha256 54169975…, in PREREG_Z1_levers.sha256):
  - lever set FINAL = (L1s, Bw, C, D);
  - commands `sample` (S = levered-PREF-wrong + 100 levered-PREF-right, seed "q1-fresh6-S-2026-12-07") and `score` (§5).
- **The freeze commit records the self-test.** With every switch off, 0 differences against the frozen per-question files in all 5
  arms on fresh5. The development table of RESULT_Z1_levers_dev.md is reproduced: levers_dev2.json sha256 d576c132…, the same file
  as at ea1a769a.
  - Before the freeze, the self-test after adding `sample`/`score` gave 5 of 5 arms with 0 differences, and `run` gave d576c132…
    again.
  - Plumbing tests of `sample`/`score` on fresh5 copies, which are not results:
    - with the teacher replaced by R3r's own reads, both modes give 73.50 %, equal to levered PREF;
    - step 1's 8B reads, which cover a different S, give UNDETERMINED.
- Levers L2 and L3 are **not** in the test. In development they gained nothing and cost 1–2 questions.
- **The answer-form normaliser is left out** (the coordinator's decision). None of the 14 answer-form predictions of the hand read is in
  the official alias list, so a normaliser would be guessing at 2Wiki's label style.

## 5. Measures and decision rule (fixed now)
- **Completeness:**
  - Both 0.6B readers must have read ≥ 95 % of the 400 questions, otherwise UNDETERMINED.
  - Mode **measured**: the teacher has read ≥ 95 % of all 400.
  - Mode **estimator**: below that, but ≥ 95 % of S.
  - Otherwise UNDETERMINED.
  - A question that a reader of the arm did not read counts as wrong.
- **Primary (measured mode):** the official alias EM (official_score's em_alias, alias and demonym sets of id_aliases.json) of levered
  T-FIRST on the 400 questions.
- **Lever harm:** lost = questions that levered T-FIRST gets wrong and unlevered T-FIRST gets right on the same reads.
  harm = 100 × lost / (questions unlevered T-FIRST gets right).
- **Estimator mode (fallback):** step 1's estimator on S.
  - estimated EM = (levered-PREF right + gain × |S wrong| / |S wrong read| − harm rate × levered-PREF right) / 400.
  - harm rate = the share of read S-right questions that levered T-FIRST loses.
  - The harm of this mode is the larger of: 100 × harm rate, and the lever harm on the read S questions.
- **Outcomes:**
  - **PASS:** EM (or estimated EM) ≥ 80.0 % **and** harm ≤ 3 per 100 → "GO, BabyLM-valid: propose distilling the 8B P0 reads into
    R3r", for the user's go (step 1's rule).
  - **FAIL-HARM:** EM ≥ 80.0 % but harm > 3 per 100 → not GO; report.
  - **FAIL:** EM < 80.0 % → report; the next Z1 step is the user's decision.
  - **UNDETERMINED:** as above.
- **H2's McNemar is descriptive only. It cannot turn a FAIL or FAIL-HARM into a PASS, and it cannot change a PASS.**
- Descriptive, no gate:
  - unlevered T-FIRST;
  - levered and unlevered PREF on all 400 (the 0.6B-only system);
  - gained and lost ids;
  - right answers per type.

## 6. Predictions (written before any fresh6 data)
- Levered 8-P0 T-FIRST lands at 78–82 %. Fresh5 development gave 81.28 % estimated, on a set the levers were tuned on.
- Whether it reaches 80 % is about even. The development margin is 5 questions of 400 (Schätzung).
- Lever effect on the 400 (T-FIRST): +4 to +8 gained, at most 2 lost, so harm well below 3 per 100.
- Levered PREF (the 0.6B alone) stays below 76 %. On fresh5 it was 73.50 % against 71.75 % unlevered.

## 7. Limits named now
- The levers were designed after reading fresh5 questions, and v2 after reading its losses. fresh6 is their first test.
- One draw of 400. One quantisation of the 8B teacher; its GGUF is very likely step 1's file (§3), proven only to be unchanged since 22.11. Wikipedia text is likely in
  the teacher's pretraining.
- EM with official aliases inherits 2Wiki's gold-label forms. Answer form is the largest class of the remaining errors
  (HANDREAD_Z1_readok.md), and nothing here addresses it. A normaliser would guess at the label style; none of the 14 forms of the
  hand read is in the alias list.
- The scorer's place ids (q1_oracle.PLACES) depend on question order. The order is fixed: PREF in the R3r reads file order, T-FIRST in
  the teacher reads file order, as in the frozen pipeline.

## Resolved before the freeze (coordinator, 07.12.2026)
1. The GGUF: no download. The step-1 path holds the file, unchanged since 22.11 (§3).
2. The adapter hash check runs inside the container, in z1_slot_6.sh (§3).
