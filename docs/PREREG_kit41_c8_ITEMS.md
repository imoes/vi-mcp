# PREREG_kit41_c8, items: sampler run, checks and blind check (02.12.2026, before any answer)

PREREG_kit41_c8 was frozen in 2de141ce (12:01:49 UTC) before the sampler ran. This file records the run and its checks as that
prereg's protocol asks. Nothing in the prereg is changed.

## The independent sampler

The agent worked in a new empty directory and got only SPEC_kit41_sampler.md (a00e2826…). It finished after 6 tool calls of its own.

| File | sha256 |
|---|---|
| `gen_kit41.py` | 3320bd38d2c97c94a7f7a3f39bd76a77dfde285f595ee5881179643f3a160d6f |
| `worlds_kit41.jsonl` (320 worlds, Random(4101)) | 3bb381bfb9ac5c10fd41e5da7d8f322b133aacaf3385fb3fcaec0f6d144e6b3f |
| `WORDINGS.md` | de7e3d2d290e08b8525615b1ae502467282b33398ee487f22fe671f4932c1027 |
| `FAMILY_M.md` (sealed, see below) | 45af94d34f8ca5d57f15c94b4eb2e9f82a6a2e103875d7d8cd52bd71dbe1fc61 |
| `REPORT.json` | 257a078910df57155d8ddf3b132eb08243b060a0dcaa719fc09fbf8c820874be |
| `README.md` | fec385cc9869456fa66528059fc9e595668782dbceba373cbb65f3bcda95af56 |

**Checks.**
- **Reproduction:** `gen_kit41.py` was run again in a separate empty directory on the scoring host and gave the same
  `worlds_kit41.jsonl`, byte for byte (3bb381bf…).
- **Code** (`audit_k40.py code`): 0 non-standard imports. The flagged "paths" are the shebang `/usr/bin/env` and three uses of the
  integer-division operator `//`. No file path outside the directory.
- **Transcript** (`audit_k40.py transcript`): 7 tool calls (Bash 5, Write 1, hand-back 1), **0 accesses outside its directory**.
  - 15 injected context entries: hook lines and system additions. As in kit40, these are hint lines with hit counts.
- **Spec check** (`build_c8.py`, afc0c1c6…): passed in the **first round**. No error list was returned and no fix round was needed.

## Items (`build_c8.py`, built twice with the same output)

| File | sha256 |
|---|---|
| `eval_c8_V.jsonl` (160 literal items, validation) | 2790620e3d485c40b6cfda1656a093d14fdac72e750bd326af392144f25fab79 |
| `eval_c8_T.jsonl` (160 literal items, test) | baf289d22f35b3358f86b25e72521de44fcff4ad389d262cdcf19394da8e1c1f |
| `eval_c8_M.jsonl` (320 M items, **sealed**) | a68a04a9e992ff0258a90cefa55e79066855a6f2dfe04065d2804c1b9017bd6b |
| `report.json` | e4ccdce8a513956b63845eb8242833575266a0b51ebf6fbabb1b07347140d534 |
| `blind_sample.jsonl` (seed 4104) | c4c922775c9d1ff8f94a3375f4febbd9eb07df92256ea495dbbf0b8fd6b997ae |

- **Worlds:** 105 with 1 statement, 123 with 2 and 92 with 3. The 3,166 facts give 3,166 literal sentences.
- **Gold values** (as counted by the builder over the gold answers of the literal items): b 224, f 49, n 50, t 34.
- **Training overlap** (kit35 stage A and B, 4,264 keys): **2 worlds, 113 and 220**. They are kept and listed, as the prereg says.
- **M** (counts only): 1,237 sentences, of which 2 state 1 fact, 541 state 2 and 694 state 3. There is no one-fact sentence in a
  world with more than one fact.
- **Sealed:** `eval_c8_M.jsonl`, `FAMILY_M.md` and the M part of `worlds_kit41.jsonl` are not read by the author before
  PREREG_kit41_c7 is frozen. `gen_kit41.py` is also not read beyond the audit's grep, because it contains the M construction.
  **Named exposure:** checking the audit's flagged "//" printed 3 lines of `gen_kit41.py` (lines 271–274). They split a
  world's facts into sentence sizes of 3 and 2 (`[3] * (n // 3) …`), no wording and no construction. The counts above give
  the same information.

## Blind check of V/T (before any answer)

**Sample.** `blind_sample.jsonl`: 10 worlds (18, 37, 67, 105, 106, 246, 269, 285, 292, 312), literal only, 115 sentences.

**Checker.**
- An agent in its own empty directory, `situations.json` (0174268f…).
- It got only the numbered sentences and the fact definitions, and wrote the facts per sentence (`checker.json` 67a991f3…).
- It reported no doubts.
- Transcript: 4 tool calls, 0 accesses outside its directory.

**Mechanical comparison** (`audit_k40.py blind`, `compare.json` 68594796…): **115 sentences compared, 0 differences.**

**Result: pass, with no sampler error.**

## Next

- TASK-KIT41-C8 goes to the coordinator before vi-ft-kits:
  - reader answers of the five kit40 adapters on `eval_c8_V.jsonl` and `eval_c8_T.jsonl`;
  - the script is `phil_answers_k40.py`, unchanged (25c7b29e…);
  - about 3 h.
- Scoring with `score_c8.py` (f431178f…), twice, then the coordinator's recount.
