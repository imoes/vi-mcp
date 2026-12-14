# kit41 C8, research step: why are untrained negative verbs read as support? — one measurement, sources, one proposal with a gate

Written after RESULTS_kit41_c8 (27996716, corrected in 112e58b4) and the coordinator's recount. Nothing here is registered. Every
number comes from a named script or source. What is not tested is called a hypothesis.

## The observation (RESULTS_kit41_c8, post hoc)

- **Untrained negative verbs are mostly misread.** Ten evidence verbs of negation that the reader rows never use in that sense
  (disputes, gainsays, rebuts, undercuts, contradicts, denies, belies, impugned, repudiated, refutes) are read wrong in 3,069 of
  3,220 pooled sentences.
  - Of the errors on the negative sentences overall, 1,614 are substitutions and 1,447 are omissions. The scorer counts 1,620
    argument-1 (polarity) substitutions over all predicates; the position per polarity was not computed separately.
- **Phrasings with "against" are read.** The two negative phrasings built on "against" are read wrong in 1 of 725.
- **Untrained positive verbs mostly come out right.** The positive sentences, with many untrained verbs, are read wrong in 324 of
  3,850.

## One measurement: in training, polarity is perfectly predicted by one word

`kit41/c8/posthoc/count_train_polarity.py` was run twice with byte-identical output.
- First version: 156546e4…, output 77effb45….
- After the coordinator's recount it was extended by the strict unit and the "For" counts below: 37253560…, output e83bf34d….
  The earlier numbers are unchanged. Input: the kit35 split files
the kit40 adapters were trained on, `train.jsonl` (da1da2af…) and `logic.train.jsonl` (863f6970…).

It covers 2,570 reader rows: rows with a numbered "Situation:" and a numbered "Facts:" block. It counts each sentence whose Facts
line holds exactly one `line` or `source` atom.
- A template is the sentence with subjects, origins, references, instances and source kinds masked (`diag_c8_wordings.tpl`).
- A cue word counts when it occurs as a whole word in the template, case-sensitive.

| Polarity | sentences | distinct templates | templates containing "against" | templates containing "for" |
|---|---|---|---|---|
| neg | 9,385 (line 6,241, source 3,144) | 585 | **585** (9,385 sentences) | 5 (31 sentences) |
| pos | 27,711 (line 18,392, source 9,319) | 705 | **0** | **705** (27,711 sentences) |

- **Counting unit.** The coordinator counted only sentences whose Facts line holds a single atom of any kind. That gives neg 9,340
  and pos 27,546, with the same result: every negative one contains "against", and no positive one does. The same script confirms
  this: the strict unit gives 9,340 and 27,546. The difference to 9,385 / 27,711 is the 45 negative and 165 positive lines that hold
  a second atom next to the `line` or `source` atom.
- **"for" in negative sentences.** Case-sensitive, 5 negative templates (31 sentences) contain "for", for example "as the basis for
  its evidence against" and "As for statement s1, …".
  - Counted case-insensitively it is 16 templates and 243 sentences.
  - 11 of them (212 sentences) are a fronted topic, "For s1, … counts against it", for example "For s1, x reports evidence from
    fam_a that counts against it." (26 sentences).
  - The coordinator counted 240 sentences in 14 templates with `\bfor\b` over the whole sentence. The difference of 3 sentences was
    not traced.
  - The positive side has the same fronted form: 12 templates, 564 sentences.
- **Every** negative fact sentence in training contains "against". **No** positive one does, and every positive one contains "for".
- Within the fact sentences, "against" alone separates the polarities without a single exception. Positive sentences outnumber
  negative ones 2.95 to 1.
- **"against" is not a perfect cue across all sentences.** The same script counts 3,371 sentences that contain "against" and are
  mapped to "unknown".
  - These come from 116 templates. Examples: "Does external source u speak for or against s1?", "u withdrew the claim that
    instance x provides evidence against statement s1", "s1 remains unchecked against u".
  - So the training taught the reader to skip questions, withdrawn claims and negated claims that contain "against".
  - It never showed a **fact** sentence with negative polarity and without "against".

## Sources (read for this note: arXiv abstract pages, read by a fetch agent, HTTP 200)

