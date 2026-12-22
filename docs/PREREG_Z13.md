# PREREG Z13 — the model reads the question, clingo reasons over the candidates' facts (goal Z13)

**Status: FROZEN 27.11.2026** (coordinator review 26.11.2026: OK to freeze). Frozen by `docs/PREREG_Z13.sha256` (sha256 of this
file), after the development round of §8 and before any test question is searched or translated. No test data has been used.
Any later change is a named deviation in the results, never an edit of this file.

## 1 What is decided

Goal Z13 (user decision 26.11.2026): can the VI answer two-host questions by letting a model do only one thing, turning the
question into a goal atom over a fixed vocabulary, while the facts come mechanically from the retrieved candidates and clingo
derives the answer with a justification? Every outcome is a named state: answered, contradiction, unknown (a named fact is
missing), or no goal. Nothing is guessed.

The decision follows the goal row: Z13 must be **at least not worse than the Z6 anchor**, paired by question on the same copy. If
H1 and H2 (§6) hold, the path becomes a candidate for a VI answer mode, with the user deciding. Otherwise Z13 stops as
registered or is redesigned under a new prereg.

**User decision (26.11.2026, relayed by the coordinator):** "ja, das wird so gemacht" ("ich meinte z13"). It approves the plan:
- port to clingo on development, reproducing the feasibility table;
- prompt and grammar;
- Z4/U4 on development by day;
- the draft to the coordinator, then the freeze;
- only after that, a request for one production copy through the coordinator.

**The limitation, stated plainly (coordinator review, 26.11.2026).** After retrieval, a Z6 question is a single-hop lookup: the
VM's node and the node's value sit in one or two parsed table rows. Ranking alone already decides it. With the goal given (oracle),
the four retrieved candidates answer exactly the questions whose two gold pages are both among them (development: 699 = both@4 699
of 826, §8). So Z13-1 **cannot show where a solver adds value**. It can only show that:
- the translation step costs nothing (H1);
- the solver path guesses nothing (H2);
- every abstention is explained (H3).

Question types where ranking alone fails and rules matter (absence, counting, consistency, more than two hops) are the subject of a
separate idea, `docs/IDEA_Z13_2.md`. That is not part of this prereg.

## 2 Sources read before this draft (full text; numbers checked against the text)

- **STAR** (Rajasekharan et al., ICLP 2023, arXiv 2302.03780).
  - Division of labour: the LLM extracts predicates; s(CASP) reasons and gives justification trees.
  - QuaRel test results (Table 1): Curie-Direct 63.5 → Curie-STAR 85.2; Davinci 90.5 → 90.5. On Dev, Davinci-STAR is below
    Direct (90.6 vs 93.1).
  - Single runs, split sizes not given, no test or CI. The "smaller models gain more" claim rests on two models.
  - Failure named but not counted: predicates outside the domain ("smoke" instead of "heat").
  - The algebra context was grown by inspecting errors on the problem set (L355–358).
  - We take from it: a fixed vocabulary, enforced here by a grammar instead of examples; and counting out-of-vocabulary output as
    its own class.
- **Ishay & Lee, "LLMs as ASP Programmers"** (arXiv 2604.27960).
  - The LLM writes the whole program, with a self-correction loop of ≤ 10 rounds over clingo output.
  - Table 3, overall: 54.6 → 78.0.
  - Revision lowered Credulous accuracy for 3 of 5 models (Pro 97.5 → 93.8; V3 71.0 → 55.3).
  - Incorrect self-accept rates: 5.1–37.3 % (Table 4).
  - Unsat gives "minimal solver feedback".
  - No per-round numbers, no significance tests.
  - We take from it: the repair loop is capped, scored per round, and counts repairs that turn a right goal wrong.
  - Our vocabulary is fixed; theirs is free.
- **CLMASP** (Lin et al., IJCAI 2025, doi 10.24963/ijcai.2025/509).
  - The LLM gives a skeleton plan; embedding substitution (SGR) maps invalid terms to the nearest valid one; ASP completes the
    plan.
  - Executability rises to 81–90 %, but goal recall is ≤ 42 %. Executable is not the same as correct.
  - The ± in its tables is undefined.
  - We take from it: **no silent nearest-term substitution**. An unknown term is refused, never mapped.
