# PREREG Z13-8: one "/" boundary for images and units, decided on fresh items

Status: **frozen** with its scripts and tests in one commit, 2026-12-16 (date -u). This version contains **Amendment 1**, made before
any data: the split verdict in §5, which replaces the single verdict of edd73a79. No subagent has started and no fresh item exists.

Amendment 1, by the coordinator:
- The freeze edd73a79 counted unit drops toward the unit minimum in every stratum.
- Cost is slot-aware and P items have no unit slot. So every unit drop in P is clean by construction, and a minimum met through P could
  never show a unit cost.
- The unit verdict is therefore counted only on items whose gold has a unit slot. Image and unit are judged apart, and the consequence
  of each combination is fixed in advance.

History:
- The draft was fb6c319f (sha 6d82c111…).
- The coordinator's answers are in this text: exposure minima 60 / 10 (§5), a pre-data unit exposure estimate (§2), and approval of
  the subagent cost (§3).
- The counts in §2 come from the frozen kb alone and read no item.

## 1 Question and what changed since Z13-7

Z13-7 (RESULT_Z13_7, FAIL at a control) tested the boundary rule of PREREG_Z13_7 §3. Its control "the unit offer is unchanged" failed
on 8 of 1,199 spent items. A post-hoc diagnosis put all 8 in one shape: a unit whose name is the last segment of a project path in the
question, the same shape as the image case.

The coordinator chose option (i): **one rule for all entries.** The rule is unchanged, as frozen in `scripts/z13_7_offer.py`
(sha 188df9c0…). The unit drops move from a control into the decision.

Question: on fresh items that nobody has read, does the rule drop no offer that the gold needs, for images **and** units?

## 2 Design input (kb only, no item)

kb 0dd7f508…, logic 3de7a36b. Computed with `scripts/z13_7_kb_shape.py`, `scripts/z13_8_kb_units_shape.py` and
`scripts/z13_8_assign.py estimate` (2026-12-16).

| | count |
|---|---|
| images / with "/" / bare | 553 / 441 / 112 |
| units (none has a systemd suffix) | 485 |
| bare images equal to the last segment of some path image | 25 |
| units equal to the last segment of some path image | 15 |
| path images whose last segment is such a bare image or unit | 32, of which 31 end in a unit name |
| ambiguous entities among these (excluded by the pipeline) | 0 |

**Eligible pools** (pairs under `scripts/z13_4_needs.json` and `z13_2_items.anchors`, the same as Z13-6):

| pool | eligible pairs |
|---|---|
| P with_image | 27 |
| P node_os | 32 |
| B with_image | 29 |
| B node_os | 25 |
| U absent_unit | 36 |

