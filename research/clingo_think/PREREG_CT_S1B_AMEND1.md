# PREREG CT S1 part B — Amendment 1: activation checkpointing and an out-of-memory split in evaluation

Status: FROZEN when its sha256 is in PREREG_CT_S1B_AMEND1.sha256 and committed. Written 25.11.2026 18:57 UTC (date -u), after
the unscored smoke failed and BEFORE any scored part-B run. No part-B result exists; the smoke produced no evaluation.

## What happened (evidence)
The frozen smoke (run_ct_s1b_3070.sh, job `smoke`: arm G, seed 0, 30 steps) started 18:30:08 UTC on the RTX 3070 (8 GB) and
ended 18:30:32 UTC with exit 1 (runs/queue.log). runs/smoke/train.log: step 1 of 30 done, loss 2.2528, peak 7.66 GB allocated;
runs/smoke.out: `torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 480.00 MiB` in `loss.backward()` (z3q.py line 141).
The frozen recipe is fp32 without activation checkpointing; part-B rows reach 927 tokens (G), 879 (D) and 1,137 (GR)
(data/audit.json), longer than the rows this recipe was used for before.

## Changes (code only; data, hypotheses, tests, decision rules, recipe unchanged)
1. **Training: activation (gradient) checkpointing** (s1b.py cmd_train wraps z3q.tok_and_model: `gradient_checkpointing_enable(
   use_reentrant=False)`, `use_cache=False`). z3q.py itself is unchanged. The backward pass recomputes the same forward pass;
   LoRA dropout is 0, so the gradients are the same computation (floating-point order may differ). Memory and time change, not the
   recipe: fp32, LoRA r 16 / α 32 on the same modules, lr 2e-4, warm-up + cosine, 1 epoch, effective batch 16 (micro 1 × 16).
2. **Evaluation: out-of-memory split.** If a generation batch (16 prompts, greedy) runs out of GPU memory, it is split in halves and
   generated again, recursively down to one prompt (a single prompt that still runs out of memory is a technical failure of the run).
   Every split is counted in eval.json `oom_splits`. Greedy decoding with left padding: a different batch can change floating-point
   details; this is named as a limit, not corrected.
3. **Runner: memory probe job `probe`** (NOT scored): arm GR, seed 0, 3 steps on the 48 longest GR rows (`--longest-probe`),
   training only. It runs before the smoke and shows that the longest rows fit. If the probe fails, no scored run is started and
   the coordinator is told.

## Order
probe → smoke (both unscored) → the GPU hours from the smoke go to the coordinator → scored runs D/G/GR × seeds 0–2 in the slots
the coordinator assigns. Code hashes after this amendment: code.sha256 on the GPU host (s1b.py, run_ct_s1b_3070.sh changed).
