# DRAFT PLAN Z1: a reader that knows the question (09.12.2026)

**A draft, not a freeze. Nothing is trained or read; the user decides.** Asked for by the coordinator after the user's "recherchiere zu z1. Es gibt eine Lösung". All numbers: CPU, spent sets fresh4 to fresh7 (2,000 questions) and TRAIN.

## In short
- **The candidate is right, and I recommend it,** for chain questions only (compositional and inference). It was never tried.
- **What it must do:** S1 has 953 of 1,000 comparison questions right and 571 of 1,000 chain questions. 80 % needs **647 of the 1,000 chain questions**.
- **It can:** on the gold facts today's program gets 911 of them, and 965 with one name per entity.
- **Expected 78.5 to 82 %; about 2 in 5 for 80 %** with the honest training rows (estimate). That is the best chance any idea has had here.
- **Cost:** one night on the RTX 3070, then a gate on spent questions that can stop it before new ones are used.

## 1. Was it tried? No
| what | what it saw | result | does it rule this out? |
|---|---|---|---|
| goal-directed prompt (Q1 step 3) | a paragraph and the goal's relation names; R1-full, not trained for it | 54.5 vs 57.3 % | no: no question, no training |
| kits R1, R2, R3 as readers | one paragraph, all 34 relations | today's reader | no: question-blind |
| kit R2, way B | question and **facts**, no text; trained on 21,579 TRAIN derivations | with the gold facts among others: 84 of 100 compositional, 83 of 100 inference right; with read facts 41 and 51 | no, but it is a hint: a 0.6B model that knows the question picks the right facts in about 5 of 6 |
| ask probe | one relation and one entity; R3r, not trained for it | 19 of 52, STOP | no |
| plan B | the same; another model, trained on 22,974 rows | 604, untrained 607 | no, but it is the warning (section 7) |
| RAG runs | one paragraph, question-blind | – | no |

## 2. Which TRAIN questions may be used?
**Rule:** draw the future test first (ids only, nobody reads it). Then drop every TRAIN question that shares a gold paragraph (Wikidata id, title or text), a pair of linked entities or its wording with **the test or any of the 3,600 spent questions.** The
pipeline gets only gold paragraphs, so distractor contexts need not be excluded.

| questions left (SAFE's noisy ones out) | compositional | inference | comparison | bridge_comparison |
|---|---|---|---|---|
| all of TRAIN | 71,989 | 4,290 | 50,410 | 33,313 |
| **this rule** | **46,080** | **2,791** | 49,279 | 11,036 |
| no gold paragraph of any DEV question | 33,046 | 2,000 | 47,714 | 4,897 |
| no gold title in any DEV or TEST context (the coordinator's count, noisy ones out) | 23,696 | 944 | 43,558 | 1,992 |

Counted with a stand-in test of 800. The gate sets stay clean too. 649 inference questions of DEV are unused, so there is material for three tests of 200.

## 3. Today's program on the gold triples
| type | right today (S1) | on the gold triples | on them, one name per entity |
|---|---|---|---|
| compositional, 500 | 261 | 464 | 481 |
| inference, 500 | 310 | 447 | 484 |
| comparison, 500 | 475 | 494 | – |
| bridge_comparison, 500 | 478 | 491 | – |
| all 2,000 | 1,524 | **1,896 = 94.8 %** | 1,950 |

- **The 104 misses:** no answer 68, no goal template 19, a template of another type 8, another answer 9. Most "no answer" cases are 2Wiki's own two names for one person ("King Juan Carlos", "Juan Carlos I").
- **So the training targets get one name per entity:** the second triple's subject is written like the first one's object, the first subject as in the question. That is the last column.
- **Format:** R3r's own lines, `father("Subject", "Object").`, read by the same parser; the program runs unchanged. For chain questions the new triples must stand **alone:** merged with today's lists, even the gold triples lose (1,881).
- **What stays for the program:** in all 1,000 chain questions the answer is the second triple's object. The program joins the names and applies the kinship rule, but the model decides the answer. The user should know that.

## 4. The 196 misses on fresh7
| class | gold answer is a string in the gold paragraphs | yes/no |
|---|---|---|
| read, 67 | 64 | 3 |
| gold or form, 64 | 61 | 3 |
| text, 41 | 41 | 0 |
| derivation, 24 | 23 | 1 |

- **Every answer stands in the paragraphs.** So code can check each value the model writes: not in the paragraphs means dropped, and S1 answers instead. On TRAIN this costs 57 of 46,080 compositional questions.
- **All 41 "text" ones would be guesses:** the word is there, the fact is not ("Where did he die?" – "Hollywood", named only for his stardom). The blind strong reader got 1. A model trained on 2Wiki's triples would learn to take the only place in sight.

## 5. The honest variant
| training rows | compositional | inference | what it teaches |
|---|---|---|---|
| **stated:** every value in a sentence with a word for its relation, in its subject's own paragraph | 38,478 | 1,716 | to read |
| **all:** every triple | 46,080 | 2,791 | to read, and to guess where the text is silent |

**I recommend "stated".** Z1 is "reading: text → clingo facts"; a model that learns to guess may reach the number and miss the goal. It costs perhaps a point (estimate). Reported beside: how many of the 41 text questions it answers with the gold value. That
counts its guesses.

## 6. Cost on the RTX 3070
| step | size | time (estimate) |
|---|---|---|
| training, LoRA rank 64, float32, 2 epochs | 14,000 compositional + the 1,716 inference rows twice: about 17,400 rows | **about 4 hours** (measured for such rows: 2.55 per second at 520 tokens) |
| gate: the 1,000 spent chain questions, one short answer each | 1,000 | about 25 minutes |
| fresh test of 800, today's readers included | 800 | about 3 hours (fresh7: 2 h 50) |

**Gate:** at least 660 of the 1,000 spent chain questions right (with S1's 953, that is 80.6 % of 2,000). Below that: stop, no new questions are used. Training and gate fit into one night.

## 7. What I expect, and why it could fail
My sum for fresh7's chain questions (S1: 221 of 400; 257 needed): wins half of the read and derivation errors, a third of the form ones and a tenth of the text ones, about 65; loses an eighth of the 221, as the blind strong reader lost 5 of 40 controls,
about 27. Result 259, **right on the line.**

**The strongest reason against it: plan B.** A question model trained on 22,974 TRAIN rows was no better on new questions than the untrained one. What differs now: it sees the whole question and both paragraphs at once, and it learns 2Wiki's spelling. Plan B saw
one fact and one paragraph.

Other risks:
- Only 1,716 inference rows, and half of the chain questions are inference.
- If it simply learns to answer, "reading" has become answering.
- All of Z1 gets only the matching paragraphs.

## 8. A small code gain, found on the way (surface_count.py)
When several names are joined to one person, the program prints the first one it saw: R3r had read "Stephen King" in the mother's paragraph, the program answers "Stephen". **Printing the name as the second paragraph gives it wins 9 of 2,000 and loses none** (8 of them on fresh7,
where the idea comes from; 1 on the other 1,200). Worth keeping; not a way to 80 %.

## Better candidates?
I see none. A question-aware extractive model would train in half an hour, but it gives a span, not facts; the program would have nothing to derive.

## Files
qread_counts.py (rows, gold, canon, miss), surface_count.py; ~/Dev/data/z1/qread.