**Pre-data unit exposure estimate** (the coordinator's condition):
- 112 of the 114 P rows name a path image whose last segment is a unit. The count comes from `estimate`, which draws the assignments
  and writes nothing.
- That is a **ceiling**, not a prediction. A unit is dropped only if the writer keeps at least one path component before that segment.
- The ceiling is far above 10, so no rows are moved from G to P.

## 3 Fresh items

**Pipeline.** The same as Z13-6 (PREREG_Z13_6 §3), with the new seed `z13-8/…`.
- **Writers:** 6 fresh Opus 5.5 general-purpose subagents, one new context each. They get the unchanged writer brief
  (`scripts/z13_6_writer_brief.txt`, sha 1d7ba635…) and only their own lines (id, language, need).
  - Writers are not told the hypothesis. They see no Z13 item, no template and no goal atom.
- **Fixed checks (no model):** `scripts/z13_8_prepare.py check`. It is a copy of `z13_6_prepare.py` with seeds `z13-8/label` and
  `z13-8/adj`.
  - The leak check takes both prior question files: Z13-4 (0ed78e98…) and Z13-6 (c497f13a…). Its failure is named
    `equals_a_prior_question`.
  - All other checks are unchanged: one line per assignment, 2–20 words, no 6-gram copy of the need (rule d1), no 6-gram copy of the
    brief.
  - A failing line goes back to the same writer once; a second failure drops the item, counted with its reason.
- **Labeller and adjudicator:** fresh Opus 5.5 general-purpose subagents, blind, as in Z13-6.
  - `label` and `agree` take Appendix B and Appendix C from `docs/PREREG_Z13_6.md` (sha 4628fd33…), unchanged. The prereg path is
    passed to the script, which copies the appendix verbatim.
- **Cost:** 8 subagent contexts. Approved by the coordinator on 2026-12-16; no Fable, no model server, no GPU.

**Assignments.** `scripts/z13_8_assign.py write KB NEEDS OUTDIR`, with seeds `z13-8/<stratum>/<type>`, `z13-8/g/…` and
`z13-8/deal`. It refuses to overwrite.

| stratum | entities | types | rows | role |
|---|---|---|---|---|
| P (path) | the 32 path images | with_image 54, node_os 60 | 114 | gain exposure; carries the unit exposure (§2) |
| B (bare image) | the 25 bare images | with_image 40, node_os 40 | 80 | image cost exposure |
| U (unit) | the 15 units | absent_unit | 60 | unit cost exposure |
| G (general) | a seeded sample of the Z13-6 procedure's rows, copied with seed `z13-8/g/` | all | 106 | the controls on ordinary items |
| **all** | | | **360** | 60 per writer |

- **Draws.** Each eligible pair is used at most once per language. If a pool has fewer pairs than draws, every pair is used once and the
  rest a second time in the other language. A pool with fewer than n/2 pairs makes the script stop.
- **Why P with_image is 54:** the draft had 60, but the pool holds only 27 pairs, so 54 is the most it can give. G takes the 6 freed
  rows, so the total stays 360.

**Stage-2 pin** (`docs/PREREG_Z13_8_stage2.md`, before any script reads gold):
- the shas of the assignment, writer, question, labeller, adjudicator and gold files;
- the counts of the fixed checks and drops, n, and the answerable count.

It may not change §4–§5.

**Nobody reads the items.**
- The counting session never opens questions or gold. Scripts print counts.
- Cost items are listed by id, stratum, kind (image / unit) and prefix shape only.

**Data.** Internal, in `~/Dev/data/z13-8/`. It goes to no external service other than the model provider that runs this session
family's subagents, as in Z13-4 §10.6 and Z13-6 §3.5. Only counts and hashes are committed.

**Alternatives considered:**
- **Template questions:** their gold is fixed by construction, so using them for the decision would be circular. They are kept only as
  an extra unit test of the prefix exception, which occurred on 0 of 1,199 spent items.
- **Real search logs:** too few hold the shape, and they would need labelling.
- **`~/Dev/data/z13small`:** another strand; excluded.

## 4 Measures

`scripts/z13_8_count.py`, using `z13_7_offer.py` unchanged.
- **Offers:** for every fresh item, the image and unit offer under the old boundary (`mentioned_old`) and the new one.
- **Dropped entry:** an image or unit in the old offer and not in the new.
- **Cost is slot-aware.** A string match alone is not enough, because 31 path images end in a name that is both a unit and possibly a
  bare image.
  - A dropped image is cost only if a gold atom names it in an image slot: with_image argument 2, or node_os argument 1.
  - A dropped unit is cost only if a gold atom names it in a unit slot: absent_unit argument 2.
- **Classes:** each item with a drop is exactly one of
  - **cost:** at least one slot-aware hit;
  - **clean:** none.
- **Controls:**
  - new ⊆ old, for images and for units;
  - questions without "/" have an identical offer;
  - equivalent prefixes are kept, with the number of items where the case occurs.
  - The unit-identity control of Z13-7 is dropped by design.
- **Exposure:**
  - items with an image drop (for the image verdict);
  - items whose gold has a unit slot and that have a unit drop (for the unit verdict). The slot is an absent_unit atom, so these are
    the U items plus any G absent_unit items.
  - Each is reported per stratum and in total.
- **Separate cost counts:**
  - image cost: items with a dropped image in an image slot;
  - unit cost: items with a dropped unit in a unit slot.
- **Unit drops on items without a unit slot** (P, B and most of G) are reported descriptively, as "clean by slot". They do not count
  for the unit verdict.
- **Descriptive only:**
  - the clean share;
  - for each cost of 0, the one-sided 95 % Clopper–Pearson upper bound: image cost per item with an image drop, and unit cost per
    unit-slot item with a unit drop;
  - the same counts on Z13-4 and Z13-6 (`--spent`), marked as spent and partly read (Z13-7's 8 items).

## 5 Decision (fixed now; split verdict, Amendment 1)

**A failed control** makes both verdicts FAIL. The implementation is then wrong, and nothing else is read.

**Image verdict** (image slots, all fresh items):
- **PASS** iff image cost = 0 and at least **60** items have an image drop.
- **FAIL** iff image cost ≥ 1.
- **NO DECISION** iff image cost = 0 and fewer than 60 items have an image drop. The count is named.

**Unit verdict** (only items whose gold has a unit slot):
- **PASS** iff unit cost = 0 and at least **10** such items have a unit drop.
- **FAIL** iff unit cost ≥ 1.
- **NO DECISION** iff unit cost = 0 and fewer than 10 such items have a unit drop. The count is named.

**Consequence** (fixed now):

| image | unit | consequence |
|---|---|---|
| PASS | PASS | the one rule for all entries is cleared for a model test |
| PASS | NO DECISION | cleared for **images only**; units keep the old boundary (the pre-registered fallback, earlier option ii) |
| FAIL | any | not cleared |
| any | FAIL | not cleared |
| NO DECISION | PASS or NO DECISION | not cleared (the image verdict is undecided) |

Rules for both verdicts:
- **Zero tolerance** on cost.
- **No back door:** no gold item is re-judged after the count. A cost item that a labelling error caused still counts as cost.
- **Falsifier:** cost ≥ 1 on fresh items means a labeller reads a path suffix as the bare image or unit. The rule then contradicts the
  labelling convention for that kind, and fails as frozen.
- With 0 of 60 the Clopper–Pearson upper bound is 4.87 %; with 0 of 10 it is 25.9 %. The unit verdict is therefore weak even when it
  passes, and this is named.

PASS clears the rule for a model test in its own prereg and window. It is not a deployment.

## 6 Counting order

1. Freeze: this prereg, the scripts and the tests in one commit. Before the Amendment-1 commit, 18 unit tests passed: 8 of Z13-7 and 10
   of Z13-8, including the split verdict and "unit drops only in P → unit NO DECISION". `estimate` ran before the first freeze.
2. Coordinator freeze check, then GO. No subagent starts before it.
3. Assignments; writers; fixed checks with redo; labeller; agreement; adjudicator; final gold. Then the stage-2 pin.
4. Unit tests again; then `z13_8_count.py`: controls, exposure, cost and clean by stratum, descriptive part.
5. The coordinator recounts step 4 with its own script before RESULT_Z13_8.

All script steps run on the CPU, one process at a time, under `systemd-run --user --scope -p MemoryMax=4G` with OMP 4, in a slot from
the coordinator.

## 7 Limits (named in advance)

- **Offer level only,** as in Z13-7. The goal step is not run.
- **Oversampled strata:** the drop rate is not that of production searches. The decision is about cost per drop, not frequency.
- **One model family** writes, labels and adjudicates, as in Z13-6.
- **Small entity pool:** 72 entities carry the exposure (§2), so items repeat entities. Phrasing is what is sampled.
- **One kb** (27.11.2026).
- **Unit exposure may stay low.** A unit-slot item has a unit drop only if a writer puts a path before a unit name. The estimate in §2
  cannot foresee that. If fewer than 10 occur, the unit verdict is NO DECISION, and an image PASS clears images only (§5).
- **The rule was not changed after Z13-7,** but the shape of its unit effect was read on spent items (the diagnosis). Only fresh items
  decide.
