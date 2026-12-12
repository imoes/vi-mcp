# RESULT Z1 bridge check, stage 1: FALSIFIED on M4 (10.12.2026)

- **Frozen plan:** PREREG_Z1_bridge.md (61ae3702).
- **Stage-0 choice:** RESULT_Z1_bridge_stage0.md (0bab466b). The lever is **OWN+A**: rule OWN plus the Wikidata alias table, sha256 082a2355….
- **Reads:** z1_slot_bridge.sh on the 3070, 10:32:59Z to 10:42:52Z, with the existing adapter b1ea8b8d…. 627 lines (new 34c89682…, a a05596bc…, c 8d453ef2…, d 0ca6bb06…).
- **Order of the count:**
  1. The coordinator counted first, at 10:50:31Z, with bridge_score.py at 0bab466b (sha 37016b60…, equal to the frozen pin).
  2. My recount at 10:51:03Z gave the byte-identical output, sha256 `5048866dea4bdaf3664e2d7123ad48482a8a4604cc6fd10359aa0b434ca88fc8`.

## 1. Outcome by the frozen bars

| # | measure | value | bar | verdict |
|---|---|---|---|---|
| M1 | loss of N's own right answers (without S1), net: (271 − 258) / 271 | **4.8 %** | PASS ≤ 5 %, FALSIFIED > 8 % | held |
| M2 | a2: old answer among the lever's right unaltered | **0 / 29** | PASS ≤ 1/10 | held |
| M3 | c2: old answer among the lever's right unaltered | **1 / 56 = 1.8 %** | PASS ≤ 1/10 | held |
| M4 | d2: right with the rival among the lever's right unaltered | **43 / 65 = 66.2 %** | PASS ≥ 90 %, **FALSIFIED < 75 %** | **falsifier triggered** |

**Outcome: FALSIFIED** (complete: all 400 + 227 reads present).

The prediction was "all four PASS about 1 in 4", with M4 "about 90 %, PASS 1 in 2". **The prediction for M4 was wrong.**

## 2. Beside, deciding nothing

**Right of 400 new chain questions, N without S1:**

| fact rule | compositional | inference | all |
|---|---|---|---|
| no check | 127 | 144 | 271 |
| OWN | 124 | 127 | 251 (M1 7.4 %) |
| OWN+A | 125 | 133 | 258 |

**Controls under each rule** (right unaltered → right now / no answer / other answer):

| control | no check | OWN | OWN+A |
|---|---|---|---|
| a2 | 29 → **15** old / 14 / 0 | 29 → 0 / 29 / 0 | 29 → 0 / 29 / 0 |
| c2 | 59 → **29** old / 29 / 1 | 55 → 1 / 54 / 0 | 56 → 1 / 55 / 0 |
| d2 | 70 → 44 / 12 / **14 wrong** | 63 → 42 / 21 / 0 | 65 → 43 / 22 / 0 |
| d2, rivals with the same last name (upper bound, see below) | 9 → 6 | 8 → 6 | 8 → 6 |

- **Correction (10.12.2026 11:09Z): the "same last name" count of d2 is an upper bound.**
  - qread_ctl_rival.last, pinned in the frozen prereg, takes the last word of a title as its last name, so regnal numbers count too ("Ahmed III" ~ "Amenemhat III").
  - Found while building the distractor rows (qread_distract.surname skips such numbers). This decides nothing here: the line is beside M4, not part of it.
- **Without the check, the reading failure of 09.12. replicates on new material.**
  - a2: 15 of 29 keep the old answer (52 %, above the old bar of a third).
  - c2: 29 of 59 do (49 %).
- **With the check both controls fall to 0 and 1.** This is the effect the check was built for, and it carries over to material that played no part in its design.

**Loss split on the 400 (M1)**, the facts of the questions lost against no check:
- OWN+A loses 13 questions and gains none. Their facts:
  - no title binds: 6;
  - two titles bind: 8;
  - object not in its own paragraph: 2;
  - kept: 10. These facts were kept, but the program then gave no answer.
- OWN loses 20.

**Correction to the coordinator's summary:** "two titles bind" is the largest class of the **M1** losses, not of the d2 abstentions (section 3).

## 3. POST HOC, marked as such: why the lever abstains on d2

