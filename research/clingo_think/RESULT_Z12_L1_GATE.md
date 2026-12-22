# Result of the PREREG_CT_Z12_L1 gate (§6): GR-P seed 0

**Status:** this is the gate registered in PREREG_CT_Z12_L1.md §6 (frozen 221fcf40; Amendment 1, the Qwen4 teacher, frozen dab40af5
before any Qwen4 call). It decides only whether the full run (§7) starts. It does **not** decide goal Z12, which needs the full run:
the C1 bars on testD5F4 ∪ testD7F4, L1-H1 against the prose arm, and seeds 1 and 2.

**Order:** the eval file was sent to the coordinator unread. The coordinator recounted it with an independent script (18:43–18:44Z),
and only then was the frozen gate script run (18:45Z). Both counts agree exactly.

## 1. Run

- **Where:** RTX 3070, job directory ct-z12-l1, runner run_z12_l1_3070.sh (CODE_Z12_L1_RUN.sha256 OK). Times are UTC on 04.12.2026,
  from runs/queue.log.
- **Vision server:** stopped at 15:19:37 and restarted at 18:42:21. Its probe answered at 18:42:31 ("OK").
- **Job GR:0:** started 15:19:37, ended 18:42:19, exit 0. The 21:30 watchdog did not fire.
- **Training:** 750 steps over 12,000 rows, 7,573,379 tokens, 5,138 s (train_done.json).
  - Environment: torch 2.7.1+cu128, transformers 5.23.0, peft 0.21.3, clingo 5.8.3, rev c1899de2.
- **Run checks (coordinator):** budget 384, 0 OOM splits and 0 budget hits in every test file.
- **Outputs:** copied read-only to the local data store; `sha256sum -c` against the host's SHA256SUMS gave 5 of 5 OK. The adapter
  weights are root-owned on the host and were not copied.

  | file | sha256 |
  |---|---|
  | eval.json | d6d0030fcb4dbb30a3cf13b3ba77dc24cae8adb40af0ea8bb515845a5fd56f25 |
  | train_done.json | 5dae9412… |
  | train.log | 65bd5334… |
  | adapter_model.safetensors | e67fe200… |

- **Gate output:** results_z12/gate_z12_l1_GRP_s0.json, sha 7331a630…, from
  `python3 -I z12_l1_gate.py <data> <eval.json>` (gate script sha 18bedbc4…, equal on the host).

## 2. Gate (§6)

| criterion | bar | gate script | coordinator's recount | holds |
|---|---|---|---|---|
| (a) C1 = GR "info" on testD7F4 | ≥ 0.70 (420/600) | 0.9433 | 566/600 | yes |
| (b) link-inverse clauses written correctly on testD7 (first try) | ≥ 0.50 | 201/207 = 0.9710 | 201/207 (also under a renaming-tolerant parse) | yes |
| guard: testT7 first try | ≥ 0.95 | 0.9983 | 599/600 | yes |
| guard: testI first try | ≥ 0.5 | 0.9967 | 598/600 | yes |

**Gate: PASS**, not damaged. The falsifier of §8 is not met: 6 of 207 inverse clauses are not written correctly, against a bar of
"≥ 50 % copied unswapped", and C1 is 0.943 against a bar of < 0.70.

## 3. Descriptive (coordinator's counts; they test nothing)

- testD7F4: first try 560/600.
- testD5F4: C1 566/600.
- testD7: C1 598/600.
  - For comparison only: S2's GR seed 0 solved 1 of the 188 testD7 items with an inverse link at the first try, and its sampled
    programs had the inverse clause correct in 4 of 376 (RESULT_Z12_L2.md §3). These are different counts from a different model.
    The paired test is L1-H2 in the full run.

**Leakage checks (coordinator):**
- 0 of the 600 fact sets of testD7F4, testD7 and testD5F4 occur among train_GR's 10,000 fact sets.
- Normalised by predicate and entity names, the rule sentences of testD7F4 fall into 9 sentence types. Only 2 occur in training:
  the shared "Reading:" preamble and "A fact q(a) means a is q.". No family-4 rule wording occurs in training.

## 4. Named before the full run

- **Verification of target sentences.** 14 of the 21 kept target sentences were verified by an unrolled, bounded formalisation,
  not a recursive one (DIARY 15:16Z). This weakens the pool's guarantee for the target slot. It does not touch the inverse clause,
  whose slot (inv, 17 kept) was verified with the plain swapped clause.
- **Audit dependency.** For the audit, S2's train_Diter.jsonl was copied unchanged into the data directory. Diter is not an arm of
  lever 1.
- **Run time.** The eval scored 7 test files, not the 5 that §9 assumed. The measured job time was 12,162 s against §9's "about 3 h".
