# RESULT Z1: what A1 + OWN+A still loses on the 1,000 gate questions (10.12.2026, exploratory, CPU)

- **Plan:** PLAN_Z1_miss_gate.md, frozen in d717d46f (sha 5fbc1cb8…) before any label existed. The coordinator checked the freeze (6/6 repo pins, 12/12 data pins) and gave the go.
- **prep:** 16:26:25Z (date -u). key.json sha256 b961c941…, byte-identical to the pre-freeze smoke, so prep is deterministic. It reproduced 653 (A0) and 658 (A1) right.
- **Labels:** four Opus subagents, each in its own directory. Two judges took 5 parts each; two blind answerers took 4 parts each, without gold. Results: judge.json 3b0e7f0d… (522 of 522) and answers.json 0c078f07… (437 of 437). I checked their format only, then they went unread to the coordinator.
  - In their reports the judges listed about 25 items they found ambiguous, with their labels. One judge names its own inconsistency: a truncated school name counted as "same", "Medical College" as "different".
- **Order of the count:**
  1. The coordinator ran final first: file sha256 1ca43819….
  2. My recount in a copy: 61fc6ed2… on the first run. **The files differ in bytes but are equal in content.** json.load of both is equal, and the canonical hash (json.dumps, sort_keys) is fe3d4fa2…a236 for both; the coordinator computed it independently. The coordinator accepted this as an independent recount.
- **Reproducibility flaw, no numeric effect:**
  - miss_gate.py lines 133–134 build two shift dicts from an unsorted set difference. Python's per-process hash seed then changes the key order in the file.
  - With PYTHONHASHSEED=0, two runs give byte-identical output (f0d7c38e…).
  - The frozen script stays unchanged. A later script sorts those keys.

## 1. The classes of the 342 missed questions (A1 + OWN+A, S1 where N gives none)

Classes are PLAN_Z1_miss.md's, unchanged, first that applies:

| class | A1 | A0 (347) | earlier: S1 on fresh7 (196), share only |
|---|---|---|---|
| **gold**: the answer is right in another form or level, or the text gives another value | **145 (42 %)** | 145 | 64 (33 %) |
| **text**: a gold fact is not in the paragraphs | 96 (28 %) | 98 | 41 (21 %) |
| **read**: a gold fact is not among N's kept facts | 85 (25 %) | 88 | 67 (34 %) |
| of these, read_reader (N did not read it) | 72 | 74 | – |
| of these, read_check (N read it, OWN+A dropped it) | 13 | 14 | – |
| **derivation**: every gold fact kept, answer still wrong | 16 (5 %) | 16 | 24 (12 %) |
| unclear | 0 | 0 | 0 |

- **By type, A1:**
  - compositional: gold 64, text 73, read 41, derivation 7;
  - inference: gold 81, text 23, read 44, derivation 9.
  - Text is mostly a compositional loss.
