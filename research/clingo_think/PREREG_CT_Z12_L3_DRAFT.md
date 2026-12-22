# DRAFT PREREG CT Z12 lever 3: Qwen3-1.7B in bf16 on the RTX 3070, with a 0.6B bf16 control

Status: **DRAFT, revision 2, not frozen.**
- Revision 1 (clingo-think 3111d57f, sha a605e2de…) listed four options.
- The user chose option A: "3070 mit halber Genauigkeit", relayed by the coordinator and received about 09:03Z on 2026-12-04
  (date -u). That means Qwen3-1.7B in bf16 on the RTX 3070, no RunPod.
- The coordinator asked for a 0.6B bf16 control, so that precision and size are not confounded, and for the known bf16 risks and
  their signs.

The lever is queued on the RTX 3070 after lever 2 and the seed-0 gate of lever 1. It is frozen only after the coordinator's check,
with code and data hashes, before any job.

## 1. Question

Does a larger model of the same family read the held-out wording that Qwen3-0.6B copies unswapped? In CT-S2, the inverse link of
phrasing family 3 is copied without the argument swap in 204 of 207 clauses in every GR seed (RESEARCH_Z12_2026-12-04.md, recounted
04.12.2026).

The literature gives only a direction: translation errors fall with model strength (LINC, arXiv 2310.15164v2, §5.1; PAL, arXiv
2211.10435, §6). No source formalises with a model below 6B.

## 2. Model facts (Qwen3 model cards and config.json, read 04.12.2026)

| | Qwen3-0.6B (S2) | Qwen3-1.7B |
|---|---|---|
| parameters (non-embedding) | 0.6B (0.44B) | 1.7B (1.4B) |
| layers, heads Q / KV | 28, 16 / 8 | 28, 16 / 8 |
| vocab, tied embeddings | 151,936, yes | 151,936, yes |
| stored dtype (config.json) | bfloat16 | bfloat16 |
| weights in fp32 / bf16 (our arithmetic) | about 2.4 / 1.2 GB | about 6.9 / 3.4 GB |

The RTX 3070 has 8 GB. Weights alone in fp32 take 6.9 GB, so 1.7B in fp32 does not fit; in bf16 they take 3.4 GB.

## 3. Precision recipe

Only precision changes against the S2 recipe:
- **Base weights:** frozen, loaded in bfloat16.
- **LoRA, optimizer, loss:** LoRA weights and optimizer states in fp32 (PEFT's adapter upcast). The loss is computed on fp32 logits.
- **Unchanged:** r 16 / α 32, lr 2e-4, one epoch, effective batch 16, activation checkpointing, Amendment 3 OOM handling.
- **Decoding:** greedy, with the S2 budget rule.

The code change is limited to the model loader:
- one switch, --bf16, in a copy of the loader;
- recorded in the run's train_done.json and eval.json (env.precision).
- The frozen S2 code is not edited.

## 4. Known bf16 risks and how a bf16 failure would show

**Risks:**
- **Speed.** Measured on this RTX 3070 (VI erkenntnis:cede21e7, 15.11.2026; Qwen3-0.6B LoRA, 240 steps): bf16 46.4 s, fp32 43.6 s.
  So bf16 buys memory, not speed. The time estimates below scale from fp32 times.
- **Rounding.** bf16 keeps 8 bits of mantissa (fp32 24). Small logit differences can flip greedy choices, and results may depend on
  batch composition and sequence length. On our AMD host (not this GPU), bf16 logits of one position drifted by up to 0.625 between
  sequence lengths (AGENTS.md, kNN-LM note).
- **Training.** Updates can be lost to rounding in bf16 weights. They are kept in fp32 here (§3), so the residual risk lies in the
  bf16 forward activations.
- **Confound.** Size and precision change together. The control of §5 separates them.

**Signs of a bf16 failure, and the rule for each:**

| sign | rule |
|---|---|
| A NaN or inf in the loss or grad_norm | The run stops at the first one (NaN guard). It is reported as a bf16 failure, not as a result. |
| The 0.6B bf16 control diverges from its fp32 reference (S2 GR seed 0, same data and seed) | Diverges means: its testI or testT7 first-try share falls below 0.95 (the fp32 reference scores 1.000 on both), or its logged training loss (every 20 steps, runs/GR_s{n}/train.log; the S2 logs end at 0.0 after rounding to 4 decimals) lies outside the band spanned by the three fp32 GR seeds ±0.02 at more than 10 % of the logged steps. Then the 1.7B bf16 results are reported as confounded by precision, and no size claim is made. |
| The 1.7B run's testI share is below 0.95 | It is marked as damaged, as in lever 1's guard. |

## 5. Arms, order and test files

| order | job | role | approx. time on the RTX 3070 (Schätzung) |
|---|---|---|---|
| 1 | GR-0.6B-bf16, seed 0 | precision control against S2 GR seed 0 (fp32) | about 3 h (bf16 ≈ fp32 time) |
| 2 | GR-1.7B-bf16, seed 0 | gate | about 8.5–9 h (≈ 2.9 × the 0.6B time, by parameter ratio) |
| 3 | GR-1.7B-bf16, seeds 1, 2 | replication | about 17–18 h |
| 4 | D-1.7B-bf16, seeds 0, 1, 2 | prose arm at equal training (Z12 condition C1 > prose) | about 30 h |

- Before job 2, one training step on the longest training row (s2.py's --longest-probe path) checks the fit in 8 GB (S2's 0.6B
  fp32 GR peaked at 4.43 GB, mem_gb in train.log). If it does
  not fit, the lever stops and goes back to the coordinator; there is no silent change of batch or length.
- Training data: S2 setting c2, families 0–2, the same 10,000 items. If lever 1's test files exist by then, testD7F4 and testD5F4
  are added as tests. Training stays on families 0–2, so that only size (and the controlled precision) changes.
- Each job needs its own day window (06:00–21:30Z). Job 2 alone fits one window; the whole lever needs about 4–5 day windows.

## 6. Gate, hypotheses, falsifier

- **Gate (job 2):** the share of correct inverse clauses on testD7 (CT-S2's family 3), counted with z12_failure_anatomy.py's rule,
  and C1 on testD7.
  - It continues to jobs 3–4 only if the control (job 1) shows no bf16 failure (§4) AND ≥ 10 % of the link-inverse clauses are
    correct in GR-1.7B-bf16 seed 0.
- **Prediction (H):** ≥ 50 % correct inverse clauses in GR-1.7B-bf16 seed 0, against 2 / 0 / 2 of 207 for the 0.6B fp32 GR seeds.
- **Falsifier:** under 10 % correct. Then size up to 1.7B does not supply the unseen wording, and only lever 1 remains.
- **Z12 criterion (reported as the goal states it):**
  - C1 ≥ 0.80 on the unseen-phrasing files;
  - C1 > D-1.7B-bf16 (exact McNemar, seed 0, replication in seeds 1–2);
  - ≥ 0.70 at depth 5 and 7.

## 7. Limits

- bf16 and size: the control separates them only for the 0.6B model. A bf16 effect that appears only at 1.7B would not be caught.
- Time is estimated from the parameter ratio. Memory pressure (logits, checkpointing) can change it, and the job's watchdog uses
  the window end.
- One GPU and one hardware line, as S2.
