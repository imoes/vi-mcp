# Z17 stage 0: definitions, lexica, items and the seal

Under PREREG_Z17 (FROZEN at ebcc8705, sha 67a23bf7…). This file fixes what the frozen text left to stage 0, **before any grammar
rule exists**: the derivation definition (O4), the item generator, the lexicon schema and quotas, and the seal of the test split. No
model is used in stage 0. All times are from `date -u`.

## 1 Derivations (O4, decided before any grammar rule)

**Read in full before this decision** (reader subagent, 06.12.2026, own download directory): Cabalar & Muñiz, "Model explanation via
support graphs", TPLP 24(6):1109–1122, 2024 (doi 10.1017/S1471068424000048, open access, 14/14 pages) and its arXiv version 2310.01626
(15/15); xclingo 1, ICLP 2020 TC, EPTCS 325 pp. 124–136 (13/13); xclingo 2, "Explanation Graphs for Stable Models of Labelled Logic
Programs", ASPOCP 2023, CEUR Vol-3437 (19/19); the xclingo2 README (204 lines).

**The frozen rule** (PREREG_Z17 §3.1, §9 O4): own transformation unless xclingo or Cabalar & Muñiz give a checked tree for free.
- xclingo gives text trees rendered in Python with its own label language, no selection or minimisation of explanations
  (ASPOCP 2023 p. 13; TPLP p. 1121), and filtering (mute, forget) that changes the graph. It does not give what the grammar needs (one
  tree per atom as ASP facts).
- Cabalar & Muñiz give the **definition** and a **checking encoding** x(P,I) (TPLP p. 1117, eqs. 3–9; sound and complete, Thms. 4–5),
  but no selection of one explanation (p. 1121: preferences are future work).
- **Therefore: own transformation**, following their definitions and checked by their encoding.

**Definition used** (`scripts/z17_stage0.py`, `derive` and `check_explanation`):
1. **Supports.** Each generated rule k gets a companion `z17fire(k,(V1,…,Vn)) :- body.` over the rule's variables in order of first
   occurrence. Its true ground atoms in the answer set I are the ground rule instances whose body is true in I (SUP(P,I,p), TPLP
   pp. 1110–1111). A ground instance's label is (k, its ground arguments): injective per ground rule, as TPLP p. 1117 suggests (line
   number plus free variables). Facts are labelled `fact`.
2. **Levels.** level(a) = 0 for facts; otherwise the first step i at which a ground instance with head a has all its positive body
   atoms at levels < i (the immediate-consequence operator of the reduct P^I; default negation is evaluated against I, a classically
   negated atom `-q(x)` is an ordinary atom of I). Every atom of a stable model of these normal programs gets a level; the generator
   refuses an item otherwise.
3. **Selection.** support(a) = the smallest label, by (k, ground arguments), among the instances with head a whose positive body atoms
   all have a **smaller level** than a. This is the clarification of the frozen words "minimised lexicographically by label": the key
   is (level, label), not the label alone. A label-only choice per atom can pick a cycle through a positive loop (p ← q, q ← p,
   p ← r, q ← r, r: the cyclic support graph of TPLP p. 1116); the level key makes every selection acyclic by construction.
4. **Check.** Every selection is checked by x(P,I) with the selected labels forced as constraints; satisfiable = the selection is an
   explanation (Def. 1: injective total labelling, supports with exactly the positive body as incoming edges, acyclic). A failed check
   stops the generator. The selftest also proves the checker refuses the cyclic graph of the loop case above.
5. **Proof tree** of an atom = TPLP Def. 3 over the selected labels; a subproof that occurs twice is the same subproof (p. 1113).
6. **Default negation (declared extension).** Default-negated body literals produce no edge in Cabalar & Muñiz (p. 1120). We record
   them with the selected support (`neg`) and render them (PREREG_Z17 §3.1) as `because_not` targets.

## 2 Items

- **Program forms** (each rule one of A–H; P, Q properties, C a class, R, S relations):
  A `P(X) :- C(X), Q(X).` · B `P(X) :- C(X), not Q(X).` · C `P(X) :- R(X,Y), Q(Y).` · D `R(X,Y) :- S(Y,X).` ·
  E `R(X,Z) :- R(X,Y), R(Y,Z).` (recursion, positive loops) · F `P(X) :- R(X,Y), R(X,Z), Y != Z.` ·
  G `P(X) :- C(X), -Q(X).` (classical negation) · H `R(X,Y) :- S(X,Y), Q(Y).`
- **One item:** 2 classes, 3 properties and 3 relations drawn from the lexicon; 3–5 entities, each with one class fact; 3–8 further
  facts (60 % relations; properties 30 % classically negated); 3–6 rules whose bodies prefer heads of earlier rules (chains). Kept
  only with exactly one answer set (classical negation consistent) and at least one derived atom.
- **Shown atoms:** one atom of maximal level plus 0–2 other derived atoms.
- **Rendered atoms and target** (PREREG_Z17 §4.1): the shown atoms, every atom their proof trees reach, and the class atom of every
  entity named in them (the text names an entity by its class noun, §3.1). Target: `holds(A)` per rendered atom, `because(H,B)` per
  positive edge, `because_not(H,N)` per default-negated literal of a selected support.
