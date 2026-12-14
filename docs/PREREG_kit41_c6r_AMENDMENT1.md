# kit41 C6R, amendment 1: the logic audit field `masked_prefix_turns` is absent under kit40's runtime

The frozen prereg is `PREREG_kit41_c6r.md` (vi-mcp-sr 39f7a63c, sha256 1597ef0e…). This amendment was written on 04.12.2026,
before C6R started. No C6R adapter, report or answer exists, and no C6 answer exists either.

## What was wrong

- The prereg's hard stop for the logic stage lists `masked_prefix_turns 0`.
- C6R uses kit40's `training_runtime.py` (34e18797…) on purpose. That runtime has no masked-prefix support: the string
  `masked_prefix` occurs 0 times in it, and 0 times in kit40's `split/logic.train.jsonl` (863f6970…).
- Its report therefore has **no** `masked_prefix_turns` key. kit40's own control report `results/kit40-train-s44/
  preparation_s44_logic.json` (vi-ft-kits) has the audit keys rows, examples, target_tokens, longest_sequence, rejected,
  skip_oversize, valid, and no masked-prefix key.
- Read literally, the frozen check would stop C6R before its answers even when the training is exactly kit40's.
- **Who found it:** the RTX 3060 session, before the start, relayed by the coordinator. The error is the author's: the field was
  copied from C6's check list, whose runtime (fa06b928…) writes it.

## The change

For the logic stage's `masked_prefix_turns`:
- **absent counts as 0.** kit40's runtime cannot write the field, and kit40's logic rows carry no masked prefix.
- STATUS records it as **"absent"**, not as 0.
- **Any other value**, including a present field with any value other than 0, is a stop before Step 2.

## What does not change

Everything else in the prereg, including the other audit values as hard stops:
- sft: rows 11,264, examples 11,264, optimizer_steps 22,528, rejected {};
- logic: rows 5,372, examples 5,372, optimizer_steps 10,744, rejected {}.

These equal kit40's control report for seed 44 (checked against `preparation_s44_sft.json` and `preparation_s44_logic.json` on
04.12.2026). The scorer, the comparisons, the bound wording, the queue and the pinned inputs are also unchanged.

The TASK on vi-ft-kits is updated in a new commit to say the same.
