# kit41 C6, amendment 1 (03.12.2026): a refused changed answer is skipped and named

Amends `PREREG_kit41_c6.md` (vi-mcp-sr c7a5d9c6, sha256 3b91fd97…), which itself is unchanged. Written and committed **before** any
kit was built, with the coordinator's OK (option A) of 03.12.2026. At this point no C6 row exists in any kit, nothing is trained,
and no C6 answer exists.

## Why

- The frozen build ran twice at 10:51 UTC on 03.12.2026 (date -u). Both runs stopped with exit 1 on the builder self-check "every
  changed answer passes trace120's own solver checks", as the prereg requires. Nothing was written into a kit, because the kit is
  copied only after the loop.
- The assert that fired is count_trace's `assert mine == counted`
  (`research/philosophy/recovered_1_2_0/tool_result_kit8_60_86.txt`, line 18).
- **The cause** is a disagreement between the trained count step and the seed for a statement **without an author**:
  - kollektiv 1.2.0 (`git archive v0.66.0`, `clingo_object/philosophy_kollektiv.py:12`):
    `counts(S, P, O) <= line(S, P, O, I) & author(S, A) & (I != A)`. A line counts only if the statement has an author.
  - The recovered count step (same file as above, line 11): `ok = authors.get(s) != i`. It writes "counted" whenever the instance
    is not the author, so also when there is no author.
- Diagnostic: `research/philosophy/kit41/c6/diag_build_c6.py` (3b551f55…, vi-mcp-sr cfd4506f). It runs build_c6's selection and
  mutation unchanged. Its output, sha256 3c2638a0…, was byte-identical twice here and once in the coordinator's own rerun:
  - 1,513 kollektiv judge rows, 756 chosen, 0 without a candidate;
  - trace120 writes 750: flip:line 697, flip:source 29, drop:closed 18, drop:verified 5, drop:author 1;
  - trace120 refuses 6, all drop:author, each dropping `author(s1, ·)`: kit35 stage-B rows **1282, 2141, 3689, 3902, 4231, 4318**.

## What changes

1. **Build.** In `build_c6.py`, a changed answer that trace120 refuses (AssertionError) is skipped instead of stopping the build. It
   is counted and named in the summary as `refused_by_trace120: {kind: [row ids]}`.
   - A failure to reproduce the **original** row still stops the build.
   - The selection (`random.Random(4106)`), the per-row seeds, ORDER and "first match wins" are unchanged. A refused row does
     **not** fall through to another kind.
   - `mutation_kinds` now counts written rows only.
   - New builder sha: see `PREREG_kit41_c6_AMENDMENT1.sha256`.
2. **Expected numbers.**
   - Counterfactual rows: exactly **750**.
   - `refused_by_trace120` = drop:author with exactly the 6 row ids above.
   - Stage B: 5,372 + 750 = **6,122** rows.
   - Expected logic optimizer steps: 2 × 6,122 = 12,244.
   - Any other count or row list means no training, and a report to the coordinator.
3. **Token audit, check 1** (otherwise unchanged): rows = examples = 6,122, `masked_prefix_turns` = **750** exactly, rejected {}.
   Any other number stops the run.

## New limit

- drop:author is trained in at most **1** C6 row, but 8 of C4's 40 worlds are drop:author worlds. That makes **16 of the 80 mut
  items per seed** (L and H) drop:author items (RESULTS_kit40_c4, post hoc 2).
- C6 cannot gain from counterfactual content on those items.
- H1's decision stays on all 80 mut items, as frozen.
- H1 without those 16 items (64 per seed) is reported **descriptively only**, and named as added after the build, post hoc.

## Unchanged

Everything else in `PREREG_kit41_c6.md`:
- the runtime fa06b928…;
- token audit checks 2 and 3;
- the runner wrapper;
- `score_c6.py` with its smoke run before the TASK;
- the M seal;
- the order C6 → C7.
