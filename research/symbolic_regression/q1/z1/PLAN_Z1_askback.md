# PLAN Z1 ask-back and ceiling: two counts on fresh6 (08.12.2026, no GPU, no model)

Committed before either count runs on fresh6. Mandate: the coordinator's message of 08.12.2026, after the user's "Z1 ist wichtig. Recherchiere
mehr dazu" (relayed, about 11:06 UTC). Both sets are spent, so every number is development. askback.py was developed on fresh5 only.

## Part 1: the solver asks back
**Question:** for how many of the 111 wrong questions (289 right; 80 % needs 320, so +31) could code ask the reader for a missing fact, and
how many would that win at most?

- The solver's state is read without gold: goal from the question template, facts from the reads. States: answered, missing, ambiguous,
  no_goal, other (definitions: askback.py).
- A slot (relation, entity) is **missing** when the goal's path stops there. It is **one identifiable fact** when exactly one slot is missing.
- **Bound:** a perfect reader fills each asked slot with the gold fact, if there is one. Up to 3 rounds. Four widths:
  A one missing fact, entity with its own paragraph; B one missing fact, any paragraph; C any number of missing facts; D also ambiguous slots.
- **Text-supported bound:** the same without questions the hand read of RESULT_Z1_error_count.md put into not_in_text. A faithful reader cannot
  answer those.

| text-supported bound D | reading |
|---|---|
| < 31 | ask-back alone cannot reach 80 % |
| ≥ 31 | ask-back alone could; worth a prereg |

Also reported: wins among the 21 not_read and 30 conversion questions, and the union with the 23 form questions.

**Seen before:** fresh5 (106 wrong): missing 43, answered 58, ambiguous 3, no_goal 2; bounds A 23, B 26, C 27, D 30, gold facts that the text
does not state included. On fresh6, 50 questions have no single answer (RESULT_Z1_levers.md).
**Prediction for fresh6:** D about 30 in all, at most 20 of them text-supported, so below 31. The solver does not notice about half of its errors.

## Part 2: could anything reach 80 %?
- **Union:** how many of the 400 does at least one stored system get right (R3r, base, teacher, every merge, with and without levers)?
- **Support of the gold answer:** a blind sheet of 60 right questions (15 per type) and 24 wrong ones, shuffled, without predictions.
  One reader (this session). Labels, from the supporting paragraphs alone:
  - **yes**: a careful reader reaches the gold answer, or an accepted alias;
  - **form**: reaches the right entity, but the text gives no accepted form;
  - **no**: the text does not lead to the gold answer.
- The rate on right questions is weighted by type to the 289. The 24 wrong ones check the earlier hand read.
**Prediction:** at least 90 % "yes" among the right ones; lowest for inference and compositional.
80ef046bd9ed7aefe1065ae1c92cc8f820f344c78a6cb57ed3fc42d856911da3  askback.py
19cfadde168bdb35e05d3f4916a5c6a6f6ba64a3289f55a132423059d4bb2c4f  answerable.py
