# Your task: does the text state these facts?
Each item has a question, a few paragraphs, the expected answer, the facts [subject, relation, value] it is meant to rest on, and an answer that some system gave. Use only the paragraphs, not what you know.
Work item by item; write no program that decides for you.

For each fact, in the order given, exactly one label:
- `stated`: the paragraphs say it. A pronoun, another spelling of the same name, an adjective for a country ("Swedish" for Sweden), or the same fact from the other side ("A is the son of B" for B, child, A) is enough.
  For a place, the value must be written as part of the place ("Del Norte, Colorado" states both).
- `inferable`: not said, but a careful reader would conclude exactly this value from the paragraphs, with no outside knowledge.
- `other`: the paragraphs give a different value for this relation of this subject, and not this one.
- `not_stated`: neither the value nor another one can be had from the paragraphs.

Judge each fact by itself; that another fact is missing does not matter. Countries of films, songs and people count as stated if an adjective or the place says so.

For the given answer, compared with the expected answer, exactly one label:
- `same`: the same person, place, thing or date, written differently (or equal).
- `part`: a place or time at another level: the town for the state, the year for the date.
- `different`: something else.
- `none`: no answer was given.

Read every part file you are given, and for each write one file of the same number: a JSON list of {"n": ..., "facts": [one label per fact], "given": ..., "why": "at most 15 words"}, one entry per item. Stay inside your
directory, delete nothing, open no other file.