- **xclingo** (Cabalar, Fandinno, Muñiz, ICLP 2020 TC, arXiv 2009.10242).
  - Explanations are derivation trees of positive rules: "a negative literal not p is never used in derivations" (L368).
  - Minimality is not guaranteed.
  - No choice rules or minimisation; aggregates are not mentioned.
  - The number of explanations can be exponential.
  - We take its principle, not the 2020 prototype: our answer rules are positive and stratified, and the justification is the set
    of supporting objects carried in the answer atom.
- **Grammar-constrained decoding** (Geng et al., arXiv 2305.13971).
  - An input-dependent grammar over the candidate set beats unconstrained and global-catalogue grammars for entity
    disambiguation (LLaMA-33B avg 54.1 / 68.2 / 80.3, Table 2).
  - "Grammars should be as restrictive as possible" (L534).
  - Failure mode: an empty or short alternative can win by likelihood (L469).
  - Candidate recall is not reported; empty candidate sets are filtered out.
- **Tam et al., "Let Me Speak Freely?"** (arXiv 2408.02442).
  - Format restriction hurts reasoning tasks but helps classification-like tasks (L273–275).
  - Our model output is a short atom with no reasoning field, so it is classification-like. An unconstrained arm still measures
    the grammar's effect here.
- **Grounding** (Semmelrock & Friedrich, arXiv 2601.03850; Diminution, arXiv 2508.08633; Taupe et al., arXiv 1903.12510).
  - The blow-up comes from guessing over cross products: even negation loops or choice rules, plus constraints with many
    variables. Ground-and-solve reaches ≈ 400 things in 1 h (2601.03850 L212).
  - None of the three measures stratified Datalog-like programs, so "grounding is cheap here" is a **hypothesis**. We log clingo
    statistics per question.
  - Diminution Prop. 2 (positive programs: any constant subset is safe) and Prop. 3 (with `not`, a restricted program derives atoms
    that are in no full answer set) give the semantics of our candidate restriction:
    - a derived answer is sound for the full store when the candidate facts are true (positive rules);
    - "unknown" and the absence of a contradiction are **relative to the candidates** and are reported that way.
- Coordinator research note (VI insight:3ec177d8): ASP fits reasoning over a small selected fact set, not retrieval over the
  whole store.

## 3 Data and split (fixed before any rule or prompt is written)

- **Development:** `z6_dev.jsonl` (828 questions, 138 VMs), sha256 3229c0b6…837a.
  - Its searches already exist: `gate_z6.jsonl` (gate run 25.11.2026, frozen anchor code 13e5f92, HOPS 1, AT 1; 826 valid).
  - They ran on the 22.11 production snapshot, whose inventory facts are `kb.lp` sha256 0dd7f508….
  - **Development needs no new production copy.** Rules, vocabulary, prompt and grammar are built on these files only.
- **Test:**
  - **Decided (coordinator, 26.11.2026):** `z6_test.jsonl` (846 questions, 141 VMs), sha256 88cbd911….
    - VM-disjoint from development. It was never used for any rule, prompt or vocabulary design.
    - It was scored before for retrieval only (PREREG_Z6; sleep ablation, anchor both@4 82.0 % on the 26.11 copy).
  - The planned Z6b test set (visible pages only) is not frozen, so it is not waited for. It may become a later replication.
- **Test copy:** one fresh production copy (user approval needed), searched with the release-0.72.0 anchor code. It is deleted after
  the analysis; a KEEP sha file lists what remains.
- **Named overlap:** 16 of the 20 test nodes also occur in development (the split is by VM). The rules are generic over the
  vocabulary, so no node-specific rule may be written. A code check is to be added: no host name occurs in the rules or the prompt.

## 4 Pipeline (one question at a time)

