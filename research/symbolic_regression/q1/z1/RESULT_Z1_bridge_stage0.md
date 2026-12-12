# RESULT Z1 bridge check, stage 0: the alias table and the choice of the lever (10.12.2026)

Frozen plan: PREREG_Z1_bridge.md (commit 61ae3702), §3 stage 0. This note is committed **before** any stage-1 read is counted.
The stage-1 reads exist (627 lines, sha256 below). The coordinator verified their hashes. Nobody has counted them; the coordinator counts them first.

## 1. The table (wikidata_aliases.py)
- Inputs: the paragraph titles of fresh2, fresh3, fresh4 (ab4), fresh5 (step1), fresh6 and fresh7. Titles only, no questions or answers. fresh8 was not read.
- Requests: public Wikidata API (wbgetentities by English Wikipedia title), with a generic User-Agent.
  - The first run (10:16Z) stopped at 500 titles on HTTP 429.
  - The resumed run (10:21Z to 10:49Z) used backoff. API error bodies now raise.
- **15,678 titles**, all unique:
  - 14,168 with a Wikidata item (90.4 %);
  - 14,012 with an English label;
  - 6,243 with at least one English alias.
  - Titles without an item get no names. They are counted, not dropped.
- No empty batch: the weakest 50-title batch has 27 items. The last batch has 20 items of 28 rows.
- sha256 of the table: `082a2355fee437e3208b498add432123a32d4764152405c1f34dc9caa83a2ff5`

## 2. The count on the 1,000 spent gate questions (existing reads, CPU, 10:49Z)
Command: `qread_own_alias.py --table <table> gate …` with the standard gate arguments of RESULT_Z1_bridge_dev.md.
Output: `bridge/stage0/z1_gate_own_a.json`, sha256 `1a2191995bc57d8b90af29c325808145c0e033ee9c5a193dd283c6d1d89c20dd`.

| line | right of 1,000 |
|---|---|
| S1 | 571 |
| N, no check (gate, recount of the coordinator) | 660 |
| N with OWN (frozen dev count) | 641 |
| **N with OWN+A (Wikidata table)** | **653** |
| N with OWN+A, without S1 | 606 (OWN: 594, no check: 631) |
| for comparison: OWN with 2Wiki's oracle aliases | 653 |

Controls with OWN+A:
- a: 0 old answers of 32 right unaltered;
- b: 0 old answers in all 100;
- c: 0 old answers of 46 right unaltered.

## 3. The choice by the fixed rule
The rule: OWN+A goes on if it has at least 646 right (OWN 641 + 5) and every control stays at 0 old answers.
- 653 ≥ 646: yes.
- a, b and c are all at 0: yes.

**Lever for stage 1: OWN+A**, with this table (sha256 above). OWN is reported beside it and decides nothing.

## 4. Notes
- The coordinator found that the `data:` prefix in PREREG_Z1_bridge.sha256 makes `sha256sum -c` fail when it is run from the repo.
  - The hashes are right.
  - The four data files check with their plain names in the bridge data directory.
- Stage-1 reads, sha256:
  - new `34c89682…` (400);
  - a `a05596bc…` (47);
  - c `8d453ef2…` (80);
  - d `0ca6bb06…` (100).
- Run: z1_slot_bridge.sh on the 3070, 10:32:59Z to 10:42:52Z. Every step exited 0. Peak memory 4,719 MiB.
