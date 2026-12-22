# Z12 lever 1b: balance check (eval only)

**Frozen** with Z12_L1B_BALANCE_CHECK.sha256, written 2026-12-07 14:53:40 UTC, before any CT-S2 adapter was scored on testD7F4. Approved by the coordinator on
07.12.2026, to run after the A2 eval.

- **Question:** does CT-S2's GR write family 4's union sentence wrongly less often than GR-P? CT-S2 trained on three sentence frames evenly;
  in GR-P's training 8,251 of 8,595 union sentences (96 %) have one frame.
- **Run:** the frozen s2.py eval of CT-S2 GR seeds 0–2 on testD7F4, by run_z12_l1b_balance_3070.sh. Nothing is trained. Outputs go to the
  coordinator unread.
- **Measure (the coordinator's change):** wrong union links over all union links, all items, first try. The earlier measure, wrong links in items
  that fail C1, would select different items in the two models, because CT-S2's GR also fails on inverse links. It is reported second.
- **Rule:** supported iff CT-S2's rate is at most half of GR-P's in at least 2 of 3 seeds. GR-P's rates are known (32, 42 and 40 of 228), so
  the bars are 16, 21 and 20 of 228.

| result | consequence |
|---|---|
| supported | the balanced redraw of the old pool becomes lever 1b's first arm |
| not supported | lever 1b stays as drafted; the imbalance is not the likely cause |

Either way, lever 1b still needs a slot that the frozen slot rule lets in on A2.

**Limits**
- CT-S2's GR and GR-P differ in the whole pool, not only in the balance over frames. Support does not prove the cause.
- Against the Hypothese: the other rule slots are as unbalanced (90–96 % one frame) and do not fail.
- Family 4 has one union sentence, so this is 228 uses of one wording.
