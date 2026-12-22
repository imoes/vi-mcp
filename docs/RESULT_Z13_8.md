# RESULT Z13-8: one "/" boundary for images and units, on fresh items

**Verdict (PREREG_Z13_8 §5, Amendment 1): image NO DECISION, unit NO DECISION → not cleared.**

The controls held and no fresh item showed a cost. But the exposure minima were not reached: 16 items with an image drop (minimum 60)
and 0 unit-slot items with a unit drop (minimum 10). This is not a pass. It is a **design error of the preregistration**: the
bare-image stratum (B) and the unit stratum (U) assigned targets without any "/", so they could not expose the "/" rule, and the
minima 60 and 10 could not be reached with these strata (§3). This was visible in the frozen assignments before any writer ran.

Prereg: PREREG_Z13_8 frozen at edd73a79, Amendment 1 at c286aa2d (sha 1fa080ca…). Stage-2 pin: 7cd32981
(PREREG_Z13_8_stage2.md 159d7f91…). All times from `date -u` on 16.12.2026.

## 1 Run

- **Slot:** granted by the coordinator at 13:16:23Z.
- **Unit tests first:** `tests/test_z13_7_offer.py` and `tests/test_z13_8.py`, 18 passed in 0.35 s.
- **Count:** `scripts/z13_8_count.py` (826b175f…) from commit 7cd32981, one process, `systemd-run --user --scope -p MemoryMax=4G
  -p MemorySwapMax=0`, OMP 4. Start 13:16:55Z, end 13:34:30Z, rc 0, stderr empty.
- **Inputs, as read back from COUNT.json `meta`:** offer 188df9c0…, kb 0dd7f508…, logic 3de7a36b (clean); fresh assignments
  8cccd8d3…, questions 0adcd00b…, gold b90254d7…; spent Z13-4 questions 0ed78e98… / gold 830a7ad2…, Z13-6 questions c497f13a… /
  gold 3f6bf75b…. All equal the pins.
- **Outputs** (`~/Dev/data/z13-8-count/`, internal): COUNT.json ccad771f9ce44c3ee2fd689d4f71184fb27db1fccd436f33d95425cbdc6df859,
  count.stdout cd998510a9b10f9b91bec49ba47684403a2e5e502d7ce37f84a1bff458f8426d, run.log
  735f2d11ab4a1146c6f0994994ef9a209e566090c5b430529b2efc9758860858.
- **Recount (coordinator):** `z13_8_count.py` from a clean worktree at 7cd32981 (script 826b175f…), logic 3de7a36b clean, the same
  kb, fresh and spent inputs; run 13:38:13Z–13:55:56Z, rc 0, MemoryMax 4G, OMP 4. COUNT.json and count.stdout are byte-identical to
  the run above (`cmp`); stderr empty. The coordinator confirmed the verdict independently: image NO DECISION (16 < 60), unit NO
  DECISION (0 < 10), not cleared.

## 2 Counts (fresh items, n = 360)

**Controls (§4):** all pass.

| control | count |
|---|---|
| items | 360 |
| new ⊆ old violated (subset_fail) | 0 |
| questions without "/" with a changed offer | 0 |
| equivalent-prefix items / of them with the entry not kept | 0 / 0 |

**Exposure and cost by stratum:**

| stratum | items | items with a drop | image-drop items | unit-slot items | unit-slot items with a unit drop | image cost | unit cost | unit drops outside a unit slot (clean by slot) |
|---|---|---|---|---|---|---|---|---|
| P (path images) | 114 | 28 | 16 | 0 | 0 | 0 | 0 | 28 |
| B (bare images) | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| U (units) | 60 | 0 | 0 | 60 | 0 | 0 | 0 | 0 |
| G (general) | 106 | 1 | 0 | 11 | 0 | 0 | 0 | 1 |
| **all** | **360** | **29** | **16** | **71** | **0** | **0** | **0** | **29** |

- Every item with a drop is clean (29 of 29); cost items 0.
- Clopper–Pearson one-sided 95 % upper bound for image cost per image-drop item: 0 of 16 → **17.07 %** (descriptive). For units
  there is no denominator (0 unit-slot items with a unit drop).

