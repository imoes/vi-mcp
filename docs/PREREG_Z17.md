# PREREG Z17: prose from logic — a German and English grammar written in clingo

**Status: FROZEN** at the commit that adds docs/PREREG_Z17.sha256. The coordinator checked draft 2 (04f87595, sha 70a8f9e0…) and
allowed the freeze; approval received 12:07:21Z (`date -u`). The only change from draft 2 is this status paragraph. The O4 rule is
fixed as written in §3.1 and §9. Any change after the freeze is a named deviation. Stage 0 and stage 1 may run (no model); stage 2
model use waits for the coordinator's night-window booking.
- **Amendment 1** (§11): a clarification of the support selection in §3.1, requested by the coordinator (receipt 12:28:50Z), written
  after the derivation definition f1714854 and before any grammar rule. The frozen sha 67a23bf7… stays recorded in
  docs/PREREG_Z17.sha256 next to the amended one.
- **Amendment 2** (§11): after the dev pilot, decided by the coordinator before any test item: reader closure in the score (bar on
  the closed score, raw beside it), judge unit per sentence (by a rule fixed before the comparison), frozen prompts v2 with shas,
  N generator fixes, runaway guard; the 90 % judge bar unchanged.

Draft text (status before the freeze): **DRAFT 2, nothing runs.** Written 06.12.2026 by the Z13 strand (40) at the coordinator's request (received before
11:54:10Z, the first `date -u` of this work; goal Z17 by user decision 06.12.2026, vi-mcp-sr docs/GOALS.md d1a635c6, corrected for
1909.08250 in 0ad79481). The coordinator checks this draft before anything is frozen; the user decides every model run. No Z17 data
exists: no split has been generated, no grammar rule, lexicon entry or gold string has been written, no model has been called. All
times are from `date -u`.
- **Draft history:** draft 1 at 30840cbb (sha 16a7601e…). The coordinator reviewed it; review received 12:05:01Z.
- **User decisions** (taken in the coordinator's window, relayed with the review, 12:05:01Z receipt):
  - O1: the bar is the Clopper–Pearson form, at most 20 failed items of 600 per language for H1/H2, and likewise for H4 (§5);
  - O2: back-translator, judge and LLM arms use **own models only** (Qwen models on our hosts), in a night window with few requests
    in flight; no external service (§4, §6);
  - O3: the user does not judge; named as a limit (§8).
- **Changes from draft 1** (from the review): one Qwen judge validated by the mechanical negative control instead of two judge
  families (§4.4); explicit model assignment for back-translator, judge and LLM arms (§3.3, §4.1); the night window is booked by the
  coordinator (§6); the test-lexicon and control writers are Claude subagents, the same family as the grammar author (§3.2, §8); F9
  coverage failure as its own reading (§7); the connection to the small model as future work (§1); O4 decided: xclingo and Cabalar &
  Muñiz 2024 are read in full before stage 0 (§3.1).

## 1 Question and hypotheses

**Question.** Can a grammar written as clingo rules (sentence plan, agreement, case, word order, lexicon) render answer sets, including
their derivations, into grammatical German and English text that an independent reader turns back into exactly the same atoms, on
answer sets and lexicon entries that were not used to write the grammar?

**Why rules and not a model.** The text must say exactly what the atoms say. Every word of the output then has a derivation in the
grammar, so "no invented atom" is a property that can be checked mechanically (H3), not only estimated.

**Scope: the small model has no role here.** The grammar is deterministic and no model is trained. Future work, not tested here: the
small model chooses what to say (which atoms, which derivation, the detail level, i.e. the sentence plan), and the frozen grammar
realises it, so the model never writes surface text and H3's mechanical guarantee carries over.

**Hypotheses (bars decided by the user, §5):**
- **H1 (round trip, German).** On the sealed test split, the independent back-translator recovers exactly the source atom set (content
  atoms plus derivation edges, §4.1) from the German text; the one-sided 95 % Clopper–Pearson upper bound on the failure rate is at
  most 5 % (at most 20 failed items of 600).
- **H2 (round trip, English).** The same for English.
- **H3 (no invented atom, mechanical).** Every content word of every output traces to a source atom through the grammar's provenance
  atoms; every source atom of the plan is realised. Zero tolerance: one violation fails H3.
- **H4 (grammaticality).** In each language, at most 20 of the grammar's 600 texts are judged ungrammatical by the blind judge (the same
  bound form), and only if the judge is shown to be sensitive on the negative control (§4.4).
- **H5 (the grammar adds something).** In German, the grammar is judged grammatical more often than the per-predicate template
  baseline T (§3.3), paired, exact one-sided McNemar p < 0.05. If T is as good, a clingo grammar is not needed for this fragment, and
  that is a result.

**Prior expectation (Hypothese).**
- H3 should hold by construction if the provenance constraints are part of the grammar; its test is that the constraints are really
  there and really bind (mutation test, §4.3).
- H1/H2 depend as much on the back-translator as on the text. Measured before: an independent back-translator rebuilt the kollektiv
  seed from its own original prose with 40 % agreement (clingo_object/philosophy_explain.py docstring), and the I5 free-prose reader
  gate failed 26.11 (45/600, GOALS.md Z4 row). Here the target is plain atoms over a fixed signature under a grammar-constrained output
  (§4.1), which is a much easier task than writing rules, but the control (§4.3) is what separates a bad text from a weak reader.
