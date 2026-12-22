# PREREG Z13-7: the offer's left boundary excludes "/"

Status: **frozen** with code and tests in one commit, 2026-12-16 (date -u). The draft was d9e21117 (sha 43ec0dbd…). The coordinator
approved it in substance and asked for two additions, both included: the equivalent-prefix control (§5) and the no-back-door wording
with the gain side (§5, §6). No real item had been counted when this was frozen. The counts in §2.3 come from the frozen kb only and read
no item.

## 1 Question

RESULT_Z13_6 §4 traced 3 of its 4 wrong goals to one cause in the offer (q107, q213, q575):
- `inventory_rules.mentioned` lets the character `/` stand before a gazetteer entry, because its left boundary only excludes letters,
  digits, `_` and `-`.
- So a question that names a path image such as `<project>/nginx` gets the bare image `nginx` offered.
- The goal step then wrote the bare image, and the check called the sentence `same`.

Does a left boundary that also excludes `/` remove that offer without removing any offer that the gold needs, on all spent Z13
items? This is model-free: the offer is a deterministic function of question and kb. Whether the model's goals then improve is
**not** asked here (§8).

## 2 Sources read

### 2.1 Primary source for image names

distribution/reference, the parser Docker and the registry use for image references (branch main, read 2026-12-16):
- `reference.go`, grammar comment, read whole:
  - `name := [domain '/'] remote-name`;
  - `path (or "remote-name") := path-component ['/' path-component]*`.
- `normalize.go`, read `splitDockerDomain` and its constants in full:
  - a name without `/` becomes `docker.io/library/<name>` (`defaultDomain = "docker.io"`, `officialRepoPrefix = "library/"`);
  - a name with `/` whose first component is not a domain becomes `docker.io/<name>`, without `library/`;
  - `legacyDefaultDomain = "index.docker.io"` is rewritten to `docker.io`.

Consequence: `nginx` and `<project>/nginx` are **different repositories**. `nginx`, `library/nginx`, `docker.io/library/nginx` and
`index.docker.io/library/nginx` are the same one. The rule in §3 follows the parser, not the items.

### 2.2 Own documents and code, with reading depth

| source | read |
|---|---|
| docs/RESULT_Z13_6.md | whole |
| docs/PREREG_Z13_6.md | §1, §6, §8 whole; headings of the rest |
| `vi_mcp/inventory_rules.py` at origin/main 5bfd1b57: `mentioned`, `in_question`, `question_names`, `names_for` | whole functions; `mentioned` last changed in 493bad6c |
| `scripts/z13_6_run.py`, the offer call (lines 415, 502) and the kb load (line 470) | those lines |
| `scripts/z13_4_describe.py`, the part-4 count of images not offered | the function |
| record layout of `arm_LVc.jsonl` (keys only: `sizes.names/units/images`, `rounds`, `final`) | one meta line and one item line, structure only |

### 2.3 Shape of the frozen kb (design input, no item read)

kb `kb.lp` sha `0dd7f508…`, loaded with `inventory_facts.Kb` from logic tree 3de7a36b:

| | count |
|---|---|
| images | 553 |
| with a `/` in the repository part | 441 |
| without a `/` | 112 |
| bare names equal to the last segment of some path image | 25 |

Script: `scripts/z13_7_kb_shape.py` (run before the freeze as a scratch copy with the same content).

## 3 The rule change (exact)

Only the left boundary of `mentioned` changes. The right boundary, the tag rule (space instead of the last colon), the order (longest
first) and case-insensitivity stay as on origin/main.

**Old:** an occurrence counts if it is not preceded by `[A-Za-z0-9_-]`.

**New:** an occurrence of entry `e` counts if **either**
1. it is not preceded by `[A-Za-z0-9_/-]`, **or**
2. it is preceded by exactly one of the prefixes the parser treats as the same repository, and that prefix itself starts at a boundary
   (not preceded by `[A-Za-z0-9_./:-]`):
   - for every `e`: `docker.io/` or `index.docker.io/`;
   - for an `e` whose repository part has no `/`, also: `library/`, `docker.io/library/` and `index.docker.io/library/`.

Properties checked by unit tests (`tests/test_z13_7_offer.py`, 8 tests, synthetic strings only; 8 passed before the freeze commit):
- New offer ⊆ old offer, on 5,000 random strings. Clause 2 only re-admits occurrences that the old boundary also admitted.
- With the default `slash_boundary=False`, the result equals the old function.
- `mentioned_old` is a verbatim copy: the sha256 of its source, with the name restored, starts with 298953a8. That is the prefix of the
  `def mentioned … return out` lines at origin/main 5bfd1b57 and at logic tree 3de7a36b.
- `"<p>/nginx"` does not offer `nginx`.
- `"library/nginx"` and `"docker.io/library/nginx"` offer `nginx`.
- `"x.docker.io/library/nginx"` does not offer `nginx`.
- `"nginx alpine"` still offers `nginx:alpine` (the tag rule).
- `"nginx-Container"` still offers `nginx`.

Implementation: `scripts/z13_7_offer.py`.
- It holds `mentioned_old` (the verbatim copy) and `mentioned(text, gazetteer, slash_boundary=False)`, plus `equivalent_prefix_occurs`
  for the control in §5.
