# PREREG: probe into lever 1b's broken guard

**Status: FROZEN** by PREREG_CT_Z12_L1B_PROBE.sha256, before either model has seen an edited sentence. The user approved it (coordinator's window, 08.12.2026 after
22:54Z). It trains nothing and decides nothing about Z12.

## Question

GR-P+ reads "{R} leads wherever {A} leads and wherever {B} leads." as a chain (490 of 498 uses), its control GR-Pr does not (45). Why?

- **A, the phrase:** in GR-P+'s training, "wherever ⟨relation⟩ leads" occurs only in joins.
- **B, the style:** in GR-P+'s training, sentences with two source relations and without the noun "link" are 4,383 joins to 344 unions (GR-Pr: 409 to 344).

## Design (z12_l1b_probe.py)

- **Items:** 20 testD7F4 items with exactly one union sentence, in hash order. Only that sentence is edited, so the rest of the problem is as in the failure.
- **Eight frames**, all with the same meaning; the first is the original sentence.
- **Each frame in four versions:**

| | no noun "link" | with "link" |
|---|---|---|
| **phrase kept** | s98 leads wherever p2 leads and wherever p3 leads. | An s98 link leads wherever p2 leads and wherever p3 leads. |
| **phrase replaced** | s98 points everywhere p2 points and everywhere p3 points. | An s98 link points everywhere p2 points and everywhere p3 points. |

- **Three extra versions, reported only:** only "wherever" replaced; only "leads" replaced; every relation written as "an … link".
- 8 × 7 × 20 = 1,120 items for each of the two stage-1 adapters, first try only. "everywhere" and "points" occur in no rule sentence of either arm's training.
- **Measure:** the share of the 20 items in which the union relation is written as a chain (either order) and is not right. D = GR-P+'s share minus GR-Pr's, per sentence.

## Reading (frozen)

| | effect, averaged over the 8 frames | supported iff |
|---|---|---|
| **A** | D with the phrase minus D without it (over both styles) | ≥ 0.25 **and** exact two-sided sign-flip over the frames p < 0.05 |
| **B** | D without "link" minus D with it (over both phrases) | the same |

- The reading is **A**, **B**, **A and B**, or **neither**. "A and B" also covers a failure that needs both; the table of cells shows which.
- **Check:** on the unchanged sentence GR-P+ must write a chain in at least 16 of 20 items and GR-Pr in at most 6. Otherwise the probe is void.
- D subtracts the control, so a cue that the old training already had does not count.

**What it changes in the repair:** A → the main change is the filter for word sequences (join gets other sentences). B → the main change is new union sentences in the
same frames. A and B → both. Neither → the cause is unknown, and the coordinator and I decide about the repair anew.

## Limits

- "everywhere" is close in meaning to "wherever". If the model carries the cue over to it, A is underestimated.
- The "link" version marks only the new relation. A missing effect of B does not rule out a stronger form of it.
- Two adapters, one seed, one sentence's neighbourhood. The result is about these adapters.

## Order

The coordinator checks this commit and releases the card; run_z12_l1b_probe_3070.sh, about 1 h (Schätzung); outputs go to the coordinator unread with their sha256;
after the recount `z12_l1b_probe.py score` is run here.
