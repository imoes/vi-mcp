# PREREG Z13-2 — questions where ranking alone fails: rules with a fact-driven fetch against a 27B reader

**Status: FROZEN 28.11.2026** (coordinator review of the final diff 721f442..517514c: accepted). Frozen by
`docs/PREREG_Z13_2.sha256` (sha256 of this file and of the pipeline code), before any test item is searched, translated or
answered. Any later change is a named deviation in the results, never an edit of this file. Written 27.11.2026 from `docs/IDEA_Z13_2.md` after the user's decision
"Z13-2 vorbereiten (Empfohlen)" (relayed by the coordinator, 27.11.2026). Development is complete, including the reruns of arms S
and S_small after development change 8 (§8 items 15, 16) and the §6 lines restated on them. No test item has
been looked at, searched, translated or answered before this freeze.

**User decisions on the open points (relayed by the coordinator, 27.11.2026):**
1. A new production copy for development: "Ja, Kopie erstellen (Empfohlen)". Made 14:42:54 UTC, sha256 57429e05…, verified here
   14:44:26 UTC. Facts are read from it mode=ro; the frozen search code opens it read-write (session rows), recorded as in Z13-1.
   It is deleted after the Z13-2 scoring, or earlier if the test needs a fresh copy, with a KEEP_SHA256 file.
2. A small-model arm: "Ja, mit aufnehmen" (§5).
3. Load: "Auch nachts/am Wochenende", within the total caps (§9).

The numbers about the store in this draft are aggregate fact counts of the development snapshot's inventory facts (`kb.lp`
sha256 0dd7f508…, 29,881 facts, 590 inventory pages; byte-identical to the 27.11 copy, `docs/RESULT_Z13.md`). They were computed
before any item exists, to size the study. They are not item data.

## 1 What is decided

Z13-1 showed a lossless and non-guessing chain from question to goal atom to rules, but only on single-hop lookups, where the oracle
ceiling equals ranking (`docs/RESULT_Z13.md`). Z13-2 asks the question Z13-1 could not: **on questions whose answer is not one
retrieved row, does the rule path answer more questions right than a 27B model reading the same pages, without answering more
wrong?**

Five question types (§3):
1. **absence:** which guests of node N do not run unit U;
2. **counting:** how many guests node N lists, how many are stopped, how many containers run on host H;
3. **set:** which guests of node N run container image I;
4. **consistency:** do the guest's own page and the node's guest table agree on where guest G runs;
5. **more than two hops:** which operating systems run on the nodes that host the machines running container image I.

The rule path gets one new ability, a **fact-driven fetch** (§4, step 3): the solver names the pages it is missing, the pipeline fetches
them mechanically (no model), and the solver runs again, for at most a fixed number of rounds.

The comparator is a **reader**: the same 27B model answering from page text (§5). There are two reader arms. One gets the pages
of retrieval only. The other gets the pages the rules need for the answer (the oracle-goal fetch started from no page, §5,
development changes 2 and 5), so that the primary comparison separates *reading* from *finding*. A Qwen3.5-4B pair of arms asks
whether the rules' gain survives a 7 times smaller model.

If H1 and H2 hold (§6), the rule path becomes a candidate VI answer mode for these question types, with the user deciding. If H1
fails, that is the finding: on these questions a reader of the same pages is as good, and the rule path's case rests on its
explanations alone.

## 2 Sources read before this draft (full text; numbers checked against the text)

Full texts were read on 27.11.2026: by reading subagents from arXiv HTML or PDF, with spot checks against the PDF text by the
author of this draft (each marked "checked"). The PREREG_Z13 sources (STAR, Ishay & Lee, CLMASP, xclingo, Geng et al., Tam et al.,
Diminution) still apply and are not repeated.

**Absence.**
- **AbsenceBench** (Fu et al., arXiv 2506.11440; NeurIPS 2025 D&B as "AbsenceBench: Language Models Can't See What's Missing").
  - Task: given an original and a version with elements omitted (p = 0.1), list the omitted elements. Domains: poetry, number
    sequences, GitHub PR diffs; 4,302 instances, about 5K tokens.
  - Average micro F1 (Table 3, checked): Gemini-2.5-flash (thinking) 71.2, Claude-3.7-Sonnet (thinking) 69.6, Qwen2.5-72B 30.4,
    Mixtral-8x7B 14.7. The same data as needle-in-a-haystack (finding present lines) gives ≈ 99.5 (App. C).
  - Marking each gap with a placeholder raised F1 by 16.4–21.9 points (Table 5). The authors' explanation, a hypothesis: attention
    cannot attend to a gap, because an absence has no key (§4.2).
  - Fewer omitted lines made models worse (Figs. 6–7). No significance tests (§7).
  - Difference to our task: AbsenceBench compares two versions of one text. Our absence questions are a set difference over many
    pages (guests of N minus guests running U), which is QUEST's A \ B.
- **QUEST** (Malaviya et al., ACL 2023, arXiv 2305.11694).
  - Set queries from Wikipedia categories with templates A, A∪B, A∩B, A\B, …; answer sets of 2–20 entities.
  - F1 by template (Table 5): A 0.274, A∩B 0.092, A\B 0.193, A∩B\C 0.122.
  - Wrongly accepted answers that violate the "not" condition (Table 6, checked): retriever 59.1 % (A\B), classifier 38.1 % (A\B) and
    68.2 % (A∩B\C).
  - Gold from incomplete categories: 28.8 % of the "false positives" were relevant on manual review (§5). Incomplete sources make
    negation look wrong. Our coverage rule (§3.2) is the answer to this.

**Consistency between pages.**
- **WikiContradict** (Hou et al., NeurIPS 2024 D&B, arXiv 2406.13805).
  - 253 instances, each a question with a different answer under two real contradicting Wikipedia passages.
  - Human-judged % correct, both passages without a hint → with a hint to consider conflicts (Table 2, checked): Llama-3-70b
    10.4 → 43.8, GPT-4 6.3 → 10.4, Mistral-7b 2.1 → 20.8. Implicit contradictions are harder than explicit ones.
  - Asked directly whether the passages contradict, GPT-4 reached about 88 %, Llama-3-70b 77 % (App. B). On passages that do *not*
    conflict, only 44–48 % were confirmed conflict-free. Models over-report conflicts.
  - The LLM judge needed human calibration: it overestimated one model by about 19 points (Table 4).
  - Our consistency items ask directly ("do they agree"), so the reader's expected failure was over-reporting "disagree" on
    agreeing pairs (first prediction, §6). It did not occur on development; the revised prediction goes the other way (§6, §8
    item 10).

**Counting and aggregation.**
- **Ball, Chen, Herley** (arXiv 2409.07638, preprint, no venue).
  - Count one item type in a random list of two types; 500 trials per cell; exact match; no chain of thought.
  - GPT-4 at list length 10/15/20/30/40, wording 1 (Table 1, checked): 89.0 / 61.2 / 48.2 / 12.4 / 12.6 %. Wording 2 (list first):
    96.6 / 88.6 / 76.2 / 43.6 / 21.0 %. GPT-4 undercounts (mean 18.5 vs 20.6 at length 40).
  - The authors warn that a result under one wording does not generalise ("fixed-effect fallacy"). This supports ≥ 3 wordings and
    reporting by table length.