1. **Candidates.**
   - Run `vi_recall` hybrid as agents call it (reinforce=false, reranker on, anchor HOPS 1, AT 1).
   - The candidate list is the placed list `anchor.place(ranked, plan)`.
   - Two cuts: **K = 4** (the pages a reader of the shown top 4 gets; primary) and **K = all** placed ids (dev: 30–32 objects).
     The cap is far below the "few hundred" bound.
2. **Facts (mechanical, no model).** For every candidate object:
   - **Inventory pages** (hashtag `label:kb-inventar`, title `[KB] <host>`) are parsed by the fixed vi-facts `kb_pages` rules over
     the whole copy. Their output (`kb.lp` form) is indexed by page object in `scripts/z13_solve.py` (`Kb`). A question gets the
     facts of its candidate pages only.
   - **Fixed vocabulary** (`scripts/z13_rules.lp`):
     - `page(O,H)` — object O is H's inventory page; `short(H,S)` — S is H's first label;
     - `attr(H,K,V,O)` with K ∈ {os, gateway, type, pve_role, pve_host, it_site};
     - `ip(H,V,O)`;
     - `guest(N,G,O)` — the guest table row of node N.
   - **Change on development, before freezing:** hashtags and edges (`tagged/3`, `link/2`) were dropped from the vocabulary. They
     carry no answer value in this question family and no rule uses them (parsimony).
   - **Refusals:** anything the parser does not parse is refused and counted with a reason (`ip_not_parsed`, `unit_not_parsed`,
     `page_without_host_title`). A `kb` key outside the vocabulary is counted as `kb_key_<key>` (dev: 0). Nothing is guessed.
3. **Goal (the model's only job).**
   - Model: the shared 27B model server (qwen3.8-27b, llama.cpp; GBNF accepted, probe 26.11.2026 14:27 UTC: synthetic question → correct atom in
     1.4 s; a forced grammar was obeyed). Temperature 0, thinking off, no token cap.
   - **Prompt** (`SYSTEM` in `scripts/z13_goal.py`): the vocabulary with one line per relation, the two target forms, the entity
     list ("Names: …") and the question. It contains no page text and no host name. Fixed on development.
   - **Entity list, one per question:** first the words of the question that name a machine, then the short names of all placed
     candidates' page hosts and guest-table rows. A word names a machine if it is host-like (a digit AND a letter, the anchor's
     short-key rule) or occurs in the store's **gazetteer**. The gazetteer is every short name of an inventory page host or
     guest-table row in the whole copy: mechanical, no model.
     - Development change 1: the gazetteer was added because VM names without a digit could not be listed.
     - Development change 2: with no names at all, the grammar allows only `goal(none)`. An empty name made the model loop on
       `host_of("")`.
     - The question's own names are included so that a missing candidate leads to "unknown" from the solver, not to a grammar
       that forces a different name.
     - **One translation per question** serves both cuts: Z4 and Zall differ only in their facts. This is a change on development
       (the draft had one translation per cut); it halves the calls and makes the cut comparison cleaner.
   - **Grammar, built per question** (input-dependent, after Geng et al.):
     - `goal(Rel,Target).` with Rel ∈ {os, gateway, ip, type, pve_role, pve_host, it_site};
     - Target ∈ {"E", `host_of("E")`}, with E from the entity list;
     - or `goal(none).` for "cannot be asked in this vocabulary".
   - **Parsing, the same in both arms** (development change 3): whitespace outside quoted names is dropped and a missing final
     period is added before the atom is matched. Anything else that is not exactly one atom is a parse error. Dev run 1 had the
     strict form: the model, without a grammar, wrote `goal(os,host_of("…"))` without the period in all 826 questions, so U4 measured
     the regex, not the model. Per round, `format_exact` records whether the raw reply was already the exact atom; it is reported.
   - **Repair** (≤ 2 extra rounds) on a reply that does not parse, a relation outside the vocabulary (both only possible in U4), or
     a **type error** the solver reports against the K = 4 facts:
     - `host_of_a_node`: `host_of(E)` where E is a Proxmox node and no candidate records a host for it;
     - `entity_without_facts`: E has no page and no guest row among the candidates **and is not in the store's gazetteer**
       (development change 4). A name the store knows but no candidate holds is candidate-relative: the solver says `unknown`, and
       it is not repaired. In dev run 1 the candidate-only check sent 15 right goals into repair rounds that could not help; 2 of
       them changed a right short name into the full name.
     - The feedback names the error class only. It never includes the reference or a page text.
     - "unknown" is not an error and is never repaired.
     - Scored per round (`goal_right_first` and `goal_right`), including repairs that change a right goal into a wrong one.
     - A reply still in error after the last round counts as `no_goal`.
