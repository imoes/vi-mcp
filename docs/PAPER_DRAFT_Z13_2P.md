# Draft for the VI paper: the Z13-2P paragraph (for session 60)

Status: text for 60. Written 29.11.2026 before any Z13-2P score; result values filled in after the single scoring run (16:41 UTC,
`docs/RESULT_Z13_2P.md`, commit f585c235).
Place: after §5.10, or as its last block ("The same items in other words"). The voice and terms follow §5.10.

---

**The same items in other words (Z13-2P).** Z13 and Z13-2 asked every question in one of 42 template sentences. The generator
copies each goal constant verbatim into the question, so the translating model only had to pick a predicate and copy names. A
post-hoc audit on development found the constants verbatim in 246 of 246 questions. Z13-2P asks how much of the rule path's
advantage survives when the same items are asked in words that do not read the goal atom aloud. It was preregistered and frozen
before any test paraphrase existed (`docs/PREREG_Z13_2P.md`, branch z13, frozen 2dbc0b29 with the hashes of 14 files).

*Paraphrases.* Each of the 490 Z13-2 test items is asked again at two levels:
- **P1:** the predicate in other words, the names verbatim.
- **P2:** P1 plus a surface variant of every name (the full name or upper case), which a fixed normalisation maps back to exactly
  one entity.

A separate model session writes each paraphrase from an intent card. The card holds the language, the names, a register drawn by
seed, and the intent from a fixed glossary. The writer never sees a template, a goal atom, a reference or an answer.

*Checks.* Fixed rules check every paraphrase:
- no word of the gold predicate;
- no word 4-gram of any template, and unigram Jaccard ≤ 0.5 with its own template;
- the names as required, and no other inventory name;
- one question of at most 40 words, with no number outside a name;
- no answer value.

A fresh session that saw neither the cards nor the gold maps each paraphrase back to type and names. A mismatch is rewritten once,
then excluded with its reason.

*Calibration.* The Jaccard bound and the word cap were fixed by a development pilot under a rule stated before the pilot. A
second change came from that pilot: without guidance, writers kept the type's own noun (for example "container") in 59 of 60
cards, which rule 1 forbids. So the writer gets the banned words and template 4-grams. With that list, the residual cards passed
the rules in 116 of 117 cases.

On the test, 980 of 980 paraphrases were accepted after 2 writing rounds, with 0 back-mapping mismatches; no item was excluded.

*Arms.* The large-model arms run on a 35B model, and it also answers the original template questions as its own baseline. So
every comparison is within one model: paraphrase against template on the same ids. The 4B arms are paired with their Z13-2 rows.
Retrieval is held constant: every arm reuses Z13-2's search rows, so T1 measures translation alone and T2 is "end to end except
retrieval".

*Hypotheses.*
- **T1:** goal right on P1 is at least 90 % of the non-excluded items. It is reported next to the template baseline, with the
  prediction that the 35B loses less than the 4B.
- **T2:** the rule path still beats the reader on P1, that is, the clustered CI of S − R_f lies above 0.
- **T3:** the losses split by cause (wrong type, wrong entity, no goal).

**Result** (29.11.2026; 490 of 490 items per level, every arm ≤ 5 % invalid rows):
- **T1 does not hold.** The 35B's rule path got the goal right on 420 of 490 P1 items (85.7 %; template baseline 490 of 490);
  P2 426. The 4B lost nothing: 485 of 490 on P1 against 482 on the template.
- **T2 holds.** S − R_f on P1 is +10.8 points (CI [2.8, 18.9]); P2 +11.2. On the template wording the same difference is +26.9
  (CI [21.1, 32.9]), close to Z13-2's +26.1 with the 27B. For the 4B the difference is +36.2 on P1.
- **T3.** Every loss of the 35B is an abstention (goal none); none of its paraphrased questions led to a wrong goal atom. The
  4B had 5 abstentions on P1, and on P2 6 abstentions and 1 wrong type.
- **Prediction** "the 35B loses less than the 4B": not met, reversed.

*Where the loss is (post hoc, not preregistered; the readings in this paragraph are hypotheses).* All 70 losses are in one of the seven types, counting the containers on a host (30 of
100 right). Rule 1 bans the word "container", so the paraphrases ask for "app instances" or "packaged application instances". In
40 of the 70 rows the 35B first chose the type that counts virtual machines on a server. The fixed check refused it because the
host is not a server, and the model then abstained. The other 30 abstained at once. The other six types stayed at 100 %. That the wording "app instances" is what the 35B read
as virtual machines, and that host names containing "docker" helped it (25 of 54 right against 5 of 46), are post hoc
hypotheses from the same rows; neither was tested. On that
one type the reader got 91 of 100 right, so T2's drop comes from one type's translation, not from solving or retrieval. This
matches the text-to-SQL literature, not the reasoning literature our prediction rested on. Parsers lose 20–30 points when schema
words are replaced by synonyms (Spider-Syn, Gan et al. 2021). Every model in Dr.Spider drops 12.6–21.2 points on column
synonyms (Chang et al. 2023, Table 3); by its appendix, which we read only in summary, Codex drops about as much as a fine-tuned
parser. The 4B's robustness on the same paraphrases is our observation from one
paraphrase set and one run; we do not explain it.

**Notes and limits, named.**
- **The scorer** was written after the freeze and after data collection, before any outcome was opened. It implements the
  prereg's §6 and §6a literally (commit ea3c7d53). It reproduces Z13-2's known difference of +26.12 points on Z13-2's rows before
  touching Z13-2P.
- **The banned-word list moves literalness from the template to our glossary.** With the list, English paraphrases share more
  words with the glossary intent: median Jaccard 0.31–0.41 against 0.14–0.24 without it, in the pilot. T1 therefore measures
  translation from glossary-like wording, not from free wording. Naturalness is not measured.
- **Writer and back-mapper are one model family.** The back-mapping found no mismatch in the pilot (0 of 386), so its power to
  catch a shared misreading is unknown. No person reads a paraphrase; the user decided this ("Nur Modell").
- **The 35B runs with speculative decoding**, which can change greedy output. No repeat was run on it; the user declined the
  proposed check. How much of the abstention pattern a rerun would keep is not measured.
- **The loss sits in our own glossary wording** for one type. A different intent might not trigger the virtual-machine reading,
  so the size of T1's loss is a property of this paraphrase set.
- **The pages come from an earlier copy, read-only.** Its inventory facts were checked byte-identical to Z13-2's before any arm ran.
- **Facts and reference still share one parser.** "Right" means agreement with that parser.
