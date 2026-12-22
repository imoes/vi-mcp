# Result of the probe into lever 1b's broken guard: it is the phrase, in fact the word "wherever"

**In short:** the registered reading is **A, the phrase**. GR-P+ misreads the union sentence because of "wherever … leads", which its new training
wordings used only for chains. For the missing noun "link" (B) no effect is shown; only a mild form was tested. The result is about two adapters and one sentence's neighbourhood.

Checks: the coordinator recounted with its own classifier before any output was read here; the frozen z12_l1b_probe.py gives the same counts
(results_z12/z12_l1b_probe.json, sha ca6f3c10…). Outputs: GR-P+ 23ecfed6…, GR-Pr a05c704f…. PREREG_CT_Z12_L1B_PROBE.md (f3470f9f).

## The registered reading

D is GR-P+'s share of chains minus GR-Pr's. Supported needs at least 0.25 and p < 0.05.

| | effect on D | exact sign-flip p | |
|---|---|---|---|
| **A, the phrase** | **+0.300** | 0.016 | supported |
| **B, the style** | −0.013 | 0.63 | not supported |

- The check holds: on the unchanged sentence GR-P+ writes a chain in 20 of 20 items, GR-Pr in 1.
- The coordinator's second declaration holds too: without the phrase GR-P+ is right in 306 of 320 uses, with it in 193. The odd words break nothing else.

| of 160 uses | chains GR-P+ | chains GR-Pr |
|---|---|---|
| phrase kept, without / with "link" | 53 / 61 | 2 / 8 |
| phrase replaced, without / with "link" | 3 / 5 | 0 / 0 |
| *extra:* only "wherever" replaced | 3 | 0 |
| *extra:* only "leads" replaced | **61** | 9 |
| *extra:* every relation with "link" | 79 | 24 |

## Beside the reading (not registered)

- **It is "wherever", not "leads".** "wherever … points" fails like the full phrase, "everywhere … leads" does not.
- **It takes two "wherever" parts in one clause.** Four frames carry the effect (0, 1, 4 and 5); in the other four GR-P+ hardly ever writes a chain.
  Frame 1 can also be read as "where both lead", so the frames do not all have exactly the same meaning.
- **The new wordings amplify a weak tendency.** GR-Pr never saw "wherever" in a rule and still writes some chains (up to 24 of 160).
- Two pool sentences out of 222 (199 of about 22,000 new training sentences) were enough for this.

## Consequence

By the registered rule, the filter for word sequences is the repair's main change. The coordinator asks for a general rule instead of banning this one
word: no connector may point almost only to one rule form (PREREG_CT_Z12_L1BR.md).
