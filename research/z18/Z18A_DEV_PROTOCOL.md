# Z18 A1: development protocol on ProverQA-hard (written before any variant was tried)

Written 2026-12-15T13:06:58Z (date -u). The variants are approved by the coordinator. No variant has been run. The only runs so far are
v1 (z18a_dev.py, 0dd611b5) and the error inventory (z18a_inventory.py, de9736ea). This file is committed before the trials.

## Scope

Development and an in-sample gate only. ProverQA-hard: reader R1.7, seed 3 (the Z18c deciding run). Nothing from ProverQA easy or
medium is read or scored. The coordinator chose A1 ("held out from the design") in place of the user's "fresh ProverGen-style items",
because ProverGen writes its sentences with an LLM. That replacement is to be stated in every later prereg and RESULT.

## Variants

Each variant is applied identically to the reader lines and the gold lines of one item, after canonical names and before the frozen
`z18_fol.decide_ast`. Only these three may be tried.

- **V1, head-word reduction.** Targets: dropped argument or modifier, decomposed, other name.
  - Fold a two-place atom with a non-subject constant object, as in v1.
  - Then reduce every predicate name to its first stemmed token, skipping this fixed list: is, are, be, been, being, was, were, has,
    have, had, do, does, did, can, could, will, would, a, an, the, not.
  - If every token is skipped, the last token is kept.
- **V2, fact restoration and constant snapping.** Targets: fact → universal, wrong constant.
  - (i) A line `∀x (p(x) → φ(x))`, where p is one-place and its stemmed name is within Levenshtein distance 2 of a stemmed item
    constant, becomes φ with x replaced by that constant. When several constants are within distance 2, the nearest one is used;
    ties go to the lexicographically first.
  - (ii) Every constant is replaced by the most frequent item constant within distance 2 of it. Frequency counts atom-argument
    occurrences over all lines of the item. Ties go to the lexicographically first. A constant is never replaced by a less frequent
    one.
- **V3 = V1, then V2.** V1 renames the predicates and V2 then works on the renamed lines.

## Reported per variant (frozen before the trials)

- **Net gain.** Norm-only right minus base-only right, with both numbers. The base is the frozen scorer: 156 of 500 right.
- **Gold flips.** On the 487 eligible items (gold oracle = label without the variant): the number whose label changes under the
  variant, with ids.
- **Changed items.** Items whose reader lines change, and items whose gold lines change.
- **(b) Label distribution.** The norm-only-right items against the base's right items, and against the gold label distribution of
  all 500. A gain concentrated in one label is named as a warning sign.
- **(c) Line agreement.** For the norm-only-right items, against all other decided items: the share of reader lines equal to gold
  after the variant (canonical text). If the gains come from items whose lines still mostly differ from gold, they are no evidence
  of better reading. This is named, not turned into a rule.

## Gate (frozen)

- The best variant is the one with the largest net gain among those with 0 gold flips. Ties go to the simpler variant: V1, then V2,
  then V3.
- If it gains at least +10 net with 0 gold flips, it is frozen, and one held-out test on easy and medium follows. That test gets its
  own prereg and the coordinator's check.
- Otherwise step (c): the in-sample null and the error inventory are reported as the finding. There is no held-out test.
- Red flags from (b) or (c) are reported beside the gate result. No new rule is added after seeing the numbers; the coordinator then
  decides whether the held-out test is still worth running.

## Prediction (word for word, before the trials)

"KEY POINT: the error classes co-occur. The average wrong item has about 18.5 lines, of which about 81 % differ from gold, and most
items carry 4–5 classes at once. A normaliser that fixes one class will rarely make a whole item right. I therefore expect the
in-sample gate (+10 net) to fail for any single variant. That is a prediction, written down before trying."

Note: the "4–5 classes" in that sentence was not counted when it was written. The counted figures are the per-class item counts of
the inventory (de9736ea). The item-level co-occurrence count follows in the RESULT.