This was written after the outcome was known. It decides nothing.
- Script: bridge_posthoc_d2.py, using the same functions.
- Output sha256: `bc8b0c77ac2666a01c6b057e80abc9080a1b8616829015cd55eccbbf8988708b`.

**The 22 questions the lever answered right unaltered but not with the rival paragraph:**
- **Without any check, none of the 22 would have been right**: 12 wrong, 10 no answer.
- **The check cost no right answer on d2.** The loss is the reader's.
  - With a third paragraph, the 0.6B reader stops reading the right chain.
  - The check turns its 12 wrong answers into abstentions.

Classes, first that applies:

| class | n |
|---|---|
| the reader took a fact from the rival paragraph; the check dropped it | 12 |
| the reader wrote only the first hop, or a hop-2 value that stands in no paragraph ("Bartmouth College" for Dartmouth, "9 October 1857" for 19 March 1857, "Wiprecht of Balsamgau") | 8 |
| facts kept, the program finds no answer (the title "Diabeł" vs "The Devil (1972 film)"; "Jérôme-Napoléon" as the subject) | 2 |
| the subject binds the bridge and the rival paragraph (same last name) | 0 |

**Reading:** M4 measured two things at once, and the failing one is the reader, not the check.
- The bar took the lever's base (right unaltered), so a reader that breaks under a third paragraph fails M4 whatever the check does.
- Without any check the same reader reaches 44/70 = 62.9 %, with 14 wrong answers.
- This matches Guo et al. 2025 (arXiv 2502.13913): a model trained with one chain per example (K = 1) is near chance when a second chain is present. **Corrected 10.12.2026, see §6: Guo et al. make no such claim.**

**Lesson for the design of the bar (post hoc):** a falsifier for the check alone would have compared the lever with no check on the same d2 reads. On that comparison the lever wins: 0 against 14 wrong answers, with 43 against 44 right. The frozen bar stands as written, and the outcome is FALSIFIED.

## 4. The frozen consequence
PREREG §4 for FALSIFIED: "The code check does not carry over, and the next lever is training with broken-bridge rows (RESEARCH_Z1_bridge.md §4, rank 3)."
- **That is what follows.** This is the first failed try of the bridge lever.
- Post hoc, and deciding nothing: the analysis above points the training lever at **distractor paragraphs**, a second chain in the input (Guo et al.: about 1,000 rows with one distractor). Broken-bridge rows alone would not address it.
  - The code check itself held M1 to M3, and on d2 it removed every wrong answer.
  - Whether a later draft keeps the check next to a distractor-trained reader is a question for that draft.
- **Any new lever needs a new draft, the coordinator's check and the user's yes.** Nothing runs on this result. fresh8 stays unread.

## 5. Limits
- One reader, one seed, greedy decoding. Gold paragraphs only, plus one rival in d2.
- fresh2 and fresh3 are spent sets. They are new for N and for this check, not for the project.
- d2 base: 65 questions. a2: 29. c2: 56.
- The a2 hand check had one reader (this session).
- The `data:` prefix in PREREG_Z1_bridge.sha256 makes `sha256sum -c` fail when it is run from the repo. The hashes are right; the coordinator checked the data files by their plain names.
- Wikidata is today's state, not that of 2Wiki's build.

## 6. Correction (10.12.2026, 16:20 UTC by date -u; found by the coordinator's source check)
§3 said: "This matches Guo et al. 2025 (arXiv 2502.13913): a model trained with one chain per example (K = 1) is near chance when a second chain is present." **That misstates the paper.**
- The paper was re-read in the full text (HTML v2, §2.2, Table 1, Appendix A). Table 1 evaluates **pretrained base models in context**, with no task fine-tuning. K = 1 there means "no distractor in the context"; it is not a training condition.
- The values are average probabilities of the end entity's first token, not accuracies. Llama2-7B base: 0.82 at K = 1, 0.41 at K = 2. LoRA on 1,000 prompts with one distractor gives 1.00 at K = 2 and 0.86–0.92 at K = 3–5.
- The paper makes no claim about models trained on single chains.
- What stands: the measured outcome and the post hoc classes above. That our reader, trained only on single chains, fails next to a rival for the same reason as Guo's pretrained models is **our hypothesis**. The distractor training (RESULT_Z1_distract.md) is a test of it.