4. **Solver.**
   - clingo 5.8.x, Python API, on the analysis host (one slot, MemoryMax 8G, OMP 4).
   - The rules (`scripts/z13_rules.lp`) are stratified. Answer rules are positive; `why(V, O_link, O_value)` carries the
     supporting objects (O_link = `none` for a one-hop goal). More than one answer set, or not exactly one state, makes the row
     `invalid`.
   - **Named states, mutually exclusive:**
     - `answered` — one host and one value set;
     - `contradiction` — two different hosts for E among the candidates (guest page vs node table), or two values of a functional
       key;
     - `unknown_host` (`missing(host_of(E))`), `unknown_attr` (`missing(attr(N,K))`), `unknown_entity`;
     - `no_goal`.
   - The justification for `answered`: the link object (the guest's page with its "Proxmox-Host" field, or the node's page with
     its guest table) and the object stating the value. Negation never appears in a justification. "unknown" names the missing
     fact.
   - Every call logs grounding and solving time and the rule count (clingo Python API statistics).
5. **Verbalisation.**
   - A template in the question's language, filled only from solver atoms.
   - A mechanical check: every value in the sentence occurs in the answer set. The sentence itself is not scored.

## 5 Reference answer and scoring

- **Reference:** the same rules applied to **all** inventory pages of the same copy, with the question record's node.
- **Excluded as "reference drift"** (counted and reported, not scored): a question whose node no longer has a page; whose VM's
  recorded host on the copy differs from the record; or whose node has no value for the relation.
- **Right:**
  - os and gateway: exact string, after whitespace normalisation;
  - ip: set equality of IPv4 addresses.
- **Wrong:** answered with any other value.
- **Abstain:** contradiction, unknown, or no_goal (each reported).
- **Goal right:** the atom equals `goal(R, host_of(VM))` built from the record. E counts as right as a full name or as the unique
  short name. This is scored separately from the answer.
- **Circularity (named):** facts and reference come from the same parser, so answer-right measures retrieval + goal translation +
  solver, **not reading**. The parser was checked against NetBox in vi-facts BLOCK2B: VM → node 240/242, primary IP among the
  page's addresses 416/420. Those checks were not repeated on the test copy.
- **What answer-right can and cannot show:** each question is a single-hop lookup after retrieval (§1). A right answer shows that
  the chain retrieval → goal → rules works. It does not show that rules beat ranking: on these questions they cannot, because the
  oracle-goal ceiling at K = 4 equals both@4.

## 6 Arms and hypotheses (unit = question; all arms on the same copy, paired)

**Arms:**

| arm | candidates | goal | role |
|---|---|---|---|
| A | anchor top 4 | — | today's retrieval: both gold pages in the top 4 (both@4) |
| Z4 | top 4 | model + grammar + repair | **primary** |
| Zall | all placed | model + grammar + repair | does more context help |
| O4 / Oall | top 4 / all placed | oracle goal from the record | translation loss |
| U4 | top 4 | model, no grammar, parse check | grammar effect (Tam / Geng) |
| F | all inventory pages | oracle goal | full-store ceiling; counts contradictions in the store |

**Hypotheses** (α 0.05):

- **H1 (primary, non-inferiority, goal row):**
  - Measure: answer-right(Z4) − both@4(A), paired by question.
  - Test: the lower bound of the 95 % VM-clustered bootstrap CI > −2.0 points (10,000 resamples, seed "z13-2026").
  - Reported with: the exact McNemar counts, Z4 right with A miss, and the reverse.
