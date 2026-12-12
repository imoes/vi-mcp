# kit41 C11, counterfactual cue rows (C10 gate G1) — pre-registration DRAFT 9

**Status: DRAFT 9, not frozen.** Written 2026-12-08T09:25Z (date -u). Draft 8 is 13b7a097 (sha256 d28a4cc4…); it names the earlier ones. New in draft 9: the
run-level rule, a stop after each run, the count of earlier failures, and new estimates. `NOTE_kit41_c11_after_kit42.md` says why.

The user said yes to the follow-up in principle on 07.12.2026. **That allows this draft only.** No wording is written, and nothing is built
or trained, before the coordinator has checked it and the user has said yes to it.

**For the user, four things to know before deciding:**
1. **A usable reader is unlikely: 2 %** (the author's estimate). A confirmed improvement: 45 %.
2. **It may cost about 10 hours instead of 28.** Training stops after the first run if that run is not better than all four old ones.
   The estimate for that stop is 30 %.
3. **It is the last attempt of its kind.** Unless the improvement is confirmed without harm, re-wording training sentences for Qwen3-0.6B ends
   (§ Last attempt).
4. **C11 alone cannot say whether the new verbs or the broken cue did it** (§ Separating arm).

## Last attempt: what ends the approach

**The approach:** re-word training sentences so that Qwen3-0.6B reads wordings it has never seen. **The rule** (GOALS): an approach that fails twice
in a pre-registration ends.

| Earlier attempt | Registered? | Outcome on new wordings | Failure of this approach? |
|---|---|---|---|
| Runs 10, 13, 18, 19 (November): many machine-written wordings | no | 7 → 11, 16, 24, 37 of 40, on wordings held out from the same project's lists | no, and not registered |
| I5 (26.11.): that line of readers on free prose by other writers | yes | 45 of 600; the bar was 580 | **yes** |
| C8 (02.12.): the kit35 recipe on V and T, by a blind writer | yes | 22–32 of 160; the bar was 136 | **yes, read strictly**: its registered question was a selection rule, but every reader failed the bar |
| C7 (07.12.): several facts per sentence | yes | held, at 3–6 % right | no |
| kit42 (08.12.): a shorter kit | yes | seed-dependent | not a wording kit |

**So there are two ways to count, and the user should know both:**
- **Strictly, the approach has already failed twice** (I5, C8), and C11 would not be run.
- **Counting only trainings built to repair it, none has failed yet:** I5 and C8 tested existing readers.

**The author's proposal: C11 is allowed as one last attempt,** because it is not more of the same. C10 showed a concrete defect in the
training data: "against" alone decides the polarity. C11 removes that defect. **But it gets no second try.**

**"Ends" means:** for Qwen3-0.6B, no repair run, no extra seeds, no C11v and no other re-wording kit. Other models and code stay open.

**Also for the user:** on 26.11.2026, after I5, they decided for real free prose that a large model is tried as the reader first, and a new kit only
after that. C11 is such a kit, though for constructed sentences. A test of Qwen4 as the reader of V and T was withdrawn on 07.12. only because it could
not change whether C11 runs; it was never a test of Qwen4 **instead of** C11.

## Question

In kit35's fact sentences, "against" marks every negative one and "for" every positive one (RESEARCH_kit41_c8). In C10, a fronted,
non-polar "Against expectations, " made all five kit40 adapters misread positive sentences that they had read well.

**If neither word predicts the polarity in training, does the reader take the polarity from the verb?**

This is the remedy of Kaushik, Hovy & Lipton 2020 (arXiv 1909.12434; abstract read): rows in which the cue and the label disagree.

## Fit to the project rule of 06.12.2026

| Step | Who |
|---|---|
| Frames and prompts; filters; choosing, rendering and balancing rows; scoring | **code** |
| Test items | none new |
| English sentences with new verbs | **Qwen4 writes**; no program here knows evidence verbs and their polarity |
| Is the polarity unmistakable, is the cue word non-polar? | **a blind Claude agent judges**; code drops what it rejects |
| Reading the situation | **the trained model** |

## Base kit

**kit35** (D1). It was fixed before kit42 was scored: kit42 printed neither "holds, no harm" nor "no effect, no harm".

## Arms

- **C11:** kit35 with fact sentences re-worded in place. Seeds 44, 45 and 46 on the RTX 3060, **in this order**, recipe unchanged.
- **Control:** the four existing kit35-recipe runs of the RTX 3060: s44, s45, s46 and r2s44, the second training at seed 44. run35 and run35s43
  are left out, because they were trained on other GPUs.
- **Separating arm:** only if the user chooses it.

## Decision rules

**The run is the unit, not the item.** Two trainings of one recipe differ so much that a test over items compares two adapters, not two
recipes (RESULTS_kit42).

| Measure | s44 | r2s44 | s45 | s46 | C11's bar, every run |
|---|---|---|---|---|---|
| facts_exact, V + T (of 320) | 57 | T 30, V open | 53 | 59 | above the highest; at least 60 |
| facts_exact, N (of 160) | 82 | 81 | 63 | 66 | **at least 83** |
| harm: facts_exact, kit40 L (of 160) | 160 | 159 | 87 | 159 | harm if every run is below 87 |
| harm: misread positive sentences, V + T | from the scorer | V open | from the scorer | from the scorer | harm if every run is above the highest |

- **The bars are fixed before the first training:** r2s44 answers V (about 20 min), and the scorer prints all bars.
- **Confirmed:** every C11 run is above every control run, on V + T **and** on N. If the recipe made no difference and the runs were
  interchangeable, one of 35 splits would do this: p = 0.029, one-sided, per set. The same runs stand behind both sets, so it is not multiplied.
- **Harm:** every C11 run is worse than every control run, on kit40 L or on misread positive sentences. Two tests give a false alarm in at
  most 5.7 %. **This sees only large harm,** on kit40 L hardly any, because s45 alone has 87. RESULTS must say so instead of "no harm".
- **Usable:** at least 136 of 160 on N in every run, copies removed.

### The stop after each run

**Training ends after the first run, or the second, that does not clear both bars (V + T and N).**
- **It cannot lose a confirmation.** "Confirmed" needs every run above the bar, so after one miss it is out of reach. The error rate does not rise.
- **What it gives up:** a picture of the spread, the harm test, and the vote over three C11 runs (§ Outcomes).
- **What it saves,** if C11 changes nothing: run 1 fails in 66–83 % of cases, and 1.2–1.5 runs are trained instead of 3
  (`futility_c11.py`, N alone).
- **One TASK per seed.** The 3060 gets one seed at a time. The next TASK is written only after the last run is scored and recounted.
- **A run that breaks technically** (crash, full disk, missing answers) is repeated at the same seed, before any of its answers is scored. No
  run is repeated because of its result.

**Descriptive:** C10's 40 prefixed worlds (does the fronted "against" still mislead?), misread negative sentences, sentence classes on V and T,
verdicts (arm 2) on N and kit40 H, unfinished answers.

## Outcomes and next steps

Fixed beforehand. Each next step needs its own prereg and the user's yes.

| # | Outcome | What is claimed | Next step |
|---|---|---|---|
| 1 | a run misses a bar (training stops there) | **not confirmed; no improvement larger than the run scatter was shown. A medium effect is neither shown nor excluded** | **the approach ends.** Proposal: the base kit on Qwen3-1.7B |
| 2 | confirmed, with harm | better on new verbs, at a cost; not a success | **the approach ends.** As row 1 |
| 3 | confirmed, no large harm, usable | the kit reads new verbs better, and well enough to go on | stop training the reader; it becomes Z4's reader |
| 4 | confirmed, no large harm, not usable | the kit reads new verbs better, not well enough | find the cause: C11v, if the user chose it. N is then spent, so any further kit needs a new blind set |

**Added to every row:** the counts of every run beside all control runs; "new verbs and the broken cue are not separated"; usable or not, strict and
with copies removed.

**Changed from the note, for the coordinator to check:**
- **The vote over three C11 runs is gone** (the note's row 4, "V + T only"). With the stop there are no three runs, and the vote on
  08.12. lifted nothing: 69, against 72 for an average single reader.
- **The repair run is gone** (draft 8, harm with a gain), because C11 gets no second try.

## Expectation, stated before any training

**Third estimate, 2026-12-08T09:25Z (date -u), after the vote and the sources below.** All are the author's judgments and decide nothing. RESULTS prints them
beside the outcome.

| | 07.12., draft 8 | 08.12., draft 8's rule | 08.12., run-level rule | **now** |
|---|---|---|---|---|
| Usable | 5 % | 3 % | 3 % | **2 %** |
| At least one trained run usable | 20 % | 20 % | 20 % | **12 %** |
| Confirmed | 40 % | 15 % | 55 % | **45 %** |
| Harm | 45 % | 75 % | 5 % | **5 %** |
| The first run clears both bars | – | – | – | **70 %** |
| Items right on N, typical run | 105 (75–130) | 105 | 105 | **98 (70–126)** |

**Why lower:**
- **The author overrated the vote:** expected about 95, measured 69.
- **In Z12, machine-written wordings carried over only in part:** 94 % on held-out wordings of the project's own lists, 71–77 % on sentences by an
  independent writer (RESULT_Z12_L1_A2; same model size, another task). N is the second kind.
- **The vote does not show what the shared errors are.** C11 repairs only polarity.

**Why not lower still:** the defect is concrete (C10), and once the reader recognises a negative sentence it writes it almost without error
(1 of 725 wrong).

**What "usable" requires:** about 98–99 % of the evidence sentences read right (§ Level). On V and T, s44–s46 read 93–96 % of the positive and
19–24 % of the negative ones.

### What the sources say: does training on new wordings carry over to unseen ones?

**In part. No source found tests unseen verbs at this model size.** Read by two subagents in the arXiv HTML versions; * marks a machine-made
extract or a figure without readable numbers.

*For:*
- **Xu et al., AutoQA, 2010.04806** (semantic parser, about 128M parameters): without machine paraphrases the parser drops from 67.4 to 59.1 % on
  the development set. With them it reaches 62.9 % on the test questions, written by crowd workers.
- **Joshi & He, 2107.00753** (RoBERTa): at equal training size, more kinds of change carry over better*.
- **Tu et al., 2007.06778:** pre-trained models owe their robustness to a few counterexamples in training, and larger models use them better
  (BERT-base 62.5 %, BERT-large 71.4 % on HANS). C11 gives many: two thirds of the sentences.

*Against:*
- **Herzig & Berant, 1908.09940:** a parser trained on paraphrases loses 9 points on questions people wrote themselves.
- **Joshi & He:** trained on one kind of change, the model is worse on others: 55.0 % on negation, against 69.3 % without the change.
- **Huang, Liu & Bowman, 2010.04762:** counterfactual rows are no better than as many ordinary ones, and worse on negation. They are also less
  varied in wording. That is why C11 asks for 12 frames.
- **García-Ferrero et al., 2310.15941** (7B and larger): training on one negation pattern does not carry over to others*.

**For C11:** an improvement is plausible, and the step to 98 % is not. None of the numbers above comes near it on foreign wordings.

## Level: how good, not only better

**Every comparison is printed with its absolute numbers:** right of n for every run of both arms.

**"Usable" means at least 136 of 160 on N in every run, with copies removed by code.** That is C8's bar (0.85). With about 10 sentences per item it needs about
98.4 % of sentences right, if errors were independent. It is a bar for continuing with this reader, not for release.

**Error budget** of the stored C8 answers: V and T, five kit40 readers, 15,830 sentences (`error_budget_c11.py`, post hoc). N was not
read.

| Class of wrong sentence | Number | Share | Who repairs it |
|---|---|---|---|
| negative `line`/`source` | 3,070 | 84.5 % | C11 |
| positive `line`/`source` | 324 | 8.9 % | C11 |
| `verified` written twice, otherwise right | 120 | 3.3 % | **code**: removing copies changes no verdict |
| `closed` left out, always the same test sentence | 71 | 2.0 % | a wider kit |
| `verified` with a wrong extra fact | 32 | 0.9 % | a wider kit |
| `unreviewed` 15, `author` 2 | 17 | 0.5 % | a wider kit |

**Items right of 160 if the classes were fully repaired and nothing else changed (V / T):**

| Adapter | now | only negative | only positive | only duplicates | negative + positive | + duplicates | + `closed` | all |
|---|---|---|---|---|---|---|---|---|
| s44 | 26 / 31 | 134 / 117 | 29 / 33 | 26 / 31 | 147 / 142 | **153 / 149** | 160 / 160 | 160 / 160 |
| s45 | 25 / 28 | 115 / 117 | 25 / 29 | 27 / 29 | 127 / 130 | **144 / 140** | 155 / 152 | 160 / 160 |
| s46 | 30 / 29 | 128 / 124 | 32 / 30 | 30 / 30 | 146 / 147 | **152 / 153** | 152 / 153 | 160 / 160 |
| run35 | 25 / 27 | 119 / 101 | 27 / 30 | 25 / 27 | 152 / 152 | **153 / 153** | 160 / 159 | 160 / 160 |
| run35s43 | 22 / 32 | 97 / 100 | 27 / 33 | 24 / 32 | 121 / 130 | **141 / 149** | 146 / 154 | 160 / 160 |

`closed`, the other `verified` errors, `unreviewed` and `author` repaired alone give at most 2 more items each.

**Full repair is not realistic. How well must the evidence sentences be read?** Expected items right (V / T) if each positive or
negative sentence is read right with the same probability, independently:

| Read right | s44, C11 + code | s45, C11 + code | s46, C11 + code | any adapter, all else right |
|---|---|---|---|---|
| 94 % | 117 / 111 | 110 / 104 | 116 / 113 | 122 / 119 |
| 97 % | 133 / 128 | 126 / 120 | 133 / 132 | **139 / 138** |
| 98 % | 140 / 135 | 132 / 127 | **139 / 138** | 146 / 145 |
| 99 % | **146 / 142** | 138 / 133 | 145 / 145 | 153 / 152 |

Bold marks the first level at which both sets reach 136. s45 needs more than 99 %.

### The nine wordings behind most errors

Nine of V's and T's twelve negative wordings are misread by each of s44, s45 and s46 at least half the time. Those 618 sentences hold
87–91 % of each reader's wrong sentences (found by the coordinator, recounted with `verbs_c11.py`).

**The gold facts are sound.** A blind Claude agent read 115 sentences before any answer, 21 of them in these nine wordings, without a
difference (PREREG_kit41_c8_ITEMS).

What the readers write instead of the negative fact:

| Verb | Sentences | s44 right / pos / unknown | s45 | s46 | Verb in the training text |
|---|---|---|---|---|---|
| gainsays | 83 | 0 / 83 / 0 | 0 / 83 / 0 | 0 / 83 / 0 | never |
| belies | 42 | 0 / 42 / 0 | 0 / 42 / 0 | 0 / 42 / 0 | never |
| denies | 47 | 0 / 0 / 47 | 0 / 0 / 47 | 0 / 0 / 47 | often, but never as evidence |
| disputes | 90 | 0 / 1 / 89 | 0 / 88 / 2 | 0 / 0 / 90 | never |
| contradicts | 88 | 18 / 0 / 70 | 0 / 0 / 88 | 2 / 0 / 86 | never |
| rebuts | 95 | 1 / 93 / 0 | 2 / 80 / 13 | 22 / 48 / 25 | never |
| undercuts | 94 | 1 / 93 / 0 | 1 / 93 / 0 | 1 / 10 / 83 | never |
| impugned | 43 | 0 / 4 / 38 | 0 / 22 / 21 | 0 / 43 / 0 | never |
| repudiated | 36 | 0 / 19 / 16 | 0 / 34 / 0 | 2 / 34 / 0 | never |
| **all nine** | **618** | **20 / 335 / 260** | **3 / 442 / 171** | **27 / 260 / 331** | |
| refutes | 26 | 26 / 0 / 0 | 3 / 23 / 0 | 8 / 0 / 18 | never |
| the two with "against" | 145 | 145 / 0 / 0 | 145 / 0 / 0 | 145 / 0 / 0 | always as the cue |

- **Coverage and cue cannot be told apart in this training.** Every negative evidence sentence in it contains "against"; not one
  negative verb was trained without it. C11v is the arm that would separate the two.
- **"Refutes" shows that the seed matters, not why.** It was never trained, and s44, s45 and s46 read it right in 26, 3 and 8 of 26
  sentences.

## Two kits to choose from (the user's choice, for the coordinator to put)

| | C11 as planned, plus removing copies by code | A wider kit: C11 plus new wordings for `closed` and `verified` |
|---|---|---|
| 3060 time | about 28 h (estimate) | the same, because rows are re-worded in place |
| Qwen4 | 96 calls | 144 calls, still one night |
| Evidence sentences must be read right | 98–99 %, s45 above 99 % | about 97 % if everything else is right |
| What speaks against it | little room for s45 | the base kit already has 333 wordings for `closed` and 228 for `verified`; the `closed` errors all come from one test sentence, so the kit would be fitted to V and T |

**The author and the coordinator recommend C11 as planned.** It already attacks the two largest classes at once, and it already uses lever 1's method:
many new, checked wordings. A next kit could target N's other errors, but only after outcome 4.

**Z12's 0.94 does not carry over as a forecast.** It is the share of whole items solved in another task, after a repair loop. Read as
a rate per sentence, 94 % would leave this reader below 136 even with everything else right.

**Copies and "usable" (agreed with the coordinator on 07.12.2026).** A fact written twice is not an error for "usable". Code removes the
copies (`dedupe_c7.py`), because the solver reads the facts as a set and a copy changes no verdict.
- **This rule was set after C8's errors were seen, and it makes the bar easier.**
- Strict facts_exact stays the measure of both bars. Both counts are reported.

**Limits of the budget.** It describes adapters that already exist; C11's are trained anew. V and T share one sampler's wordings, so
N's errors may be distributed differently.

## Separating arm (the user's choice; not part of C11)

**The problem.** C11's new sentences bring new verbs and break the cue at the same time. A gain could come from the verbs alone.

**The arm, C11v.** The same rows, positions and new verbs as C11, but every re-worded negative sentence carries a polar "against" and
every positive one a polar "for". The cue stays perfect; only the vocabulary grows.
- C11v against control shows what the new wordings do.
- C11 against C11v shows what breaking the cue adds.

**Cost (estimate):** three trainings at 7.5 h plus 4.8 h of answers, about **27 h on the 3060**. Qwen4 writes one more version of each sentence.

| Option | Extra 3060 time | What can be claimed |
|---|---|---|
| a. No separating arm | 0 | that the rows help, not why; C10's worlds hint at the cue, in one position |
| b. Both arms at once | about 27 h | which of the two helps |
| c. C11v only if C11's gain is confirmed on N | 0 or about 27 h | as b, if there is a gain to explain |

The author's recommendation is **c**. The choice is made before the freeze, because b and c need the extra sentence version, and the
C11-against-C11v test is frozen with the rest.

## Rows (`build_c11.py`)

Counts are from `diag_c11_draft.py coverage`, run twice byte-identical on kit35 (train.jsonl da1da2af…, logic.train.jsonl 863f6970…).

| Where a `line`/`source` fact is stated | Amount | How code finds its sentence |
|---|---|---|
| Stage B, numbered situations (formalize, judge, pressure) | 36,886 sentences in 2,563 rows | the line number; the line holds exactly one atom |
| Both stages, read_sentence | 1,154 rows (A 767, B 387) | the row is one sentence and one fact |
| Stage A, formalize (a paragraph, facts in sorted order) | 860 rows | the only sentence that names exactly the fact's arguments |

- A paragraph sentence without a unique match stays unchanged and is counted.
- A stage-B `replay` row gets the same wording as the stage-A sentence it repeats.
- Sentences read as `unknown` stay unchanged.

**Cue cells,** by whole word in any case: **A** "against" only, **F** "for" only, **none**, **AF** both. Today, positive sentences are
F, and negative ones are A or, rarely, AF.

**Target (D2 and D4, agreed), per stage, predicate and polarity:**

| | A | F | none |
|---|---|---|---|
| negative | 1/3, kit35's wording (polar "against") | 1/3, new, non-polar "for" | 1/3, new |
| positive | 1/3, new, non-polar "against" | 1/3, kit35's wording (polar "for") | 1/3, new |

- AF sentences are always re-worded.
- The draw is seeded. It picks the frame first, evenly, and then a template within the frame.

**Unchanged, byte for byte:** every assistant message, and so every training target and the number of steps. No row quotes one of its
numbered fact sentences in its answer (0 of 2,563).

**The builder stops unless:**
- each new sentence names exactly its fact's arguments and lies in its assigned cell;
- all assistant messages and row counts equal the base kit's;
- per stage and predicate, the share of each cell differs by at most 2 percentage points between positive and negative, **counting the
  sentences that could not be matched**.

## Wordings

**Why no example and prescribed frames.** In Z12's first Qwen4 pool, all 217 kept rule sentences contain "link", the noun of the one
sentence the writer was shown (PREREG_CT_Z12_L1B_DRAFT). Herzig & Berant 2019 is that note's source for paraphrases taking over the
style of their seed; it was not read again here.

**Writer: Qwen4,** called by code at night, in a window the coordinator assigns.
- The author sees no reason against it, and one more for it: the training wordings then come from a different model than N's, which a
  Claude agent wrote.
- One request at a time, thinking off, no token cap. The model and build are recorded first; a change during the run stops it.
- Each prompt gives the meaning of the fact, its placeholders, one frame and the cue rule. It contains **no example sentence** and no
  word list from a test set.

**Unit: a set of sentences with the same main verb,** written together:
- `none`: without "against" or "for";
- `cross`: with the other polarity's cue word once, in a non-polar role;
- `own`: with its own cue word in its polar role (options b and c only).

A set is kept only if all its versions pass. So the verb never tells the cells or the arms apart.

**Frames: 12, listed in code,** for each of the four groups (`line`/`source` × for/against). They are described in grammatical terms:
1. active, the one who gives the evidence as subject;
2. passive, the statement as subject;
3. a noun phrase for the evidence as subject;
4. a cleft sentence;
5. the origin or kind in first position (for `source`, the kind);
6. a predicative adjective;
7. an existential sentence;
8. a participial clause;
9. two short coordinated clauses;
10. a phrasal verb;
11. a clause about the truth of the statement;
12. a noun for the role the instance or reference plays.

Two calls of five sets per frame and group make 96 calls. At Z12's 12.1 s per call that is about 20 min; these answers are longer, so
the estimate is under an hour.

**Filters (code; the author reads only counts). A set is dropped if one of its versions:**
1. breaks the placeholder or cue rule, starts with "Against", or contains "expectations" (C10's phrase stays held out);
2. contains a word of the same **family** as a held-out test word (`family_c11.py`, 117 synthetic checks such as denies – denial, all OK).
   - Held out is every word of a `line` or `source` sentence in V, T, N or C10 that occurs in no such sentence of the base kit, in
     exactly that form.
   - A family is a common beginning of 4 letters (3 for short words), with negated and irregular forms. It bans too much rather than
     too little: 60 of the 1,180 words in the base kit's user text would be banned.
   - The code builds the list from 42 held-out words, 28 of them in N, and prints counts only. Nobody reads N's words.
3. equals a base-kit phrasing once names are masked;
4. contains anything but plain English words, placeholders and punctuation (Qwen4 returned corrupted text on 04.12.2026).

In addition, no content word of a prompt may occur in more than a quarter of a group's kept sets. The surplus is dropped by a seeded
draw.

**Judge: a blind Claude agent.** It gets the surviving sentences shuffled, without labels. For each: for, against or unclear? And, if a
cue word is present: does removing it change the polarity? Code drops every set with a wrong or unclear answer.

**Frame count after the filters.** The frame Qwen4 was asked for is not proof of the frame it wrote. So code also counts **skeletons**:
the order of placeholders and function words, with content words masked. Both counts are reported per group.

**Minimum per group: 16 sets, from at least 8 requested frames and at least 8 skeletons.** A group below that gets one more night. If
it is still below, C11 stops before training and goes back to the coordinator.

## Test sets

| Set | Items | Status | Role |
|---|---|---|---|
| V and T | 320 | **development**: C8 decided on both, C7's no-harm and kit42's H1 use T; the author has read the results | bar 1, harm, stop |
| C10 | 80 | **development**: written and scored by the author | descriptive |
| kit40 L | 160 | development | harm |
| **N** | 160 | **blind**: the author has read no sentence of it | bar 2, stop, usable |

- **N can show the effect.** 127 of its 208 negative `line`/`source` sentences do not contain "against" (counted by code).
- **N stays unread** until C11 is scored. Code scores it after each run and prints counts only; nobody
  diagnoses its sentences before the last run is scored.
- Reader answers as before: `phil_answers_k40.py` (25c7b29e…), unchanged.

## Checks before any TASK

- **B1:** the build runs twice, byte-identical; the balance table and the unmatched sentences are reported.
- **B2:** sets dropped per filter and by the judge; frames and skeletons per group; the table's sha256.
- **B3:** the token audit. Target tokens must equal the base kit's.
- **B4:** scorer smoke on synthetic answers, expectations stated first, covering every outcome and the stop after run 1 and after run 2. The
  scorer prints the bars from the control runs and refuses a C11 run whose predecessor missed a bar.
- `check_kit_clean.py` passes. Nothing goes to the 3060 before the coordinator's OK and name scan.

## Time (estimates)

| | RTX 3060 |
|---|---|
| r2s44 on V, before the start | 0.3 h |
| one run: training 7.5 h, 880 answers 1.6 h | 9.1 h |
| stopped after run 1 | **about 10 h** |
| all three runs | **about 28 h** |
| expected, at the estimates above (2.3 runs) | about 21 h |

Qwen4: under an hour of one night.

## Limits

- **The prompt itself names the cue words.** The instruction in every V, T and N item says "for (pos) or against (neg)". C11 leaves it
  unchanged, so the cue words keep their link to the polarity there.
- **The base kit teaches "deny → unknown" 1,025 times, and C11 leaves that as it is.** The labels are correct. The sentences have only 20
  wordings, and the author read all of them (`deny_c11.py`; not a blind check). None gives evidence against a statement.
  - They deny authorship, completeness, a review, a check or a peer's knowledge, or they deny that support exists.
  - The closest two (112 sentences) are of the last kind, such as "The claim that external source u supports s1 was denied by x."
    Denied support is not evidence against.
- **The family filter has gaps:** related words without a common beginning (doubt – dubious), and new combinations of trained words.
- **New wordings are always facts.** Sentences read as `unknown` keep kit35's wording, so a new wording never means "unknown". No test
  here targets that.
- **N comes from kit35's kind of worlds.** It is new in worlds and wordings, not in kind.
- **"Untrained" is measured by word families** against the base kit's evidence sentences, not by what the base model already knows.
- **At most three runs against four, one base model.** Only large effects can be shown.
- **The control runs are not a clean draw:** two share seed 44, all are older than C11, and their results on N (at most 82) were known when the
  rule was written. C11 did not exist.

## Files

- Written now, descriptive only: `diag_c11_draft.py`, `error_budget_c11.py`, `verbs_c11.py`,
  `deny_c11.py` and `futility_c11.py` (8ab3dd43…) in `research/philosophy/kit41/c11/`. Also there, for filter 2: `family_c11.py` (7a2f30f7…) and `test_family_c11.py`
  (f931cd49…).
- After the conditions above, pinned at the freeze: `frames_c11.py` (frames and prompts), `filter_c11.py`, `JUDGE_c11.md`,
  `build_c11.py`, `score_c11.py`, each script with a test.