- **Oolong** (Bertsch et al., arXiv 2511.02817, preprint).
  - Label in-context examples, then count or aggregate the labels.
  - Gemma-4-31B, synthetic set (Table 3, checked): 79.29 at 8K, 69.80 at 16K, 64.32 at 32K, 53.47 at 64K.
  - Giving the gold labels improves scores by only 0.79–10.9 points: "aggregation … is the bottleneck, not labeling" (Fig. 4).

**More than two hops and iterative retrieval.**
- **MuSiQue** (Trivedi et al., TACL 2022, arXiv 2108.00573).
  - Multi-hop questions composed from connected single-hop ones, with filters against *disconnected reasoning* (DiRe): answering
    without using every step.
  - Best model by hops (§8.1, checked): 57.9 / 47.9 / 28.1 answer F1 on 2 / 3 / 4 hops. Without the DiRe filter the end-to-end
    model rose from 42.3 to 60.6; with a random split, to 87.3 (Table 6).
  - We take from it a **shortcut baseline per type**: what the most frequent answer would score (§6). The node OS has only 6
    distinct values on 52 nodes, so a constant answer may be right often on > 2-hop items; two-source guests agree in 261 of 266
    cases.
- **IRCoT** (Trivedi et al., ACL 2023, arXiv 2212.10509).
  - Retrieval interleaved with chain-of-thought sentences; BM25; stops at "answer is:" or at the maximum steps, "set to 8"; at most
    15 paragraphs in total (checked).
  - Recall of gold paragraphs rose over one-step retrieval by 3.5–14.3 points (Flan-T5-XXL) and 11.3–22.6 (GPT3); QA F1 on MuSiQue,
    GPT3: 36.5 vs 29.4 (Table 4).
  - It reports no number of calls per question. We take from it: a capped loop, rounds per question and cap hits reported. Our
    fetch differs: the solver, not the model, names what to fetch.

**Repeatability and wording.**
- **Atil et al.**, "Non-Determinism of 'Deterministic' LLM Settings" (arXiv 2408.04667, preprint).
  - 5 models, 8 tasks, ten runs per condition at temperature 0 with a fixed seed (§5, checked).
  - "accuracy variations up to 15% across naturally occurring runs" (abstract, checked); best–worst gap up to 72 points (Mixtral,
    college math, §8, checked). Raw-string identity across 10 runs can be 0 % while parsed answers agree more often (Table 2).
  - Named causes, which the authors call speculation: continuous batching, chunked prefill, prefix caching (§8.1).
  - Recommendations: report max–min across runs; tolerate variability in tests. Their advice to restrict the generated tokens is
    **not** taken, because a token cap is forbidden here: a cut-off reply is handled by switching thinking off.
  - Our own measurement on the same model server agrees: 181 of 1,950 identical prompts (9.3 %) gave a different answer string
    (VI insight f6c5623…, 26./27.11.2026). Z13-1 had 0 of 20 goal-atom mismatches, but its outputs were short atoms.
- **Sclar et al.** (ICLR 2024, arXiv 2310.11324).
  - Meaning-preserving *format* changes alone (separators, casing, enumeration) moved accuracy "up to 76 points for LLaMA-2-13B"
    (checked), with a "median spread of 7.5 accuracy points" over 10 formats (§4.2, checked). Model rankings flipped.
  - Recommendation: report a range over plausible formats. Paraphrase was deliberately not varied, so our ≥ 3 wordings are a
    separate factor that their evidence does not cover. We report the spread over wordings (min and max per type × language).

**Closed world.**
- **Reiter**, "On Closed World Data Bases" (UBC TR 77-16, 1977; the 1978 book chapter was not read).
  - "if no proof of a positive ground literal exists, then the negation of that literal is assumed true" (abstract). The implicit
    representation of negative facts "presumes total knowledge about the domain being represented" (§3, checked).
- **Gelfond & Lifschitz**, "The Stable Model Semantics for Logic Programming" (1988, §1–2): `not B` "expresses that the program gives
  no grounds for believing in B". The clingo guide: "the connective not denotes default negation".
- Consequence for this study: a rule `not unit(G,U)` means "not recorded", which equals "not running" only for guests whose units
  are inventoried. The coverage rule (§3.2) is exactly the restriction of Reiter's assumption to the part of the domain where
  knowledge is complete. Guests without a page are `not_inventoried`, never "without U".

## 3 Facts, question types and the universe

### 3.1 Vocabulary (additions to Z13-1, all from the existing parser output)

| fact | meaning | count in the snapshot |
|---|---|---|
| `guest(N,G,O)` | node N's guest table on page O lists guest G (with type and status) | 442 rows (437 after header rows, §3.3) on 52 nodes |
| `unit(H,U,O)` | host H runs systemd unit U (state enabled or running) | 21,574 on 569 hosts, 489 distinct units |
| `container(H,C,I,O)` | host H runs container C from image I | 844 rows on 190 hosts, 560 distinct images |
| `attr(H,K,V,O)`, `ip(H,V,O)`, `page(O,H)`, `short(H,S)` | as in Z13-1 | |
| `inventoried(H)` | H has an inventory page in the store | 569 hosts |

### 3.2 Question types, anchors and the universe

The **anchoring entity** of an item is the entity the question names. Splits are by anchor (§3.4).

| type | answer form | anchor | universe in the snapshot (aggregate) |
|---|---|---|---|
| absence | set of guests (closed over inventoried guests) + coverage | node N, unit U | 20 nodes with ≥ 3 inventoried guests; 2,381 (node, unit) pairs where U runs on some but not all of them |
| counting | integer | node N (guests, stopped guests), host H (containers) | 52 nodes (stopped guests on 20); 104 hosts with ≥ 3 running containers (max 38) |
| set | set of guests | node N, image I | 435 (node, image) pairs, 60 with ≥ 2 guests |
| consistency | agree / disagree / one source | guest G | 353 guests with a page or a table row: 261 agree, 5 disagree, 80 page only, 7 table only; 7 guest names in two node tables |
| > 2 hops | set of OS values (+ the nodes) | image I | 85 images running on ≥ 2 hosts; nodes per answer 0 (10), 1 (46), 2 (20), 3–8 (9) |

**Closed world and coverage.** Absence and counting answers hold only over what the store holds. 168 of 437 guest-table rows have
no inventory page (269 do). An absence answer is a set *over inventoried guests* and must name how many listed guests are not
inventoried. A reference that is empty while uninventoried guests exist is answered right only by "none among the K inventoried,
M not inventoried". A bare "none" counts as wrong in every arm (§5). Counting a node's guests counts its table rows; it needs no
coverage.

**Consistency is a rare-positive type.** Only 12 guests in the whole store have contradicting sources (5 + 7). That is too few for
a test of this type alone. Consistency items are scored and reported per class, but they enter the primary hypothesis only through
the pooled total; their own result is descriptive (§6).

### 3.3 Parser defects found while sizing (fixed on development, before any item)