- **H2 (nothing guessed):**
  - Criterion: wrong answers in Z4 ≤ 1 % of scored questions, and the one-sided 95 % Clopper–Pearson upper bound ≤ 2 %.
- **H3 (every abstention explained):**
  - Criterion: 100 % of non-answers carry a named state, and "unknown" names its missing fact (mechanical check).

**Descriptive:**
- goal right per relation × language and per repair round;
- U4 vs Z4 goal right (exact McNemar);
- Z4 vs Zall;
- O4 − Z4 (translation loss) and F − Oall (retrieval loss);
- contradictions, with their source objects;
- clingo statistics and model latency per question.

**Predictions** (stated now, from development without a model; §8):
- O4 equals both@4 exactly on development, so Z4 ≈ both@4 × goal accuracy.
- Goal accuracy ≥ 98 % on the 6 template sentences (hypothesis).
- 0 wrong answers in all oracle arms.
- Zall +1 to +2 points over Z4.
- **H1 then holds; H2 and H3 hold.** If goal accuracy is < ~97 %, H1 fails, and that is the finding: the translation step is the
  bottleneck.
- Added after the dev runs (§8), before freezing: goal accuracy on test ≥ 99 % in Z4 (dev 826/826); Z4 = O4 on every question
  where the goal is right; U4 final goal accuracy within 1 point of Z4, with ≥ 95 % of raw U4 replies needing normalisation.

## 7 Validity

- Search rows: ≤ 5 % invalid after 4 passes (meaning search or reranker unavailable).
- Model calls: a call that fails after 3 attempts is counted invalid (not wrong); ≤ 5 % allowed.
- A repeat check: 20 questions translated again in a fresh process must give the identical atom (temperature 0). A mismatch is
  reported; above 1 of 20, the run is invalid.
- No host name in code, prompt or rules (grep test).

## 8 Development (dev data only; before freezing)

Done (26.11.2026, before this draft):
- **Feasibility without a model** (Python set logic standing in for the rules, oracle goal, `gate_z6.jsonl` + `kb.lp` 0dd7f508;
  826 valid dev questions).
  - Script: `scripts/z13_feasibility.py` (tests: `tests/test_z13_feasibility.py`).
  - Output: `research/z13/feasibility_dev.json`, counts and input hashes only. Inputs: questions 3229c0b6…, searches
    9ac2b1bc…, kb 0dd7f508….
  - Rerun 26.11.2026 14:31:42 UTC, identical to the first count. All unknowns are `unknown_host`: the node is not among the
    candidates.

  | cut | right | wrong | contradiction | unknown | both gold pages in cut |
  |---|---|---|---|---|---|
  | K = 4 | 699 | 0 | 0 | 127 | 699 |
  | K = 10 | 709 | 0 | 2 | 115 | 711 |
  | K = all (30–32 placed) | 712 | 0 | 2 | 112 | 714 |

- The GBNF probe (§4.3) on synthetic text.
- **clingo port** (`scripts/z13_rules.lp`, `scripts/z13_solve.py oracle`, oracle goal): reproduces the table above exactly at all
  three cuts (26.11.2026, again after development change 4). Grounding ≤ 0.0019 s, ≤ 307 facts, ≤ 498 ground rules per question.
- **Prompt and grammar fixed** (§4.3); development changes 1–4 are named there.

**Dev run 1** (code 97bc110, 26.11.2026 14:38–15:43 UTC, 27B server build b1-81ff0ca, guard on, 826 questions per arm;
aggregate: `research/z13/dev_score_run1.json`). It found two faults of the pipeline, not of the model:
- U4: 826/826 parse errors. The model wrote the right atom without the final period; the strict parser refused it (→ change 3).
- Z4: first-round goal right 826/826, but 17 repairs: 15 right goals whose VM was not among the K = 4 candidates were sent into
  repair by `entity_without_facts` and ended as `no_goal`; 2 repairs replaced a right short name with the full name, which one
  guest table lists in full, and were then answered right. That is why run 1 has Z4 = 701 > O4 = 699: the oracle goal uses the
  short name only. Not a better translation (→ change 4).
