# Freeze of the blind set `blind_z2b`

Frozen by the coordinating session on **2026-12-11T11:52:36Z** (date -u), under brief §8.3 (docs/Z2B_AUTHOR_BRIEF.md, sha256 64d902b5…).
From this point on nothing in the set changes. This note holds hashes only and no task content.

| File | sha256 |
|---|---|
| blind_tasks.py | 1c01a047e3c0453bf2205c802ceaa98203e3aed9a1abfba2c8c3f9b4ef7a1352 |
| classes_blind_z2b.json (sealed) | 1b0a131b2173e060d90e547e5ecfb3d630560cd78282d78798ace8f606b32f81 |
| check.py | fdd0101b536a81e89e5897388d1bfee4be96f2f25770e1dc9a64b475619b987a |
| check_output.txt | d11294c3a53b6931f1b03ec9c55e97a1f9ab93a17eb1f0dadbc7757296362aee |
| gen_tasks.py | 384b1fec861b1aa51fdedceb637844039e455202ac300f5e126b8fb9083fe6d7 |
| README.md | 6539cae71b13c4a84c068479990377917ed3d3f4f929136a6642f3bf2a17353d |
| SHA256SUMS (over the six files above) | e667c37fd4980819b7d53e44ba8584e44515030aab59025869f7806b33d35391 |

- **Who and how:**
  - The author was Codex CLI 0.169.0 (gpt-6.1-sol, effort high), attempt 2. Attempt 1 failed in the environment and produced no task.
  - There were two reviews by fresh Codex runs. Review 1 was short; review 2 used the strict form, with 200 of 200 (task, check) pairs
    and 0 problems.
  - The isolation, the egress relay and all metadata are in docs/Z2B_CODEX_RUNBOOK.md §1b–§1e.
- **Where the files are:** they are stored read-only outside the repository. They enter the repository only after stage 2 has been
  counted and unsealed.
- **Closed until the stage 2 result has been counted:** the class file, both review reports and the generation README. Strand 72
  and the coordinating session have read no task.
- **Stage 2 waits** for the readings of the window test (docs/PREREG_Z2_W2N_WINDOW.md). If those change what stage 2 measures, the
  user decides before any stage 2 run.