- **Strata** (reported, not gated): proof-tree depth of the shown atoms (1, 2, 3+), default negation present, classical negation
  present, two named entities sharing a class noun.
- **Seeds:** `z17/dev` (300 items, entity names alpha…theta), `z17/test` (600 items, names kappa…psi); Python `random.Random` seeded
  with the first 16 hex digits of sha256(seed). Deterministic (the selftest generates twice and compares).
- **Selftest** (`python -I scripts/z17_stage0.py selftest`, a fixture lexicon with nonsense names, no real lexicon): the loop case,
  the checker's refusal of the cycle, determinism, and the strata of 40 fixture items.

## 3 Lexica

- **Brief:** `scripts/z17_lexicon_brief.txt` (commit e47dfcf9, sha 0e683e98…): quotas, schema, de.wiktionary revision ids, the
  disjointness rule, the arm-T template sentences, and a report that names nothing of the test lexicon.
- **Writer:** one fresh Claude subagent (the same family as the grammar author, PREREG_Z17 §3.2, §8) writes both lexica in one run, into
  two directories; the grammar author reads only the dev file. The test file is checked by `check-lexicon --quiet --other DEV`, which
  prints only error classes and counts.
- **Schema completion (named):** the frozen §3.2 lists the noun and verb features; for adjectives it names none. Stage 0 fixes them as
  the predicative form and the attributive stem (`attr_stem`), and for nouns adds the dative plural (`dat_pl`) to the frozen list.

## 4 Seal

The test lexicon and the test items stay in a write-protected directory outside the repository until stage 3; before that, only their
sha256 and the counts printed by the scripts are seen. All times 06.12.2026, `date -u`.

**Seal files:** `docs/Z17_STAGE0_SEAL_DATA.sha256` (check from the internal data root that holds z17/ and z17-sealed/) and `docs/Z17_STAGE0_SEAL_REPO.sha256` (check from the repository root); split at the coordinator's request from the first seal file of 6ca2e860, which mixed both roots. Same hashes.

**Scripts:** `scripts/z17_stage0.py` 887afdeeb6d2be901b3cd9516752a03850add3bb0050d1380444510c2174cfa4 (generator as committed at
f1714854 plus nothing; selftest passed at ~12:12Z); `scripts/z17_lexicon_brief.txt` 0e683e98… (e47dfcf9).

**Lexica** (writer subagent, finished ~12:26Z; checked by `check-lexicon`, both valid, 30 entries each, 0 overlaps of predicates,
German lemmas or English words):

| file | sha256 | seen by the grammar author |
|---|---|---|
| dev lexicon (copy in `research/z17/lex_dev.json`) | a5328db07b26c1fa0ad5948dd5e1e38d82b80a71cfa8aec8b2ea5f61bb0f48e7 | yes |
| test lexicon (sealed) | 060f72a65b887a151e52c79344476934a6147cd86285e8e5a66b47cc52cf1b1f | no: counts and check result only |

Counts reported by the writer, both lexica: nouns 11 (masculine strong 3, weak 2, feminine 3, neuter 3; 6 plural endings; 0 spelled
the same in both languages); adjectives 6 (1 with a differing attributive stem); verbs 13 (acc 3 with 1 vowel change, dat 2, prep+dat
2, prep+acc 2, sep_prep 2, sep_acc 2). Sources the writer named for forms outside the wiktionary overview tables: `pres_3pl` = the
infinitive without its prefix, checked against the rendered `Flexion:` page; `attr_stem` = the comparative minus "-er" (else the
lemma); `gen_sg` = the first listed genitive singular.

**Items** (generated 12:27:14Z–12:27:15Z; every selection checked by x(P,I); a second generation of each was byte-identical):

| file | seed | n | sha256 | depth 1 / 2 / 3+ | default neg | classical neg | shared noun | median target size |
|---|---|---|---|---|---|---|---|---|
| dev items | z17/dev | 300 | cda5cf6d141fcd2a588451d7f8a3f11da4506e60283649819e4f8960f716d248 | 181 / 76 / 43 | 99 | 25 | 183 | 9 |
| test items (sealed) | z17/test | 600 | a24c3e33715f0a79697253f0fe7e621e751fcddebfd01f05cb7d85ce8d1d281b | 323 / 177 / 100 | 190 | 46 | 374 | 10 |

**Events (named).**
- The writer worked in the shared session scratchpad, not in a directory of its own, and deleted its working files there afterwards
  (checked: none left). It also ran `rm -f` on the session's background-task output files (`tasks/*.output`). These are links to
  transcripts; the transcripts themselves are intact under the session's `subagents/` directory, so nothing of the record was lost.
- **Tool audit of the writer** (from its transcript, by path prefix only, so that no test content was read): it read the brief and
  its own background command outputs; it wrote the two lexicon files and scratch files; it fetched de.wiktionary pages. No other
  repository file was read.