**Verdict computation (§5):**
- Image: cost 0, image-drop items 16 < 60 → **NO DECISION (16)**.
- Unit: cost 0, unit-slot items with a unit drop 0 < 10 → **NO DECISION (0)**.
- Consequence row "NO DECISION | PASS or NO DECISION" → **not cleared** (the image verdict is undecided).

**Spent sets (descriptive only; marked spent and partly read):**

| set | items | items with a drop | image-drop items | unit-slot items with a unit drop | cost | control failures |
|---|---|---|---|---|---|---|
| Z13-4 | 600 | 2 | 2 | 0 | 0 | 0 |
| Z13-6 | 599 | 6 | 5 | 0 | 0 | 0 |

## 3 Why the minima were not reached: a design error

**Fact (from the table):** the B stratum (80 items) and the U stratum (60 items) produced **0 drops**. All 16 image-drop items and 28
of 29 drops come from P; one comes from G.

**Fact (from the rule):** the new boundary drops an entry only when a "/" stands directly before it, without an equivalent registry
prefix (PREREG_Z13_7 §3). A B or U item therefore yields a drop only if its question writes the bare image or unit as the last segment
of a path.

**Fact (from the frozen assignments, 8cccd8d3…; no question or gold read):** the assigned targets of B and U contain no "/".

| stratum | class | rows | "/" in the intended atom | "/" in the writer's need |
|---|---|---|---|---|
| B | node_os | 40 | 0 | 0 |
| B | with_image | 40 | 0 | 0 |
| U | absent_unit | 60 | 0 | 0 |
| P | with_image | 54 | 54 | 54 |
| P | node_os | 60 | 60 | 60 |
| G | with_image / node_os / near8 | 8 / 11 / 3 | 8 / 9 / 0 | 8 / 9 / 3 |
| G | all other classes | 84 | 0 | 0 |

B and U together: **0 of 140** assigned targets contain "/" (the coordinator's independent count over all atom arguments agrees).
So the writers of B and U were never asked for a path; their exposure to the "/" rule was impossible by construction. The minima 60
and 10 could not be reached with these strata. This is an error of the preregistration's design, not a behaviour that showed up only
in the data: it was countable in the frozen assignments before any writer ran, and neither the preregistration's own check nor the
coordinator's freeze check counted it. §2 of the prereg gave a unit-exposure ceiling for P only (where the gold has no unit slot) and
no image-exposure estimate at all.

*Correction of my first draft:* it read the 0 drops in B and U as a writer behaviour ("the writers named bare images and units as plain
words"). That was wrong: the assigned targets contained no "/". Found by the coordinator's count of the assignments, confirmed by mine.

What the 16 image-drop items do test: in each, a P question names a path image whose last segment is also a bare image, the old
boundary offered that bare image, and the new one does not. The gold (labeller, adjudicator) did not need the bare image in any of
them. That is the falsifier of §5 not occurring on 16 items: too few to decide.

## 4 Limits

- **Named in advance (PREREG_Z13_8 §7):** offer level only; oversampled strata; one model family writes, labels and adjudicates; a
  small entity pool; one kb; unit exposure may stay low (it did: 0).
- **Stage-2 deviations** (PREREG_Z13_8_stage2.md): the brief's "100 lines" with 60-line files; one writer edit; the labeller read its
  own output back once; the GO time bound.
- **Adjudicator hand-back.** The adjudicator's report named its decisions instead of only a count, so the preparing session saw one gold
  atom and the class of nine gold labels. Nothing was re-judged; the gold was written by the fixed `final` step before any count. This
  does not change the verdict rule.

## 5 Consequence

- The "/" boundary is **not cleared** for a model test, neither for all entries nor for images only.
- The old boundary stays in the logic tree.
- A further test would need strata whose assigned targets actually put a bare image or unit after a "/" in a slot the gold needs, with
  the exposure counted on the frozen assignments before the freeze, in its own prereg. Not planned here; the decision is the
  coordinator's.