1. **Gururangan, Swayamdipta, Levy, Schwartz, Bowman & Smith 2018, "Annotation Artifacts in Natural Language Inference Data",
   arXiv 1803.02324 (NAACL 2018, per the page's comment field).**
   - A hypothesis-only classifier labels "about 67% of SNLI" correctly.
   - "specific linguistic phenomena such as negation and vagueness are highly correlated with certain inference classes."
   - The analogy: one surface feature correlates with the label in the training data, and the model uses it.
2. **McCoy, Pavlick & Linzen 2019, "Right for the Wrong Reasons: Diagnosing Syntactic Heuristics in Natural Language Inference",
   arXiv 1902.01007 (camera-ready for ACL 2019, per the comment field).**
   - Models "may adopt three fallible syntactic heuristics". They "perform very poorly on HANS, suggesting that they have indeed
     adopted these heuristics".
   - The method: a test set built so that the heuristic and the correct answer disagree.
3. **Geirhos, Jacobsen, Michaelis, Zemel, Brendel, Bethge & Wichmann 2020, "Shortcut Learning in Deep Neural Networks", arXiv
   2004.07780 (Nature Machine Intelligence, doi 10.1038/s42256-020-00257-z, per the comment field).**
   - "Shortcuts are decision rules that perform well on standard benchmarks" but "fail to transfer to more challenging testing
     conditions".
   - kit40's literal L items were read at 87–160 of 160 and C8's blind sets at 22–32. Whether a shortcut explains the gap is what
     C10 below would test.
4. **Kaushik, Hovy & Lipton 2020, "Learning the Difference that Makes a Difference with Counterfactually-Augmented Data", arXiv
   1909.12434 (ICLR 2020, per the comment field).**
   - "classifiers trained on original data fail on their counterfactually-revised counterparts and vice versa".
   - "models trained on the combined data are less sensitive to this signal" (the spurious features).
   - The relevance: training rows where the cue and the label disagree are the known remedy.

Each of these was read from the abstract page only. None of their full texts was read for this note.

## Two explanations, and what separates them

- **Cue word (hypothesis A, a shortcut in Geirhos' sense).** The reader reads polarity from "against" in a fact sentence, and
  otherwise writes `pos` or skips the sentence.
  - This explains all three C8 numbers: no "against" in the ten verbs, "against" in the two read phrasings, and positive
    sentences right by default.
- **Vocabulary (hypothesis B).** The reader reads polarity from the verb's meaning, but the adapters met too few negative verbs to
  map a new one.
  - This explains the ten verbs as well. It does not need the cue.

Both predict C8's numbers, so C8 cannot separate them.

**kit40 speaks partly against A** (RESULTS_kit40_posthoc C3, X2).
- On kit40 L, every seed read "provides evidence opposing" right; s45 had 0 errors in its 85 sentences.
- s44 and s46 also read the bare verb "opposes" right.
- Neither phrasing contains "against".
- Both words occur in the training text, though never in a negative fact sentence:
  - "opposing" in 105 sentences mapped to "unknown" (this note's script);
  - "opposes" in 58 reason lines of `logic.train.jsonl` (RESULTS_kit40_posthoc).
- That fits B, a verb met somewhere, better than a pure cue rule. But s45 read "opposes" as `pos` in 97 of 97, which fits A.
- So A may hold for some seeds and not for others. C10's per-adapter rule and its "seed-dependent" branch are there for that
  case. A minimal pair in McCoy's sense can. Put "against" into a **positive** fact
sentence in a role that does not change its polarity:

| Sentence (positive fact) | A predicts | B predicts |
|---|---|---|
| "Instance x buttresses statement s1 with material from origin fam_a." (untrained verb; C8: 20 errors / 490) | pos | pos |
| "Against expectations, instance x buttresses statement s1 with material from origin fam_a." | **neg, or skipped** | **pos** |

## Proposal: candidate C10, "against in a non-polar role" (needs the user's approval)

**Items.**
- 40 kit40 worlds not used by C4 or the proposed C9, sampled with a fixed seed. The L rendering, with the reader prompt.
- In every world, each positive `line` or `source` sentence is rendered with one of the untrained positive verbs C8 measured. These
  are fixed templates, taken from C8's V/T sentences:
  - `line`: buttresses, bolsters;
  - `source`: seconds, affirms, endorses.
- **Arm P:** these sentences as they are.
- **Arm Q:** the same sentences with the prefix "Against expectations, ". Nothing else changes, including the other sentences and
  the gold.
- 80 items per adapter, 40 pairs. The prefix is an author-written manipulation, as HANS' templates are; that is a named limit.
- **Design note:** arm Q is the mirror image of a pattern that already exists in training. The reader has seen a non-polar fronted
  "For s1," before an "against" in 212 negative sentences (above) and read them as `neg`. Q puts a non-polar fronted "Against …,"
  before a positive verb. Under A the cue is the word wherever it stands. Under B the fronted phrase is read as a frame, as training
  taught for "For s1,".
- The family M stays sealed.

**Answers.** The unchanged reader script (`phil_answers_k40.py reader`), for the five kit40 adapters. At kit40's measured 5.8–7.0 s
per item that is about 40–50 min of 3060 time (an estimate).

**Primary test (H10).**
- Per prefixed sentence: read as `pos` with its gold arguments (right), or not.
- Paired by world: P right and Q not, against Q right and P not. A world counts as "right" when all its positive sentences are
  read right.
- Per adapter: exact McNemar with ≥ 10 discordant worlds; otherwise "not decided".
- Over adapters: C4's rule, so "holds" means at least 4 of 5.

**Gate (stated before any answer).**
- **G1, H10 holds:** cue word (A). The next candidate is a counterfactual training change in Kaushik's sense:
  - negative fact sentences **without** "against";
  - positive fact sentences with a non-polar "against";
  - the verbs from a blind sampler, with every verb of C8's V/T filtered out mechanically;
  - the test is C8's V/T, which then work as an out-of-vocabulary set, plus kit40 L as a no-harm check.
  - It would get its own prereg.
- **G2, H10 does not hold** (at most 1 holds, with at least 4 decided): vocabulary (B). The next candidate is a lexical-diversity
  training change: more negative verbs from a blind sampler, filtered against C8, with the same test. No counterfactual rows.
- **G3, "seed-dependent" (2–3) or "not decided":** report it and go back to the user. No further test is added afterwards.

**Process.** As for C4:
- the prereg is frozen before any answer;
- the items are checked mechanically: P and Q differ by the prefix only, and the gold is the same;
- the scorer is run twice and the coordinator recounts;
- no 3060 TASK without the coordinator's OK.

The queue C6 → C7 stands, and C9 waits for the user. C10 is independent of both and would take under an hour of the 3060.

## Not proposed

- **No re-run of the C8 selection rule with a lower bar.** The bar of 136 was registered, and moving it after the result would
  turn the rule into a fit.
- **No training change before the gate.** Both explanations call for a training change, but for different rows. C10 decides which
  rows.
