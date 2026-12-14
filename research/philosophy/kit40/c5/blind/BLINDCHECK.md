# C5 blind sample check of the split items (after the freeze of PREREG_kit40_c5, before any answer)

- **Sample.** Every 7th of the 106 changed items in `eval_c5.jsonl`, which gives 16. `sample.json` (sha256 a4b90167…) holds the
  original and the split user message.
- **Checker.** An independent agent with its own folder. It got only the splitter rule and the two messages, not the expected
  result. It checked by reading and with its own script that applies the rule.
- **Result.** 16 of 16 ok, 0 defects (`report.json`, sha256 d07519a3…):
  - text outside the numbered lines identical;
  - each original sentence restored exactly by re-joining its pieces;
  - no missed or extra cut;
  - no identifier changed;
  - numbering consecutive;
  - system text identical.

**Observations of the checker.** They are allowed by the rule and are not defects; the prereg already names the first one:
1. Pieces such as "The passage stating s1 was found in doc_b." come from cutting a one-fact ", and" sentence (F1/F3). The link to
   the check is then only the neighbouring line.
2. The same fact stays whole where the original has "and" without a comma, or no separator at all.
3. Pieces after a "; " cut lose the topic header "On statement sX:". Each still names its statement.

No item is rebuilt; the frozen items stand.
