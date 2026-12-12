# Your task: answer questions from short texts
Each item has a question and a few paragraphs. Use only these paragraphs, not what you know. Work item by item; write no program that decides for you.

For each item give:
- `answer`: the shortest full answer, in the words of the text: a name, a place, a date, a country, "yes" or "no". No sentence. Where a question asks for a country and the text has only the adjective ("Swedish"),
  give the country. **If the paragraphs do not give the answer, write "".** Do not guess.
- `quote`: the words of the text that your answer rests on most (at most 25 words, copied exactly), or "".

"X-in-law", "grandfather" and similar words have their usual meaning: the mother-in-law is the mother of the husband or wife.

Read every part file you are given, and for each write one file of the same number: a JSON list of {"n": ..., "answer": ..., "quote": ...}, one entry per item. Stay inside your directory, delete nothing, open no
other file.
