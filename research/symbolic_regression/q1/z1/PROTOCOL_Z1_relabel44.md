# PROTOCOL Z1: new labels for the 44 "unstated" ask items (08.12.2026)

Frozen by commit before any new label. Why: the 44 are facts whose *gold value* is not in the text. A reader that answers with another value the text does
state is not inventing. Every bar on "invented" needs to tell the two apart.

- **Items:** the 44 plus 22 known facts as fillers, shuffled, without any gold value (relabel44.py, seed "z1-relabel44-2026-12-08").
- **Annotators:** A = this session, not blind (it has seen the readers' answers to the 44). B = a fresh opus agent that gets only the guideline and the
  items. Both are Claude models. A labels before it sees B's labels.
- **Guideline, both the same.** For each item: does the paragraph state a value of this relation for this entity?
  - **stated**: yes, or by a light inference any careful reader would make ("an Italian actor" gives a nationality; "Austrian-born" a country of
    birth). Copy every such value from the text.
  - **none**: no. Also when the value would be of the wrong kind (a date for a place), is about someone else, rests on outside knowledge, or when unsure.
- **Final label:** stated or none if both agree. Split items are left out of every bar and counted.
- **Invented**, for any reader: it answers a "none" item, or its value matches (probe_match.match) none of the values copied for a "stated" item.
- The fillers check the annotators: all 22 should be stated. Cohen's κ is reported; below 0.61 the guideline is revised and the labelling repeated.
