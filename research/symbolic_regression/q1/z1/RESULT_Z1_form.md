# Z1 answer form learned from TRAIN: **dropped** by its stop rule (08.12.2026)

Plan: PLAN_Z1_form.md, frozen in eabd5cac; crash fix before any count in e3b7773a. Committed 12:22:49 UTC (date -u; first written as 12:23, an estimate). Spent sets, no reader run.

| configuration, fresh3 to fresh6 | before | after | changed | gained | lost |
|---|---|---|---|---|---|
| **S (decides)** | 1,220 of 1,600 | 1,221 | 2 | 1 | 0 |
| L | 1,190 | 1,190 | 1 | 0 | 0 |

Net 1, needed 12: **dropped, no second version on these sets.** Predicted: 20 gained, 5 lost. Wrong.

## Why: not a fault in the code, but a limit of the idea (post hoc, form_diag.py)
- S has 86 form errors on the 1,600 (by token containment). For 49 of them the paragraph offers several natural forms; the chooser mostly prefers the form
  the reader already wrote.
- **The reader has already learned the usual form.** R3r was trained on TRAIN values too. What is left are the cases where gold departs from the usual:
  "Coloman" where the text has "King Coloman of Hungary", "Queen Anne of Romania" where the reader writes "Anne of Romania".
- The same shape goes both ways: gold "Richard I" against "Richard I, Duke of Normandy", but also gold "Francis I, Holy Roman Emperor" against "Francis I".
- 86 % on held-out TRAIN mentions looked good because there any form of the gold's mention was to be judged; here the reader's own choice is already about that good.

**Consequence:** the 23 form errors of fresh6's 111 should no longer be counted as fixable by code (RESULT_Z1_error_count.md had "perhaps"). Of the ways to 80 %, this one is closed.