- German word order in reasons ("weil" + verb-final, separable verbs) and NP agreement are where the template baseline is expected to
  fail and the grammar is expected to matter (H5).

## 2 Literature (what was read, and what it gives this design)

Reading was done by three reader subagents (each its own download directory, PDFs read page by page; the 261-page Leiß draft by text
extraction) and spot-checked by me against the PDFs where a number or a central claim is used here; ASP2NL I read myself. "Read in full" means every page including references.

| source | read | languages | what it does | evaluation |
|---|---|---|---|---|
| Arias, Carro, Chen, Gupta, "Justifications for Goal-Directed Constraint Answer Set Programming", ICLP 2020 TC, EPTCS 325 pp. 59–72 (arXiv 2009.10238) | in full, 14/14 pages (reader 1) | English | s(CASP) proof tree → text by per-predicate patterns: `#pred opera(D) :: 'Bob goes to the opera on @(D:day)'.` (p. 68); defaults "'p' holds (for …)", "there is no evidence that" for `not`, "it is not the case that" for `-`, `:-` → "because", `,` → "and" (pp. 67–68); detail levels short/mid/neg/long (p. 67) | none of language quality; only slowdown 1.06–1.15 (Table 2, p. 71) |
| Schwitter, "Specifying and Verbalising Answer Set Programs in Controlled Natural Language" (arXiv 1804.10765v1; "under consideration for TPLP") | in full, 15/15 (reader 1) | English | one bidirectional DCG with a `mode:proc|gen` feature (p. 7); number agreement NP–VP (p. 8); `not` = "does not provably", `-` = "does not" (p. 3); definite/indefinite NPs by DRT-like accessibility (pp. 7, 10–11); a sentence planner aggregating ≤ 3 literals (p. 12). Verbalises programs, not answer sets or derivations | none quantitative; round trip claimed "preserves semantic equivalence" (p. 1), equivalence = same program and same solutions (p. 6) |
| Nguyen, Son, Pontelli, "Natural Language Generation for Non-Expert Users", ICLP 2019 TC, EPTCS 306 pp. 280–294 (arXiv 1909.08250) | in full, 15/15 (reader 2); Fig. 2 and Listing 3 checked by me (pp. 283–284) | English | **ASP analyses English input sentences** (Stanford dependencies as facts, five structures `structure(T,W) :- nsubj(V,S), dobj(V,O).`, p. 284) and builds a GF grammar; GF generates. It does not render answer sets | text → GF → text, BLEU 39.1 / 33.4 / 52.2 on 62 Wikipedia sentences (Table 7, p. 290); no grammaticality judgment |
| Alviano, Capalbo, Piccolo, "A Map–Summarize Framework for Answer Set Verbalization", KR 2026 pp. 798–803 | in full, 6/6 (reader 2); Tables 3–4 checked by me (pp. 801–802) | English | per-predicate templates or LLM map, then one LLM summarises; S5 = deterministic templates + one LLM call (p. 801); derivations from UCOREXPLAIN | reference metrics (S5 BERTScore 0.952, ROUGE-L 0.71, Table 3); 7 ASP experts on 15 Sudoku explanations: S5 correct 0.92 / unclear 0.06 / incorrect 0.02 (Table 4, p. 802); S0/S1 "frequently omit critical constants" (p. 801); no atom-level check, no back-translation |
| the same authors, "Verbalizing Answer Sets: the Map–Summarize Paradigm", CEUR-WS Vol-4311 (ICLP 2026 workshops, EULP) | in full, 6/6 (reader 2) | English | workshop version; Data-to-Text and Derivation-to-Text in one architecture (p. 2) | adds an Elo pairwise study (Table 3, p. 4; annotators not stated) |
| Hahn, Muñiz, Sabuncu, Schaub, Son, Weichelt, "asplain: An ASP System for Contrastive Explanations", CEUR-WS Vol-4311 (ASPOCP) | in full, 16/16 (reader 2; found by mistake while looking for the above, kept because it is the clingo-side explanation system) | English | contrastive why-not explanations by reification and meta-encodings in clingo; labels in comments `% @label("… {} …",(…)) :: pred(…)` (p. 14); an LLM only condenses the graph (p. 10) | graph size and runtime only (Table 1, p. 11) |
| Ranta & Angelov, "Implementing Controlled Languages in GF", CNL 2009, CEUR-WS Vol-448 paper 3 | in full, 5/5 (reader 3); the longer LNCS 5972 version (2010) **not read** (paywalled; per its Chalmers record it adds Finnish and Italian) | ACE ported to German and other languages | one abstract syntax (28 categories, 120 functions), one parametrised concrete module shared by all languages; **German needed only a lexicon**, e.g. `mkN "Kunde" "Kunden" masculine` (p. 3); parsing and generation from the same grammar (p. 1) | coverage of 98 % of ACE construction rules (p. 2); ports "grammatically correct but sometimes strange", e.g. *not every* (p. 4); no grammaticality rating |
| Leiß, "The Grammar of German in the Grammatical Framework", draft 25 Jan 2026, 261 pp. (author's homepage; no peer-reviewed Leiß paper on it was found) | in full by text extraction (reader 3 pp. 54–72, three sub-readers the rest); pp. 76, 80, 116, 138, 157–159, 246, 258–261 checked against the text by reader 3, p. 158 by me | German (the GF resource grammar LangGer) | `Case = Nom|Acc|Dat|Gen`, `Gender`, `Number`, `Agr = Ag Gender Number Person` (pp. 76, 79); `Adjf = Strong|Weak|Mixed|MixedStrong`, set by the determiner (definite → Weak, ein → MixedStrong, kein → Mixed; pp. 99–109, 116); prepositions carry their case, contraction only for contracting prepositions before a definite singular (p. 81); clause `Order = Main|Inv|Sub`; `mkClause` glues the separable prefix only in `Sub` and orders the middle field `obj1 ++ neg ++ obj2 ++ obj3` (light NPs and pronouns before *nicht*, PPs and heavy NPs after; p. 158) | none quantitative; ambiguity counts (e.g. 79 trees for one VP, p. 246); test treebanks `gf-rgl/tests/german` and Müller's HPSG test sets without published pass rates (pp. 258, 260); 140 remarks, 67 todos, 83 open questions (p. 248), e.g. adverb vs *nicht* order unresolved (p. 68), "massively overgenerating" MassNP (p. 109) |
| Caruso, Dodaro, Lo Scudo, Maratea, Reale, "On the Translation of ASP Rules to (Controlled) Natural Language Sentences" (ASP2NL), CEUR-WS Vol-4117 (ICLP 2025 workshops, RCRA) | in full, 12/12 (me; reader 3 had found it but not opened it) | English | ASP **rules** → English CNL by fixed patterns ("a/an *predicate* with *attribute* equal to *term*", "whenever there is", "we must have", pp. 4–5), then ChatGPT 3.5 rewrites each CNL sentence (pp. 7–8) | three ASP experts rate Wrong/Acceptable/Correct, 5 benchmarks; e.g. nurse scheduling wrong 21 % / 0 % / 0 % for ASP2NL vs 37 / 26 / 63 % for plain ChatGPT (Table 1, p. 9); no back-translation, no grammaticality measure |

**Correction to the goal row (GOALS.md Z17, d1a635c6) and to the coordinator's report §5.** 1909.08250 is cited there as "ASP + GF"
English verbalisation from ASP and as "ASP decides the sentence structure, GF generates the text (English, Italian, Japanese)". Read in
full, the paper uses ASP to recognise the structure of *English input sentences* and to build a GF grammar from them; it does not
generate from answer sets, and its only generated language is English (Italian is a GF background example, p. 282; "Japanese" is a
caption error in Fig. 1, p. 283). It is still relevant: it shows that string-overlap scoring of a round trip lets visibly
ungrammatical output pass (dropped articles, "Rice is seed of grass species Oryza sativa", Table 8, p. 291).

**What the literature gives this design.**
1. **Nobody measured what Z17 measures.** None of the sources in the table reports an atom-level round trip or a grammaticality
   judgment; evaluation is absent, cost, reference overlap, or expert ratings of correctness (table above). So the measures here (§4) are built from our own round-trip
   tooling, not taken from a paper.
2. **Patterns per predicate are the baseline, not the target.** s(CASP) and Map–Summarize S5 both verbalise by fixed per-predicate
   strings. In German a fixed string cannot follow case, agreement and verb position into a "weil" clause (reader 1, my reading of
   pp. 67–69). That is the template baseline T (§3.3) and H5.
3. **Two negations must stay two.** s(CASP) and PENG-ASP both keep default negation ("there is no evidence that", "does not provably")
   apart from classical negation ("it is not the case that", "does not"). Our clingo_prose convention already says `~p` = "cannot be
   derived", never "is false". The round trip must recover which negation was meant (mutation M2, §4.3).
4. **Definite after indefinite, and named variables when two entities share a noun** (PENG-ASP pp. 10–14): first mention and later
   mention are a grammar decision with a checkable rule.
5. **One shared plan, one linearisation per language** (GF's abstract/concrete split, reader 2's reading of 1909.08250 pp. 281–282):
   the sentence plan is language-independent ASP atoms; German and English are separate rule sets over it.
6. **Constants are what LLM summarisers lose** (Map–Summarize p. 801, workshop version p. 3: "omit critical constants or substitute
   them with synonyms"). The round trip therefore scores exact constants, and the LLM arms (§3.3) are measured on exactly that.
7. **German, as GF models it, needs a small closed set of features** (Leiß): case, gender, number, person on NPs; the adjective
   declension type set by the determiner; the case each preposition and verb slot governs; three clause orders; a separable-prefix
   field glued only in subordinate order; a middle-field order with *nicht* between light and heavy objects (p. 158). These are the
   features the stage-1 prototype writes as clingo rules (§6). GF's functions are total and overgenerate (p. 109); in ASP the same
   features can be integrity constraints that *reject* a wrong combination — the reason to write them as rules and not as tables.
8. **The fragment avoids what GF's German grammar has not settled**: no free adverbs (adverb vs *nicht* order unresolved, Leiß p. 68),
   no clause coordination beyond "und" (Inv-order bug in coordination, p. 189), no relative clauses (p. 169–171). Default negation is
   rendered as a matrix clause ("es ist nicht ableitbar, dass …"), so *nicht* inside the middle field occurs only for classical
   negation.
9. **The gap, as searched.** In the sources read here and in reader 3's search (seven queries in English and German, 06.12.2026:
   ASP + German generation, s(CASP) German, clingo explanation German, GF + ASP multilingual), no published work generates German from
   answer sets, and none writes agreement or case as ASP rules. The nearest German work is GF's (Ranta & Angelov 2009; Leiß), which
   is not ASP. This is a search result, not a proof: DBLP, Google Scholar and German theses were not searched systematically.

## 3 Material, split and arms

### 3.1 Domain

Synthetic and public: entities, predicates and lexicon are invented for this test and contain no inventory or internal name, so all
material can be committed. The VI inventory (Z13) is not used: its pages are internal, and its answer sets would put host names into a
public repository.

- **Signature.** Predicates of fixed kinds, each kind with its own sentence frame:
  - class (unary, a noun): `server(alpha)` — "alpha ist ein Server" / "alpha is a server";
  - property (unary, an adjective): `critical(alpha)`;
  - transitive relation (accusative object): `watches(alpha,beta)`;
  - dative relation: `belongs_to(alpha,beta)` — "gehört";
  - prepositional relation with a fixed preposition and case: `located_in(alpha,beta)` (in + dative), `depends_on(alpha,beta)` ("hängt
    von … ab": separable prefix + von + dative);
  - default and classical negation in rule bodies.
- **Entities** are referred to as "der Server alpha" (definite NP with apposition) once their class is known, else by name. This puts
  gender, case and adjective declension into almost every sentence; bare names would let a template avoid them.
- **Programs** are generated, not written: a seeded generator in the style of `clingo_object/clingo_prose.program` (rule forms:
  conjunction, default negation, relation join, inequality, recursion) over the signature, plus random facts; clingo solves; only
  programs with exactly one answer set are kept.
- **Derivations.** clingo has no proof tree. Each generated rule gets a label; a fixed meta step (a program transformation that adds,
  for each rule instance that fires, a `support(Label, Head, PosBody, NegBody)` atom, plus a choice of exactly one well-founded support
  per derived atom, minimised lexicographically by label) gives one derivation tree per derived atom. This is the support-graph idea of
  xclingo and Cabalar & Muñiz 2024 (both cited by the papers above). **Decided (O4):** both are read in full before stage 0 (reading
  started 12:05Z); the stage-0 commit names which definition the transformation follows, or switches to xclingo if it gives a checked
  tree for free. One derivation per atom, as in s(CASP) (p. 65).
- **What is rendered (detail level, fixed):** every shown atom (a `#show`-like selection of 1–3 derived atoms per item) with its
  derivation down to facts; positive body atoms as reasons; default-negated body atoms as "es ist nicht ableitbar, dass …" / "it
  cannot be derived that …"; facts as given. A subtree already rendered is referred to, not repeated (s(CASP)'s "justified above",
  p. 69).

### 3.2 Split — fixed before any grammar rule is written

Stage 0 (§6) generates and seals the split **before** the first grammar rule, lexicon entry or gold string exists. I see only counts and
hashes of the sealed parts until stage 3.

- **Lexicon split.** Two disjoint lexica with the same feature quotas:
  - nouns: each gender × {strong, weak masculine (n-declension)} × plural class; adjectives; verbs per frame (transitive, dative,
    prepositional, separable), weak and strong;
  - **dev lexicon D**: used to write the grammar;
  - **test lexicon T**: sealed; written by a separate subagent from the quota table and a public inflection source (proposal:
    de.wiktionary inflection tables, pinned by revision), never shown to the grammar author. Its entries carry only the features the
    frozen lexicon schema names (gender, genitive singular, nominative plural, declension class; verb stem, 3sg/3pl present, separable
    prefix, case frame; English forms).
  - **Same family:** the test-lexicon writer is a Claude subagent, like the grammar author. This is not a self-confirmation issue for
    the round trip (the reader is a Qwen model), but entries may lean towards forms a Claude model finds regular; the inflection source
    is the check on that.
- **Answer-set split.** Dev programs from seed `z17/dev`, test programs from seed `z17/test`; test programs use only test-lexicon
  predicates and new entity names. Each item = one program + its answer set + derivations of its shown atoms.
- **Sizes (proposal):** dev 300 items; test 600 items. The same 600 test answer sets are rendered in both languages (paired).
- **Strata reported, not gated:** derivation depth (1, 2, 3+), negation present or not, number of entities sharing a noun.

### 3.3 Arms

| arm | what | role |
|---|---|---|
| **G** | the clingo grammar (frozen in stage 2) | primary; H1–H5 |
| **T** | per-predicate templates in the style of s(CASP) `#pred`: one main-clause string per predicate and language, joined with "weil … und …" / "because … and …", no reordering, no agreement beyond what the string holds; written for the test lexicon by the same subagent that writes it, from a fixed instruction | baseline for H5; also round-tripped (descriptive) |
| **S0** | an LLM verbalises the atoms directly (Map–Summarize S0) | descriptive: round trip, invented atoms, constants lost |
| **S5** | T's fragments, then one LLM call that joins them (Map–Summarize S5) | descriptive, the strongest published comparator |

**Model assignment (user decision O2: own models only).**

| role | model |
|---|---|
| back-translator (H1, H2, C1, M1, M2) | Qwen3.6-35B-A3B (the 35B on the shared endpoint) |
| grammaticality judge (H4, H5, N) | Qwen4 |
| LLM arms S0, S5 | Qwen4 |

The LLM arms do **not** use the back-translator's model (self-confirmation, Allamanis et al. 2402.08699 as recorded in VI
insight:a2ab629a: a round trip inflates when one model does both). Both models are Qwen, so arms and back-translator share a family;
that is a named limit (§8). The judge never judges S0/S5 texts, so the judge and the arms sharing a model does not touch H4/H5. The
exact files, builds and settings are read from each server's /props at run start and end and pinned in the stage-2 pin.

