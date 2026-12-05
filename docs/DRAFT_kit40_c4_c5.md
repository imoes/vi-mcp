# DRAFT (not frozen): kit40 follow-ups C4 and C5, 3060 inference only

Status: draft for the coordinator, 02.12.2026. **Not a prereg.**
- Nothing is built.
- Nothing is in vi-ft-kits.
- Each candidate gets its own frozen prereg (PREREG_kit40_c4.md, PREREG_kit40_c5.md) once the coordinator accepts the design, and
  before any item is generated or answered.

The user approved both candidates on 02.12.2026 (~10:37 UTC; RESEARCH_kit40_after §5, items 4 and 5). C1–C3
(RESULTS_kit40_posthoc) sharpened them as described below.

## C4: force a Facts block on kit40 items and see whether the verdict follows it

**Question.**
- RESULTS_kit40 Part B: on H the model's verdict is right more often than its own block warrants (35-S43: facts exact 98, verdict
  140).
- Two explanations fit: (a) on H the model ignores its block and answers from the prompt, or (b) it uses the block plus a prompt
  shortcut.
- Lanham et al. 2307.13702 ("adding mistakes") separate the two by intervention. kit38 did it in distribution: a replaced block was
  followed in 33–40 of 40 (FINETUNING_PAPER §5.36, F3).

**Items** (built on the scoring host from eval_kit40.jsonl, gold only; no model answer is read):
- **Worlds.** 40 worlds: either the 40 F2 worlds, or a seeded sample of 40 over all four families. Choosing one is a question for
  the coordinator; my recommendation is below.
- **Per world, 4 items:**
  - L-gold: the L prompt with the world's own Facts block forced.
  - L-mut: the L prompt with a mutated block forced.
  - H-gold and H-mut: the same for the H prompt.
- **Forced block.** "Facts:\n[i] atom; atom\n…\n\nStatements: s1, …". Its line numbering follows the prompt's sentences: the
  sentence → facts mapping in `meta.sentences`. The model continues after the Statements line.
  - This is kit38's forced-prefix mode, `phil_answers_k38.py` (`force_prefix` per item). It is already on the 3060 with kit38-cal,
    so no new answer code is needed.
- **Mutation.** One atom changed so that the seed solver's verdict changes. The order is fixed:
  1. flip the polarity of one `line`;
  2. flip the polarity of one `source`;
  3. drop `closed`;
  4. drop `verified`;
  5. drop `author`.
  - The first kind with a verdict-changing candidate is used. Within that kind, a candidate is chosen with seed 40.
  - Feasibility, computed on gold only on 02.12.2026: all 160 worlds have a verdict-changing mutation. flip:line changes the verdict
    at 217 candidate places, flip:source at 65.
  - The same mutation is used for L and H of a world, so the pair is matched.

**Measures, per adapter, for the mut items:**
- follow = the verdict equals the solver's verdict on the mutated block;
- stay = it equals the world's own verdict;
- other = neither.
- For the gold items: world_exact. This measures whether a correct block lets the model answer H correctly.

**Decision rule (to be frozen).**
- H1, the model leans on the prompt more on H than on L: follow(H-mut) < follow(L-mut), paired by world. Exact McNemar per adapter,
  then "holds" in ≥ 4 of 5 adapters, "seed-dependent" in 2–3, "does not hold" in ≤ 1.
- H2 (descriptive): world_exact(H-gold) against arm 1 on H from kit40. Does a correct block remove the H loss?

**Cost** (estimate from kit40 full mode, ~40 s per item; a forced block saves the reading part):
- about 25–35 s per item;
- 160 items × 5 adapters = 800 items, about 6–8 h on the 3060.
- With 3 adapters (s44, s45, s46): about 3.5–5 h.

**Recommendation:**
- 40 worlds sampled over all four families, 10 per family. That keeps C4 about faithfulness, not about F2.
- All 5 adapters.

## C5: a mechanical clause splitter before reading

**Question.** C2 found:
- F2's two-fact sentences lose 0.133 of their facts, F4's ", and" pairs only 0.014;
- omissions grow with the facts per sentence (0.010, 0.133, 0.318).

Does a purely mechanical split into one-clause sentences, done before the model reads, remove the loss? This is Yao & Koller
2210.13050's structure-aware direction in its cheapest form.

**Splitter** (to be frozen as code with its sha):
- It splits a sentence at "; " and at ", and ". Each piece is trimmed, its first letter is upper-cased, and a final "." is added
  if missing.
- It understands nothing: a topic header such as "On statement s1:" stays on the first piece. FAMILIES.md says each clause repeats
  every identifier it needs, so no piece needs the header.
- The prompt is renumbered [1]…[n'] over the pieces. The system text is unchanged.

**Items** (built from eval_kit40.jsonl):
- all 160 H items in split form;
- items the splitter leaves unchanged are identical to kit40 and are not answered again; their kit40 answers are reused, and the
  count is reported. F1 and F3 have one fact per sentence; whether the splitter touches them is counted at build time.

**Arms.**
- Reader mode, `phil_answers_k40.py reader`, which is already on the 3060: the split prompt's reader block, solved by the seed
  solver (arm 2). The comparison is kit40's stored arm 2 on the unsplit prompt.
- Full mode as a secondary arm: optional, it costs about 4× more. My recommendation is reader only.

**Measures:**
- facts_exact (atoms as a multiset, line numbering ignored);
- arm 2 world_exact per family;
- omissions by facts per sentence of the *original* sentence.

**Decision rule (to be frozen).**
- H1, splitting removes the F2 loss: arm 2 on F2 split > arm 2 on F2 unsplit. Exact McNemar per adapter, "holds" in ≥ 4 of 5.
- No-harm check: on F1/F3/F4 split, arm 2 is not significantly worse than unsplit (McNemar, Holm over 3 families).

**Named limit, stated up front.** The splitter was designed after seeing F2 and F4, so on F2 and F4 this test is in-sample. RESEARCH_kit40_after §5.5 asks for a test on a family the splitter was not designed for. Such a family does not exist in kit40, so C5 can only show whether the mechanical split *works where it was aimed*. The out-of-design test belongs to C7's new sampler run: a held-out multi-fact construction, generated blind.

**Cost** (kit40 reader pass, about 8 s per item, RESULTS_kit40 times table):
- up to 160 items × 5 adapters = 800 reader answers, about 2 h;
- fewer if F1/F3 stay unchanged.

## Order and what goes to the 3060

1. The coordinator accepts or changes these designs.
2. For each candidate:
   1. I write and freeze its prereg, with the builder code and the item file hashed;
   2. I build the items on the scoring host;
   3. I check them blind on a sample (as for kit40: an independent agent checks sentence → facts);
   4. then a TASK file in vi-ft-kits, but only after telling the coordinator.
3. Scoring on the scoring host with a scorer frozen in the prereg. It refuses to run without clingo, as on RESULTS_kit40's open list.

Both use only synthetic kollektiv worlds and the adapters already on the 3060. No new training, no internal data.
