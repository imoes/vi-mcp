# Z18 A1 RESULT: no FOL normaliser repairs the ProverQA-hard breaks; the gate failed, so there is no held-out test

Status: counted, 2026-12-15 (trials 13:07–13:08Z, date -u). This is a draft for the coordinator's recount. The protocol was committed
before any trial: Z18A_DEV_PROTOCOL.md, 95020daf, written 13:06:58Z.

**Scope and the replacement of "fresh".** The user approved "a code-only normaliser tested on fresh ProverGen-style items". ProverGen
writes its sentences with an LLM (logic_skeleton_translator.py:42, default Llama-3.1-70B-Instruct), so fresh items would need a model
run. The coordinator therefore chose A1: develop on ProverQA-hard, then test on ProverQA easy and medium, held out from the design
instead of fresh. Under A1 the held-out test was gated on an in-sample gain. **The gate failed, so no easy/medium line was read or
scored.** Everything below is in-sample on ProverQA-hard: reader R1.7, seed 3, the Z18c deciding run. All of it is development,
none of it is evidence for a normaliser.

## 1. Gate (frozen in the protocol)

The best variant among those with 0 gold flips needed a net gain of at least +10. Base: the frozen scorer, 156 of 500 right.

| variant | target classes | norm-only right | base-only right | net | gold flips (of 487 eligible) | reader items changed | gold items changed |
|---|---|---|---|---|---|---|---|
| v1, fold + stem (dev, before the protocol) | decomposed | 1 | 0 | +1 | 0 | 451 | 487 |
| V1, head word | dropped argument/modifier, decomposed, other name | 4 | 9 | −5 | **74** | 452 | 489 |
| V2, fact restoration + constant snapping | fact → universal, wrong constant | 0 | 0 | 0 | 0 | 178 | 7 |
| V3 = V1 + V2 | all of the above | 4 | 11 | −7 | **74** | 452 | 489 |

**Populations of the table.** The gold flips are counted over the 487 eligible items (every gold line parsed, and the gold
oracle equals the label). "Gold items changed" for V1–V3 is counted over the 489 items whose gold lines all parse, so it includes
the 2 items whose oracle differs; this is not the 500. For v1 the count (z18a_dev.py) is over the 487 eligible items.
(Clarification after the coordinator's recount.)

**Gate: FAILED.** The best variant with 0 flips is V2, with net 0. So step (c) applies: the in-sample null and the error inventory are
the finding, and there is no held-out test.

- V1 and V3 merge distinct gold predicates, flipping 74 gold labels. This is the false-merge risk the gold control was there for.
- V2 changes the reader lines of 178 items but makes no item right or wrong.

The coordinator's added checks:
- **(b) Labels.** The norm-only-right items are V1: True 3, False 1; V3: True 2, False 2. The base's right items are Uncertain 152,
  False 3, True 1, out of gold True 143 / False 183 / Uncertain 174. The norm-only gains are too few (4) to show a concentration.
  They do all land on decided labels, while the base is right almost only on Uncertain.
- **(c) Line agreement after the variant.** V1: norm-only 18/57 = 0.316, other decided items 2681/7511 = 0.357. V3: 0.355 against
  0.371. V2 has no norm-only items. So the norm-only-right items do not agree with gold more than the rest: **their gains are no
  evidence of better reading.** This is named as a red flag, but it does not matter, since the gate failed anyway.

## 2. The finding: the error inventory (by code, de9736ea)

- **Population:** the ProverQA-hard items decided wrong whose every line has parsed gold and whose gold reproduces the label. That is
  276 items with 5,119 line pairs. Excluded: 57 reader failures, 9 with gold missing, 2 where the gold oracle differs.
- **Flags per line pair** (not exclusive). Counts are lines (share of lines), then items out of 276 with the flag:

| flag | lines | items |
|---|---|---|
| dropped argument or modifier | 699 (13.7 %) | 244 (88 %) |
| wrong constant | 662 (12.9 %) | 209 (76 %) |
| fact → universal | 545 (10.6 %) | 196 (71 %) |
| other name difference | 314 (6.1 %) | 187 (68 %) |
| ⊕/∨ swap | 295 (5.8 %) | 182 (66 %) |
| dropped conjunct | 182 (3.6 %) | 125 (45 %) |
| decomposed (two-place atom whose fold equals gold) | 181 (3.5 %) | 113 (41 %) |
| polarity (single literals) | 8 | 8 |
| equal to gold after v1 | 963 (18.8 %) | — |

- **Co-occurrence (counted now).** Distinct flag classes per wrong item: 1 class 3 items; 2 classes 9; 3 classes 42; 4 classes 70;
  5 classes 87; 6 classes 53; 7 classes 12. The mean is 4.58, and 222 of 276 items carry 4 or more.
- **The prediction, written before the trials** (protocol, word for word): "A normaliser that fixes one class will rarely make a whole
  item right. I therefore expect the in-sample gate (+10 net) to fail for any single variant." It held for V1 and V2, and for the
  combination V3 as well. The prediction's uncounted "4–5 classes" is now counted: mean 4.58.

## 3. Reading

**Measured.**
- On ProverQA-hard the reader's programs are wrong in many ways at once. A wrong item averages 4.58 error classes, and only 18.8 % of
  its lines match gold even after normalisation. No code-only rewrite of the reader's FOL tried here gains a single net item without
  breaking gold.
- The base is right almost only on Uncertain (152 of 156).

**Hypothesis (not tested).**
- CORRECTION (coordinator's paper check): the earlier sentence under Measured, that 152 of 156 "fits programs whose premises do not
  connect to the conclusion", was an interpretation, not counted. It is moved here as a hypothesis: the reader's premise sets do not
  connect to the conclusion, so nothing follows.
- The errors come from reading each sentence without knowing the item's vocabulary: the predicate names and arities, and the
  constants. That would explain dropped modifiers, invented constants and facts turned into universals together.
- This points to B, the reader conditioned on the predicate inventory with arity, and away from any post-hoc normaliser.
- ⊕/∨ swaps and dropped conjuncts are reading errors no FOL-side rule can repair.

## 4. Limits

- One run (R1.7 s3), one benchmark, all in-sample. The variants were chosen after the v1 look and the inventory, as the protocol
  records.
- The inventory's flags are heuristics by code. They are not exclusive and not validated against a human reading.
- The held-out claim was never exercised, because the gate failed first.

## 5. Record

- Code:
  - z18a_norm.py, sha 97c0f214…: v1 and V1–V3;
  - z18a_trials.py, 6a902ca9…;
  - z18a_inventory.py, 623897c5…: with `cooccurrence`;
  - z18a_dev.py: v1 count, 0dd611b5.
- Output: `z18c2/out/z18a_trials_R1.7_s3.json`, sha c254018c…. Ids and counts only.
- Command: `OMP_NUM_THREADS=4 systemd-run --user --scope -q -p MemoryMax=8G <z18b venv python> -I z18a_trials.py DATA_DIR R1.7 3`.
- Baseline check inside the script: 156 right, reproducing the frozen scorer, as asserted.