## 4 Measures

### 4.1 Round trip (H1, H2)

- **Target set** per item: `holds(A)` for every rendered atom, `because(H, B)` for every positive derivation edge, `because_not(H, B)`
  for every default-negated body literal. The unit is the item (one text, all its sentences), not the sentence: aggregation breaks the
  one-to-one mapping (reader 1 on PENG-ASP p. 12).
- **Back-translator:** Qwen3.6-35B-A3B (§3.3), another family than the grammar's author (Claude), temperature 0, thinking off, no
  token cap. Every output is scanned for corrupted text (repeated-character runs), as in Z13-6 after the Qwen4 fault of 04.12.2026. Its prompt: the text, the predicate signature with a one-line English meaning per predicate, and the entity names; never the
  lexicon mapping word → predicate, never the grammar. Output under a GBNF grammar that admits only atoms of the signature over the
  item's entities (the Z13 pattern, scripts/z13_lv_dev.py `gbnf_goal` and its `--selftest`), so a parse error cannot occur and
  syntax is never the reason for a mismatch.
- **Score:** exact set equality per item. Descriptive beside it: atom precision and recall, constants lost, edges reversed, negation
  kind swapped.
- **Reused:** the round-trip structure of clingo_object/philosophy_explain.py (`round_trip`, a control beside every number,
  `command_client` for a command-line judge in a fresh empty directory). No repair rounds: the GBNF makes them unnecessary, and a
  repair loop would let the reader fix the text's faults.

