# PREREG CT Z12 lever 1b, repair, Amendment 2: a stress set, reported only

**Status: FROZEN** by PREREG_CT_Z12_L1BR_AMEND2.sha256, before anyone has read an adapter's output on testL1BR and before any sentence of the stress set exists. The coordinator asked for
it after reading testL1BR's 40 sentences. **It changes no pass condition.**

**Why:** testL1BR is valid but easy. 14 of its 20 union wordings say "or", and most sentences use the noun "link". It can hardly show the harm stage 1 found.

## The set (z12_l1br_a2.py)

- **Author, slots, filters, rounds, checker:** as for testL1BR (Gemma; filter and union; 20 wordings, 10 items each), with new items.
- **The only change in the prompt:** the sentences may not use the words "or", "either", "alternatively", nor the nouns "link" and "connection" (singular or plural). Code
  drops sentences that do, and sentences testL1BR already has. No connector is named, "wherever" neither.
- **Fewer than 10 usable wordings** in a slot: the slot is left out. Nothing stops.
- GR-Pr, GR-P+ and GR-P seed 0 run on it now, GR-P2 after its training; first try.
- The pool's filter bans this set's content word pairs too, as it does for the other test wordings.

## Reading (fixed now)

A slot is **broken** as in §5: over 10 points more failures than GR-Pr.

| what is found | what is said |
|---|---|
| GR-P2 passes, but a slot is broken here | "gain kept, harm outside the easy sentences"; the coordinator recommends against seeds 1 and 2 |
| GR-P+ has no broken slot here | stage 1's harm is not shown beyond the one sentence |

**Limit:** banning easy words makes the sentences unusual, so a failure here is a failure on unusual sentences.
