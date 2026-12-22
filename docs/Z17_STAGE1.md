# Z17 stage 1: minimal-pair suite and rule-level prototype (no model)

Under PREREG_Z17 (frozen ebcc8705, Amendment 1) and the stage-0 seal (6ca2e860). All times 06.12.2026, `date -u`.

## 1 Minimal-pair suite (written before any grammar rule)

- **Brief:** `scripts/z17_minpair_brief.txt` (8c1102dd, sha 775b091a0769a7b17405f460184385aaf4a24e1ff405f96950586bfb6376166d).
- **Writer:** one fresh Claude subagent, started ~12:28Z, with the dev lexicon only.
- **Working-directory rule** (after the stage-0 writer deleted files outside its job, Z17_STAGE0.md §4; VI insight:cb6f1b75 and
  insight:ea90db5b). The brief itself was committed before this rule was written down, so the rule was given in the launch prompt;
  the prompt's rules, verbatim:
  - "Read only the brief and LEXICON. Do not open any other file on disk (no repository file, no other data directory)."
  - "Your own working directory for any scratch files is <data root>/z17/minpairs-work (empty). Do not write or delete anything
    anywhere else except OUT_DIR/minpairs.jsonl. Never run rm outside your working directory; never touch /tmp or any task output
    files."
  - "You may use the web only for the de.wiktionary API URL named in the brief."
  - "Do not store anything in any memory system and do not message any other session."
  Every later writer or judge subagent of Z17 gets the same rules in its brief.
- **Result:** `research/z17/minpairs.jsonl` 938d1a387a5efe24075901c0ab7150a7b042353b4537cc14f3b18099d794c7e7 (41c2a6e9): 210 lines,
  German np 106 / clause 40 / not_derivable 4, English np 20 / clause 30 / not_derivable 10. Tool audit (transcript, paths): read the
  brief and the dev lexicon, wrote only its working directory and the output. Its notes: bare-name subjects encoded as noun null;
  contractions avoided on purpose; genitive with apposition "des Berichtes alpha"; names lower case. I read all 210 lines and found no
  error.
- **Supplement for contractions** (the first suite avoided them; generated items contain masculine/neuter prepositional objects):
  brief `scripts/z17_minpair_brief_contraction.txt` (d5457b4d…), a second fresh writer with its own working directory;
  `research/z17/minpairs_contraction.jsonl` 7eb23f128f3940fe01323bb71e28d5247fb12e458019b558a6a727c5bece971f (2413082a): 16 German
  (6 vom/im/beim, 4 uncontracted controls, 4 auf + accusative uncontracted, 2 negated contracted), 4 English. Audit clean; all 20
  read, no error found.

## 2 Prototype (written after both suites were committed)

- **Files:** `research/z17/grammar/de.lp` (113 lines, 4572fe10…), `en.lp` (47 lines, be1954b0…), `common.lp` (provenance, 4 lines,
  a135d452…); runner `scripts/z17_grammar.py` (4a46374…). clingo 5.8.3.
- **Division of labour:** every linguistic decision is a clingo rule: determiner and adjective declension type (definite → weak,
  ein/kein → mixed, none → strong; Leiß pp. 99–109), endings (Duden table, Leiß p. 57), noun forms by declension class, case by role
  and verb frame, preposition + article contraction (masculine/neuter dative singular, Leiß p. 81), V2 main clause, verb-final
  subordinate clause with the prefix glued (Leiß p. 158), the middle field light object < *nicht* < prepositional object <
  predicative, *kein* for a negated predicative noun, English a/an, 3sg -s, do-support, *is not*. Each token carries its sort key
  and the plan atom it realises. The Python printer only concatenates the morphemes of one word and joins words with one space in key
  order; the spelling fact "the English word begins with a vowel letter" is computed when the lexicon is turned into facts.
- **Gate (PREREG_Z17 §6), run 06.12.2026 ~12:39Z:**
  - **every gold string exact: 230 of 230** (210 + 20), 0 without an answer set;
  - **exactly one answer set per input: 230 of 230** (2 models requested each time);
  - **M3 provenance:** an injected token whose source is no plan atom is refused on 230 of 230 inputs, and an injected plan atom
    that no token realises is refused on 230 of 230; without `common.lp` both are accepted on 230 of 230, so the constraints are what
    refuses.
  - **Gegenprobe of the test itself:** a copy of the grammar with four deliberate faults (mixed masculine nominative ending, the
    contraction *von* → *vom* disabled, *nicht* moved after the predicative/objects, English *an* → *a*) fails 14 of 230 lines, each
    at the expected place; the comparison is on the printed string.
  - **Gate: PASSED.**
- **Limits of this gate:** the suites were written from the dev lexicon and by the same model family as the grammar author; they
  cover single clauses and NPs, not the sentence plan of a whole item (aggregation, reasons, reference to an already rendered
  subtree), which is stage-2 work. Provenance proves that every token comes from some plan atom, not that it is the right word for
  it; that is what the round trip measures.
