# AUDIT Z1: 40 spent gate questions for a blinded hand check by the user (rule, fixed before drawing)

- **Why:** user decision 11.12.2026 ("b, Stichprobe ja.", relayed by the coordinator at 11:54:53Z).
  - Every judgment of answer form in Z1 so far comes from one model family, most recently from one Opus judge pass (RESULT_Z1_miss_gate.md).
  - Codex and the judge literature (RESEARCH_Z1_2026-12-11.md §3, §7) ask for a blinded human check of both accepted and rejected answers.
  - This audit is that check. It decides nothing by itself. It tells how far the judge's labels can be trusted, above all the 103 "same thing" misses, which size the answer-span lever.
- **Written:** 11.12.2026 from 11:56Z (date -u). Committed together with audit_draw.py and test_audit_draw.py **before any drawing**.

## 1. Population and inputs (spent; pinned)

| input | sha256 |
|---|---|
| ~/Dev/data/z1/wdlabel/answers.json (the system's final answer per question: A1 + OWN+A, S1 fallback) | 06fbda91f500ae4c0b19dcdfd674d985e2c85302ad0e453b411904d680c7913b |
| ~/Dev/data/z1/qread/items_gate.json (the 1,000 gate questions) | 54719cf29a86a12b5d248d177a308bf5fea4cb71e91391685d68d52f86b2bbe3 |
| ~/Dev/data/z1/scorer/q1data/dev.json (question, gold answer) | 48b9bdc69654dc580fda5f935a48b88cb89f11887587310af60d406c8d0111a6 |
| ~/Dev/data/z1/scorer/ids/dev.json (answer_id) | 21b0a6ffef454f887b5a7a6115db443d3476e99fefeb05d4c5fb73be01582554 |
| ~/Dev/data/z1/scorer/ids/id_aliases.json (official aliases and demonyms) | f08ffcb6c2cefca9bdbe86b4248d6ad7a7743762d3f7264c14ff0bae85726fb6 |
| ~/Dev/data/z1/miss_gate/key.json | b961c941abb16f9bdb0fcca6735284914c90e074c57e8043c3b5251a3bcdcdc8 |
| ~/Dev/data/z1/miss_gate/judge.json | 3b0e7f0d02bdc9eb8a63850a93d9e2a0c78d868c3b658c0f760ca72c0f48d5a5 |

- **EM:** the official v1.1 alias EM. Normalisation is copied verbatim from 2wikimultihop_evaluate_v1.1.py (sha256 7c09ee2e…1458). The gold set is {answer} ∪ aliases ∪ demonyms of answer_id. The script stops unless it gives **658** right and the 342 misses equal key.json's A1 misses.
- **Judge label of a miss:** miss_gate.labels_for(qid, "A1", …), unchanged. It gives `given` and the fact labels.

## 2. Strata and shares

| stratum | definition | size | drawn | reason |
|---|---|---|---|---|
| **S** | EM miss, `given` = same, no gold fact labelled other (the frozen definition of RESULT_Z1_wdlabel.md §3) | 103 | **18** | The main question: are these right answers under another name in a human's eyes? They size the answer-form gap (658 + 103 = 761). |
| **L** | EM miss, `given` = part, no gold fact labelled other | about 35 | **6** | Other level (district for city, year for date): does a human call them partly right or wrong? |
| **R** | every other EM miss with a non-empty system answer | about 200 | **8** | Negative control: the judge calls these a different thing. |
| **H** | EM hit | 658 | **8** | Positive control: does the rater accept official alias matches? |

- That is 40 items: 32 misses and 8 hits, because the open question is about misses. The two controls are there so that the rater's strictness can be read off, and so that the sheet is not all misses.
- EM misses with an empty answer are left out. They are wrong at a glance and would only reveal the stratum.

## 3. Drawing (deterministic)

- `SEED = "z1-audit-2026-12-11"`.
- **Within each stratum:** sort the question ids by sha256(f"{SEED}:{qid}") as hex, and take the first k (k from §2). No other choice is made.
- **Sheet order:** sort the 40 by sha256(f"{SEED}:order:{qid}") and number them 01–40.

## 4. What the rater sees, and what not

- **Sees:** item number, question, gold answer, its official aliases (sorted, without the gold answer itself), and the system's answer.
- **Does not see:** the EM verdict, the stratum, the judge label, the question id, or any arm or system name.
- **Named limit:** where the system's answer equals the gold answer or an alias letter for letter, anyone can see it is an EM hit. Hiding applies fully to the stratum and the judge label, and only partly to the EM verdict.
- **Key:** a separate file, key.json, holding per item the number, question id, stratum, EM verdict, `given` and fact labels. It is hashed and goes to the coordinator unread. Nobody opens it before the ratings are back.

## 5. Rating scale (instructions for the rater are in German on the sheet)

- richtig: the same thing (person, place, date …), even if written or named differently.
- teilweise: right but coarser or finer, e.g. a district for a city, or only the year of a date.
- falsch: another thing.
- Gold fraglich: the gold answer itself looks wrong or unclear.
- One free line of remarks. Looking things up is allowed.

## 6. Use after the ratings are back (planned now; estimates, not bars)

- The coordinator joins ratings and key. The counts per stratum and scale value are reported in a short RESULT file.
- **Schätzung (my expectation, before drawing):**
  - S: at least 14 of 18 "richtig";
  - L: mostly "teilweise";
  - R: at most 2 of 8 "richtig";
  - H: at least 7 of 8 "richtig".
- **Consequence:**
  - If fewer than 10 of the 18 S items are rated "richtig", the judge's "same" label is too lenient. Then 103 (and 761) overstate the answer-form gap. The span-chooser draft must then size its target from the human share, not from 103.
  - If R or H depart from the expectation by 3 or more items, the judge labels (R) or the rater's reading of the scale (H) are in doubt. This is reported before any lever uses the labels.
- With 18 items, a share is known to about ±20 points (binomial, 95 %). This is a check of direction, not a measurement.

## 7. Files

- Code: audit_draw.py, test_audit_draw.py.
- Output: ~/Dev/data/z1/audit/sheet.md (for the user) and ~/Dev/data/z1/audit/key.json (hidden), each with sha256.
- No VI text and nothing internal. The questions and answers are public 2Wiki data plus our system's answers. Nothing goes to external services.
