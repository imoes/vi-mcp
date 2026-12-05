# SPEC kit41: an independent world sampler and renderer (frozen with PREREG_kit41_c8)

You are writing a test-set generator for a reading task. Work only in the empty directory you were given, and read nothing
outside it except this file. Use Python 3 and its standard library only. No network access is needed.

A **world** is a small set of facts about one to three statements. Your program draws **320** worlds and writes each one twice as
English sentences:
- once **literally**, one sentence per fact;
- once in **one multi-fact family M**, a sentence-building pattern of your own design that puts several facts into one sentence.

A model later reads the sentences and must recover the facts. You do not see that model, its training data or any earlier test
set, and you must not try to imitate them. The point of this generator is that it is independent of them.

## 1. Facts

Every fact is one of the 8 predicates below. Arguments come from fixed name lists (§2). A fact is written without spaces, for
example `line(s1,pos,fam_a,x)`.

| Predicate | Meaning |
|---|---|
| `author(S,I)` | Instance I made statement S. |
| `line(S,P,O,I)` | Instance I gives evidence of polarity P (pos = for, neg = against) about statement S, from origin O. An origin is an independent source of evidence, for example a measurement event or a family of sources. |
| `closed(S)` | The view of the evidence about S is complete: nothing more will come. |
| `peer_offers(S)` | A reachable member of the collective announces that it knows something about S. |
| `foreign(S)` | S came from another member or another network. |
| `unreviewed(S)` | S has not passed review yet. |
| `source(S,P,R,K)` | An external source R of kind K (rag = a retrieval hit, web = a web page) speaks for (pos) or against (neg) statement S. |
| `verified(R,S)` | S was checked against source R, and the passage that says it was found in R. |

## 2. Names

- statements: `s1`, `s2`, `s3`. A world with N statements uses s1 … sN.
- instances: `v`, `w`, `x`, `y`, `z`.
- origins: `fam_a`, `fam_b`, `fam_c`, `fam_d`.
- references: `url_a`, `url_b`, `doc_a`, `doc_b`.
- kinds: `web`, `rag`.
- polarities: `pos`, `neg`. In sentences these are never written as "pos" or "neg". Express them in words.

## 3. Worlds

1. A world has 1, 2 or 3 statements.
2. Every statement has **exactly one** `author` fact.
3. Each statement has 0–4 `line` facts and 0–2 `source` facts.
4. `closed`, `peer_offers` and `foreign` occur at most once per statement.
5. `unreviewed(S)` only if `foreign(S)` is in the world.
6. `verified(R,S)` only if the world has a `source(S,_,R,_)` fact with the same R and S.
7. No fact occurs twice in a world. No two of the 320 worlds have the same fact set.
8. You choose the probabilities, within these limits:
   - each of 1, 2 and 3 statements must occur in at least 20 % of the worlds;
   - each of the 8 predicates must occur in at least 20 % of the worlds;
   - both polarities must occur for `line` and for `source`.
9. Draw everything from `random.Random(4101)`. Running the program twice must give byte-identical output.

## 4. Sentences

These rules hold for both renderings:
- A sentence states only facts of its world, and every fact of the world is stated exactly once in the rendering.
- Every identifier of a fact that a sentence states (statement, instance, origin, reference, kind) appears **verbatim** in that
  sentence. So no pronoun and no other reference to an earlier sentence stands in for a name.
- A sentence says nothing beyond its facts: no hedges, no extra claims, no conclusions.
- Predicates are never written as code: no `line(`, no `peer_offers`.
- Every sentence ends with a full stop.
- The order of the sentences within a rendering is shuffled with the program's random generator.

**Literal rendering: one sentence per fact, with a wide vocabulary.**
- For every predicate, write a list of at least **6** different plain declarative wordings.
- For `line` and for `source`, write at least **5** wordings that express "for" and at least **5** that express "against". Each
  must use a different verb or verb phrase. Use everyday English, including verbs a reader might rarely meet in this sense.
- Draw each sentence's wording uniformly at random from its predicate's (and polarity's) list.

**Multi-fact family M.**
- One sentence-building pattern of your own design, applied to every sentence of the M rendering.
- Every sentence states **2 or 3** facts. Only a world with a single fact, or one leftover fact that cannot be combined, may have a
  one-fact sentence.
- Describe the pattern in `FAMILY_M.md`: one paragraph and two example sentences.

## 5. Output

Write these files into your directory:
- `gen_kit41.py`, the program. `python3 gen_kit41.py` writes the files below.
- `worlds_kit41.jsonl`, 320 lines, one world per line, in world order:

  ```json
  {"world": 0, "facts": ["author(s1,x)", "line(s1,pos,fam_a,y)", "closed(s1)"], "family": "M",
   "literal": [{"text": "…", "facts": ["closed(s1)"]}, …],
   "heldout": [{"text": "…", "facts": ["author(s1,x)", "line(s1,pos,fam_a,y)"]}, …]}
  ```

  - `facts` is sorted.
  - In `literal` every entry has exactly one fact. In `heldout` every entry has 1–3 facts.
  - Across each rendering's entries, the facts are exactly the world's facts, each once.
- `WORDINGS.md`: the literal wording lists of §4, per predicate and polarity.
- `FAMILY_M.md` (§4).
- `REPORT.json`: counts per statement number, per predicate (worlds containing it), per polarity, the number of sentences per
  rendering, and the number of M sentences by facts per sentence.
- `README.md`: the command, and the sha256 of `worlds_kit41.jsonl` that your run produced.

Write files with "\n" line ends and UTF-8. Do not edit `worlds_kit41.jsonl` by hand. When you are done, report the sha256 of
every file you wrote.
