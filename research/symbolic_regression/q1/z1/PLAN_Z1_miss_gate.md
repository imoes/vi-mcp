# PLAN Z1: what A1 + OWN+A still loses on the 1,000 gate questions (addendum to PLAN_Z1_miss.md; 10.12.2026, exploratory, CPU)

**Status: frozen** by its own commit and PLAN_Z1_miss_gate.sha256, before any label exists and before anyone reads a class or a code finding of these misses. Written 16:25 UTC (date -u).
- **Asked for by the coordinator** after RESULT_Z1_distract.md (293561d9): "the miss classification of A1 + OWN+A on the 1,000 gate questions".
- **Covered by the framework release** (VI insight:60bb7b4a8d831f6c0a6b04f1): CPU, spent gate reads, model labellers on public 2Wiki text. The labellers are Opus subagents, each in its own empty directory. No GPU. fresh8 stays unread.
- **It decides nothing except the order of the next drafts.** Any lever still needs its own draft, the coordinator's check and the user's yes.

## 1. Question
The system a fresh test would use is A1 + OWN+A, with S1 where N gives no answer. It misses 342 of the 1,000 gate questions; A0 + OWN+A misses 347. These are the recounted OUT 8c1942ff (beside_with_OWN+A), reproduced by prep's assertion.
- **What are the 342 lost to, and which lever class is largest?**
- **What shifted between A0 and A1?**

## 2. Classes: PLAN_Z1_miss.md's, unchanged
- **The rule:** exactly one class per question, the first that applies. It is `miss_count.classify`, imported unchanged (sha 918f0510…, the pin of PLAN_Z1_miss.sha256).

| class | rule |
|---|---|
| unclear | a label is missing or invalid |
| text | a gold fact is not_stated |
| gold | the text gives another value for a gold fact; or the system's answer is the gold one in another form or at another level |
| derivation | every gold fact is in the facts |
| read | otherwise |

- **The labels** come from the two instructions of PLAN_Z1_miss.md, unchanged: miss_instr_answer.md 88252a99… for the blind answerer and miss_instr_judge.md 4a495292… for the judge.
- **One adaptation, by necessity:** "the facts" are **the facts N kept under OWN+A** in that arm, matched to each gold fact with `miss_count.has` (unchanged, generous on purpose).
  - S1's facts are not read again. Where N gives no answer, the answer is S1's, but the class describes N's line, which is the line the levers act on.
  - How many misses are N's wrong answers and how many are N's abstentions with S1 missing is reported.
- **Read splits by code into two lever classes:**
  - **read_check:** a gold fact is found among N's grounded facts without any check (qread_score.facts), but not among the kept ones. The check dropped it.
  - **read_reader:** the rest. N did not read the fact.

## 3. Items and labels
- **prep** (miss_gate.py) rebuilds both systems from the existing reads (distract/run/reads_A0|A1/gate.jsonl), the alias table 082a2355… and S1 from z1_gate_qwen.json 77824272…. It stops unless it gets 653 and 658 right.
- **Judge entries:**
  - one for each A1-missed question, with A1's answer;
  - one for each A0-missed question, unless A1 missed it with the same normalised answer;
  - 40 seeded controls that both systems answer right.
  - The judge does not know which system gave an answer. Fact labels of a question come from its first entry (A1, then A0, then control).
- **Blind answerer:** one item per question, with no gold and no answer.
- **Items:** gold paragraphs as given to the reader, shuffled under neutral numbers. Parts of 55 items.
- **Labellers:** two Opus subagents read the judge parts, five parts each, and two others the answer parts, four each. Each works in its own empty directory and receives only its parts and its instruction file. All four run in parallel. The answerers never see a judge part.
- **Pre-freeze smoke** (16:24Z, into the scratchpad; not a count):
  - prep ran and passed its 653/658 assertion. It printed only item counts: missed 347 / 342, 437 questions, 437 answer items, 522 judge items (85 questions doubled), 8 + 10 parts. key.json sha256 b961c941… was not opened.
  - final ran on placeholder labels (every fact not_stated, no answers). Those labels make every miss "text" by construction, so no class was learnt. It confirmed the I/O and that 292 facts are shared with the earlier judge.
  - The real prep must give the same key.json sha256 (determinism check).

