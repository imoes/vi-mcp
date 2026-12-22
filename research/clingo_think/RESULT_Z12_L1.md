# Result of PREREG_CT_Z12_L1, full run (§7): the Z12 criterion is met

**In short:** Qwen3-0.6B, trained on many solver-checked wordings, writes the right clingo program for 94 % of the items in a wording
family it never saw (1,132 / 1,127 / 1,135 of 1,200 in seeds 0–2). All four conditions of §7 hold; the falsifier of §8 is not met.

Two things this does **not** show:
- **The repair loop is not what does it.** The first try alone scores 0.91–0.94 on testD7F4, and repairing with another item's report
  works about as well as with the right one (§4).
- **The gap to the prose arm is mostly not about the wording.** The prose arm is about as weak at depth 7 on wordings it was trained
  on. What separates the arms is that the solver does the multi-step derivation (§4).

Status of the checks: the coordinator recounted everything with its own code before any result was read here (recount reported
2026-12-07 12:57Z), and analyze_z12_l1.py gives the same counts. **No full-run analysis script was frozen**: §7 froze the rules, and
the script was written after the recount was known. It only counts stored scores of the frozen scorer.

## 1. Verdicts

| | rule (§7) | seed 0 | seed 1 | seed 2 | holds |
|---|---|---|---|---|---|
| **L1-H1** | testD7F4: GR-P C1 > D-P trace-valid | 566 vs 176 (397:7, p 1.6e-107) | 566 vs 244 (330:8) | 564 vs 220 (349:5) | **yes** |
| **L1-H2** | testD7: GR-P C1 > S2 GR C1 | 598 vs 358 (240:0, p 1.1e-72) | 589 vs 354 (237:2) | 582 vs 318 (265:1) | **yes** |

Counts are of 600. In brackets: items only the first / only the second solves (exact two-sided McNemar). p is unadjusted; Holm over
H1–H2 at most doubles it.

| Z12 condition | seed 0 | seed 1 | seed 2 | holds |
|---|---|---|---|---|
| C1 ≥ 0.80 on testD5F4 ∪ testD7F4 (seed 0) | 1,132/1,200 = 0.943 (Wilson 0.929–0.955) | 1,127 = 0.939 | 1,135 = 0.946 | yes |
| C1 ≥ 0.70 on testD5F4 | 566 = 0.943 | 561 = 0.935 | 571 = 0.952 | yes |
| C1 ≥ 0.70 on testD7F4 | 566 = 0.943 | 566 = 0.943 | 564 = 0.940 | yes |
| L1-H1 holds | | | | yes |

The goal's "≤ 3 clingo calls" holds: no item used more than 3 model calls, each followed by at most one solver report.

## 2. All files (of 600; seeds 0 / 1 / 2)

| file | depth, wording | GR-P first try | GR-P C1 | D-P trace-valid | D-P answer only |
|---|---|---|---|---|---|
| testD7F4 | 7, family 4 (unseen) | 560 / 545 / 563 | 566 / 566 / 564 | 176 / 244 / 220 | 273 / 364 / 337 |
| testD5F4 | 5, family 4 (unseen) | 561 / 557 / 562 | 566 / 561 / 571 | 263 / 296 / 294 | 374 / 427 / 410 |
| testD7 | 7, family 3 (held out) | 594 / 586 / 566 | 598 / 589 / 582 | 225 / 285 / 232 | 301 / 376 / 342 |
| testT7 (guard) | 7, trained wordings | 599 / 597 / 599 | 599 / 598 / 600 | 189 / 292 / 201 | 276 / 396 / 301 |
| testI (guard) | 1–3, trained wordings | 598 / 595 / 597 | 598 / 599 / 597 | 490 / 491 / 488 | 535 / 532 / 532 |

- Counting any correct answer for D-P, without a valid derivation, GR-P still wins on testD7F4: 309:16, 220:18, 238:11.
- D-P reached the token budget in 47 / 132 / 9 of its 4,200 test items and needed 26 / 48 / 7 out-of-memory batch splits. GR-P: none.

## 3. Mechanism (descriptive)

**Inverse clauses, the failure of CT-S2, are learned.** Written correctly at the first try:

| file | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| testD7 (S2: copied unswapped in 204 of 207) | 201/207 | 195/207 | 177/207 |
| testD7F4 | 221/228 | 212/228 | 227/228 |
| testD5F4 | 221/227 | 213/227 | 227/227 |

