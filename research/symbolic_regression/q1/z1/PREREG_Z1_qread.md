# PREREG Z1: a reader that knows the question – training and gate (09.12.2026)

Frozen by commit and PREREG_Z1_qread.sha256 before any training step. Mandate: the user's "ja, training und prüfung starten" (relayed by the coordinator, 09.12.2026). **Released:** training both arms, the gate on 1,000 spent chain questions, reading-only controls.
**Not released:** the fresh test, a question-blind twin, other models or cards. Background: DRAFT_PLAN_Z1_qread.md.

## 1. Question
Today's reader does not know the question. Does a 0.6B model that sees the question and its gold paragraphs, and writes only the two facts it needs, bring chain questions (compositional, inference) from 57 to 66 %?

| arm | model | output | role |
|---|---|---|---|
| **N** | Qwen3-0.6B, new LoRA adapter | two facts; today's program answers from them alone; where it gives no answer, S1's answer | **decides** |
| T | deberta-v3-base-squad2 | a span; where it gives none, S1's answer | comparison: what knowing the question is worth without facts |
| S1 | today's best | – | 571 of 1,000 |

**What the user was told:** in these questions the answer is the second fact's object. The program joins names and applies the kinship rule, but the model decides the answer.

## 2. Training rows (qread_rows.py, seed z1-qread-2026-12-09): 17,225
| kind | compositional | inference |
|---|---|---|
| both facts | 9,500 | 2,571, each twice |
| **no link:** the second paragraph is replaced by one about another entity with the same relation; target: the first fact alone | 2,398 | 185 |

- **No overlap:** the 800 ids of a possible fresh test are drawn (seed q1-fresh8-2026-12-09, dev_fresh8_800.json d471df7f…, unread). Every TRAIN question is left out that shares a gold paragraph (Wikidata id, title or text), a pair of linked entities or its
  wording with these 800 or the 3,600 spent questions. Counted afterwards over the rows' own questions: 0 ids, titles, texts, wordings. The paragraphs put in for "no link" come from the same filtered questions.
- **Only stated values:** both stand in their subject's own paragraph, letter for letter, in a sentence with a cue word of the relation; SAFE's noisy questions out. **The rule is not perfect:** on fresh7 it lets through 15 of 43 facts that the judge called not stated (and 363 of
  373 stated ones). So the model can still learn some guessing.
- **"No link" rows, 15 %:** so that it learns not to write a second fact about the wrong person. Control (a) is of another kind (section 5).
- **Prompt** (qread_rows.prompt): the gold paragraphs as "title: text", in the order of the question's ten paragraphs, not of the hops; the question; "Write the two facts that answer the question as lines relation("Subject", "Object"). using only these relations: … Leave out a
  fact that the text does not state. Nothing else." System message as R3r's.
- **Target:** R3r's notation, one name per entity: the first subject as in the question, the second subject as the first object. At most 6,000 characters per row; the longest has 1,680 tokens.
- T: the same questions; the second value as span, "no link" as no answer; 3 % of the questions held out for its log.

**Correction of the draft:** it gave 38,478 and 1,716 usable stated questions, because it matched subjects by name. By Wikidata id, and with the fresh ids left out, it is 43,062 and 2,571.

## 3. Training
| | N | T |
|---|---|---|
| code | training_runtime.py as for R3r; qread_train.py only switches checkpoints off | planb_train.py unchanged |
| setting | LoRA rank 64, float32, batch 1, learning rate 2e-4, seed 42 | learning rate 2e-5, batch 8, seed 42 |
| length | 2 epochs, 34,450 steps | 2 epochs |

**The model after the last step counts.** Nothing is chosen on any question. Inputs, image and base models are pinned (expected_qread.sha256, z1_slot_qread.sh).

**Smoke run first:** 300 rows, the 40 longest among them, 1 epoch. It must end without an error and within 7 minutes, start included; its memory peak is logged. **If 8 GB are not enough:** rows above 4,500 characters are dropped, the smoke run is repeated, and that is reported.
Any other technical fault: fix, report, start again; nothing is tuned on what is seen.

## 4. Gate (qread_score.py)
**The 1,000 chain questions of fresh4 to fresh7.** Right = official alias EM of N. A fact counts only if its object stands in the gold paragraphs. Greedy, no token cap.

| N right | outcome |
|---|---|
| fewer than 1,000 questions read | UNDETERMINED, the reading goes on |
| at least **660** | PASS |
| fewer | STOP: the reader is not used |

**What 660 implies:** with S1's 95.3 % on comparison questions, about 645 of 800 on a fresh test, where 640 are needed; by chance alone about 2 in 3 to reach the goal. N has seen none of these questions, so it should not fall from here to a fresh set by selection. If it
still fell 3 points, as S1's chain share did from fresh4–6 (58.3 %) to fresh7 (55.3 %), it would be about 633: goal missed. For 4 in 5 it would take about 675.

**T cannot change the outcome.** If T passes 660 and N does not, it is STOP; T is reported, and anything further needs the user's decision.

## 5. Controls, reading only (N's own answer, without S1)
| control | right behaviour | bar | S1 |
|---|---|---|---|
| (a) **47 questions:** in paragraph 1, the bridge person gets another first name ("Bonnie Silverstein" directed it; paragraph 2 is about Elliot Silverstein) | no answer | of those right unaltered (at least 20, else no verdict), at most **a third** still get the old answer | 0 (simulated in its facts) |
| (b) 100 questions without paragraphs | no right answer | at most **20** right | – |
| (c) 87 questions without the first paragraph | no answer | of those right with both, at most **half** still get the old answer | 0 (simulated) |

50 for (a) were drawn and hand-checked by me; three are out because paragraph 2 gives the link away.

**A passed gate with a failed control is called "PASS, reading not shown".** Then the model may be answering rather than reading, and the fresh test is put to the user only with that result in hand. (a) differs from the "no link" rows: there the names share no word, here they share
the surname.

## 6. Order
Reads go unread to the coordinator with their sha256; the coordinator recounts; then I read. The fresh test needs the user's new yes and its own prereg.

## 7. Prediction (estimate)
- Gate: **about 650 of 1,000, between 610 and 690; PASS 2 in 5.** T about the same or slightly higher.
- Controls: (b) holds; (a) is open; **(c) probably fails,** because with only gold paragraphs the second one nearly gives the first fact away.

## 8. Limits
One seed. The gate sets are spent: their misses were read and led to this idea, though no row or setting was fitted to them. Only gold paragraphs. S1's and N's shares are on sets balanced by type.