### 4.2 Provenance (H3)

Inside the grammar, as integrity constraints:
- every token is produced by a rule whose body contains a plan atom, and every plan atom is realised (`:- plan(A), not realised(A).`,
  `:- token(S,P,W), not source(S,P,_).`);
- exactly one answer set per item (the grammar is deterministic; a second model is a grammar error, reported, never sampled away).
A violation on any item fails H3. "Nothing disappears silently": an item the grammar cannot render is a named class (`no_output`) and
counts as a round-trip failure.

### 4.3 Controls (every number has one beside it)

- **C1 back-translator ceiling.** A separate writer subagent (Claude, so the same family as the grammar author), blind to the grammar,
  writes German and English text for 100 test items
  from the atoms. The same back-translator reads it. If C1 < 95 %, H1/H2 are **not measurable** with this reader (neither pass nor
  fail), as in philosophy_explain's control.
- **M1 omission mutation.** For 200 items per language, one plan atom or edge is removed before rendering. The back-translated set must
  equal the *mutated* set and not the source. Detection < 95 % means the round trip cannot see omissions, and H1/H2 are invalid.
- **M2 negation mutation.** For 100 items with negation, default negation is rendered as classical negation. The reader must recover
  the swapped kind (s(CASP) and PENG-ASP keep the two apart; so must we).
