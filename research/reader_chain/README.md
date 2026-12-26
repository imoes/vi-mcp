# Reader chain (research code, not packaged)

Version 1.0 is chain A from qread3: numbered sentences, then one call per sentence with untrained Qwen3-4B (Q8_0), then clingo
through the kollektiv package. The design, the decisions and their evidence are in [docs/READER_CHAIN.md](../../docs/READER_CHAIN.md)
(revision 2).

| File | What it is |
|---|---|
| `reader_chain.py` | The chain: `CHAIN` pins, `sentences`, `split_clauses`/`pieces`, reply parsing, `load_program`, `derive_facts`. No model call. |
| `split_s4.py` | Frozen byte copy of the stage-4 clause splitter (vi-mcp-sr c6b56692, sha256 ef9fe91e…). It stays off in 1.0: gate G1 measured that it harms the 4B (226 against 214 of 240, docs/RESULTS_reader_chain_G1.md). |
| `r0_check.py` | R0: code equivalence on stored outputs, CPU only. |
| `test_reader_chain.py` | Unit tests that need no data and no model. |
| `results/R0.json` | R0's result: counts and hashes only. |

**Run R0** (about 35 s), with the data root that holds `kit42/` and `qread3s3/`/`qread3s4/`:

```
OMP_NUM_THREADS=4 PYTHONPATH=<venv with clingo 5.8.3>/lib/python3.12/site-packages \
  /usr/bin/python3.12 -B research/reader_chain/r0_check.py <data root> research/reader_chain/results/R0.json
```

Exit 0 means all three checks passed:
- the stage-3 score is reproduced byte for byte through the chain's parser and `derive_facts`;
- the gold verdicts are reproduced;
- the splitter gives the recorded pieces.

## Gate G1 (decided 26.12.2026)

`g1_score.py` scores stage 4's frozen calls read by the 4B: the clause split (P) against one call per sentence (S), with gate R3 first.
Prereg `docs/PREREG_reader_chain_G1.md` (f6ea8c65), results `docs/RESULTS_reader_chain_G1.md`. The run's outputs are in `results/`:
- `G1.json` (d8153097…), `G1_score_s4.json` (8a4d7543…), `G1_run_4b_SHA256SUMS` (e2069c99…);
- `G1_constant_baseline.json` (the trivial baselines, committed before the prereg);
- `G1_validation_1p7b.json` (the scorer on stage 4's spent 1.7B run).

Decision: the split stays out of version 1.0, because under both readings it is worse and harmful (S 226, P 214 / 202 of 240).