## 4. Ranking rule (c)
- Lever classes of **A1**, by number of missed questions: read_reader, read_check, derivation, gold. Neighbours fewer than **10** questions apart are reported as a **tie**.
- **text** is no lever, because no reader wins it by reading. If text is larger than every lever class, that is said first, as in PLAN_Z1_miss.md.
- What each lever class points to, as a direction for a later draft and not a promise:

| class | lever |
|---|---|
| read_reader | the reader: lever 4 of RESEARCH_Z1_bridge.md (ask hop 2 with the bound name), or training |
| read_check | widen the code check: binding and aliases |
| derivation | program and relation mapping |
| gold | answer form. RESULT_Z1_form.md found that a form rule learnt from TRAIN gained nothing, so this class counts as hard to win. |

## 5. What makes the ranking meaningless (e)
**Any one of these, and the ranking is reported as not meaningful.** The counts are still given.
1. **unclear** > 5 % of A1's missed questions.
2. **Controls:** the judge calls a gold fact other or not_stated in more than **4 of the 40** controls that both systems answer right. The earlier judge did so in 1 of 40.
3. **Earlier judge:** on the questions that PLAN_Z1_miss.md's judge also labelled (fresh7; 292 facts per the smoke), binary Cohen's κ (stated or inferable, against other or not_stated) < **0.61**. Used only with ≥ 30 shared facts.
4. **The judge against itself:** on the doubled questions (85 per the smoke), fact-label agreement < **80 %**. Used only with ≥ 20 doubled questions.

## 6. Comparisons (d)
- **A0 against A1 on the same items:**
  - for questions both miss, a transition table of A0 class to A1 class;
  - the questions A1 wins, by their A0 class;
  - the questions A1 loses, by their A1 class.
- **Against RESULT_Z1_miss.md** (S1, fresh7, 196 missed): read 67, gold 64, text 41, derivation 24, read from miss.json 56d3d0e1…. **Only shares are compared.** The system, the set and the facts differ (S1's merged facts there, N's kept facts here), so no count is compared one to one.
- **Ceilings for A1,** as in PLAN_Z1_miss.md: C1 (blind answerer), C2 (all gold facts stated or inferable), C3 (C2 and the program right on the gold facts), each over a base of 658. They are upper bounds, not forecasts.

## 7. Prediction (estimate, of 342)
- read 115, of which read_reader 100 and read_check 15;
- gold 110; text 75; derivation 40; unclear ≤ 5.
- **Ranking:** read_reader first, gold second, possibly within 10 of each other.
- **Shift:** A1 wins mainly questions A0 lost to read.

## 8. Limits
- One model family labels everything, and the answerer may know Wikipedia despite its instruction. That is why checks 2–4 exist.
- The gold facts are 2Wiki's, and a question can be answerable by other facts.
- The gate questions are spent, and their misses inspired earlier levers.
- The read classes describe N's kept facts. S1's part of the system is not classified.

## 9. Files (pinned in PLAN_Z1_miss_gate.sha256)
| file | role |
|---|---|
| miss_gate.py | prep and final, the rules of §§2–6 |
| test_miss_gate.py | the rules on made-up data (passes; test_miss_count.py passes too) |
| miss_count.py, miss_instr_answer.md, miss_instr_judge.md | unchanged, same sha256 as PLAN_Z1_miss.sha256 |

Data (checked from ~/Dev/data/z1): items_gate 54719cf2…; reads_A0/gate 82e55874…; reads_A1/gate 920d05dd…; aliases 082a2355…; z1_gate_qwen 77824272…; dev files for fresh4 448abff0…, fresh5 5bc118d4…, fresh6 2840f210…, fresh7 4e9fe250…; earlier miss key ecb42e75…, judge b2fcffdd…, miss.json 56d3d0e1….

## 10. Run, after the coordinator's check
1. `miss_gate.py prep` into ~/Dev/data/z1/miss_gate. Compare the key sha with the smoke.
2. The four labellers.
3. Join the label files into answers.json and judge.json, and give them unread to the coordinator with sha256.
4. The coordinator runs `miss_gate.py final` first. I recount, and the hashes are compared before either side reads.