- **Table header rows parsed as data:** 5 guest rows (type `Typ` and status `Status` in the same row) and 7 container rows with
  state `Zustand` are the tables' own header lines: 12 rows. They are dropped and counted as `table_header_row`. (The first draft
  said 17; it counted the 5 guest rows twice.)
- **Container state values outside the vocabulary** (e.g. `Up 3 months`; 8 rows, not 4 as the first draft said) are refused and
  counted (`container_state_not_parsed`). Only `running` and `restarting` count as running.
- **10 short names belong to more than one inventoried host.** A goal naming such a short name is ambiguous; the solver says
  `ambiguous_entity` (a named state, never a guess). Items are not built on ambiguous anchors.

### 3.4 Building the items (own freeze, before any design on items)

1. **Templates first.** At least **3 sentence forms per type and language** (German, English), written and frozen (sha256) before
   the generator runs. The forms vary word order, the term for the node ("node", "hypervisor", "Proxmox host"; German equivalents)
   and the question form (wh-question, imperative "list …", yes/no for consistency).
2. **Split by anchor, one seed** ("z13-2-split"):
   - one node split serves every node-anchored item (absence, counting of guests, set); a guest goes to its node's side;
   - hosts with containers are split for container counting; images are split for > 2 hops;
   - consistency items follow their guest's node.
   - Development and test are disjoint by anchor. An image's hosts may also occur on the other side (named overlap, as the
     16-node overlap of Z13-1).
3. **Sampling:** per type and side, a fixed number of anchors by seed, stratified by answer size (absence and set: 1, 2–3, 4–9,
   ≥ 10 members; counting: by table length 1–5, 6–20, > 20; consistency: all 12 contradicting guests are split by node like the
   others, plus agreeing and one-source guests to a fixed share).
4. **References** from the full fact set of the copy the items are searched on, by the same rules (circularity named, as in
   Z13-1). Consistency references are also checked against the inventory's source system where it holds the fact (as vi-facts did
   for VM → node, 240 of 242).
5. **Freeze:** the test items (questions, anchors, references) are frozen with sha256 before the first test call. No rule, prompt,
   vocabulary or fetch limit is written from test items.