- Repeat check (20 questions, fresh process): 0 mismatches.

**Dev run 2** (code 909ab02, 26.11.2026 15:45:33–16:33:21 UTC, same server build, guard on; row files on the analysis host:
Z 223ae500…, U 5efbd7fc…, repeat 213aacf5…; aggregate: `research/z13/dev_score_run2.json`):

| arm | goal right, first round | goal right, final | repaired | raw reply already the exact atom | invalid |
|---|---|---|---|---|---|
| Z4 (grammar) | 826 / 826 | 826 / 826 | 0 | 826 / 826 | 0 |
| U4 (no grammar) | 824 / 826 | 826 / 826 | 2 (arguments swapped, fixed in 1 round) | 0 / 826 (no final period) | 0 |

- Goal right is 100 % in every relation × language cell (gateway/os/ip × de/en, 136–138 each).
- Answers equal the oracle exactly: K = 4 right 699, `unknown_host` 127; K = all right 712, `unknown_host` 112, contradiction 2;
  wrong 0 in both arms.
- H1 on dev: Z4 699 vs both@4 699, McNemar 0/0, CI [0.00, 0.00] points. H2: 0/826 wrong, CP upper 0.36 %. H3: 0 unexplained.
  Verbalisation check failures: 0.
- U4 vs Z4 goal (final): 0/0 discordant.
- Repeat check: 0 of 20 mismatched.
- Latency: median 1.42 s per call (Z), 1.61 s (U); one Z call took 53 s (cause not determined; counted, not invalid).
  The test report gives the latency distribution with its maximum and names every call above 30 s (coordinator review). The entity list had
  1–153 names per question.

**What dev shows and what it does not.** On the 6 template sentences the 27B model translates without error, so the pipeline sits
exactly on the oracle ceiling, which is both@4 (§5). Dev cannot tell whether that holds on the test copy (different VMs, fresh
store); that is what H1–H3 test. The grammar's measured contribution on dev is format only (U4 needs normalisation in every reply,
and 2 repairs); with format noise normalised, U4 and Z4 reach the same goals. A harder wording set is not in Z13-1 (§10).
## 9 Resources and data handling

- **Analysis host:** one light process (MemoryMax 8G, OMP 4); clingo on CPU.
- **27B model server:** at most 1 request in flight by day (research cap 2 in total).
  - Test: about 846 × (Z4 + U4) + repairs ≈ 1,700–2,000 calls of ~1–2k prompt tokens.
  - **Runs by day, under the guard** (coordinator, 26.11.2026). One request in flight, and only while a production probe
    answers in < 60 s. The night cap is taken by other strands from 26.11 to 2.12.
  - At the ~1.4 s per call measured in the probe, Z4 and U4 fit into a day window each (estimate).
- **Production copy:** one fresh copy, only with the user's explicit approval (asked through the coordinator), at most one copy
  on disk, deleted after the analysis, with a KEEP sha file and the deletion times.
- Questions, pages and results stay on the analysis host. The repository holds code, this prereg and aggregate numbers only.

## 10 Named limits

- **Template wording:** 6 sentences (3 relations × 2 languages). Goal translation on templates is easy, so H1 says little about
  free questions. A Z6b replication would help if its wording varies.
- **Model size is not varied:** only the 27B model translates. STAR's claim that smaller models gain more from a solver is
  untested: it rests on two models and has no test (2302.03780 L21–22, Table 1). It is a possible arm of Z13-2, not of Z13-1
  (coordinator decision).
- **No reading is tested:** answer values come from tables parsed by rules (see §5, circularity).
- **One question family** (VM → node → property) and one production snapshot.
- **Test reuse:** the test set's retrieval numbers are known (both@4 82.0 % on the 26.11 copy). Its answers and goals were never
  looked at.
- **Candidate-relative abstentions:** "unknown" and the absence of a contradiction are relative to the candidates (Diminution
  Prop. 3).
