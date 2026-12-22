# PREREG CT S1 part B — Amendment 2: seed 2 of every arm on the RTX 3060

Status: FROZEN when its sha256 is in PREREG_CT_S1B_AMEND2.sha256 and committed. Written 26.11.2026 (date -u) BEFORE any scored
part-B run: none has started (the 3070 slots begin 27.11 06:00 UTC); only the unscored probe and smoke of Amendment 1 exist.
Reason: the coordinator offered the idle RTX 3060 (user's request to use it) so that part B ends earlier; conditions set by the
coordinator are adopted below.

## Hardware split (fixed now, balanced across arms)
- RTX 3070 (8 GB, Linux, image claude-ft-bench:cuda-gcc): seeds 0 and 1 of D, G and GR (6 runs).
- RTX 3060 (12 GB, Windows 11, native venv23, Python 3.13): seed 2 of D, G and GR (3 runs), order GR, G, D.
Every arm has the same GPU mix, so the GPU is never confounded with the arm. The primary test (seed 0, McNemar, Holm) runs
entirely on the 3070; the replication check (same direction in seeds 1 AND 2) spans both GPUs.

## Same versions on both GPUs
torch 2.7.1+cu128, transformers 5.23.0, peft 0.21.3, clingo 5.8.3, Qwen/Qwen3-0.6B revision c1899de2…. Evidence for the 3060 before
the kit: the peer's own runner logged exactly these versions on 24.11.2026 10:01:02 UTC (exchange repo STATUS.md, TASK-Z3-3 entry:
`torch 2.7.1+cu128 cuda 12.8 gpu NVIDIA GeForce RTX 3060 {'transformers': '5.23.0', 'peft': '0.21.3', 'clingo': '5.8.3'}`).
The 3060 runner checks all four versions and CUDA again before anything else and stops with ENV ERROR on any difference. Every run
records its versions: train_done.json `env` (torch, cuda, gpu, transformers, peft, revision) now also holds `clingo`, and eval.json
`env` the same (s1b.py change; identical code on both GPUs).

## Reporting
analyze_s1b.py prints, in addition to the frozen tests: the GPU and versions per run, and the solved counts per arm, condition and
test file as mean of seeds 0–1 (3070), seed 2 (3060), and pooled mean of seeds 0–2. Cross-GPU numerical nondeterminism (fp32
kernels, Linux vs Windows) exists and is not separated from seed variance; it is named as a limit in the result.

## Execution on the 3060
Kit ct-s1b/ in the private exchange repo (synthetic data only: built from part A's generator data, ct_items / gen_traces_synth;
scanned before the push), runner run_ct_s1b_3060.py: code hashes, versions, data hashes, an unscored memory probe (GR, 3 steps on
the 48 longest rows), then GR s2, G s2, D s2 one at a time (train 1 epoch + eval of 1,800 items), each pushed to
results/ct-s1b-3060/<arm>_s2/ (train_done.json, train.log, eval.json.gz, job.out, SHA256SUMS); adapters stay local. Worst case
≈ 9 h. The kit push needs the user's OK (asked by the coordinator).
The 3070 guard is restarted with seeds 0 and 1 only (6 runs, worst case ≈ 18 h in the slots 27.11–28.11).