- **M3 provenance mutation.** The grammar with its provenance constraints removed is run on dev items with one injected extra token
  rule; the constraint version must refuse them all. This checks that H3 is enforced, not assumed.

### 4.4 Grammaticality (H4, H5)

- **Items:** all 600 G texts per language; 300 T texts per language (a seeded sample, paired with the same G items); **N** = 300 G texts
  per language with one mechanically injected error (wrong article case, wrong adjective ending, finite verb not final in a "weil"
  clause, separable prefix in the wrong place; English: agreement, article). Shuffled together; the arm is hidden.
- **Judge:** one Qwen judge (Qwen4, §3.3), temperature 0, thinking off, one item per call, the arm hidden. It says grammatical yes/no
  and, if no, the error class. With own models only there is no second judge family (user decision O2), and the user does not judge
  (O3); the mechanical negative control N is the judge's validity check.
- **Validity first:** the judge counts only if it flags at least 90 % of N in that language. A judge that fails this leaves H4/H5
  open (F5). Its false-alarm rate on G cannot be separated from real errors without a second judge; that is a named limit (§8).
- **H4:** at most 20 of 600 G texts per language judged ungrammatical by the valid judge. **H5:** G vs T on the paired 300, exact
  one-sided McNemar.

## 5 Bars (decided by the user, relayed 12:05:01Z)

| decision | decided | replaced alternative |
|---|---|---|
| round-trip bar H1/H2 | the one-sided 95 % Clopper–Pearson **upper bound on failures ≤ 5 %** at n = 600 per language: at most **20** failed items (bound 4.81 %; 21 gives 5.00 %) | point estimate ≥ 95 % (at most 30) |
| grammaticality bar H4 | the same bound form: at most 20 of 600 judged ungrammatical per language | point estimate ≥ 95 % |
| test size | 600 per language, paired | — |
| user as a judge | none (named limit) | 60 German items, blind |

Thresholds computed with an exact binomial bound (pure Python, checked against the known Z13 values 1.96 % for 6/600 and 1.52 % for
4/599).

## 6 Stages and what each needs

| stage | what | model calls | needs |
|---|---|---|---|
| 0 | write the generator, lexicon schema, quota table, test-lexicon writer brief; generate and seal the split | none (writer subagent for T only) | coordinator check of this draft |
| 1 | **rule-level prototype, no model**: German NP agreement and case (article, adjective, noun; nom/acc/dat/gen; three genders; n-declension), V2 main clause vs verb-final "weil" clause, separable verb, on the dev lexicon; English counterpart | none | stage 0 sealed |
| 2 | full grammar on dev items; dev round trip and dev judge allowed for development; freeze grammar, arms, prompts, judge (stage-2 pin) | yes, dev only | a night window **booked by the coordinator** |
| 3 | render test, round trip, controls, judge, score twice with a pinned script | yes | freeze + a night window booked by the coordinator + user decision |