**Built (development, 27.11.2026; templates, generator and fact layer frozen before by `docs/Z13_2_ITEMS.sha256`):** 195
development items and **496 test items** (after development change 7 below: **193 and 490**). The test items were counted, never
looked at.
- First build 14:50:51 UTC (freeze commit 3404ffc). **Development change 4:** the English consistency form 0 began "Do the
  inventory pages agree …". The frozen 0.72.0 search reads a leading act word as VIL and refused the question (`VIL do: vi_recall
  answers questions (ask) only`), which stopped the development search at its 28th item. 0.73.0 fixed this in the search
  (CHANGELOG 0.73.0, "A natural question that starts with an act word was refused"), but the study searches with 0.72.0. The form
  became "Are the inventory pages consistent about which Proxmox node the VM {guest} runs on?"; a test now checks that no template
  starts with an act word. Re-frozen at commit 8c908f7 and rebuilt: identical ids, anchors and references; only the 5 development
  and 14 test questions of that form changed. `items_meta.json`: test sha256 0f4b2d78…, development fa51df3f….
- Test items per type (en + de): count_guests 52, count_stopped 52, count_containers 100, absent_unit 46, with_image 46, agree
  100 (94 after change 7), node_os 100. The universe caps absence and set: at most 3 (node, unit|image) pairs per node, about 23 anchors per side.
- Development items per type: 26–30, one per anchor, rotating form and language.
- Six guests are listed by nodes on both sides of the split and are left out (`agree/cross`).
- **Development change 7 (consistency anchors that are nodes), 27.11.2026 ~19:45 UTC, after the development reader runs:** every
  Proxmox node's own page names the node itself as "Proxmox-Host" (59 pages with role `host`; none is listed in any guest table).
  The generator took every page with a Proxmox-Host as a consistency anchor, so nodes became items that ask on which node "the
  VM" runs: a category error, whose rule reference is `one_source`. On development, 2 of the 30 consistency items were such nodes
  (R_f answered one `agree`, one `disagree`; S answered `one_source` by the rules). Such items are now left out after sampling.
  Their ids stay unused, so every other item keeps its id, form, language and reference. Regenerated and compared byte for byte
  with the previous set: nothing changed or added; development 195 → **193**, test 496 → **490** (consistency 100 → 94; 3 test
  anchors). Generator sha256 f3957e98…; development items 5886aa2d…, test items b643311c…; a test checks it. All development
  numbers in §8 below were recomputed on the 193 items. (Looking at the six left-out test items' anchor names was needed to verify
  the diff; their questions and references were not read, and they are no longer items.)
- The goal types are seven, because counting has three forms (guests, stopped guests, containers); the question families stay five.

## 4 The rule path (arm S)

1. **Candidates:** the hybrid search with the anchor of release 0.72.0, K = all placed results, as in Z13-1.
2. **Facts:** mechanical, from the candidates' inventory pages, vocabulary §3.1. Refusals counted with a reason.
3. **Fact-driven fetch (new).** The rules derive what they miss:
   - `need(title(H))`: a guest G listed in a node's table, or a node named by a guest's page, whose page is not among the facts;
   - `need(mention(T))`: the pages that name T: for an image asked about, for a guest whose node tables are sought (consistency),
     and for a host whose node is sought (> 2 hops).
   The pipeline fetches without a model: an exact title lookup for `title(H)` (`no_page` or `ambiguous` if there is none or more
   than one), and for `mention(T)` a whole-word, case-insensitive search of T in the stored text of the inventory pages (at most 50
   pages, in object-id order; more are flagged `truncated`). Then the solver runs again.
   - **Development change 1:** the first draft named the store's full-text index for `mention(T)`. The direct search of the
     inventory pages' text is exact, mechanical and small (590 pages), and it does not depend on the tokenizer of the full-text
     index.
   - **Cap: 3 fetch rounds** (a > 2-hop question needs image → hosts → nodes → values). After the cap, what is still missing is
     named, and the answer becomes `unknown` or a coverage-qualified set.
   - Logged per question: rounds, pages fetched per round, facts and grounding statistics.
4. **Goal:** the model, temperature 0, thinking off, no token cap; one atom `goal(TYPE,"A",B)` with TYPE in count_guests,
   count_stopped, count_containers, absent_unit (B = the unit), with_image (B = the image), agree, node_os (A = the image), B =
   `none` where there is no second argument; or `goal(none)` (`scripts/z13_2_goal.py`). The grammar is built per question:
   names from the question's words (host-like or in the store's gazetteer) and from the candidates' pages and guest tables; units and
   images from the store's gazetteers where they occur in the question as whole words. **Development change 8:** when at least one
   of these names occurs in the question as a whole word, the grammar offers only the names that occur in it. The model still
   chooses the type and, where the question names several hosts, which one. Repair ≤ 2 rounds on parse, vocabulary and type errors
   only (`count_of_a_non_node`), scored per round.
5. **Solver:** stratified rules (`scripts/z13_2_rules.lp`); default negation only on input facts. Named states: `answered` (a
   count, a set with its coverage, or a label), `unknown_entity`, `ambiguous_entity`, `fetch_cap_reached` (with the needs still
   open), `no_goal`. Coverage of a set: guests decided, guests without a page, guests whose page lists no units (absence); for > 2
   hops: hosts running the image, hosts without a known node, nodes, nodes without an OS.
6. **Verbalisation:** a template filled only from solver atoms, with the coverage sentence.

## 5 Comparators and scoring

**Arms** (all on the same copy, paired by item):

| arm | pages | answers | role |
|---|---|---|---|
| S | candidates + fact-driven fetch | rules over the goal atom | the rule path |
| R_f | **the pages the oracle-goal fetch needs when it starts from no page** (arm O_min), in fetch order | the 27B model reads the page views | **primary comparator: reading vs rules on the pages the answer needs** |
| R_k | the candidates that are inventory pages (K = all placed) | the 27B model reads the page views | today's retrieval + a reader |
| O | candidates + fetch | oracle goal from the item | translation loss; gives R_f its pages |
| F | all inventory pages | oracle goal | full-store ceiling (development: 195 of 195 equal to the Python reference, before change 7) |
| S_small, R_f_small | as S, as R_f | **Qwen3.5-4B** translates, resp. reads | STAR's claim: (S_small − R_f_small) vs (S − R_f), paired, anchor-clustered CI |
| S_unres | as S | the 27B translates with the grammar **before** development change 8 (`--unrestricted`) | descriptive: S − S_unres measures how much of S's translation success comes from the string match (review by the coordinator, 28.11.2026) |

- **Development change 2 (R_f's pages):** the first draft gave R_f "exactly the pages S ended with". Where S mistranslates, those
  pages miss what the answer needs, and the reader would pay for S's error. R_f gets the pages of the oracle-goal fetch instead.
  This favours the reader, so it makes H1 harder to pass.
- **Development change 5 (R_f's pages, minimal):** with the candidates first and the fetched pages after them, 7 of 195 R_f
  prompts were cut, and the cut falls on the fetched pages the answer needs. R_f now gets the pages the oracle-goal fetch needs when
  it starts from no page at all (arm O_min; development: right on 195 of 195), in fetch order. Then 2 of 195 prompts are cut (both
  > 2 hops). This favours the reader again.
- **The small model** (user decision "Ja, mit aufnehmen", 27.11.2026): Qwen/Qwen3.5-4B (Apache-2.0, 2026-02-27; model card: 4B
  parameters, context 262,144, thinking off through the chat template). The 27B's own family (Qwen3.8) has no small dense model; the
  Hugging Face listing shows 27B as its smallest. Qwen3.5 is the newest family with 0.8B–9B; 4B is about 7 times smaller than the
  27B and fits the 8 GB GPU with a 16k context at Q8_0. 0.8B is not taken: it is expected (hypothesis) to sit at the floor on 16k
  reading prompts, which would leave the comparison uninformative. Same tokenizer as the 27B (checked on a sample, 27.11.2026). It
  runs only on the internal 8 GB GPU, never on an external GPU service, because the items come from internal pages. Weights:
  `ggml-org/Qwen3.5-4B-GGUF`, file `Qwen3.5-4B-Q8_0.gguf` (4.48 GB, LFS sha256 1b19cef9…), served by the llama.cpp server image
  with the same request form as the 27B (temperature 0, thinking off, no token cap, GBNF for the goal).

**The reader's task.** The same system prompt in both reader arms: answer only from the given pages, in a fixed JSON form per type
(`{"answer": [..]}`, `{"answer": n}`, `{"answer": "agree|disagree|one_source"}`), or `{"answer": "unknown", "reason": ...}`.
Temperature 0, thinking off, no token cap. The JSON forms state the label definitions the rules use (`scripts/z13_2_reader.py`).
- **Development change 3 (page views):** whole pages do not fit. On development, the oracle-goal pages of absence items had a
  median of 40,694 tokens (Qwen3.8-27B tokenizer; 21 of 27 items above 15,000), set items 38,603 (18 of 26 above). Each page is
  therefore given as a **view**: its title, its "Serverinformationen" section and the sections the question type needs (guest
  table; unit lists; container table; `scripts/z13_2_view.py`), the same for every reader arm. With views, no absence, set,
  counting or consistency item exceeded 15,000 tokens; 2 of 30 > 2-hop items did (medians: absence 7,334, set 4,865, > 2 hops
  3,595 tokens).
- **Context limit:** at most 15,000 tokens of page views (prompts ≤ 16k). Views beyond it are dropped from the end, and the item is
  marked `truncated`. Truncation is reported per arm and type; a truncated item is scored like any other, and the table is repeated
  without truncated items.
- The reader's JSON is parsed mechanically; an unparsable reply gets one format reminder, then counts as `no_answer`.

**Scoring (mechanical, per type):**
- counting: the integer equals the reference;
- absence and set: set equality with the reference (after short-name normalisation); precision and recall are reported beside it.
  The coverage rule of §3.2 applies: an empty answer while the reference has uncovered guests is right only if the arm names them
  (S: its coverage; readers: a non-empty `not_checkable`), else `wrong_bare_none`. S's coverage counts must also equal the
  reference's (`wrong_coverage` otherwise);
- consistency: the label equals the reference;
- > 2 hops: the OS value set equals the reference.
- **right / wrong / abstain** for every arm; abstain = `unknown`, a named state, or `no_answer`.

## 6 Hypotheses (unit = item; paired; α 0.05)

- **H1 (primary, superiority on the same pages):** right(S) − right(R_f), pooled over the five types. Test: the lower bound of the
  95 % anchor-clustered bootstrap CI > 0 (10,000 resamples, seed "z13-2-2026"), with exact McNemar counts reported.
- **H2 (nothing guessed):** wrong(S) ≤ 1 % of items, and the one-sided 95 % Clopper–Pearson upper bound ≤ 2 %.
- **H3 (every abstention explained):** 100 % of S's non-answers carry a named state; every `unknown` and every coverage-qualified
  set names its missing facts.
- **Per type** (secondary, Holm over the goal types other than consistency with ≥ 20 paired items — six on development, since
  counting has three goal types; consistency descriptive): right(S) − right(R_f).

**Descriptive:** R_k vs R_f (what fetching gives the reader); O − S (translation loss over ≥ 3 wordings); S − S_unres (what
development change 8's string match adds: goal right and outcomes, paired); every translating arm's (S, S_small, S_unres) outcomes
split by the cause in its goal atom (goal right, goal none, wrong type, wrong entity, wrong second argument; `by_cause` in
`scripts/z13_2_score.py`); goal right per type × language × wording; fetch rounds and pages; truncation; wrong answers of each reader arm by type; latency and clingo statistics.

**One id set.** Every arm is scored over the item file's ids, and every pairing (H1, per type, STAR, S − S_unres) pairs on those
ids. Rows whose id is no longer an item are named per arm and not scored (`row_sets`): on development these are the two
consistency items left out by change 7 (`dev-agree-0040`, `dev-agree-0048`), whose rows remain in the run files written before
it. Items without a row are counted per arm. STAR reports its common id set: the items where all four arms have a scored row,
with its count, its sha256 and how many scored items it leaves out (development: 192 of 193; the one left out is R_f_small's
invalid row).

**Shortcut baseline (descriptive, after MuSiQue's DiRe):** per type, what a constant most-frequent answer scores on the test items
(the most frequent node OS for > 2 hops; "agree" for consistency; the median count for counting). An arm that does not beat the
shortcut on a type has shown nothing on that type.

**Predictions as first stated** (27.11.2026, before any item existed, from §2 and the store's counts; kept unchanged here so the
revision below can be checked against them):
- **S:** wrong 0 (as Z13-1). Right on every item where F answers and the fetch reaches the needed pages. Its losses are named
  states: `fetch_cap_reached`, `unknown` and coverage-qualified sets.
- **R_f, counting:** right falls with table length. Below 60 % on tables of more than 20 rows, with undercounting (Ball et al.:
  GPT-4 48.2 % at 20 items, 12.4 % at 30; Oolong: aggregation is the bottleneck).
- **R_f, absence and set:** exact set equality on ≤ 60 % of items, mostly from wrongly included members that violate the "not"
  condition (QUEST Table 6; AbsenceBench: open 70B-class models 30–41 F1).
- **R_f, consistency:** over-reports "disagree" on agreeing pairs in ≥ 10 % of them (WikiContradict App. B: 44–48 % of
  conflict-free pairs confirmed).
- **R_f, > 2 hops:** lower than on the one-hop types. Close to the shortcut baseline where one OS dominates.
- **H1 holds,** with a pooled difference S − R_f of at least 15 points; H2 and H3 hold.
- **R_k < R_f** on every type except counting of a node's own guests (one page).
- **Goal translation:** ≥ 95 % right per type × language, with a spread over the wordings that is reported; the worst wording is
  named.
- **Where the prediction could fail:** if the 27B reader counts and filters tables reliably at these sizes, H1 fails. Then the
  rule path's value lies in its explanations and its abstentions, not its accuracy.

**Predictions for the test items, revised on development** (28.11.2026, after §8 items 7–11, before the freeze; these are the
ones the test is judged against). Each line says what changed and why; the development numbers are on 193 items and are not
evidence for the test.

Each line is marked **[direction]** or **[threshold]**:
- A direction is judged by its sign only.
- A threshold is not the development rate itself; that would be "predicting the development result". It is the development's
  two-sided 95 % Clopper–Pearson bound (for H1 and STAR, the anchor-clustered bootstrap CI), rounded outward to the next 5 points.
  So it holds if the test rate falls within the range the development sample allows.
- Where the development interval is too wide for a useful threshold, the line is a direction (review by the coordinator,
  28.11.2026).

- **S** (restated on the rerun after change 8, §8 item 15: 193 of 193 right, CP [98.1, 100]):
  - [threshold] S right on ≥ 95 % of the scored items (the CP lower bound 98.1, rounded outward).
  - [direction] wrong 0. Losses only as named states. H2 is the test of this line.
- **H1** [threshold]: unchanged in form. The pooled S − R_f is expected between +15 and +35 points: development +26.4, CI
  [18.5, 34.7], rounded outward. The test has 2 items per anchor and a different mix of anchors, so the development point estimate
  is not carried over.
- **R_f, absence:** **sharpened.**
  - [threshold] exact set on ≤ 40 % of items. First stated ≤ 60 %; development 5 of 27 = 19 %, CP [6.3, 38.1].
  - [direction] more misses list too many guests than too few (development 15 + 5 mixed vs 2).
- **R_f, set (image):** **reversed.** The first prediction (≤ 60 %) failed on development (26 of 26).
  - [threshold] R_f ≥ 85 % on the set type (CP [86.8, 100]).
  - [direction] the per-type difference S − R_f is **not** significant after Holm.
  - Reason: the section views make the image lists short; the filter the type needs is one condition on one column.
- **R_f, counting:** **narrowed.**
  - [threshold] ≥ 95 % right on tables of ≤ 20 rows (development 74 of 74, CP [95.1, 100]).
  - [direction] on tables of > 20 rows R_f is right less often than on tables of ≤ 20 rows, and more of its misses undercount than
    overcount (development 4 of 8, CP [15.7, 84.3], all 4 misses undercount). The first statement's "below 60 %" is dropped: the
    development interval is too wide to keep it as a threshold.
  - [direction] guest and stopped counting do not reach significance after Holm. Container counting is left open: at the
    development rate its simulated power is 0.79 (§8 item 12).
- **R_f, consistency:** **reversed.** The first prediction (over-reporting "disagree" on ≥ 10 % of agreeing pairs) did not occur on
  development (0 such cases).
  - [threshold] ≥ 45 % of R_f's consistency misses are items whose reference is `one_source`, answered `agree` (development 5 of 5,
    CP [47.8, 100]).
  - [direction] more of these misses are German than English (development 5 of 5 German). Hypothesis for the cause: the German
    wording "Stimmen … überein" reads as a yes/no question about agreement. The templates are frozen with the items and are not
    changed.
- **R_f, > 2 hops:** **sharpened.**
  - [direction] R_f is right on no more items than the constant shortcut (development 10 vs 16 of 30).
  - Its wrong answers that give an OS where the reference is empty are counted and named (development 5 of 15: a hop skipped).
- **R_k vs R_f:** **corrected.** The first statement excepted only guest counting.
  - [direction] on the three counting types R_k and R_f do not differ significantly (exact McNemar, unadjusted p ≥ 0.05): each type
    needs only the anchor's own page, and both arms have it (development 27/27, 25/25 and 26/26 for both).
  - [direction] R_k < R_f on absence, set, consistency and > 2 hops (development 0 vs 5, 15 vs 26, 12 vs 23, 0 vs 10).
- **Goal translation** (restated with S, §8 item 15: 193 of 193 right in the first round after change 8):
  - [threshold] pooled goal right ≥ 95 % (CP lower 98.1, rounded outward).
  - [direction] per type × language every cell's rate is reported, and the worst wording is named. The first statement's ≥ 95 %
    per cell is kept only as the first prediction. With 13–15 development items per cell, the cell interval is too wide for a
    threshold.
  - [direction] S and S_unres do not differ significantly (exact McNemar, p ≥ 0.05). On development, change 8 changed no goal
    atom of the 27B (0/0 discordant).
- **Small model (STAR)** (restated on the S_small rerun after change 8, §8 item 16):
  - [threshold] the difference (S_small − R_f_small) − (S − R_f) lies between 0 and +15 points (development +7.3, CI
    [1.6, 13.4], rounded outward).
  - [direction] it is positive: the rules gain at least as much with the 4B as with the 27B.
  - **Superseded (kept here for the record):** the line stated after §8 item 13, before change 8, predicted "the difference has
    a CI lower bound above −10 points", from development +1.6, CI [−5.3, 8.6], with 6 wrong S_small answers. It was marked
    pending and is replaced by the lines above, because change 8 removed the 4B's wrong answers (6 → 0), so the earlier interval
    describes a different system. The coordinator accepted the replacement on 28.11.2026.
  - [direction] R_f_small is below R_f on absence and > 2 hops (development 1 vs 5, 4 vs 10; the readers were not rerun).
  - [threshold] S_small wrong ≤ 5 % of the scored items (development 0 of 193, two-sided CP upper 1.9, rounded outward). Wrong
    answers are reported by cause (§5).
  - **Superseded (kept here for the record):** before change 8 this line predicted "S_small's wrong answers exceed H2's 1 %"
    (development 6 of 193, CP [1.1, 6.6] %). Replaced for the same reason as the STAR line.
  - [direction] S_small's losses are `no_goal` on consistency (development 3 of 193, all English form 1), not wrong entities.

## 7 Validity

- Search rows ≤ 5 % invalid; model calls failing after 3 attempts are invalid (not wrong), ≤ 5 % per arm.
- **Repeat check** (after Atil et al., §2): 40 items, drawn by seed and stratified by type, run 3 more times in fresh processes.
  - Goal atom: identical on ≥ 39 of 40 in every repeat, else the run is invalid.
  - Reader arms: raw-string identity and parsed-answer identity, reported separately; per arm the max–min of right over the 4 runs
    of these 40 items. A reader mismatch does not invalidate the run; it bounds how far a single run's reader score can be trusted.
    If the max–min of R_f exceeds the H1 lower bound, the H1 result is reported as not robust to rerunning.
  - The server build, the parallel slots and whether prefix caching is on are recorded at each run's start (the named causes of
    non-determinism).
- No host, unit or image name in code, prompt or rules (grep test). Unit and image names reach the grammar only from the question
  and the gazetteer.

## 8 Development (before freezing; development items only)

Done (27.11.2026):
1. The parser defects of §3.3 are refused and counted in the fact layer (`scripts/z13_2_kb.py`): table_header_row 12,
   container_state_not_parsed 8, ambiguous_short_name 10 (108 facts of ambiguous hosts set aside).
2. Rules, fetch loop and the Python reference: 26 synthetic tests (`tests/test_z13_2.py`). On the 195 development items the rules
   with the oracle goal equal the reference on **195 of 195**, both with all inventory pages and with the fetch starting from
   nothing. Fetch rounds: 1 (counting, consistency) or 2 (absence, set, > 2 hops); no search hit the 50-page cap; grounding
   ≤ 0.0036 s.
3. Page sizes in tokens measured (development change 3).
4. Items built (§3.4).

5. **Development searches** (14:54–15:09 UTC, release-0.72.0 search, 4 passes): 195 of 195 valid. The search wrote into the copy, as
   the frozen code does: +5 objects, +20 tag rows, +5 rows in each full-text table; sha 57429e05… → 083f823c… → e4f74707….
6. **Arms O and O_min** (oracle goal, no model): 195 of 195 right each.
7. **Arm S, development run 1** (27B, code 68176cb, 15:10–15:19 UTC, by day, probe 0.48–0.55 s): 185 of 195 right; goal right
   185 of 195, all 10 misses in > 2-hop German forms 1 and 2; 5 wrong answers, 3 `no_goal`, 2 `unknown_entity`.
   - Cause, a fault of the pipeline: those forms write "{image}-Container", and the gazetteer match did not allow a hyphen after
     the image. The grammar then lacked the image (no node_os form, or only a shorter, different image), and the model had to
     pick another goal. **Development change 6:** a hyphen may follow a unit or image (code ecee8d0, test added).
   - It shows what H2 is about: a wrong goal atom gives a confident wrong answer. The rules cannot catch a goal about the wrong
     entity; only the translation can.
8. **Arm S, development run 2** (code ecee8d0, 15:19–15:28 UTC): **195 of 195 right**; goal right in the first round 195 of 195;
   0 repairs; latency median 1.89 s, p95 3.75 s, max 8.68 s; fetch rounds 0 (82), 1 (82), 2 (31).
9. **Repeat pilot:** 40 development items (6 per type by seed, 4 with_image) translated again in a fresh process: 0 of 40 goal
   atoms and 0 of 40 raw replies differ.

10. **Reader arms R_f and R_k** (27B, code 262b60d, 17:31–19:31 UTC in the coordinator's window; `run_dev_reader.log`). The guard
    paused twice for 300 s (18:31 a probe timeout; 18:49 a probe timeout), otherwise probes answered in 0.5–49 s. All 2 × 195 rows
    valid. Scored on the **193** items after change 7 (`z13_2_score.py`, `dev_score.json`):

    | arm | right | wrong | abstain | truncated | latency median / p95 / max | prompt tokens median / max |
    |---|---|---|---|---|---|---|
    | S | 193 | 0 | 0 | – | 1.89 / 3.75 / 8.68 s (run 2) | – |
    | O | 193 | 0 | 0 | – | – | – |
    | R_f | 142 | 46 | 5 | 2 | 8.3 / 72.9 / 192.7 s | 1,362 / 15,190 |
    | R_k | 105 | 47 | 41 | 1 | 6.2 / 36.0 / 61.4 s | 1,627 / 15,113 |

    - **H1 on development:** S − R_f = **+26.4 points** (193 paired, 158 anchor clusters), 95 % CI [18.5, 34.7]; S only right on
      51 items, R_f only right on 0; McNemar p < 1e-15. **H2:** 0 wrong of 193, Clopper–Pearson upper 1.54 %. **H3:** 0
      unexplained.
    - **Per type (S − R_f, points; Holm over the six non-consistency types):** absence +81.5 (S 27/27, R_f 5/27; Holm p 3e-6);
      > 2 hops +66.7 (30/30 vs 10/30; Holm p 1e-5); consistency +17.9 (28/28 vs 23/28; descriptive); container counting +10.0
      (30 vs 27); guest counting +3.8 (26 vs 25); stopped counting 0 (26 vs 26); set 0 (26 vs 26).
    - **R_f, counting:** right on all 74 counting items with ≤ 20 rows, on 4 of the 8 with > 20 rows; all 4 misses undercount
      (32 for 34, 35 for 38, 3 for 29 containers; 17 for 21 guests). As predicted in direction (Ball et al.), on a small base.
    - **R_f, absence:** exact set on 5 of 27. Of the 22 misses, 15 list too many guests, 2 too few, 5 both. In 11 misses all extra
      guests are ones the pages cannot decide (no page, or no unit list), which the form asked to put under `not_checkable`; in the
      others the reader names guests whose own page lists the unit (checked: the unit is in the reader's view of that page).
      Prediction "≤ 60 %" held (19 %), mostly from wrongly included members as predicted (QUEST).
    - **R_f, set (image):** 26 of 26. Prediction "≤ 60 %" **failed** on development: with the section views the image lists are
      short and the reader filters them without error.
    - **R_f, consistency:** 23 of 28. All 5 misses are German items whose reference is `one_source` (only a table names a node; the
      guest has no page), answered `agree`. English one-source items: none wrong. The prediction (over-reporting "disagree") did
      **not** occur; the error went the other way. Hypothesis: the German wording "Stimmen … überein" invites "yes, they agree"
      against the English definition in the answer form.
    - **R_f, > 2 hops:** 10 of 30, **below the constant shortcut (16 of 30)**. 15 wrong, 4 replies that meant "unknown" but were
      not valid JSON (`{"answer": ["unknown", "reason": …`, also after the repair turn; scored `no_answer`, an abstention), 1
      `unknown`. Five wrong answers give an OS where the reference is the empty set (the image's hosts name no node); the reader
      gave the hosts' own OS, a hop skipped. 2 items truncated (both > 2 hops).
    - **R_k vs R_f:** −19.2 points [−25.5, −12.9]; R_k right where R_f is wrong on 0 items. R_k answers `unknown` on 29 of 30 > 2-hop
      items and is wrong on all 27 absence items: without the fetched pages the reader lacks the guests' pages.
    - **O − S:** 0. **Repeat (goal):** 0 of 40 mismatches.
11. **Development change 7** (§3.4): two consistency items on nodes left out; the numbers above are on 193 items.
12. **Test size check** (28.11.2026, `scripts/z13_2_size_check.py` → `size_check2.json` on the analysis host; the cluster draw was added
    on the coordinator's review). Inputs:
    - the frozen test structure: 490 items, 216 anchor clusters; only type and anchor read, no reference;
    - per type, the development rate of "S right, R_f wrong".
    The simulation draws 300 data sets per scenario and runs H1's bootstrap (1,000 resamples each) and the per-type exact McNemar
    with Holm. Two draws bound the effect of correlation within an anchor (2 items per anchor, en + de; absence and set anchors are
    nodes with up to 6 items):
    - **items**: every item drawn independently, no correlation (upper bound on power);
    - **clusters**: one draw per anchor, given to all its items, perfect correlation (lower bound).

    | scenario (rate × development) | expected S − R_f | H1 power items / clusters | per-type Holm power, items / clusters |
    |---|---|---|---|
    | 1.0 | 27.1 points | 1.00 / 1.00 | absence 1.00 / 1.00, > 2 hops 1.00 / 1.00, containers 0.79 / 0.76, guests 0.01 / 0.02, stopped and set 0 / 0 |
    | 0.5 | 13.6 points | 1.00 / 1.00 | absence 1.00 / 0.93, > 2 hops 1.00 / 1.00, containers 0.13 / 0.25, others 0 / 0 |
    | 0.25 | 6.8 points | 1.00 / 1.00 | absence 0.73 / 0.48, > 2 hops 1.00 / 0.98, containers 0.00 / 0.04, others 0 / 0 |

    Limit of the check: it assumes S is never wrong and R_f never right where S is wrong (both true on development).
    **Conclusion: 490 test items suffice for H1 under both draws, down to a quarter of the development effect, and for the absence
    and > 2-hop tests down to half of it.** Guest counting, stopped counting and set cannot show a difference at the development
    rates. Their per-type results will be reported as such, not as evidence of no difference.
13. **Small-model arms S_small and R_f_small** (Qwen3.5-4B Q8_0, code 8124b3f; 8 GB GPU in the coordinator's slot, 28.11.2026:
    S_small 09:00:08–09:02:35, R_f_small 09:02:36–09:13:26 UTC; the vision server was restored and probed "ok" at 09:13:46;
    `run_dev_small.log`, `dev_score_small.json`). 193 rows each; R_f_small has 1 invalid row (HTTP 400 on a short consistency prompt
    of 965 page tokens, after the call's own retries; cause not determined because the container is gone; 0.5 %, within §7's 5 %).

    | arm | right | wrong | abstain | invalid | latency median / p95 / max | truncated |
    |---|---|---|---|---|---|---|
    | S_small | 179 | 6 | 8 | 0 | 0.51 / 0.82 / 1.09 s | – |
    | R_f_small | 124 | 63 | 5 | 1 | 0.9 / 4.6 / 20.7 s | 2 |

    - **STAR** (192 paired items, 157 clusters): gain of the rules with the 4B = S_small − R_f_small = **+28.1 points**
      (CI [18.4, 37.7]); with the 27B on the same items +26.6; difference **+1.6 points, CI [−5.3, 8.6]**. On development, the
      rules' advantage over reading does not shrink when the model is 7 times smaller.
    - **Per type, S_small vs R_f_small:** absence 27 vs 1; > 2 hops 30 vs 4 (R_f_small: 22 wrong, 4 malformed "unknown"); set
      26 vs 25; consistency 21 vs 21 (paired); container counting 26 vs 24; guest counting 23 vs 25; stopped counting 25 vs 24.
    - **By cause** (`by_cause`; every row in one cell): S_small right/goal right 179, wrong/wrong entity 6, abstain/wrong entity 4,
      abstain/goal none 4; S (27B, run 2) right/goal right 193.
    - **The small model's goal translation is the weak point:** 179 of 193 goal atoms right (27B: 193). All 14 misses are in the
      entity types, none in absence, set or > 2 hops.
      - 10 misses pick a wrong name from the grammar's name list. 4 of them reach a non-node and end as the named state
        `unknown_entity`; **6 give a confident wrong answer** (2 consistency, 3 container counting, 1 guest counting).
      - 4 are `goal(none)` on English consistency forms 1 and 2, a named state.
    - **H2 would fail for the small model:** 6 wrong of 193 (3.1 %), Clopper–Pearson upper 6.0 %. This is the risk named in
      item 7: the rules cannot catch a goal about the wrong entity. The H2 of this prereg is stated for S (27B) only; for S_small it
      is reported, not tested.
    - In all 10 wrong-name misses the chosen name does not occur in the question and the wanted name does (checked on these
      development items, whole-word match). This led to development change 8 (item 14).
14. **Development change 8** (user decision "Ja, umsetzen (Empfohlen)", relayed by the coordinator, 28.11.2026; §4 step 4):
    - What changed: when at least one listed name occurs in the question as a whole word, the grammar's entity alternatives are
      only the names that occur in it (`in_question`, `names_for` in `scripts/z13_2_goal.py`). Otherwise the whole list stays.
      Test: `test_entity_names_restricted_to_the_question`.
    - Checked on all 163 development items with an entity argument, before any rerun:
      - the wanted name stays in the list on 163 of 163;
      - the list is restricted on 163 of 163;
      - it then holds 1 name on 156 items, 2 on 6 and 3 on 1.
    - What it costs: for the entity types, the choice of the entity now comes mostly from a string match on the question, not
      from the model. It applies in the same way to both arms that translate (S, S_small). The readers get the same question
      text, so the comparison stays paired on equal input. It is named here because it makes S's translation step easier than it
      was in run 2.
    - Measured, not only named (coordinator's review): arm S_unres (§5) runs the 27B with the grammar before the change on the
      test items, goal translation and rules only (490 short calls, no reader). On development, S_unres is S run 2 (code
      ecee8d0, before the change): 193 of 193 goal atoms right. So for the 27B the string match is expected to add nothing there;
      for the 4B it removed the cause of all 6 wrong answers. Both held on the reruns: S 0/0 discordant with S_unres (item 15),
      S_small wrong 6 → 0 (item 16).
    - Reruns needed before the freeze:
      - arm S with the 27B on the 193 development items (short prompts, in a slot the coordinator gives);
      - arm S_small on the 8 GB GPU (about 15 minutes, after the slot holder's pilot).
      Items 8, 9 and 13 report the runs before the change; the reruns are added as items 15 and 16.
15. **Arm S rerun after change 8** (27B, code 721f442, 28.11.2026 12:13:54–12:27:26 UTC in the coordinator's weekend slot; 1 in
    flight, probe 0.32–1.68 s; `run_dev_goal3.log`, `dev_s3.jsonl` sha256 885c751c…2dd9). 193 rows, all valid.
    - Goal right 193 of 193, all in the first round. Right 193, wrong 0, abstain 0.
    - Scored with `dev_score_final.json` (sha256 89676215…7342):
      - H1 +26.42 points, CI [18.52, 34.69], discordant 51/0;
      - H2 0 of 193, one-sided CP upper 1.54 %;
      - H3 0 unexplained;
      - Holm per type: absence p 3·10⁻⁶ and > 2 hops 1·10⁻⁵; the four others 1.0.
    - Against S_unres (run 2, the grammar before the change): 0/0 discordant on 193 paired items. Change 8 changed nothing for the
      27B on development.
16. **Arm S_small rerun after change 8** (4B, code faf72a3, 28.11.2026 11:39:04–11:41:24 UTC on the 8 GB GPU in the coordinator's
    slot; the vision server was restored and probed "ok" at 11:41:38; `run_dev_small3b.log`, `dev_s_small3.jsonl` sha256
    7fea36d5…5d0a).
    - A first start at 11:38:37 was refused by the load guard because the window began at 11:39: 0 rows, no model call.
    - 193 rows: right 190, wrong 0, abstain 3. By cause: right/goal right 190, abstain/goal none 3 (consistency, English form 1).
      Before the change: 179 / 6 / 8.
    - small_H1 (S_small − R_f_small) +33.85 points, CI [25.14, 42.70].
    - **STAR** (192 paired items; ids_sha256 5ef5f6c8…d327; 1 item left out, R_f_small's invalid row): gain with the 4B +33.85,
      with the 27B +26.56, difference **+7.3 points, CI [1.55, 13.40]**. On development, the rules gain more with the smaller
      model, once its wrong entity choices are removed.
    - What this does and does not show: the 4B's gain comes with change 8's string match on template questions with verbatim
      names (§10). Z13-2P tests the same arms on paraphrased questions.

To do: the final diff to the coordinator; freeze.

Done 28.11: revised predictions and the STAR prediction (§6), test size check (item 12), small-model arms (item 13), change 8
(item 14), the reruns after change 8 (items 15, 16) and the §6 lines restated on them.

## 9 Resources and data handling

- **27B model server** (user decision "Auch nachts/am Wochenende", relayed 27.11.2026): 1 request in flight, a production probe
  < 60 s before each batch of 25, prompts ≤ 16k tokens. Short prompts (goal translation) by day on working days; long prompts
  (readers) only at night or on the weekend, in a slot the coordinator confirms, within the total caps (night ≤ 2 in flight in
  total; weekend ≤ 4). `scripts/z13_2_llm.py` enforces it: long prompts run only inside the `--window` given per run. Estimate
  (hypothesis): about 490 × (S goal + S_unres goal + 2 reader arms) + repairs + 360 repeat calls + development ≈ 3,000–4,000
  calls; S_unres adds 490 short calls (by day on a working day, or in a weekend window the coordinator gives).
- **Small model:** on the internal 8 GB GPU, booked through the coordinator (estimate: setup 20 min, development 0.5 h, test 1.5 h);
  never in the GPU owner's night booking.
- **Analysis host:** one light process (MemoryMax 8G, OMP 4); clingo on CPU.
- **Copy:** one production copy (user approval, 27.11.2026), sha256 57429e05… as made. Its inventory facts are byte-identical to
  the 22.11 and 27.11 (morning) copies (`kb.lp` 0dd7f508…, extracted mode=ro 14:44:51 UTC). The search writes session rows into it
  (as in Z13-1: an operational note; sha and row counts before and after are recorded). It is deleted after the Z13-2 scoring, with
  a KEEP sha file.
- Items, pages, answers and the copy stay on the analysis host; the repository holds code, this prereg and aggregate counts only.

## 10 Named limits and open decisions

**Limits:**
- Facts and references come from one parser (circularity, as Z13-1). The reader reads the pages that parser read, so a parser
  error becomes a reference error that only the reader could notice. Consistency references are cross-checked (§3.4).
- One store, one model, one snapshot of a store whose inventory pages did not change between 22.11 and 27.11.
- Small universes: 20 absence nodes and 52 counting nodes. Several items share an anchor; the bootstrap is by anchor.
- Consistency has 12 positive cases in the whole store: descriptive only.
- The fetch's `mention(T)` searches the inventory pages' text exactly. It is a retrieval step without a model, and much stronger
  than ranking; S's advantage over R_k is partly this fetch, which is why the primary comparison is against R_f.
- The page views (development change 3) are a selection the rules' vocabulary suggests: they help the reader, and they are named.
- Since development change 8, the rule path takes the entity mostly from a string match on the question. Its translation step is
  then easier than an open entity choice, for both model sizes; the readers get the same question text.
- **Template questions with verbatim names; goal translation from free wording is untested** (user decision 28.11.2026, after a
  post-hoc, descriptive literalness audit of the development items; the test items were not read). Every question comes from 42
  frozen sentences (7 types × 2 languages × 3 forms, `scripts/z13_2_templates.json`), and the generator fills the names in
  verbatim. On development, 246 of 246 goal constants occur in the question as whole words, and the argument order is right in
  every two-argument item. Only the predicate is a choice: its words occur in the question for 0 to 100 % of them (a 50-item
  sample: share of the gold atom's tokens found 0.33–1.0, mean 0.63). The translating arms sit at the ceiling (27B S before
  change 8: goal right 195 of 195; Z13-1: 826 of 826 and 844 of 844). The readers' accuracy follows the question type, not this
  share. So H1 compares rules over extracted facts with reading pages, under template questions; it does not measure turning a
  free or paraphrased question into a goal. The same holds for STAR. The audit's script and output are on the analysis host
  (`literal_audit.py` sha256 9931b2aa…08e9, `literal_audit.json` 76ba626b…5c2f, seed "literal-audit-2026-11-28"; recounted by the
  coordinator byte for byte). A separate arm with paraphrased questions follows with its own prereg (below).
- Every development finding is on 193 items with one item per anchor; the revised predictions (§6) take their direction from
  them, not their size.

**Decided** (user, relayed 27.11.2026): a new copy for development; a small-model arm; runs also at night and on the weekend.
(User, relayed 28.11.2026): development change 8, "Ja, umsetzen (Empfohlen)". (User, relayed 28.11.2026): "Grenze benennen +
später Paraphrase-Arm (Empfohlen)": the limit above, and later a separate arm with paraphrased questions. That arm is a new data
source with its own prereg, comes back to the user before anything runs, and is not part of this prereg's hypotheses.

**Open before the freeze:** the coordinator's check of the final diff. The reruns of S and S_small after change 8 are done (§8
items 15, 16), and the §6 lines that depended on them are restated.
