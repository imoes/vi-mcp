# PREREG Z1 ask probe (step 0): does today's reader know the fact when it is asked for it? (08.12.2026)

Frozen by commit and PREREG_Z1_ask.sha256 before any model call on these items. Mandate: the user's "ja, vorprobe starten" (relayed by the coordinator,
08.12.2026 after 11:26 UTC). **No training. A pass starts nothing: training needs a new yes from the user.**

## 1. Question
R3r lists all facts of a paragraph at once and misses some. Is listing the weakness, or reading? If it is listing, R3r gives the missed value when
the fact is begun for it.

## 2. Items (items_ask.json, built by probe_items.py, seed "z1-ask-2026-12-08")
| set | n | what |
|---|---|---|
| missed | 52 | gold facts of fresh4 and fresh5 that both annotators call stated or inferable and no 0.6B reader wrote (COVERAGE_Z1_v2.md) |
| unstated | 44 | the same source, both annotators: not stated |
| harm | 200 | fresh6, 50 per question type, at most one per question: a gold fact, its string in the paragraph, that R3r's list gives as the only value of that relation, and not on the list's first line |
| plumbing | 20 | fresh6: the first line of R3r's list |

- The first line is kept out of the harm set because its forced text is what R3r wrote itself, so it must come out the same.
- **All items are spent development material, and the two annotators were Claude instances.** The harm set has unlabelled gold facts only.
- Known before the run, from stored reads:
  - In **27** of the 52, R3r's list has no value for the relation. In the other **25** it has another value.
  - In 4 of those 25, the list's value is an accepted alias of the gold value (American / America). The old rule counts them as missed.
  - Two facts occur twice (Al-Walid I's father, Caroline Kennedy's spouse), so 50 are distinct.
  - The harm set is mostly director 53, father 47, date of birth 43, date of death 17, spouse 11.

## 3. Method
- **Form:** q1_read_v2.py's prompt, byte for byte; the answer starts with `relation("Subject", "` and the model writes on. This form alone
  decides; no natural-language question is asked. The subject is the paragraph title without its parenthetical, as in R3r's training.
- **Decoding:** greedy, float32, thinking off, no token cap. It ends at the closing quote; a line end, the end token or a repetition also ends it
  and counts as no value.
- **Readers:** R3r (adapter f94be8b9…, 0 shots) decides. The untrained base (2 shots) is description.
- **Right value:** the rule that put the facts into the missed set (the tokens of one contain the tokens of the other), with two guards: the
  shorter side must hold more than function words, and the value may be at most 6 tokens longer than gold. Beside it, as description: exact
  match after the official normalisation, aliases included.
- **Control:** every missed fact is also asked with another item's paragraph that does not contain the gold string. A value found there
  comes from memory or habit, not from reading.

## 4. Outcome (R3r; the first line that applies)
| condition | outcome | what it means |
|---|---|---|
| a row is missing, or fewer than 19 of 20 plumbing values are identical | INVALID | a technical fault; say nothing about reading |
| found < 21 of 52 | STOP | asking does not bring up the facts: for today's reader, reading is the weakness too. Plan B of the report |
| found ≥ 21, but fewer than 21 without those also found with the wrong paragraph | GUESS | it produces the values without reading them; treated as STOP |
| more than 6 of 200 known facts lost | HARM | asking finds facts but loses known ones; asking must not replace the list. Coordinator and user decide |
| otherwise | GO | propose training (step 1); start nothing |

**Why 6 of 200 (3 %).** 31 more questions are needed and at most 62 are in reach (form, conversion, not read and unclear, without the 13 that fail even
on gold facts). If 50 of them worked, 19 of the 289 right answers could be lost. At about 2.5 facts per question (1,013 triples on 400), that is 2.6 % of
the facts, about 5 of 200. One more is allowed.

## 5. Description only
- Found: distinct facts; where the list had nothing against where it had another value; by either reader; repeats of the listed value.
- **Unstated:** a baseline, no criterion: R3r never saw an empty answer. Is it less sure there? Geometric mean of the value tokens' probabilities,
  closing token left out, and the AUC of missed and of harm against unstated; how often it writes the unstated gold value; how often a reader
  writes "unknown" or the like.
- Harm by relation and type. Every missed and unstated answer and every lost fact is listed.
- SAFE's noise labels (arXiv 2604.01993) for our spent questions, if they are public: a count, no influence on the outcome.

## 6. Prediction (estimate)
- **Found 18 of 52 (13 to 24); GO is unlikely.** About 15 of the 27 where the list is silent, about 3 of the 25 where it has another value:
  greedy decoding will mostly repeat that value.
- Harm: about 8 of 200 lost (4 to 14), so above the bar.
- Wrong-paragraph control: at most 3 found. Unstated: less sure, AUC of harm against unstated above 0.7.

So STOP or HARM is more likely than GO. A STOP near 18 would mean: asking brings up silent facts, but not enough; the 25 with another value are
true misreadings or name variants that asking cannot repair.

## 7. Run
- RTX 3070 host, until 16:30 UTC on 08.12.2026 (the coordinator's slot). z1_slot_ask.sh checks the input hashes, the image id, the adapter's sha256 inside the
  container and the base model's snapshot, and starts only on an idle GPU.
- 2 × 368 short answers, expected under 30 minutes (estimate).
- One run. If a technical fault stops it, it is repeated unchanged, and that is reported.
- Tested before the freeze: probe_ask.py with the base model on CPU on an invented paragraph; probe_score.py on invented answers (GO, GUESS,
  STOP and HARM come out as intended). No item has been given to a model.

## 8. Limits
- 52 facts: one fact is 1.9 points; the exact 95 % interval at 21 of 52 is about 27 to 55 %.
- The bar of 21 and its base of 52 are the ones the user saw; they are kept although 2 facts are duplicates and 4 were read in an alias form.
- A forced beginning presents the question as if the fact existed. It tests knowing, not knowing when to stay silent.
- The harm set is easier than real use: single-valued facts that R3r already reads.
