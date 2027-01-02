# Z4 closing measurement — amendment 1 (2026-12-31)

**Status:** written 2026-12-31T13:58Z (UTC from `date -u`) and frozen with the sha256 in `PREREG_Z4_CLOSE_AMEND1.sha256`.
- The frozen prereg `PREREG_Z4_CLOSE.md` (sha256 c0827aa4…) stays untouched; this file amends it.
- Approved by the coordinator on 2026-12-31 (message received after 13:54Z).
- When this was decided, these existed: the verdict sets (drawn at 13:50Z) and the scorer (commit 329bff95). None of these existed
  yet: a P′ skeleton, a P′ sentence, any model answer to a Z4 item. So the choices below cannot favour a result.

## D1 — the 2Wiki dev file (accepted)

- **The rule:** prereg § 3.2 says the dev file "must have the sha256 recorded by I5". **I5 recorded none:** `PREREG_I5.sha256` lists
  no dev file.
- **What replaces it:** I5's unchanged `i5_build.py` was run on the project's copy of the 2WikiMultiHopQA dev file
  (`public_2wiki/dev.json`, sha256 48b9bdc69654dc580fda5f935a48b88cb89f11887587310af60d406c8d0111a6, also listed in that directory's
  `SHA256SUMS`). It reproduced I5's three item files byte for byte:
  - `i5_T.jsonl` 70e91916…;
  - `i5_H.jsonl` aca053c6…;
  - `i5_P_skeleton.jsonl` f6c96e56….
  The pool was 6,380 questions, as in PREREG_I5. This proves that the file is I5's input. The copies were deleted, and a tombstone
  was written.
- **The pin:** `z4_build_P.py` pins this sha256.

## D2 — the P′ draw (variant (c) chosen)

- **Why the frozen code stops.** Unchanged, it draws I5's T (300) and H (300) strata before P. After the prereg's new exclusion the pool
  is too small for that. Counts, with nothing written:

| Variant | Titles excluded | Strata drawn | Pool | P skeletons |
|---|---|---|---|---|
| (a) frozen code | titles an I3′/I5 item names (I5's own rule for I3′) | T, H, P | 1,248 | 648 of 720, stops |
| (b) | titles an I3′/I5 item names | P only | 1,248 | 720 |
| **(c) chosen** | **every context title of every question an I3′/I5 item uses** | **P only** | **898** | **720** |

- **Why (c)** (the coordinator):
  - it is the literal reading of "every context title";
  - it is the strictest freshness: no P′ question shares even a distractor paragraph with an I3′ or I5 question;
  - the prereg asks only for 720 P skeletons, and T and H are never read in this run;
  - (a) would lower n for no reason.
- **The exclusion in numbers:** 1,641 used ids (321 from I3′, 1,320 from I5's T, H and P skeletons) and 11,081 context titles.
- **What stays I5's:** the per-question seed `"i5:P:<id>"`, so the mapping and its weights are unchanged. Only the pool position of
  P moves: it now draws from the start of the `"z4close-draw"` order.
- **The builder can do only this.** The variant flags were used only to count, and they are removed.

## The I5 scorer pin

- **Which version:** the scorer this measurement uses for I5's world exact is `i5_score.py` sha256 a666988865f154d2…, the
  committed version of vi-mcp 9fe2e137 (2026-11-26).
- **Why not the frozen one:** `PREREG_I5.sha256` lists 9e5b8af63f71852b…, the version committed with the builder in f3820281.
- **What the fix changed:** one thing, in `solve()`. Before it, a fact list that clingo cannot ground raised an exception and stopped
  the scorer. An example is a line with an upper-case argument, which clingo reads as an unsafe variable. Now that case is a miss,
  "solver_error …", in the same way PREREG_I5 already treats a solver state other than "erfuellt".
- **Its effect:** I5's published P result (45/600) was computed with the fixed version.
- **How Z4 uses it:** only `key`, `exact`, `hold_class`, `intervals`, `sign_p`, and `solve` for the string-parser baseline.
  `solve` is the function the fix touched. The chain's own reading goes through `reader_chain.derive_facts`, and its failure is a miss
  either way.

## A named limit: what "fresh" means

- **"Fresh" means three things:**
  - not used by an I3′ or I5 item;
  - not named in any project file that I5's `seen_ids.txt` covered (its November state, 2,002 dev ids);
  - not sharing a context title with an I3′/I5 question.
- **Later use, checked 2026-12-31 (13:55–13:58Z).**
  - **The search:** every 32-hex token in the data root and in all code checkouts, intersected with the 12,576 dev ids.
  - **What did not count as use:** whole copies of the data set (files holding all 12,576 ids).
  - **The result:** 2,424 dev ids occur in later project files beyond `seen_ids.txt`, I3′ and I5. They all belong to other research
    strands (Z8 retrieval draws, symbolic regression q1, Z13, Z18, Z19).
  - **None occurs in this chain's development:** the qread stages, the reader chain, gate G1 and kits 40–49 used synthetic worlds.
    I3′/I5's own items are excluded already.
- **They are not excluded.** Excluding them would leave 650 questions under (c) (389 with their titles) for 720 skeletons.
  - The reader (an untrained Qwen3-4B) and the new writer and checker agents have seen none of them.
  - No session in this chain reads P′ text.
  - The id list is kept with the build data (`later_used_ids.txt`, sha256 5bf2d309…). The overlap with P′ is reported with the
    build counts.

## Also recorded

- **I5's writer packs were never committed:** I5 made them inline. `z4_packs.py` reproduces the operator's command of 2026-11-26
  06:57:58Z: 90 skeletons per pack, in skeleton order, slots `{"n", "fact"}` / `{"n", "title_label", "titles"}`.
- **The checker packs and the assembly** are I5's `i5_assemble_P.py`, unchanged.
- **The agents' task text** is I5's (each agent in its own empty directory; read and write nothing outside it; no network or memory
  tools), with the prereg's § 9 ending: "your final message is only: done, N items".