**What is left is mostly the union sentence.** Family 4 has one: "{R} leads wherever {A} leads and wherever {B} leads." C1 fails in
158 of 1,191 items with a union link (13.3 %) and in 48 of 2,409 without one (2.0 %), over both F4 files and all seeds. In 137 of the
206 failures the union link itself was written wrongly at the first try. Those 147 relations:

| written as | relations |
|---|---|
| one plain clause, so one branch is lost | 75 |
| a chain, p(X,Z), p'(Z,Y) | 27 |
| a filter, p(X,Y), p'(Y) | 27 |
| another clause with two body literals, p'(Y,X) or p'(Y,Y) | 10 |
| a conjunction, p(X,Y), p'(X,Y) | 6 |
| no clause | 2 |

The second class is lever 1's own target: 31 of the 80 inverse links in failed items are still written unswapped.

Correction (2026-12-07, after the coordinator's check): the first version of this section (df199561) offered the Hypothese that the
"and" is read as a conjunction. That is refuted as the main cause: it fits 6 of 147. Counts: z12_l1_union_errors.py. The coordinator's
base rate, 61 % of items, counts unions in distractor rules too; those cannot change the answer, so the table above uses links only.

## 4. How to read it

- **C1 is almost entirely the first try.** On the two F4 files, repair turns 22 / 31 / 21 wrong programs right and 11 / 6 / 11 right
  programs wrong, of 1,200. With another item's report ("perm"), C1 on testD7F4 is 559 / 566 / 562 against 566 / 566 / 564 with the
  item's own. So there is no evidence here that the solver's feedback helps.
- **L1-H1 measures program plus solver against unaided derivation.** D-P solves 189 / 292 / 201 at depth 7 on trained wordings and
  176 / 244 / 220 on unseen ones; its large loss comes with depth (testI, depths 1–3: 490 / 491 / 488).
- **L1-H2 is the test of the wording pool itself:** the same arm and seed with and without it, on S2's held-out family.

## 5. Limits

- **"Equal training" means:** the same recipe, the same 10,000 items, one epoch. It does not mean equal steps. GR-P also has 2,000
  repair rows: 12,000 rows, 750 steps, 7.57 M tokens, against D-P's 10,000 rows, 625 steps, 5.93 M tokens.
- **Items are not independent over wordings.** Family 4 has one sentence per slot, eight in all. The p-values speak about items, not
  about other wordings. The A2 eval was the check for that: on 80 new
  wordings C1 falls to 0.71–0.77, so the claim stays "two held-out wording families" (RESULT_Z12_L1_A2.md).
- **Family 4's author knew S2's failures** (§10 of the prereg).
- **Pool verification is generous:** the teacher wrote and verified the sentences; 14 of the 21 kept target sentences were verified
  by a bounded, unrolled formalisation (RESULT_Z12_L1_GATE.md §4).
- **What was rechecked:** the coordinator reran all 5,400 first-try programs of testD7F4, testD5F4 and testD7 on 20 fact sets of its
  own (9 differences, each the recount being more lenient). Here, D-P's 9,000 traces of the five files above were rescored with the
  frozen scorer: 0 differences. The repaired programs are not stored, so C1 beyond the first try cannot be recounted.
- **Run history:** GR-P seed 1's guard lines were seen before the recount. A driver upgrade broke the GPU host;
  D-P seeds 1 and 2 were restarted after the repair on 06.12.2026 (diary). runs/SHA256SUMS lacks GR-P seed 1, whose hashes were taken separately.
- One model size, one GPU, synthetic items of one generator.

## 6. Reproduce

`python3 analyze_z12_l1.py RUNS S2_RESULTS DATA > results_z12/analysis_z12_l1.json` (needs scipy). Test files: DATA_Z12_L1.sha256.

| run | eval.json sha256 |
|---|---|
| GR-P s0 | d6d0030fcb4dbb30a3cf13b3ba77dc24cae8adb40af0ea8bb515845a5fd56f25 |
| GR-P s1 | 8156a578ca867d96f0274453872f8dffe71c0e16592abcceafed62678d438ace |
| GR-P s2 | b79bad27e73b8765471cce08994e372e41b194238a1cce3f79c65715a928fa61 |
| D-P s0 | 027a852575b6b438d8ad0ea6bd482e29cf46bb95bcd12bf6ca923b550d128bc5 |
| D-P s1 | 522356d6309b61d288eb16597a751749881547f2f21f7c2c12df1e473d197c8e |
| D-P s2 | 54c5c3a0d3f27ba7c84b086f8f52b0f09c622ab9bc0f6839565ea951124a8966 |