**Model use (user decision O2).** Only own Qwen models, only in a night window the coordinator books on the shared GPU host, with few
requests in flight (proposal: at most 2). The window must not overlap the teacher's night window (Monday 00:00–05:20Z) or other
model work the coordinator schedules there. Each run starts with a /props and /slots preflight read with `date -u`; nothing
restarts or stops a model server. Stages 0 and 1 need no model and no user decision beyond this draft's freeze.

**Prototype gate (stage 1).** A minimal-pair suite written **before** the grammar by a separate subagent from the dev lexicon and a
public reference (inflection tables; the user may check it), e.g. the four cases of a definite NP per gender, strong/weak/mixed
adjective endings, "weil … abhängt" vs "hängt … ab". The prototype passes when it reproduces every gold string exactly, has exactly one
answer set per input, and its provenance constraints refuse the M3 injections. If it does not pass after the named development budget
(proposal: two working days), Z17 stops before any model is used and reports why.

## 7 Falsifiers and how the result will be read

- **F1** H1 or H2 fails with valid controls → the grammar does not carry the meaning in that language.
- **F2** H3 fails once → the grammar can invent or drop; Z17 fails regardless of the other numbers.
- **F3** C1 < 95 % → not measurable with this reader; the result names the reader as the limit (no pass).
- **F4** M1 detection < 95 % or M2 not recovered → the round trip is blind to omissions or to negation kind; H1/H2 invalid.
- **F5** no judge valid on N → grammaticality not measured; H4/H5 open.
- **F6** dev–test gap: test round trip more than 5 points below dev → the grammar fits the dev lexicon, not German; named reading.
- **F7** T as grammatical as G (H5 fails) → for this fragment templates suffice; the clingo grammar is not justified by grammaticality.
- **F8** S5 round trips at least as well as G with no invented atom → the published two-step method suffices for faithfulness; G's
  claim reduces to the mechanical guarantee (H3).
- **F9** G renders fewer than 95 % of the test items at all (`no_output`) → a **coverage** failure of the grammar on the unseen
  lexicon or structures, read on its own and reported first. Such items already count as round-trip failures in H1/H2; F9 keeps a
  coverage failure from being read as meaning loss in the texts that were rendered.

## 8 Limits known now

- One synthetic domain and a small fragment of German (no relative clauses, no coordination of clauses beyond "und", no Konjunktiv;
  asplain's counterfactual explanations would need Konjunktiv II, reader 2 on p. 6).
- The back-translator is itself a limit (C1 measures it, does not remove it).
- **One judge family, no human judge.** The judge is one Qwen model (own models only, O2); the user does not judge (O3). N shows the
  judge can see errors; nothing shows it does not raise false alarms or miss error kinds outside N. No native speaker checks H4.
- **Shared families.** Back-translator and LLM arms are both Qwen (different models). The test-lexicon writer, the C1 writer and the
  grammar author are all Claude.
- **One run on a shared endpoint**, in a night window; Z13 measured a repeat floor of 8 of 600 changed goals between identical runs
  on spent items, growing with load (B13). The round trip is run once and not repeated to pick a better run.
- The test lexicon comes from one inflection source.
- One derivation per atom; alternative supports are not rendered.

## 9 Open questions for the coordinator and the user

- **O1** decided: CP bound, at most 20 of 600 (§5).
- **O2** decided: own Qwen models only, night window, few requests in flight (§3.3, §6).
- **O3** decided: the user does not judge (§8).
- **O4** decided: read xclingo and Cabalar & Muñiz 2024 in full before stage 0; keep the own transformation unless one of them gives a
  checked tree for free (§3.1).
- **O5** The stage-1 development budget (proposal: two working days) and what happens if the prototype misses it (proposal: stop and
  report, no model use).
- **O6** Is the fragment (§3.1, §8) wide enough for the goal's wording "answer sets, including derivations"? Konjunktiv II for
  contrastive why-not explanations is out of scope here.
- **O7** An external check of the German rules beyond our domain: the items of GF's `tests/german` treebanks or of Müller's HPSG test
  sets that fall inside the fragment (Leiß pp. 258, 260), with their acceptance bits, as a second stage-1 gate. Their licences are
  not checked yet.

## 10 Reuse

- `clingo_object/clingo_prose.py` (last change 5c13f323): rule forms for the program generator; English-only, Python templates — the form of
  arm T, not of G.
- `clingo_object/philosophy_explain.py` (last change cb133fcf): round trip with control, command-line judge in an empty directory, thinking off, no cap.
- branch z13 `scripts/z13_lv_dev.py` (2808d897; `selftest()` at line 398): GBNF over a fixed vocabulary, mechanical parse back, and a `--selftest` that every gold atom
  renders and parses back to itself — the model for the back-translator's output grammar and for a grammar self-test (every dev item
  renders, every rendered item's plan is recovered by the grammar's own provenance).

## 11 Amendments

### Amendment 1 (clarification of §3.1, before any grammar rule; the selection rule itself was fixed before any lexicon was read)

**What the frozen text says.** §3.1: "a choice of exactly one well-founded support per derived atom, minimised lexicographically by
label".

