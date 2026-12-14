# PREREG_kit40_c4, amendment 1: one item construction error fixed (before any answer)

PREREG_kit40_c4 was frozen in d628a4ed (prereg sha256 e6efb9c0…). This amendment is written after the blind sample check and before
any answer to a C4 item exists. **No TASK for C4 was in vi-ft-kits at this time.** The prereg says a construction error found by the
blind check leads to a rebuild under a named amendment; this is that amendment.

## What the blind check found

- An independent agent got the fact-type definitions and 24 items of 8 worlds (`c4/blind/sample.json`, 776eb2d4…), and no
  expected result.
- Result: 23 of 24 ok (`c4/blind/report.json`, 3ac911b5…).
- **Defect, world 43, H-mut.** The mutation "flip:line" turned line(s3, neg, fam_c, z) into line(s3, pos, fam_c, z), an atom the
  world already had. As a fact set, the forced block was the world minus one atom: a drop, not a polarity flip, and it held a
  duplicate line. The verdict still changed, so the builder's assert passed.
- The agent could not check that L and H carry the same mutation, because my sample held H-mut items only. That gap is mine. It is
  closed below by a mechanical check over all items.
- Observations, not defects:
  - one world uses the same source with two kinds;
  - "verified" sits next to a "neg" source.
  - Both come from kit40's own worlds (its independent sampler), not from the C4 construction. They are left as they are.

## The change

- **`build_c4.py`:** a polarity flip or an author swap that would produce an atom the world already has is not a candidate. Nothing
  else changed. New sha256 70391c94….
- **Rebuilt twice, same output:** `eval_c4.jsonl` **ecf4892cac2db087ead4ddcaf48d7912c8b013413d88e062074d896fe931621a** (was
  4707a566…).
- **What changed:** only world 43.
  - Its mut items now use drop:author, author(s3, w), the first kind with a valid candidate after the duplicate-producing flips are
    excluded.
  - Its two gold items differ only in the stored `meta.mutation` label; their prompt and forced block are byte-identical.
  - All other 156 items are byte-identical to the frozen file.
- **Mutation kinds now:** flip:line 27, drop:author 8, flip:source 4, swap:author 1.
- **Mechanical check over all 160 items** (`c4/mechcheck.py`, f8cc9c5f…):
  - every mut block differs from the gold block of its rendering in exactly the stated atom (multiset difference);
  - the Statements line is identical;
  - L and H carry the same mutation in all 40 worlds;
  - **0 blocks with a duplicate atom.** The old file had 2, world 43's L-mut and H-mut.

Everything else in PREREG_kit40_c4 stands: definitions, decision rules, scorer (17a19aa0…) and smoke tests. The smoke tests do not
depend on which atom a world's mutation changes.