- **Who produced the wrong answer, A1:** N answered wrongly in 262 questions. In 80, N gave no answer and S1's fallback missed too.
- The earlier study is a different system (S1's merged facts) on a different set, so only shares are compared. Gold and text are larger now, and read and derivation smaller.

## 2. Ranking of the lever classes (frozen rule, §4)

| rank | lever class | A1 | lever |
|---|---|---|---|
| 1 | gold | **145** | answer form |
| 2 | read_reader | 72 | the reader (lever 4: ask hop 2 with the bound name; training) |
| 3 (tie) | derivation | 16 | program and relation mapping |
| 3 (tie) | read_check | 13 | widen the code check |

- Derivation and read_check are within 10 of each other, so they form a tie.
- Text (96) is not the largest class, so it is not said first.

**Is the ranking meaningful (§5)? Yes, by the frozen bars, but one check is exactly at its bar.**

| check | value | bar | |
|---|---|---|---|
| 1. unclear | 0 of 342 | ≤ 5 % | holds |
| 2. controls with a gold fact labelled other or not_stated | **4 of 40** | not more than 4 | **holds with no margin** |
| 3. κ against the earlier judge (292 shared facts) | 0.974 | ≥ 0.61 | holds |
| 4. the judge against itself (85 doubled questions) | 98.8 % | ≥ 80 % | holds |

- **Check 2 sits exactly at its bar.** One more control with such a label and the ranking would have been "not meaningful".
  - Four of 40 questions that both systems answer right got a fact labelled other or not_stated. The earlier judge did so in 1 of 40.
  - So the judge is stricter about facts here, and the **text** count (96) may be somewhat too high, by an unknown amount.
  - Gold leads read_reader by 73 questions, so the order of the first two does not hang on this check.
- The blind answerer answers 33 of the 40 controls right by the official alias EM.

## 3. The prediction (§7) against the outcome

| | predicted | outcome |
|---|---|---|
| gold | 110 | **145** |
| read (reader / check) | 115 (100 / 15) | **85 (72 / 13)** |
| text | 75 | **96** |
| derivation | 40 | **16** |
| unclear | ≤ 5 | 0 |
| ranking | read_reader first, gold second | **gold first, read_reader second** |
| shift | A1 wins mainly A0's read losses | see §4: wins and losses are spread over all classes |

**The prediction was wrong where it matters.** The order of the two largest lever classes is the reverse of what I expected. The reader is a smaller part of the remaining loss than I thought, and the answer form a larger one.

## 4. A0 → A1

- **Both systems miss 292 questions.** Of these, 278 keep their class: gold 120, text 86, read 59, derivation 13. 14 change class: read → gold 7, gold → read 3, read → derivation 2, derivation → gold 1, derivation → read 1.
- **A1 wins 55 questions A0 missed.** By A0 class: gold 22, read 20, text 12, derivation 1.
- **A1 loses 50 questions A0 had right.** By A1 class: read 22, gold 17, text 10, derivation 1.
- Net +5, as in RESULT_Z1_distract.md.
- **Swaps in the text class:** A1 wins 12 questions whose gold fact is not stated and loses 10.
  - Each arm answers some questions right without the text stating every gold fact: by other facts, or by chance.
  - A swing of about ±10 to 20 per class between two readers of one seed is therefore the noise level of this comparison. That is a reading, not measured.

## 5. Ceilings (over the base of 658; upper bounds, not forecasts)

| if these missed questions were won and none lost | A1 | A0 |
|---|---|---|
| C1: the blind strong answerer right | 775 | 771 |
| C2: every gold fact stated or inferable | 891 | 889 |
| C3: C2, and the program is right on the gold facts | 852 | 849 |

**What 80 % needs:**
- 800 means 142 more right answers. Text (96) is no lever, so they must come from gold (145), read (85) and derivation (16): 246 questions together.
- **C1 is 775, below 800.** A strong reader answering from these paragraphs, scored by the official alias EM, wins 117 of the 342. That is 25 short of the goal even if it lost none of the 658, and on the controls it missed 7 of 40.
- ~~So a better reader alone, writing answers as a reader writes them, does not reach the goal on these spent questions.~~ **Corrected 10.12.2026 (coordinator):** C1 is a bound for the union, the system plus every miss that this one blind answerer got right. It is not a bound for every possible reader. Exact: even adding every miss the blind strong answerer got right gives at most 775 of 1,000. **That the answer's form under the official alias EM limits the gain is a reading** of this bound and of §6, not a test.

## 6. POST HOC, exploratory, marked as such: what is inside the gold class

This was not frozen, decides nothing, and is not a sub-split in the sense of the plan. It was computed after the result was known, from the same labels (A1's entries).
- **132 of the 145 are "form only":** the judge calls A1's answer the same thing as gold ("same" 97) or the same at another level ("part" 35), and no gold fact is labelled other.
- **13 are "other only":** the text gives another value. None are both.
- **N itself gave 125 of the 132 answers** (92 same, 33 part), and S1 gave 7.
- **A seeded sample of the "same" pairs** (system | gold) shows mostly titles, honorifics and name scope:
  - Sofía of Spain | Queen Sofía of Spain;
  - Princess Irene of Hesse | Princess Irene of Hesse and by Rhine;
  - Prince Andrew of Greece | Prince Andrew of Greece and Denmark (the "and" cut of RESULT_Z1_miss.md);
  - Maria Feodorovna of Russia | Maria Feodorovna;
  - Abd al-Malik | Abd al-Malik ibn Marwan;
  - Prome | Pyay.
- **The "part" pairs are place levels:** Cedofeita | Porto, Caerphilly Castle | Caerphilly, 26 December 1904 | 1904, German | East Germany.
- **Limit:** a single judge's "same" is lenient by its own report: it accepted "hanged" for "hanged, drawn and quartered". How many of the 97 the official aliases could ever accept is not known.
- **Relation to RESULT_Z1_form.md:** a form rule learnt from TRAIN, which chose among the forms in the paragraph, gained 1 of 1,600. It found that "gold departs from the usual form" in both directions. The pairs above look the same. A rule that chooses forms from the paragraph is therefore known not to work. **Whether gold forms follow an external source, such as Wikidata labels at 2Wiki's build, is a hypothesis.** It is untested and needs reading Ho et al. 2020 on how answers and aliases were made.

## 7. Limits
- One model family labels everything; one judge pass per item.
- Check 2 is exactly at its bar.
- Text and gold depend on 2Wiki's gold facts and answers.
- The read classes describe N's kept facts, not S1's.
- The gate questions are spent.
- One reader seed per arm, so A0 → A1 shifts of about 10 per class are within noise (reading).

## 8. Files
~/Dev/data/z1/miss_gate (key b961c941…, judge 3b0e7f0d…, answers 0c078f07…). The two outputs are miss_gate_coord/miss_gate.json 1ca43819… and miss_gate_mine/miss_gate.json; the latter is f0d7c38e… after the PYTHONHASHSEED=0 rerun. Canonical hash of both: fe3d4fa2…a236. Labeller directories: miss_gate/lab/.