**Why it needs a clarification.** Read as "per atom, the smallest label among the supports whose bodies are true", the choice can
pick a cycle through a positive loop, which is not well-founded. Example (the cyclic support graph of Cabalar & Muñiz, TPLP
24(6):1109–1122, 2024, p. 1116, in the form used by the stage-0 selftest):

    r(a).   p(X) :- q(X).   q(X) :- p(X).   p(X) :- r(X).   q(X) :- r(X).

The label-smallest support of p(a) is rule 0 (body q(a)), and of q(a) rule 1 (body p(a)): p and q support each other, and the tree
never reaches the fact r(a).

**What runs** (docs/Z17_STAGE0.md §1, scripts/z17_stage0.py `derive` and `check_explanation`, fixed at f1714854 before any lexicon
was read):
- level(a) = 0 for facts, otherwise the first step of the immediate-consequence operator of the reduct P^I that derives a;
- the support of a is the smallest label (rule index, then the ground arguments) among the ground instances with head a whose body is
  true in I **and whose positive body atoms all have a smaller level than a**; the key is (level, label);
- in the example this selects rules 2 and 3 (bodies r(a)), so the tree is acyclic by construction;
- every selection is checked by the encoding x(P,I) of Cabalar & Muñiz (p. 1117, eqs. 3–9) with the selected labels forced as
  constraints; satisfiable means the selection is an explanation (their Thm. 4). The selftest shows that the checker refuses the
  cyclic selection of the example. A failed check stops the generator; none failed on the 900 sealed and dev items.

**Effect on the test:** none on §4–§7. The clarification makes the text say what has run since stage 0; it was requested by the
coordinator so that the frozen text does not silently differ from the code.

### Amendment 2 (stage 2, after the dev pilot of 06.12.2026; decided by the coordinator, received after 20:52Z and before 20:53:45Z; before any test item)

Written after the first dev model runs (docs/Z17_STAGE2.md §6) and before any test item is rendered, read or judged. The test data
stay sealed. Every change below is code or a frozen prompt; each was tried on dev items only.

**1 Reader closure (§4.1 score).** The frozen score is exact set equality between the reader's facts and the target. From now on the
reader's facts are first closed by fixed code (`scripts/z17_roundtrip.py close`): `because(H,B)` adds `holds(H)` and `holds(B)`;
`because_not(H,N)` adds `holds(H)` only — nothing about N, and no negation kind is changed. Reason: a text that says "H because B"
asserts H and B; the dev reader wrote the reason edge but often not the reason's holds line. Conditions (coordinator):
- the closure is the identity on every gold target: by construction (scripts/z17_stage0.py `make_item`: an edge is emitted only for
  an atom in `rendered`, and every positive reason is pushed onto the stack and so lands in `rendered`) and counted in the selftest:
  gold 300/300, M1 targets 165/165, M2 targets 99/99 on the dev items;
- it applies identically to every arm and control (G, T, C1, M1, M2, S0, S5);
- raw and closed scores are reported side by side; the bar (≤ 20 of 600 per language, user decision O1) applies to the **closed**
  score, the raw score is always printed beside it.

**2 Judge unit (§4.4 "one item per call").** Rule fixed by the coordinator before the comparison was looked at: on the new N
generator (point 4) and the same 50 dev items per language, measure the whole item (prompt v2) and per sentence (v2s); the unit
with the higher N detection summed over German and English wins; a tie keeps the frozen unit (whole item); G flags are reported and
never used to choose. Per sentence means: the split is deterministic code (`sentences`: at a full stop followed by a space), the same
for every arm; selftest on the dev items: lossless 600/600, G one sentence per derived atom 600/600, N keeps G's sentence count
600/600, T equals the renderer's own sentence list 600/600. The item is ungrammatical iff any sentence is flagged; the reported
error class is that of the first flagged sentence.
**Result (dev, 21:03–21:05Z, the same 100 N texts in both runs, checked 100/100 identical):** N flagged per sentence DE 31/50, EN 47/50
(sum 78); whole item DE 30/50, EN 40/50 (sum 70). **Per sentence wins** by the rule. By type, per sentence / whole: DE agreement
19/21 / 17/21, case_article 4/12 / 4/12, separable_prefix 0/5 / 1/5, verb_position 8/12 / 8/12; EN agreement 37/40 / 31/40, article
10/10 / 9/10. G texts flagged (reported, not used): per sentence DE 5/50, EN 2/50; whole DE 5/50, EN 0/50.
**On dev the judge fails the unchanged 90 % bar in German (62 %) and passes it in English (94 %).** If that holds on the test N,
H4 for German and H5 (German only) stay open (F5); the test N decides, not this dev number.

**3 Frozen prompts.** Reader prompt v2 (`BT_SYSTEM_V2`: explicit procedure, one worked example in nonce words, no predicate of any
lexicon) and judge prompt v2 (`JUDGE_SYSTEM_V2`, a checklist of general grammar categories; example verbs not from any lexicon).
sha256 of the exact strings (UTF-8), commit of this
amendment: `BT_SYSTEM_V2` 8e86bac4391c42ab03e45671ba8365b75b9ed3748897541ba9f93300c8ba85ae; `JUDGE_SYSTEM_V2["de"]`
9539578a876b119be015a1edd6effd223ccc012df5c23df214f529da1b8d6927; `JUDGE_SYSTEM_V2["en"]`
47970c3db847be4ae2f93c54a43c60b7c733d221de985fc6b9bb6806b445ad8c; the judge's output grammars are unchanged (`JUDGE_GBNF["de"]`
07b214d1c2dd…, `["en"]` 47594b9807aa…). Run settings: `--bt-prompt v2 --judge v2s`.

