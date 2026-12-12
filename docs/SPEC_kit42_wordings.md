# SPEC kit42: a table of sentence templates (data only)

You are writing a table of English sentence templates. A program will later fill the templates with names and use the sentences
as a reading test. You do not write that program.

**Where you work.**
- Work only in the empty directory you were given.
- Read nothing outside it except this file.
- Write exactly one file, `wordings42.json`, plus `NOTES.md` if you want to explain a choice.
- Write no code and run no code.
- You do not see the model that will be tested, its training data or any earlier test set. Do not try to imitate them. The point
  of this table is that it is independent of them.

## The eight kinds of fact

| Key | Placeholders | Meaning |
|---|---|---|
| `author` | {S} {I} | Instance {I} made statement {S}. |
| `line_for` | {S} {O} {I} | Instance {I} gives evidence FOR statement {S}, from origin {O}. An origin is an independent source of evidence, for example a measurement event or a family of sources. |
| `line_against` | {S} {O} {I} | Instance {I} gives evidence AGAINST statement {S}, from origin {O}. |
| `closed` | {S} | The view of the evidence about {S} is complete: nothing more will come. |
| `peer_offers` | {S} | A reachable member of the collective announces that it knows something about {S}. |
| `foreign` | {S} | {S} came from another member or another network. |
| `unreviewed` | {S} | {S} has not passed review yet. |
| `source_for` | {S} {R} {K} | An external source {R} of kind {K} speaks FOR statement {S}. {K} is filled with the word `rag` (a retrieval hit) or `web` (a web page). |
| `source_against` | {S} {R} {K} | An external source {R} of kind {K} speaks AGAINST statement {S}. |
| `verified` | {R} {S} | {S} was checked against source {R}, and the passage that says it was found in {R}. |

The names that fill the placeholders look like this: statements `s1`, `s2`; instances `v` … `z`; origins `fam_a` … `fam_d`;
references `url_a`, `doc_b`; kinds `rag`, `web`. They are written exactly like that in the sentence.

## Rules for every template

1. It is one plain declarative English sentence that ends with a full stop.
2. Each of its kind's placeholders occurs **exactly once**, written as in the table (`{S}`, `{I}`, `{O}`, `{R}`, `{K}`). No other
   braces occur.
3. It states its fact and nothing else: no hedge ("perhaps", "it seems"), no extra claim, no conclusion, no reference to another
   sentence ("this", "the same", "it" for a named thing).
4. It never writes code: no parentheses, no underscores outside the names, no words `pos`, `neg`, `line`, `peer_offers`,
   `unreviewed`, `foreign`, `closed`, `verified`, `author`, `source` used as labels. You may use ordinary English words that
   happen to share a stem ("closes", "a source", "verify") when they read naturally.
5. FOR and AGAINST must be unmistakable from the words alone. A reader who knows English must never be unsure of the polarity.
6. Use everyday English, and include verbs a reader might rarely meet in this sense.

## How many

- At least **8** templates for every key.
- For `line_for`, `line_against`, `source_for` and `source_against`, each template uses a **different main verb or verb phrase**
  within its key.
- Two templates of different keys must never be identical once the placeholders are removed.

## Output

`wordings42.json`: one JSON object with the ten keys above. Each value is a list of template strings. UTF-8, `"\n"` line ends.
When you are done, report the sha256 of every file you wrote.
