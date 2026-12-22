# IDEA Z13-2: questions where ranking alone fails and rules matter

**Status: idea, not a prereg, not frozen.** Written 26.11.2026 at the coordinator's request, during the review of PREREG_Z13. No
question of this kind has been built or looked at. Nothing below is measured. Every number about the store comes from the
development snapshot's fact counts (vi-facts BLOCK2B, `kb.lp` 0dd7f508), not from questions.

## Why

Z13-1 (PREREG_Z13) tests the solver path on Z6 questions. After retrieval, each one is a single-hop lookup, so a solver cannot beat
ranking there: with the goal given, the oracle ceiling at K = 4 equals both@4 (development 699 of 826).

A solver adds value only where the answer is not one retrieved row. Examples:
- a fact that is **absent**;
- a **count** over many pages;
- **disagreement** between pages;
- a chain of **more than two hops** whose pages no single search ranks together.

## Question types (the inventory tables already hold these facts)

| type | example shape (wording to be fixed at its own freeze) | facts used | why ranking alone fails |
|---|---|---|---|
| absence | "Which inventoried hosts of IT team T run no unit U?" | `kb(H,"it_site",T)`, `kb_unit(H,U,_)` | the answer is the hosts whose pages do NOT mention U; no page says "no U" |
| counting | "How many guests run on node N?" / "How many running containers on host H?" | `kb_guest/5`, `kb_container/4` | one page, but the count must be exact; a reader miscounts long tables (hypothesis) |
| set over many pages | "Which VMs on node N run container image I?" | node guest table → guest pages → `kb_container` | needs the node page plus every guest page; no top-k holds them all |
| consistency | "Do the two pages agree where VM V runs?" | guest page `pve_host` vs node guest table (BLOCK2B: 230 agreed, 3 contradicted, 85 one source) | a disagreement is a relation between two pages, not text on either |
| > 2 hops | "Which OS runs on the nodes that host VMs of IT team T?" | `it_site` → VMs → node → `os` | three page sets per answer |

**Closed world:** every absence and count answer holds only over **inventoried** hosts (546 host pages against 1,912 NetBox
machines in BLOCK2B). The answer must say so and name the coverage. An answer "none" that hides the coverage counts as wrong.

## What would change in the pipeline

- **Fact-driven fetch.** The solver names what is missing (`unknown(missing(page(G)))` for each guest G of node N). The pipeline
  fetches exactly those pages by title, with no model, and runs again. The number of rounds is capped and logged.
  - This is where rules guide retrieval instead of following it.
  - The grounding size stays small: one node has tens of guests.
- **Vocabulary additions:** `unit/3`, `container/4`, `count/…`, `agree/…`, and a goal grammar with set and count forms
  (`goal(count(guest, N))`, `goal(absent(unit(U), team(T)))`).
- **Answer states:** as in Z13-1, plus `answered_set(Vs, coverage)`.

## Comparator

Retrieval@k is not the right baseline here. The comparison is a **reader**: the same retrieval plus the 27B model answering from
the retrieved pages.

- **Unit:** the question.
- **Measures:** right, wrong and abstain for both arms, paired.
- **Context limit:** where the pages exceed the prompt limit (≤ 16k tokens by day), the reader gets a truncated context. This is
  named and counted, not hidden.
- **Expected direction** (hypothesis): the reader errs more on absence, counting and consistency; Z13-2 abstains or answers right.

## Building the questions (before any design, own freeze)

- Templates per type, written before the generator runs. The wording must vary: at least 3 sentence forms per type and language,
  so that goal translation is a real test.
- Split by the anchoring entity (node, IT team) with a fixed seed. Development and test are disjoint by entity.
- References come from the full fact set (same parser; the circularity is named, as in Z13-1). Consistency items are checked
  against NetBox where it holds the fact.
- No rule, prompt or vocabulary may be written from test items. The test set is frozen (sha256) before the first test call.

## Open before it can become a prereg

- The user's decision whether Z13-2 is wanted (after Z13-1's result).
- A small-model arm (STAR's untested claim) fits here, if the GPU schedule allows.
- A Z6b replication with varied wording could run first and is cheaper.