**4 N generator fixes (§4.4 N).** English agreement swaps are not made on verbs whose past tense equals the base form (a closed list,
`ZERO_PAST`: "X read Y" is grammatical past); the German verb-position error moves the clause-final finite verb of a "weil" clause
behind the subject and never cuts at "und". §4.4 also lists "wrong adjective ending": the grammar's texts contain no attributive
adjective (adjectives are predicative), so that type is never applicable; named, not silently dropped.

**5 Runaway guard (§4.1 "no token cap").** A request is streamed and ended by a content rule, never by a length: a reader request when
30 complete lines in a row add no new fact (the score is a set, so a repeat adds nothing); an S0/S5 request on the corruption pattern
or a line seen three times. Every stop is recorded (`bt_guard`, `arm_guard`) and counted. Trigger: one dev reader call decoded 42,661
tokens in one server slot. The guard stops 0 of 113 legitimate v2 reader outputs on dev; in the
50-item dev run it stopped 3 calls, all on item d013 DE (G, M1, M2: 36 lines, 6 distinct each).

**6 Validity bar unchanged.** The judge counts only if it flags at least 90 % of N per language (§4.4); otherwise H4/H5 stay open (F5).

**7 Dev numbers at the time of this amendment** (50 dev items, reader v2; exact raw → closed): G DE 24 → 34/50, EN 28 → 42/50; T DE
18 → 37/50, EN 27 → 38/50; M1 detected DE 29/29, EN 28/29; M2 recovered DE 11/13, EN 13/13; 0 call errors. Development numbers, not a
test; they show the reader is far from the bar on dev, which C1 (§4.3) will measure on the test reader ceiling.

### Amendment 3 (2026-12-07, written before any model call with it and before any test item; accepted by the coordinator)

Why: on the dev run of 06.12.2026 the instruments were too weak to decide anything (docs/Z17_GATE.md §3). Points 1 and 2 change what is
measured and were asked for by the coordinator. No model has been called with any of this yet. The test data stay sealed.

**1 Grammar: passive where case does not mark the subject.** A German main clause with an accusative object whose two nouns are both not
masculine has two grammatical readings ("Die Datenbank delta liest die Abteilung eta"). Such a clause, and only such a clause, is now
passive ("Die Abteilung eta wird von der Datenbank delta gelesen"; `plan_de.lp`). Dev items: 38 of 300 German texts change, 0 English, all
still rendered with exactly one answer set; the stage-1 suite stays 230/230.
- The participle is not in the lexicon. `z17_lexcheck.py --part2` takes it from the recorded Wiktionary revision. For the sealed lexicon the
  script does this in stage 3, unseen. A verb without exactly one participle stays active.
- Limits: clauses after "weil" keep the active form with subject before object; the reversed reading is far less usual there but not
  impossible. Not every transitive verb has a good passive; the sealed verbs are not looked at for that.

**2 N: only planted errors that are errors (§4.4).** The case error is now made only on an object without a preposition ("wartet auf dem
Rechner" is correct German), and "dem" becomes "den" only before a noun that is no dative plural.

**3 Reader (§4.1).** Two new prompts beside v2, all without any German word of the lexicon:
- v3: one sentence per call, with the whole text as context; the answer is a rule (`H <- B, not N.`) and class lines, under a GBNF; code
  expands it to holds/because/because_not. The target, the score and the unit (the item) are unchanged. Same for every arm and control.
- v3e: v3, and before its answer the reader says the sentence in plain English.
One of v2, v3, v3e is chosen on d001–d050 by rule (`z17_select.py reader`): most closed-exact G and T texts over both languages; a tie
goes to the earlier one. Raw and closed score are the same for v3/v3e by construction.
Guard for v3/v3e: also the same 20 to 200 characters three times running. Still no length limit.

**4 Judge (§4.4).** Prompt and unit unchanged (v2, per sentence). New (v2p): the sentence is flagged when log P(no) − log P(yes) of the first
token exceeds a threshold per language. The threshold is chosen on d001–d050 by rule (`z17_select.py judge`): most planted errors
found among the thresholds that flag at most one of the 50 G texts. The probabilities are those before the output grammar.

**5 M2 gets a number.** F4 says "M2 not recovered" without one. From now on: recovered on at least 95 %, as for M1.

**6 Opening the test set** follows docs/Z17_GATE.md. The registered bars of §5 are unchanged.

**7 Driver.** The registered samples (§4.3, §4.4: M1 200, M2 100, T and N for the judge 300) and C1 are now in `z17_run.py`; until now every
eligible item was run. M2: 100 items, both languages.

**8 Limit of v3/v3e (coordinator).** A rule as the answer mirrors the form of our own sentences (one claim, its reasons), so the reader gets
easier for G than for free text. C1 shows whether that matters: the gate needs C1 under the chosen reader. C1 is also run under the other
readers, after the gate reading and only if the booked window allows it; that is reported and decides nothing.

**9 Conditions of the acceptance (coordinator).** The outputs of `z17_select.py` for all variants, the losing ones too, are committed before
the gate runs. The judge's threshold rests on at most one flagged text in 50, a coarse estimate of a 2.4 % limit, and will probably miss on
the gate; so `z17_select.py` also reports its neighbours (the best threshold for 0 to 5 flagged texts). Read by the coordinator: this
amendment, docs/Z17_GATE.md and z17_gate.py; not read: z17_select.py and the driver.
