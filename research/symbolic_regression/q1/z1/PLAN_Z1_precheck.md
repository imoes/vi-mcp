# PLAN Z1 pre-check: does R3r make enough errors that code can correct? (frozen before any read, 08.12.2026)

Mandate: the user's yes to step 1 of RESULT_Z1_miss.md's proposal (relayed by the coordinator, 08.12.2026 after 22:54 UTC). Not approved, and not done here: training, a new test set.

## Question
Step 2 would train R3r further on its own lists, corrected by code. Are there enough corrections, and are they right?

## Stop rule (as proposed)
| # | condition | outcome |
|---|---|---|
| 1 | fewer than 100 of the 2,000 lists need a correction | STOP, no hand check |
| 2 | more than 10 % of the judged corrections are wrong | STOP |
| 3 | otherwise | GO: step 2 can be put to the user |

If a list is missing, the run resumes unchanged; nothing is counted before all 2,000 are there.

## Terms (precheck.py)
- **One list:** R3r's output for one paragraph.
- **Checked fact:** a TRAIN fact about the paragraph's own entity, not known only from questions that SAFE calls noisy, whose value stands in the paragraph letter for letter, in a sentence with a word for the relation. Only
  the 22 relations whose labels plan B hand-checked; no "Polish" as a birthplace.
- **One correction:** one (paragraph, relation) with a checked fact that the list does not give.
  - **wrong:** a relation with one value by nature (father, mother, dates of birth and death, places, cause of death, country); the list has another value. Code replaces it.
  - **missing:** the list has no value, or the relation can have several (spouse, director, citizenship, …) and the checked one is not among them. Code adds it and keeps the rest.
- **No correction:** the same value in another form (the pipeline's own comparison, TRAIN's other values, Wikidata aliases); a place and the larger place next to it ("Boston", "Massachusetts").
- **"and":** a checked name that the list cuts at "and" is counted apart and does **not** count towards the 100. So are corrections whose value contains "and".

The proposal said "contradicts". A list that leaves out a stated fact counts as contradicting it, because the prompt asks for every fact. **This decides condition 1:** on spent questions, only 30 of 2,842 lists hold a wrong value in this
narrow sense, 134 a missing one. Both numbers are reported.

## Paragraphs (drawn, not read by any model)
- TRAIN questions at random, one of each of the four types in turn, as every Z1 set is balanced by type; their supporting paragraphs, until there are 2,000. Seed z1-precheck-2026-12-08.
- **Left out of TRAIN's 180,675:** 33,843 that occur in DEV or TEST (title, Wikidata id or text), 13,154 that R3r trained on (title or text), 11 duplicates. Pool 133,667. **Overlap of the sample with either: 0.**
- Plan B's training paragraphs stay in: that was another model, and R3r has not seen them.
- 1,909 of the 2,000 have a checked fact, 2,405 (paragraph, relation) pairs in all. **Only 3 checked values contain "and",** so this material can hardly cure that fault, whatever the outcome.
- paragraphs.json 45682406…, facts.json b4c46ebc….

## Run
RTX 3070 host, z1_slot_pre.sh: q1_read_v2.py unchanged (5c6e9c6d…), adapter, image and base model pinned as for fresh7. **About 60 minutes** (fresh7: 2,000 lists in 57.5). Inference only, one 0.6B model in float32; below 8 GB, since fresh7
ran on the same card the same way. Output unread to the coordinator with its sha256; the coordinator runs `precheck.py count` first.

## Hand check
- **Sample:** 100 corrections at random (all, if fewer), mixed with 50 facts that R3r has right.
- **Reader:** fresh opus agents, one per half, each in its own directory. They get question and paragraph only: no value, not which items are corrections. They name every correct value, or none.
- **Backed:** the reader names every value the code adds and none it removes. What is not backed goes, mixed with as many backed corrections, to a **second judge** (another fresh agent): question, paragraph and one value per item, without
  knowing which side it comes from; yes or no. **Wrong:** an added value gets a no, or a removed one a yes.
- Reported: controls not backed, and backed ones the second judge rejects, as the check's own error. Reader and second judge are one model family and count as one opinion.

## Reported, decides nothing
Corrections by relation; those where the list has nothing for the relation (S1 already asks its second reader there, so they help less); and which corrections the untrained second reader gives too (`confirm`), with their share wrong.

## Forecast (estimate, from a dry run of the same code on the spent sets fresh6 and fresh7)
- There: 164 of 2,842 lists to correct (5.8 %); 114 of them confirmed by the untrained reader; 13 cut at "and". I read them all: roughly one in six corrections looked wrong, fewer among the confirmed ones.
- **Condition 1 passes with about 85 %, condition 2 with about 20 %. GO: about 1 in 6.** I did not tighten the rule further: the cleaner variant (only confirmed ones) would on the dry run's rate give about 80 lists, below 100.

## Limits
One sample, one reader adapter. A GO says that material exists, not that training helps. The rules for relations and demonyms were set after reading the dry run; nothing of the 2,000 was seen by a model.