- Branch z13 has no `vi_mcp/inventory_rules.py`, so the code is not a patch to it. The server imports nothing from here, so production
  is unchanged. Merging into inventory_rules is a later decision.
- The count is `scripts/z13_7_count.py`. Before the freeze it ran only on synthetic questions built from kb image names (plumbing run,
  4 items × 2 sets, scratch). It ran as expected: cost 1 per set, gain 1 per set, 2 equivalent-prefix items kept, verdict FAIL because
  the read items are absent from synthetic data.
- Code, tests and this prereg are frozen in one commit before any count on Z13-4 or Z13-6.

## 4 Data (spent only)

| set | items | files (sha256) |
|---|---|---|
| Z13-4 | 600 | questions 0ed78e98…, gold 830a7ad2… |
| Z13-6 | 599 | questions c497f13a…, gold 3f6bf75b…; recorded arm `arm_LVc.jsonl` e2b47418… |

- Both sets' results are published (RESULT_Z13_4, RESULT_Z13_6), so neither is blind.
- **Not touched:** `~/Dev/data/z13small` and anything of the Z13-small strand (another session's strand, may hold reserved items);
  `~/Dev/data/z17-sealed`; any set without a published result.
- Item texts stay internal. Only counts, classes and hashes go into the repository.

## 5 Measures

For every item, the image offer under the old and the new boundary (units too, as a control).
- **Dropped entry:** an image in the old offer and not in the new.
- Each item with at least one dropped entry gets exactly one class:
  - **cost:** some gold atom of the item names a dropped entry (the fix would take away the image the gold needs);
  - **clean:** no gold atom names a dropped entry.
- **Harness check:** the old function's offer sizes equal the recorded `sizes.units` and `sizes.images` in
  `arm_LVc.jsonl`, on all 599 Z13-6 items.
- **Controls:**
  - the unit offer is identical under old and new on all 1,199 items;
  - new ⊆ old on all items;
  - the items whose question contains no `/` have an identical offer;
  - **equivalent prefixes are kept:** on all 1,199 items, an entry (unit or image) preceded by one of its parser-equivalent prefixes
    (§3 clause 2) stays in the new offer. The number of items where this occurs is reported. If it is 0, that is said, and the
    exception is then tested only by the unit tests.
- **Gain side (descriptive, never a decision criterion):** the number of clean items where a dropped entry is named in the recorded
  answer, and that answer is wrong. The read items (q107, q213, q575) are counted apart from the rest.
  - Recorded answer: LVc `final` for Z13-6; arm-L `final` for Z13-4.
  - Wrong: not empty, not `goal(none)`, and not among the gold atoms.
  - These counts are valid only if the same classification reproduces the published wrong-goal counts: 87 of 600 for Z13-4 arm L, and
    4 of 599 for Z13-6 LVc. A mismatch voids the gain side, not the decision.

## 6 Decision (fixed now)

**PASS** (the fix goes on to a model test in its own prereg and window) iff **all** of these hold:
1. The harness check matches 599 / 599.
2. All four controls hold on every item.
3. **cost = 0** over both sets.
4. q107, q213 and q575 each lose `nginx` from the offer. This is a sanity check, not evidence: these items were read.

Otherwise **FAIL**, with the failing condition named. If 1 or 2 fails, the harness or the implementation is wrong and nothing else
is read. Each cost item is listed by its class and the shape of its prefix (domain / project path / other), never by its text.

**Falsifier:** cost ≥ 1 means a gold label treats a path suffix as the bare image. That would contradict the rule's basis (§2.1)
or the labelling convention, and the rule fails as frozen. No fix is made after the fact; a changed rule needs a new prereg.

**No back door:** no gold item is re-judged after the count. A cost item that a gold labelling error caused **still counts as cost**.

## 7 Counting order

1. Freeze: prereg + code + tests in one commit; the unit tests passed before it. Shas to the coordinator.
2. Coordinator check, then GO. No real item is touched before the GO.
3. Unit tests again (synthetic).
4. Harness check on Z13-6. Stop if it does not match.
5. Controls on both sets (four, §5). Stop if one fails.
6. Dropped entries and classes: Z13-4 first, then Z13-6.
7. Gain side with its validity check (§5).
8. The coordinator recounts 4–6 with its own script; RESULT_Z13_7 is written only after the counts match.

CPU on the research host, one process (`systemd-run --user --scope -p MemoryMax=4G`, OMP 4). No model, no request to any model server.

## 8 Limits (named in advance)

- **Offer only.** A dropped offer removes the wrong image from the grammar. Whether the goal step then abstains, writes `none` or picks
  another wrong atom is open until a model test.
- **Both sets are spent,** and the rule was found on Z13-6's errors. The rule is derived from the parser (§2.1), not fitted to counts,
  but a fresh set is the real test of the offer on unseen phrasing.
- **One kb** (27.11.2026). Production uses the live inventory, where the share of path images may differ.
- **Left-out prefixes** (a question shorter than the entry, e.g. `<project>/nginx` for `<registry>/<project>/nginx:main`) are not
  changed by this rule. They stay the coverage limit named in PREREG_Z13_6 §8.
- **Uppercase domains and `localhost`,** which the parser also treats as domains, get no special case. The new boundary already
  blocks them as `/`-prefixes.
